"""Keys (docs/specs/keys.md, KEYS): the panel takes the game's menu keys while the mouse is over it. CpModernHud.lua as
shipped; the game's input binding records contexts and action events (tests/lua/stubs.lua)."""
from harness import check, runtime, test

SCENE = """
g_time = 100000
makeStorage()
me = FakeVehicle.new({name = "Lead", x = 0, z = 0})
me.course = fieldCourse({}); me.polygon = square(0, 0, 100)
hud = openPanel(me)
frame(hud)
function over() hover(hud, hud.box.x + 0.003, hud.box.y + 0.003) end
function away() hover(hud, 0.9, 0.9) end
--- the player presses a key: the action event the panel registered for it
function press(action, value)
    local e = g_inputBinding:findEvent(InputAction[action])
    if e == nil then return false end
    e.fn(e.target, InputAction[action], value or 1)
    return true
end
function eventText(action) local e = g_inputBinding:findEvent(InputAction[action]); return e and e.visible and e.text end
function context() return g_inputBinding:getContextName() end
"""


def keys(extra=""):
    lua = runtime(panel=True)
    lua.execute(SCENE)
    lua.execute(extra)
    return lua


@test
def when_it_takes_them():
    lua = keys()
    check(lua.eval("context()") == "VEHICLE", "KEYS-001 the mouse not over the panel: the game keeps the keys")
    lua.execute("over(); frame(hud)")
    check(lua.eval("context()") == "CP_COURSECORRECT_PANEL" and lua.eval("hud:hasKeys()"),
          "KEYS-001 the mouse over it: the panel takes them, in its own context")
    lua.execute("away(); hud.confirmClear = me")
    check(lua.eval("hud:wantsKeys()") is True, "KEYS-001 a question open: it keeps them")
    lua.execute("hud.confirmClear = nil; hud.dropdown = {}")
    check(lua.eval("hud:wantsKeys()") is True, "KEYS-001 a list open: too")
    lua.execute("hud.dropdown = nil; hud.callingTruck = me")
    check(lua.eval("hud:wantsKeys()") is True, "KEYS-001 Call truck: too")
    lua.execute("hud.callingTruck = nil; hud.lanePicking = 1")
    check(lua.eval("hud:wantsKeys()") is True, "KEYS-001 the lane picker: too")
    lua.execute("hud.lanePicking = nil; hud.confirmDelete = 'x'")
    check(lua.eval("hud:wantsKeys()") is True, "KEYS-001 the delete question: too")
    lua.execute("over(); g_inputBinding.showMouse = false")
    check(lua.eval("hud:wantsKeys()") is False, "KEYS-001 not without the mouse cursor")
    lua.execute("g_inputBinding.showMouse = true; CpUtil.currentVehicle = nil")
    check(lua.eval("hud:wantsKeys()") is False, "KEYS-001 not when the player isn't in the vehicle")
    lua.execute("CpUtil.currentVehicle = me; me.isDeleted = true")
    check(lua.eval("hud:wantsKeys()") is False, "KEYS-001 not for a deleted vehicle")
    lua.execute("me.isDeleted = false; hud:openClose(false)")
    check(lua.eval("hud:wantsKeys()") is False, "KEYS-001 not closed")
    lua = keys("g_gui.visible = true; over(); frame(hud)")
    check(lua.eval("context()") == "VEHICLE", "KEYS-001 not while a game menu is open")


@test
def what_is_registered():
    lua = keys("clearCalls(); over(); frame(hud)")
    actions = [c[2] for c in lua.eval("callsNamed('registerActionEvent')").values()]
    expected = ["MENU_ACCEPT", "MENU_ACTIVATE", "MENU_CANCEL", "MENU_EXTRA_1", "MENU_EXTRA_2", "MENU_PAGE_PREV",
                "MENU_PAGE_NEXT", "MENU_BACK", "MENU_AXIS_UP_DOWN", "MENU_AXIS_LEFT_RIGHT", "CP_TOGGLE_MOUSE",
                "CP_OPEN_CLOSE_VEHICLE_SETTING_DISPLAY"]
    check(actions == expected, f"KEYS-002 the menu actions and Courseplay's two keys: {actions}")
    lua.execute("press('CP_TOGGLE_MOUSE'); press('CP_OPEN_CLOSE_VEHICLE_SETTING_DISPLAY')")
    check(lua.eval("CpHud.mouseToggled[1] == me and CpHud.openClosed[1] == me"),
          "KEYS-002 Courseplay's mouse key and open/close key keep working")
    lua.execute("""
        other = FakeVehicle.new({name = 'Other'}); other.course = fieldCourse({})
        hud2 = CpModernHud(other); hud2:openClose(true)
        CpUtil.currentVehicle = other; frame(hud2); hover(hud2, hud2.box.x + 0.003, hud2.box.y + 0.003)
        g_inputBinding:revertContext(true)
        frame(hud2)
    """)
    check(lua.eval("CpModernHud.keysOwner == hud2") and not lua.eval("hud:hasKeys()"), "KEYS-002 only one panel has them")


