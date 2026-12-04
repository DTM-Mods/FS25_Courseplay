"""Course tab (docs/specs/course.md, COURSE): the course on the map, what is in it, its settings, the buttons, the
helper jobs and the minimized panel. CpModernHud.lua and CpHudDraw.lua as shipped, on tests/lua/ stand-ins."""
from harness import CONSTS, TEXTS_EN, check, near, runtime, test


def panel(setup=""):
    lua = runtime(panel=True)
    lua.execute("makeStorage()")
    lua.execute(setup)
    return lua


SCENE = """
g_time = 100000
me = FakeVehicle.new({name = "Fendt 942", x = 0, z = 0})
me.course = fieldCourse({})
me.polygon = square(0, 0, 100)
hud = openPanel(me)
frame(hud)
"""

HELPERS = """
local function num(v) return FakeSetting.new({values = {v}, value = v, title = 'n' .. v}) end
me.cpSettings.baleCollectorOffset.title = 'Bale offset'
me.cpSettings.levelerHeightOffset.title = 'Leveler height'
me.cpSettings.bunkerSiloWorkWidth.title = 'Silo work width'
me.cpSettings.loadingShovelHeightOffset.title = 'Shovel height'
me.cpSettings.fullThreshold.title = 'Full threshold'
me.cpSettings.combineOffsetX.title = 'Offset x'
me.cpSettings.combineOffsetZ.title = 'Offset z'
function me:getCpBaleFinderJobParameters() return {baleWrapType = FakeSetting.new({title = 'Wrap type'})} end
stopCompacted = FakeSetting.new({title = 'Stop compacted', value = true})
function me:getCpBunkerSiloWorkerJobParameters()
    return {drivingForwardsIntoSilo = FakeSetting.new({title = 'Forwards into silo'}),
            waitAtParkPosition = FakeSetting.new({title = 'Wait at park'}), stopWithCompactedSilo = stopCompacted}
end
unloaderParams = {unloadTarget = FakeSetting.new({title = 'Unload target'})}
function me:getCpCombineUnloaderJobParameters() return unloaderParams end
function job(value) me.jobValues = {1, 2, 3, 4, 5}; me.jobSetting.values = me.jobValues; me.jobSetting:setValue(value) end
"""


@test
def job_shown():
    lua = panel(SCENE + HELPERS)
    check(lua.eval("hasDrawnText('Work width')"), "COURSE-001 field work: its settings")
    for value, key in [(2, "bales"), (3, "bunkerSilo"), (4, "siloLoader"), (5, "unloader")]:
        lua.execute(f"job({value}); frame(hud)")
        text = TEXTS_EN["CP_cc_info_" + key]
        check(lua.eval(f"drawnContaining({text[:25]!r}) ~= nil"), f"COURSE-001 {key}: what the job does")
        check(not lua.eval("hasDrawnText('Work width')"), f"COURSE-001 {key}: not the field work settings")


@test
def job_switch():
    lua = panel(SCENE + HELPERS)
    check(not lua.eval("hasDrawnText('Field work')"), "COURSE-002 one job: no switch")
    lua.execute("job(1); me.jobSetting.texts = {'a', 'b', 'c', 'd', 'e'}; frame(hud)")
    for name in ["Field work", "Bales", "Silo", "Loader", "Unloader"]:
        check(lua.eval(f"hasDrawnText('{name}') or drawnContaining('{name[:4]}') ~= nil"), f"COURSE-002 the job {name}")
    check(lua.eval("clickText(hud, 'Bales')") and lua.eval("me.jobSetting:getValue()") == 2,
          "COURSE-002 a click selects it in Courseplay's HUD setting")
    lua.execute("me.jobSetting.values = {1, 6}; me.jobSetting.texts = {'x', 'Street'}; me.jobSetting:setValue(1); frame(hud)")
    check(lua.eval("hasDrawnText('Street')"), "COURSE-002 any other job: the setting's own text")
    lua.execute("me.aiActive = true; frame(hud)")
    check(not lua.eval("hasDrawnText('Street')"), "COURSE-002 not while a helper drives")


COURSE = """
-- a course: headland (5 waypoints), a connecting path, row 1 (start at the headland), a turn, row 2, a turn, row 3
function wp(x, z, o) o = o or {}; o.x, o.z = x, z; return o end
c = FakeCourse.new({workWidth = 6, headlands = 1, length = 1234, multiTools = 1, waypoints = {
    wp(0, 0, {headland = 1}), wp(100, 0, {headland = 1}), wp(100, 100, {headland = 1}), wp(0, 100, {headland = 1}),
    wp(0, 1, {headland = 1}),
    wp(5, 5, {connecting = true}),
    wp(10, 10, {rowStart = true}), wp(10, 50), wp(10, 90, {rowEnd = true}),
    wp(16, 90, {rowStart = true}), wp(16, 10, {rowEnd = true}),
    wp(22, 10, {rowStart = true}), wp(22, 90, {rowEnd = true}),
}})
"""


@test
def parts_and_numbers():
    lua = panel(SCENE + COURSE)
    lua.execute("info = hud:getCourseInfo(me, c)")
    parts = "".join(w["t"] for w in lua.eval("info.plotCourse.waypoints").values())
    check(parts == "HHHHHCCRRTRTR", f"COURSE-010 headland, connecting, row start from the headland, rows, turns: {parts}")
    check(lua.eval("info.rows") == 3 and lua.eval("info.turns") == 2, "COURSE-011 3 rows, 2 turns")
    check(near(lua.eval("info.workLength"), 100 + 100 + 100 + 99 + 40 + 40 + 80 + 80),
          "COURSE-011 the working length is the headland and row parts")
    check(lua.eval("info.length") == 1234 and lua.eval("info.headlands") == 1 and lua.eval("info.workWidth") == 6,
          "COURSE-011 the course's own length, headlands, work width")
    check(lua.eval("hud:getCourseInfo(me, c) == info"), "COURSE-011 kept while the course is the same")
    lua.execute("table.insert(c.waypoints, setmetatable({x = 1, z = 1}, getmetatable(c.waypoints[1])))")
    check(lua.eval("hud:getCourseInfo(me, c) ~= info"), "COURSE-011 worked out again when the waypoints change")


