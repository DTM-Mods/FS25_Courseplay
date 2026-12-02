-- A small stand-in for the GIANTS engine, enough to run the DTM parts of the mod offline (tests/harness.py loads
-- this first, then the mod's real scripts). Everything drawn, sent or changed is recorded so the tests can check it.

-- A stub that answers every index and call with another stub (namespaces the scripts only touch while loading).
local magicMt = {}
magicMt.__index = function(t, k)
    local m = Magic(rawget(t, "__name") .. "." .. tostring(k))
    rawset(t, k, m)
    return m
end
magicMt.__call = function(t)
    return Magic(rawget(t, "__name") .. "()")
end
magicMt.__concat = function(a, b)
    return tostring(a) .. tostring(b)
end
magicMt.__tostring = function(t)
    return rawget(t, "__name")
end
function Magic(name)
    return setmetatable({__name = name}, magicMt)
end

g_currentModName = "FS25_Courseplay"
g_currentModDirectory = MOD_DIR
g_time = 0
g_screenWidth, g_screenHeight = 1920, 1080
g_screenAspectRatio = g_screenWidth / g_screenHeight
g_baseUIFilename = "dataS/menu/base/ui.png"
g_colorBgUVs = {0, 0, 1, 1}

-- the calls that matter, in order: {name, ...}
CALLS = {}
local function record(name, ...)
    table.insert(CALLS, {name, ...})
end
function clearCalls()
    CALLS = {}
end
function callsNamed(name)
    local list = {}
    for _, c in ipairs(CALLS) do
        if c[1] == name then
            table.insert(list, c)
        end
    end
    return list
end

------------------------------------------------------------------------------------------------------------------------
-- Classes (GIANTS style) and utilities
------------------------------------------------------------------------------------------------------------------------
function Class(members, baseClass)
    members = members or {}
    local mt = {__index = members}
    if baseClass then
        setmetatable(members, {__index = baseClass})
    end
    members.superClass = function()
        return baseClass
    end
    return mt
end

Utils = {}
function Utils.overwrittenFunction(old, new)
    return function(self, ...)
        return new(self, old, ...)
    end
end
function Utils.appendedFunction(old, new)
    return function(...)
        if old then
            old(...)
        end
        return new(...)
    end
end
function Utils.prependedFunction(old, new)
    return function(...)
        new(...)
        if old then
            return old(...)
        end
    end
end
function Utils.getFilename(name, dir)
    return (dir or "") .. name
end
function Utils.getNoNil(a, b)
    if a == nil then
        return b
    end
    return a
end
function Utils.limitTextToWidth(text, size, width, trimFront, trimReplaceText)
    trimReplaceText = trimReplaceText or ""
    while #text > 0 and getTextWidth(size, text .. trimReplaceText) > width do
        text = text:sub(1, -2)
    end
    return text .. trimReplaceText
end

MathUtil = {}
function MathUtil.vector2Length(x, z)
    return math.sqrt(x * x + z * z)
end
function MathUtil.clamp(v, a, b)
    return math.max(a, math.min(b, v))
end

function printCallstack()
end
function print_r()
end

------------------------------------------------------------------------------------------------------------------------
-- Nodes: positions and directions in the world
------------------------------------------------------------------------------------------------------------------------
NODES = {}
local nextNode = 1000
function newNode(x, z, dx, dz, opts)
    nextNode = nextNode + 1
    NODES[nextNode] = {x = x or 0, y = 0, z = z or 0, dx = dx or 0, dz = dz or 1, exists = true, children = {},
                       mask = opts and opts.mask, group = opts and opts.group, compound = opts and opts.compound,
                       rigid = opts and opts.rigid}
    return nextNode
end
function setNodePosition(node, x, z)
    NODES[node].x, NODES[node].z = x, z
end
function getWorldTranslation(node)
    local n = NODES[node]
    return n.x, n.y, n.z
end
function getWorldRotation(node)
    local n = NODES[node]
    return 0, math.atan2(n.dx, n.dz), 0
end
function localDirectionToWorld(node, x, y, z)
    local n = NODES[node]
    return n.dx * z, 0, n.dz * z
end
function localToWorld(node, x, y, z)
    local n = NODES[node]
    -- the node looks along (dx, dz); its x axis is to its left: (dz, -dx)
    return n.x + n.dx * z + n.dz * x, y, n.z + n.dz * z - n.dx * x
end
function entityExists(node)
    return node ~= nil and NODES[node] ~= nil and NODES[node].exists
end
function getCollisionFilterMask(node)
    return NODES[node].mask
end
function setCollisionFilterMask(node, mask)
    record("setCollisionFilterMask", node, mask)
    NODES[node].mask = mask
end
function getCollisionFilterGroup(node)
    return NODES[node].group
end
function getIsCompoundChild(node)
    return NODES[node].compound == true
end
RigidBodyType = {NONE = "NoRigidBody", DYNAMIC = "Dynamic"}
function getRigidBodyType(node)
    return NODES[node].rigid or RigidBodyType.NONE
end
function getNumOfChildren(node)
    return #NODES[node].children
end
function getChildAt(node, i)
    return NODES[node].children[i + 1]
end
function link(parent, child)
    table.insert(NODES[parent].children, child)
end

CollisionFlag = {DEFAULT = 1, STATIC_OBJECT = 2, TERRAIN = 4, TREE = 8, BUILDING = 16, DYNAMIC_OBJECT = 32,
                 VEHICLE = 64, PLAYER = 128}

------------------------------------------------------------------------------------------------------------------------
-- Screen: overlays and text, recorded in DRAWN
------------------------------------------------------------------------------------------------------------------------
DRAWN = {}
OVERLAYS = {}
OVERLAY_READY = {}
local nextOverlay = 1
local overlayState = {}
local textState = {bold = false, align = 0, color = {1, 1, 1, 1}}
function clearDrawn()
    DRAWN = {}
end
function getNormalizedScreenValues(x, y)
    return x / g_screenWidth, y / g_screenHeight
end
function createImageOverlay(path)
    local id = nextOverlay
    nextOverlay = nextOverlay + 1
    OVERLAYS[id] = path
    overlayState[id] = {color = {1, 1, 1, 1}, rotation = 0, uvs = nil}
    record("createImageOverlay", id, path)
    return id
end
function setOverlayColor(id, r, g, b, a)
    overlayState[id].color = {r, g, b, a}
end
function setOverlayUVs(id, ...)
    overlayState[id].uvs = {...}
end
function setOverlayRotation(id, rotation, cx, cy)
    overlayState[id].rotation = rotation
    overlayState[id].rotationCenter = {cx, cy}
end
function renderOverlay(id, x, y, w, h)
    local s = overlayState[id]
    table.insert(DRAWN, {kind = "overlay", path = OVERLAYS[id], id = id, x = x, y = y, w = w, h = h,
                         color = {s.color[1], s.color[2], s.color[3], s.color[4]}, rotation = s.rotation,
                         rotationCenter = s.rotationCenter, uvs = s.uvs})
end
function delete(id)
    record("delete", id)
end
function getIsOverlayReady(id)
    return OVERLAY_READY[id] ~= false
end
RenderText = {ALIGN_LEFT = 0, ALIGN_CENTER = 1, ALIGN_RIGHT = 2}
function setTextBold(b)
    textState.bold = b
end
function setTextAlignment(a)
    textState.align = a
end
function setTextColor(r, g, b, a)
    textState.color = {r, g, b, a}
end
function setTextWrapWidth()
end
function setTextLineBounds()
end
function renderText(x, y, size, text)
    table.insert(DRAWN, {kind = "text", x = x, y = y, size = size, text = text, bold = textState.bold,
                         align = textState.align, color = {unpack(textState.color)}})
end
-- every character is half the text size wide (bold a little wider), in screen width units
function getTextWidth(size, text)
    local chars = select(2, tostring(text):gsub("[^\128-\191]", ""))
    return chars * size * (textState.bold and 0.55 or 0.5) / g_screenAspectRatio
end
function getTextHeight(size, text)
    return size
end

function drawnTexts()
    local list = {}
    for _, d in ipairs(DRAWN) do
        if d.kind == "text" then
            table.insert(list, d.text)
        end
    end
    return list
end
function findDrawnText(text)
    for _, d in ipairs(DRAWN) do
        if d.kind == "text" and d.text == text then
            return d
        end
    end
end
function hasDrawnText(text)
    return findDrawnText(text) ~= nil
end
function drawnContaining(part)
    for _, d in ipairs(DRAWN) do
        if d.kind == "text" and string.find(d.text, part, 1, true) then
            return d
        end
    end
end

------------------------------------------------------------------------------------------------------------------------
-- Texts: the English l10n file (TEXTS is filled by the harness)
------------------------------------------------------------------------------------------------------------------------
TEXTS = TEXTS or {}
g_i18n = {}
function g_i18n:getText(key)
    local text = TEXTS[key]
    if text == nil then
        return "MISSING:" .. tostring(key)
    end
    return text
end
function g_i18n:formatNumber(n)
    return tostring(n)
end

g_gameSettings = {values = {uiScale = 1}}
function g_gameSettings:getValue(name)
    return self.values[name]
end

------------------------------------------------------------------------------------------------------------------------
-- Input
------------------------------------------------------------------------------------------------------------------------
Input = {MOUSE_BUTTON_LEFT = 1, MOUSE_BUTTON_RIGHT = 3, MOUSE_BUTTON_WHEEL_UP = 4, MOUSE_BUTTON_WHEEL_DOWN = 5}
InputAction = {MENU_ACCEPT = "MENU_ACCEPT", MENU_ACTIVATE = "MENU_ACTIVATE", MENU_CANCEL = "MENU_CANCEL",
               MENU_EXTRA_1 = "MENU_EXTRA_1", MENU_EXTRA_2 = "MENU_EXTRA_2", MENU_PAGE_PREV = "MENU_PAGE_PREV",
               MENU_PAGE_NEXT = "MENU_PAGE_NEXT", MENU_BACK = "MENU_BACK", MENU_AXIS_UP_DOWN = "MENU_AXIS_UP_DOWN",
               MENU_AXIS_LEFT_RIGHT = "MENU_AXIS_LEFT_RIGHT", CP_TOGGLE_MOUSE = "CP_TOGGLE_MOUSE",
               CP_OPEN_CLOSE_VEHICLE_SETTING_DISPLAY = "CP_OPEN_CLOSE_VEHICLE_SETTING_DISPLAY"}
g_inputBinding = {showMouse = true, contexts = {"VEHICLE"}, events = {}, nextEvent = 1}
function g_inputBinding:getShowMouseCursor()
    return self.showMouse
end
function g_inputBinding:getContextName()
    return self.contexts[#self.contexts]
end
function g_inputBinding:setContext(name, createNew, deleteOld)
    record("setContext", name)
    table.insert(self.contexts, name)
end
function g_inputBinding:revertContext(clear)
    record("revertContext")
    if #self.contexts > 1 then
        table.remove(self.contexts)
    end
end
function g_inputBinding:registerActionEvent(action, target, fn, up, down, always, start)
    local id = self.nextEvent
    self.nextEvent = id + 1
    self.events[id] = {action = action, fn = fn, target = target, visible = true}
    record("registerActionEvent", action)
    return true, id
end
function g_inputBinding:setActionEventTextVisibility(id, visible)
    self.events[id].visible = visible
end
function g_inputBinding:setActionEventText(id, text)
    self.events[id].text = text
end
function g_inputBinding:findEvent(action)
    for id, e in pairs(self.events) do
        if e.action == action then
            return e, id
        end
    end
end
g_gui = {visible = false}
function g_gui:getIsGuiVisible()
    return self.visible
end
