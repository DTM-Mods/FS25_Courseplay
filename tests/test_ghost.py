"""Drive through what blocks the helper (docs/specs/ghost.md, GHOST). Runs CollisionGhost.lua, ProximitySensor.lua,
ProximityController.lua, HarvesterGhost.lua and AIDriveStrategyCourse.lua as shipped; the sensor packs the controller makes are
stand-ins that report what the test puts in SENSE, the world is tests/lua/stubs.lua's nodes."""
import re

from harness import check, function_source, read, runtime, test

ENV = """
-- the engine's pair collision: PAIRS["<node>_<node>"] = what it was last set to
PAIRS = {}
function setPairCollision(a, b, on) PAIRS[math.min(a, b) .. "_" .. math.max(a, b)] = on end
-- the game's wheel shape: built with the wheel's mask (WheelPhysics.lua 567)
WheelPhysics = {COLLISION_MASK = 255}
function WheelPhysics.updateBase(physics)
    physics.builtWith = physics.collisionMask or physics.configCollisionMask or WheelPhysics.COLLISION_MASK
end
CpDebug = {DBG_TRAFFIC = 1}
CpUtil = {debugVehicle = function() end, getName = function(v) return v and v.name or "?" end}
CpMathUtil = {divide = function(a, b) return b ~= 0 and a / b or 0 end}
InfoTextManager = {BLOCKED_BY_OBJECT = "blocked"}
FULL = 255
"""

AFTER = """
-- the sensors: what is closest, set by the tests
SENSE = {d = math.huge}
local function pack()
    return {getClosestObjectDistanceAndRootVehicle = function()
                return SENSE.d, SENSE.vehicle, SENSE.object, SENSE.hitTerrain or false, 0, 0, SENSE.objectId
            end,
            getRange = function() return 10 end}
end
WideForwardLookingProximitySensorPack = pack
WideBackwardLookingProximitySensorPack = pack
Markers = {getMarkerNodes = function(v) return v.rootNode, v.rootNode end}
g_Courseplay = {globalSettings = {driveThroughWhenBlocked = FakeSetting.new({value = true})}}

--- A vehicle at (x, z): its component and a compound child (its collision part) with full masks
function vehicle(o)
    o = o or {}
    local v = {name = o.name or "v", isServer = o.isServer, size = {length = o.length or 8, width = o.width or 3},
               lastSpeedReal = (o.kmh or 0) / 3600}
    v.rootNode = newNode(o.x or 0, o.z or 0, 0, 1, {mask = FULL, group = CollisionFlag.VEHICLE, rigid = "Dynamic"})
    v.part = newNode(o.x or 0, o.z or 0, 0, 1, {mask = FULL, group = CollisionFlag.VEHICLE, compound = true})
    link(v.rootNode, v.part)
    v.components = {{node = v.rootNode}}
    v.attached = {}
    function v:getChildVehicles()
        local list = {self}
        for _, a in ipairs(self.attached) do table.insert(list, a) end
        return list
    end
    function v:setCpInfoTextActive(t) self.infoText = t end
    function v:resetCpActiveInfoText(t) if self.infoText == t then self.infoText = nil end end
    return v
end
function mask(node) return NODES[node].mask end
function has(node, flag) return math.floor(NODES[node].mask / flag) % 2 == 1 end
function moveTo(v, x, z) NODES[v.rootNode].x, NODES[v.rootNode].z = x, z end

--- The helper's proximity controller
function controller(v)
    return ProximityController(v, 3)
end
--- n frames of dt ms, the strategy wanting maxSpeed; returns the speed of the last one
function run(pc, ms, maxSpeed, dt)
    dt = dt or 100
    local speed
    for _ = 1, math.floor(ms / dt) do
        g_time = g_time + dt
        local _, _, _, s = pc:getDriveData(maxSpeed or 10, true)
        speed = s
    end
    return speed
end
"""

FILES = ["scripts/ai/CollisionGhost.lua", "scripts/ai/ProximitySensor.lua", "scripts/ai/ProximityController.lua",
         "scripts/ai/HarvesterGhost.lua", "scripts/ai/strategies/AIDriveStrategyCourse.lua"]