@test
def field_outline():
    lua = panel(SCENE + COURSE)
    lua.execute("me.polygon = square(50, 50, 120); info = hud:getCourseInfo(me, c)")
    check(lua.eval("info.plotCourse.outline == me.polygon") and near(lua.eval("info.area"), 14400),
          "COURSE-012 the field Courseplay detected, the area from it")
    lua.execute("me.polygon = square(50, 75, 60); hud.courseInfo = nil; info = hud:getCourseInfo(me, c)")
    check(lua.eval("info.plotCourse.outline") is None and lua.eval("info.area") is None,
          "COURSE-012 under 70 % of the waypoints inside: no outline")
    lua.execute("me.polygon = nil; hud.courseInfo = nil; info = hud:getCourseInfo(me, c)")
    check(lua.eval("#info.othersOutline") == 5 and near(lua.eval("info.othersMargin"), 3),
          "COURSE-013 without an outline: the outermost headland run, half the work width round it")


@test
def field_outline_share():
    lua = panel(SCENE)
    lua.execute("""
        -- n waypoints in a row along x = 0..n-1, at z = 0; the field covers x < inside
        function line(n)
            local list = {}
            for i = 1, n do list[i] = {x = i - 1, z = 0} end
            return FakeCourse.new({waypoints = list, workWidth = 6})
        end
        function outlineWith(n, inside)
            me.polygon = {{x = -1, z = -1}, {x = inside - 0.5, z = -1}, {x = inside - 0.5, z = 1}, {x = -1, z = 1}}
            hud.courseInfo = nil
            return hud:getCourseInfo(me, line(n)).plotCourse.outline ~= nil
        end
    """)
    check(lua.eval("outlineWith(10, 7)") is True, "COURSE-012 7 of 10 waypoints inside (70 %): the outline")
    check(lua.eval("outlineWith(10, 6)") is False, "COURSE-012 6 of 10 waypoints inside (60 %): no outline")
    lua.execute("""
        -- 100 waypoints: the ones looked at (every fifth: 1, 6, 11...) inside the field or off it, the others the other
        function sampled(lookedAtInside)
            local list = {}
            for i = 1, 100 do
                local lookedAt = (i - 1) % 5 == 0
                list[i] = {x = i, z = (lookedAt == lookedAtInside) and 0 or 500}
            end
            me.polygon = square(50, 0, 120)
            hud.courseInfo = nil
            return hud:getCourseInfo(me, FakeCourse.new({waypoints = list, workWidth = 6})).plotCourse.outline ~= nil
        end
    """)
    check(lua.eval("sampled(false)") is False and lua.eval("sampled(true)") is True,
          "COURSE-012 about 20 waypoints spread evenly over the course are looked at (every fifth of 100), not all")


@test
def headland_outline_longest_run():
    lua = panel(SCENE)
    lua.execute("""
        function wp(x, z, o) o = o or {}; o.x, o.z = x, z; return o end
        -- an island's headland (3 waypoints of headland 1) before the field's own (5 of them)
        c = FakeCourse.new({workWidth = 4, headlands = 1, waypoints = {
            wp(40, 40, {headland = 1}), wp(45, 40, {headland = 1}), wp(45, 45, {headland = 1}),
            wp(30, 30, {connecting = true}),
            wp(0, 0, {headland = 1}), wp(100, 0, {headland = 1}), wp(100, 100, {headland = 1}),
            wp(0, 100, {headland = 1}), wp(0, 1, {headland = 1}),
            wp(10, 10, {rowStart = true}), wp(10, 90, {rowEnd = true}),
        }})
        me.polygon = nil
        hud.courseInfo = nil
        info = hud:getCourseInfo(me, c)
    """)
    check(lua.eval("#info.othersOutline") == 5 and lua.eval("info.othersOutline[2].x") == 100,
          "COURSE-013 the longest unbroken run of the outermost headland, not the first one")
    check(near(lua.eval("info.othersMargin"), 2), "COURSE-013 half the work width round it")


@test
def summary_and_details():
    lua = panel(SCENE)
    check(lua.eval("hasDrawnText('1.0 ha · 1 headland · 4 rows · 2.5 km')"), f"COURSE-014 {lua.eval('allTexts()')}")
    summary = lambda h, r: lua.eval(f"hud:getSummary({{headlands = {h}, rows = {r}, length = 2500}})")
    check(summary(1, 1) == "1 headland · 1 row · 2.5 km", f"COURSE-017 one headland, one row: {summary(1, 1)}")
    check(summary(2, 24) == "2 headlands · 24 rows · 2.5 km", f"COURSE-017 more: plural {summary(2, 24)}")
    check(summary(0, 3) == "0 headlands · 3 rows · 2.5 km", f"COURSE-017 none: plural {summary(0, 3)}")
    lua.execute("me.polygon = nil; hud.courseInfo = nil; frame(hud)")
    check(lua.eval("hasDrawnText('1 headland · 4 rows · 2.5 km')"), "COURSE-014 without an outline")
    check(not lua.eval("hasDrawnText('Turns')"), "COURSE-014 details hidden at first")
    lua.execute("clickText(hud, '1 headland · 4 rows · 2.5 km'); me.polygon = square(0, 0, 100); hud.courseInfo = nil;"
                "me.cpActive = true; frame(hud, FakeStatus.new({active = true, ix = 3, n = 17, time = '1h:5m'}))")
    check(lua.eval("CpModernHud.showDetails") is True, "COURSE-014 a click shows the details")
    labels = ["Course", "Waypoint", "Time left", "Done at", "Area", "Length", "Working", "Headlands", "Rows", "Turns",
              "Work width"]
    details = [d[1] for d in lua.eval("hud:getDetails(hud.courseInfo, FakeStatus.new({active = true, ix = 3, n = 17,"
                                      " time = '1h:5m'}))").values()]
    check(details == labels, f"COURSE-015 the details in order: {details}")
    values = {d[1]: d[2] for d in lua.eval("hud:getDetails(hud.courseInfo, FakeStatus.new({active = true, ix = 3,"
                                           " n = 17, time = '1h:5m'}))").values()}
    check(values["Course"] == "Field 7" and values["Waypoint"] == "3/17" and values["Done at"] == "09:05"
          and values["Area"] == "1.00 ha" and values["Length"] == "2.5 km" and values["Work width"] == "6.0 m"
          and values["Turns"] == "3", f"COURSE-015 the values: {values}")
    lua.execute("me.course.multiTools = 2; hud.courseInfo = nil")
    details = [d[1] for d in lua.eval("hud:getDetails(hud:getCourseInfo(me, me.course), FakeStatus.new())").values()]
    check(details[-1] == "Vehicles" and "Time left" not in details, "COURSE-015 Vehicles with more than one; no time not driving")
    lua.execute("me.course.name = ''; hud.courseInfo = nil")
    details = [d[1] for d in lua.eval("hud:getDetails(hud:getCourseInfo(me, me.course), FakeStatus.new())").values()]
    check(details[0] == "Waypoint", "COURSE-015 no Course line without a name")


