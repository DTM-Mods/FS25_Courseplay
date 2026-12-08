--[[
Harvesters ghost each other (CourseCorrect).

Two harvesters Courseplay drives on the same field get hung up on each other: the proximity sensors stop them and
their headers, bodies and wheels catch. When any part of one is within startDistance of any part of the other, the
pair stops colliding with each other and their sensors ignore each other, so both drive on; when they are more than
endDistance apart again, they are solid again.

- Bodies and headers: setPairCollision between every component of one (the harvester and everything attached to it)
  and every component of the other. That only affects the two of them.
- Wheels: a wheel finds what it touches with its own collision mask, which pair collision doesn't cover. The game
  applies that mask when it builds the wheel shape (WheelPhysics:updateBase), so while a harvester is in a pair the
  VEHICLE flag is left out there and the wheel shape is rebuilt. While that lasts, its wheels pass through every
  vehicle, not only the other harvester.

Physics and the drive strategies run on the server, so no network event is needed. It follows the global setting
"Drive through what blocks the helper".
]]

---@class CpHarvesterGhost
CpHarvesterGhost = {
    -- m between the closest parts (bounding circles) of two harvesters to start ghosting
    startDistance = 10,
    -- m between them to become solid again (a bit more than startDistance, so it doesn't switch on and off)
    endDistance = 12,
    -- how often a harvester checks the others
    checkIntervalMs = 500,
    -- the counter on a wheel's physics while it ghosts vehicles
    wheelCounter = 'cpHarvesterGhostCount',
    -- vehicle -> true: the harvesters Courseplay drives now
    harvesters = {},
    -- key -> { a = vehicle, b = vehicle, nodePairs = { { n1, n2, key } }, wheels = { physics } }
    ghostPairs = {},
    -- node pair key -> how many ghost pairs disabled it
    nodePairCounts = {},
    -- vehicle -> g_time of its last check
    lastCheck = {},
}

local function hasFlag(value, flag)
    return math.floor(value / flag) % 2 == 1
end

local function getPairKey(a, b)
    local ka, kb = tostring(a), tostring(b)
    if ka > kb then
        ka, kb = kb, ka
    end
    return ka .. '|' .. kb
end

local function exists(vehicle)
    return vehicle ~= nil and not vehicle.isDeleted and vehicle.rootNode ~= nil and entityExists(vehicle.rootNode)
end

local function getChildVehicles(vehicle)
    return vehicle.getChildVehicles and vehicle:getChildVehicles() or { vehicle }
end

---@return boolean true where the ghosting may work: on the server, with "Drive through what blocks the helper" on
function CpHarvesterGhost.isEnabled(vehicle)
    if vehicle.isServer == false then
        return false
    end
    local settings = g_Courseplay and g_Courseplay.globalSettings
    local setting = settings and settings.driveThroughWhenBlocked
    return setting == nil or setting:getValue()
end

--- Courseplay started driving this harvester
function CpHarvesterGhost.register(vehicle)
    CpHarvesterGhost.harvesters[vehicle] = true
end

--- Courseplay stopped driving this harvester. A pair with a harvester Courseplay still drives stays until they are
--- apart (that one keeps checking); any other pair is solid again at once.
function CpHarvesterGhost.unregister(vehicle)
    CpHarvesterGhost.harvesters[vehicle] = nil
    CpHarvesterGhost.lastCheck[vehicle] = nil
    for key, pair in pairs(CpHarvesterGhost.ghostPairs) do
        if pair.a == vehicle or pair.b == vehicle then
            local other = pair.a == vehicle and pair.b or pair.a
            if not CpHarvesterGhost.harvesters[other] or not exists(vehicle) or not exists(other) then
                CpHarvesterGhost.endPair(key)
            end
        end
    end
end

---@return boolean true if these two vehicles ghost each other now
function CpHarvesterGhost.isPaired(a, b)
    return a ~= nil and b ~= nil and CpHarvesterGhost.ghostPairs[getPairKey(a, b)] ~= nil
end

--- The component nodes (rigid bodies) of a vehicle and everything attached to it
function CpHarvesterGhost.getBodyNodes(vehicle)
    local nodes = {}
    for _, v in ipairs(getChildVehicles(vehicle)) do
        for _, component in ipairs(v.components or {}) do
            if component.node and component.node ~= 0 and entityExists(component.node) then
                table.insert(nodes, component.node)
            end
        end
    end
    return nodes
end

--- Every wheel (its physics) of a vehicle and everything attached to it
function CpHarvesterGhost.getWheels(vehicle)
    local wheels = {}
    for _, v in ipairs(getChildVehicles(vehicle)) do
        local spec = v.spec_wheels
        for _, wheel in ipairs(spec and spec.wheels or {}) do
            if wheel.physics ~= nil then
                table.insert(wheels, wheel.physics)
            end
        end
    end
    return wheels
end

local function holdWheels(vehicle, list)
    local counter = CpHarvesterGhost.wheelCounter
    for _, physics in ipairs(CpHarvesterGhost.getWheels(vehicle)) do
        physics[counter] = (physics[counter] or 0) + 1
        -- the game rebuilds the wheel shape (WheelPhysics:updateBase) in its next update
        physics.isPositionDirty = true
        table.insert(list, physics)
    end
end

function CpHarvesterGhost.startPair(a, b)
    local key = getPairKey(a, b)
    local pair = { a = a, b = b, nodePairs = {}, wheels = {} }
    local nodesB = CpHarvesterGhost.getBodyNodes(b)
    for _, n1 in ipairs(CpHarvesterGhost.getBodyNodes(a)) do
        for _, n2 in ipairs(nodesB) do
            if n1 ~= n2 then
                local nodeKey = n1 < n2 and (n1 .. '_' .. n2) or (n2 .. '_' .. n1)
                local count = CpHarvesterGhost.nodePairCounts[nodeKey] or 0
                if count == 0 then
                    setPairCollision(n1, n2, false)
                end
                CpHarvesterGhost.nodePairCounts[nodeKey] = count + 1
                table.insert(pair.nodePairs, { n1, n2, nodeKey })
            end
        end
    end
    holdWheels(a, pair.wheels)
    holdWheels(b, pair.wheels)
    CpHarvesterGhost.ghostPairs[key] = pair
    CpUtil.debugVehicle(CpDebug.DBG_TRAFFIC, a, 'Within %d m of %s: harvesters drive through each other',
            CpHarvesterGhost.startDistance, CpUtil.getName(b))
end

function CpHarvesterGhost.endPair(key)
    local pair = CpHarvesterGhost.ghostPairs[key]
    if pair == nil then
        return
    end
    CpHarvesterGhost.ghostPairs[key] = nil
    for _, nodePair in ipairs(pair.nodePairs) do
        local n1, n2, nodeKey = nodePair[1], nodePair[2], nodePair[3]
        local count = (CpHarvesterGhost.nodePairCounts[nodeKey] or 1) - 1
        if count <= 0 then
            CpHarvesterGhost.nodePairCounts[nodeKey] = nil
            if entityExists(n1) and entityExists(n2) then
                setPairCollision(n1, n2, true)
            end
        else
            CpHarvesterGhost.nodePairCounts[nodeKey] = count
        end
    end
    local counter = CpHarvesterGhost.wheelCounter
    for _, physics in ipairs(pair.wheels) do
        physics[counter] = math.max((physics[counter] or 1) - 1, 0)
        physics.isPositionDirty = true
    end
    if exists(pair.a) then
        CpUtil.debugVehicle(CpDebug.DBG_TRAFFIC, pair.a, 'Solid again with %s',
                exists(pair.b) and CpUtil.getName(pair.b) or 'a harvester that is gone')
    end
end

--- Called by the harvester's drive strategy every update: starts and ends its pairs with the other harvesters.
function CpHarvesterGhost.update(vehicle)
    local last = CpHarvesterGhost.lastCheck[vehicle]
    if last ~= nil and g_time - last < CpHarvesterGhost.checkIntervalMs then
        return
    end
    CpHarvesterGhost.lastCheck[vehicle] = g_time
    local enabled = CpHarvesterGhost.isEnabled(vehicle)
    -- our pairs: end them when apart, gone or switched off
    for key, pair in pairs(CpHarvesterGhost.ghostPairs) do
        if pair.a == vehicle or pair.b == vehicle then
            local other = pair.a == vehicle and pair.b or pair.a
            if not enabled or not exists(vehicle) or not exists(other) or
                    not ProximityController.areVehiclesClose(vehicle, other, CpHarvesterGhost.endDistance) then
                CpHarvesterGhost.endPair(key)
            end
        end
    end
    if not enabled or not exists(vehicle) or setPairCollision == nil then
        return
    end
    for other, _ in pairs(CpHarvesterGhost.harvesters) do
        if other ~= vehicle and exists(other) and not CpHarvesterGhost.isPaired(vehicle, other) and
                ProximityController.areVehiclesClose(vehicle, other, CpHarvesterGhost.startDistance) then
            CpHarvesterGhost.startPair(vehicle, other)
        end
    end
end

--- While a wheel ghosts vehicles, leave VEHICLE out of the mask the game builds its wheel shape with.
function CpHarvesterGhost.updateBase(physics, superFunc, ...)
    local collisionMask = physics.collisionMask
    local mask = collisionMask or physics.configCollisionMask or WheelPhysics.COLLISION_MASK
    if (physics[CpHarvesterGhost.wheelCounter] or 0) > 0 and mask ~= nil and CollisionFlag.VEHICLE ~= nil and
            hasFlag(mask, CollisionFlag.VEHICLE) then
        physics.collisionMask = mask - CollisionFlag.VEHICLE
        local result = superFunc(physics, ...)
        physics.collisionMask = collisionMask
        return result
    end
    return superFunc(physics, ...)
end

if WheelPhysics ~= nil and WheelPhysics.updateBase ~= nil then
    WheelPhysics.updateBase = Utils.overwrittenFunction(WheelPhysics.updateBase, CpHarvesterGhost.updateBase)
end
