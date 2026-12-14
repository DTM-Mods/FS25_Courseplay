"""AutoDrive (docs/specs/autodrive.md, AD): Start away from the field, arriving, unloaders and their combine, Call
truck. CpModernHud.lua as shipped; AutoDrive, the vehicles and Courseplay's jobs are tests/lua/ stand-ins that
record what the panel sends them."""
from harness import check, runtime, test

SCENE = """
g_time = 100000
makeStorage()
-- the field: x and z -50..50, field number 7 on farmland 3
FIELD_AREAS = {{7, -50, -50, 50, 50}}
FARMLANDS = {{3, -60, -60, 60, 60}}
me = FakeVehicle.new({name = "Fendt 942", x = 0, z = 0})
me.course = fieldCourse({})
me.polygon = square(0, 0, 100)
hud = openPanel(me)
frame(hud)
info = hud:getCourseInfo(me, me.course)
-- the course starts at (-47, -47)
function marker(id, name, x, z) AD_MARKERS[id] = {id = id, name = name, x = x, z = z} end

--- A truck that can do Courseplay's unloader job
function truck(name, x, z, o)
    local t = FakeVehicle.new({name = name, x = x, z = z, canUnload = true})
    for k, v in pairs(o or {}) do t[k] = v end
    t.fieldPos = {set = nil}
    local fieldPosition = {getPosition = function() return t.fieldPos.x, t.fieldPos.z end,
                           setPosition = function(_, x, z) t.fieldPos.x, t.fieldPos.z = x, z end}
    t.unloaderJob = {params = {fieldPosition = fieldPosition}, applied = {}, valid = true}
    local job = t.unloaderJob
    function job:getCpJobParameters() return self.params end
    function job:applyCurrentState(v, mission, farmId, direct) table.insert(self.applied, {v = v, farmId = farmId}) end
    function job:setValues() end
    function job:validate() return self.valid, self.reason end
    function t:getCpCombineUnloaderJob() return self.unloaderJob end
    function t:getCpCombineUnloaderJobParameters() return self.unloaderJob.params end
    return t
end
function adCalls(v)
    local n = 0
    for _, c in ipairs(FS25_AutoDrive.ADInputManager.calls) do if c[1] == v and c[2] == 'input_start_stop' then n = n + 1 end end
    return n
end
function step(ms) for _ = 1, ms / 100 do g_time = g_time + 100; CpModernHud.updatePendingAutoDrive() end end
"""


def ad_panel(extra=""):
    lua = runtime(panel=True)
    lua.execute(SCENE)
    lua.execute(extra)
    return lua


@test
def autodrive_present():
    lua = ad_panel("me:setPosition(300, 0)")
    lua.execute("hud:startFieldwork(me, info)")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 1, "AD-001 without AutoDrive Start just starts Courseplay")
    lua.execute("installAutoDrive(); marker(1, 'Field 7', -40, -40); hud:startFieldwork(me, info)")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 2, "AD-001 a vehicle without AutoDrive's state: Courseplay")
    lua.execute("giveAutoDrive(me); FS25_AutoDrive.AutoDriveSendToEvent = nil; hud:startFieldwork(me, info)")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 3, "AD-001 AutoDrive without its send-to event: Courseplay")
    lua.execute("installAutoDrive(); hud:startFieldwork(me, info)")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 3 and lua.eval("#FS25_AutoDrive.AutoDriveSendToEvent.sent") == 1,
          "AD-001 all there: AutoDrive is sent")


@test
def at_the_field():
    lua = ad_panel()
    at = lambda x, z: lua.eval(f"(function() me:setPosition({x}, {z}) return hud:isAtField(me, info) end)()")
    check(at(0, 0) is True, "AD-002 inside the outline")
    check(at(89, 0) is True and at(91, 0) is False, "AD-002 at most 40 m from the edge")
    lua.execute("noOutline = {waypoints = info.plotCourse.waypoints}")
    near = lambda x, z: lua.eval(f"(function() me:setPosition({x}, {z}) return CpModernHud.isAtFieldOf(me, nil, noOutline.waypoints) end)()")
    check(near(-47, -86) is True and near(-47, -88) is False, "AD-002 without an outline: 40 m from a waypoint")