@test
def settings_changed_warning():
    lua = panel(SCENE)
    warning = "Settings changed: New course makes the course with them"
    check(not lua.eval(f"hasDrawnText('{warning}')"), "COURSE-016 no warning at first")
    lua.execute("me.generator.centerMode:setValue(3); frame(hud)")
    check(lua.eval(f"hasDrawnText('{warning}')") and lua.eval(f"textColorIs('{warning}', 'warn')"),
          "COURSE-016 a changed setting: the warning")
    check(lua.eval("textColorIs('New course', 'white')"), "COURSE-016 New course turns green (white on green)")
    lua.execute("me.cpActive = true; frame(hud)")
    check(not lua.eval(f"hasDrawnText('{warning}')"), "COURSE-016 not while Courseplay drives")
    lua.execute("me.cpActive = false; me.course = fieldCourse({}); frame(hud)")
    check(not lua.eval(f"hasDrawnText('{warning}')"), "COURSE-016 a new course is the new starting point")


@test
def setting_rows_order():
    lua = panel(SCENE + "g_Courseplay.globalSettings.expertModeActive:setValue(false)")
    lua.execute("me.generator.manualRowAngleDeg.visible = false; me.generator.rowOverlapPercent.title = 'Row overlap'"
                "; me.generator.multiTools.visible = true; frame(hud)")
    order = [t for t in lua.eval("drawnTexts()").values() if t in
             ["Work width", "Vehicles", "Field margin", "Row overlap", "Headlands", "Row pattern", "Row direction",
              "Row angle", "Tool offset", "Lane offset"]]
    check(order == ["Work width", "Vehicles", "Field margin", "Row overlap", "Headlands", "Row pattern", "Row direction"],
          f"COURSE-020 the rows in order: {order}")
    lua.execute("showRow(hud, 'Lane offset')")
    check(lua.eval("hasDrawnText('Tool offset') and hasDrawnText('Lane offset')"), "COURSE-020 then tool and lane offset")
    lua.execute("me.generator.multiTools.visible = false; hud.rowScroll = 0; frame(hud)")
    check(not lua.eval("hasDrawnText('Vehicles')"), "COURSE-020 Vehicles only when Courseplay shows multiple tools")
    lua.execute("me.generator.manualRowAngleDeg.visible = true; me.generator.multiTools.visible = false;"
                "me.generator.fieldMargin.visible = false; hud.rowScroll = 0; frame(hud)")
    check(lua.eval("hasDrawnText('Field margin')"), "COURSE-020 Field margin always, also hidden outside expert mode")
    check(lua.eval("hasDrawnText('Row angle')"), "COURSE-020 Row angle when Courseplay shows it")
    check(not lua.eval("hasDrawnText('Start on')"), "COURSE-020 the others only with More settings")
    lua.execute("clickText(hud, 'More settings'); showRow(hud, 'Sharpen corners')")
    check(lua.eval("hasDrawnText('Sharpen corners')"), "COURSE-020 More settings adds the others")
    check(lua.eval("hasDrawnText('Fewer settings')"), "COURSE-023 and becomes Fewer settings")


@test
def headlands_row():
    lua = panel(SCENE)
    check(lua.eval("hasDrawnText('auto · 42 m (7)')"), "COURSE-021 automatic: auto · 42 m (7)")
    lua.execute("hw = me.generator.headlandWidth; clickInRow(hud, 'Headlands', '+')")
    check(lua.eval("hw:getValue()") == 45, "COURSE-021 + changes the headland width")
    lua.execute("me.generator.workWidth:setValue(12); me.generator.multiTools:setValue(2); hw:setValue(40); frame(hud)")
    check(lua.eval("hasDrawnText('auto · 48 m (2 each)')"), "COURSE-021 a team: auto · 48 m (2 each)")
    lua.execute("row = hud:getHeadlandsRow(me)")
    check(lua.eval("row.options[1]") == "Set the number" and lua.eval("row.options[2]") == "10 m",
          "COURSE-021 the list: Set the number, then the widths")
    check(lua.eval("row.current") == lua.eval("hw.current + 1"), "COURSE-021 the current width marked")
    lua.execute("row.select(3)")
    check(lua.eval("hw:getValue()") == 15, "COURSE-021 picking a width sets it")
    lua.execute("row.select(1)")
    check(lua.eval("me.generator.automaticHeadlands:getValue()") is False, "COURSE-021 Set the number: manual")
    lua.execute("me.generator.numberOfHeadlands:setValue(3); row = hud:getHeadlandsRow(me); frame(hud)")
    check(lua.eval("row.value") == "3" and lua.eval("row.options[1]") == "Automatic (by width)",
          "COURSE-021 manual: the number, its list starts with Automatic (by width)")
    lua.execute("row.select(5)")
    check(lua.eval("me.generator.numberOfHeadlands:getValue()") == 3, "COURSE-021 picking a number sets it (index 5: 3)")
    lua.execute("row.select(1)")
    check(lua.eval("me.generator.automaticHeadlands:getValue()") is True, "COURSE-021 Automatic switches it on")


