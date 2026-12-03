"""Team tab (docs/specs/team.md, TEAM): several vehicles on one field, lanes, the lane picker, Fill lanes, Start all,
Stop all, the team's settings. CpModernHud.lua as shipped (with Courseplay's own lane numbering from Course.lua) on
tests/lua/ stand-ins."""
from harness import CONSTS, check, runtime, test

SCENE = """
g_time = 100000
makeStorage()
installAutoDrive()
FIELD_AREAS = {{7, -60, -60, 60, 60}}
-- a team course for n vehicles: lane p's rows run along x = 10 * p
function teamCourse(n, name)
    local positions = Course.MultiVehicleData.getAllowedPositions(n)
    local lanes = {}
    for _, p in ipairs(positions) do
        lanes[p] = {{x = 10 * p, z = -40, rowStart = true}, {x = 10 * p, z = 40}, {x = 10 * p + 1, z = 40, rowStart = true},
                    {x = 10 * p + 1, z = -40}}
    end
    return FakeCourse.team({lanes = lanes, positions = positions, position = positions[1], name = name or 'Team 7',
                            workWidth = 6, multiTools = n})
end
me = FakeVehicle.new({name = "Lead", x = 0, z = 0, generatorOptions = {multiTools = 2, workWidth = 6}})
me.course = teamCourse(2)
me.polygon = square(0, 0, 100)
hud = openPanel(me)
CpModernHud.view = CpModernHud.VIEW_TEAM
--- A vehicle of the farm that can do field work with this work width
function mate(name, x, z, width, o)
    o = o or {}; o.name, o.x, o.z = name, x, z
    o.generatorOptions = {workWidth = width or 6}
    return FakeVehicle.new(o)
end
--- It drives a copy of the course on that lane
function onLane(v, course, position)
    local c = course:copy(v); c:setPosition(position); v.course = c
end
frame(hud)
"""


def team(extra=""):
    lua = runtime(panel=True)
    lua.execute(SCENE)
    lua.execute(extra)
    return lua


@test
def how_many():
    lua = team("me.course = nil; frame(hud)")
    check(lua.eval("hasDrawnText('Vehicles')"), "TEAM-001 the Vehicles switch")
    lua.execute("clickInRow(hud, 'Vehicles', '3')")
    check(lua.eval("me.generator.multiTools:getValue()") == 3, "TEAM-001 sets Courseplay's multiple tools")
    lua.execute("me.aiActive = true; frame(hud)")
    check(not lua.eval("isClickableDrawn(hud, textInRow('Vehicles', '4'))"), "TEAM-001 not while a helper drives")
    lua.execute("me.aiActive = false; me.jobValues = {1, 5}; me.jobSetting.values = {1, 5}; me.jobSetting:setValue(5); frame(hud)")
    check(not lua.eval("isClickableDrawn(hud, textInRow('Vehicles', '4'))"), "TEAM-001 only with field work selected")
    lua.execute("me.jobSetting:setValue(1); hud:showView(CpModernHud.VIEW_COURSE); frame(hud)")
    check(lua.eval("hasDrawnText('3 together')"), "TEAM-001 on the Course tab: 3 together")
    lua.execute("row = hud:getTeamSizeRow(me)")
    opts = list(lua.eval("row.options").values())
    check(opts == ["1 (alone)", "2 together", "3 together", "4 together", "5 together"], f"TEAM-001 its list: {opts}")
    lua.execute("me.generator.multiTools:setValue(1); frame(hud)")
    check(lua.eval("hasDrawnText('1 (alone)')"), "TEAM-001 1 (alone)")


