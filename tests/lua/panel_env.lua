-- What the CourseCorrect panel (CpModernHud) needs from Courseplay and the game besides the vehicle fakes: loaded
-- after stubs.lua and fakes.lua, before the panel's scripts (tests/harness.py, runtime(panel=True)). The setting
-- constants (CONST) come from the mod's own config XML files, read by the harness.

VariableWorkWidth = {}
Sprayer = Sprayer or {}
GuiUtils = {}
function GuiUtils.getUVs(uvs, size)
    return {uvs[1] / size[1], uvs[2] / size[2], uvs[3] / size[1], uvs[4] / size[2]}
end
Courseplay = {BASE_DIRECTORY = MOD_DIR}
XMLValueType = {FLOAT = "FLOAT", BOOL = "BOOL", STRING = "STRING", INT = "INT", VECTOR_3 = "VECTOR_3"}

-- the game's message center: Courseplay's menus open through it
MessageType = Magic("MessageType")
g_messageCenter = {published = {}}
function g_messageCenter:publishDelayed(messageType)
    table.insert(self.published, tostring(messageType))
end
function publishedMenu(name)
    for _, m in ipairs(g_messageCenter.published) do
        if m == "MessageType." .. name then
            return true
        end
    end
    return false
end

CpUtil = {currentVehicle = nil}
function CpUtil.getCurrentVehicle()
    return CpUtil.currentVehicle
end
function CpUtil.cleanFilePath(text)
    return (text:gsub('[\\/:%*%?"<>|]', ""))
end
function CpUtil.debugVehicle()
end
function CpUtil.getName(v)
    return v and v.getName and v:getName() or "?"
end
function CpUtil.info()
end
CpDebug = {DBG_TRAFFIC = 1, DBG_HUD = 2, DBG_TURN = 3}

CpBaseHud = {automaticText = TEXTS["CP_automatic"], courseCache = nil}

CpHud = {hudSettings = {}, mouseToggled = {}, openClosed = {}}
function CpHud.actionEventMouse(vehicle)
    table.insert(CpHud.mouseToggled, vehicle)
end
function CpHud.openClose(vehicle)
    table.insert(CpHud.openClosed, vehicle)
end

--- Courseplay's settings pages (CpVehicleSettings.getSettingSetup() & co.): sections of setting templates
SETTING_SETUPS = {vehicle = {}, generator = {}, vine = {}, global = {}}
local function template(name)
    return {getName = function()
        return name
    end}
end
function makeSection(title, names, o)
    o = o or {}
    local s = {title = title, elements = {}, class = o.class, isVisibleFunc = o.isVisibleFunc,
               isDisabledFunc = o.isDisabledFunc, isExpertModeOnly = o.isExpertModeOnly}
    for _, n in ipairs(names) do
        table.insert(s.elements, template(n))
    end
    return s
end
CpVehicleSettings = {}
function CpVehicleSettings.getSettingSetup()
    return SETTING_SETUPS.vehicle
end

-- the course generator: startGenerationWithDetection(position, vehicle, settings, object, callback)
GENERATIONS = {}
CourseGeneratorInterface = setmetatable({}, {__call = function()
    return {startGenerationWithDetection = function(_, position, vehicle, settings, object, callback)
        table.insert(GENERATIONS, {position = position, vehicle = vehicle, settings = settings, object = object,
                                   callback = callback})
    end}
end})

Course = {MultiVehicleData = {}}

-- fields and farmlands: FIELD_AREAS = {{id, x1, z1, x2, z2}}
FIELD_AREAS = {}
CpFieldUtil = {}
function CpFieldUtil.getFieldIdAtWorldPosition(x, z)
    for _, f in ipairs(FIELD_AREAS) do
        if x >= f[2] and x <= f[4] and z >= f[3] and z <= f[5] then
            return f[1]
        end
    end
    return 0
