"""Bale finder (docs/specs/bales.md, BALE). Runs AIDriveStrategyFindBales.lua (on AIDriveStrategyCourse.lua) and
BaleWrapperController.lua as shipped. Upstream's own parts around them (choosing the closest bale, the bale
target, the pathfinder, the implement controllers) are stand-ins that record what DTM's code asks of them."""
import math

from harness import check, near, runtime, test

ENV = """
CpDebug = {DBG_FIND_BALES = 1}
CREATED, DESTROYED, INFOS = {}, {}, {}
CpUtil = {debugVehicle = function() end, infoVehicle = function(v, text) table.insert(INFOS, text) end,
          getName = function() return "baler" end}
function CpUtil.initStates(states, new)
    states = states or {}
    for k, _ in pairs(new) do states[k] = {name = k} end
    return states
end
function CpUtil.createNode(name, x, z, yRot)
    local n = newNode(x, z, math.sin(yRot), math.cos(yRot)); CREATED[n] = name; return n
end
function CpUtil.destroyNode(n) if n then DESTROYED[n] = true end end
ImplementController = CpObject()
function ImplementController:init(vehicle, implement) self.vehicle = vehicle; self.implement = implement end
BaleWrapper = {STATE_NONE = 0, STATE_WRAPPER_FINSIHED = 4}
NetworkUtil = {objects = {}}
AIMessageCpErrorNoPathFound = {new = function() return "no path found" end}
Course = {createStraightReverseCourse = function() return "reverse course" end}
function NetworkUtil.getObject(id) return NetworkUtil.objects[id] end
"""

AFTER = """
PATHS = {}
--- The pathfinder context: the chain Courseplay builds, recorded
function PathfinderContext(vehicle)
    local c = {vehicle = vehicle}
    for _, m in ipairs({"objectsToIgnore", "allowReverse", "maxFruitPercent", "offFieldPenalty", "areaToAvoid"}) do
        c[m] = function(self, v) self[m .. "Value"] = v; return self end
    end
    return c
end
PathfinderUtil = {NodeArea = function(node, x, z, w, l) return {node = node, x = x, z = z, w = w, l = l} end}
function Vector(x, y)
    return {x = x, y = y, rotate = function(self, t) return Vector(self.x, self.y) end}
end
STOPPED = true
AIUtil = {getWidth = function() return 3 end, isStopped = function() return STOPPED end}
UNLOCKS = 0
g_baleToCollectManager = {lockBale = function() end, unlockBalesByDriver = function() UNLOCKS = UNLOCKS + 1 end}
g_updateLoopIndex = 0
CpMathUtil = {}
function CpMathUtil.isPointInPolygon(polygon, x, z)
    local inside, j = false, #polygon
    for i = 1, #polygon do
        local a, b = polygon[i], polygon[j]
        if (a.z > z) ~= (b.z > z) and x < (b.x - a.x) * (z - a.z) / (b.z - a.z) + a.x then inside = not inside end
        j = i
    end
    return inside
end

--- A bale (BaleToCollect as the finder sees it)
function bale(id)
    local object = {id = id}
    return {object = object, getBaleObject = function() return object end, getId = function() return id end,
            getSafeDistance = function() return 2 end, isLoaded = function() return false end}
end

--- A bale finder on a 200 m square field, driving
function finder(bales)
    local s = setmetatable({}, AIDriveStrategyFindBales)
    AIDriveStrategyCourse.initStates(s, AIDriveStrategyCourse.myStates)
    AIDriveStrategyCourse.initStates(s, AIDriveStrategyFindBales.myStates)
    s.debugChannel = 1
    s.vehicle = {direction = newNode(10, 20, 0, 1), polygon = square(0, 0, 200), stopped = {}}
    function s.vehicle:getAIDirectionNode() return self.direction end
    function s.vehicle:cpGetFieldPolygon() return self.polygon end
    function s.vehicle:getSpeedLimit() return 40 end
    function s.vehicle:stopCurrentAIJob(m) table.insert(self.stopped, m) end
    function s.vehicle:getOwnerFarmId() return 1 end
    local function num(v) return FakeSetting.new({values = {v}, value = v}) end
    s.settings = {fieldSpeed = num(20), fieldWorkSpeed = num(10), reverseSpeed = num(5),
                  avoidFruit = FakeSetting.new({value = false}), baleCollectorOffset = num(0)}
    s.state = s.states.SEARCHING_FOR_NEXT_BALE
    s.ppc = {isReversing = function() return false end, getGoalPointPosition = function() return 0, 0, 0 end}
    PF_ACTIVE = false
    s.pathfinderController = {isActive = function() return PF_ACTIVE end, registerListeners = function() end,
                              findPathToGoal = function(_, context, goal)
                                  table.insert(PATHS, {context = context, goal = goal})
                              end}
    s.bales = bales or {}
    s.balesTried = {}
    s.numBalesLeftOver = #s.bales
    s.controllers = {}
    s.turningRadius = 6
    s.isBeingHeld = function() return false end
    s.updateLowFrequencyImplementControllers = function() end
    s.updateLowFrequencyPathfinder = function() end
    s.raiseControllerEvent = function() end
    s.startCourse = function(self, course) self.course = course end
    s.onStartDrivingToBale = function() end
    s.getBaleTarget = function(self, b) return {x = 0, y = 0, t = 0.25, add = function() end} end
    -- (upstream's choice of the closest bale: the first one not tried)
    s.findClosestBale = function(self, list, ignore)
        for i, b in ipairs(list or {}) do
            local tried = false
            for _, t in ipairs(ignore or {}) do tried = tried or t == b end
            if not tried then return b, 10, i end
        end
    end
    return s
end
function frame(s, dt)
    g_updateLoopIndex = g_updateLoopIndex + 1
    g_time = g_time + (dt or 100)
    s:getDriveData(dt or 100)
end
function run(s, ms) for _ = 1, ms / 100 do frame(s) end end
function lastPath() return PATHS[#PATHS] end
"""

