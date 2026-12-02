"""The panel's frame (docs/specs/panel.md, PANEL): header, status, place, tabs, progress, messages, setting rows,
lists and switches, the saved choices. CpModernHud.lua and CpHudDraw.lua as shipped, on tests/lua/ stand-ins."""
from harness import check, near, runtime, test


def panel(setup=""):
    lua = runtime(panel=True)
    lua.execute("makeStorage()")
    lua.execute(setup)
    return lua


SCENE = """
me = FakeVehicle.new({name = "Fendt 942", x = 0, z = 0})
me.course = fieldCourse({})
me.polygon = square(0, 0, 100)
hud = openPanel(me)
frame(hud)
"""


@test
def header():
    lua = panel(SCENE)
    texts = lua.eval("allTexts()")
    for t in ["CourseCorrect", "8.1.0.3-cc.8", "Fendt 942"]:
        check(lua.eval(f"hasDrawnText('{t}')"), f"PANEL-001 the header shows {t}: {texts}")
    check(lua.eval("findDrawnText('CourseCorrect').bold") is True, "PANEL-001 the title in bold")
    check(lua.eval("findDrawnText('8.1.0.3-cc.8').x > findDrawnText('CourseCorrect').x"), "PANEL-001 the version after it")
    check(lua.eval("findDrawnText('Fendt 942').y < findDrawnText('CourseCorrect').y"), "PANEL-001 the name under them")
    lua.execute("g_Courseplay.currentVersion = nil; frame(hud)")
    check(lua.eval("hasDrawnText('CourseCorrect')") and not lua.eval("hasDrawnText('8.1.0.3-cc.8')"),
          "PANEL-001 without a known version only the title")
    check(lua.eval("clickText(hud, '×')"), "PANEL-001 × is clickable")
    check(lua.eval("me:countCalls('closeCpHud')") == 1, "PANEL-001 × closes the panel (Courseplay's close HUD)")
    lua.execute("frame(hud); hud.dropdown = {id = 'x'}; clickText(hud, '–')")
    check(lua.eval("CpModernHud.minimized") is True and lua.eval("hud.dropdown") is None,
          "PANEL-001 – minimizes, closing an open list")
    lua.execute("frame(hud); clickText(hud, '+')")
    check(lua.eval("CpModernHud.minimized") is False, "PANEL-001 + makes it whole again")


@test
def size_scales_with_ui():
    lua = panel(SCENE)
    check(near(lua.eval("hud.box.w"), 360 / 1920), "PANEL-002 360 px wide on 1920 x 1080")
    lua.execute("g_gameSettings.values.uiScale = 1.5; frame(hud)")
    check(near(lua.eval("hud.box.w"), 540 / 1920), "PANEL-002 scaled with the UI scale")
    check(near(lua.eval("hud:metrics().textSize"), 13 * 1.5 / 1080), "PANEL-002 texts too")


@test
def status_pill():
    lua = panel(SCENE + "g_Courseplay.currentVersion = nil; frame(hud)")
    check(lua.eval("hasDrawnText('Ready')"), f"PANEL-003 the status pill: {lua.eval('allTexts()')}")
    lua.execute("""
        local d = findDrawnText('Ready')
        dot = nil
        for _, o in ipairs(DRAWN) do
            if o.kind == 'overlay' and o.path:find('hudCircle') and o.x < d.x and d.x - o.x < 0.02 and o.w < 0.006
                    and math.abs((o.y + o.h / 2) - (d.y + d.size * 0.36)) < 0.004 then dot = o end
        end
    """)
    check(lua.eval("dot ~= nil and sameColor(dot.color, shown(CpModernHud.C.text))"),
          "PANEL-003 a dot in the status color before it")
    lua.execute("g_infoTextManager.active = {{vehicle = me, text = 'Waiting for an unloader to arrive at the field'}}"
                "; frame(hud)")
    cut = [t for t in lua.eval("drawnTexts()").values() if t.startswith("Waiting")]
    check(len(cut) == 1 and cut[0].endswith("..."), f"PANEL-003 a long status is cut short: {cut}")
    lua.execute("g_Courseplay.currentVersion = '8.1.0.3-cc.8 with a very long build label'; frame(hud)")
    check(not any(t.startswith("Waiting") for t in lua.eval("drawnTexts()").values()),
          "PANEL-003 with less than 70 px of room there is no pill")