end
FARMLANDS = {}
g_farmlandManager = {}
function g_farmlandManager:getFarmlandAtWorldPosition(x, z)
    for _, f in ipairs(FARMLANDS) do
        if x >= f[2] and x <= f[4] and z >= f[3] and z <= f[5] then
            return {id = f[1]}
        end
    end
end

-- the server connection: the jobs sent to start
SENT_EVENTS = {}
g_client = {}
function g_client:getServerConnection()
    return {sendEvent = function(_, event)
        table.insert(SENT_EVENTS, event)
    end}
end
AIJobStartRequestEvent = {}
function AIJobStartRequestEvent.new(job, farmId)
    return {job = job, farmId = farmId}
end

-- the game's text dialog: the last one asked
DIALOG = nil
TextInputDialog = {}
function TextInputDialog.show(callback, target, defaultText, title, ...)
    DIALOG = {callback = callback, target = target, defaultText = defaultText, title = title}
end
--- the player types a name and clicks OK (or not)
function answerDialog(text, ok)
    local d = DIALOG
    DIALOG = nil
    d.callback(d.target, text, ok ~= false)
end

FillType = {UNKNOWN = 0, DIESEL = 1, DEF = 2, AIR = 3, ELECTRICCHARGE = 4, METHANE = 5, WHEAT = 10, SEEDS = 11,
            FERTILIZER = 12}
g_fillTypeManager = {titles = {[10] = "Wheat", [11] = "Seeds", [12] = "Fertilizer"}}
function g_fillTypeManager:getFillTypeTitleByIndex(ix)
    return self.titles[ix]
end

g_inputBinding.contexts = {"VEHICLE"}

------------------------------------------------------------------------------------------------------------------------
-- Courseplay's course storage (Saved tab): folders with course files
------------------------------------------------------------------------------------------------------------------------
FakeEntry = {}
FakeEntry.__index = FakeEntry
function FakeEntry.new(name, isDir, parent, header)
    return setmetatable({name = name, isDir = isDir, parent = parent, entries = {}, header = header}, FakeEntry)
end
function FakeEntry:getName()
    return self.name
end
function FakeEntry:isDirectory()
    return self.isDir
end
function FakeEntry:getEntries()
    return self.entries
end
function FakeEntry:getFullPath()
    return (self.parent and (self.parent:getFullPath() .. "/") or "") .. self.name
end
function FakeEntry:getEntryByName(name)
    for _, e in ipairs(self.entries) do
        if e.name == name then
            return e
        end
    end
end
function FakeEntry:addFile(name)
    if self:getEntryByName(name) then
        return nil, false
    end
    local f = FakeEntry.new(name, false, self)
    table.insert(self.entries, f)
    return f, true
end
function FakeEntry:addDirectory(name)
    if self:getEntryByName(name) then
        return false
    end
    table.insert(self.entries, FakeEntry.new(name, true, self))
    return true
end
function FakeEntry:rename(name)
    if self.parent:getEntryByName(name) then
        return false
    end
    self.name = name
    return true
end
function FakeEntry:delete()
    if self.isDir and #self.entries > 0 then
        return false
    end
    for i, e in ipairs(self.parent.entries) do
        if e == self then
            table.remove(self.parent.entries, i)
        end
    end
    return true
end
--- the file behind a view: load(schema, key, fn) calls fn(xmlFile, baseKey) like Courseplay's file system does
FILE_LOADS = 0
function FakeEntry:getEntity()
    local entry = self
    return {entry = entry, course = entry.course, load = function(_, schema, key, fn)
        FILE_LOADS = FILE_LOADS + 1
        local h = entry.header
        if h == nil then
            return false
        end
        local values = {}
        values[key .. "(0)#workWidth"] = h.workWidth
        if h.multi then
            values[key .. "(0).multiVehicleData.waypoints(0).wp(0)#position"] = {h.x, 0, h.z}
        else
            values[key .. "(0).wp(0)#position"] = {h.x, 0, h.z}
        end
        local xmlFile = {getValue = function(_, k)
            local v = values[k]
            if type(v) == "table" then
                return v[1], v[2], v[3]
            end
            return v
        end}
        return fn(xmlFile, key)
    end}
