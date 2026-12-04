"""Fleet tab (docs/specs/fleet.md, FLEET): the farm's Courseplay and AutoDrive vehicles, and another vehicle's
course on the panel. CpModernHud.lua as shipped on tests/lua/ stand-ins."""
from harness import check, runtime, test

SCENE = """
g_time = 100000
makeStorage()
installAutoDrive()
me = FakeVehicle.new({name = "Mine", x = 0, z = 0})
me.course = fieldCourse({}); me.polygon = square(0, 0, 100)
me.getCpStatus = function(self) return self.status end
hud = openPanel(me)
CpModernHud.view = CpModernHud.VIEW_FLEET
function cp(name, x, z, o)
    o = o or {}; o.name, o.x, o.z = name, x, z
    local v = FakeVehicle.new(o)
    return v
end
frame(hud)
"""


def fleet(extra=""):
    lua = runtime(panel=True)
    lua.execute(SCENE)
    lua.execute(extra)
    return lua


@test
def who_and_order():
    lua = fleet("""
        w2 = cp('Zeta worker', 10, 0, {cpActive = true, jobValue = 1})
        w1 = cp('Alpha worker', 10, 0, {cpActive = true, jobValue = 1})
        un = cp('Unloader', 10, 0, {cpActive = true, jobValue = 5})
        ad = cp('Ad', 10, 0); giveAutoDrive(ad, {active = true})
        hp = cp('Helper', 10, 0, {aiActive = true})
        idle = cp('Idle', 10, 0)
        foreign = cp('Foreign', 10, 0, {farmId = 2})
        att = cp('Attached', 10, 0); att.root = idle
        plain = {name = 'Plain', rootNode = newNode(0, 0), getOwnerFarmId = function() return 1 end,
                 getName = function() return 'Plain' end}
        table.insert(VEHICLES, plain)
        gone = cp('Gone', 10, 0); gone.isDeleted = true
        g_time = g_time + 1001
        list = hud:getFleet(me)
        names = {}
        for _, e in ipairs(list) do table.insert(names, e.vehicle.name) end
    """)
    names = list(lua.eval("names").values())
    check(names == ["Alpha worker", "Zeta worker", "Unloader", "Ad", "Helper", "Idle", "Mine"],
          f"FLEET-001 the farm's Courseplay and AutoDrive vehicles in order: {names}")
    lua.execute("cp('New', 0, 0); again = hud:getFleet(me)")
    check(lua.eval("again == list"), "FLEET-001 looked for once a second")
    lua.execute("g_time = g_time + 1000; again = hud:getFleet(me)")
    check(lua.eval("#again") == 8, "FLEET-001 a second later again")


@test
def rows():
    lua = fleet("""
        w = cp('Worker', 0, 850, {cpActive = true, jobValue = 1})
        w.getCpStatus = function() return FakeStatus.new({active = true, ix = 40, n = 100, time = '1h:0m'}) end
        ad = cp('Ad', 1200, 0); giveAutoDrive(ad, {active = true, marker = 'Silo'})
        hp = cp('Helper', 10, 0, {aiActive = true})
        hp.getIsCpCourseRecorderActive = nil
        g_time = g_time + 1001; frame(hud)
    """)
    check(lua.eval("hasDrawnText('Mine (you)')"), "FLEET-002 the own vehicle: (you)")
    check(lua.eval("hasDrawnText('Working · 40%')"), "FLEET-002 a Courseplay vehicle's status as the panel's")
    check(lua.eval("hasDrawnText('AutoDrive · Silo')"), "FLEET-002 AutoDrive · <marker>")
    check(lua.eval("hasDrawnText('Other helper active')"), "FLEET-002 another helper")
    check(lua.eval("hasDrawnText('Ready')"), "FLEET-002 the own vehicle's status")
    lua.execute("""
        dot = nil
        local name = findDrawnText('Ad')
        for _, o in ipairs(DRAWN) do
            if o.kind == 'overlay' and o.path:find('hudCircle') and o.w < 0.006 and o.x < name.x
               and math.abs((o.y + o.h / 2) - (name.y + name.size * 0.36)) < 0.004 then dot = o end
        end
    """)
    check(lua.eval("dot ~= nil and sameColor(dot.color, shown(CpModernHud.ROLES.autoDrive.color))"),
          "FLEET-002 a dot in the role color")
    check(lua.eval("hasDrawnText('40% · 1h:0m · done 09:00')"), f"FLEET-003 the progress: {lua.eval('allTexts()')}")
    check(lua.eval("drawnContaining('850 m') ~= nil and drawnContaining('1.2 km') ~= nil"), "FLEET-004 the distance")
    mine = [t for t in lua.eval("drawnTexts()").values() if t.startswith("0 m")]
    check(not mine, "FLEET-004 not for the own vehicle")