STATUS = """
function st(v, status) local text, color = hud:getStatus(v, status or v.status); return text, color end
function stIs(v, text, colorName, status)
    local t, c = st(v, status)
    return t == text and c == CpModernHud.C[colorName]
end
"""


@test
def status_texts():
    lua = panel(SCENE + STATUS)
    check(lua.eval("stIs(me, 'Ready', 'text')"), "PANEL-004 can start: Ready")
    lua.execute("me.course = nil")
    check(lua.eval("stIs(me, 'No course', 'muted')"), "PANEL-004 field work without a course: No course")
    lua.execute("me.jobSetting:setValue(5); me.jobSetting.values = {1, 5}; me.jobSetting:setValue(5)")
    check(lua.eval("stIs(me, \"Can't start\", 'muted')"), "PANEL-004 otherwise: Can't start")
    lua.execute("g_infoTextManager.active = {{vehicle = {}, text = 'not mine'}, {vehicle = me, text = 'Needs fuel'},"
                " {vehicle = me, text = 'second'}}")
    check(lua.eval("stIs(me, 'Needs fuel', 'warn')"), "PANEL-004 an info text of its own, warning color")
    check(lua.eval("hud:getInfoText(me)") == "Needs fuel", "PANEL-005 the first active info text that is its own")
    lua.execute("me.aiActive = true")
    check(lua.eval("stIs(me, 'Other helper active', 'muted')"), "PANEL-004 another helper drives it")
    lua.execute("installAutoDrive(); giveAutoDrive(me, {active = true, marker = 'Farm'})")
    check(lua.eval("stIs(me, 'AutoDrive · Farm', 'accent')"), "PANEL-004 AutoDrive drives it: its first marker")
    lua.execute("me.ad.stateModule.marker = nil")
    check(lua.eval("stIs(me, 'AutoDrive', 'accent')"), "PANEL-004 AutoDrive without a marker name")
    lua.execute("me.cpActive = true")
    check(lua.eval("stIs(me, 'Needs fuel', 'warn')"), "PANEL-004 Courseplay drives: its info text first")
    lua.execute("g_infoTextManager.active = {}; me.jobSetting:setValue(1)")
    check(lua.eval("stIs(me, 'Working · 50%', 'accent', FakeStatus.new({active = true, ix = 50, n = 100}))"),
          "PANEL-004 field work with progress: Working · 50%")
    lua.execute("me.jobSetting:setValue(5)")
    check(lua.eval("stIs(me, 'Working', 'accent', FakeStatus.new({active = true, ix = 50, n = 100}))"),
          "PANEL-004 another job: Working")
    lua.execute("me.recording = true")
    check(lua.eval("stIs(me, 'Recording', 'danger')"), "PANEL-004 the recorder comes first: Recording")
    lua.execute("me.recordingPaused = true")
    check(lua.eval("stIs(me, 'Recording paused', 'warn')"), "PANEL-004 Recording paused")


@test
def place_on_screen():
    lua = panel(SCENE)
    check(near(lua.eval("hud.box.x"), 24 / 1920) and near(lua.eval("hud.box.y + hud.box.h"), 0.78),
          "PANEL-010 by default 24 px from the left, the top at 78 %")
    lua.execute("CpModernHud.posX, CpModernHud.posTop = -0.3, 1.4; frame(hud)")
    check(near(lua.eval("hud.box.x"), 0) and near(lua.eval("hud.box.y + hud.box.h"), 1), "PANEL-010 kept on screen (left, top)")
    lua.execute("CpModernHud.posX, CpModernHud.posTop = 0.99, 0.01; frame(hud)")
    check(near(lua.eval("hud.box.x + hud.box.w"), 1) and near(lua.eval("hud.box.y"), 0),
          "PANEL-010 kept on screen (right, bottom)")