@test
def hints():
    lua = team("me.course = nil; me.generator.multiTools:setValue(1); frame(hud)")
    check(lua.eval("drawnContaining('Several vehicles can work') ~= nil"), "TEAM-002 one vehicle set")
    check(not lua.eval("isClickable(hud, 'Make course')"), "TEAM-002 Make course needs more than one vehicle set")
    lua.execute("me.generator.multiTools:setValue(3); frame(hud)")
    check(lua.eval("shownText('Make a course for 3 vehicles')") and lua.eval("isClickable(hud, 'Make course')"),
          "TEAM-002 no course: make one for 3")
    lua.execute("me.course = fieldCourse({}); frame(hud)")
    check(lua.eval("shownText('This course is for one vehicle. Make a new one for 3')") and
          lua.eval("isClickable(hud, 'New course')"), "TEAM-002 a course for one vehicle")
    lua.execute("clickText(hud, 'New course')")
    check(lua.eval("#GENERATIONS") == 1, "TEAM-002 New course makes it")
    lua.execute("me.jobValues = {1, 5}; me.jobSetting.values = {1, 5}; me.jobSetting:setValue(5); frame(hud)")
    check(lua.eval("shownText('Teams work field courses: choose Field work on the Course tab.')"),
          "TEAM-002 field work not selected")


@test
def lanes_named():
    lua = team()
    expected = {2: ["Left", "Right"], 3: ["Left", "Middle", "Right"],
                4: ["Outer left", "Left", "Right", "Outer right"], 5: ["Outer left", "Left", "Middle", "Right", "Outer right"]}
    for n, names in expected.items():
        lua.execute(f"c = teamCourse({n}); t = hud:getTeam(me, c); hud.teamCache = nil")
        got = [l["name"] for l in lua.eval("t.lanes").values()]
        check(got == names, f"TEAM-010 {n} vehicles: {got}")
    colors = {tuple(c.values()) for c in lua.eval("CpModernHud.LANE_COLORS").values()}
    check(len(colors) == 5, "TEAM-010 each lane its own color")


@test
def who_is_on_the_team():
    lua = team("""
        a = mate('A', 10, 0); onLane(a, me.course, 1)
        b = mate('B', 10, 0); b.course = teamCourse(2, 'Other name')
        c = mate('C', 10, 0); c.course = teamCourse(2); c.course.multiVehicleData.waypoints[1][3].x = 30
        d = mate('D', 10, 0, 6, {farmId = 2}); onLane(d, me.course, 1)
        e = mate('E', 10, 0); e.course = teamCourse(2); e.course.multiVehicleData.waypoints[1][2].x = 10.5
        e.course.multiVehicleData.position = 1
        f = mate('F', 10, 0, 6, {cpActive = true, jobValue = 1}); onLane(f, me.course, -1)
        f.job = {getCpJobParameters = function() return {laneOffset = FakeSetting.new({values = {1}, value = 1})} end}
        -- one more row on its right lane (the first rows the same): another course
        h = mate('H', 10, 0); h.course = teamCourse(2)
        local hLane = h.course.multiVehicleData.waypoints[1]
        table.insert(hLane, setmetatable({x = 12, z = -40, rowStart = true}, getmetatable(hLane[1])))
        table.insert(hLane, setmetatable({x = 12, z = 40}, getmetatable(hLane[1])))
        g_time = g_time + 1001
        t = hud:getTeam(me, me.course)
        lanes = {}
        for _, v in ipairs(t.members) do lanes[v.name] = t.laneOf[v] end
    """)
    lanes = dict(lua.eval("lanes").items())
    check(lanes.get("Lead") == -1 and lanes.get("A") == 1, f"TEAM-011 the team, each on its lane: {lanes}")
    check("B" not in lanes, "TEAM-011 another name: not the same course")
    check("C" not in lanes, "TEAM-011 a row start 20 m elsewhere: not the same course")
    check("H" not in lanes, "TEAM-011 a lane with one more row start: not the same course")
    check("D" not in lanes, "TEAM-011 another farm's: not")
    check(lanes.get("E") == 1, "TEAM-011 a middle waypoint moved (saved and loaded again): still the same course")
    check(lanes.get("F") == 1, "TEAM-011 a running job drives the lane of its job")
    lua.execute("mate('G', 0, 0); again = hud:getTeam(me, me.course)")
    check(lua.eval("again == t"), "TEAM-011 looked for once a second")