def ghost_runtime():
    lua = runtime(files=FILES, before=ENV)
    lua.execute(AFTER)
    return lua


def blocked_by_vehicle(lua, kmh=0):
    lua.execute(f"""
        me = vehicle({{name = "me", x = 0, z = 0}})
        other = vehicle({{name = "other", x = 0, z = 9, kmh = {kmh}}})
        pc = controller(me)
        SENSE = {{d = 1, vehicle = other, object = other, objectId = other.part}}
    """)


@test
def sensor_pack_reports_the_shape():
    lua = ghost_runtime()
    lua.execute("""
        local function sensor(d, id)
            local s = setmetatable({objectId = id}, ProximitySensor)
            s.getClosestObjectDistance = function() return d end
            s.getRotationDeg = function() return 0 end
            s.getClosestRootVehicle = function() return nil end
            s.getClosestObject = function() return nil end
            s.hasHitTerrain = function() return false end
            return s
        end
        local p = setmetatable({sensors = {sensor(5, 11), sensor(2, 22), sensor(8, 33)}, range = 10, vehicle = {}},
                               ProximitySensorPack)
        p.update = function() end
        D, _, _, _, _, _, ID = p:getClosestObjectDistanceAndRootVehicle()
    """)
    check(lua.eval("D") == 2 and lua.eval("ID") == 22, "GHOST-010 the pack reports the closest shape's id")


@test
def drives_through_a_standing_vehicle_after_10_s():
    lua = ghost_runtime()
    blocked_by_vehicle(lua)
    speed = lua.eval("run(pc, 9900)")
    check(speed == 0 and lua.eval("pc.ghost") is None, "GHOST-011 stopped, not yet after 9.9 s")
    lua.execute("run(pc, 200)")
    check(lua.eval("pc.ghost ~= nil"), "GHOST-011 after 10 s blocked it drives through")
    check(not lua.eval("has(me.part, CollisionFlag.VEHICLE)"), "GHOST-012 the vehicle group is off its collision part")
    check(lua.eval("has(me.part, CollisionFlag.TERRAIN)"), "GHOST-012 never the terrain")
    check(not lua.eval("has(other.part, CollisionFlag.VEHICLE)") and lua.eval("has(other.part, CollisionFlag.TREE)"),
          "GHOST-013 the obstacle vehicle's parts lose only the vehicle group")
    speed = lua.eval("run(pc, 100)")
    check(speed == 10, "GHOST-014 the sensors ignore the obstacle while driving through: full speed")
    lua.execute("me.infoText = 'blocked'; run(pc, 100)")
    check(lua.eval("me.infoText") is None, "GHOST-014 the blocked info text goes")
    lua.execute("third = vehicle({name = 'third', x = 3, z = 3}); SENSE = {d = 1, vehicle = third, objectId = third.part}")
    check(lua.eval("run(pc, 100)") == 0, "GHOST-014 another obstacle still stops it")


@test
def waits_for_a_moving_vehicle():
    lua = ghost_runtime()
    blocked_by_vehicle(lua, kmh=3)
    lua.execute("run(pc, 10500)")
    check(lua.eval("pc.ghost") is None, "GHOST-011 a moving obstacle vehicle gets another 10 s")
    lua.execute("other.lastSpeedReal = 0; run(pc, 9000)")
    check(lua.eval("pc.ghost") is None, "GHOST-011 the new 10 s count from when it was last seen moving")
    lua.execute("run(pc, 1200)")
    check(lua.eval("pc.ghost ~= nil"), "GHOST-011 standing for the new 10 s: drives through")