FILES = ["scripts/ai/strategies/AIDriveStrategyCourse.lua", "scripts/ai/strategies/AIDriveStrategyFindBales.lua",
         "scripts/ai/controllers/BaleWrapperController.lua"]


def bale_runtime():
    lua = runtime(files=FILES, before=ENV)
    lua.execute(AFTER)
    return lua


@test
def routes_stay_on_the_field():
    lua = bale_runtime()
    lua.execute("s = finder({}); b = bale(1); s:startPathfindingToBale(b)")
    check(lua.eval("lastPath().context.offFieldPenaltyValue") == 100, "BALE-001 the route's off-field penalty is 100")
    check(lua.eval("lastPath().context.areaToAvoidValue") is None, "BALE-011 no area to avoid before getting stuck")


def stuck_once(lua, heading=0.25):
    lua.execute("""
        b1, b2, b3 = bale(1), bale(2), bale(3)
        s = finder({b1, b2, b3})
        s:collectNextBale()           -- goes for b1
        PATHS = {}
    """)


@test
def stuck_for_15_s_takes_the_next_bale():
    lua = bale_runtime()
    stuck_once(lua)
    check(lua.eval("s.state == s.states.DRIVING_TO_NEXT_BALE and s.targetBale == b1"), "BALE-010 driving to bale 1")
    lua.execute("run(s, 14900)")
    check(lua.eval("#PATHS") == 0, "BALE-010 not stuck before 15 s")
    lua.execute("u = UNLOCKS; run(s, 200)")
    check(lua.eval("#PATHS") == 1 and lua.eval("lastPath().goal ~= nil"), "BALE-010 stuck 15 s: a new route")
    check(lua.eval("s.targetBale == b2"), "BALE-010 to the next bale")
    check(lua.eval("UNLOCKS > u"), "BALE-010 the bales are unlocked")
    check(lua.eval("s.stuckAtBale[b1.object].count") == 1, "BALE-011 the stuck bale is remembered")


