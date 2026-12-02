"""Harvesters never unload into a harvester (docs/specs/pipe.md, PIPE). Runs PipeController.lua as shipped, with
the game's Dischargeable.handleDischargeRaycast replaced by a recorder (the mod overwrites it on load)."""
from harness import check, runtime, test

ENV = """
ImplementController = CpObject()
FillType = {UNKNOWN = 0, SUGARBEET = 7}
FillLevelUtil = {}
function FillLevelUtil.canLoadTrailer(trailer, fillType) return trailer.takes == fillType end
RAYCASTS = {}
Dischargeable = {}
function Dischargeable.handleDischargeRaycast(self, node, hitObject, hitShape, hitDistance, hitFillUnitIndex, hitTerrain)
    table.insert(RAYCASTS, {object = hitObject, shape = hitShape, distance = hitDistance, unit = hitFillUnitIndex,
                            terrain = hitTerrain})
end
function harvester(o) o = o or {}; o.spec_combine = {}; return o end
function pipeOf(objects)
    local c = setmetatable({pipeSpec = {objectsInTriggers = objects}}, {__index = PipeController})
    c.getFillType = function() return FillType.SUGARBEET end
    return c
end
"""


def pipe_runtime():
    return runtime(files=["scripts/CpObject.lua", "scripts/ai/controllers/PipeController.lua"], before=ENV)


@test
def what_is_a_harvester():
    lua = pipe_runtime()
    check(lua.eval("PipeController.isHarvester(harvester())") is True, "PIPE-001 an object with a combine")
    check(lua.eval("PipeController.isHarvester({getRootVehicle = function() return harvester() end})") is True,
          "PIPE-001 an object whose root vehicle has a combine (a trailer pulled by a harvester)")
    check(lua.eval("PipeController.isHarvester({getRootVehicle = function() return {} end})") is False,
          "PIPE-001 a trailer behind a tractor is not")
    check(lua.eval("PipeController.isHarvester({})") is False, "PIPE-001 an object without a root vehicle is not")
    check(lua.eval("PipeController.isHarvester(nil)") is False, "PIPE-001 nothing is not")


@test
def trailer_search_skips_harvesters():
    lua = pipe_runtime()
    lua.execute("other = harvester({takes = FillType.SUGARBEET}); trailer = {takes = FillType.SUGARBEET}")
    lua.execute("found, which = pipeOf({[other] = 1}):isFillableTrailerInRange()")
    check(lua.eval("found") is False, "PIPE-002 another harvester's bunker under the pipe is no trailer")
    lua.execute("found, which = pipeOf({[other] = 1, [trailer] = 1}):isFillableTrailerInRange()")
    check(lua.eval("found") is True and lua.eval("which == trailer"), "PIPE-002 a trailer beside it still counts")
    lua.execute("found = pipeOf({[{takes = 99}] = 1}):isFillableTrailerInRange()")
    check(lua.eval("found") is False, "PIPE-002 a trailer that can't take the fill type doesn't count")


@test
def discharge_into_harvester_dropped():
    lua = pipe_runtime()
    lua.execute("""
        me = harvester({getIsCpActive = function() return true end})
        target = harvester()
        Dischargeable.handleDischargeRaycast(me, 1, target, 77, 4.5, 2, false)
    """)
    check(lua.eval("RAYCASTS[1].object") is None and lua.eval("RAYCASTS[1].shape") is None
          and lua.eval("RAYCASTS[1].unit") is None, "PIPE-003 a Courseplay harvester drops a hit on a harvester")
    check(lua.eval("RAYCASTS[1].distance") == 4.5 and lua.eval("RAYCASTS[1].terrain") is False,
          "PIPE-003 the distance and terrain stay")
    lua.execute("Dischargeable.handleDischargeRaycast(me, 1, {}, 78, 3, 1, false)")
    check(lua.eval("RAYCASTS[2].shape") == 78, "PIPE-003 a trailer hit stays")
    lua.execute("""
        player = harvester({getIsCpActive = function() return false end})
        Dischargeable.handleDischargeRaycast(player, 1, target, 79, 3, 1, false)
        Dischargeable.handleDischargeRaycast({getIsCpActive = function() return true end}, 1, target, 80, 3, 1, false)
    """)
    check(lua.eval("RAYCASTS[3].shape") == 79, "PIPE-003 a harvester the player drives unloads as the game makes it")
    check(lua.eval("RAYCASTS[4].shape") == 80, "PIPE-003 a discharge that isn't a harvester's is unchanged")
