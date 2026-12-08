"""Harvesters never unload into a harvester (docs/specs/pipe.md, PIPE). Runs PipeController.lua as shipped, on a
stand-in for the game's discharge chain as gameSource.zip has it: Dischargeable.finishDischargeRaycast stores the
raycast's result as the discharge target and calls handleDischargeRaycast, which the pipe (Pipe:handleDischargeRaycast,
the outer overwrite) handles itself when it discharges automatically. The mod overwrites finishDischargeRaycast on
load."""
from harness import check, runtime, test

ENV = """
ImplementController = CpObject()
FillType = {UNKNOWN = 0, SUGARBEET = 7}
FillLevelUtil = {}
function FillLevelUtil.canLoadTrailer(trailer, fillType) return trailer.takes == fillType end
Dischargeable = {DISCHARGE_STATE_OFF = 0, DISCHARGE_STATE_OBJECT = 1}
-- the game's finishDischargeRaycast (Dischargeable.lua 1577): the raycast's result becomes the discharge target
function Dischargeable.finishDischargeRaycast(self)
    local node = self.spec_dischargeable.currentRaycastDischargeNode
    node.dischargeObject = node.raycastDischargeObject
    node.dischargeHitObject = node.raycastDischargeHitObject
    node.dischargeHitObjectUnitIndex = node.raycastDischargeHitObjectUnitIndex
    node.dischargeHitTerrain = node.raycastDischargeHitTerrain
    node.dischargeShape = node.raycastDischargeShape
    node.dischargeDistance = node.raycastDischargeDistance
    node.dischargeFillUnitIndex = node.raycastDischargeFillUnitIndex
    node.dischargeHit = node.raycastDischargeHit
    self:handleDischargeRaycast(node, node.dischargeObject, node.dischargeShape, node.dischargeDistance,
            node.dischargeFillUnitIndex, node.dischargeHitTerrain)
end
function harvester(o) o = o or {}; o.spec_combine = {}; return o end
function pipeOf(objects)
    local c = setmetatable({pipeSpec = {objectsInTriggers = objects}}, {__index = PipeController})
    c.getFillType = function() return FillType.SUGARBEET end
    return c
end
--- a vehicle with a pipe that discharges automatically (Pipe:handleDischargeRaycast, Pipe.lua 1280): it discharges
--- as soon as the raycast gives it an object, whatever the code under it would do
function pipeVehicle(o)
    o = o or {}
    o.state = Dischargeable.DISCHARGE_STATE_OFF
    o.spec_dischargeable = {currentRaycastDischargeNode = {}}
    function o:handleDischargeRaycast(node, hitObject)
        self.state = hitObject ~= nil and Dischargeable.DISCHARGE_STATE_OBJECT or Dischargeable.DISCHARGE_STATE_OFF
    end
    function o:getDischargeTargetObject()
        local n = self.spec_dischargeable.currentRaycastDischargeNode
        return n.dischargeObject, n.dischargeFillUnitIndex
    end
    o.finishDischargeRaycast = Dischargeable.finishDischargeRaycast
    return o
end
--- the raycast found hit (shape 77, fill unit 2, 4.5 m, no terrain), then finishes
function finish(v, hit)
    local n = v.spec_dischargeable.currentRaycastDischargeNode
    n.raycastDischargeObject, n.raycastDischargeHitObject = hit, hit
    n.raycastDischargeShape, n.raycastDischargeFillUnitIndex, n.raycastDischargeHitObjectUnitIndex = 77, 2, 2
    n.raycastDischargeDistance, n.raycastDischargeHitTerrain, n.raycastDischargeHit = 4.5, false, hit ~= nil
    v:finishDischargeRaycast()
    return n
end
function cpRoot(active) return {getIsCpActive = function() return active end} end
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
        me = pipeVehicle(harvester({getIsCpActive = function() return true end}))
        target = harvester()
        N = finish(me, target)
    """)
    check(lua.eval("N.dischargeObject") is None and lua.eval("N.dischargeShape") is None
          and lua.eval("N.dischargeFillUnitIndex") is None and lua.eval("N.dischargeHitObject") is None
          and lua.eval("N.dischargeHit") is False,
          "PIPE-003 a Courseplay harvester drops a hit on a harvester before it is stored")
    check(lua.eval("N.dischargeDistance") == 4.5 and lua.eval("N.dischargeHitTerrain") is False,
          "PIPE-003 the distance and terrain stay")
    check(lua.eval("me.state") == 0 and lua.eval("(me:getDischargeTargetObject()) == nil"),
          "PIPE-003 the automatic pipe doesn't discharge and the target is no object")
    lua.execute("trailer = {}; N = finish(me, trailer)")
    check(lua.eval("N.dischargeObject == trailer") and lua.eval("N.dischargeShape") == 77 and lua.eval("me.state") == 1,
          "PIPE-003 a trailer hit stays")


@test
def towed_and_player_harvesters():
    lua = pipe_runtime()
    lua.execute("""
        towed = pipeVehicle(harvester({getRootVehicle = function() return cpRoot(true) end}))
        target = harvester()
        N = finish(towed, target)
    """)
    check(lua.eval("N.dischargeObject") is None and lua.eval("towed.state") == 0,
          "PIPE-003 a towed harvester pulled by a vehicle Courseplay drives doesn't unload into a harvester")
    lua.execute("""
        player = pipeVehicle(harvester({getRootVehicle = function() return cpRoot(false) end}))
        N = finish(player, target)
    """)
    check(lua.eval("N.dischargeObject == target") and lua.eval("player.state") == 1,
          "PIPE-003 a harvester the player drives unloads as the game makes it")
    lua.execute("""
        wagon = pipeVehicle({getIsCpActive = function() return true end})
        N = finish(wagon, target)
    """)
    check(lua.eval("N.dischargeObject == target"), "PIPE-003 a discharge that isn't a harvester's is unchanged")


@test
def pipe_closes_beside_a_harvester():
    lua = pipe_runtime()
    lua.execute("""
        function closingPipe(objects)
            local c = pipeOf(objects)
            c.pipeSpec.numStates, c.pipeSpec.currentState = 3, PipeController.PIPE_STATE_OPEN
            c.debug = function() end
            c.implement = {getIsPipeStateChangeAllowed = function() return true end,
                           setPipeState = function(_, s) c.setTo = s end}
            return c
        end
        other = harvester(); trailer = {}
        A = closingPipe({[other] = 1}); A:closePipe(true)
        B = closingPipe({[other] = 1, [trailer] = 1}); B:closePipe(true)
    """)
    check(lua.eval("A:isSomethingInRange()") is False, "PIPE-004 a harvester beside the pipe is nothing in its range")
    check(lua.eval("A.setTo") == lua.eval("PipeController.PIPE_STATE_CLOSED"),
          "PIPE-004 the pipe closes beside a harvester")
    check(lua.eval("B:isSomethingInRange()") is True and lua.eval("B.setTo") is None,
          "PIPE-004 with a trailer beside it the pipe stays open")