@test
def which_marker():
    lua = ad_panel("installAutoDrive()")
    # Shop: 20 m from the start, 17 m off the field; Gateway: 22.7 m from the start, 12 m off the field
    lua.execute("marker(1, 'Shop', -47, -67); marker(2, 'Gateway', -62, -30)")
    check(lua.eval("hud:findMarker(info).name") == "Gateway",
          "AD-003 one at most 15 m from the field's edge before a nearer one that isn't")
    check(lua.eval("hud:findMarker(info).x") == -62, "AD-003 the marker's place is kept")
    lua.execute("marker(4, 'Field 17', -47, -150)")
    check(lua.eval("hud:findMarker(info).name") == "Gateway", "AD-003 a whole number: 17 is not field 7")
    lua.execute("marker(3, 'Silo 7b', 250, 100)")
    check(lua.eval("hud:findMarker(info).name") == "Gateway", "AD-003 a number on its own: 'Silo 7b' is not field 7")
    lua.execute("marker(3, 'Field7', 250, 100)")
    check(lua.eval("hud:findMarker(info).name") == "Field7", "AD-003 named after the field first ('Field7' is field 7)")
    lua.execute("AD_MARKERS[3] = nil; marker(5, 'Farmland 3', 300, 0)")
    check(lua.eval("hud:findMarker(info).name") == "Farmland 3", "AD-003 or its farmland's number")
    lua.execute("marker(6, 'Hof 3', 0, -40)")
    check(lua.eval("hud:findMarker(info).name") == "Hof 3", "AD-003 the nearest of the best kind")
    lua.execute("AD_MARKERS = {}; marker(1, 'Field 7', 400, 400); FS25_AutoDrive.AutoDrive.GetAvailableDestinations = "
                "function() return AD_MARKERS end")
    check(lua.eval("hud:findMarker(info)") is None, "AD-003 none within 400 m of the course's start: no marker")


@test
def start_away_from_the_field():
    lua = ad_panel("installAutoDrive(); giveAutoDrive(me); marker(9, 'Field 7', -40, -40); me:setPosition(300, 0)")
    lua.execute("frame(hud); starts = findTextsNamed('Start'); clickDrawn(hud, starts[#starts]); frame(hud)")
    sent = lua.eval("FS25_AutoDrive.AutoDriveSendToEvent.sent[1]")
    check(sent is not None and lua.eval("FS25_AutoDrive.AutoDriveSendToEvent.sent[1][2]") == 9,
          "AD-010 away from the field AutoDrive is sent to the field's marker")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 0, "AD-010 Courseplay doesn't start yet")
    check(lua.eval("shownText('AutoDrive takes it to Field 7, CourseCorrect starts the course there.')"),
          "AD-010 the message (On arrival: Start)")
    lua.execute("CpModernHud.startOnArrival = false; hud:startFieldwork(me, info); frame(hud)")
    check(lua.eval("shownText('AutoDrive takes it to Field 7.')"), "AD-010 the message (Stay)")
    lua.execute("AD_MARKERS = {}; hud:startFieldwork(me, info); frame(hud)")
    check(lua.eval("shownText('No AutoDrive marker near this field: CourseCorrect starts from here.')")
          and lua.eval("me:countCalls('cpStartStopDriver')") == 1, "AD-010 no marker: says so and starts here")
    lua.execute("me:setPosition(0, 0); marker(9, 'Field 7', -40, -40); hud:startFieldwork(me, info)")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 2 and lua.eval("#FS25_AutoDrive.AutoDriveSendToEvent.sent") == 2,
          "AD-010 at the field: Courseplay starts as usual")