@test
def blocked_only_without_a_break():
    lua = ghost_runtime()
    blocked_by_vehicle(lua)
    lua.execute("run(pc, 6000); SENSE = {d = math.huge}; run(pc, 100); "
                "SENSE = {d = 1, vehicle = other, object = other, objectId = other.part}; run(pc, 6000)")
    check(lua.eval("pc.ghost") is None, "GHOST-011 a frame without the obstacle starts the 10 s again")
    blocked_by_vehicle(lua)
    lua.execute("run(pc, 11000, 0)")
    check(lua.eval("pc.ghost") is None, "GHOST-011 not blocked when the strategy doesn't want to move")
    blocked_by_vehicle(lua)
    lua.execute("SENSE.hitTerrain = true; run(pc, 11000)")
    check(lua.eval("pc.ghost") is None, "GHOST-011 never because of the terrain")


@test
def only_on_the_server_with_the_setting():
    lua = ghost_runtime()
    blocked_by_vehicle(lua)
    lua.execute("g_Courseplay.globalSettings.driveThroughWhenBlocked:setValue(false); run(pc, 20000)")
    check(lua.eval("pc.ghost") is None and lua.eval("mask(me.part)") == 255, "GHOST-001 off: nothing happens")
    lua.execute("g_Courseplay.globalSettings.driveThroughWhenBlocked:setValue(true)")
    blocked_by_vehicle(lua)
    lua.execute("me.isServer = false; run(pc, 20000)")
    check(lua.eval("pc.ghost") is None, "GHOST-001 never on a client")
    lua.execute("me.isServer = true; run(pc, 10100)")
    check(lua.eval("pc.ghost ~= nil"), "GHOST-001 on the server it does")


@test
def ghostable_groups_of_an_object():
    lua = ghost_runtime()
    lua.execute("""
        me = vehicle({name = "me"})
        tree = newNode(0, 6, 0, 1, {group = CollisionFlag.TREE + CollisionFlag.TERRAIN + CollisionFlag.DEFAULT})
        pc = controller(me)
        SENSE = {d = 1, object = {}, objectId = tree}
        run(pc, 10100)
    """)
    check(lua.eval("pc.ghost ~= nil"), "GHOST-012 a tree can be driven through")
    check(not lua.eval("has(me.part, CollisionFlag.TREE)"), "GHOST-012 the tree group is removed")
    for flag in ["TERRAIN", "DEFAULT", "VEHICLE", "BUILDING"]:
        check(lua.eval(f"has(me.part, CollisionFlag.{flag})"), f"GHOST-012 only the obstacle's groups: {flag} stays")
    lua.execute("""
        me = vehicle({name = "me"}); pc = controller(me)
        rock = newNode(0, 6, 0, 1, {group = CollisionFlag.TERRAIN + CollisionFlag.DEFAULT})
        SENSE = {d = 1, object = {}, objectId = rock}
        run(pc, 10100)
    """)
    check(lua.eval("pc.ghost") is None and lua.eval("mask(me.part)") == 255,
          "GHOST-012 an obstacle with no group that may be driven through can't be")
    lua.execute("run(pc, 9800)")
    check(lua.eval("pc.blockedSince ~= nil") and lua.eval("g_time - pc.blockedSince") < 10000,
          "GHOST-012 it tries again 10 s later")
    lua.execute("""
        me = vehicle({name = "me"}); pc = controller(me)
        other = vehicle({name = "other", z = 9})
        plain = newNode(0, 9, 0, 1, {group = CollisionFlag.DEFAULT})
        SENSE = {d = 1, vehicle = other, objectId = plain}
        run(pc, 10100)
    """)
    check(not lua.eval("has(me.part, CollisionFlag.VEHICLE)"), "GHOST-012 a vehicle obstacle always adds the vehicle group")
    flags = sorted(lua.eval("CpCollisionGhost.getFlagsInGroup(255, ProximityController:getAllGhostableFlags())").values())
    check(flags == [2, 8, 16, 32, 64, 128], f"GHOST-012 of a full group only these may go: {flags}")
    names = lua.eval("table.concat(ProximityController.ghostableFlagNames, ',')")
    check(names == "VEHICLE,DYNAMIC_OBJECT,TREE,STATIC_OBJECT,BUILDING,PLAYER",
          f"GHOST-012 the groups that may be driven through, never the terrain: {names}")


