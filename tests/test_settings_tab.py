"""Settings tab (docs/specs/settings.md, PSET): Courseplay's settings pages in the panel. CpModernHud.lua as shipped;
Courseplay's setting setups (sections of setting names) are stand-ins (panel_env.lua: SETTING_SETUPS)."""
from harness import check, runtime, test

SCENE = """
g_time = 100000
makeStorage()
me = FakeVehicle.new({name = "Lead", x = 0, z = 0})
me.course = fieldCourse({})
hud = openPanel(me)
local s = me.cpSettings
s.fullThreshold.title = 'Full threshold'; s.combineOffsetX.title = 'Offset x'; s.showCourse.title = 'Show course'
s.levelerHeightOffset.title = 'Leveler height'
SETTING_SETUPS.vehicle = {makeSection('CP_vehicle_setting_subTitle_course', {'toolOffsetX', 'showCourse'}),
                          makeSection('CP_vehicle_setting_subTitle_unloader', {'fullThreshold', 'combineOffsetX'})}
SETTING_SETUPS.generator = {makeSection('CP_vehicle_courseGeneratorSetting_subTitle_basic', {'workWidth', 'centerMode'})}
SETTING_SETUPS.vine = {makeSection('CP_vehicle_courseGeneratorSetting_subTitle_basic', {'vineRows'})}
g_Courseplay.globalSettings.speedA = FakeSetting.new({title = 'Speed A'})
g_Courseplay.globalSettings.hudB = FakeSetting.new({title = 'HUD B'})
g_Courseplay.globalSettings.thirdC = FakeSetting.new({title = 'Third C'})
SETTING_SETUPS.global = {makeSection('CP_global_setting_subTitle_general', {'speedA'}),
                         makeSection('CP_global_setting_subTitle_userSettings', {'hudB'}),
                         makeSection('CP_global_setting_subTitle_combine', {'thirdC'})}
hud:showView(CpModernHud.VIEW_SETTINGS)
frame(hud)
"""


def settings(extra=""):
    lua = runtime(panel=True)
    lua.execute(SCENE)
    lua.execute(extra)
    return lua


@test
def pages_and_groups():
    lua = settings()
    for page in ["Vehicle", "Course generator", "Global"]:
        check(lua.eval(f"hasDrawnText('{page}') or drawnContaining('{page[:6]}') ~= nil"), f"PSET-001 the page {page}")
    check(not lua.eval("hasDrawnText('Fields')"), "PSET-001 one group: no group switch")
    lua.execute("CpModernHud.settingsPage = 'generator'; frame(hud)")
    check(lua.eval("hasDrawnText('Work width')") and not lua.eval("hasDrawnText('Fields')"),
          "PSET-001 the course generator page; without vine settings no groups")
    lua.execute("me.vine = {vineRows = FakeSetting.new({title = 'Vine rows'})}; me.getCpVineSettings = function(v) return v.vine end"
                "; frame(hud)")
    check(lua.eval("hasDrawnText('Fields') and hasDrawnText('Vines')"), "PSET-001 a vehicle with vine settings: Fields, Vines")
    lua.execute("clickText(hud, 'Vines'); frame(hud)")
    check(lua.eval("hasDrawnText('Vine rows')"), "PSET-001 the Vines group")
    lua.execute("CpModernHud.settingsPage = 'global'; CpModernHud.settingsGroup = 1; frame(hud)")
    general = lua.eval("g_i18n:getText('CP_global_setting_subTitle_general')")
    user = lua.eval("g_i18n:getText('CP_global_setting_subTitle_userSettings')")
    check(lua.eval(f"hasDrawnText({general!r}) or drawnContaining({general[:6]!r}) ~= nil"), "PSET-001 global: its first section")
    check(lua.eval("hasDrawnText('Speed A')") and not lua.eval("hasDrawnText('Third C')"),
          "PSET-001 the global page: only the first two sections, as groups")
    lua.execute("CpModernHud.settingsGroup = 2; frame(hud)")
    check(lua.eval("hasDrawnText('HUD B')") and not lua.eval("hasDrawnText('Speed A')"), "PSET-001 the second group")
    check(lua.eval(f"hasDrawnText({user!r}) or drawnContaining({user[:6]!r}) ~= nil"), "PSET-001 its title on the switch")