end

function makeStorage()
    local root = FakeEntry.new("", true, nil)
    function root:getFullPath()
        return "courses"
    end
    local storage = {currentDirectoryView = root, refreshes = 0, validated = {}}
    function storage:refresh()
        self.refreshes = self.refreshes + 1
    end
    function storage:validate(view)
        table.insert(self.validated, view)
    end
    g_Courseplay.courseStorage = storage
    return root
end

------------------------------------------------------------------------------------------------------------------------
-- After the scripts are loaded
------------------------------------------------------------------------------------------------------------------------
function panelLoaded()
    CpFieldWorkJobParameters = {START_AT_NEAREST_POINT = CONST.START_AT_NEAREST_POINT,
                                START_AT_FIRST_POINT = CONST.START_AT_FIRST_POINT,
                                START_AT_LAST_POINT = CONST.START_AT_LAST_POINT}
    CpVehicleSettings.SHOW_COURSE_DEACTIVATED = CONST.SHOW_COURSE_DEACTIVATED
    CpVehicleSettings.SHOW_COURSE_START_STOP = CONST.SHOW_COURSE_START_STOP
    CpVehicleSettings.SHOW_COURSE_AROUND_CURRENT_WP = CONST.SHOW_COURSE_AROUND_CURRENT_WP
    CpVehicleSettings.SHOW_COURSE_ALL = CONST.SHOW_COURSE_ALL
    CpHud.hudSettings.FIELDWORK_SELECTED = CONST.FIELDWORK_SELECTED
    CpCourseGeneratorSettings.getSettingSetup = function()
        return SETTING_SETUPS.generator
    end
    CpCourseGeneratorSettings.getVineSettingSetup = function()
        return SETTING_SETUPS.vine
    end
    CpCourseManager.xmlSchema = "courseSchema"
    g_Courseplay.globalSettings.getSettingSetup = function()
        return SETTING_SETUPS.global
    end
    g_Courseplay.globalSettings.getSettings = function(self)
        return self
    end
end

------------------------------------------------------------------------------------------------------------------------
-- Driving the panel
------------------------------------------------------------------------------------------------------------------------
--- A panel for the vehicle the player sits in, open, the mouse cursor shown and over it
function openPanel(vehicle, o)
    o = o or {}
    CpUtil.currentVehicle = vehicle
    local hud = CpModernHud(vehicle)
    hud:openClose(true)
    return hud
end

--- One frame: drawn (DRAWN, the click targets) with the vehicle's status
function frame(hud, status)
    clearDrawn()
    hud:draw(status or hud.vehicle.status)
end

--- The click target whose area holds the middle of the drawn text 'label' (nil if there is none)
function findText(label)
    return findDrawnText(label)
end
function targetAt(hud, x, y)
    for _, e in ipairs(hud.popupElements or {}) do
        if x >= e.x and x <= e.x + e.w and y >= e.y and y <= e.y + e.h then
            return e
        end
    end
    for _, e in ipairs(hud.elements) do
        if x >= e.x and x <= e.x + e.w and y >= e.y and y <= e.y + e.h then
            return e
        end
    end
end
--- A left click on the drawn text 'label' (through mouseEvent, as the game sends it). Returns false when the text
--- isn't drawn or nothing is clickable there.
function clickText(hud, label)
    local d = findDrawnText(label)
    if d == nil then
        return false
    end
    local x, y = textCenter(d)
    if targetAt(hud, x, y) == nil then
        return false
    end
    hud:mouseEvent(x, y, true, false, Input.MOUSE_BUTTON_LEFT)
    hud:mouseEvent(x, y, false, true, Input.MOUSE_BUTTON_LEFT)
    return true