@test
def collision_shapes_of_the_helper():
    lua = ghost_runtime()
    lua.execute("""
        me = vehicle({name = "me"})
        trailer = vehicle({name = "trailer", z = -8})
        table.insert(me.attached, trailer)
        visual = newNode(0, 0, 0, 1, {mask = FULL})           -- no collision: no rigid body, no compound child
        link(me.rootNode, visual)
        -- a chain 45 deep under the trailer's part
        local parent = trailer.part
        chain = {}
        for i = 1, 45 do
            local n = newNode(0, 0, 0, 1, {mask = FULL, compound = true}); link(parent, n); parent = n
            chain[i] = n
        end
        nodes = CpCollisionGhost.getCollisionNodes(me)
        IN = {}
        for _, n in ipairs(nodes) do IN[n] = true end
    """)
    check(lua.eval("IN[me.rootNode] and IN[me.part] and IN[trailer.rootNode] and IN[trailer.part]") is True,
          "GHOST-013 the components and compound children of the helper and what is attached")
    check(lua.eval("IN[visual]") is None, "GHOST-013 not nodes without collision")
    check(lua.eval("IN[chain[38]]") is True and lua.eval("IN[chain[40]]") is None,
          "GHOST-013 at most 40 levels deep")
    lua.execute("""
        bare = vehicle({name = "bare"})
        NODES[bare.rootNode].rigid = nil; NODES[bare.part].compound = nil
        nodes = CpCollisionGhost.getCollisionNodes(bare)
    """)
    check(lua.eval("#nodes") == 1 and lua.eval("nodes[1] == bare.rootNode"),
          "GHOST-013 the components alone when no collision shape is found under them")
    lua.execute("""
        local savedN = getNumOfChildren; getNumOfChildren = nil
        nodes = CpCollisionGhost.getCollisionNodes(me)
        getNumOfChildren = savedN
    """)
    check(lua.eval("#nodes") == 2, "GHOST-013 the components alone when the engine can't list children")


@test
def solid_again_when_clear():
    lua = ghost_runtime()
    blocked_by_vehicle(lua)
    lua.execute("run(pc, 10100); moveTo(other, 0, 100)")
    lua.execute("run(pc, 7000)")
    check(lua.eval("pc.ghost ~= nil"), "GHOST-015 at least 8 s, even when clear")
    lua.execute("run(pc, 1100)")
    check(lua.eval("pc.ghost") is None, "GHOST-015 clear of the vehicle after 8 s: solid again")
    check(lua.eval("mask(me.part)") == 255 and lua.eval("mask(other.part)") == 255, "GHOST-015 the masks are restored")
    # still close: bounding circles (radius = half the longer side) plus 3 m
    blocked_by_vehicle(lua)
    lua.execute("run(pc, 10100); moveTo(other, 0, 10.9); run(pc, 9000)")
    check(lua.eval("pc.ghost ~= nil"), "GHOST-015 4 + 4 + 3 m: 10.9 m apart is still close")
    lua.execute("moveTo(other, 0, 11.1); run(pc, 100)")
    check(lua.eval("pc.ghost") is None, "GHOST-015 11.1 m apart is clear")
    blocked_by_vehicle(lua)
    lua.execute("run(pc, 10100); other.isDeleted = true; run(pc, 8000)")
    check(lua.eval("pc.ghost") is None, "GHOST-015 an obstacle vehicle that is gone ends it (after the 8 s)")