@test
def giving_back():
    lua = keys("over(); frame(hud); clearCalls(); me.calls = {}; away(); CpModernHud.updateKeys()")
    check(lua.eval("hud:hasKeys()") is False and lua.eval("context()") == "VEHICLE",
          "KEYS-011 the mouse gone: the keys go back at the next update")
    check(lua.eval("me:countCalls('requestActionEventUpdate')") == 1, "KEYS-010 the vehicle's controls registered anew")
    lua = keys("""
        over(); frame(hud)
        other = FakeVehicle.new({name = 'Now in'}); CpUtil.currentVehicle = other
        hud:releaseKeys()
    """)
    check(lua.eval("other:countCalls('requestActionEventUpdate')") == 1 and lua.eval("me:countCalls('requestActionEventUpdate')") == 1,
          "KEYS-010 the panel's vehicle and the one the player is in")
    lua = keys("""
        over(); frame(hud)
        -- a menu opened over it: the panel's context is not the current one
        g_inputBinding:setContext('MENU')
        away(); CpModernHud.updateKeys()
        stillThere = g_inputBinding.contexts[#g_inputBinding.contexts - 1] == CpModernHud.INPUT_CONTEXT
        g_inputBinding:revertContext(true)   -- the menu closes
        CpModernHud.updateKeys()
    """)
    check(lua.eval("stillThere") is True, "KEYS-011 under a menu the panel's context stays")
    check(lua.eval("context()") == "VEHICLE", "KEYS-011 once the menu is closed, the panel's context is closed too")
    lua = keys("hud:openClose(false); CpModernHud.keysOwner = hud; CpModernHud.updateKeys()")
    check(lua.eval("CpModernHud.keysOwner") is None, "KEYS-011 also with the panel closed")


@test
def key_help():
    lua = keys("over(); frame(hud)")
    check(lua.eval("eventText('MENU_ACCEPT')") == "Start", "KEYS-012 Enter shows what it does: Start")
    check(lua.eval("eventText('MENU_EXTRA_2')") == "New course", "KEYS-012 C: New course")
    check(lua.eval("eventText('MENU_PAGE_NEXT')") == "CourseCorrect: next tab", "KEYS-012 E: next tab")
    check(lua.eval("eventText('MENU_AXIS_LEFT_RIGHT')") is False or lua.eval("eventText('MENU_AXIS_LEFT_RIGHT')") is None,
          "KEYS-012 a key that does nothing now isn't shown")
    lua.execute("clickDrawn(hud, textInRow('Row pattern', '1')); frame(hud); over(); frame(hud)")
    check(lua.eval("eventText('MENU_AXIS_UP_DOWN')") == "Select" and lua.eval("eventText('MENU_ACCEPT')") == "Pick"
          and lua.eval("eventText('MENU_BACK')") == "Cancel", "KEYS-012 a list open: Select, Pick, Cancel")


@test
def tabs_and_back():
    lua = keys("over(); frame(hud); press('MENU_PAGE_NEXT')")
    check(lua.eval("CpModernHud.view") == "saved", "KEYS-020 E: the next tab")
    lua.execute("frame(hud); press('MENU_PAGE_PREV'); frame(hud); press('MENU_PAGE_PREV')")
    check(lua.eval("CpModernHud.view") == "settings", "KEYS-020 Q: the tab before, round to the last")
    lua.execute("frame(hud); press('MENU_PAGE_NEXT')")
    check(lua.eval("CpModernHud.view") == "course", "KEYS-020 and round from the last to the first")
    lua.execute("frame(hud); press('MENU_BACK')")
    check(lua.eval("me:countCalls('resetCpHud')") == 1, "KEYS-020 Backspace: Courseplay's reset HUD")
    lua.execute("me.spec_combine = {}; hud.callingTruck = me; frame(hud); press('MENU_BACK')")
    check(lua.eval("hud.callingTruck") is None and lua.eval("me:countCalls('resetCpHud')") == 1,
          "KEYS-020 a view that uses it: Cancel")


