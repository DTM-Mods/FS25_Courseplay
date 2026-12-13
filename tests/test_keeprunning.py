"""When lifted: keep running (docs/specs/keeprunning.md, KEEP). Runs AITurn.lua's turn setup, WorkEndHandler.lua and
AIDriveStrategyFieldWorkCourse.lua as shipped; the rest of the turn and of the drive strategy are stand-ins."""
from harness import check, runtime, test

ENV = """
CpDebug = {DBG_TURN = 1}
CpUtil = {debugVehicle = function() end, getName = function() return "implement" end}
Logger = setmetatable({level = {debug = 1}}, {__call = function()
    return setmetatable({}, {__index = function() return function() end end})
end})
VariableWorkWidth = {}
Sprayer = Sprayer or {}
AIDriveStrategyFieldCourse = {}
WorkWidthUtil = {getAIMarkers = function(object) return object.hasMarkers and 1 or nil end}
WorkStartHandler = function() error("turn set up far enough") end
VehicleStateChange = {AI_END_LINE = "AI_END_LINE"}

--- An implement: the game switches it off as it lifts it (aiImplementEndLine)
function implement(on, canTurnOn)
    local o = {turnedOn = on, switchedOn = 0, endLines = 0, hasMarkers = true}
    function o:getIsTurnedOn() return self.turnedOn end
    function o:setIsTurnedOn(v) self.turnedOn = v; if v then self.switchedOn = self.switchedOn + 1 end end
    function o:aiImplementEndLine() self.endLines = self.endLines + 1; self.turnedOn = false end
    if canTurnOn ~= nil then function o:getCanBeTurnedOn() return canTurnOn end end
    return o
end

--- A field work strategy with the When lifted setting (nil: no such setting)
function strategy(keep)
    local s = setmetatable({settings = {}, events = {}}, AIDriveStrategyFieldWorkCourse)
    if keep ~= nil then
        s.settings.keepImplementsRunning = FakeSetting.new({value = keep})
    end
    function s:raiseControllerEvent(e) table.insert(self.events, e) end
    return s
end

--- A turn (named) set up for the vehicle with these implements: its work end handler, raising them all
function raiseInTurn(s, name, implements)
    local vehicle = {getChildVehicles = function() return implements end, raiseStateChange = function() end}
    local turn = setmetatable({}, AITurn)
    pcall(AITurn.init, turn, vehicle, s, {}, {}, {}, 6, name)
    local handler = turn.workEndHandler
    handler.shouldRaiseThisImplement = function() return true end
    handler:raiseImplementsAsNeeded(1)
    return handler
end
"""

FILES = ["scripts/ai/strategies/AIDriveStrategyCourse.lua", "scripts/ai/turns/WorkEndHandler.lua",
         "scripts/ai/turns/AITurn.lua", "scripts/ai/strategies/AIDriveStrategyFieldWorkCourse.lua"]


def keep_runtime():
    return runtime(files=FILES, before=ENV)


@test
def switched_on_again_after_lifting():
    lua = keep_runtime()
    lua.execute("s = strategy(true); mower = implement(true); off = implement(false); "
                "h = raiseInTurn(s, 'CourseTurn', {mower, off})")
    check(lua.eval("mower.endLines") == 1, "KEEP-010 the implement is lifted as before")
    check(lua.eval("mower.turnedOn") is True and lua.eval("mower.switchedOn") == 1,
          "KEEP-010 a running implement is switched on again right after it is lifted")
    check(lua.eval("s.keptRunning[1] == mower") and lua.eval("#s.keptRunning") == 1,
          "KEEP-010 the strategy keeps it (and only it)")
    check(lua.eval("off.turnedOn") is False, "KEEP-010 an implement that was off stays off")


@test
def not_when_finishing_a_row_or_off():
    lua = keep_runtime()
    lua.execute("s = strategy(true); mower = implement(true); raiseInTurn(s, 'FinishRow', {mower})")
    check(lua.eval("mower.turnedOn") is False and lua.eval("s.keptRunning") is None,
          "KEEP-010 finishing a row before a connecting path switches it off as before")
    lua.execute("s = strategy(false); mower = implement(true); raiseInTurn(s, 'CourseTurn', {mower})")
    check(lua.eval("mower.turnedOn") is False and lua.eval("s.keptRunning") is None,
          "KEEP-012 with switch off nothing is switched on")
    lua.execute("s = strategy(nil); s.getKeepImplementsRunning = nil; mower = implement(true); "
                "raiseInTurn(s, 'CourseTurn', {mower})")
    check(lua.eval("mower.turnedOn") is False, "KEEP-012 a strategy without the setting turns as before")
    lua.execute("s = strategy(nil); mower = implement(true); raiseInTurn(s, 'CourseTurn', {mower})")
    check(lua.eval("mower.turnedOn") is False, "KEEP-012 a vehicle without the setting turns as before")


DRIVE = """
function driving(s, state)
    s.states = {INITIAL = {}, TURNING = {}, WORKING = {}}
    s.state = s.states[state]
    s.ppc = {isReversing = function() return false end, getGoalPointPosition = function() return 1, 0, 2 end}
    s.aiTurn = {getDriveData = function() return nil, nil, nil, 5 end}
    s.settings.fieldWorkSpeed = FakeSetting.new({value = 10})
    for _, name in ipairs({"updateFieldworkOffset", "updateLowFrequencyImplementControllers", "setAITarget",
                           "limitSpeed", "checkProximitySensors", "checkDistanceToOtherFieldWorkers", "setMaxSpeed"}) do
        s[name] = function() end
    end
    Markers = {refreshMarkerNodes = function() end}
end
"""


@test
def kept_on_while_turning():
    lua = keep_runtime()
    lua.execute(DRIVE)
    lua.execute("""
        s = strategy(true); mower = implement(true); stuck = implement(true, false); gone = implement(true)
        raiseInTurn(s, 'CourseTurn', {mower, stuck, gone})
        driving(s, 'TURNING')
        -- the game switched them off again a moment later
        mower.turnedOn, stuck.turnedOn, gone.turnedOn = false, false, false
        gone.isDeleted = true
        s:getDriveData(300)
    """)
    check(lua.eval("mower.turnedOn") is False, "KEEP-011 not before 500 ms")
    lua.execute("s:getDriveData(200)")
    check(lua.eval("mower.turnedOn") is True, "KEEP-011 after 500 ms of turning it is switched on again")
    check(lua.eval("stuck.turnedOn") is False, "KEEP-011 not one that can't be turned on")
    check(lua.eval("gone.turnedOn") is False, "KEEP-011 not a deleted one")
    lua.execute("mower.turnedOn = false; s:getDriveData(499)")
    check(lua.eval("mower.turnedOn") is False, "KEEP-011 the timer starts again after each check")
    lua.execute("s:getDriveData(1)")
    check(lua.eval("mower.turnedOn") is True, "KEEP-011 every 500 ms")
    lua.execute("s.state = s.states.WORKING; s:getDriveData(16)")
    check(lua.eval("s.keptRunning") is None, "KEEP-011 once the turn is over the list is forgotten")
