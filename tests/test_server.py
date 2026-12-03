"""Starting on a dedicated server (docs/specs/server.md, SRV). Runs scripts/ai/CpJobStart.lua as shipped and the real
startCpAtFirstWp / startCpAtLastWp functions of the five specializations (taken unchanged from the shipped files), on
a stand-in for each kind of game: a dedicated server (no local player, no client), single player or the host of a
listen server (both), and a pure client (no server). The jobs are stand-ins that record the farm they were given."""
import re

from harness import check, function_source, read, runtime, test

# (the specialization: its file and table, whether its starts override field work's and so take superFunc)
SPECS = [
    ("CpAIFieldWorker", False),
    ("CpAIBaleFinder", True),
    ("CpAIBunkerSiloWorker", True),
    ("CpAICombineUnloader", True),
    ("CpAISiloLoaderWorker", True),
]
STARTS = ["startCpAtFirstWp", "startCpAtLastWp"]

ENV = """
CpDebug = {DBG_FIELDWORK = 1}
CpUtil = {debugVehicle = function() end}
SENT, STARTED = {}, {}
AIJobStartRequestEvent = {}
function AIJobStartRequestEvent.new(job, farmId) return {job = job, farmId = farmId} end

--- a job that records the farm it was given and what was asked of it
function newJob(valid)
    local lane = {value = 0}
    function lane:setValue(v) self.value = v end
    function lane:getString() return tostring(self.value) end
    local params = {laneOffset = lane, baleWrapType = {setValue = function() end, getValue = function() return 1 end}}
    local job = {valid = valid}
    function job:applyCurrentState(vehicle, mission, farmId, isDirectStart) self.farmId = farmId; self.applied = true end
    function job:getCpJobParameters() return params end
    function job:setValues() self.valuesSet = true end
    function job:validate() return self.valid end
    return job
end

--- the kinds of game: a dedicated server, single player (or the host of a listen server), a client
function game(kind)
    SENT, STARTED = {}, {}
    local localPlayer = kind ~= "dedicated" and {farmId = 2} or nil
    g_currentMission = {playerSystem = {getLocalPlayer = function() return localPlayer end},
                        aiSystem = {startJob = function(_, job, farmId) table.insert(STARTED, {job = job, farmId = farmId}) end}}
    g_server = kind ~= "client" and {} or nil
    if kind == "dedicated" then
        g_client = nil
    else
        g_client = {getServerConnection = function()
            return {sendEvent = function(_, event) table.insert(SENT, event) end}
        end}
    end
end

--- a vehicle of farm 3 that can start every job, its jobs valid or not
function newVehicle(valid, canStart)
    local v = {}
    local job = newJob(valid)
    v.job = job
    local spec = {cpJob = job, cpJobStartAtFirstWp = job, cpJobStartAtLastWp = job}
    for _, name in ipairs({"spec_cpAIBaleFinder", "spec_cpAICombineUnloader", "spec_cpAISiloLoaderWorker",
                           "spec_FS25_Courseplay.cpAIFieldWorker", "spec_FS25_Courseplay.cpAIBunkerSiloWorker"}) do
        v[name] = spec
    end
    function v:getOwnerFarmId() return 3 end
    function v:updateAIFieldWorkerImplementData() end
    function v:hasCpCourse() return true end
    function v:getCpLaneOffsetSetting() return {getValue = function() return 0 end} end
    for _, f in ipairs({"getCanStartCpFieldWork", "getCanStartCpBaleFinder", "getCanStartCpBunkerSiloWorker",
                        "getCanStartCpCombineUnloader", "getCanStartCpSiloLoaderWorker"}) do
        v[f] = function() return canStart end
    end
    return v
end
function noSuper() return false end
--- what was sent or started: "job:<farm>" for the vehicle's job, comma separated
function summary(list)
    local out = {}
    for i, e in ipairs(list) do out[i] = (e.job == V.job and "job" or "other") .. ":" .. tostring(e.farmId) end
    return table.concat(out, ",")
end
"""


def start_runtime():
    lua = runtime(files=["scripts/ai/CpJobStart.lua"], fakes=False, before=ENV)
    for name, _ in SPECS:
        rel = f"scripts/specializations/{name}.lua"
        lua.execute(f"{name} = {{SPEC_NAME = 'FS25_Courseplay.' .. '{name[0].lower() + name[1:]}'}}")
        if "function " + name + ".getSpec(" in read(rel):
            lua.globals().__load_chunk(function_source(rel, name + ".getSpec"), "@" + rel)
        for start in STARTS:
            lua.globals().__load_chunk(function_source(rel, f"{name}:{start}"), "@" + rel)
    return lua