@test
def stuck_needs_15_s_without_a_break():
    lua = bale_runtime()
    stuck_once(lua)
    lua.execute("run(s, 10000); STOPPED = false; run(s, 100); STOPPED = true; run(s, 10000)")
    check(lua.eval("#PATHS") == 0, "BALE-010 moving for a moment starts the 15 s again")
    lua.execute("PF_ACTIVE = true; run(s, 16000); PF_ACTIVE = false")
    check(lua.eval("#PATHS") == 0, "BALE-010 not while the pathfinder runs")
    lua.execute("s.state = s.states.WORKING_ON_BALE; s.workOnBale = function() end; run(s, 16000)")
    check(lua.eval("#PATHS") == 0, "BALE-010 not while working on a bale")


@test
def stuck_spot_and_new_direction():
    lua = bale_runtime()
    stuck_once(lua)
    lua.execute("run(s, 15100)")
    lua.execute("stuck = s.stuckAtBale[b1.object]; s:startPathfindingToBale(b1)")
    area = lua.eval("lastPath().context.areaToAvoidValue")
    check(area is not None and lua.eval("lastPath().context.areaToAvoidValue == stuck.area"),
          "BALE-011 the next route to that bale avoids the stuck spot")
    check((area.x, area.z, area.w, area.l) == (-4, -2, 8, 10), "BALE-011 the area: 4 m left, 2 m back, 8 x 10 m")
    check(lua.eval("NODES[stuck.node].x") == 10 and lua.eval("NODES[stuck.node].z") == 20,
          "BALE-011 at where the vehicle got stuck")
    check(near(lua.eval("lastPath().goal.t"), 0.25 + math.pi), "BALE-011 the second time from 180 degrees around")
    lua.execute("stuck.count = 2; s:startPathfindingToBale(b1)")
    check(near(lua.eval("lastPath().goal.t"), 0.25 + math.pi / 2), "BALE-011 then 90 degrees")
    lua.execute("stuck.count = 3; s:startPathfindingToBale(b1)")
    check(near(lua.eval("lastPath().goal.t"), 0.25 - math.pi / 2), "BALE-011 then -90 degrees")
    lua.execute("s:startPathfindingToBale(b2)")
    check(lua.eval("lastPath().context.areaToAvoidValue") is None and near(lua.eval("lastPath().goal.t"), 0.25),
          "BALE-011 per bale: another bale's route is as usual")


@test
def given_up_after_4_times():
    lua = bale_runtime()
    lua.execute("""
        s = finder({})
        o = {id = 7}
        s.stuckAtBale = {[o] = {count = 3}}
    """)
    check(lua.eval("s:isBaleGivenUp(o)") is False, "BALE-012 3 times: tried again")
    lua.execute("s.stuckAtBale[o].count = 4")
    check(lua.eval("s:isBaleGivenUp(o)") is True, "BALE-012 4 times: left on the field")
    lua.execute("""
        local other = {id = 8}
        g_baleToCollectManager.getBales = function() return {o, other} end
        g_baleToCollectManager.isValidBale = function() return true end
        BaleToCollect = setmetatable({isValidBale = function() return true end}, {__call = function(_, object)
            return {object = object, getPosition = function() return 0, 0, 0 end}
        end})
        g_currentMission.accessHandler = {canFarmAccess = function() return true end}
        FOUND = s:findBales()
    """)
    check(lua.eval("#FOUND") == 1 and lua.eval("FOUND[1].object.id") == 8,
          "BALE-012 a given up bale is no longer among the bales to collect")
    lua.execute("s.stuckAtBale[o].node = 4242; s:delete()")
    check(lua.eval("DESTROYED[4242]") is True, "BALE-012 the remembered spots go when the job ends")


