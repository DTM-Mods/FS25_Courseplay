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