@test
def solid_again_past_an_object():
    lua = ghost_runtime()
    lua.execute("""
        me = vehicle({name = "me", length = 8})
        trailer = vehicle({name = "trailer", length = 6}); table.insert(me.attached, trailer)
        tree = newNode(0, 6, 0, 1, {group = CollisionFlag.TREE})
        pc = controller(me)
        SENSE = {d = 1, object = {}, objectId = tree}
        run(pc, 10100)
        moveTo(me, 0, 16.9); run(pc, 9000)
    """)
    check(lua.eval("pc.ghost ~= nil"), "GHOST-015 not before it has driven its whole length (8 + 6) plus 3 m")
    lua.execute("moveTo(me, 0, 17.1); run(pc, 100)")
    check(lua.eval("pc.ghost") is None, "GHOST-015 17.1 m on: solid again")
    lua.execute("""
        me = vehicle({name = "me"}); pc = controller(me); SENSE = {d = 1, object = {}, objectId = tree}
        run(pc, 10100); run(pc, 89800)
    """)
    check(lua.eval("pc.ghost ~= nil"), "GHOST-015 standing past the tree: not before 90 s")
    lua.execute("run(pc, 300)")
    check(lua.eval("pc.ghost") is None, "GHOST-015 after 90 s solid again")
    lua.execute("""
        me = vehicle({name = "me"}); pc = controller(me); SENSE = {d = 1, object = {}, objectId = tree}
        run(pc, 10100); me.isDeleted = true; run(pc, 8000)
    """)
    check(lua.eval("pc.ghost") is None, "GHOST-015 the helper gone: ends")


@test
def driver_stopped_ends_it():
    lua = ghost_runtime()
    blocked_by_vehicle(lua)
    lua.execute("""
        run(pc, 10100)
        strategy = setmetatable({proximityController = pc, raiseControllerEvent = function() end}, AIDriveStrategyCourse)
        strategy:delete()
    """)
    check(lua.eval("pc.ghost") is None and lua.eval("mask(me.part)") == 255 and lua.eval("mask(other.part)") == 255,
          "GHOST-016 the driver stopping restores the masks")


@test
def shared_masks():
    lua = ghost_runtime()
    lua.execute("""
        n = newNode(0, 0, 0, 1, {mask = FULL})
        A, B = {}, {}
        CpCollisionGhost.hold(A, n, {CollisionFlag.TREE})
        CpCollisionGhost.hold(B, n, {CollisionFlag.VEHICLE, CollisionFlag.TREE})
    """)
    check(lua.eval("mask(n)") == 255 - 8 - 64, "GHOST-020 both holders' groups are removed")
    lua.execute("CpCollisionGhost.release(A)")
    check(lua.eval("mask(n)") == 255 - 8 - 64, "GHOST-020 the other holder's groups stay removed")
    check(lua.eval("CpCollisionGhost.isHolding(A)") is False and lua.eval("CpCollisionGhost.isHolding(B)") is True,
          "GHOST-020 each holder knows what it holds")
    lua.execute("CpCollisionGhost.release(B)")
    check(lua.eval("mask(n)") == 255, "GHOST-020 the original mask comes back with the last one")
    check(lua.eval("CpCollisionGhost.held[n]") is None, "GHOST-020 nothing is remembered afterwards")
    lua.execute("""
        m = newNode(0, 0, 0, 1, {mask = FULL})
        CpCollisionGhost.hold(A, m, {CollisionFlag.TREE})
        setCollisionFilterMask(m, FULL - CollisionFlag.PLAYER)   -- (someone else changed it meanwhile)
        CpCollisionGhost.release(A)
    """)
    check(lua.eval("mask(m)") == 255, "GHOST-020 the mask from before the first change comes back")


PIPE = """
function withPipe(v, o)
    o = o or {}
    v.pipeArm = newNode(0, 0, 0, 1, {mask = FULL, compound = true})
    v.spec_pipe = {currentState = o.state or 2, unloadingStates = o.unloadingStates,
                   nodes = o.animated and {} or {{node = v.pipeArm}}}
end
"""