@test
def drag_to_move():
    lua = panel(SCENE)
    lua.execute("""
        x0, y0 = hud.box.x + 0.002, hud.box.y + 0.002
        free = targetAt(hud, x0, y0) == nil
        hud:mouseEvent(x0, y0, true, false, Input.MOUSE_BUTTON_LEFT)
        hud:mouseEvent(x0 + 0.1, y0 + 0.05, false, false, 0)
        movedX, movedTop = CpModernHud.posX, CpModernHud.posTop
        hud:mouseEvent(x0 + 0.1, y0 + 0.05, false, true, Input.MOUSE_BUTTON_LEFT)
        dropped = hud.dragging == nil
        hud:mouseEvent(x0 + 0.2, y0, false, false, 0)
    """)
    check(lua.eval("free") is True, "PANEL-011 (the corner takes no click)")
    check(near(lua.eval("movedX"), 24 / 1920 + 0.1) and near(lua.eval("movedTop"), 0.78 + 0.05),
          "PANEL-011 the panel follows the mouse")
    check(lua.eval("dropped") is True and near(lua.eval("CpModernHud.posX"), 24 / 1920 + 0.1),
          "PANEL-011 releasing the button puts it down")
    lua.execute("other = FakeVehicle.new({name = 'Other'}); hud2 = openPanel(other); frame(hud2)")
    check(near(lua.eval("hud2.box.x"), 24 / 1920 + 0.1), "PANEL-011 the same place for every vehicle")
    lua.execute("""
        CpModernHud.posX = nil; CpModernHud.posTop = nil
        g_Courseplay.globalSettings.isHudMoveable:setValue(false)
        frame(hud); x0, y0 = hud.box.x + 0.002, hud.box.y + 0.002
        hud:mouseEvent(x0, y0, true, false, Input.MOUSE_BUTTON_LEFT)
    """)
    check(lua.eval("hud.dragging") is None, "PANEL-011 HUD moveable off: no dragging")


@test
def tabs():
    lua = panel(SCENE)
    texts = lua.eval("drawnTexts()").values()
    for tab in ["Course", "Saved", "Team", "Fleet", "Settings"]:
        check(tab in texts, f"PANEL-020 the tab {tab}")
    lua.execute("tab = findTextsNamed('Course')[1]")
    check(lua.eval("isClickableDrawn(hud, tab)") is False, "PANEL-020 the shown tab takes no click")
    check(lua.eval("clickText(hud, 'Fleet')") and lua.eval("CpModernHud.view") == "fleet", "PANEL-020 a click shows a tab")
    lua.execute("CpModernHud.minimized = true; frame(hud)")
    check(not lua.eval("hasDrawnText('Fleet')"), "PANEL-020 the minimized panel has no tabs")


@test
def showing_a_tab_resets():
    lua = panel(SCENE)
    lua.execute("""
        hud.dropdown, hud.confirmDelete, hud.callingTruck, hud.lanePicking, hud.peek = {}, 'x', me, 1, me
        hud.savedScroll, hud.rowScroll, hud.fleetScroll, hud.pickScroll = 3, 4, 5, 6
        refreshes = g_Courseplay.courseStorage.refreshes
        hud:showView(CpModernHud.VIEW_FLEET)
    """)
    for field in ["dropdown", "confirmDelete", "callingTruck", "lanePicking", "peek"]:
        check(lua.eval(f"hud.{field}") is None, f"PANEL-021 showing a tab closes {field}")
    for field in ["savedScroll", "rowScroll", "fleetScroll", "pickScroll"]:
        check(lua.eval(f"hud.{field}") == 0, f"PANEL-021 {field} back to the top")
    check(lua.eval("g_Courseplay.courseStorage.refreshes") == lua.eval("refreshes"), "PANEL-021 Fleet: no storage read")
    lua.execute("hud:showView(CpModernHud.VIEW_SAVED)")
    check(lua.eval("g_Courseplay.courseStorage.refreshes") == lua.eval("refreshes") + 1,
          "PANEL-021 showing Saved reads the course storage again")