TANKS = """
function units(v, list) v.getFillUnits = function() return list end end
function fuel(v, pct, kind)
    v.getConsumerFillUnitIndex = function(_, ft) if ft == FillType[kind or 'DIESEL'] then return 9 end end
    v.getFillUnitFillLevelPercentage = function(_, ix) return pct end
end
"""


@test
def tanks_and_fuel():
    lua = fleet(TANKS + """
        t = cp('Truck', 0, 0)
        units(t, {{capacity = 500, fillLevel = 400, fillType = FillType.DIESEL}})
        trailer = {getFillUnits = function() return {{capacity = 30000, fillLevel = 16200, fillType = FillType.WHEAT}} end}
        t.getAttachedImplements = function() return {{object = trailer}} end
        t.spec_motorized = {consumers = {{fillUnitIndex = 1}}}
        fuel(t, 0.12)
        g_time = g_time + 1001; frame(hud)
    """)
    check(lua.eval("drawnContaining('Wheat 54 %') ~= nil"), f"FLEET-004 the main tank: {lua.eval('allTexts()')}")
    check(lua.eval("hasDrawnText('Fuel 12 %')") and lua.eval("textColorIs('Fuel 12 %', 'warn')"),
          "FLEET-004 fuel under 15 % in the warning color")
    lua.execute("t.getFillUnitFillLevelPercentage = function() return 0.5 end; g_time = g_time + 1001; frame(hud)")
    check(lua.eval("textColorIs('Fuel 50 %', 'muted')"), "FLEET-004 otherwise muted")
    lua.execute("""
        e = cp('E', 0, 0); fuel(e, 0.8, 'ELECTRICCHARGE')
        units(e, {{capacity = 1000, fillLevel = 0.4, fillType = FillType.SEEDS}})
    """)
    lua.execute("g_time = g_time + 1001; frame(hud)")
    check(lua.eval("drawnContaining('Empty') ~= nil") and lua.eval("hasDrawnText('Fuel 80 %')"),
          "FLEET-004 nothing in it (0.4 l): Empty; electric charge as fuel")
    lua.execute("""
        x = cp('X', 0, 0)
        units(x, {{capacity = 50, fillLevel = 50, fillType = FillType.DEF}, {capacity = 40, fillLevel = 20, fillType = FillType.AIR},
                  {capacity = 30, fillLevel = 15, fillType = FillType.FERTILIZER},
                  {capacity = 900, fillLevel = 100, fillType = FillType.SEEDS}})
        x.spec_motorized = {consumers = {{fillUnitIndex = 4}}}
        local deep = {getFillUnits = function() return {{capacity = 99999, fillLevel = 1, fillType = FillType.WHEAT}} end}
        local chain = deep
        for i = 1, 7 do local inner = chain; chain = {getAttachedImplements = function() return {{object = inner}} end} end
        x.getAttachedImplements = function() return {{object = chain}} end
        g_time = g_time + 1001; frame(hud)
    """)
    check(lua.eval("drawnContaining('Fertilizer 50 %') ~= nil"),
          "FLEET-005 not DEF, air or the motor's own consumers; more than 6 deep isn't looked at")