def reversing(lua, implement_z):
    lua.execute(f"""
        s = finder({{bale(1), bale(2)}})
        implementNode = newNode(0, {implement_z}, 0, 1)
        AIUtil.getLastAttachedImplement = function() return {{rootNode = implementNode, size = {{length = 6, lengthOffset = 0}}}} end
        s.state = s.states.REVERSING_AFTER_PATHFINDER_FAILURE
        frame(s)
    """)


@test
def backing_up_stops_at_the_edge():
    lua = bale_runtime()
    reversing(lua, -96)
    check(lua.eval("s.state == s.states.REVERSING_AFTER_PATHFINDER_FAILURE"),
          "BALE-020 the back of the implement (z -99) still on the field: backs on")
    reversing(lua, -98)
    check(lua.eval("s.state == s.states.SEARCHING_FOR_NEXT_BALE") and lua.eval("s.reverseBlockedAtFieldEdge") is True,
          "BALE-020 the back of the implement (z -101) would leave the field: stops, next bale")
    lua.execute("""
        s = finder({}); s.state = s.states.REVERSING_DUE_TO_OBSTACLE_AHEAD
        implementNode = newNode(0, -98, 0, 1)
        frame(s)
    """)
    check(lua.eval("s.state == s.states.SEARCHING_FOR_NEXT_BALE"), "BALE-020 also backing up from an obstacle ahead")


@test
def another_bale_instead_of_backing_up_again():
    lua = bale_runtime()
    lua.execute("""
        b1, b2 = bale(1), bale(2)
        s = finder({b1, b2}); s.isNearFieldEdge = function() return true end
        s.state = s.states.DRIVING_TO_NEXT_BALE; s.balesTried = {b1}
        s.reverseBlockedAtFieldEdge = true
        s:onPathfindingFinished(nil, false)
    """)
    check(lua.eval("s.state == s.states.DRIVING_TO_NEXT_BALE and s.targetBale == b2"),
          "BALE-021 a failed route at the edge tries another bale instead of backing up")
    lua.execute("s:onPathfindingObstacleAtStart()")
    check(lua.eval("#s.vehicle.stopped") == 1, "BALE-021 every bale tried once: it gives up")
    lua.execute("""
        s = finder({b1, b2}); s.state = s.states.DRIVING_TO_NEXT_BALE; s.balesTried = {b1}
        s.reverseBlockedAtFieldEdge = true
        s:onPathfindingObstacleAtStart()
    """)
    check(lua.eval("s.targetBale == b2") and lua.eval("#s.balesTried") == 2,
          "BALE-021 an obstacle at the start tries another bale too, keeping the ones tried")
    lua.execute("""
        s = finder({b1, b2}); s.isNearFieldEdge = function() return true end
        s.state = s.states.DRIVING_TO_NEXT_BALE; s.balesTried = {b1}
        s:onPathfindingFinished(nil, false)
    """)
    check(lua.eval("s.state == s.states.REVERSING_AFTER_PATHFINDER_FAILURE"),
          "BALE-021 not stopped at the edge: it backs up as before")
    lua.execute("""
        s = finder({b1, b2}); s.state = s.states.DRIVING_TO_NEXT_BALE; s.reverseBlockedAtFieldEdge = true
        s:onPathfindingFinished(nil, true, {})
    """)
    check(lua.eval("s.reverseBlockedAtFieldEdge") is False, "BALE-021 a route found ends that")


WRAPPER = """
function wrapperController()
    local implement = {spec_baleWrapper = {baleWrapperState = BaleWrapper.STATE_NONE, baleGrabber = {}}}
    local c = setmetatable({baleWrapper = implement, haveBaler = false}, BaleWrapperController)
    return c, implement
end
function wrapping(s, c, impl)
    s.baleWrapper, s.baleWrapperController = impl, c
end
"""