@test
def esc_clears_and_cancels():
    lua = keys("over(); frame(hud); press('MENU_CANCEL')")
    check(lua.eval("hud.confirmClear == me") and lua.eval("me:countCalls('resetCpCoursesFromGui')") == 0,
          "KEYS-025 Esc where the Clear chip shows: Clear, asking first")
    lua.execute("frame(hud); press('MENU_CANCEL')")
    check(lua.eval("hud.confirmClear") is None and lua.eval("me:countCalls('resetCpCoursesFromGui')") == 0,
          "KEYS-025 Esc in the clear question: Cancel")
    lua.execute("hud.confirmClear = me; frame(hud); press('MENU_BACK')")
    check(lua.eval("hud.confirmClear") is None and lua.eval("me:countCalls('resetCpHud')") == 0,
          "KEYS-025 Backspace in the clear question: Cancel")
    lua.execute("me.spec_combine = {}; hud.callingTruck = me; frame(hud); press('MENU_CANCEL')")
    check(lua.eval("hud.callingTruck") is None, "KEYS-025 Esc in Call truck: Cancel")


@test
def buttons_by_key():
    lua = keys("over(); frame(hud); press('MENU_ACCEPT')")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 1, "KEYS-021 Enter: Start")
    lua.execute("frame(hud); press('MENU_EXTRA_2')")
    check(lua.eval("#GENERATIONS") == 1, "KEYS-021 C: New course")
    lua.execute("frame(hud); press('MENU_EXTRA_1')")
    check(lua.eval("CpModernHud.showMore") is True, "KEYS-021 X: More settings")
    lua.execute("hud.generating = nil; hud.confirmClear = me; frame(hud); press('MENU_ACCEPT')")
    check(lua.eval("me:countCalls('resetCpCoursesFromGui')") == 1, "KEYS-021 Enter in the clear question: Clear")
    lua.execute("hud:showView(CpModernHud.VIEW_SETTINGS); SETTING_SETUPS.global = {{title = 'a', elements = {}}, "
                "{title = 'b', elements = {}}}; frame(hud); press('MENU_EXTRA_2')")
    check(lua.eval("CpModernHud.settingsPage") == "generator", "KEYS-021 C on the Settings tab: the next page")
    lua.execute("frame(hud); press('MENU_EXTRA_2'); frame(hud); press('MENU_EXTRA_1')")
    check(lua.eval("CpModernHud.settingsPage") == "global" and lua.eval("CpModernHud.settingsGroup") == 2,
          "KEYS-021 X: the next group")


@test
def setting_rows_by_key():
    lua = keys("""
        SETTING_SETUPS.vehicle = {makeSection('CP_vehicle_setting_subTitle_course', {'toolOffsetX'}),
                                  makeSection('CP_vehicle_setting_subTitle_multitool', {'convoyDistance', 'startingPoint'})}
        hud:showView(CpModernHud.VIEW_SETTINGS); over(); frame(hud)
        press('MENU_AXIS_UP_DOWN', -1); frame(hud)
    """)
    check(lua.eval("hud.keyRow") == 2, "KEYS-022 down: the first row, not its heading")
    lua.execute("press('MENU_AXIS_UP_DOWN', -1); frame(hud)")
    check(lua.eval("hud.keyRow") == 4, "KEYS-022 down again skips the next heading")
    lua.execute("press('MENU_AXIS_UP_DOWN', 1); frame(hud)")
    check(lua.eval("hud.keyRow") == 2, "KEYS-022 up")
    lua.execute("v0 = me.cpSettings.toolOffsetX:getValue(); press('MENU_AXIS_LEFT_RIGHT', 1); frame(hud)")
    check(lua.eval("me.cpSettings.toolOffsetX:getValue()") == lua.eval("v0") + 0.5, "KEYS-022 right: the next value")
    lua.execute("press('MENU_AXIS_LEFT_RIGHT', -1); frame(hud)")
    check(lua.eval("me.cpSettings.toolOffsetX:getValue()") == lua.eval("v0"), "KEYS-022 left: the one before")
    lua.execute("press('MENU_AXIS_UP_DOWN', -1); press('MENU_AXIS_UP_DOWN', -1); frame(hud)"
                "; press('MENU_ACTIVATE'); frame(hud)")
    check(lua.eval("hud.dropdown ~= nil and hud.dropdown.options[1]") == "nearest", "KEYS-022 Space opens the row's list")
    lua.execute("""
        local n = {}
        for i = 1, 14 do me.cpSettings['x' .. i] = FakeSetting.new({title = 'X' .. i}); table.insert(n, 'x' .. i) end
        SETTING_SETUPS.vehicle = {makeSection('h1', {'toolOffsetX'}), makeSection('h2', n)}
        hud.dropdown = nil; hud.keyRow = nil; frame(hud)
        for i = 1, 14 do press('MENU_AXIS_UP_DOWN', -1); frame(hud) end
    """)
    check(lua.eval("hasDrawnText('X13')") and lua.eval("hud.rowScroll") > 0, "KEYS-022 the selected row is scrolled into view")
    lua.execute("for i = 1, 14 do press('MENU_AXIS_UP_DOWN', 1); frame(hud) end")
    check(lua.eval("hud.rowScroll") == 0 and lua.eval("hasDrawnText(g_i18n:getText('h1'))"), "KEYS-022 with its heading")