@test
def on_arrival():
    lua = ad_panel("installAutoDrive(); state = giveAutoDrive(me); marker(9, 'Field 7', -40, -40); me:setPosition(300, 0)")
    lua.execute("CpModernHud.startOnArrival = true; hud:startFieldwork(me, info)")
    check(lua.eval("CpModernHud.pendingAutoDrive[me] ~= nil"), "AD-011 Start: the panel waits to start it")
    lua.execute("CpModernHud.startOnArrival = false; hud:startFieldwork(me, info)")
    check(lua.eval("CpModernHud.pendingAutoDrive[me]") is None, "AD-011 Stay: it doesn't")
    lua.execute("CpModernHud.startOnArrival = true; state.startHelper = true; state.usedHelper = FS25_AutoDrive.ADStateModule.HELPER_CP"
                "; hud:startFieldwork(me, info)")
    check(lua.eval("CpModernHud.pendingAutoDrive[me]") is None and lua.eval("#FS25_AutoDrive.AutoDriveSendToEvent.sent") == 3,
          "AD-011 AutoDrive's start helper is Courseplay: AutoDrive starts it, the panel doesn't")
    lua.execute("state.usedHelper = FS25_AutoDrive.ADStateModule.HELPER_AIVE; hud:startFieldwork(me, info)")
    check(lua.eval("CpModernHud.pendingAutoDrive[me] ~= nil"), "AD-011 another start helper: the panel does")


@test
def stop_autodrive():
    lua = ad_panel("installAutoDrive(); state = giveAutoDrive(me); marker(9, 'Field 7', -40, -40); me:setPosition(300, 0)")
    lua.execute("hud:startFieldwork(me, info); state.active = true; frame(hud); clickText(hud, 'Stop AutoDrive')")
    check(lua.eval("adCalls(me)") == 1, "AD-012 Stop AutoDrive sends AutoDrive's start/stop")
    check(lua.eval("CpModernHud.pendingAutoDrive[me]") is None, "AD-012 and forgets the start")


def sent_and_driving(lua):
    lua.execute("""
        installAutoDrive(); state = giveAutoDrive(me); marker(9, 'Field 7', -40, -40); me:setPosition(300, 0)
        hud:startFieldwork(me, info)
        state.active = true; step(5000)
    """)


@test
def arriving_starts_the_course():
    lua = ad_panel()
    sent_and_driving(lua)
    check(lua.eval("CpModernHud.pendingAutoDrive[me].seenActive") is True, "AD-030 AutoDrive driving is seen")
    lua.execute("me:setPosition(-45, -45); state.active = false; step(1400)")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 0, "AD-030 not before 1.5 s")
    lua.execute("step(200)")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 1 and lua.eval("me.calls[#me.calls][2]") is True,
          "AD-030 1.5 s after AutoDrive stopped at the field the course starts as Start does")
    check(lua.eval("CpModernHud.pendingAutoDrive[me]") is None, "AD-030 then the vehicle is forgotten")
    lua = ad_panel()
    sent_and_driving(lua)
    lua.execute("me:setPosition(1000, 1000); state.active = false; step(2000)")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 0 and lua.eval("CpModernHud.pendingAutoDrive[me]") is None,
          "AD-030 stopped elsewhere: nothing starts")
    lua = ad_panel()
    sent_and_driving(lua)
    lua.execute("me:setPosition(-40, -60); state.active = false; me.aiActive = true; step(2000)")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 0, "AD-030 taken over by a helper: nothing starts")
    lua = ad_panel()
    sent_and_driving(lua)
    lua.execute("me:setPosition(-40, -85); state.active = false; step(2000)")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 1, "AD-030 within 50 m of the marker counts as there")


@test
def forgotten():
    lua = ad_panel("installAutoDrive(); state = giveAutoDrive(me); marker(9, 'Field 7', -40, -40); me:setPosition(300, 0)")
    lua.execute("hud:startFieldwork(me, info); step(14900)")
    check(lua.eval("CpModernHud.pendingAutoDrive[me] ~= nil"), "AD-031 waiting up to 15 s for AutoDrive to set off")
    lua.execute("step(300)")
    check(lua.eval("CpModernHud.pendingAutoDrive[me]") is None, "AD-031 it didn't: forgotten")
    lua.execute("hud:startFieldwork(me, info); me.isDeleted = true; step(100)")
    check(lua.eval("CpModernHud.pendingAutoDrive[me]") is None, "AD-031 a deleted vehicle is forgotten")
    lua.execute("me.isDeleted = false; hud:startFieldwork(me, info); me.ad = nil; step(100)")
    check(lua.eval("CpModernHud.pendingAutoDrive[me]") is None, "AD-031 one without AutoDrive too")