@test
def same_for_every_vehicle():
    lua = panel(SCENE)
    lua.execute("""
        other = FakeVehicle.new({name = 'Other'}); other.course = fieldCourse({}); other.polygon = square(0, 0, 100)
        hud2 = CpModernHud(other); hud2:openClose(true)
        hud:zoomMap(1); clickText(hud, 'Hide map'); frame(hud); clickText(hud, 'More settings'); frame(hud)
        clickText(hud, '–')
        frame(hud2)
    """)
    check(lua.eval("CpModernHud.minimized") is True and not lua.eval("hasDrawnText('Fleet')"),
          "PANEL-022 minimized for the other vehicle's panel too")
    check(lua.eval("CpModernHud.mapZoomIx") == 2 and lua.eval("CpModernHud.showMap") is False
          and lua.eval("CpModernHud.showMore") is True, "PANEL-022 zoom, map and More settings are the panel's, not the vehicle's")
    lua.execute("CpModernHud.minimized = false; hud:showView(CpModernHud.VIEW_FLEET); frame(hud2)")
    check(lua.eval("hasDrawnText('Fendt 942')"), "PANEL-022 the tab shown too (the Fleet list on the other's panel)")


@test
def progress_and_waypoints():
    lua = panel(SCENE)
    check(lua.eval("hud:getProgress(FakeStatus.new({active = false, ix = 5, n = 10}))") is None,
          "PANEL-030 not driving: no progress")
    check(near(lua.eval("hud:getProgress(FakeStatus.new({active = true, ix = 5, n = 10}))"), 0.5),
          "PANEL-030 the waypoint over the number of waypoints")
    check(lua.eval("hud:getProgress(FakeStatus.new({active = true, ix = 12, n = 10}))") == 1, "PANEL-030 held to 1")
    check(lua.eval("hud:getProgress(FakeStatus.new({active = true, ix = 0, n = 0}))") is None, "PANEL-030 no waypoints")
    check(lua.eval("hud:getWaypointText(FakeStatus.new({active = true, ix = 820, n = 1834}))") == "820/1834",
          "PANEL-031 driving: 820/1834")
    check(lua.eval("hud:getWaypointText(FakeStatus.new({active = false, ix = 820, n = 1834}))") == "--/1834",
          "PANEL-031 not driving: --/1834")
    check(lua.eval("hud:getWaypointText(nil, {numWaypoints = 77})") == "--/77", "PANEL-031 the course's waypoints")
    check(lua.eval("hud:getWaypointText(nil, nil)") == "--/--", "PANEL-031 nothing: --/--")


@test
def finish_time():
    lua = panel(SCENE)
    f = lambda text: lua.eval(f"CpModernHud.finishTimeText({text})")
    check(f("'1h:23m'") == "09:23", "PANEL-032 8:00 plus 1h:23m: 09:23")
    check(f("'12m:5s'") == "08:12" and f("'45s'") == "08:00", "PANEL-032 minutes and seconds")
    lua.execute("g_currentMission.missionInfo.timeScale = 5")
    check(f("'1h:23m'") == "14:55", "PANEL-032 the clock runs at the time scale: 83 min x 5")
    lua.execute("g_currentMission.missionInfo.timeScale = 1; g_currentMission.environment.dayTime = 23.5 * 3600000")
    check(f("'1h:0m'") == "00:30", "PANEL-032 past midnight from 00:00 again")
    check(f("''") is None and f("'soon'") is None and f("nil") is None, "PANEL-032 nothing to read: none")
    lua.execute("g_currentMission.environment.dayTime = 0")
    check(f("CpGuiUtil.getFormatTimeText(4980)") == "01:23", "PANEL-032 reads Courseplay's own time text")
    lua.execute("g_currentMission.environment = nil")
    check(f("'1h:23m'") is None, "PANEL-032 without the game's clock: none")