@test
def plow_offset():
    lua = panel(SCENE)
    lua.execute("""
        Plow = {}
        plows = {{name = 'p1'}, {name = 'p2'}}
        AIUtil = {getAllChildVehiclesWithSpecialization = function(v, spec) return spec == Plow and plows or {} end}
        MADE = 0
        PlowController = function(vehicle, implement)
            MADE = MADE + 1
            return {getAutomaticXOffset = function() return implement.offset end}
        end
        plows[1].offset, plows[2].offset = 0.5, 0.9
        me.cpSettings.toolOffsetX.disabled = true
    """)
    check(lua.eval("hud:getAutomaticOffsetText(me)") == "auto · 1.4 m", "COURSE-022 the plows' offsets added up")
    lua.execute("hud:getAutomaticOffsetText(me)")
    check(lua.eval("MADE") == 2, "COURSE-022 one plow controller per plow, kept")
    lua.execute("plows[2].offset = nil")
    check(lua.eval("hud:getAutomaticOffsetText(me)") == "auto", "COURSE-022 a turning plow half way round: automatic")
    lua.execute("plows = {}")
    check(lua.eval("hud:getAutomaticOffsetText(me)") == "auto", "COURSE-022 no plow: automatic")
    lua.execute("plows = {{offset = 1.25}}; showRow(hud, 'Tool offset')")
    check(lua.eval("hasDrawnText('auto · 1.2 m')") or lua.eval("hasDrawnText('auto · 1.3 m')"),
          "COURSE-022 the tool offset row shows it")


@test
def more_settings_toggle():
    lua = panel(SCENE)
    lua.execute("hud.rowScroll = 2; hud.dropdown = {id = 'x'}; frame(hud); clickText(hud, 'More settings')")
    check(lua.eval("CpModernHud.showMore") is True and lua.eval("hud.rowScroll") == 0 and lua.eval("hud.dropdown") is None,
          "COURSE-023 More settings: shown, rows back to the top, list closed")
    lua.execute("frame(hud); clickText(hud, 'Fewer settings')")
    check(lua.eval("CpModernHud.showMore") is False, "COURSE-023 Fewer settings hides them")


@test
def start_at_and_lines():
    lua = panel(SCENE)
    first = CONSTS["START_AT_FIRST_POINT"]
    lua.execute("clickInRow(hud, 'Start at', 'First')")
    check(lua.eval("me.cpSettings.startingPoint:getValue()") == first, "COURSE-024 First sets Courseplay's starting point")
    lua.execute("frame(hud); clickInRow(hud, 'Start at', 'Nearest')")
    check(lua.eval("me.cpSettings.startingPoint:getValue()") == CONSTS["START_AT_NEAREST_POINT"], "COURSE-024 Nearest")
    check(not lua.eval("hasDrawnText('On arrival')"), "COURSE-025 without AutoDrive: no On arrival")
    lua.execute("installAutoDrive(); giveAutoDrive(me); frame(hud)")
    check(lua.eval("hasDrawnText('On arrival')") and lua.eval("hasDrawnText('Stay')"), "COURSE-025 with AutoDrive: Start / Stay")
    lua.execute("clickInRow(hud, 'On arrival', 'Stay')")
    check(lua.eval("CpModernHud.startOnArrival") is False, "COURSE-025 Stay")
    lua.execute("me.aiActive = true; frame(hud)")
    check(lua.eval("clickInRow(hud, 'Course lines', 'All')") and
          lua.eval("me.cpSettings.showCourse:getValue()") == CONSTS["SHOW_COURSE_ALL"],
          "COURSE-026 Course lines: All, also while a helper drives")
    for label, const in [("Off", "SHOW_COURSE_DEACTIVATED"), ("Ends", "SHOW_COURSE_START_STOP"),
                         ("Near", "SHOW_COURSE_AROUND_CURRENT_WP")]:
        lua.execute(f"frame(hud); clickInRow(hud, 'Course lines', '{label}')")
        check(lua.eval("me.cpSettings.showCourse:getValue()") == CONSTS[const], f"COURSE-026 {label}")
    lua.execute("me.aiActive = false; me.course = nil; frame(hud)")
    check(not lua.eval("hasDrawnText('Course lines')"), "COURSE-026 only with a course")
    check(lua.eval("isClickableDrawn(hud, textInRow('Start at', 'First'))"), "COURSE-024 (no helper: Start at works)")
    lua.execute("me.aiActive = true; frame(hud)")
    check(not lua.eval("isClickableDrawn(hud, textInRow('Start at', 'First'))"), "COURSE-024 not while a helper drives")


@test
def bottom_buttons():
    lua = panel(SCENE)
    check(lua.eval("isClickable(hud, 'New course') and isClickable(hud, 'Start')"), "COURSE-030 New course, Start")
    lua.execute("me.course = nil; frame(hud)")
    check(lua.eval("hasDrawnText('Make course')"), "COURSE-030 no course: Make course")
    check(not lua.eval("isClickable(hud, 'Start')"), "COURSE-030 Start only when Courseplay can start")
    lua.execute("me.canFieldWork = false; frame(hud)")
    check(not lua.eval("isClickable(hud, 'Make course')"), "COURSE-030 no field implement: grayed")
    lua.execute("me.canFieldWork = true; me.course = fieldCourse({}); frame(hud); clickText(hud, 'New course'); frame(hud)")
    check(not lua.eval("isClickable(hud, 'New course')"), "COURSE-030 not while a course is being made")
    lua.execute("me.aiActive = true; frame(hud)")
    check(lua.eval("hasDrawnText('Stop helper')") and not lua.eval("isClickable(hud, 'New course')"),
          "COURSE-030 another helper: Stop helper, New course grayed")
    lua.execute("clickText(hud, 'Stop helper')")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 1, "COURSE-030 Stop helper stops it")
    lua.execute("installAutoDrive(); giveAutoDrive(me, {active = true}); frame(hud)")
    check(lua.eval("hasDrawnText('Stop AutoDrive')"), "COURSE-030 AutoDrive drives: Stop AutoDrive")
    lua.execute("me.cpActive = true; frame(hud)")
    check(lua.eval("hasDrawnText('Stop')") and not lua.eval("hasDrawnText('New course')"),
          "COURSE-030 Courseplay drives: Stop, no left button")
    lua.execute("clickText(hud, 'Stop')")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 2, "COURSE-030 Stop stops Courseplay")
    lua.execute("me.cpActive = false; me.aiActive = false; me.ad = nil; frame(hud); clickText(hud, 'Start')")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 3 and lua.eval("me.calls[#me.calls][2]") is True,
          "COURSE-030 Start starts Courseplay (as its HUD does)")