@test
def blocked_at_the_gateway():
    lua = ad_panel()
    sent_and_driving(lua)
    lua.execute("me:setPosition(-40, -60); me.speed = 0.5; step(9900)")
    check(lua.eval("adCalls(me)") == 0, "AD-032 not before 10 s")
    lua.execute("step(300)")
    check(lua.eval("adCalls(me)") == 1, "AD-032 standing 10 s at the field: AutoDrive is stopped")
    lua.execute("step(5000)")
    check(lua.eval("adCalls(me)") == 1, "AD-032 once")
    lua.execute("state.active = false; step(1600)")
    check(lua.eval("me:countCalls('cpStartStopDriver')") == 1, "AD-032 then the course starts")
    lua = ad_panel()
    sent_and_driving(lua)
    lua.execute("me:setPosition(-40, -60); me.speed = 2; step(12000)")
    check(lua.eval("adCalls(me)") == 0, "AD-032 moving (1 km/h or more): not blocked")
    lua.execute("me:setPosition(400, 400); me.speed = 0; step(12000)")
    check(lua.eval("adCalls(me)") == 0, "AD-032 standing away from the field: not blocked")


UNLOADER = """
installAutoDrive()
-- the truck's panel: the unloader job selected
u = truck('Truck', 300, 0, {canStart = true})
giveAutoDrive(u)
u.jobValues = {1, 5}; u.jobSetting.values = {1, 5}; u.jobSetting:setValue(5)
combine = FakeVehicle.new({name = 'Combine', x = 0, z = 0, cpActive = true, jobValue = 1})
combine.course = fieldCourse({}); combine.status = FakeStatus.new({active = true, ix = 25, n = 100})
uh = openPanel(u)
"""


@test
def unloader_map():
    lua = ad_panel(UNLOADER)
    lua.execute("u.fieldPos.x, u.fieldPos.z = 10, 10; map = uh:getUnloaderMap(u)")
    check(lua.eval("map ~= nil and map.combine == combine"), "AD-040 the combine's course round the field position")
    check(lua.eval("map.combineStatus == combine.status") and lua.eval("map.progressIx") == 25,
          "AD-040 with the combine's progress")
    lua.execute("u.polygon = square(0, 0, 100); g_time = g_time + 1001; map = uh:getUnloaderMap(u)")
    check(lua.eval("map.info.plotCourse.outline == u.polygon and map.combine == combine"),
          "AD-040 Courseplay's outline round the position, with the field worker on it")
    lua.execute("combine.course = nil; g_time = g_time + 1001; map = uh:getUnloaderMap(u)")
    check(lua.eval("map.combine") is None and lua.eval("#map.info.plotCourse.waypoints") == 0
          and lua.eval("map.info.plotCourse.outline == u.polygon"), "AD-040 no combine course: the field alone")
    lua.execute("u.polygon = nil; combine.course = fieldCourse({}); u.fieldPos.x = nil; u:setPosition(10, 200)")
    lua.execute("map = uh:getUnloaderMap(u)")
    check(lua.eval("map ~= nil and map.combine == combine"), "AD-040 no field position: a combine within 300 m")
    lua.execute("u:setPosition(10, 400); map = uh:getUnloaderMap(u)")
    check(lua.eval("map") is None, "AD-040 nothing found: no map")
    lua.execute("frame(uh)")
    check(lua.eval("drawnContaining('Its field shows here once the field is set on the map') ~= nil"),
          "AD-040 the panel says why")
    lua.execute("""
        u.fieldPos.x, u.fieldPos.z = 10, 10
        standing = FakeVehicle.new({name = 'Standing', x = 0, z = 0, cpActive = true, jobValue = 1})
        standing.course = fieldCourse({}); standing.status = FakeStatus.new({active = false})
        combine.status = FakeStatus.new({active = true, ix = 1, n = 2})
        hud2 = CpModernHud(u)
        c2 = hud2:findCombineAt(u, 10, 10)
    """)
    check(lua.eval("c2 == combine"), "AD-040 a driving combine before one that stands")