@test
def pipe_caught_on_something():
    lua = ghost_runtime()
    lua.execute(PIPE)
    lua.execute("me = vehicle({name = 'me'}); withPipe(me); pc = controller(me); SENSE = {d = math.huge}")
    lua.execute("run(pc, 9900)")
    check(lua.eval("pc.ghost") is None, "GHOST-030 not before 10 s")
    lua.execute("run(pc, 200)")
    check(lua.eval("pc.ghost ~= nil and pc.ghost.pipe") is True, "GHOST-030 stalled 10 s with the pipe out: the pipe")
    for flag in ["VEHICLE", "DYNAMIC_OBJECT", "TREE", "STATIC_OBJECT", "BUILDING", "PLAYER"]:
        check(not lua.eval(f"has(me.pipeArm, CollisionFlag.{flag})"), f"GHOST-030 the pipe passes {flag}")
    check(lua.eval("has(me.pipeArm, CollisionFlag.TERRAIN)"), "GHOST-030 never the terrain")
    check(lua.eval("mask(me.part)") == 255, "GHOST-030 only the pipe's shapes, not the body")
    lua.execute("me = vehicle({name = 'me'}); withPipe(me, {animated = true}); pc = controller(me); run(pc, 10100)")
    check(not lua.eval("has(me.part, CollisionFlag.TREE)"), "GHOST-030 an animated pipe takes the whole vehicle along")
    lua.execute("me = vehicle({name = 'me'}); withPipe(me, {state = 5, unloadingStates = {[5] = true}}); "
                "pc = controller(me); run(pc, 10100)")
    check(lua.eval("pc.ghost ~= nil"), "GHOST-030 a pipe in an unloading state is out")


@test
def pipe_ghost_only_when_stalled():
    lua = ghost_runtime()
    lua.execute(PIPE)
    lua.execute("me = vehicle({name = 'me'}); withPipe(me, {state = 1}); pc = controller(me); SENSE = {d = math.huge}; "
                "run(pc, 11000)")
    check(lua.eval("pc.ghost") is None, "GHOST-030 a closed pipe: nothing")
    lua.execute("me = vehicle({name = 'me', kmh = 2}); withPipe(me); pc = controller(me); run(pc, 11000)")
    check(lua.eval("pc.ghost") is None, "GHOST-030 moving: nothing")
    lua.execute("me = vehicle({name = 'me'}); withPipe(me); pc = controller(me); run(pc, 11000, 0)")
    check(lua.eval("pc.ghost") is None, "GHOST-030 the strategy doesn't want to move: nothing")
    lua.execute("me = vehicle({name = 'me'}); withPipe(me); pc = controller(me); "
                "other = vehicle({name = 'other', z = 9}); SENSE = {d = 1, vehicle = other, objectId = other.part}; "
                "run(pc, 10100)")
    check(lua.eval("pc.ghost ~= nil and not pc.ghost.pipe") is True,
          "GHOST-030 held back by the sensors it is an obstacle, not the pipe")


@test
def pipe_ghost_ends():
    lua = ghost_runtime()
    lua.execute(PIPE)
    lua.execute("me = vehicle({name = 'me', length = 8}); withPipe(me); pc = controller(me); SENSE = {d = math.huge}; "
                "run(pc, 10100); moveTo(me, 0, 10.9); run(pc, 9000)")
    check(lua.eval("pc.ghost ~= nil"), "GHOST-031 not before its length plus 3 m")
    lua.execute("moveTo(me, 0, 11.1); run(pc, 100)")
    check(lua.eval("pc.ghost") is None and lua.eval("mask(me.pipeArm)") == 255,
          "GHOST-031 its length plus 3 m on: the pipe is solid again")
    lua.execute("me = vehicle({name = 'me'}); withPipe(me); pc = controller(me); run(pc, 10100); moveTo(me, 0, 20); "
                "run(pc, 7000)")
    check(lua.eval("pc.ghost ~= nil"), "GHOST-031 8 s at least")
    lua.execute("me = vehicle({name = 'me'}); withPipe(me); pc = controller(me); run(pc, 10100); run(pc, 90200)")
    check(lua.eval("pc.ghost") is None, "GHOST-031 after 90 s")


HARVESTERS = """
CpHarvesterGhost.harvesters, CpHarvesterGhost.ghostPairs, CpHarvesterGhost.nodePairCounts = {}, {}, {}
CpHarvesterGhost.lastCheck = {}
--- a harvester (8 x 3 m, so 4 m radius) at x with two wheels, one with a mask of its own
function harvesterAt(name, x)
    local v = vehicle({name = name, x = x, z = 0})
    v.spec_wheels = {wheels = {{physics = {}}, {physics = {collisionMask = 255 - CollisionFlag.TREE}}}}
    return v
end
--- half a second and more later, each of these harvesters checks the others
function tick(...)
    g_time = g_time + 600
    for _, v in ipairs({...}) do CpHarvesterGhost.update(v) end
end
function pairOf(a, b) return PAIRS[math.min(a, b) .. "_" .. math.max(a, b)] end
function rebuild(v) for _, w in ipairs(v.spec_wheels.wheels) do WheelPhysics.updateBase(w.physics) end end
function built(v, i) return v.spec_wheels.wheels[i].physics.builtWith end
"""