def start(lua, name, takes_super, start_name, kind, valid=True, can_start=True):
    """Runs one start on a vehicle in a kind of game: (what it returned, the farm the job got, sent, started)"""
    lua.execute(f"game('{kind}'); V = newVehicle({str(valid).lower()}, {str(can_start).lower()})")
    call = f"{name}.{start_name}(V, noSuper)" if takes_super else f"{name}.{start_name}(V)"
    result = lua.eval(call)
    farm = lua.eval("V.job.farmId")
    sent, started = lua.eval("summary(SENT)"), lua.eval("summary(STARTED)")
    return result, farm, sent, started


def every_start():
    for name, takes_super in SPECS:
        for start_name in STARTS:
            yield name, takes_super, start_name


@test
def dedicated_server_starts_the_job_itself():
    lua = start_runtime()
    for name, takes_super, start_name in every_start():
        where = f"{name}:{start_name}"
        result, farm, sent, started = start(lua, name, takes_super, start_name, "dedicated")
        check(farm == 3, f"SRV-001 SRV-020 {where}: without a local player the job's state is for the vehicle's farm 3, not {farm}")
        check(started == "job:3", f"SRV-011 SRV-020 {where}: the server starts the job itself for farm 3: {started}")
        check(sent == "", f"SRV-011 SRV-020 {where}: no start request without a client connection: {sent}")
        check(result is True, f"SRV-011 SRV-020 {where}: the start returns true: {result}")


@test
def single_player_and_listen_host_send_the_request():
    lua = start_runtime()
    for name, takes_super, start_name in every_start():
        where = f"{name}:{start_name}"
        result, farm, sent, started = start(lua, name, takes_super, start_name, "host")
        check(farm == 2, f"SRV-001 SRV-020 {where}: with a local player the job's state is for its farm 2, not {farm}")
        check(sent == "job:3", f"SRV-010 SRV-020 {where}: the start request for the vehicle's farm 3 goes to the server: {sent}")
        check(started == "", f"SRV-010 SRV-020 {where}: the host doesn't start it past the server's checks: {started}")
        check(result is True, f"SRV-010 SRV-020 {where}: the start returns true: {result}")


@test
def a_client_sends_the_request():
    lua = start_runtime()
    for name, takes_super, start_name in every_start():
        where = f"{name}:{start_name}"
        result, farm, sent, started = start(lua, name, takes_super, start_name, "client")
        check(farm == 2 and sent == "job:3" and started == "" and result is True,
              f"SRV-001 SRV-010 SRV-020 {where}: a client sends the request as before: {farm} {sent} {started} {result}")


@test
def nothing_starts_without_a_valid_job():
    lua = start_runtime()
    for name, takes_super, start_name in every_start():
        where = f"{name}:{start_name}"
        for kind in ["dedicated", "host"]:
            for valid, can in [(False, True), (True, False)]:
                result, _, sent, started = start(lua, name, takes_super, start_name, kind, valid, can)
                check(sent == "" and started == "" and result is not True,
                      f"SRV-012 {where} ({kind}, valid {valid}, can start {can}): nothing starts: {sent} {started} {result}")


@test
def starts_dont_read_the_player_or_the_connection():
    for name, _ in SPECS:
        rel = f"scripts/specializations/{name}.lua"
        for start_name in STARTS:
            body = function_source(rel, f"{name}:{start_name}")
            check("getLocalPlayer" not in body and "getServerConnection" not in body,
                  f"SRV-020 {name}:{start_name} leaves the farm and the start to CpJobStart")
            check(body.count("CpJobStart.getFarmId(self)") == 1 and body.count("CpJobStart.startJob(self, ") == 1,
                  f"SRV-020 {name}:{start_name} takes the farm and starts through CpJobStart")


@test
def moddesc_loads_the_start():
    files = re.findall(r'<sourceFile filename="([^"]+)"', read("modDesc.xml"))
    check("scripts/ai/CpJobStart.lua" in files, "SRV-030 modDesc loads scripts/ai/CpJobStart.lua")
    check(files.index("scripts/ai/CpJobStart.lua") + 1 == files.index("scripts/ai/CollisionGhost.lua"),
          "SRV-030 right before CollisionGhost.lua")