@test
def new_course():
    lua = panel(SCENE)
    lua.execute("me:setPosition(12, -7); clickText(hud, 'New course')")
    check(lua.eval("#GENERATIONS") == 1, "COURSE-031 New course asks Courseplay's generator")
    g = lua.eval("GENERATIONS[1]")
    check(g["position"]["x"] == 12 and g["position"]["z"] == -7 and lua.eval("GENERATIONS[1].settings == me.generator"),
          "COURSE-031 for where the vehicle stands, with its settings")
    lua.execute("frame(hud)")
    check(lua.eval("hasDrawnText('Finding the field and making the course...')"), "COURSE-031 meanwhile the map's place says so")
    lua.execute("hud:generateCourse(me)")
    check(lua.eval("#GENERATIONS") == 1, "COURSE-031 a second click while one is being made does nothing")
    lua.execute("g_time = g_time + 20001; hud:generateCourse(me)")
    check(lua.eval("#GENERATIONS") == 2, "COURSE-031 after 20 s it can be asked again")
    lua.execute("GENERATIONS[2].callback(GENERATIONS[2].object, nil); frame(hud)")
    check(lua.eval(f"hasDrawnText({TEXTS_EN['CP_error_could_not_generate_course']!r})"),
          "COURSE-031 no course back: Courseplay's message")
    lua.execute("me.detecting = true; hud:generateCourse(me); frame(hud)")
    check(lua.eval("#GENERATIONS") == 2 and lua.eval(f"hasDrawnText({TEXTS_EN['CP_error_field_detection_still_running']!r})"),
          "COURSE-031 field detection still running: refused with Courseplay's message")


@test
def recording():
    lua = panel(SCENE)
    check(not lua.eval("hasDrawnText('Record course')"), "COURSE-032 no recorder: no link")
    lua.execute("me.canRecord = true; frame(hud); clickText(hud, 'Record course')")
    check(lua.eval("me:countCalls('cpStartCourseRecorder')") == 1, "COURSE-032 Record course starts the recorder")
    lua.execute("me.recording = true; frame(hud)")
    check(lua.eval("drawnContaining('Recording a course') ~= nil"), "COURSE-032 recording: the map's place says so")
    lua.execute("clickText(hud, 'Pause')")
    check(lua.eval("me:countCalls('toggleCpCourseRecorderPause')") == 1, "COURSE-032 Pause")
    lua.execute("me.recordingPaused = true; frame(hud)")
    check(lua.eval("drawnContaining('Recording paused: Resume') ~= nil") and lua.eval("hasDrawnText('Resume')"),
          "COURSE-032 paused: Resume")
    lua.execute("clickText(hud, 'Stop recording')")
    check(lua.eval("me:countCalls('cpStopCourseRecorder')") == 1, "COURSE-032 Stop recording")
    lua.execute("me.course = nil; hud.courseInfo = nil; frame(hud)")
    check(lua.eval("hasDrawnText('CourseCorrect records the way you drive.')"),
          "COURSE-032 recording without a course: the line under the map says so")
    lua.execute("me.recording = false; frame(hud)")
    check(not lua.eval("hasDrawnText('CourseCorrect records the way you drive.')"), "COURSE-032 only while recording")


@test
def map_chips():
    lua = panel(SCENE)
    for chip in ["Clear", "Reverse", "Copy"]:
        check(lua.eval(f"isClickable(hud, '{chip}')"), f"COURSE-040 the chip {chip}")
    check(not lua.eval("hasDrawnText('Call truck')"), "COURSE-040 not a combine: no Call truck")
    lua.execute("clickText(hud, 'Reverse')")
    check(lua.eval("me:countCalls('cpReverseCurrentCourse')") == 1, "COURSE-040 Reverse: Courseplay's reverse course")
    lua.execute("me.spec_combine = {}; frame(hud)")
    check(lua.eval("isClickable(hud, 'Call truck')"), "COURSE-040 a combine: Call truck")
    lua.execute("me.aiActive = true; frame(hud)")
    check(lua.eval("isClickable(hud, 'Clear')") and not lua.eval("hasDrawnText('Reverse')"),
          "COURSE-040 a helper drives: Clear stays, no Reverse")
    lua.execute("me.cpActive = true; frame(hud)")
    check(not lua.eval("hasDrawnText('Clear')"), "COURSE-040 Courseplay drives: no Clear")


@test
def clear_asks_first():
    lua = panel(SCENE)
    lua.execute("installAutoDrive(); giveAutoDrive(me, {active = true}); frame(hud); clickText(hud, 'Clear'); frame(hud)")
    check(lua.eval("hasDrawnText('Clear the course from this vehicle?')"), "COURSE-041 it asks first, also while AutoDrive drives")
    check(lua.eval("me:countCalls('resetCpCoursesFromGui')") == 0, "COURSE-041 nothing cleared yet")
    lua.execute("clickText(hud, 'Cancel'); frame(hud)")
    check(not lua.eval("hasDrawnText('Clear the course from this vehicle?')") and lua.eval("me.course ~= nil"),
          "COURSE-041 Cancel")
    lua.execute("clickText(hud, 'Clear'); frame(hud); d = findTextsNamed('Clear')[1]; clickDrawn(hud, d)")
    check(lua.eval("me:countCalls('resetCpCoursesFromGui')") == 1, "COURSE-041 Clear clears it as Courseplay's HUD does")