@test
def unloader_panel():
    lua = ad_panel(UNLOADER + "u.fieldPos.x, u.fieldPos.z = 10, 10; frame(uh)")
    check(lua.eval("hasDrawnText('Combine')") and lua.eval("drawnContaining('25% · 25/100') ~= nil"),
          "AD-041 the combine's progress with its name")
    check(lua.eval("uh.plotShown") is True, "AD-041 the map")
    check(lua.eval("#uh.plot.markers") >= 1 and lua.eval("uh.plot.markers[1].vehicle == combine"),
          "AD-041 the combine on the map")


@test
def go_to_combine():
    lua = ad_panel(UNLOADER + "marker(9, 'Field 7', -40, -40); u.fieldPos.x, u.fieldPos.z = 10, 10; frame(uh)")
    check(lua.eval("hasDrawnText('Go to combine')"), "AD-042 away from the field: Go to combine")
    lua.execute("u.ad.stateModule.startHelper = true; u.ad.stateModule.usedHelper = 1; clickText(uh, 'Go to combine'); frame(uh)")
    check(lua.eval("FS25_AutoDrive.AutoDriveSendToEvent.sent[1][1] == u"), "AD-042 AutoDrive takes it to the marker")
    check(lua.eval("shownText('AutoDrive takes it to Field 7, it unloads the combine from there.')"), "AD-042 the message")
    pending = lua.eval("CpModernHud.pendingAutoDrive[u]")
    check(pending is not None and pending["unloader"]["x"] == 10, "AD-042 waits to start the unloader job at its field position,"
          " also when AutoDrive's start helper is Courseplay")
    lua.execute("u.ad.stateModule.active = true; step(1000); u:setPosition(-40, -45); u.ad.stateModule.active = false; step(1600)")
    check(lua.eval("#SENT_EVENTS") == 1 and lua.eval("SENT_EVENTS[1].job == u.unloaderJob"),
          "AD-042 on arrival its unloader job starts")
    check(lua.eval("u:countCalls('cpStartStopDriver')") == 0, "AD-042 not a field work course")
    lua.execute("u:setPosition(-45, -45); frame(uh)")
    check(lua.eval("hasDrawnText('Start')") and not lua.eval("hasDrawnText('Go to combine')"), "AD-042 at the field: Start")
    lua.execute("u:setPosition(300, 0); AD_MARKERS = {}; frame(uh); clickText(uh, 'Go to combine'); frame(uh)")
    check(lua.eval("u:countCalls('cpStartStopDriver')") == 1 and
          lua.eval("shownText('No AutoDrive marker near this field: CourseCorrect starts from here.')"),
          "AD-042 without a marker: Courseplay starts where it is")


@test
def unloader_job_start():
    lua = ad_panel(UNLOADER)
    lua.execute("ok, why = CpModernHud.startUnloaderJob(u, 5, 6)")
    check(lua.eval("ok") is True and lua.eval("#SENT_EVENTS") == 1, "AD-043 a valid job goes to the server")
    check(lua.eval("u.fieldPos.x") == 5 and lua.eval("u.fieldPos.z") == 6, "AD-043 its field position set")
    check(lua.eval("u.unloaderJob.applied[1].farmId") == 1, "AD-043 the current state for the local player's farm")
    lua.execute("u.unloaderJob.valid = false; u.unloaderJob.reason = 'No unload target'; ok, why = CpModernHud.startUnloaderJob(u)")
    check(lua.eval("ok") is False and lua.eval("why") == "No unload target" and lua.eval("#SENT_EVENTS") == 1,
          "AD-043 not valid: not sent, the reason back")
    lua.execute("u.unloaderJob.valid = true; u.aiActive = true; ok = CpModernHud.startUnloaderJob(u)")
    check(lua.eval("ok") is False, "AD-043 not for a vehicle a helper drives")
    lua.execute("u.aiActive = false; u.canUnload = false; ok = CpModernHud.startUnloaderJob(u)")
    check(lua.eval("ok") is False, "AD-043 not when it can't start the unloader job")
    lua.execute("u.canUnload = true; u.isDeleted = true; ok = CpModernHud.startUnloaderJob(u)")
    check(lua.eval("ok") is False, "AD-043 not for a deleted vehicle")
    lua.execute("""
        u.isDeleted = false; u.unloaderJob.valid = false; u.unloaderJob.reason = 'Trailer full'
        CpModernHud.pendingAutoDrive[u] = {marker = {x = -40, z = -40}, since = g_time, seenActive = true,
                                           unloader = {x = 1, z = 2}}
        u:setPosition(-40, -40); step(1600)
    """)
    check(lua.eval("g_currentMission.warnings[1]") == "CP: Trailer full", "AD-043 on arrival the reason blinks")