end
function textCenter(d)
    local w = getTextWidth(d.size, d.text)
    local x = d.x
    if d.align == RenderText.ALIGN_CENTER then
        x = d.x
    elseif d.align == RenderText.ALIGN_RIGHT then
        x = d.x - w / 2
    else
        x = d.x + math.min(w / 2, 0.002)
    end
    return x, d.y + d.size * 0.4
end
--- Is the drawn text 'label' clickable?
function isClickable(hud, label)
    local d = findDrawnText(label)
    if d == nil then
        return false
    end
    return targetAt(hud, textCenter(d)) ~= nil
end
function wheelAt(hud, x, y, up)
    hud:mouseEvent(x, y, true, false, up and Input.MOUSE_BUTTON_WHEEL_UP or Input.MOUSE_BUTTON_WHEEL_DOWN)
end

--- Every drawn text with this label, top to bottom
function findTextsNamed(label)
    local list = {}
    for _, d in ipairs(DRAWN) do
        if d.kind == "text" and d.text == label then
            table.insert(list, d)
        end
    end
    table.sort(list, function(a, b) return a.y > b.y end)
    return list
end
local function middleY(d)
    return d.y + d.size * 0.36
end
--- The drawn text 'label' in the same line as the drawn text 'rowLabel' (a row's -, + or value)
function textInRow(rowLabel, label)
    local row = findDrawnText(rowLabel)
    if row == nil then
        return nil
    end
    for _, d in ipairs(DRAWN) do
        if d.kind == "text" and d.text == label and math.abs(middleY(d) - middleY(row)) < 0.004 then
            return d
        end
    end
end
--- A click on a drawn text (the record from DRAWN); false when nothing is clickable there
function clickDrawn(hud, d, button)
    if d == nil then
        return false
    end
    local x, y = textCenter(d)
    if targetAt(hud, x, y) == nil then
        return false
    end
    hud:mouseEvent(x, y, true, false, button or Input.MOUSE_BUTTON_LEFT)
    hud:mouseEvent(x, y, false, true, button or Input.MOUSE_BUTTON_LEFT)
    return true
end
function clickInRow(hud, rowLabel, label)
    return clickDrawn(hud, textInRow(rowLabel, label))
end
function isClickableDrawn(hud, d)
    return d ~= nil and targetAt(hud, textCenter(d)) ~= nil
end
--- The color the panel draws a color of CpModernHud.C with (linear, as the overlay or text gets it)
function shown(color)
    return CpHudDraw.linear(color)
end
function sameColor(a, b)
    return a ~= nil and b ~= nil and math.abs(a[1] - b[1]) < 1e-6 and math.abs(a[2] - b[2]) < 1e-6
            and math.abs(a[3] - b[3]) < 1e-6
end
--- The color the text 'label' was drawn in is the panel color 'name' (CpModernHud.C[name])
function textColorIs(label, name)
    local d = findDrawnText(label)
    return d ~= nil and sameColor(d.color, shown(CpModernHud.C[name]))
end
--- Scrolls the setting rows (the wheel over them) until the row 'label' is drawn
function showRow(hud, label)
    for _ = 1, 30 do
        frame(hud)
        if hasDrawnText(label) then
            return true
        end
        local w = hud.wheelElements[1]
        if w == nil then
            return false
        end
        hud:mouseEvent(w.x + w.w / 2, w.y + w.h / 2, true, false, Input.MOUSE_BUTTON_WHEEL_DOWN)
    end
    return false
end
--- Moves the mouse over (x, y) without a click
function hover(hud, x, y)
    hud:mouseEvent(x, y, false, false, 0)
end
--- The texts drawn, as one string (for messages)
function allTexts()
    return table.concat(drawnTexts(), " | ")
end
--- Is the text shown, also when it is wrapped over several lines (messages)?
function shownText(text)
    return string.find(table.concat(drawnTexts(), " "), text, 1, true) ~= nil
end