@test
def copy_and_forget():
    lua = panel(SCENE)
    lua.execute("clickText(hud, 'Copy'); frame(hud)")
    check(lua.eval("CpBaseHud.courseCache == me.course"), "COURSE-042 Copy puts the course into Courseplay's copy")
    check(lua.eval("hasDrawnText('Copied: Field 7. Paste it on a vehicle without a course.')"), "COURSE-042 and says so")
    check(not lua.eval("hasDrawnText('Copy') or hasDrawnText('Forget copy')"), "COURSE-042 no chip on its own vehicle")
    lua.execute("other = FakeVehicle.new({name = 'Other'}); other.course = fieldCourse({name = 'B'}); other.polygon = square(0, 0, 100)"
                "; hud2 = openPanel(other); frame(hud2); clickText(hud2, 'Forget copy')")
    check(lua.eval("CpBaseHud.courseCache") is None, "COURSE-042 Forget copy empties it")


@test
def without_a_course():
    lua = panel(SCENE + "me.course = nil; frame(hud)")
    check(lua.eval("drawnContaining('No course yet. New course') ~= nil"), "COURSE-043 the hint")
    lua.execute("clickText(hud, 'Saved courses')")
    check(lua.eval("CpModernHud.view") == "saved", "COURSE-043 Saved courses opens the Saved tab")
    lua.execute("CpModernHud.view = 'course'; CpBaseHud.courseCache = fieldCourse({name = 'Field 9'}); frame(hud)")
    check(lua.eval("clickText(hud, 'Paste Field 9')"), "COURSE-043 Paste <name>")
    check(lua.eval("me:countCalls('cpCopyCourse')") == 1, "COURSE-043 Courseplay's paste")
    lua.execute("me.aiActive = true; frame(hud)")
    check(not lua.eval("isClickable(hud, 'Paste Field 9')"), "COURSE-043 not while a helper drives")


@test
def zoom_and_pan():
    lua = panel(SCENE)
    lua.execute("me:setPosition(30, 30); frame(hud); box = hud.plot.box")
    lua.execute("mid = {x = box.x + box.w / 2, y = box.y + box.h / 2}; wheelAt(hud, mid.x, mid.y, true)")
    check(lua.eval("CpModernHud.mapZoomIx") == 2, "COURSE-044 the wheel over the map zooms in")
    lua.execute("wheelAt(hud, mid.x, mid.y, true)")
    check(lua.eval("CpModernHud.mapZoomIx") == 2, "COURSE-044 at most one step per 120 ms")
    lua.execute("g_time = g_time + 121; wheelAt(hud, mid.x, mid.y, true); frame(hud)")
    check(lua.eval("CpModernHud.mapZoomIx") == 3, "COURSE-044 the next step after 120 ms")
    check(lua.eval("hud.mapCenter.x") == 30 and lua.eval("hud.mapCenter.z") == 30, "COURSE-044 centered on the vehicle")
    lua.execute("me:setPosition(33, 30); frame(hud)")
    check(lua.eval("hud.mapCenter.x") == 30, "COURSE-044 a little away: the map stays")
    lua.execute("me:setPosition(30 + hud.plot.span * 0.21, 30); frame(hud)")
    check(near(lua.eval("hud.mapCenter.x"), lua.eval("30 + hud.plot.span * 0.21")), "COURSE-044 20 % away: follows it")
    lua.execute("""
        local p = hud.plot.box
        hud:mouseEvent(p.x + p.w / 2, p.y + p.h / 2, true, false, Input.MOUSE_BUTTON_LEFT)
        hud:mouseEvent(p.x + p.w / 2 + 0.01, p.y + p.h / 2, false, false, 0)
        hud:mouseEvent(p.x + p.w / 2 + 0.01, p.y + p.h / 2, false, true, Input.MOUSE_BUTTON_LEFT)
        pinnedX = hud.mapCenter.x
        me:setPosition(500, 500); frame(hud)
    """)
    check(lua.eval("hud.mapCenter.pinned") is True and lua.eval("hud.mapCenter.x") == lua.eval("pinnedX")
          and lua.eval("pinnedX") < lua.eval("30 + hud.plot.span * 0.21"), "COURSE-044 dragging moves it, and it stays")
    lua.execute("clickDrawn(hud, findTextsNamed('–')[#findTextsNamed('–')]); frame(hud)")
    check(lua.eval("CpModernHud.mapZoomIx") == 2 and lua.eval("hud.mapCenter.pinned") is None,
          "COURSE-044 - zooms out, the map follows the vehicle again")
    lua.execute("""
        function mapButton(label)
            local minus = findTextsNamed('–'); local m = minus[#minus]
            if label == '–' then return m end
            for _, d in ipairs(findTextsNamed(label)) do
                if math.abs(d.y - m.y) < 0.002 and d.x > m.x then return d end
            end
        end
        CpModernHud.mapZoomIx = 4; frame(hud)
    """)
    check(not lua.eval("isClickableDrawn(hud, mapButton('+'))") and lua.eval("isClickableDrawn(hud, mapButton('–'))"),
          "COURSE-044 fully zoomed in: + takes no click")
    lua.execute("CpModernHud.mapZoomIx = 1; frame(hud)")
    check(not lua.eval("isClickableDrawn(hud, mapButton('–'))") and lua.eval("isClickableDrawn(hud, mapButton('+'))"),
          "COURSE-044 the whole course: - takes no click")
    zooms = list(lua.eval("CpModernHud.MAP_ZOOMS").values())
    check(zooms == [1, 2, 4, 8], f"COURSE-044 the zoom steps: {zooms}")