@test
def lane_rows():
    lua = team("""
        frame(hud)
    """)
    check(lua.eval("hasDrawnText('Lead (you)')") and lua.eval("hasDrawnText('free') and hasDrawnText('choose')"),
          "TEAM-012 the own vehicle's lane, a free lane with choose")
    lua.execute("a = mate('Wide', 10, 0, 12); onLane(a, me.course, 1); b = mate('Twin', 10, 0); onLane(b, me.course, 1)"
                "; hud.teamCache = nil; g_time = g_time + 1001; frame(hud)")
    check(lua.eval("hasDrawnText('Wide +1')") and lua.eval("textColorIs('Wide +1', 'warn')"),
          "TEAM-012 two on one lane: +1 in the warning color")
    check(lua.eval("hasDrawnText('12.0 m wide')") and lua.eval("textColorIs('12.0 m wide', 'warn')"),
          "TEAM-012 another work width: 12.0 m wide")
    lua.execute("clickText(hud, 'Wide +1'); frame(hud)")
    check(lua.eval("hud.lanePicking") == 1, "TEAM-012 a click opens the lane picker")
    lua.execute("hud.lanePicking = nil; a.aiActive = true; hud.teamCache = nil; g_time = g_time + 1001; frame(hud)")
    check(not lua.eval("isClickable(hud, 'Wide +1')"), "TEAM-012 not while the vehicle on it is driven")


@test
def map_and_summary():
    lua = team("a = mate('A', 10, 0); onLane(a, me.course, 1); o = mate('Helper', 5, 5, 6, {aiActive = true})"
               "; g_time = g_time + 1001; frame(hud)")
    check(lua.eval("hasDrawnText('2 vehicles · 6.0 m each · 12.0 m together')"), "TEAM-013 the team's size and width")
    lua.execute("""
        info = hud:getCourseInfo(me, me.course); t = hud:getTeam(me, me.course)
        arrows = hud:getTeamArrows(me, info, t)
        colorOf = {}
        for _, e in ipairs(arrows) do colorOf[e.vehicle.name] = e.color end
    """)
    check(lua.eval("colorOf['A'] == CpModernHud.LANE_COLORS[1]"), "TEAM-013 the team's vehicles in their lane's color")
    check(lua.eval("colorOf['Helper'] == CpModernHud.ROLES.helper.color"), "TEAM-013 and the other helpers")
    check(lua.eval("colorOf['Lead']") is None, "TEAM-013 (the own vehicle is the own arrow)")
    lanes = lua.eval("#info.plotCourse.lanes")
    check(lanes == 1, "TEAM-013 the other lanes of the course on the map")


