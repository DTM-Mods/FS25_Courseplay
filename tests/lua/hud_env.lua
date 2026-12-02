-- The game's HUD element and overlay classes, as far as Courseplay's classic HUD (HudElements.lua, CpBaseHud.lua)
-- uses them: positions, sizes, colors, visibility, children, and what is rendered (in DRAWN, kind "hud").

Courseplay = {BASE_DIRECTORY = MOD_DIR}
GuiUtils = {}
function GuiUtils.getUVs(uvs, size)
    return {uvs[1] / size[1], uvs[2] / size[2], uvs[3] / size[1], uvs[4] / size[2]}
end
function GuiUtils.checkOverlayOverlap(x, y, ox, oy, w, h)
    return x >= ox and x <= ox + w and y >= oy and y <= oy + h
end
CpUtil = {debugFormat = function() end}
CpDebug = {DBG_HUD = 1}

Overlay = {ALIGN_VERTICAL_BOTTOM = 1, ALIGN_VERTICAL_MIDDLE = 2, ALIGN_VERTICAL_TOP = 3,
           ALIGN_HORIZONTAL_LEFT = 1, ALIGN_HORIZONTAL_CENTER = 2, ALIGN_HORIZONTAL_RIGHT = 3}
Overlay.__index = Overlay
function Overlay.new(filename, x, y, w, h)
    return setmetatable({filename = filename, x = x or 0, y = y or 0, width = w or 0, height = h or 0, offsetX = 0,
                         offsetY = 0, scaleWidth = 1, scaleHeight = 1, r = 1, g = 1, b = 1, a = 1, visible = true,
                         alignmentVertical = Overlay.ALIGN_VERTICAL_BOTTOM,
                         alignmentHorizontal = Overlay.ALIGN_HORIZONTAL_LEFT}, Overlay)
end
function Overlay:setColor(r, g, b, a)
    self.r, self.g, self.b, self.a = r or self.r, g or self.g, b or self.b, a or self.a
end
function Overlay:setUVs(uvs)
    self.uvs = uvs
end
function Overlay:setAlignment(v, h)
    self.alignmentVertical, self.alignmentHorizontal = v, h
end
function Overlay:setPosition(x, y)
    self.x, self.y = x or self.x, y or self.y
end
function Overlay:setDimension(w, h)
    self.width, self.height = w or self.width, h or self.height
end
function Overlay:render()
    table.insert(DRAWN, {kind = "hud", overlay = self, filename = self.filename, color = {self.r, self.g, self.b, self.a}})
end

g_overlayManager = {}
function g_overlayManager:createOverlay(sliceId, x, y, w, h)
    return Overlay.new(sliceId, x, y, w, h)
end

HUDElement = {}
HUDElement.__index = HUDElement
function HUDElement.new(overlay, parent, mt)
    local self = setmetatable({overlay = overlay, children = {}, parent = parent}, mt)
    if parent then
        parent:addChild(self)
    end
    return self
end
function HUDElement:addChild(child)
    table.insert(self.children, child)
end
function HUDElement:setPosition(x, y)
    self.overlay:setPosition(x, y)
end
function HUDElement:getPosition()
    return self.overlay.x, self.overlay.y
end
function HUDElement:setVisible(visible)
    self.overlay.visible = visible
end
function HUDElement:getVisible()
    return self.overlay.visible
end
function HUDElement:setColor(r, g, b, a)
    self.overlay:setColor(r, g, b, a)
end
function HUDElement:setDimension(w, h)
    self.overlay:setDimension(w, h)
end
function HUDElement:getWidth()
    return self.overlay.width
end
function HUDElement:setAlignment(v, h)
    self.overlay:setAlignment(v, h)
end
function HUDElement:scalePixelToScreenHeight(px)
    return px / g_screenHeight
end
function HUDElement:draw()
    if self.overlay.visible then
        self.overlay:render()
        for _, child in ipairs(self.children) do
            child:draw()
        end
    end
end