@test
def click_scroll_and_footer():
    lua = fleet("for i = 1, 9 do cp('V' .. i, i, 0, {aiActive = i <= 2}) end; g_time = g_time + 1001; frame(hud)")
    check(lua.eval("clickText(hud, 'V3')") and lua.eval("g_localPlayer.entered[1].name") == "V3",
          "FLEET-006 a click on a row enters the vehicle")
    check(not lua.eval("isClickable(hud, 'Mine (you)')"), "FLEET-006 not the own vehicle")
    rows = [t for t in lua.eval("drawnTexts()").values() if t.startswith("V") and t[1:].isdigit()]
    check(len(rows) == 6, f"FLEET-006 7 rows at once (the own one among them): {rows}")
    check(lua.eval("hasDrawnText('2 of 10 working')") and lua.eval("hasDrawnText('1-7 / 10')"),
          "FLEET-006 N of M working, a-b / M")
    lua.execute("local w = hud.wheelElements[1]; wheelAt(hud, w.x + 0.01, w.y + 0.01, false); frame(hud)")
    check(lua.eval("hasDrawnText('2-8 / 10')"), "FLEET-006 the wheel scrolls")
    lua = fleet("FakeVehicle.getCpStatus = nil; me.getCpStatus = nil; g_time = g_time + 1001; frame(hud)")
    check(lua.eval("hasDrawnText('No Courseplay or AutoDrive vehicle on the farm.')"), "FLEET-006 without any")


@test
def another_vehicles_course():
    lua = fleet("""
        o = cp('Other', 20, 20, {cpActive = true, jobValue = 1})
        o.course = fieldCourse({name = 'Field 9'}); o.polygon = square(0, 0, 100)
        o.getCpStatus = function() return FakeStatus.new({active = true, ix = 10, n = 40}) end
        g_time = g_time + 1001; frame(hud)
    """)
    lua.execute("rowBtn = findTextsNamed('Course'); clickDrawn(hud, rowBtn[#rowBtn]); frame(hud)")
    check(lua.eval("hud.peek == o"), "FLEET-010 the Course button shows that vehicle's course")
    check(lua.eval("hasDrawnText('Other') and hasDrawnText('Working · 25%')"), "FLEET-010 its name and status")
    check(lua.eval("hasDrawnText('25% · 10/40')") and lua.eval("hud.plotShown") is True, "FLEET-010 its progress and map")
    check(lua.eval("drawnContaining('1 headland ·') ~= nil and hasDrawnText('Turns')"), "FLEET-010 summary and details")
    check(lua.eval("hasDrawnText('Field 9')"), "FLEET-010 its details (its course name)")
    lua.execute("clickText(hud, 'Enter vehicle')")
    check(lua.eval("g_localPlayer.entered[1] == o"), "FLEET-011 Enter vehicle enters it")
    lua.execute("frame(hud); clickText(hud, 'Stop')")
    check(lua.eval("o:countCalls('cpStartStopDriver')") == 1, "FLEET-011 Stop stops Courseplay")
    lua.execute("o.cpActive = false; giveAutoDrive(o, {active = true}); frame(hud); clickText(hud, 'Stop AutoDrive')")
    check(lua.eval("#FS25_AutoDrive.ADInputManager.calls") == 1, "FLEET-011 Stop AutoDrive")
    lua.execute("o.ad = nil; o.aiActive = true; frame(hud); clickText(hud, 'Stop helper')")
    check(lua.eval("o:countCalls('cpStartStopDriver')") == 2, "FLEET-011 Stop helper")
    lua.execute("o.aiActive = false; frame(hud)")
    check(not lua.eval("hasDrawnText('Stop')"), "FLEET-011 nothing drives it: no Stop")
    lua.execute("frame(hud); chips = findTextsNamed('Fleet'); clickDrawn(hud, chips[#chips])")
    check(lua.eval("hud.peek") is None, "FLEET-011 the Fleet chip goes back to the list")
    lua.execute("hud.peek = o; o.course = nil; frame(hud)")
    check(lua.eval("hud.peek") is None and lua.eval("hasDrawnText('Mine (you)')"),
          "FLEET-012 no course any more: the list again")
    lua.execute("o.course = fieldCourse({}); hud.peek = o; o.isDeleted = true; frame(hud)")
    check(lua.eval("hud.peek") is None, "FLEET-012 deleted: the list again")
    lua.execute("hud.peek = me; frame(hud)")
    check(lua.eval("hud.peek") is None, "FLEET-012 the panel's own: the list")
    lua.execute("o.isDeleted = false; g_time = g_time + 1001; frame(hud)")
    count = lua.eval("#findTextsNamed('Course')")
    check(count == 2, f"FLEET-010 Course button only for another vehicle with a course (and the tab): {count}")