@test
def lane_picker():
    lua = team("""
        a = mate('Teammate', 10, 0); onLane(a, me.course, 1)
        near_ = mate('Near', 0, 100)
        far = mate('Far', 0, 900)
        wide = mate('Wide', 0, 50, 12)
        sat = mate('Sat', 0, 60, 6, {controlled = true})
        busy = mate('Busy', 0, 10, 6, {aiActive = true})
        noimpl = mate('NoImpl', 0, 10, 6, {canFieldWork = false})
        sent = mate('Sent', 0, 20); CpModernHud.pendingAutoDrive[sent] = {marker = {}}
        g_time = g_time + 1001
        hud.lanePicking = 1; frame(hud)
    """)
    check(lua.eval("hasDrawnText('Right lane: which vehicle?')"), "TEAM-020 the question")
    check(lua.eval("hasDrawnText('Take Teammate off the team')"), "TEAM-020 Take <name> off the team first")
    names = [t for t in lua.eval("drawnTexts()").values() if t in
             ["Lead (you)", "Near", "Far", "Wide", "Sat", "Busy", "NoImpl", "Teammate", "Sent"]]
    check(names[:5] == ["Lead (you)", "Wide", "Sat", "Near", "Far"],
          f"TEAM-020 own first, then the nearest; not driven, not sent anywhere, with field work: {names}")
    for note in ["now Left", "100 m", "a player is in it", "12.0 m wide"]:
        check(lua.eval(f"drawnContaining('{note}') ~= nil"), f"TEAM-020 the note {note}")
    lua.execute("hud.lanePicking = -1; frame(hud)")
    names = [t for t in lua.eval("drawnTexts()").values() if t in ["Near", "Far", "Wide", "Sat", "Teammate"]]
    check(names == ["Teammate", "Teammate"], f"TEAM-020 the own vehicle's lane: only team members (and its lane row): {names}")
    check(not lua.eval("drawnContaining('off the team') ~= nil"), "TEAM-020 the own vehicle can't be taken off")
    for i in range(6):
        lua.execute(f"mate('More{i}', 0, 200 + {i})")
    lua.execute("g_time = g_time + 1001; hud.candidatesCache = nil; hud.lanePicking = 1; frame(hud)")
    rows = [t for t in lua.eval("drawnTexts()").values() if t.startswith("More") or t in ["Lead (you)", "Wide", "Sat", "Near", "Far"]
            or t.startswith("Take")]
    check(rows[:6] == ["Take Teammate off the team", "Lead (you)", "Wide", "Sat", "Near", "More0"]
          and not lua.eval("hasDrawnText('More1')"), f"TEAM-020 6 at once: {rows}")
    lua.execute("local w = hud.wheelElements[#hud.wheelElements]; wheelAt(hud, w.x + 0.01, w.y + 0.01, false); frame(hud)")
    check(lua.eval("hud.pickScroll") == 1, "TEAM-020 the wheel scrolls")
    lua.execute("clickText(hud, 'Cancel'); frame(hud)")
    check(lua.eval("hud.lanePicking") is None, "TEAM-020 Cancel")
    for action in ["MENU_CANCEL", "MENU_BACK"]:
        lua.execute(f"""hud.lanePicking = 1; frame(hud); frame(hud)
            local e = g_inputBinding:findEvent(InputAction.{action}); e.fn(e.target, InputAction.{action}, 1)""")
        check(lua.eval("hud.lanePicking") is None and lua.eval("me:countCalls('resetCpHud')") == 0,
              f"KEYS-025 {action}: Cancel in the lane picker")


@test
def picking_and_giving():
    lua = team("""
        a = mate('Teammate', 10, 0); onLane(a, me.course, 1)
        n = mate('Newcomer', 0, 100)
        g_time = g_time + 1001
        t = hud:getTeam(me, me.course)
        right, left = t.lanes[2], t.lanes[1]
        hud:assignLane(me, me.course, t, right, n)
        frame(hud)
    """)
    check(lua.eval("n.course ~= nil and n.course.position") == 1 and lua.eval("n.course.copyOf == me.course"),
          "TEAM-022 the vehicle gets a copy of the course turned to the lane")
    check(lua.eval("n.cpSettings.startingPoint:getValue()") == CONSTS["START_AT_FIRST_POINT"],
          "TEAM-022 from the first waypoint")
    check(lua.eval("a:countCalls('resetCpCoursesFromGui')") == 1, "TEAM-021 the one there leaves the team, course cleared")
    check(lua.eval("shownText('Newcomer drives lane Right. Teammate is off the team, its course cleared.')"),
          "TEAM-021 the message")
    lua.execute("""
        hud.teamCache = nil; g_time = g_time + 1001
        t = hud:getTeam(me, me.course); right, left = t.lanes[2], t.lanes[1]
        hud:assignLane(me, me.course, t, left, n)
        frame(hud)
    """)
    check(lua.eval("n.course.position") == -1 and lua.eval("me.course.position") == 1,
          "TEAM-021 a team member picked: the two lanes swap")
    check(lua.eval("shownText('Newcomer and Lead swapped lanes.')"), "TEAM-021 swapped message")
    lua.execute("""
        hud.teamCache = nil; g_time = g_time + 1001
        t = hud:getTeam(me, me.course)
        outsider = mate('Outsider', 0, 300)
        local myLane
        for _, l in ipairs(t.lanes) do if l.position == t.laneOf[me] then myLane = l end end
        hud:assignLane(me, me.course, t, myLane, outsider)
    """)
    check(lua.eval("outsider.course") is None and lua.eval("me:countCalls('resetCpCoursesFromGui')") == 0,
          "TEAM-021 the own vehicle's lane only swaps")
    lua.execute("""
        free = FakeVehicle.new({name = 'Free'}); free.jobValues = {1, 5}; free.jobSetting.values = {1, 5}
        free.jobSetting:setValue(5)
        CpModernHud.giveLane(free, me.course, 1)
    """)
    check(lua.eval("free.jobSetting:getValue()") == CONSTS["FIELDWORK_SELECTED"],
          "TEAM-022 its Courseplay HUD job set to field work")
    lua.execute("hud:removeFromTeam(n); frame(hud)")
    check(lua.eval("n:countCalls('resetCpCoursesFromGui')") == 1 and lua.eval("shownText('Newcomer is off the team, its course cleared.')"),
          "TEAM-023 taking a vehicle off the team clears its course")