def harvester_runtime():
    lua = ghost_runtime()
    lua.execute(HARVESTERS)
    return lua


@test
def harvesters_within_10_m_drive_through_each_other():
    lua = harvester_runtime()
    lua.execute("""
        A = harvesterAt("A", 0); B = harvesterAt("B", 17)
        header = vehicle({name = "header", x = 0, z = 0}); table.insert(A.attached, header)
        CpHarvesterGhost.register(A); CpHarvesterGhost.register(B)
        tick(A)
    """)
    check(lua.eval("CpHarvesterGhost.isPaired(A, B) and CpHarvesterGhost.isPaired(B, A)"),
          "GHOST-040 a 9 m gap between two Courseplay harvesters: they ghost each other at once")
    check(lua.eval("pairOf(A.rootNode, B.rootNode)") is False and lua.eval("pairOf(header.rootNode, B.rootNode)") is False,
          "GHOST-040 every component of one with every component of the other, the header included")
    check(lua.eval("mask(A.part)") == 255 and lua.eval("mask(B.part)") == 255,
          "GHOST-040 nothing else: their collision masks stay")
    lua.execute("rebuild(A); rebuild(B)")
    check(not lua.eval("math.floor(built(A, 1) / CollisionFlag.VEHICLE) % 2 == 1")
          and not lua.eval("math.floor(built(B, 1) / CollisionFlag.VEHICLE) % 2 == 1"),
          "GHOST-041 both harvesters' wheels are built without the vehicle group")
    check(lua.eval("built(A, 2)") == lua.eval("255 - CollisionFlag.TREE - CollisionFlag.VEHICLE"),
          "GHOST-041 a wheel's own mask stays, without the vehicle group")
    check(lua.eval("A.spec_wheels.wheels[1].physics.collisionMask") is None,
          "GHOST-041 the wheel's mask setting itself isn't changed")
    lua.execute("pc = controller(A); SENSE = {d = 1, vehicle = B, object = B, objectId = B.part}")
    check(lua.eval("run(pc, 100)") == 10, "GHOST-042 the sensors ignore the other harvester: full speed")
    lua.execute("third = vehicle({name = 'third', x = 3, z = 3}); SENSE = {d = 1, vehicle = third, objectId = third.part}")
    check(lua.eval("run(pc, 100)") == 0, "GHOST-042 any other vehicle still stops it")


@test
def harvesters_solid_again_when_apart():
    lua = harvester_runtime()
    lua.execute("""
        A = harvesterAt("A", 0); B = harvesterAt("B", 19)
        CpHarvesterGhost.register(A); CpHarvesterGhost.register(B)
        tick(A, B)
    """)
    check(lua.eval("CpHarvesterGhost.isPaired(A, B)") is False, "GHOST-040 an 11 m gap: not yet")
    lua.execute("moveTo(B, 17, 0); tick(A, B); moveTo(B, 19, 0); tick(A, B)")
    check(lua.eval("CpHarvesterGhost.isPaired(A, B)"), "GHOST-043 paired, 11 m apart again: still ghosted (up to 12 m)")
    lua.execute("moveTo(B, 21, 0); g_time = g_time + 100; CpHarvesterGhost.update(A)")
    check(lua.eval("CpHarvesterGhost.isPaired(A, B)"), "GHOST-044 at most every half second")
    lua.execute("tick(A); rebuild(A); rebuild(B)")
    check(lua.eval("CpHarvesterGhost.isPaired(A, B)") is False and lua.eval("pairOf(A.rootNode, B.rootNode)") is True,
          "GHOST-043 13 m apart: they collide again")
    check(lua.eval("built(A, 1)") == 255 and lua.eval("built(B, 2)") == lua.eval("255 - CollisionFlag.TREE"),
          "GHOST-041 the wheels' own masks come back")
    lua.execute("moveTo(B, 17, 0); tick(A); B.isDeleted = true; tick(A)")
    check(lua.eval("CpHarvesterGhost.isPaired(A, B)") is False, "GHOST-043 solid again when the other one is gone")