@test
def progress_line():
    lua = panel(SCENE)
    lua.execute("""
        me.cpActive = true
        st = FakeStatus.new({active = true, ix = 5, n = 10, time = '12m:5s'})
        frame(hud, st)
    """)
    check(lua.eval("hasDrawnText('50% · 5/10 · 12m:5s left · done 08:12')"),
          f"PANEL-033 the progress line: {lua.eval('allTexts()')}")
    lua.execute("st.timeText = ''; frame(hud, st)")
    check(lua.eval("hasDrawnText('50% · 5/10')"), "PANEL-033 without time left")
    lua.execute("st.currentWaypointIx = 10; st.timeText = '1m:0s'; frame(hud, st)")
    check(lua.eval("hasDrawnText('100% · 10/10')"), "PANEL-033 done: no time left shown")
    lua.execute("""
        clearDrawn()
        local m = hud:metrics()
        hud:drawProgress(m, 0.1, 0.5, 0.02, 0.25, FakeStatus.new({active = true, ix = 1, n = 4}), 'A combine with a long name')
        name = drawnContaining('A combine')
    """)
    check(lua.eval("name ~= nil") and lua.eval("getTextWidth(name.size, name.text)") <= lua.eval("hud:metrics().width") * 0.35,
          "PANEL-033 a name in front of the bar, at most 35 % of the width")


@test
def messages():
    lua = panel(SCENE)
    lua.execute("hud:showMessage('Saved: Field 7', false); frame(hud)")
    check(lua.eval("textColorIs('Saved: Field 7', 'muted')"), "PANEL-040 a message shows, muted")
    lua.execute("g_time = g_time + 5900; frame(hud)")
    check(lua.eval("hasDrawnText('Saved: Field 7')"), "PANEL-040 still after 5.9 s")
    lua.execute("g_time = g_time + 200; frame(hud)")
    check(not lua.eval("hasDrawnText('Saved: Field 7')"), "PANEL-040 gone after 6 s")
    lua.execute("hud:showMessage('Could not save', true); frame(hud)")
    check(lua.eval("textColorIs('Could not save', 'danger')"), "PANEL-040 an error in red")
    lua.execute("hud:showMessage(string.rep('word ', 80), false); frame(hud)")
    lines = [t for t in lua.eval("drawnTexts()").values() if t.startswith("word")]
    check(len(lines) == 4 and lines[-1].endswith("..."), f"PANEL-040 at most 4 lines, the last cut short: {len(lines)}")


@test
def open_and_close():
    lua = panel(SCENE)
    lua.execute("""
        hud.dragging, hud.dropdown, hud.mapPan, hud.confirmClear = {}, {}, {}, me
        hud:openClose(true)
    """)
    for field in ["dragging", "dropdown", "mapPan", "confirmClear"]:
        check(lua.eval(f"hud.{field}") is None, f"PANEL-050 opening ends {field}")
    lua.execute("CpModernHud.keysOwner = hud; g_inputBinding:setContext(CpModernHud.INPUT_CONTEXT); hud:openClose(false)")
    check(lua.eval("CpModernHud.keysOwner") is None and lua.eval("g_inputBinding:getContextName()") == "VEHICLE",
          "PANEL-050 closing gives the keys back")
    lua.execute("hud:openClose(true); CpModernHud.keysOwner = hud; g_inputBinding:setContext(CpModernHud.INPUT_CONTEXT)"
                "; hud:delete()")
    check(lua.eval("CpModernHud.keysOwner") is None and lua.eval("hud.isOpen") is False, "PANEL-050 deleting too")


@test
def mouse_only_while_open():
    lua = panel(SCENE)
    lua.execute("mx, my = hud.box.x + 0.01, hud.box.y + 0.01")
    check(lua.eval("hud:isMouseOverArea(mx, my)") is True, "PANEL-051 inside the box: over the panel")
    check(lua.eval("hud:isMouseOverArea(hud.box.x - 0.01, my)") is False, "PANEL-051 outside: not")
    lua.execute("hover(hud, mx, my)")
    check(lua.eval("hud:getIsHovered()") is True, "PANEL-051 hovered with the cursor shown")
    lua.execute("g_inputBinding.showMouse = false")
    check(lua.eval("hud:getIsHovered()") is False, "PANEL-051 not hovered without the cursor")
    check(lua.eval("clickText(hud, 'Fleet')") and lua.eval("CpModernHud.view") == "course",
          "PANEL-051 clicks need the cursor shown")
    lua.execute("g_inputBinding.showMouse = true; hud:openClose(false); hud.mouseX = nil")
    check(lua.eval("hud:isMouseOverArea(mx, my)") is False, "PANEL-051 a closed panel: never over it")
    lua.execute("hud:mouseEvent(mx, my, true, false, Input.MOUSE_BUTTON_LEFT)")
    check(lua.eval("hud.mouseX") is None and lua.eval("hud.dragging") is None, "PANEL-051 a closed panel takes no input")


