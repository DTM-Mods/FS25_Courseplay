"""Course generator (docs/specs/generator.md, GEN): automatic headlands, row overlap, new courses from the first
waypoint. Runs CpCourseGeneratorSettings.lua, FieldworkContext.lua, CourseGeneratorInterface.lua and
CpCourseManager.lua as shipped."""
from harness import CONSTS, check, near, runtime, test

ENV = """
VariableWorkWidth = {}
Sprayer = Sprayer or {}
XMLValueType = {}
CpDebug = {DBG_COURSES = 1}
CpUtil = {}
Logger = setmetatable({level = {debug = 1}}, {__call = function()
    return setmetatable({lines = {}}, {__index = function(t, k)
        return function(self, fmt, ...)
            local args = {...}
            for i = 1, select("#", ...) do
                if type(args[i]) ~= "number" then args[i] = tostring(args[i]) end
            end
            table.insert(LOG, string.format(fmt, unpack(args, 1, select("#", ...))))
        end
    end})
end})
LOG = {}
Vector = function(x, y) return {x = x, y = y} end
CourseGenerator = {cDefaultHeadlandOverlapPercentage = 7.5, cRowWaypointDistance = 10,
                   RowPatternAlternating = function() return "alternating" end, RowPattern = {}}
CpFieldWorkJobParameters = {START_AT_FIRST_POINT = %d, START_AT_NEAREST_POINT = %d}
""" % (CONSTS["START_AT_FIRST_POINT"], CONSTS["START_AT_NEAREST_POINT"])

FILES = ["scripts/CpObject.lua", "scripts/specializations/CpCourseGeneratorSettings.lua",
         "scripts/specializations/CpCourseManager.lua", "scripts/courseGenerator/FieldworkContext.lua",
         "scripts/courseGenerator/CourseGeneratorInterface.lua"]


def gen_runtime():
    return runtime(files=FILES, before=ENV)


def automatic(lua, width, work, vehicles=1, headlands=3, auto=True):
    lua.execute(f"""
        v = FakeVehicle.new({{generatorOptions = {{workWidth = {work}, headlandWidth = {width}, headlands = {headlands},
                                                 multiTools = {vehicles}, automatic = {str(auto).lower()}}}}})
    """)
    return lua.eval("CpCourseGeneratorSettings.getAutomaticNumberOfHeadlands(v)")


@test
def automatic_number_of_headlands():
    lua = gen_runtime()
    check(automatic(lua, 40, 6) == 7, "GEN-002 40 m / 6 m: 7 headlands (6.67 rounded up)")
    check(automatic(lua, 40, 10) == 4, "GEN-002 40 m / 10 m: exactly 4")
    check(automatic(lua, 40, 12, vehicles=2) == 2, "GEN-002 two 12 m vehicles share 40 m: 2 each (48 m)")
    check(automatic(lua, 40, 39.9) == 2, "GEN-002 a share just over 1 (1.0025) is 2")
    check(automatic(lua, 100, 0.5) == 40, "GEN-002 at most 40 headlands")
    check(automatic(lua, 10, 57) == 1, "GEN-002 at least 1 headland")
    lua.execute("v = FakeVehicle.new({generatorOptions = {headlands = 5}}); v.generator.workWidth.getValue = function() end")
    check(lua.eval("CpCourseGeneratorSettings.getAutomaticNumberOfHeadlands(v)") == 5,
          "GEN-002 without a work width the number stays as it is")
    # a share up to 0.001 over a whole number doesn't count
    lua.execute("v = FakeVehicle.new({generatorOptions = {headlandWidth = 40}}); "
                "v.generator.workWidth.getValue = function() return 40 / 4.0005 end")
    check(lua.eval("CpCourseGeneratorSettings.getAutomaticNumberOfHeadlands(v)") == 4,
          "GEN-002 4.0005 headlands' worth is 4")


@test
def applied_on_update_without_event():
    lua = gen_runtime()
    automatic(lua, 40, 6, headlands=3)
    lua.execute("VehiclePropertyState = {SHOP_CONFIG = 9}; v.generator.workWidth.resetToLoadedValue = function() end")
    lua.execute("CpCourseGeneratorSettings.onUpdate(v)")
    n = lua.eval("v.generator.numberOfHeadlands:getValue()")
    check(n == 7, f"GEN-003 the update sets the number from the width: {n}")
    check(lua.eval("v.generator.numberOfHeadlands.changes[1].noEventSend") is True,
          "GEN-003 set without a network event")
    lua.execute("CpCourseGeneratorSettings.onUpdate(v)")
    check(lua.eval("#v.generator.numberOfHeadlands.changes") == 1, "GEN-003 not set again when it is the same")
    automatic(lua, 40, 6, headlands=3, auto=False)
    lua.execute("v.generator.workWidth.resetToLoadedValue = function() end; CpCourseGeneratorSettings.onUpdate(v)")
    check(lua.eval("v.generator.numberOfHeadlands:getValue()") == 3, "GEN-003 manual headlands stay as they are")
    check(lua.eval("CpCourseGeneratorSettings.isNumberOfHeadlandsDisabled(v)") is False,
          "GEN-001 manual: the number can be changed")
    automatic(lua, 40, 6)
    check(lua.eval("CpCourseGeneratorSettings.isNumberOfHeadlandsDisabled(v)") is True,
          "GEN-001 automatic: the number can't be changed")
    check(lua.eval("CpCourseGeneratorSettings.isHeadlandWidthVisible(v)") is True,
          "GEN-001 automatic: the headland width shows")


