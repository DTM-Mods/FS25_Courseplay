--[[
CourseCorrect: Courseplay's starts at the first and the last waypoint, also on a dedicated server
(docs/specs/server.md, SRV).

AutoDrive hands a vehicle back to Courseplay on the server (its StartCP and RestartCP call startCpAtLastWp).
Upstream Courseplay takes the job's farm from the local player there and sends the start request through the
client's connection; a dedicated server has neither, so the hand-over stopped with a Lua error. The starts of the
field worker, bale finder, combine unloader, bunker silo and silo loader specializations call these two functions
instead. Everywhere that has a local player and a connection to a server (single player, the host of a listen
server, a client) nothing changes.
]]

CpJobStart = {}

--- The farm a start takes the job's current state for: the local player's, without one (a dedicated server) the
--- farm that owns the vehicle.
function CpJobStart.getFarmId(vehicle)
    local playerSystem = g_currentMission.playerSystem
    local player = playerSystem ~= nil and playerSystem:getLocalPlayer() or nil
    if player ~= nil and player.farmId ~= nil then
        return player.farmId
    end
    return vehicle:getOwnerFarmId()
end

--- Starts a valid job for the farm that owns the vehicle: through the start request to the server when this game has
--- a connection to one, as Courseplay always did (the server's own checks decide), otherwise, on a dedicated server,
--- with the game's AI system directly.
function CpJobStart.startJob(vehicle, job)
    local farmId = vehicle:getOwnerFarmId()
    local connection = g_client ~= nil and g_client:getServerConnection() or nil
    if connection ~= nil then
        connection:sendEvent(AIJobStartRequestEvent.new(job, farmId))
    elseif g_server ~= nil then
        g_currentMission.aiSystem:startJob(job, farmId)
    end
end
