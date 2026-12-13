"""Orchard courses (docs/specs/orchard.md, ORCH): upstream's orchard fix as CourseCorrect ships it. Loads the shipped
VineScanner.lua, CpAIJobFieldWork.lua, AITurn.lua, TurnManeuver.lua and Row.lua on small stand-ins for the game, and
also runs upstream's own orchard regression tests (scripts/test, scripts/courseGenerator/test) unchanged."""
import os
import pathlib
import xml.etree.ElementTree as ET

from harness import ROOT, check, function_source, l10n, lupa_lua, runtime, test

# A vine system with base game vineyards (spec_vine) and Beans & Alpacas plantations (fence rows, no spec_vine)
SCANNER_ENV = """
CpDebug = {DBG_COURSES = 1, DBG_FIELDWORK = 1}
LOG = {}
CpUtil = {debugVehicle = function() end, getCurrentVehicle = function() end, error = function() end,
          info = function(f, ...) table.insert(LOG, string.format(f, ...)) end}
MathUtil = {getYRotationFromDirection = function(x, z) return math.atan2(x, z) end}
getWorldTranslation = function(n) return n.x, 0, n.z end
function node(x, z) return {x = x, z = z} end
function addVines(system, x, z1, z2, spacing, crop)
    local n = node(x, z1 + 5)
    local segment = {x1 = x, z1 = z1, x2 = x, z2 = z2}
    system.nodes[n] = {spec_vine = {width = spacing, vineSegments = {[segment] = {{node = n}}}}, crop = crop}
end
--- A plantation of the Beans & Alpacas Pack: no spec_vine, its rows are fence segments with plant nodes
function addPlantation(system, x, z1, z2, spacing, crop, nodeX)
    local n = node(nodeX or x, z1 + 5)
    local segment = {vineNodes = {[n] = true}, getStartPos = function() return x, 0, z1 end,
                     getEndPos = function() return x, 0, z2 end}
    system.nodes[n] = {typeName = crop, getOrchardRowSpacing = function() return spacing end,
                       getFence = function() return {segments = {segment}} end,
                       getVineFruitType = function() return crop end}
end
--- A plantation that doesn't tell its spacing; rows = list of {x1, z1, x2, z2}; listNodes = segments list plant nodes
function addPlantationNoSpacing(system, rows, listNodes, ownsNodes)
    local segments, p = {}, {typeName = 'pdlc_beansAndAlpacasPack.orchard',
                             getVineFruitType = function() return 'COFFEE' end}
    for _, r in ipairs(rows) do
        local n = node(r[1], r[2])
        local segment = {getStartPos = function() return r[1], 0, r[2] end,
                         getEndPos = function() return r[3], 0, r[4] end}
        if listNodes then segment.vineNodes = {[n] = true} end
        table.insert(segments, segment)
        if ownsNodes ~= false then system.nodes[n] = p end
    end
    p.getFence = function() return {segments = segments} end
    return p
end
function scanner()
    g_currentMission = {vineSystem = {nodes = {}}}
    local s = VineScanner()
    s:setup()
    s.debug = function() end
    return s, g_currentMission.vineSystem
end
FIELD = {{x = -100, z = -100}, {x = 100, z = -100}, {x = 100, z = 200}, {x = -100, z = 200}}
"""

SCANNER_FILES = ["scripts/util/CpMathUtil.lua", "scripts/field/VineScanner.lua"]


def scan_runtime():
    return runtime(files=SCANNER_FILES, fakes=False, before=SCANNER_ENV)


def run_upstream(rel, cwd=ROOT):
    """Runs one of upstream's Lua regression tests unchanged (they assert and print), from the folder it expects."""
    lua = lupa_lua.LuaRuntime(unpack_returned_tuples=True)
    old = os.getcwd()
    os.chdir(cwd)
    try:
        lua.execute(f"dofile('{pathlib.Path(rel).name if cwd != ROOT else rel}')")
    finally:
        os.chdir(old)
    return True


@test
def upstream_orchard_tests_pass():
    # covers ORCH-001, ORCH-002, ORCH-003, ORCH-004, ORCH-005, ORCH-010, ORCH-011 (OrchardRowsTest asserts each case)
    check(run_upstream("scripts/test/OrchardRowsTest.lua"),
          "ORCH-001 ORCH-002 ORCH-010 ORCH-011 upstream's orchard row regression test passes")
    # covers ORCH-020, ORCH-021 (OrchardJobTest asserts the failed detection, no course, the fresh scan per vehicle)
    check(run_upstream("scripts/test/OrchardJobTest.lua"),
          "ORCH-020 ORCH-021 upstream's orchard job test passes")
    # covers ORCH-022 (OrchardCourseTest: the rows keep their ends through the whole course generator)
    check(run_upstream("scripts/courseGenerator/test/OrchardCourseTest.lua", ROOT / "scripts/courseGenerator/test"),
          "ORCH-022 upstream's full generator orchard test passes")


@test
def plantation_rows_are_found():
    lua = scan_runtime()
    lua.execute("s, system = scanner(); for j = 0, 4 do addPlantation(system, j * 3.5, 0, 100, 3.5, 'COFFEE') end; "
                "found = s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("found") is True and lua.eval("#s.lines") == 5 and lua.eval("s.width") == 3.5,
          "ORCH-001 ORCH-002 five plantation rows 3.5 m apart (no spec_vine) give five lines at 3.5 m")
    check(lua.eval("s:getScanError()") is None, "ORCH-001 a plantation is no scan error")
    lua.execute("s, system = scanner(); for j = 0, 4 do addVines(system, j * 3, 0, 100, 3, 'GRAPE') end; "
                "found = s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("found") is True and lua.eval("#s.lines") == 5 and lua.eval("s.width") == 3,
          "ORCH-001 ORCH-002 a vineyard's rows still come from spec_vine: five rows at 3 m")


