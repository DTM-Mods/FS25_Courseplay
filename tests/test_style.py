"""HUD style (docs/specs/style.md, STYLE): which HUD a vehicle gets, and switching while playing. Runs CpHud.lua as
shipped; the two HUD classes are stand-ins that record what is done to them."""
from harness import CONSTS, check, runtime, test

ENV = """
Enterable = {}
CpUtil = {}
HUDS = {}
local function hudClass(style)
    return setmetatable({}, {__call = function(_, vehicle)
        local h = {style = style, vehicle = vehicle, open = false, deleted = false, draws = 0}
        function h:getIsOpen() return self.open end
        function h:openClose(open) self.open = open end
        function h:delete() self.deleted = true end
        function h:draw() self.draws = self.draws + 1 end
        table.insert(HUDS, h)
        return h
    end})
end
CpBaseHud = hudClass("classic")
CpModernHud = hudClass("modern")
"""


def style_runtime():
    lua = runtime(files=["scripts/specializations/CpHud.lua"], before=ENV)
    lua.execute(f"""
        g_Courseplay.globalSettings.HUD_STYLE_CLASSIC = {CONSTS["HUD_STYLE_CLASSIC"]}
        g_Courseplay.globalSettings.HUD_STYLE_MODERN = {CONSTS["HUD_STYLE_MODERN"]}
        g_Courseplay.globalSettings.hudStyle = FakeSetting.new({{values = {{0, 1}}, value = {CONSTS["HUD_STYLE_MODERN"]}}})
        v = {{spec_cpHud = {{lastShownWorkWidthTimeStamp = -1e9, lastShownBaleCollectorOffsetTimeStamp = -1e9}}}}
        CpUtil.getCurrentVehicle = function() return v end
    """)
    return lua


@test
def hud_by_style():
    lua = style_runtime()
    lua.execute("CpHud.onPostLoad(v)")
    check(lua.eval("v.spec_cpHud.hud.style") == "modern", "STYLE-010 CourseCorrect: the vehicle gets the panel")
    check(lua.eval("v.spec_cpHud.hudStyle") == CONSTS["HUD_STYLE_MODERN"], "STYLE-010 the vehicle remembers the style")
    lua.execute("g_Courseplay.globalSettings.hudStyle:setValue(g_Courseplay.globalSettings.HUD_STYLE_CLASSIC); "
                "CpHud.onPostLoad(v)")
    check(lua.eval("v.spec_cpHud.hud.style") == "classic", "STYLE-010 Classic: the classic HUD")
    lua.execute("g_Courseplay.globalSettings.hudStyle = FakeSetting.new({values = {7}, value = 7}); CpHud.cpInit(v)")
    check(lua.eval("v.spec_cpHud.hud.style") == "modern", "STYLE-010 any other value: the panel, also on cpInit")


@test
def switched_while_playing():
    lua = style_runtime()
    lua.execute("""
        CpHud.onPostLoad(v)
        old = v.spec_cpHud.hud
        old.open = true
        g_Courseplay.globalSettings.hudStyle:setValue(g_Courseplay.globalSettings.HUD_STYLE_CLASSIC)
        CpHud.onDrawUIInfo(v)
    """)
    check(lua.eval("old.deleted") is True, "STYLE-011 the old HUD is deleted")
    check(lua.eval("v.spec_cpHud.hud.style") == "classic", "STYLE-011 the other style in its place")
    check(lua.eval("v.spec_cpHud.hud.open") is True, "STYLE-011 open, as the old one was")
    check(lua.eval("v.spec_cpHud.hud.draws") == 1, "STYLE-011 and drawn in that frame")
    lua.execute("""
        classic = v.spec_cpHud.hud
        classic.open = false
        g_Courseplay.globalSettings.hudStyle:setValue(g_Courseplay.globalSettings.HUD_STYLE_MODERN)
        CpHud.onDrawUIInfo(v)
    """)
    check(lua.eval("v.spec_cpHud.hud.style") == "modern" and lua.eval("v.spec_cpHud.hud.open") is False,
          "STYLE-011 closed, as the old one was")
    lua.execute("same = v.spec_cpHud.hud; CpHud.onDrawUIInfo(v)")
    check(lua.eval("v.spec_cpHud.hud == same") and lua.eval("same.deleted") is False,
          "STYLE-011 unchanged style: the same HUD stays")