@test
def list_by_key():
    lua = keys("over(); frame(hud); clickDrawn(hud, textInRow('Row pattern', '1')); frame(hud)")
    check(lua.eval("hud.dropdown ~= nil"), "KEYS-023 (a list open)")
    lua.execute("press('MENU_AXIS_UP_DOWN', -1); press('MENU_AXIS_UP_DOWN', -1); frame(hud); press('MENU_ACCEPT')")
    check(lua.eval("me.generator.centerMode:getValue()") == 3 and lua.eval("hud.dropdown") is None,
          "KEYS-023 down twice and Enter picks the third")
    lua.execute("frame(hud); clickDrawn(hud, textInRow('Row pattern', '3')); frame(hud); press('MENU_AXIS_UP_DOWN', 1)"
                "; press('MENU_ACTIVATE')")
    check(lua.eval("me.generator.centerMode:getValue()") == 2, "KEYS-023 up and Space picks")
    lua.execute("frame(hud); clickDrawn(hud, textInRow('Row pattern', '2')); frame(hud); press('MENU_BACK')")
    check(lua.eval("hud.dropdown") is None and lua.eval("me:countCalls('resetCpHud')") == 0, "KEYS-023 Backspace closes it")
    lua.execute("frame(hud); clickDrawn(hud, textInRow('Row pattern', '2')); frame(hud); press('MENU_CANCEL')")
    check(lua.eval("hud.dropdown") is None, "KEYS-023 Esc too")


@test
def saved_by_key():
    lua = keys("""
        root = makeStorage()
        local function file(name, width)
            local f = FakeEntry.new(name, false, root, {workWidth = width, x = 150, z = 150}); f.course = fieldCourse({name = name})
            table.insert(root.entries, f); return f
        end
        folderA = FakeEntry.new('Autumn', true, root); table.insert(root.entries, folderA)
        table.insert(folderA.entries, FakeEntry.new('Inner', false, folderA, {workWidth = 6, x = 150, z = 150}))
        a = file('Alpha', 6); b = file('Beta', 6)
        hud:showView(CpModernHud.VIEW_SAVED); over(); frame(hud); frame(hud)
        press('MENU_AXIS_UP_DOWN', -1); frame(hud)
    """)
    check(lua.eval("hud.savedHighlight") == 1, "KEYS-024 down selects the first row")
    lua.execute("press('MENU_ACTIVATE'); frame(hud)")
    check(lua.eval("CpModernHud.savedFolder") == "Autumn", "KEYS-024 Space opens a folder")
    lua.execute("press('MENU_ACTIVATE'); frame(hud)")
    check(lua.eval("CpModernHud.savedFolder") is None, "KEYS-024 Space goes back to all folders")
    lua.execute("press('MENU_AXIS_UP_DOWN', -1); press('MENU_AXIS_UP_DOWN', -1); frame(hud); me.course = nil; press('MENU_EXTRA_1')")
    check(lua.eval("me.course and me.course.name") == "Alpha", "KEYS-024 X loads")
    lua.execute("hud:showView(CpModernHud.VIEW_SAVED); frame(hud); frame(hud); press('MENU_AXIS_UP_DOWN', -1);"
                "press('MENU_AXIS_UP_DOWN', -1); press('MENU_AXIS_UP_DOWN', -1); frame(hud); press('MENU_ACCEPT')")
    check(lua.eval("me.course.name") == "Beta" and lua.eval("me:countCalls('cpStartStopDriver')") == 1, "KEYS-024 Enter: Go")
    lua.execute("hud:showView(CpModernHud.VIEW_SAVED); frame(hud); press('MENU_EXTRA_2')")
    check(lua.eval("DIALOG ~= nil"), "KEYS-024 C saves (asks the name)")
    lua.execute("DIALOG = nil; press('MENU_AXIS_UP_DOWN', -1); press('MENU_AXIS_UP_DOWN', -1); frame(hud); press('MENU_CANCEL'); frame(hud)")
    check(lua.eval("hud.confirmDelete") == "Alpha", "KEYS-024 Esc deletes, asking first")
    lua.execute("press('MENU_BACK'); frame(hud)")
    check(lua.eval("hud.confirmDelete") is None and lua.eval("me:countCalls('resetCpHud')") == 0,
          "KEYS-024 then Backspace cancels")
    lua.execute("press('MENU_CANCEL'); frame(hud); press('MENU_CANCEL'); frame(hud)")
    check(lua.eval("hud.confirmDelete") is None and lua.eval("root:getEntryByName('Alpha') ~= nil"), "KEYS-024 and Esc cancels")