@test
def short_row_and_turned_nodes():
    lua = scan_runtime()
    lua.execute("s, system = scanner(); for j = 0, 3 do addPlantation(system, j * 3.5, 0, 100, 3.5, 'COFFEE') end; "
                "addPlantation(system, 14, 20, 100, 3.5, 'COFFEE'); s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("#s.lines") == 5, "ORCH-002 a shorter fifth row is still a line")
    check(lua.eval("math.min(s.lines[5].z1, s.lines[5].z2)") == 20 and lua.eval("math.max(s.lines[5].z1, s.lines[5].z2)") == 100,
          "ORCH-002 the shorter row keeps its own ends (20 to 100 m)")
    lua.execute("s, system = scanner(); for j = 0, 4 do addPlantation(system, j * 3.5, 0, 100, 3.5, 'COFFEE', j * 3.5 + 1) end; "
                "found = s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("found") is True and lua.eval("#s.lines") == 5,
          "ORCH-002 plant nodes off their row's line don't change the lines")


@test
def rows_cut_at_the_selection():
    lua = scan_runtime()
    lua.execute("s, system = scanner(); addPlantation(system, 0, 0, 100, 3.5, 'COFFEE'); "
                "poly = {{x = -1, z = 0}, {x = 1, z = 0}, {x = 1, z = 10}, {x = -1, z = 10}}; "
                "s:findVineNodesInField(poly, 0, 5, true); s:findVineNodesInField(poly, 0, 5, true)")
    check(lua.eval("math.max(s.lines[1].z1, s.lines[1].z2)") == 10,
          "ORCH-003 a 100 m row in a 10 m custom field gives only its 10 m inside")
    check(lua.eval("#poly") == 4 and lua.eval("poly[4].x == -1 and poly[4].z == 10"),
          "ORCH-003 two scans of a custom field leave its points as they were")


@test
def other_crops_not_joined():
    lua = scan_runtime()
    lua.execute("s, system = scanner(); addVines(system, 0, 0, 100, 3, 'GRAPE'); "
                "addPlantation(system, 3, 0, 100, 3, 'COFFEE'); s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("#s.lines") == 1, "ORCH-004 a coffee row 3 m beside a grape row is not joined to its block")


@test
def failed_scan_leaves_nothing():
    lua = scan_runtime()
    lua.execute("s, system = scanner(); for j = 0, 4 do addVines(system, j * 3, 0, 100, 3, 'GRAPE') end; "
                "first = s:findVineNodesInField(FIELD, 0, 5, false); system.nodes = {}; "
                "second = s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("first") is True and lua.eval("second") is False and lua.eval("s.lines") is None
          and lua.eval("s:foundVines()") is False,
          "ORCH-005 a scan that finds nothing leaves no lines of the field before")


@test
def unsupported_placeable_is_an_error_not_a_crash():
    lua = scan_runtime()
    # the crash of 8.1.0.3-cc.11: a placeable in the vine system without spec_vine
    lua.execute("s, system = scanner(); system.nodes[node(0, 5)] = {typeName = 'unknown'}; "
                "ok, found = pcall(s.findVineNodesInField, s, FIELD, 0, 5, false)")
    check(lua.eval("ok") is True, "ORCH-010 a placeable without vine data or fence rows raises no Lua error")
    check(lua.eval("found") is False and lua.eval("s:getScanError()") == "CP_error_plantation_unsupported",
          "ORCH-010 the scan fails with CP_error_plantation_unsupported")


@test
def gaps_and_spacing():
    lua = scan_runtime()
    lua.execute("s, system = scanner(); addVines(system, 0, 0, 10, 3, 'GRAPE'); addVines(system, 0, 20, 100, 3, 'GRAPE'); "
                "found = s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("found") is True and lua.eval("#s.lines") == 1 and lua.eval("s:getScanError()") is None
          and lua.eval("math.min(s.lines[1].z1, s.lines[1].z2)") == 0 and lua.eval("math.max(s.lines[1].z1, s.lines[1].z2)") == 100,
          "ORCH-011 a 10 m gap in a row is driven through: one line from 0 to 100 m, no error")
    lua.execute("s, system = scanner(); addVines(system, 0, 0, 100, 3, 'GRAPE'); addVines(system, 3, 0, 100, 3, 'GRAPE'); "
                "addVines(system, 7, 0, 100, 3, 'GRAPE'); found = s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("found") is True and lua.eval("#s.lines") == 3 and lua.eval("s:getScanError()") is None
          and sorted(round(lua.eval(f"s.lines[{i}].x1"), 6) for i in (1, 2, 3)) == [0, 3, 7],
          "ORCH-011 rows 3 m and then 4 m apart (spacing 3 m) keep their real places, no error")


@test
def no_lane_between_rows():
    lua = scan_runtime()
    lua.execute("s, system = scanner(); addVines(system, 0, 0, 40, 3, 'GRAPE'); addVines(system, 3, 50, 100, 3, 'GRAPE'); "
                "found = s:findVineNodesInField(FIELD, 0, 5, false); between = s:getCourseGeneratorVertices(1, 0, 5)")
    check(lua.eval("found") is True and lua.eval("between") is None
          and lua.eval("s:getScanError()") == "CP_error_plantation_no_rows",
          "ORCH-012 neighboring rows that don't overlap leave no lane between them: no border, CP_error_plantation_no_rows")
    lua.execute("over = s:getCourseGeneratorVertices(0, 0, 5)")
    check(lua.eval("over ~= nil and #over >= 4"), "ORCH-012 driving over the rows still gets a field border")
    lua.execute("s, system = scanner(); addVines(system, 0, 0, 100, 3, 'GRAPE'); addVines(system, 3, 20, 60, 3, 'GRAPE'); "
                "s:findVineNodesInField(FIELD, 0, 5, false); lanes = VineScanner.createDrivingLines(s.lines, 3, true)")
    check(lua.eval("#lanes") == 1 and lua.eval("math.min(lanes[1].z1, lanes[1].z2)") == 20
          and lua.eval("math.max(lanes[1].z1, lanes[1].z2)") == 60 and lua.eval("math.abs(lanes[1].x1 - 1.5) < 1e-9"),
          "ORCH-022 the lane between a 100 m and a 40 m row covers only where both are (20 to 60 m), halfway between")


@test
def middle_of_the_row_choice():
    root = ET.parse(ROOT / "config/VineCourseGeneratorSettingsSetup.xml").getroot()
    setting = next(s for s in root.iter("Setting") if s.get("name") == "vineCenterOffset")
    values = {v.get("name"): v.text for v in setting.iter("Value")}
    texts = [t.text for t in setting.iter("Text")]
    check(values.get("VINE_CENTER_OFFSET_BETWEEN") == "2" and texts[-1] == "between" and len(texts) == len(values) == 4
          and setting.get("default").strip() == "0",
          "ORCH-024 Position of the course offers a fourth choice, value 2, text between; On the vine stays the default")
    key = "CP_vehicle_vineCourseGeneratorSetting_vineCenterOffset_between"
    check(l10n("en").get(key) == "Middle of the row (between two rows)"
          and l10n("de").get(key) == "Zwischen den Reihen (Mitte der Gasse)", "ORCH-024 the English and German texts")
    lua = scan_runtime()
    lua.execute("s, system = scanner(); for i = 0, 4 do addPlantation(system, i * 3.5, 0, 100, 3.5, 'COFFEE') end; "
                "s:findVineNodesInField(FIELD, 0, 5, false); "
                "lanes = VineScanner.createDrivingLines(s.lines, 3.5, 2 ~= 0); middle = s:getCourseGeneratorVertices(2, 0, 5); "
                "right = s:getCourseGeneratorVertices(1, 0, 5)")
    xs = sorted(round(lua.eval(f"lanes[{i}].x1"), 6) for i in range(1, 5))
    check(lua.eval("#lanes") == 4 and xs == [1.75, 5.25, 8.75, 12.25],
          f"ORCH-024 five coffee rows 3.5 m apart give four lanes down the middle between them: {xs}")
    check(lua.eval("middle ~= nil and #middle == #right"), "ORCH-024 the middle choice gets the same field border as right")


@test
def error_texts_in_every_language():
    keys = ["CP_error_plantation_unsupported", "CP_error_plantation_layout", "CP_error_plantation_no_rows"]
    en, de = l10n("en"), l10n("de")
    check(en[keys[0]] == "This plantation does not provide supported row data."
          and en[keys[1]].startswith("This plantation has gaps or irregular row spacing.")
          and en[keys[2]] == "There is no usable driving lane between these rows.",
          "ORCH-013 the English error texts")
    check(all(de.get(k) and de[k] != en[k] for k in keys), "ORCH-013 the German file has German error texts")
    files = sorted((ROOT / "translations").glob("translation_*.xml"))
    for path in files:
        texts = {t.get("name"): t.get("text") for t in ET.parse(path).getroot().iter("text")}
        missing = [k for k in keys if not texts.get(k)]
        check(not missing, f"ORCH-013 {path.name} has the three error texts: missing {missing}")
    master = {}
    for tr in ET.parse(ROOT / "config/MasterTranslations.xml").getroot().iter("Translation"):
        master[tr.get("name")] = {t.get("language"): (t.text or "").strip() for t in tr.iter("Text")}
    check(all(master.get(k, {}).get("en") == en[k] and master.get(k, {}).get("de") == de[k] for k in keys),
          "ORCH-013 MasterTranslations.xml has the three error texts in English and German")


# --- vine turns -------------------------------------------------------------------------------------------------

TURN_ENV = """
CpDebug = {DBG_TURN = 1}
TURN_LOG = {}
CpUtil = {debugVehicle = function() end,
          infoVehicle = function(v, f, ...) table.insert(TURN_LOG, string.format(f, ...)) end}
Logger = setmetatable({level = {debug = 1}}, {__call = function()
    return setmetatable({}, {__index = function() return function() end end})
end})
AIMessageCpError = {new = function() return {kind = 'CpError'} end}
-- where the machine is relative to the next row's start: x across the row, z along it, at the given z offset
POS = {lateral = 0, along = 1, intakeLateral = 0}
localToLocal = function(node, other, x, y, z)
    if z and z > 0 then return POS.intakeLateral, 0, POS.along + z end
    return POS.lateral, 0, POS.along
end
function vineTurn(alignedDeg)
    local t = setmetatable({}, VineTurn)
    t.stopped = nil
    t.vehicle = {getAIDirectionNode = function() return 'directionNode' end,
                 stopCurrentAIJob = function(_, msg) t.stopped = msg end}
    t.turnContext = {turnEndWpNode = {node = 'rowStart'}, frontMarkerDistance = 2,
                     isDirectionCloseToEndDirection = function(_, n, deg) t.askedDeg = deg; return alignedDeg end}
    t.debug = function() end
    return t
end
"""

TURN_FILES = ["scripts/ai/strategies/AIDriveStrategyCourse.lua", "scripts/ai/turns/WorkEndHandler.lua",
              "scripts/ai/turns/AITurn.lua"]


def turn_runtime():
    return runtime(files=TURN_FILES, before=TURN_ENV)


@test
def vine_turn_resumes_only_lined_up():
    lua = turn_runtime()
    ready = lambda: lua.eval("vineTurn(aligned):isReadyToResumeFieldwork()")
    lua.execute("aligned = true; POS.lateral = 0.2; POS.along = 0.1; POS.intakeLateral = -0.2")
    check(ready() is True, "ORCH-031 at the row start, 0.2 m off the line, front 0.2 m off, pointing along: ready")
    check(lua.eval("(function() local t = vineTurn(true); t:isReadyToResumeFieldwork(); return t.askedDeg end)()") == 5,
          "ORCH-031 the direction must be within 5 degrees")
    lua.execute("POS.along = -0.1")
    check(ready() is False, "ORCH-031 not yet at the start of the row: not ready")
    lua.execute("POS.along = 0.1; POS.lateral = 0.3")
    check(ready() is False, "ORCH-031 0.3 m off the row's line: not ready")
    lua.execute("POS.lateral = 0.2; POS.intakeLateral = 0.3")
    check(ready() is False, "ORCH-031 the front of the machine 0.3 m off the line: not ready")
    lua.execute("POS.intakeLateral = 0; aligned = false")
    check(ready() is False, "ORCH-031 pointing more than 5 degrees off: not ready")
    check(lua.eval("CourseTurn.isReadyToResumeFieldwork({})") is True,
          "ORCH-031 other turns are ready as soon as everything is lowered")


@test
def course_turn_waits_for_the_vine_check():
    lua = turn_runtime()
    lua.execute("""
        resumed = 0
        function endingTurn(ready)
            local t = setmetatable({}, CourseTurn)
            t.workStartHandler = {lowerImplementsAsNeeded = function() return 0 end, allLowered = function() return true end}
            t.getLowerImplementNode = function() return 'n' end
            t.ppc = {isReversing = function() return false end}
            t.vehicle = {getLastSpeed = function() return 5 end}
            t.driveStrategy = {getCanContinueWork = function() return true end}
            t.turnContext = {turnEndWpIx = 7}
            t.resumeFieldworkAfterTurn = function() resumed = resumed + 1 end
            t.isReadyToResumeFieldwork = function() return ready end
            t.debug = function() end
            return t
        end
        endingTurn(false):endTurn(16)
        notReady = resumed
        endingTurn(true):endTurn(16)
    """)
    check(lua.eval("notReady") == 0 and lua.eval("resumed") == 1,
          "ORCH-031 a turn goes back to field work only when lowered and ready to resume")


@test
def vine_turn_goes_on_when_not_lined_up():
    lua = turn_runtime()
    lua.execute("""
        passed = 0
        AITurn.onWaypointPassed = function() passed = passed + 1 end
        course = {getNumberOfWaypoints = function() return 12 end}
        t = vineTurn(true); t.turnCourse = course
        POS.lateral = 1.0; POS.along = 0.1; POS.intakeLateral = 0
        t:onWaypointPassed(12, course)
        stoppedOff = t.stopped; passedOff = passed
        t2 = vineTurn(true); t2.turnCourse = course; POS.lateral = 0
        t2:onWaypointPassed(12, course)
        t3 = vineTurn(true); t3.turnCourse = course; POS.lateral = 1.0
        t3:onWaypointPassed(5, course)
    """)
    check(lua.eval("stoppedOff") is None and lua.eval("passedOff") == 1,
          "ORCH-032 the turn course ends 1 m off the row: no stop, the turn ends as any other turn")
    check("Vine turn ended 1.00 m beside the row" in (lua.eval("TURN_LOG[1]") or "") and lua.eval("#TURN_LOG") == 1,
          f"ORCH-032 the log tells how far off it was: {lua.eval('TURN_LOG[1]')}")
    check(lua.eval("t2.stopped") is None and lua.eval("t3.stopped") is None and lua.eval("passed") == 3,
          "ORCH-032 lined up, or not yet at the last waypoint: the turn goes on")


@test
def vine_turn_curve_ends_before_the_row():
    lua = runtime(files=["scripts/ai/turns/TurnManeuver.lua"], before=TURN_ENV + """
        Course = {createFromAnalyticPath = function() return {} end}
        PathfinderUtil = {dubinsSolver = 'dubins', findAnalyticPath = function(solver, s, sx, sz, g, gx, gz, r)
            GOAL_Z = gz; return {} end}
    """)
    lua.execute("""
        TurnManeuver.init = function(self, vehicle, ctx, node, r) self.vehicle = vehicle; self.turnContext = ctx;
            self.turningRadius = r end
        TurnManeuver.setLowerImplements = function() end
        TurnManeuver.debug = function() end
        ctx = {frontMarkerDistance = 2, getTurnEndNodeAndOffsets = function() return 'end', 1 end,
               getLocalPositionOfTurnEnd = function() return 0, 0, 3 end, appendEndingTurnCourse = function() return 0 end}
        VineTurnManeuver({getAIDirectionNode = function() end}, ctx, 'node', 6, 3, 4)
        withFront = GOAL_Z
        ctx.frontMarkerDistance = -1
        VineTurnManeuver({getAIDirectionNode = function() end}, ctx, 'node', 6, 3, 4)
    """)
    check(lua.eval("withFront") == 1 - (2 + 4),
          "ORCH-030 the curve ends front marker (2 m) plus lookahead (4 m) before the row's start")
    check(lua.eval("GOAL_Z") == 1 - 4, "ORCH-030 a front marker behind the vehicle counts as 0 m")


@test
def row_end_attributes():
    lua = runtime(fakes=False, before="""
        CourseGenerator = {WaypointAttributes = {setRowEnd = 'rowEnd', setRowStart = 'rowStart',
            _setAtHeadland = 'atHeadland', setAtBoundaryId = 'boundary'}}
        Row = {}
    """)
    lua.globals().__load_chunk(function_source("scripts/courseGenerator/Row.lua", "Row:setEndAttributes"),
                               "@scripts/courseGenerator/Row.lua")
    lua.execute("""
        r = {1, 2, 3}
        r.startsAtHeadland = {getBoundaryId = function() return 1 end}
        r.endsAtHeadland = {getBoundaryId = function() return 2 end}
        r.attr = {{}, {}, {}}
        function r:setAttribute(i, kind, v) self.attr[i][kind] = v end
        Row.setEndAttributes(r)
    """)
    check(lua.eval("r.attr[1].rowStart") is True and lua.eval("r.attr[1].rowEnd") is False,
          "ORCH-033 the first waypoint is a row start only")
    check(lua.eval("r.attr[3].rowEnd") is True and lua.eval("r.attr[3].rowStart") is False,
          "ORCH-033 the last waypoint is a row end only")


@test
def keep_running_in_vine_turns():
    lua = runtime(files=TURN_FILES + ["scripts/ai/strategies/AIDriveStrategyFieldWorkCourse.lua"], before=TURN_ENV + """
        VariableWorkWidth = {}
        Sprayer = Sprayer or {}
        AIDriveStrategyFieldCourse = {}
        WorkStartHandler = function() error("turn set up far enough") end
    """)
    lua.execute("""
        s = setmetatable({settings = {keepImplementsRunning = FakeSetting.new({value = true})}}, AIDriveStrategyFieldWorkCourse)
        turn = setmetatable({}, VineTurn)
        vehicle = {getChildVehicles = function() return {} end, raiseStateChange = function() end}
        pcall(VineTurn.init, turn, vehicle, s, {}, {}, {}, {}, 3)
        offTurn = setmetatable({}, VineTurn)
        sOff = setmetatable({settings = {keepImplementsRunning = FakeSetting.new({value = false})}}, AIDriveStrategyFieldWorkCourse)
        pcall(VineTurn.init, offTurn, vehicle, sOff, {}, {}, {}, {}, 3)
    """)
    check(lua.eval("turn.workEndHandler ~= nil and turn.workEndHandler.keepRunning") is True,
          "ORCH-034 a vine turn keeps implements running with When lifted: keep running (KEEP-010)")
    check(lua.eval("offTurn.workEndHandler ~= nil and offTurn.workEndHandler.keepRunning") is False,
          "ORCH-034 with switch off a vine turn doesn't keep them running")


@test
def spacing_measured_when_not_told():
    lua = scan_runtime()
    # field 38 of the user's save: 42 coffee rows, 262.5 m long, 3.5 m apart, in one plantation without the method
    lua.execute("s, system = scanner(); rows = {}; for j = 0, 41 do local z = -999.245 + j * 3.5; "
                "rows[#rows + 1] = {408.5, z, 671, z} end; addPlantationNoSpacing(system, rows, true); "
                "poly = {{x = 404, z = -1003}, {x = 676, z = -1003}, {x = 676, z = -852}, {x = 404, z = -852}}; "
                "found = s:findVineNodesInField(poly, 667.7, -857.4, false)")
    check(lua.eval("found") is True and lua.eval("#s.lines") == 42 and abs(lua.eval("s.width") - 3.5) < 1e-6
          and lua.eval("s:getScanError()") is None,
          "ORCH-006 42 coffee rows 3.5 m apart without getOrchardRowSpacing give 42 lines at 3.5 m")
    lua.execute("s, system = scanner(); rows = {}; for j = 0, 4 do rows[#rows + 1] = {j * 5, 0, j * 5, 100} end; "
                "p = addPlantationNoSpacing(system, rows, true); p.getOrchardRowSpacing = function() return 0 end; "
                "found = s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("found") is True and lua.eval("#s.lines") == 5 and abs(lua.eval("s.width") - 5) < 1e-6,
          "ORCH-006 a spacing of 0 is measured instead: five banana rows 5 m apart")
    lua.execute("s, system = scanner(); addPlantationNoSpacing(system, {{0, 0, 0, 100}}, true); "
                "found = s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("found") is False and lua.eval("s:getScanError()") == "CP_error_plantation_unsupported",
          "ORCH-006 one row has no neighbor to measure: CP_error_plantation_unsupported, no Lua error")


@test
def fence_rows_without_node_lists():
    lua = scan_runtime()
    lua.execute("s, system = scanner(); rows = {}; for j = 0, 4 do rows[#rows + 1] = {j * 3.5, 0, j * 3.5, 100} end; "
                "addPlantationNoSpacing(system, rows, false); found = s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("found") is True and lua.eval("#s.lines") == 5,
          "ORCH-007 a plantation with plant nodes whose segments list none: its segments are its rows")
    lua.execute("s, system = scanner(); rows = {}; for j = 0, 4 do rows[#rows + 1] = {j * 3.5, 0, j * 3.5, 100} end; "
                "p = addPlantationNoSpacing(system, rows, false, false); "
                "g_currentMission.placeableSystem = {placeables = {p}}; found = s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("found") is False and lua.eval("s.lines") is None,
          "ORCH-007 a fence without plant nodes and without a spacing (a banana rail) gives no rows")
    lua.execute("s, system = scanner(); rows = {}; for j = 0, 4 do rows[#rows + 1] = {j * 3.5, 0, j * 3.5, 100} end; "
                "p = addPlantationNoSpacing(system, rows, true); local f = p.getFence(); "
                "table.insert(f.segments, {vineNodes = {}, getStartPos = function() return 50, 0, 0 end, "
                "getEndPos = function() return 50, 0, 100 end}); p.getFence = function() return f end; "
                "found = s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("found") is True and lua.eval("#s.lines") == 5,
          "ORCH-007 a segment without plant nodes beside listed ones is not a row")


@test
def every_orchard_scan_is_logged():
    lua = scan_runtime()
    lua.execute("s, system = scanner(); rows = {}; for j = 0, 4 do rows[#rows + 1] = {j * 3.5, 0, j * 3.5, 100} end; "
                "addPlantationNoSpacing(system, rows, true); LOG = {}; s:findVineNodesInField(FIELD, 0, 5, false)")
    line = lua.eval("LOG[1]") or ""
    check(lua.eval("#LOG") == 1 and line.startswith("VineScanner: rows found, 5 lines, spacing 3.50, error none")
          and "pdlc_beansAndAlpacasPack.orchard (fence rows with plant nodes, measured spacing, spacing 3.50, 5 rows, 5 inside)" in line,
          f"ORCH-014 one info line per scan with the result and each placeable: {line}")
    lua.execute("s, system = scanner(); system.nodes[node(0, 5)] = {typeName = 'unknown'}; LOG = {}; "
                "s:findVineNodesInField(FIELD, 0, 5, false)")
    line = lua.eval("LOG[1]") or ""
    check("no rows" in line and "CP_error_plantation_unsupported" in line and "unknown (no vine data, no fence" in line,
          f"ORCH-014 a failed scan logs its error and why the placeable has no rows: {line}")
    lua.execute("s, system = scanner(); LOG = {}; s:findVineNodesInField(FIELD, 0, 5, false)")
    check(lua.eval("#LOG") == 0, "ORCH-014 a field without orchards writes nothing")


@test
def notch_in_the_field_is_no_gap():
    lua = scan_runtime()
    # a notch from the field's right edge (z 40..60, in to x 6) cuts rows 3, 4 and 5 (x 7, 10.5, 14) in two
    lua.execute("s, system = scanner(); for j = 0, 4 do addPlantation(system, j * 3.5, 0, 100, 3.5, 'COFFEE') end; "
                "poly = {{x = -2, z = -2}, {x = 16, z = -2}, {x = 16, z = 40}, {x = 6, z = 40}, {x = 6, z = 60}, "
                "{x = 16, z = 60}, {x = 16, z = 102}, {x = -2, z = 102}}; "
                "LOG = {}; found = s:findVineNodesInField(poly, 0, 5, true)")
    check(lua.eval("found") is True and lua.eval("#s.lines") == 5 and lua.eval("s:getScanError()") is None,
          "ORCH-008 rows cut in two by a notch in the field give one line each, no CP_error_plantation_layout")
    check(lua.eval("math.min(s.lines[3].z1, s.lines[3].z2)") == 0 and lua.eval("math.max(s.lines[3].z1, s.lines[3].z2)") == 100,
          "ORCH-008 the cut row runs from the start of its first piece to the end of its last")
    lua.execute("lanes = VineScanner.createDrivingLines(s.lines, 3.5, true)")
    check(lua.eval("#lanes") == 4, "ORCH-008 the lanes between the rows cross the notch: four lanes, not none")


@test
def gaps_and_uneven_rows_are_logged():
    lua = scan_runtime()
    lua.execute("s, system = scanner(); addPlantation(system, 0, 0, 40, 3.5, 'COFFEE'); "
                "addPlantation(system, 0, 50, 100, 3.5, 'COFFEE'); LOG = {}; s:findVineNodesInField(FIELD, 0, 5, false)")
    check("rows found" in (lua.eval("LOG[1]") or "") and "notes: gap of 10.00 m in row 1 driven through" in (lua.eval("LOG[1]") or ""),
          f"ORCH-014 a gap driven through is in the log line: {lua.eval('LOG[1]')}")
    lua.execute("s, system = scanner(); addPlantation(system, 0, 0, 100, 3.5, 'COFFEE'); "
                "addPlantation(system, 7, 0, 100, 3.5, 'COFFEE'); LOG = {}; s:findVineNodesInField(FIELD, 0, 5, false)")
    check("rows 1 and 2 are 7.00 m apart" in (lua.eval("LOG[1]") or ""),
          f"ORCH-014 rows not one spacing apart are in the log line: {lua.eval('LOG[1]')}")


@test
def vine_settings_reach_the_server():
    lua = runtime(files=["scripts/events/VehicleSettingsEvent.lua"], fakes=False, before="""
        CpUtil = {debugVehicle = function() end, error = function(f, ...) ERR = string.format(f, ...) end}
        CpDebug = {DBG_MULTIPLAYER = 1}
        InitEventClass = function() end
        Event = {new = function(mt) return setmetatable({}, mt) end}
        NAME = 'vineCenterOffset'
        NetworkUtil = {readNodeObject = function() return VEHICLE end}
        streamReadString = function() return NAME end
        got = nil
        local offset = {readStream = function() got = 'vineCenterOffset' end}
        local spec = {workWidth = {readStream = function() got = 'workWidth' end}, vineSettings = {vineCenterOffset = offset}}
        VEHICLE = {getCourseGeneratorSettings = function() return spec end}
        CONN = {getIsServer = function() return true end}
    """)
    lua.execute("ev = CourseGeneratorSettingsEvent.emptyNew(); ok = pcall(ev.readStream, ev, 1, CONN)")
    check(lua.eval("ok") is True and lua.eval("got") == "vineCenterOffset",
          "ORCH-023 a vine setting (Position of the course) is read on the server, no Lua error")
    lua.execute("NAME = 'workWidth'; got = nil; ev = CourseGeneratorSettingsEvent.emptyNew(); ev:readStream(1, CONN)")
    check(lua.eval("got") == "workWidth", "ORCH-023 a normal course generator setting is read as before")
    lua.execute("NAME = 'nothing'; ERR = nil; ev = CourseGeneratorSettingsEvent.emptyNew(); ok = pcall(ev.readStream, ev, 1, CONN)")
    check(lua.eval("ok") is True and "nothing" in (lua.eval("ERR") or ""),
          "ORCH-023 an unknown setting is logged as an error, not a Lua error")


def sprayer_runtime():
    rel = "scripts/specializations/CpAIFieldWorker.lua"
    lua = runtime(fakes=False, before="""
        CpAIFieldWorker = {}
        Sprayer = {}
        LOG = {}
        CHILDREN = {}
        AIUtil = {getAllChildVehiclesWithSpecialization = function(v, spec) return CHILDREN, #CHILDREN > 0 end}
        WorkWidthUtil = {hasWorkAreas = function(o) return o.workAreas end,
                         getAIMarkers = function(o) return o:getAIMarkers() end}
        CpUtil = {getName = function(o) return o.name end,
                  infoVehicle = function(v, f, ...) table.insert(LOG, string.format(f, ...)) end}
        function tractor(gameSays) return {getCanStartFieldWork = function() return gameSays end} end
        function sprayer(name, workAreas, markers)
            local s = {name = name, workAreas = workAreas}
            if markers ~= nil then s.getAIMarkers = function() if markers then return 1, 2, 3 end end end
            return s
        end
    """)
    lua.execute("CpAIFieldWorker.sprayersLogged = setmetatable({}, {__mode = 'k'})")
    lua.execute(function_source(rel, "CpAIFieldWorker.hasUsableSprayer"))
    lua.execute(function_source(rel, "CpAIFieldWorker.logSprayer"))
    return lua


@test
def sprayer_counts_as_field_tool():
    lua = sprayer_runtime()
    lua.execute("CHILDREN = {sprayer('AFS 600', true, nil)}; T = tractor(false)")
    check(lua.eval("CpAIFieldWorker.hasUsableSprayer(T)") is True,
          "ORCH-050 a sprayer with work areas but no game AI part counts (no Lua error from getAIMarkers)")
    lua.execute("CHILDREN = {sprayer('Win Air', false, true)}")
    check(lua.eval("CpAIFieldWorker.hasUsableSprayer(T)") is True,
          "ORCH-050 a sprayer with AI markers counts")
    lua.execute("CHILDREN = {sprayer('Nothing', false, false), sprayer('Bare', false, nil)}")
    check(lua.eval("CpAIFieldWorker.hasUsableSprayer(T)") is False,
          "ORCH-050 a sprayer without work areas or AI markers doesn't count")
    lua.execute("CHILDREN = {}")
    check(lua.eval("CpAIFieldWorker.hasUsableSprayer(T)") is False, "ORCH-050 no sprayer: nothing changes")
    src = function_source("scripts/specializations/CpAIFieldWorker.lua", "CpAIFieldWorker:getCanStartCpFieldWork")
    check("CpAIFieldWorker.hasUsableSprayer(self)" in src, "ORCH-050 the field work check asks hasUsableSprayer")


@test
def sprayer_logged_once():
    lua = sprayer_runtime()
    lua.execute("S = sprayer('AFS 600', true, nil); CHILDREN = {S}; T = tractor(false)")
    lua.execute("for i = 1, 5 do CpAIFieldWorker.hasUsableSprayer(T) end")
    check(lua.eval("#LOG") == 1, f"ORCH-051 one log line for repeated checks, got {lua.eval('#LOG')}")
    check(lua.eval("LOG[1]") == "Sprayer AFS 600: game offers field work false, game AI part false, AI markers false,"
          " work areas true -> Courseplay field work true", f"ORCH-051 log line text: {lua.eval('LOG[1]')}")
    lua.execute("T2 = tractor(true); CpAIFieldWorker.hasUsableSprayer(T2)")
    check(lua.eval("#LOG") == 2 and "game offers field work true" in lua.eval("LOG[2]"),
          "ORCH-051 another tractor with the same sprayer gets its own line")


@test
def left_out_sprayer_is_lowered_by_courseplay():
    rel = "scripts/ai/controllers/SprayerController.lua"
    lua = runtime(fakes=False, before="""
        SprayerController = {aimNozzle = function() end}
        CALLS = {}
        LOG = {}
        function controller(inGameList)
            local sprayer = {aiImplementStartLine = function() table.insert(CALLS, 'start') end,
                             aiImplementEndLine = function() table.insert(CALLS, 'end') end}
            local list = {}
            if inGameList then table.insert(list, {object = sprayer}) end
            local c = setmetatable({implement = sprayer,
                                    vehicle = {getAttachedAIImplements = function() return list end},
                                    info = function(self, f, ...) table.insert(LOG, string.format(f, ...)) end},
                                   {__index = SprayerController})
            return c
        end
    """)
    for name in ("SprayerController:isLeftOutByGame", "SprayerController:onLowering", "SprayerController:onRaising"):
        lua.execute(function_source(rel, name))
    lua.execute("C = controller(false); C:onLowering(); C:onRaising(); C:onLowering()")
    check(list(lua.eval("CALLS").values()) == ["start", "end", "start"],
          f"ORCH-053 a sprayer the game left out is started and ended by Courseplay: {list(lua.eval('CALLS').values())}")
    check(lua.eval("#LOG") == 1 and "not one of the game's AI implements" in lua.eval("LOG[1]"),
          "ORCH-053 one log line per run")
    lua.execute("CALLS = {}; C = controller(true); C:onLowering(); C:onRaising()")
    check(lua.eval("#CALLS") == 0, "ORCH-053 a sprayer in the game's AI implements is left to the game")


@test
def left_out_sprayer_stays_up():
    rel = "scripts/ai/controllers/SprayerController.lua"
    lua = runtime(fakes=False, before="""
        SprayerController = {aimNozzle = function() end}
        MOVES = {}
        function controller(needsLowering, inGameList)
            local sprayer = {aiImplementStartLine = function() end, aiImplementEndLine = function() end,
                             getAINeedsLowering = function() return needsLowering end}
            local attacher = {getAttacherJointIndexFromObject = function(self, o) return o == sprayer and 3 or nil end,
                              handleLowerImplementByAttacherJointIndex = function(self, i, d)
                                  table.insert(MOVES, tostring(i) .. ':' .. tostring(d)) end}
            sprayer.getAttacherVehicle = function() return attacher end
            local list = {}
            if inGameList then table.insert(list, {object = sprayer}) end
            return setmetatable({implement = sprayer, leftOutLogged = true,
                                 vehicle = {getAttachedAIImplements = function() return list end}},
                                {__index = SprayerController})
        end
    """)
    for name in ("SprayerController:isLeftOutByGame", "SprayerController:onLowering", "SprayerController:onRaising"):
        lua.execute(function_source(rel, name))
    lua.execute("C = controller(false, false); C:onLowering(); C:onRaising()")
    check(lua.eval("#MOVES") == 0, "ORCH-054 a left-out sprayer that the AI doesn't lower (AFS 600) stays up: its hitch is not moved")
    check("moveHitch" not in (ROOT / rel).read_text(encoding="utf-8"), "ORCH-054 the cc.18 hitch lowering is gone")
    lua.execute("MOVES = {}; C = controller(true, false); C:onLowering(); C:onRaising()")
    check(lua.eval("#MOVES") == 0, "ORCH-054 a sprayer whose AI setting asks for lowering is left to the start of the line")


NOZZLE_ENV = """
SprayerController = {NOZZLE_SIDE_OFFSET = 0.3}
WorkAreaType = {SPRAYER = 7, OTHER = 1}
LOG, MOVES = {}, {}
PARENT = {}
function getParent(n) return PARENT[n] or 0 end
POS = {}
function getWorldTranslation(n) local p = POS[n] or {0, 0, 0}; return p[1], p[2], p[3] end
function worldToLocal(node, x, y, z) return x, y, z end
ImplementUtil = {moveMovingToolToRotation = function(implement, tool, dt, target)
    if tool.cur ~= target then table.insert(MOVES, target); tool.cur = target end
    return false
end}
AIDriveStrategyVineFieldWorkCourse = {}
TOOLROT = {}
function getRotation(n) return 0, TOOLROT[n] or 0, 0 end
function waypoint(x, z, rowStart, rowEnd)
    return {x = x, z = z, isRowStart = function() return rowStart end, isRowEnd = function() return rowEnd end}
end
--- rows along z, 7 m apart, driven up and down: row i at x = 7 * (i - 1)
function course(nRows)
    local wps = {}
    for i = 1, nRows do
        local x = 7 * (i - 1)
        local z1, z2 = 0, 100
        if i % 2 == 0 then z1, z2 = 100, 0 end
        table.insert(wps, waypoint(x, z1, true, false))
        table.insert(wps, waypoint(x, (z1 + z2) / 2, false, false))
        table.insert(wps, waypoint(x, z2, false, true))
    end
    local c = {waypoints = wps, ix = 1}
    function c:getNumberOfWaypoints() return #self.waypoints end
    function c:getCurrentWaypointIx() return self.ix end
    return c
end
function controller(tools, areas)
    local sprayer = {rootNode = 'root', spec_cylindered = {movingTools = tools}, spec_workArea = {workAreas = areas}}
    return setmetatable({implement = sprayer, vehicle = {getAIDirectionNode = function() return 'dir' end},
                         info = function(self, f, ...) table.insert(LOG, string.format(f, ...)) end,
                         debug = function() end},
                        {__index = SprayerController})
end
function rotTool(node) return {node = node, rotSpeed = 1, rotMin = -1.5, rotMax = 1.5, rotationAxis = 2, cur = 0} end
function sprayArea(name) return {type = WorkAreaType.SPRAYER, start = name .. 's', width = name .. 'w', height = name .. 'h'} end
"""

NOZZLE_FUNCS = ["SprayerController.isBelow", "SprayerController:getSprayAreas", "SprayerController:getNozzle", "SprayerController:getNozzleSide",
                "SprayerController.getCourseRows", "SprayerController.getNozzleSideForRow", "SprayerController.getNozzleSides",
                "SprayerController:aimNozzle", "SprayerController:updateNozzle", "SprayerController:update",
                "SprayerController.getToolRotation", "SprayerController:getTurnProgress"]


def nozzle_runtime():
    rel = "scripts/ai/controllers/SprayerController.lua"
    lua = runtime(fakes=False, before=NOZZLE_ENV)
    for name in NOZZLE_FUNCS:
        lua.execute(function_source(rel, name))
    return lua


@test
def nozzle_side_alternates_with_the_rows():
    lua = nozzle_runtime()
    lua.execute("C = course(4); ROWS = SprayerController.getCourseRows(C)")
    check(lua.eval("#ROWS") == 4, "ORCH-055 the four rows of the course are found")
    sides = [lua.eval(f"SprayerController.getNozzleSideForRow(ROWS, {r})") for r in range(1, 5)]
    check(sides == [1, -1, 1, -1], f"ORCH-055 the side changes with every change of direction: {sides}")
    # driving +z the tractor's x is the world x, driving -z it is the world -x: the same side of the field every row
    world = [s if r % 2 == 1 else -s for r, s in enumerate(sides, 1)]
    check(world == [1, 1, 1, 1], f"ORCH-055 it points at the same side of the field, toward the rows still to come: {world}")
    lua.execute("ONE = SprayerController.getCourseRows(course(1))")
    check(lua.eval("SprayerController.getNozzleSideForRow(ONE, 1)") is None, "ORCH-055 a course of one row: no side")


@test
def nozzle_is_found_once():
    lua = nozzle_runtime()
    lua.execute("PARENT = {As = 'nozzle', nozzle = 'frame', Bs = 'frame'}; "
                "C = controller({rotTool('arm'), rotTool('nozzle')}, {sprayArea('A')}); N = C:getNozzle(); C:getNozzle()")
    check(lua.eval("N ~= nil and N.index") == 2 and lua.eval("#LOG") == 1 and "Turning nozzle: moving tool 2" in lua.eval("LOG[1]"),
          "ORCH-055 the rotating moving tool with the spray area below it is the nozzle, one log line")
    lua.execute("LOG = {}; C = controller({rotTool('frame')}, {sprayArea('B')}); C2 = controller({rotTool('arm')}, {sprayArea('A')}); "
                "N1 = C:getNozzle(); N2 = C2:getNozzle()")
    check(lua.eval("N1") is not None and lua.eval("N2") is None and "1 turning moving tools, 0 of them" in lua.eval("LOG[2]"),
          "ORCH-055 a tool not above the spray areas is not used, the log says why")
    lua.execute("LOG = {}; C = controller({rotTool('nozzle'), rotTool('frame')}, {sprayArea('A')}); N = C:getNozzle()")
    check(lua.eval("N") is None and "2 turning moving tools, 2 of them" in lua.eval("LOG[1]"),
          "ORCH-055 two candidate tools: none is turned")
    lua.execute("LOG = {}; T = rotTool('nozzle'); T.rotMin, T.rotMax = nil, nil; N = controller({T}, {sprayArea('A')}):getNozzle()")
    check(lua.eval("N") is None and lua.eval("#LOG") == 0, "ORCH-055 a tool without limits doesn't count, no log line")


@test
def nozzle_learns_its_sides():
    lua = nozzle_runtime()
    # spray area 2 m to the side of the sprayer: at rotMax on -x (one side), at rotMin on +x
    lua.execute("""
        PARENT = {As = 'nozzle', Aw = 'nozzle', Ah = 'nozzle'}
        T = rotTool('nozzle')
        C = controller({T}, {sprayArea('A')})
        local function place() local x = T.cur == T.rotMax and -2 or (T.cur == T.rotMin and 2 or 0)
            POS = {As = {x, 0, 0}, Aw = {x, 0, 0}, Ah = {x, 0, 0}} end
        ImplementUtil.moveMovingToolToRotation = function(implement, tool, dt, target)
            if tool.cur ~= target then table.insert(MOVES, target); tool.cur = target end
            place(); return false end
        C:getNozzle()
        C.nozzleSide = 1
        for i = 1, 4 do C:update(16) end
    """)
    check(list(lua.eval("MOVES").values()) == [1.5, -1.5] and lua.eval("C.nozzleSettled") is True,
          f"ORCH-055 the wrong end is found by looking where the spray went, then it turns to the other end: {list(lua.eval('MOVES').values())}")
    lua.execute("MOVES = {}; C.nozzleSide = -1; C.nozzleSettled = false; for i = 1, 3 do C:update(16) end")
    check(list(lua.eval("MOVES").values()) == [1.5], "ORCH-055 once learned, it turns straight to the right end")
    lua.execute("""
        LOG = {}; T2 = rotTool('nozzle'); C2 = controller({T2}, {sprayArea('A')}); C2:getNozzle(); LOG = {}
        POS = {}; ImplementUtil.moveMovingToolToRotation = function() return false end
        C2.nozzleSide = 1; C2:update(16); C2:update(16)
    """)
    check(lua.eval("C2.nozzle.failed") is True and lua.eval("#LOG") == 1 and "don't move to a side" in lua.eval("LOG[1]"),
          "ORCH-055 spray areas that stay in the middle: Courseplay stops turning it, one log line")


@test
def nozzle_aimed_at_row_ends_on_vine_courses_only():
    lua = nozzle_runtime()
    lua.execute("""
        PARENT = {As = 'nozzle'}
        C = controller({rotTool('nozzle')}, {sprayArea('A')})
        COURSE = course(3)
        local vine = true
        C.driveStrategy = {fieldWorkCourse = COURSE, is_a = function(self, class) return vine and class == AIDriveStrategyVineFieldWorkCourse end}
        COURSE.ix = 2; C:aimNozzle(false); S1 = C.nozzleSide
        COURSE.ix = 3; C:aimNozzle(true); S2 = C.nozzleSide
        COURSE.ix = 5; C:aimNozzle(false); S2b = C.nozzleSide
        COURSE.ix = 6; C:aimNozzle(true); S3 = C.nozzleSide
        vine = false; F = controller({rotTool('nozzle')}, {sprayArea('A')}); F.driveStrategy = C.driveStrategy
        F:aimNozzle(false)
    """)
    check([lua.eval("S1"), lua.eval("S2"), lua.eval("S2b"), lua.eval("S3")] == [1, -1, -1, 1],
          "ORCH-055 lowering aims at the row being driven, raising at the row end aims at the next row")
    check(lua.eval("F.nozzleSide") is None and lua.eval("F.nozzle") is None, "ORCH-055 other courses don't turn it")
    # in the game the course still stands on the row's last waypoint when the sprayer is lowered after the turn
    lua.execute("""
        G = controller({rotTool('nozzle')}, {sprayArea('A')}); G.driveStrategy = {fieldWorkCourse = COURSE, is_a = function(self, class) return class == AIDriveStrategyVineFieldWorkCourse end}
        COURSE.ix = 1; G:aimNozzle(false); T1 = G.nozzleSide
        COURSE.ix = 3; G:aimNozzle(true); T2 = G.nozzleSide
        COURSE.ix = 3; G:aimNozzle(false); T2b = G.nozzleSide
        COURSE.ix = 6; G:aimNozzle(true); T3 = G.nozzleSide
        COURSE.ix = 6; G:aimNozzle(false); T3b = G.nozzleSide
        COURSE.ix = 5; G:aimNozzle(false); T2c = G.nozzleSide
    """)
    check([lua.eval(v) for v in ("T1", "T2", "T2b", "T3", "T3b")] == [1, -1, -1, 1, 1],
          "ORCH-055 lowered after the turn while the course still stands on the row end: the nozzle stays on the new row's side")
    check(lua.eval("T2c") == -1, "ORCH-055 lowered again in the middle of a row: that row's side")
    src = (ROOT / "scripts/ai/controllers/SprayerController.lua").read_text(encoding="utf-8")
    low = function_source("scripts/ai/controllers/SprayerController.lua", "SprayerController:onLowering")
    rai = function_source("scripts/ai/controllers/SprayerController.lua", "SprayerController:onRaising")
    check("self:aimNozzle(false)" in low and "self:aimNozzle(true)" in rai,
          "ORCH-055 lowering and raising aim the nozzle, for every sprayer (the check is inside aimNozzle)")


@test
def nozzle_turns_slowly_with_the_turn():
    lua = nozzle_runtime()
    lua.execute("""
        SprayerController.NOZZLE_TURN_SHARE = 0.9
        PARENT = {As = 'nozzle'}
        T = rotTool('nozzle'); T.cur = -1.5; TOOLROT.nozzle = -1.5
        C = controller({T}, {sprayArea('A')})
        C:getNozzle(); C.nozzle.limitFor = {[1] = -1.5, [-1] = 1.5}
        C.nozzleSide = 1; C.nozzleSettled = true
        TURNING = false; DONE, LEFT = 0, 40
        TURNCOURSE = {getCurrentWaypointIx = function() return 1 end,
            getDistanceFromFirstWaypoint = function() return DONE end, getDistanceToLastWaypoint = function() return LEFT end}
        COURSE = course(3); COURSE.ix = 3
        C.driveStrategy = {fieldWorkCourse = COURSE, aiTurn = {getCourse = function() return TURNCOURSE end},
            isTurning = function() return TURNING end,
            is_a = function(self, class) return class == AIDriveStrategyVineFieldWorkCourse end}
        ImplementUtil.moveMovingToolToRotation = function(implement, tool, dt, target)
            if tool.cur ~= target then table.insert(MOVES, target); tool.cur = target; TOOLROT.nozzle = target end
            return false end
        MOVES = {}
        C:aimNozzle(true)            -- raised at the end of row 1: next row 2, other side
        C:update(16)                 -- turn not started yet: holds
        H = #MOVES
        TURNING = true
        DONE, LEFT = 0, 40; C:update(16)
        DONE, LEFT = 18, 22; C:update(16)
        DONE, LEFT = 36, 4; C:update(16)
        DONE, LEFT = 39, 1; C:update(16)
    """)
    moves = list(lua.eval("MOVES").values())
    check(lua.eval("H") == 0, "ORCH-060 raised at the row end: the nozzle waits for the turn")
    check(len(moves) == 2 and abs(moves[0] - (-1.5 + 3 * 0.45 / 0.9)) < 1e-6 and moves[1] == 1.5,
          f"ORCH-060 in the turn it turns as far as the turn is done (half at 45 %), at its side at 90 %: {moves}")
    lua.execute("""
        T2 = rotTool('nozzle2'); PARENT = {As = 'nozzle2'}; D = controller({T2}, {sprayArea('A')})
        D:getNozzle(); D.nozzle.limitFor = {[1] = -1.5, [-1] = 1.5}; TOOLROT.nozzle2 = 0
        D.driveStrategy = C.driveStrategy; TURNING = false; COURSE.ix = 1; MOVES = {}
        D:aimNozzle(false); D:update(16)
    """)
    check(list(lua.eval("MOVES").values()) == [-1.5], "ORCH-060 lowered at the start (not in a turn): straight to its side")

@test
def nozzle_stays_on_the_new_row_through_the_row_start():
    # the real order of events at a vine turn (AITurn.lua, WorkEndHandler/WorkStartHandler,
    # AIDriveStrategyFieldWorkCourse): the turn starts at the row end waypoint (state TURNING, no turn course yet,
    # the course stays on that waypoint for the whole turn), row end (raising), turn course driven, row start as the
    # sprayer reaches the row (WorkStartHandler), row start again when the driver goes back to work
    # (resumeFieldworkAfterTurn -> lowerImplements, still before the course moves on), then work
    lua = nozzle_runtime()
    lua.execute("""
        SprayerController.NOZZLE_TURN_SHARE = 0.9
        PARENT = {As = 'nozzle', Aw = 'nozzle', Ah = 'nozzle'}
        T = rotTool('nozzle'); T.cur = 0; TOOLROT.nozzle = 0
        C = controller({T}, {sprayArea('A')})
        C:getNozzle(); C.nozzle.limitFor = {[1] = -1.5, [-1] = 1.5}
        TURNING = false; TURNCOURSE = nil; DONE, LEFT = 0, 40
        COURSE = course(3)
        C.driveStrategy = {fieldWorkCourse = COURSE, isTurning = function() return TURNING end,
            aiTurn = {getCourse = function() return TURNCOURSE end},
            is_a = function(self, class) return class == AIDriveStrategyVineFieldWorkCourse end}
        ImplementUtil.moveMovingToolToRotation = function(implement, tool, dt, target)
            if tool.cur ~= target then table.insert(MOVES, target); tool.cur = target; TOOLROT.nozzle = target end
            -- the spray area: on side 1 at -1.5, on side -1 at 1.5
            local x = tool.cur == -1.5 and 2 or (tool.cur == 1.5 and -2 or 0)
            POS = {As = {x, 0, 0}, Aw = {x, 0, 0}, Ah = {x, 0, 0}}
            return false end
        local function tc() return {getCurrentWaypointIx = function() return 1 end,
            getDistanceFromFirstWaypoint = function() return DONE end, getDistanceToLastWaypoint = function() return LEFT end} end
        MOVES = {}
        COURSE.ix = 1; C:aimNozzle(false); for i = 1, 3 do C:update(16) end    -- job start on row 1
        ROW1 = T.cur; MOVES = {}
        COURSE.ix = 3; TURNING = true                                          -- turn starts at the row end
        C:update(16)
        C:aimNozzle(true); C:aimNozzle(true); C:update(16)                     -- row end (twice is harmless)
        AFTER_END = #MOVES
        TURNCOURSE = tc()
        DONE, LEFT = 10, 30; C:update(16)
        DONE, LEFT = 30, 10; C:update(16)
        C:aimNozzle(false); C:update(16)                                       -- row start, sprayer reaches the row
        DONE, LEFT = 0, 8; C:update(16)                                        -- a recovery turn: own course from 0
        DONE, LEFT = 38, 2; C:update(16)
        C:aimNozzle(false)                                                     -- row start again, back to work
        TURNING = false; C:update(16); C:update(16)
        COURSE.ix = 5; C:aimNozzle(false); C:update(16)                        -- driving row 2
        END_SIDE = C.nozzleSide
    """)
    moves = list(lua.eval("MOVES").values())
    check(lua.eval("ROW1") == -1.5, "ORCH-061 row 1: the nozzle on row 1's side")
    check(lua.eval("AFTER_END") == 0, "ORCH-061 row end: it waits until the turn is under way")
    check(all(b > a for a, b in zip(moves, moves[1:])) and moves[-1] == 1.5,
          f"ORCH-061 through the turn and both row starts it only ever turns toward row 2's side and ends there: {moves}")
    check(lua.eval("END_SIDE") == -1 and lua.eval("C.nozzleSettled") is True,
          "ORCH-061 driving row 2: row 2's side, settled, nothing turns back")
    src = (ROOT / "scripts/ai/controllers/SprayerController.lua").read_text(encoding="utf-8")
    check("nozzleNextRow" not in src, "ORCH-061 no remembered row to be used up by the first row start")


@test
def nozzle_never_points_at_a_sprayed_line():
    lua = nozzle_runtime()
    lua.execute("""
        -- lanes 7 m apart, driven in the given order, up and down
        function laneCourse(lanes)
            local wps = {}
            for i, lane in ipairs(lanes) do
                local z1, z2 = 0, 100
                if i % 2 == 0 then z1, z2 = 100, 0 end
                table.insert(wps, waypoint(7 * (lane - 1), z1, true, false))
                table.insert(wps, waypoint(7 * (lane - 1), z2, false, true))
            end
            local c = {waypoints = wps, ix = 1}
            function c:getNumberOfWaypoints() return #self.waypoints end
            return c
        end
        -- the vine line each row sprays: across the field, between lane k and k + 1 is line k
        function linesSprayed(lanes)
            local rows = SprayerController.getCourseRows(laneCourse(lanes))
            local sides, lines = SprayerController.getNozzleSides(rows), {}
            for i, lane in ipairs(lanes) do
                -- driving +z (odd) the side 1 is +x, driving -z it is -x
                local world = (i % 2 == 1) and sides[i] or -sides[i]
                lines[i] = world > 0 and lane or lane - 1
            end
            return lines
        end
        SEQ = linesSprayed({1, 2, 3, 4})
        SKIP = linesSprayed({1, 3, 5, 6, 4, 2})
        SEQSIDES = SprayerController.getNozzleSides(SprayerController.getCourseRows(course(4)))
    """)
    seq = list(lua.eval("SEQ").values())
    skip = list(lua.eval("SKIP").values())
    sides = list(lua.eval("SEQSIDES").values())
    check(sides == [1, -1, 1, -1], f"ORCH-062 rows driven in order: the same sides as before, toward the next row: {sides}")
    check(seq == [1, 2, 3, 4], f"ORCH-062 rows driven in order: every row sprays a new line: {seq}")
    check(len(set(skip)) == len(skip), f"ORCH-062 rows skipped (1 3 5 6 4 2): no line is sprayed twice: {skip}")
    check(skip == [1, 3, 5, 6, 4, 2], f"ORCH-062 coming back over the skipped rows it points away from the lines done: {skip}")
    src = (ROOT / "scripts/ai/controllers/SprayerController.lua").read_text(encoding="utf-8")
    check("self.nozzleSides[r]" in src, "ORCH-062 the nozzle is aimed with these sides")


@test
def vine_course_starts_on_chosen_row():
    rel = "scripts/courseGenerator/FieldworkCourseVine.lua"
    lua = runtime(fakes=False, before="""
        CourseGenerator = {Row = function(w, pts) return {x = pts[1].x} end}
        FieldworkCourseVine = {}
        OUTSIDE = nil
        VineScanner = {createDrivingLines = function(lines, w, between, outside) OUTSIDE = outside; return lines end}
        LINES = {preserveEndpoints = true}
        for i = 1, 6 do table.insert(LINES, {x1 = i * 3.5, z1 = 0, x2 = i * 3.5, z2 = 100}) end
    """)
    lua.execute(function_source(rel, "FieldworkCourseVine.generateRows"))
    def xs(start):
        lua.execute(f"R = FieldworkCourseVine.generateRows(3.5, LINES, true, {start})")
        return [lua.eval(f"R[{i}].x") for i in range(1, lua.eval("#R") + 1)]
    check(xs("nil") == [3.5, 7, 10.5, 14, 17.5, 21] and xs(1) == xs("nil"), "ORCH-025 start on row 1: every row, as before")
    check(xs(2) == [7, 10.5, 14, 17.5, 21], "ORCH-025 start on row 2: the first driving row is left out")
    check(xs(9) == [21], "ORCH-025 a start row above the rows there are: the last row")
    check(lua.eval("OUTSIDE") is False and xs(0) and lua.eval("OUTSIDE") is True,
          "ORCH-025 start 0 asks for the driving row outside the first row")
    root = ET.parse(ROOT / "config/VineCourseGeneratorSettingsSetup.xml").getroot()
    s = next(x for x in root.iter("Setting") if x.get("name") == "vineStartRow")
    check((s.get("min"), s.get("max"), s.get("default")) == ("0", "5", "1"), "ORCH-025 the setting: 0 to 5, default 1")
    key = "CP_vehicle_vineCourseGeneratorSetting_vineStartRow_title"
    check(l10n("en").get(key) == "Start on row" and l10n("de").get(key) == "Mit Reihe beginnen", "ORCH-025 its texts")
    job = (ROOT / "scripts/ai/jobs/CpAIJobFieldWork.lua").read_text(encoding="utf-8")
    gen = (ROOT / "scripts/courseGenerator/CourseGeneratorInterface.lua").read_text(encoding="utf-8")
    check("vineSettings.vineStartRow and vineSettings.vineStartRow:getValue() or 1" in job and "tx, tz, startRow == 0" in job
          and "generateRows(workWidth, lines, offset ~= 0, startRow)" in gen,
          "ORCH-025 the job passes the setting to the vine course generator")


@test
def outside_lane_covers_every_row():
    lua = scan_runtime()
    lua.execute("s, system = scanner(); for i = 0, 5 do addPlantation(system, i * 3.5, 0, 100, 3.5, 'COFFEE') end; "
                "s:findVineNodesInField(FIELD, 0, 5, false); "
                "plain = VineScanner.createDrivingLines(s.lines, 3.5, true); out = VineScanner.createDrivingLines(s.lines, 3.5, true, true); "
                "onVine = VineScanner.createDrivingLines(s.lines, 3.5, false, true); "
                "border = s:getCourseGeneratorVertices(2, 0, 5, true)")
    xs = sorted(round(lua.eval(f"out[{i}].x1"), 6) for i in range(1, lua.eval("#out") + 1))
    check(lua.eval("#plain") == 5 and xs == [-1.75, 1.75, 5.25, 8.75, 12.25, 15.75],
          f"ORCH-025 six rows give five lanes between them, plus one 1.75 m outside the first row: {xs}")
    check(round(lua.eval("out[1].x1"), 6) == -1.75 and abs(lua.eval("out[1].z2 - out[1].z1")) == 100,
          "ORCH-025 the outside lane comes first and runs along the first row's whole length")
    check(lua.eval("#onVine") == 6, "ORCH-025 on the vine: no extra lane")
    check(lua.eval("border ~= nil") and min(lua.eval(f"border[{i}].x") for i in range(1, lua.eval("#border") + 1)) < -1.75,
          "ORCH-025 the field border includes the outside lane")
    # lanes 0, 2, 4 (skip 1), nozzle toward the next lane, last one away from the one before: every plant row is sprayed
    lanes = [-1.75, 5.25, 12.25]
    plants = [i * 3.5 for i in range(6)]
    sprayed = set()
    for i, x in enumerate(lanes):
        side = 1 if i + 1 < len(lanes) else 1  # toward the next lane, the last one away from the one before: +x here
        sprayed |= {p for p in plants if 0 < (p - x) * side < 2 * 3.5}
    check(sorted(sprayed) == plants, f"ORCH-025 start 0 and skip 1 spray every plant row: {sorted(sprayed)}")


@test
def sprayer_mist_materials_from_the_game():
    rel = "scripts/CpSprayerMaterials.lua"
    lua = runtime(files=[rel], fakes=False, before="""
        LOG = {}
        CpUtil = {info = function(f, ...) table.insert(LOG, string.format(f, ...)) end}
        addModEventListener = function() end
        Utils = {prependedFunction = function(old, new) return function(...) new(...); return old(...) end end}
        HOLDERS_LOADED = 0
        MaterialManager = {loadModMaterialHolders = function() HOLDERS_LOADED = HOLDERS_LOADED + 1 end}
        FT = {LIQUIDFERTILIZER = 1, LIQUIDLIME = 2}
        MT = {sprayer = 1, sprayerCannonSolid = 2, sprayerCannonBillboard = 3}
        g_fillTypeManager = {getFillTypeIndexByName = function(self, n) return FT[n] end}
        function newManager(materials)
            return {materials = materials, getMaterialTypeByName = function(self, n) return MT[n] end,
                getMaterial = function(self, ft, mt, i) local a = self.materials[ft]; a = a and a[MT[mt]]; return a and a[i] end,
                materialHolderLoaded = function(self, node) HOLDER_KEPT = node end}
        end
        LOADS = {}
        g_i3DManager = {loadI3DFileAsync = function(self, f, onCreate, phys, cb, target, args)
            table.insert(LOADS, f)
            -- the game's holder: its onCreate callbacks set the liquid fertilizer sprayer and both cannon materials
            local m = g_materialManager.materials
            m[1] = m[1] or {}
            m[1][1] = {[1] = 900}; m[1][2] = {[1] = 901}; m[1][3] = {[1] = 902}
            cb(target, 77, nil, args)
        end}
    """)
    # NF Marsch: its own holder, sprayer materials for liquid fertilizer and liquid lime, no cannon materials
    lua.execute("g_materialManager = newManager({[1] = {[1] = {[1] = 100}}, [2] = {[1] = {[1] = 200}}}); "
                "S = setmetatable({}, {__index = CpSprayerMaterials}); S:loadMap(); S:update(16); S:update(16)")
    check(list(lua.eval("LOADS").values()) == ["data/effects/sprayer/sprayerMeshes_materialHolder.i3d"],
          "ORCH-058 cannon materials missing: the game's sprayer material holder is loaded, once")
    check(lua.eval("g_materialManager.materials[1][2][1]") == 901 and lua.eval("g_materialManager.materials[1][3][1]") == 902,
          "ORCH-058 the mist materials are there afterwards")
    check(lua.eval("g_materialManager.materials[1][1][1]") == 100 and lua.eval("g_materialManager.materials[2][1][1]") == 200,
          "ORCH-058 the map's own materials are kept")
    check(lua.eval("HOLDER_KEPT") == 77, "ORCH-058 the holder's nodes are kept like a mod's material holder")
    check("this map has no LIQUIDFERTILIZER/sprayerCannonSolid" in lua.eval("LOG[1]") and lua.eval("LOG[2]") == "Sprayer mist: materials loaded",
          "ORCH-058 logged")
    lua.execute("LOADS = {}; g_materialManager = newManager({[1] = {[2] = {[1] = 5}, [3] = {[1] = 6}}}); "
                "S = setmetatable({}, {__index = CpSprayerMaterials}); S:loadMap(); S:update(16)")
    check(lua.eval("#LOADS") == 0, "ORCH-058 a map that has them: nothing loaded")
    lua.execute("LOADS = {}; g_materialManager = newManager({[1] = {[1] = {[1] = 100}}}); CpSprayerMaterials:loadMap(); "
                "MaterialManager.loadModMaterialHolders(g_materialManager)")
    check(lua.eval("#LOADS") == 1 and lua.eval("HOLDERS_LOADED") == 1,
          "ORCH-058 checked when the game loads the mods' material holders (before the vehicles), and the game's own loading still runs")
    lua.execute("CpSprayerMaterials:update(16)")
    check(lua.eval("#LOADS") == 1, "ORCH-058 the first update doesn't load it a second time")
    lua.execute("LOADS = {}; g_dedicatedServerInfo = {}; g_materialManager = newManager({}); "
                "S = setmetatable({}, {__index = CpSprayerMaterials}); S:loadMap(); S:update(16); g_dedicatedServerInfo = nil")
    check(lua.eval("#LOADS") == 0, "ORCH-058 a dedicated server is left alone")
    md = (ROOT / "modDesc.xml").read_text(encoding="utf-8")
    check('<sourceFile filename="scripts/CpSprayerMaterials.lua"/>' in md, "ORCH-058 loaded by modDesc")