@test
def wrapper_keeps_driving():
    lua = bale_runtime()
    lua.execute(WRAPPER)
    lua.execute("""
        c, impl = wrapperController()
        impl.spec_baleWrapper.baleWrapperState = 2
        STOP_WITHOUT = c:handleBaleWrapper()
        s = finder({})
        s.addImplementController = function(self, vehicle, class)
            if class == BaleWrapperController then return impl, c end
        end
        s:initializeImplementControllers({})
        STOP_WITH = c:handleBaleWrapper()
    """)
    check(lua.eval("STOP_WITHOUT") == 0, "BALE-030 (a wrapper stops while it wraps, as before)")
    check(lua.eval("c.keepDrivingWhileWrapping") is True and lua.eval("STOP_WITH") is None,
          "BALE-030 the bale finder's wrapper doesn't stop while it wraps")
    lua.execute("""
        held = {id = 'held'}; NetworkUtil.objects[55] = held
        impl.spec_baleWrapper.currentWrapper = {currentBale = 55}
        b1, b2 = bale(1), bale(2)
        s.bales = {b2}; s.numBalesLeftOver = 2
        s.state = s.states.APPROACHING_BALE
        PATHS = {}
        s:approachBale()
    """)
    check(lua.eval("s.lastBale == held"), "BALE-030 the bale on the wrapper is ignored on the next route")
    check(lua.eval("s.targetBale == b2") and lua.eval("#PATHS") == 1, "BALE-030 it takes the next bale at once")
    check(lua.eval("lastPath().context.objectsToIgnoreValue[1] == held"), "BALE-030 the route ignores the held bale")
    lua.execute("frame(s)")
    check(lua.eval("s.maxSpeed") == 5, "BALE-030 half the field work speed while the wrapper is busy")
    lua.execute("s.state = s.states.APPROACHING_BALE; s.approachBale = function() end; frame(s)")
    check(lua.eval("s.maxSpeed") == 0, "BALE-031 about to grab the next bale while still wrapping: it stops")
    lua.execute("""
        dropped = {id = 'dropped'}; NetworkUtil.objects[66] = dropped
        impl.spec_baleWrapper.lastDroppedBaleId = 66
        impl.spec_baleWrapper.baleWrapperState = BaleWrapper.STATE_NONE
        s.state = s.states.DRIVING_TO_NEXT_BALE
        frame(s)
    """)
    check(lua.eval("s.lastBale == dropped") and lua.eval("s.wrappingPreviousBale") is False,
          "BALE-031 the wrapper done: the bale it dropped is the one ignored on routes")
    check(lua.eval("s.maxSpeed") == 20, "BALE-031 the wrapper done: field speed again")


@test
def wrapper_bales_from_network_ids():
    lua = bale_runtime()
    lua.execute(WRAPPER)
    lua.execute("""
        c, impl = wrapperController()
        grabbed = {}; NetworkUtil.objects[3] = grabbed
        impl.spec_baleWrapper.baleGrabber.currentBale = 3
    """)
    check(lua.eval("c:getBaleOnWrapper() == grabbed"), "BALE-031 the bale held by the grabber")
    check(lua.eval("c:getLastDroppedBale()") is None, "BALE-031 no bale dropped yet")
    lua.execute("impl.spec_baleWrapper.baleGrabber.currentBale = nil")
    check(lua.eval("c:getBaleOnWrapper()") is None, "BALE-031 nothing on the wrapper")


@test
def waits_for_the_last_bale():
    lua = bale_runtime()
    lua.execute(WRAPPER)
    lua.execute("""
        c, impl = wrapperController()
        impl.spec_baleWrapper.baleWrapperState = 2
        s = finder({}); wrapping(s, c, impl)
        FINISHED = 0; s.setFinished = function() FINISHED = FINISHED + 1 end
        s.state = s.states.WAITING_FOR_IMPLEMENTS_TO_FOLD
        frame(s)
    """)
    check(lua.eval("FINISHED") == 0, "BALE-032 the wrapper still busy: the job doesn't end")
    lua.execute("impl.spec_baleWrapper.baleWrapperState = BaleWrapper.STATE_NONE; frame(s)")
    check(lua.eval("FINISHED") == 1, "BALE-032 the wrapper done: the job ends")