@test
def setting_rows():
    lua = panel(SCENE)
    lua.execute("ww = me.generator.workWidth; before = ww:getValue(); clickInRow(hud, 'Work width', '+')")
    check(near(lua.eval("ww:getValue()"), lua.eval("before") + 0.1), "PANEL-060 + goes to the next value")
    lua.execute("frame(hud); clickInRow(hud, 'Work width', '-'); clickInRow(hud, 'Work width', '-')")
    check(near(lua.eval("ww:getValue()"), lua.eval("before") - 0.1), "PANEL-060 - to the previous value")
    lua.execute("me.cpSettings.toolOffsetX.disabled = true; showRow(hud, 'Tool offset')")
    check(lua.eval("isClickableDrawn(hud, textInRow('Tool offset', '-'))") is False,
          "PANEL-060 a disabled setting has no buttons")
    check(lua.eval("hasDrawnText(CpBaseHud.automaticText)") and lua.eval("textColorIs(CpBaseHud.automaticText, 'muted')"),
          "PANEL-060 its value muted, a text in its place")


@test
def value_lists():
    lua = panel(SCENE)
    lua.execute("frame(hud); value = textInRow('Row pattern', '1'); clickDrawn(hud, value); frame(hud)")
    check(lua.eval("hud.dropdown ~= nil"), "PANEL-061 a click on the value opens its list")
    check(all(lua.eval(f"#findTextsNamed('{v}') >= 1") for v in ["2", "3", "4", "5"]), "PANEL-061 the values listed")
    lua.execute("clickDrawn(hud, findTextsNamed('4')[#findTextsNamed('4')]); frame(hud)")
    check(lua.eval("me.generator.centerMode:getValue()") == 4 and lua.eval("hud.dropdown") is None,
          "PANEL-061 a click on an option sets it and closes the list")
    lua.execute("me.cpSettings.convoyDistance.visible = true")
    # many values: 9 shown, scrolled so the current one is third, the wheel scrolls
    lua.execute("""
        ww = me.generator.workWidth
        ww.values, ww.texts = {}, {}
        for i = 1, 40 do ww.values[i] = i; ww.texts[i] = i .. ' m' end
        ww.current = 20
        frame(hud); clickDrawn(hud, textInRow('Work width', '20 m')); frame(hud)
        d = hud.dropdown
    """)
    check(lua.eval("d.scroll") == 17, "PANEL-061 opened so the current one is the third shown")
    shown = [t for t in lua.eval("drawnTexts()").values() if t.endswith(" m") and t[:-2].isdigit()]
    check(len(shown) == 10, f"PANEL-061 9 options shown (and the row's value): {len(shown)}")
    lua.execute("wheelAt(hud, d.box.x + 0.01, d.box.y + 0.01, false); frame(hud)")
    check(lua.eval("hud.dropdown.scroll") == 18, "PANEL-061 the mouse wheel scrolls the list")
    lua.execute("clickDrawn(hud, textInRow('Work width', '20 m')); frame(hud)")
    check(lua.eval("hud.dropdown") is None, "PANEL-061 a click on the value again closes it")
    lua.execute("clickDrawn(hud, textInRow('Work width', '20 m')); frame(hud)"
                "; hud:mouseEvent(hud.box.x + 0.002, hud.box.y + 0.002, true, false, Input.MOUSE_BUTTON_LEFT)")
    check(lua.eval("hud.dropdown") is None, "PANEL-061 a click elsewhere closes it")
    lua.execute("clickDrawn(hud, textInRow('Work width', '20 m')); frame(hud); CpModernHud.view = 'fleet'; frame(hud)")
    check(lua.eval("hud.dropdown") is None, "PANEL-061 its row not drawn any more: closed")
    lua.execute("ww.values, ww.texts, ww.current = {}, {}, 1; for i = 1, 61 do ww.values[i] = i; ww.texts[i] = i .. ' m' end"
                "; CpModernHud.view = 'course'; frame(hud); clickDrawn(hud, textInRow('Work width', '1 m'))")
    check(lua.eval("hud.dropdown") is None, "PANEL-061 more than 60 values: no list")