@test
def fill_lanes():
    lua = team("""
        me.course = teamCourse(4); me.generator.multiTools:setValue(4)
        w1 = mate('W1', 0, 100); w2 = mate('W2', 0, 50); wide = mate('Wide', 0, 10, 12)
        sat = mate('Sat', 0, 5, 6, {controlled = true})
        g_time = g_time + 1001; frame(hud)
        clickText(hud, 'Fill lanes'); frame(hud)
    """)
    check(lua.eval("w1.course ~= nil and w2.course ~= nil"), "TEAM-030 free lanes to the nearest that can take them")
    check(lua.eval("wide.course") is None and lua.eval("sat.course") is None,
          "TEAM-030 not another work width, not one with a player in it")
    check(lua.eval("w2.course.position") == -1 and lua.eval("w1.course.position") == 1, "TEAM-030 nearest first, lane by lane")
    check(lua.eval("shownText('Lanes given to 2 vehicles.')"), "TEAM-030 the message")
    lua.execute("w3 = mate('W3', 0, 70); hud.teamCache, hud.candidatesCache = nil, nil; g_time = g_time + 1001; frame(hud)"
                "; clickText(hud, 'Fill lanes'); frame(hud)")
    check(lua.eval("shownText('W3 drives lane Outer right.')"), "TEAM-030 one: who drives which lane")
    lua.execute("hud.teamCache, hud.candidatesCache = nil, nil; g_time = g_time + 1001; frame(hud)")
    check(not lua.eval("isClickable(hud, 'Fill lanes')"), "TEAM-030 no free lane: Fill lanes takes no click")
    lua = team("hud:fillLanes(me, me.course, hud:getTeam(me, me.course)); frame(hud)")
    check(lua.eval("shownText('No free vehicle with a 6.0 m implement on the farm.')") and
          lua.eval("textColorIs(drawnContaining('No free vehicle').text, 'danger')"), "TEAM-030 none: an error")