@test
def applied_before_generating():
    lua = gen_runtime()
    automatic(lua, 40, 6, headlands=3)
    lua.execute("""
        CourseGenerator.clearDebugObjects = function()
            SEEN = v.generator.numberOfHeadlands:getValue()
            error("stop")
        end
        ok = pcall(CourseGeneratorInterface.generate, CourseGeneratorInterface(), {}, {x = 0, z = 0}, v, v.generator)
    """)
    check(lua.eval("SEEN") == 7, "GEN-003 the number is set from the width before the course is generated")


@test
def row_overlap():
    lua = gen_runtime()
    lua.execute("ctx = CourseGenerator.FieldworkContext({}, 6, 5, 2)")
    check(near(lua.eval("ctx:getCenterRowSpacing()"), 6), "GEN-011 without overlap rows are one work width apart")
    lua.execute("ctx:setRowOverlap(10)")
    check(near(lua.eval("ctx:getCenterRowSpacing()"), 5.4), "GEN-011 10 % overlap: 0.9 work widths apart")
    check(near(lua.eval("ctx.overlap"), 0.075), "GEN-011 the headland overlap stays its own")
    lua.execute("ctx:setCenterRowSpacing(8)")
    check(near(lua.eval("ctx:getCenterRowSpacing()"), 7.2), "GEN-011 the overlap applies to a set row spacing too")
    lua.execute("ctx:setRowOverlap(80)")
    check(near(lua.eval("ctx.rowOverlap"), 0.5), "GEN-011 held to 50 %")
    lua.execute("ctx:setRowOverlap(-5)")
    check(near(lua.eval("ctx.rowOverlap"), 0), "GEN-011 held to 0 %")
    lua.execute("ctx:setRowOverlap(12); ctx:log()")
    check(any("row overlap 12.0" in line for line in lua.eval("LOG").values()), "GEN-011 the log shows the row overlap")


@test
def generator_passes_row_overlap():
    lua = gen_runtime()
    lua.execute("""
        v = FakeVehicle.new({})
        CourseGenerator.clearDebugObjects = function() end
        CourseGenerator.Field = function() return {} end
        CpMathUtil = {pointsFromGame = function(p) return p end}
        local settings = setmetatable({}, {__index = function(t, k)
            return {getValue = function() return k == "rowOverlapPercent" and 15 or 0 end, setValue = function() end}
        end})
        CourseGenerator.FieldworkContext = function()
            return setmetatable({}, {__index = function(t, k)
                if k == "setRowOverlap" then return function(self, p) PASSED = p end end
                if k == "setSharpenCorners" then return function() error("stop") end end
                return function() end
            end})
        end
        pcall(CourseGeneratorInterface.generate, CourseGeneratorInterface(), {}, {x = 0, z = 0}, v, settings)
    """)
    check(lua.eval("PASSED") == 15, "GEN-010 the generator gets the row overlap setting's value")


@test
def new_course_starts_at_first_waypoint():
    lua = gen_runtime()
    first, nearest = CONSTS["START_AT_FIRST_POINT"], CONSTS["START_AT_NEAREST_POINT"]
    lua.execute(f"""
        v = FakeVehicle.new({{}})
        v.cpSettings.startingPoint:setValue({nearest})
        CourseGeneratorInterface():setCourse(v, fieldCourse({{}}))
    """)
    check(lua.eval("v.cpSettings.startingPoint:getValue()") == first,
          "GEN-020 a generated course starts at its first waypoint")
    lua.execute(f"""
        v.cpSettings.startingPoint:setValue({nearest})
        SpecializationUtil = {{raiseEvent = function() end}}
        v["spec_FS25_Courseplay.cpCourseManager"] = {{courses = {{}}}}
        RESULT = CpCourseManager.appendLoadedCpCourse(v, {{load = function() return false end}})
    """)
    check(lua.eval("RESULT") is False and lua.eval("v.cpSettings.startingPoint:getValue()") == nearest,
          "GEN-020 a load that fails changes nothing")
    lua.execute("RESULT = CpCourseManager.appendLoadedCpCourse(v, {load = function() return true end})")
    check(lua.eval("RESULT") is True and lua.eval("v.cpSettings.startingPoint:getValue()") == first,
          "GEN-020 a loaded course starts at its first waypoint")