@test
def rows_while_driving():
    lua = panel(SCENE)
    lua.execute("me.aiActive = true; frame(hud)")
    check(lua.eval("hasDrawnText('Work width')") and lua.eval("isClickableDrawn(hud, textInRow('Work width', '+'))") is False,
          "PANEL-062 a helper drives: the work width can't change")
    check(lua.eval("textColorIs('6.0 m', 'muted')"), "PANEL-062 drawn muted")
    lua.execute("showRow(hud, 'Tool offset')")
    check(lua.eval("isClickableDrawn(hud, textInRow('Tool offset', '+'))") is True,
          "PANEL-062 the tool offset is live: it can")


@test
def rows_scroll():
    lua = panel(SCENE)
    lua.execute("clickText(hud, 'More settings'); frame(hud)")
    minus = lua.eval("#findTextsNamed('-')")
    check(minus == 7, f"PANEL-063 the Course tab shows 7 rows at once: {minus}")
    lua.execute("""
        first = textInRow('Work width', '-')
        hud.dropdown = {id = 'x'}
        wheelAt(hud, first.x, first.y + 0.002, false); frame(hud)
    """)
    check(lua.eval("hud.rowScroll") == 1 and not lua.eval("hasDrawnText('Work width')"), "PANEL-063 the wheel scrolls")
    check(lua.eval("hud.dropdown") is None, "PANEL-063 scrolling closes an open list")
    lua.execute("""
        bar = nil
        for _, o in ipairs(DRAWN) do
            if o.kind == 'overlay' and o.w < 4 / 1920 and o.h > 0.05 and sameColor(o.color, shown(CpModernHud.C.muted)) then bar = o end
        end
    """)
    check(lua.eval("bar ~= nil"), "PANEL-063 a thin bar shows where")
    lua.execute("""
        me.course = nil; me.generator.multiTools:setValue(2)
        local getTeamRows = hud.getTeamRows
        hud.getTeamRows = function(self, ...)
            local rows = getTeamRows(self, ...)
            for i = 1, 4 do table.insert(rows, self:settingRow(FakeSetting.new({title = 'Extra ' .. i, values = {1, 2}}))) end
            return rows
        end
        hud:showView(CpModernHud.VIEW_TEAM); frame(hud)
    """)
    check(lua.eval("#findTextsNamed('-')") == 4, "PANEL-063 the Team tab shows 4 rows at once")


@test
def long_values_smaller():
    lua = panel(SCENE)
    lua.execute("me.generator.centerMode.texts[1] = 'Racetrack pattern'; frame(hud)")
    d = lua.eval("findDrawnText('Racetrack pattern')")
    size = lua.eval("hud:metrics().textSize")
    check(d is not None and size * 0.75 < d["size"] < size, "PANEL-064 a long value is drawn smaller")
    lua.execute("me.generator.centerMode.texts[1] = 'A very long value text for a row'; frame(hud)")
    d = lua.eval("drawnContaining('A very')")
    check(near(d["size"], size * 0.75) and d["text"].endswith("..."), "PANEL-064 not below three quarters, then cut")