@test
def call_truck_list():
    lua = ad_panel(UNLOADER)
    lua.execute("""
        hud.callingTruck = nil
        me.spec_combine = {}
        near_ = truck('Closer', 0, 850)
        far = truck('Far', 1200, 0)
        busy = truck('Busy', 10, 10, {aiActive = true})
        driven = truck('Driven', 10, 10, {controlled = true})
        other = truck('Other farm', 10, 10, {farmId = 2})
        notruck = FakeVehicle.new({name = 'Tractor', x = 5, z = 5})
        frame(hud); clickText(hud, 'Call truck'); frame(hud)
    """)
    check(lua.eval("hasDrawnText('Which truck should come?')"), "AD-050 the question")
    names = [t for t in lua.eval("drawnTexts()").values() if t in ["Closer", "Far", "Busy", "Driven", "Other farm", "Tractor", "Truck"]]
    check(names == ["Truck", "Closer", "Far"], f"AD-050 the free trucks, nearest first: {names}")
    check(lua.eval("hasDrawnText('850 m') and hasDrawnText('1.2 km')"), "AD-050 with their distance")
    for i in range(5):
        lua.execute(f"truck('More{i}', 2000 + {i}, 0)")
    lua.execute("frame(hud)")
    shown = [t for t in lua.eval("drawnTexts()").values() if (t.startswith("More") and t[4:].isdigit()) or t in ["Closer", "Far", "Truck"]]
    check(len(shown) == 5, f"AD-050 at most 5: {shown}")
    lua.execute("clickText(hud, 'Cancel'); frame(hud)")
    check(lua.eval("hud.callingTruck") is None and lua.eval("hud.plotShown") is True, "AD-050 Cancel")
    lua.execute("for _, v in ipairs(VEHICLES) do if v ~= me then v.canUnload = false end end"
                "; hud.callingTruck = me; frame(hud)")
    check(lua.eval("hasDrawnText('No free truck with a trailer on the farm.')"), "AD-050 none free")
    lua.execute("me.spec_combine = nil; AIUtil = {hasChildVehicleWithSpecialization = function(v, s) return s == Combine end}"
                "; Combine = {}; hud.callingTruck = nil; frame(hud)")
    check(lua.eval("hasDrawnText('Call truck')"), "AD-050 a vehicle with a combine attached is a combine too")


@test
def calling_a_truck():
    lua = ad_panel(UNLOADER + "me.spec_combine = {}")
    lua.execute("t = truck('Near', 0, 10); hud:callTruck(me, t, info); frame(hud)")
    check(lua.eval("shownText('Near unloads here now.')") and lua.eval("#SENT_EVENTS") == 1,
          "AD-051 at the field its unloader job starts at once")
    x, z = lua.eval("t.fieldPos.x"), lua.eval("t.fieldPos.z")
    mid = lua.eval("info.plotCourse.waypoints[math.floor(#info.plotCourse.waypoints / 2)]")
    check(mid["t"] in ("R", "H") and x == mid["x"] and z == mid["z"], "AD-044 the row waypoint in the middle of the course")
    lua.execute("t.unloaderJob.valid = false; t.unloaderJob.reason = 'No trailer'; hud:callTruck(me, t, info); frame(hud)")
    check(lua.eval("shownText('Near: No trailer')") and lua.eval("textColorIs('Near: No trailer', 'danger')"),
          "AD-051 or the reason it can't")
    lua.execute("t.canUnload = false; hud:callTruck(me, t, info); frame(hud)")
    check(lua.eval("shownText('Near could not start.')"), "AD-051 or that it could not start")
    lua.execute("far = truck('Far', 600, 0); giveAutoDrive(far); hud:callTruck(me, far, info); frame(hud)")
    check(lua.eval("shownText('Far has no AutoDrive marker near this field, drive it here first.')"),
          "AD-051 away without a marker")
    lua.execute("marker(9, 'Field 7', -40, -40); hud:callTruck(me, far, info); frame(hud)")
    check(lua.eval("shownText('AutoDrive brings Far to Field 7, it unloads the combine from there.')"), "AD-051 the message")
    check(lua.eval("far.fieldPos.x") == x and lua.eval("CpModernHud.pendingAutoDrive[far].unloader.x") == x,
          "AD-051 its field position set, its job starts on arrival")
    lua.execute("plain = truck('Plain', 600, 0); hud:callTruck(me, plain, info)")
    check(lua.eval("#SENT_EVENTS") == 2, "AD-051 a truck without AutoDrive starts at once")
    lua.execute("""
        rowless = FakeCourse.new({waypoints = {{x = 1, z = 1, connecting = true}, {x = 2, z = 2, connecting = true},
                                               {x = 3, z = 3, connecting = true}}})
        rinfo = hud:getCourseInfo(me, rowless, 'rowless')
        last = truck('Last', 0, 0); hud:callTruck(me, last, rinfo)
    """)
    check(lua.eval("last.fieldPos.x") == 1, "AD-044 no row or headland: waypoint n/2 rounded down (1 of 3)")