@test
def start_all_and_stop_all():
    lua = team("""
        giveAutoDrive(me)
        AD_MARKERS[1] = {id = 1, name = 'Field 7', x = -15, z = -45}
        a = mate('Away', 500, 0); onLane(a, me.course, 1); giveAutoDrive(a)
        g_time = g_time + 1001; frame(hud)
        clickText(hud, 'Start all'); frame(hud)
    """)
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 1, "TEAM-031 the vehicle at the field starts")
    check(lua.eval("FS25_AutoDrive.AutoDriveSendToEvent.sent[1][1] == a"), "TEAM-031 the one away goes with AutoDrive")
    check(lua.eval("shownText('Started: 1. On the way with AutoDrive: 1.')"), "TEAM-031 the message")
    lua.execute("frame(hud)")
    check(lua.eval("hasDrawnText('Stop all')"), "TEAM-032 one on its way: Stop all")
    lua.execute("a.ad.stateModule.active = true; me.cpActive = true; frame(hud); clickText(hud, 'Stop all')")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 2, "TEAM-032 Courseplay drivers stop")
    check(lua.eval("CpModernHud.pendingAutoDrive[a]") is None and lua.eval("#FS25_AutoDrive.ADInputManager.calls") == 1,
          "TEAM-032 AutoDrive taking one to the field is stopped, its start forgotten")
    lua = team("""
        a = mate('Other', 10, 0); onLane(a, me.course, 1); a.canStart = false
        a.jobValues = {1, 5}; a.jobSetting.values = {1, 5}; a.jobSetting:setValue(5); a.canStart = nil
        a.cpIsHudFieldWorkJobSelected = function(self) return self.jobSetting:getValue() == 1 end
        b = mate('Stuck', 20, 0); onLane(b, me.course, 1); b.canStart = false
        g_time = g_time + 1001; frame(hud); clickText(hud, 'Start all'); frame(hud)
    """)
    check(lua.eval("a.jobSetting:getValue()") == 1 and lua.eval("a:countCalls('cpStartStopDriver')") == 1,
          "TEAM-031 field work selected in its HUD, then started")
    check(lua.eval("shownText(\"Can't start: Stuck.\")") and lua.eval("textColorIs(drawnContaining('Started').text, 'danger')"),
          "TEAM-031 those that can't: named, as an error")


@test
def changed_course():
    lua = team("me.generator.multiTools:setValue(3); frame(hud)")
    check(lua.eval("drawnContaining('The course is for 2 vehicles, 3 are set') ~= nil"),
          "TEAM-033 another number set: the warning")
    check(lua.eval("isClickable(hud, 'New course')") and not lua.eval("hasDrawnText('Fill lanes')"),
          "TEAM-033 New course instead of Fill lanes")
    lua.execute("me.generator.multiTools:setValue(2); hud.generatorSnapshot = nil; frame(hud)"
                "; me.generator.centerMode:setValue(4); frame(hud)")
    check(lua.eval("hasDrawnText('Settings changed: make a new course.')"), "TEAM-033 settings changed")
    lua.execute("me.generator.centerMode:setValue(1); frame(hud)")
    check(lua.eval("hasDrawnText('Fill lanes')"), "TEAM-033 as made: Fill lanes")


@test
def team_settings():
    lua = team("""
        me.generator.rowsPerLand.visible = true; me.generator.workWidth:setValue(12); me.generator.rowsPerLand:setValue(6)
        a = mate('A', 10, 0); onLane(a, me.course, 1)
        g_time = g_time + 1001; frame(hud)
    """)
    rows = [t for t in lua.eval("drawnTexts()").values() if t in ["Row pattern", "Rows per land", "Same turn width",
                                                                     "Convoy distance"]]
    check(rows == ["Row pattern", "Rows per land", "Same turn width", "Convoy distance"], f"TEAM-040 the rows: {rows}")
    check(lua.eval("hasDrawnText('6 · 144 m')"), "TEAM-040 rows per land: rows times vehicles times work width")
    lua.execute("clickInRow(hud, 'Convoy distance', '+')")
    check(lua.eval("me.cpSettings.convoyDistance:getValue()") == 80 and lua.eval("a.cpSettings.convoyDistance:getValue()") == 80,
          "TEAM-040 a change of the convoy distance goes to every team vehicle")
    lua.execute("me.cpSettings.convoyDistance.values = range(40, 100, 5); me.cpSettings.convoyDistance.texts = {}"
                "; for i, v in ipairs(me.cpSettings.convoyDistance.values) do me.cpSettings.convoyDistance.texts[i] = v .. ' m' end")
    lua.execute("frame(hud); row = nil; local rows = hud:getTeamRows(me, hud:getTeam(me, me.course), 2)"
                "; for _, r in ipairs(rows) do if r.label == 'Convoy distance' then row = r end end; row.select(1)")
    check(lua.eval("a.cpSettings.convoyDistance:getValue()") == 40, "TEAM-040 also picked from its list")
    lua.execute("me.course = fieldCourse({}); frame(hud)")
    check(not lua.eval("hasDrawnText('Convoy distance')"), "TEAM-040 the convoy distance only with a team course")