@test
def harvester_ghost_only_courseplay_server_setting():
    lua = harvester_runtime()
    lua.execute("""
        A = harvesterAt("A", 0); P = harvesterAt("player", 10)
        CpHarvesterGhost.register(A)
        tick(A)
    """)
    check(lua.eval("CpHarvesterGhost.isPaired(A, P)") is False, "GHOST-044 a harvester the player drives stays solid")
    lua.execute("""
        B = harvesterAt("B", 10); CpHarvesterGhost.register(B)
        g_Courseplay.globalSettings.driveThroughWhenBlocked:setValue(false); tick(A, B)
    """)
    check(lua.eval("CpHarvesterGhost.isPaired(A, B)") is False, "GHOST-044 the setting off: nothing happens")
    lua.execute("g_Courseplay.globalSettings.driveThroughWhenBlocked:setValue(true); tick(A)")
    check(lua.eval("CpHarvesterGhost.isPaired(A, B)"), "GHOST-044 the setting on: they ghost")
    lua.execute("g_Courseplay.globalSettings.driveThroughWhenBlocked:setValue(false); tick(A)")
    check(lua.eval("CpHarvesterGhost.isPaired(A, B)") is False, "GHOST-043 switched off while paired: solid again")
    lua.execute("g_Courseplay.globalSettings.driveThroughWhenBlocked:setValue(true); A.isServer = false; B.isServer = false; tick(A, B)")
    check(lua.eval("CpHarvesterGhost.isPaired(A, B)") is False, "GHOST-044 never on a client")


@test
def harvester_ghost_when_courseplay_stops():
    lua = harvester_runtime()
    lua.execute("""
        A = harvesterAt("A", 0); B = harvesterAt("B", 17)
        CpHarvesterGhost.register(A); CpHarvesterGhost.register(B); tick(A)
        CpHarvesterGhost.unregister(A)
    """)
    check(lua.eval("CpHarvesterGhost.isPaired(A, B)"), "GHOST-043 one stops, the other still driven: the pair stays")
    lua.execute("moveTo(B, 21, 0); tick(B)")
    check(lua.eval("CpHarvesterGhost.isPaired(A, B)") is False, "GHOST-043 until they are apart")
    lua.execute("""
        moveTo(B, 17, 0); CpHarvesterGhost.register(A); tick(A)
        CpHarvesterGhost.unregister(A); CpHarvesterGhost.unregister(B)
    """)
    check(lua.eval("CpHarvesterGhost.isPaired(A, B)") is False and lua.eval("pairOf(A.rootNode, B.rootNode)") is True,
          "GHOST-043 both stopped: solid again at once")


@test
def harvester_ghost_is_wired_in():
    rel = "scripts/ai/strategies/AIDriveStrategyCombineCourse.lua"
    update = function_source(rel, "AIDriveStrategyCombineCourse:update")
    check("CpHarvesterGhost.register(self.vehicle)" in update and "CpHarvesterGhost.update(self.vehicle)" in update,
          "GHOST-046 the harvester strategy registers and checks on every update")
    check("CpHarvesterGhost.unregister(self.vehicle)" in function_source(rel, "AIDriveStrategyCombineCourse:delete"),
          "GHOST-046 and unregisters when it is deleted")
    files = re.findall(r'<sourceFile filename="([^"]+)"', read("modDesc.xml"))
    check("scripts/ai/HarvesterGhost.lua" in files and files.index("scripts/ai/HarvesterGhost.lua") ==
          files.index("scripts/ai/ProximityController.lua") + 1, "GHOST-046 modDesc loads it right after ProximityController")