@test
def rows_and_sections():
    lua = settings()
    course = lua.eval("g_i18n:getText('CP_vehicle_setting_subTitle_course')")
    check(lua.eval(f"hasDrawnText({course!r})"), "PSET-002 a heading per section (more than one)")
    order = [t for t in lua.eval("drawnTexts()").values() if t in ["Tool offset", "Show course", "Full threshold", "Offset x"]]
    check(order == ["Tool offset", "Show course", "Full threshold", "Offset x"], f"PSET-002 in Courseplay's order: {order}")
    lua.execute("SETTING_SETUPS.vehicle[2].isExpertModeOnly = true; frame(hud)")
    check(not lua.eval("hasDrawnText('Full threshold')"), "PSET-002 an expert mode section is left out without expert mode")
    lua.execute("g_Courseplay.globalSettings.expertModeActive:setValue(true); frame(hud)")
    check(lua.eval("hasDrawnText('Full threshold')"), "PSET-002 with expert mode it shows")
    lua.execute("""
        Cls = {hidden = function() return false end, locked = function(v) return v == me end}
        SETTING_SETUPS.vehicle[2].class = Cls; SETTING_SETUPS.vehicle[2].isVisibleFunc = 'hidden'; frame(hud)
    """)
    check(not lua.eval("hasDrawnText('Full threshold')"), "PSET-002 a section Courseplay hides is left out")
    lua.execute("SETTING_SETUPS.vehicle[2].isVisibleFunc = nil; SETTING_SETUPS.vehicle[2].isDisabledFunc = 'locked'; frame(hud)")
    check(lua.eval("hasDrawnText('Full threshold')") and not lua.eval("isClickableDrawn(hud, textInRow('Full threshold', '+'))"),
          "PSET-002 a disabled section: shown, can't be changed")
    check(lua.eval("isClickableDrawn(hud, textInRow('Tool offset', '+'))"), "PSET-002 (the other section can)")
    lua.execute("me.cpSettings.showCourse.visible = false; frame(hud)")
    check(not lua.eval("hasDrawnText('Show course')"), "PSET-002 only visible settings")
    lua.execute("SETTING_SETUPS.vehicle = {SETTING_SETUPS.vehicle[1]}; frame(hud)")
    check(not lua.eval(f"hasDrawnText({course!r})"), "PSET-002 one section: no heading")


@test
def live_rows_and_empty():
    lua = settings("me.aiActive = true; frame(hud)")
    check(lua.eval("isClickableDrawn(hud, textInRow('Full threshold', '+'))"), "PSET-003 rows are live while a helper drives")
    lua.execute("""
        local names = {}
        for i = 1, 14 do
            local n = 'extra' .. i
            me.cpSettings[n] = FakeSetting.new({title = 'Extra ' .. i}); table.insert(names, n)
        end
        SETTING_SETUPS.vehicle = {makeSection('CP_vehicle_setting_subTitle_course', names)}
        frame(hud)
    """)
    shown = [t for t in lua.eval("drawnTexts()").values() if t.startswith("Extra ")]
    check(len(shown) == 12, f"PSET-003 12 at once: {len(shown)}")
    lua.execute("local w = hud.wheelElements[1]; wheelAt(hud, w.x + 0.01, w.y + 0.01, false); frame(hud)")
    check(not lua.eval("hasDrawnText('Extra 1')") and lua.eval("hasDrawnText('Extra 13')"), "PSET-003 the wheel scrolls")
    lua.execute("SETTING_SETUPS.vehicle = {}; frame(hud)")
    check(lua.eval("hasDrawnText('No settings here for this vehicle.')"), "PSET-003 without any")


@test
def footer_links():
    lua = settings("clickText(hud, 'CourseCorrect help')")
    check(lua.eval("publishedMenu('GUI_CP_INGAME_OPEN_HELP_MENU')"), "PSET-004 help opens Courseplay's help menu")
    for page, menu in [("vehicle", "GUI_CP_INGAME_OPEN_VEHICLE_SETTINGS"), ("generator", "GUI_CP_INGAME_OPEN_COURSE_GENERATOR"),
                       ("global", "GUI_CP_INGAME_OPEN_GLOBAL_SETTINGS")]:
        lua.execute(f"g_messageCenter.published = {{}}; CpModernHud.settingsPage = '{page}'; frame(hud)"
                    "; clickText(hud, 'Full settings menu')")
        check(lua.eval(f"publishedMenu('{menu}')"), f"PSET-004 Full settings menu: Courseplay's menu of the {page} page")


@test
def changing_page_resets():
    lua = settings("hud.rowScroll = 3; hud.dropdown = {id = 'x'}; hud.keyRow = 2; clickText(hud, 'Global')")
    check(lua.eval("CpModernHud.settingsPage") == "global" and lua.eval("hud.rowScroll") == 0
          and lua.eval("hud.dropdown") is None and lua.eval("hud.keyRow") is None, "PSET-005 another page: top, list closed")
    lua.execute("frame(hud); hud.rowScroll = 3; hud.dropdown = {id = 'x'}; clickText(hud, "
                "g_i18n:getText('CP_global_setting_subTitle_userSettings'))")
    check(lua.eval("CpModernHud.settingsGroup") == 2 and lua.eval("hud.rowScroll") == 0 and lua.eval("hud.dropdown") is None,
          "PSET-005 another group: top, list closed")
    lua.execute("frame(hud); clickText(hud, 'Vehicle')")
    check(lua.eval("CpModernHud.settingsGroup") == 1, "PSET-005 a new page starts at its first group")