@test
def heading_rows():
    lua = panel(SCENE)
    lua.execute("""
        SETTING_SETUPS.vehicle = {makeSection('CP_vehicle_setting_subTitle_course', {'toolOffsetX'}),
                                  makeSection('CP_vehicle_setting_subTitle_multitool', {'convoyDistance'})}
        hud:showView(CpModernHud.VIEW_SETTINGS); frame(hud)
        title = g_i18n:getText('CP_vehicle_setting_subTitle_course')
    """)
    check(lua.eval("hasDrawnText(title)") and lua.eval("textColorIs(title, 'accent')"),
          "PANEL-065 a section heading: its title in green")
    check(lua.eval("textInRow(title, '-')") is None, "PANEL-065 without buttons")


@test
def switches():
    lua = panel(SCENE)
    first, last = "First", "Last"
    lua.execute("sp = me.cpSettings.startingPoint; sel = textInRow('Start at', 'Nearest')")
    check(lua.eval("isClickableDrawn(hud, sel)") is False, "PANEL-070 the selected option takes no click")
    check(lua.eval(f"clickInRow(hud, 'Start at', '{last}')") and lua.eval("sp:getValue()") == 3,
          "PANEL-070 a click selects another (the setting's value)")
    lua.execute("me.aiActive = true; frame(hud)")
    check(lua.eval(f"isClickableDrawn(hud, textInRow('Start at', '{first}'))") is False,
          "PANEL-070 a disabled switch takes no click")
    lua.execute("me.aiActive = false; sp.disabled = true; frame(hud)")
    check(lua.eval(f"isClickableDrawn(hud, textInRow('Start at', '{first}'))") is False,
          "PANEL-070 disabled while the setting is")


@test
def saved_choices():
    lua = panel(SCENE)
    lua.execute("""
        SAVED = {}
        file = {setValue = function(_, key, value) SAVED[key] = value end,
                getValue = function(_, key, default) if LOADED[key] ~= nil then return LOADED[key] end return default end}
        CpModernHud.minimized, CpModernHud.startOnArrival, CpModernHud.showMap = true, false, false
        CpModernHud.saveToXmlFile(file, 'Courseplay.')
    """)
    check(lua.eval("SAVED['Courseplay.ModernHud#posX']") is None, "PANEL-080 the place only once the panel was moved")
    check(lua.eval("SAVED['Courseplay.ModernHud#minimized']") is True and
          lua.eval("SAVED['Courseplay.ModernHud#startOnArrival']") is False and
          lua.eval("SAVED['Courseplay.ModernHud#showMap']") is False, "PANEL-080 minimized, on arrival, map saved")
    lua.execute("CpModernHud.posX, CpModernHud.posTop = 0.3, 0.6; CpModernHud.saveToXmlFile(file, 'Courseplay.')")
    check(lua.eval("SAVED['Courseplay.ModernHud#posX']") == 0.3 and lua.eval("SAVED['Courseplay.ModernHud#posTop']") == 0.6,
          "PANEL-080 the place once moved")
    lua.execute("LOADED = {}; CpModernHud.loadFromXmlFile(file, 'Courseplay.')")
    check(lua.eval("CpModernHud.minimized") is False and lua.eval("CpModernHud.startOnArrival") is True
          and lua.eval("CpModernHud.showMap") is True and lua.eval("CpModernHud.posX") is None,
          "PANEL-080 the defaults: not minimized, start on arrival, map shown, the default place")
    lua.execute("LOADED = SAVED; CpModernHud.loadFromXmlFile(file, 'Courseplay.')")
    check(lua.eval("CpModernHud.posX") == 0.3 and lua.eval("CpModernHud.minimized") is True
          and lua.eval("CpModernHud.showMap") is False and lua.eval("CpModernHud.startOnArrival") is False,
          "PANEL-080 read back")
    lua.execute("""
        REG = {}
        CpModernHud.registerXmlSchema({register = function(_, t, key) REG[key] = t end}, 'Courseplay.')
    """)
    check(lua.eval("REG['Courseplay.ModernHud#posX']") == "FLOAT" and lua.eval("REG['Courseplay.ModernHud#showMap']") == "BOOL"
          and lua.eval("REG['Courseplay.ModernHud#startOnArrival']") == "BOOL", "PANEL-080 registered under ModernHud")