@test
def map_hidden():
    lua = panel(SCENE)
    lua.execute("clickText(hud, 'Hide map'); frame(hud)")
    check(lua.eval("CpModernHud.showMap") is False and lua.eval("hasDrawnText('Show map')"), "COURSE-045 Hide map")
    check(lua.eval("hasDrawnText('Turns')"), "COURSE-045 the details always show")
    check(all(lua.eval(f"isClickable(hud, '{c}')") for c in ["Clear", "Reverse", "Copy"]), "COURSE-045 the chips in a row")
    check(lua.eval("hud.plotShown") is False, "COURSE-045 no map")
    lua.execute("me.recording = true; frame(hud)")
    check(lua.eval("drawnContaining('Recording a course') ~= nil"), "COURSE-045 not while recording")
    lua.execute("me.recording = false; clickText(hud, 'Show map'); frame(hud)")
    check(lua.eval("CpModernHud.showMap") is True and lua.eval("hud.plotShown") is True, "COURSE-045 Show map")


OTHERS = """
function helper(name, x, z, o)
    o = o or {}
    o.name, o.x, o.z = name, x, z
    return FakeVehicle.new(o)
end
"""


@test
def others_listed():
    lua = panel(SCENE + OTHERS)
    lua.execute("""
        a = helper('Alpha', 10, 10, {aiActive = true})
        b = helper('Bravo', 20, 20, {cpActive = true, jobValue = 1})
        g_time = g_time + 1001; frame(hud)
    """)
    check(lua.eval("hasDrawnText('Alpha') and hasDrawnText('Bravo')"), "COURSE-046 the others under the map")
    check(lua.eval("findDrawnText('Bravo').y > findDrawnText('Alpha').y"), "COURSE-047 field workers first")
    check(lua.eval("hasDrawnText('Field work') and hasDrawnText('Helper')"), "COURSE-046 what they do")
    lua.execute("g_infoTextManager.active = {{vehicle = a, text = 'Out of fuel'}}; g_time = g_time + 1001; frame(hud)")
    check(lua.eval("hasDrawnText('Out of fuel')"), "COURSE-046 or their info text")
    check(lua.eval("clickText(hud, 'Alpha')") and lua.eval("g_localPlayer.entered[1] == a"), "COURSE-046 a click enters it")
    lua.execute("""
        for i = 1, 4 do helper('Extra' .. i, 30, 30, {aiActive = true}) end
        g_time = g_time + 1001; frame(hud)
    """)
    check(lua.eval("hasDrawnText('+3 more')"), f"COURSE-046 at most 4, the fourth line +N more: {lua.eval('allTexts()')}")
    lua.execute("""
        local m
        for _, mk in ipairs(hud.plot.markers) do if mk.vehicle == b then m = mk end end
        hover(hud, m.x, m.y); frame(hud)
        tipCount = #findTextsNamed('Bravo')
        hud:mouseEvent(m.x, m.y, true, false, Input.MOUSE_BUTTON_LEFT)
    """)
    check(lua.eval("tipCount") == 2, "COURSE-046 the mouse over an arrow shows its name")
    check(lua.eval("g_localPlayer.entered[#g_localPlayer.entered] == b"), "COURSE-046 a click on the arrow enters it")


@test
def who_counts_as_other():
    lua = panel(SCENE + OTHERS)
    lua.execute("""
        inside = helper('In', 10, 10, {aiActive = true})
        edge = helper('Edge', 74, 0, {aiActive = true})        -- 24 m off the field's edge
        away = helper('Away', 76, 0, {aiActive = true})        -- 26 m off
        idle = helper('Idle', 10, 10)
        foreign = helper('Foreign', 10, 10, {aiActive = true, farmId = 2})
        trailer = helper('Trailer', 10, 10, {aiActive = true}); trailer.root = inside
        ad = helper('AD', 5, 5); giveAutoDrive(ad, {active = true})
        unl = helper('Unl', 900, 900, {cpActive = true, jobValue = 5})
        unl.job = {getCpJobParameters = function() return {fieldPosition = {getPosition = function() return 1, 1 end}} end}
        unlAway = helper('UnlAway', 10, 10, {cpActive = true, jobValue = 5})
        unlAway.job = {getCpJobParameters = function() return {fieldPosition = {getPosition = function() return 900, 900 end}} end}
        info = hud:getCourseInfo(me, me.course)
        g_time = g_time + 1001
        list = hud:getOthers(me, info.othersOutline, info.othersMargin)
        names = {}
        for _, o in ipairs(list) do names[o.vehicle.name] = o.role end
    """)
    names = dict(lua.eval("names").items())
    check(names.get("In") == "helper" and names.get("Edge") == "helper", "COURSE-047 on the field or within 25 m")
    check("Away" not in names, "COURSE-047 26 m off: not")
    check("Idle" not in names and "Foreign" not in names and "Trailer" not in names,
          "COURSE-047 not idle, other farms' or attached vehicles")
    check(names.get("AD") == "autoDrive", "COURSE-047 AutoDrive")
    check(names.get("Unl") == "unloader" and "UnlAway" not in names, "COURSE-047 an unloader by its job's field position")
    check(lua.eval("CpModernHud.ROLES.unloader.color[1]") == 1.0 and lua.eval("CpModernHud.ROLES.worker.color[3]") == 1.0,
          "COURSE-047 colors: unloader amber, field work blue")
    lua.execute("helper('Late', 10, 10, {aiActive = true}); again = hud:getOthers(me, info.othersOutline, info.othersMargin)")
    check(lua.eval("again == list"), "COURSE-047 looked for once a second")
    lua.execute("g_time = g_time + 1000; again = hud:getOthers(me, info.othersOutline, info.othersMargin)")
    check(lua.eval("#again") == lua.eval("#list") + 1, "COURSE-047 a second later again")