CAN_CALL = """
-- Courseplay 8.2.0.0's call for a combine the player drives, as a client sees it: a choice goes out as a request
-- (no noEventSend), the state changes only when the server's answer comes back
me.calling, me.requests, me.canCall = false, {}, true
function me:cpCanCallManualUnloader() return self.canCall end
function me:cpIsManualCombineCallingUnloader() return self.calling end
function me:cpSetManualUnloaderActive(active, noEventSend) table.insert(self.requests, {active, noEventSend}) end
"""


@test
def call_unloader_switch():
    lua = ad_panel()
    lua.execute("frame(hud)")
    check(lua.eval("hasDrawnText('Call')") is False, "AD-052 a vehicle without Courseplay's call has no switch")
    lua.execute(CAN_CALL + "frame(hud)")
    check(lua.eval("hasDrawnText('Unloader') and hasDrawnText('Call') and hasDrawnText('Off')"),
          "AD-052 a vehicle that can call has the switch Unloader: Call | Off")
    check(lua.eval("findDrawnText('Unloader').y < findDrawnText('Start at').y"), "AD-052 under Start at and On arrival")
    lowest = lua.eval("(function() local y = 1 for _, d in ipairs(DRAWN) do if d.kind == 'text' then y = math.min(y, d.y) end end return y end)()")
    check(lowest >= lua.eval("hud.box.y"), f"AD-052 the panel grows by the switch's row: every text inside it ({lowest})")
    lua.execute("clickText(hud, 'Off'); frame(hud)")
    check(lua.eval("#me.requests") == 0, "AD-052 it shows Courseplay's state: Off is already chosen")
    lua.execute("clickText(hud, 'Call'); frame(hud)")
    check(lua.eval("#me.requests") == 1 and lua.eval("me.requests[1][1]") is True and lua.eval("me.requests[1][2]") is None,
          "AD-052 Call goes to Courseplay's cpSetManualUnloaderActive(true), which sends it to the server")
    lua.execute("clickText(hud, 'Call'); frame(hud)")
    check(lua.eval("#me.requests") == 2, "AD-052 until the server's answer comes back the switch still shows Off")
    lua.execute("me.calling = true; frame(hud); clickText(hud, 'Call'); frame(hud)")
    check(lua.eval("#me.requests") == 2, "AD-052 the server accepted: Call is chosen")
    lua.execute("clickText(hud, 'Off'); frame(hud)")
    check(lua.eval("#me.requests") == 3 and lua.eval("me.requests[3][1]") is False, "AD-052 Off asks to stop calling")
    lua.execute("me.course = nil; frame(hud)")
    check(lua.eval("hasDrawnText('Call')"), "AD-052 without a course too")
    lua.execute("me.canCall = false; frame(hud)")
    check(lua.eval("hasDrawnText('Call')") is False, "AD-052 a vehicle that can't call (Courseplay drives it) has none")