@test
def helper_jobs():
    lua = panel(SCENE + HELPERS)
    lua.execute("job(2); me.cpSettings.baleCollectorOffset.disabled = true; frame(hud)")
    check(lua.eval("hasDrawnText('Bale offset') and hasDrawnText('Wrap type')"), "COURSE-050 bales: offset and wrap type")
    check(lua.eval("textInRow('Bale offset', CpBaseHud.automaticText) ~= nil"), "COURSE-050 the offset: automatic when off")
    lua.execute("me.cpActive = true; me.aiActive = true; me.status = FakeStatus.new({active = true, bales = '7'})"
                "; me.cpSettings.baleCollectorOffset.disabled = false; frame(hud)")
    check(lua.eval(f"hasDrawnText({TEXTS_EN['CP_baleFinder_balesLeftover']!r}) and hasDrawnText('7')"),
          "COURSE-050 bales left while it runs")
    check(lua.eval("isClickableDrawn(hud, textInRow('Bale offset', '+'))") and
          not lua.eval("isClickableDrawn(hud, textInRow('Wrap type', '+'))"), "COURSE-050 the offset is live")
    lua.execute("job(3); me.status = FakeStatus.new({active = true, compaction = 40}); frame(hud)")
    for row in ["Forwards into silo", "Wait at park", "Leveler height", "Silo work width", "Stop compacted"]:
        check(lua.eval(f"hasDrawnText('{row}')"), f"COURSE-050 bunker silo: {row}")
    check(lua.eval("hasDrawnText('40/99%')"), "COURSE-050 compaction x/99% when it stops with a compacted silo")
    lua.execute("stopCompacted:setValue(false); frame(hud)")
    check(lua.eval("hasDrawnText('40%')"), "COURSE-050 otherwise its compaction")
    lua.execute("job(4); frame(hud)")
    check(lua.eval("hasDrawnText('Silo work width') and hasDrawnText('Shovel height') and hasDrawnText('40%')"),
          "COURSE-050 silo loader: work width, shovel height, the fill level")
    lua.execute("me.cpActive = false; me.aiActive = false; job(5); frame(hud)")
    for row in ["Unload target", "Full threshold", "Offset x", "Offset z"]:
        check(lua.eval(f"hasDrawnText('{row}')"), f"COURSE-050 unloader: {row}")
    lua.execute("me.jobValues = {2, 5}; me.jobSetting.values = {2, 5}; me.jobSetting:setValue(5); frame(hud)")
    check(lua.eval("drawnContaining('No field implement attached') ~= nil"), "COURSE-050 no field work among the jobs: a warning")


@test
def positions_on_map():
    lua = panel(SCENE + HELPERS)
    lua.execute("job(4); frame(hud); clickText(hud, 'Positions on map')")
    check(lua.eval("publishedMenu('GUI_CP_INGAME_OPEN_COURSE_GENERATOR')"), "COURSE-051 opens Courseplay's map")
    lua.execute("job(5); frame(hud)")
    check(lua.eval("isClickable(hud, 'Positions on map')"), "COURSE-051 the unloader too")
    lua.execute("me.aiActive = true; frame(hud)")
    check(not lua.eval("isClickable(hud, 'Positions on map')"), "COURSE-051 not while a helper drives")
    lua.execute("job(2); me.aiActive = false; frame(hud)")
    check(not lua.eval("hasDrawnText('Positions on map')"), "COURSE-051 not for bales")


@test
def minimized():
    lua = panel(SCENE + "CpModernHud.minimized = true; frame(hud)")
    check(lua.eval("hud.plotShown") is True and lua.eval("hasDrawnText('Hide map')"), "COURSE-060 the map and Hide map")
    check(lua.eval("isClickable(hud, 'New course') and isClickable(hud, 'Start')"), "COURSE-060 New course and Start")
    check(not lua.eval("hasDrawnText('Work width')"), "COURSE-060 no settings")
    lua.execute("me.cpActive = true; frame(hud, FakeStatus.new({active = true, ix = 1, n = 4}))")
    check(lua.eval("hasDrawnText('25% · 1/4')") and not lua.eval("hasDrawnText('New course')"),
          "COURSE-060 the progress; no left button while Courseplay drives")
    lua.execute("me.cpActive = false; clickText(hud, 'Hide map'); frame(hud)")
    check(lua.eval("hasDrawnText('Show map')") and lua.eval("hasDrawnText('Course') and hasDrawnText('Waypoint')"),
          "COURSE-061 map hidden: Show map and the details")
    details = [t for t in lua.eval("drawnTexts()").values() if t in ["Course", "Waypoint", "Area", "Length", "Working"]]
    check(details == ["Course", "Waypoint", "Area", "Length"], f"COURSE-061 the first 4 details: {details}")
    check(lua.eval("drawnContaining('1 headland ·') ~= nil"), "COURSE-061 the summary")
    lua.execute("clickText(hud, 'Clear'); frame(hud)")
    check(lua.eval("hasDrawnText('Clear the course from this vehicle?')"), "COURSE-061 Clear asks first")
    lua.execute("hud.confirmClear = nil; CpModernHud.showMap = true; me.course = nil; me.canFieldWork = false; frame(hud)")
    check(lua.eval("hasDrawnText('No course')") and lua.eval("drawnContaining('No field implement') ~= nil"),
          "COURSE-062 no course: why")
    lua.execute("me.canFieldWork = true; frame(hud)")
    check(lua.eval("hasDrawnText('No course')") and lua.eval("drawnContaining('No field implement') == nil"),
          "COURSE-062 without a known reason: just No course")


@test
def minimized_unloader():
    lua = panel(SCENE + HELPERS + OTHERS + "CpModernHud.minimized = true")
    lua.execute("""
        job(5)
        combine = helper('Combine', 0, 0, {cpActive = true, jobValue = 1})
        combine.course = fieldCourse({}); combine.status = FakeStatus.new({active = true, ix = 30, n = 60})
        unloaderParams.fieldPosition = {getPosition = function() return 0, 0 end, setPosition = function() end}
        g_time = g_time + 1001; frame(hud)
    """)
    check(lua.eval("hasDrawnText('Combine')") and lua.eval("drawnContaining('50% · 30/60') ~= nil"),
          "COURSE-060 an unloader: its combine's progress with its name")
    check(lua.eval("hud.plotShown") is True and lua.eval("isClickable(hud, 'Positions on map')"),
          "COURSE-060 the unloader's map, Positions on map")
    lua.execute("combine.cpActive = false; combine.course = nil; me.polygon = nil; g_time = g_time + 1001; frame(hud)")
    check(lua.eval("hasDrawnText('No course')") and lua.eval("drawnContaining('Its field shows here') ~= nil"),
          "COURSE-062 the unloader's field not found: why")
