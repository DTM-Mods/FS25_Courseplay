-- Stand-ins for what the CourseCorrect panel talks to: vehicles with Courseplay's functions, settings, courses,
-- Courseplay's status, the mission, AutoDrive. Each records what is done to it.

------------------------------------------------------------------------------------------------------------------------
-- Settings (Courseplay's AIParameterSetting... as far as the panel uses them)
------------------------------------------------------------------------------------------------------------------------
FakeSetting = {}
FakeSetting.__index = FakeSetting
local function same(a, b)
    return a == b or (type(a) == "number" and type(b) == "number" and math.abs(a - b) < 1e-6)
end

---@param o table name, values, texts (default: the values as text), current (index) or value, title, visible, disabled
function FakeSetting.new(o)
    local s = setmetatable({}, FakeSetting)
    s.name = o.name or "setting"
    s.values = o.values or {false, true}
    s.texts = o.texts
    if s.texts == nil then
        s.texts = {}
        for i, v in ipairs(s.values) do
            s.texts[i] = tostring(v)
        end
    end
    s.current = o.current or 1
    if o.value ~= nil then
        for i, v in ipairs(s.values) do
            if same(v, o.value) then
                s.current = i
            end
        end
    end
    s.title = o.title or s.name
    s.visible = o.visible ~= false
    s.disabled = o.disabled or false
    s.changes = {}
    return s
end
function FakeSetting:getName()
    return self.name
end
function FakeSetting:getValue()
    return self.values[self.current]
end
function FakeSetting:setValue(value, noEventSend)
    for i, v in ipairs(self.values) do
        if same(v, value) then
            self.current = i
        end
    end
    table.insert(self.changes, {value = value, noEventSend = noEventSend})
end
function FakeSetting:setFloatValue(value)
    self:setValue(value)
    self.floatSet = value
end
function FakeSetting:setNextItem()
    self.current = math.min(#self.values, self.current + 1)
    self.nextCalls = (self.nextCalls or 0) + 1
end
function FakeSetting:setPreviousItem()
    self.current = math.max(1, self.current - 1)
    self.previousCalls = (self.previousCalls or 0) + 1
end
function FakeSetting:getString()
    return self.texts[self.current]
end
function FakeSetting:getTitle()
    return self.title
end
function FakeSetting:getIsVisible()
    return self.visible
end
function FakeSetting:getIsDisabled()
    return self.disabled
end

function range(a, b, step)
    local list = {}
    local v = a
    while v <= b + 1e-9 do
        table.insert(list, v)
        v = v + (step or 1)
    end
    return list
end

------------------------------------------------------------------------------------------------------------------------
-- Courses
------------------------------------------------------------------------------------------------------------------------
local FakeWaypoint = {}
FakeWaypoint.__index = FakeWaypoint
function FakeWaypoint:isRowStart()
    return self.rowStart == true
end
function FakeWaypoint:isRowEnd()
    return self.rowEnd == true
end

FakeCourse = {}
FakeCourse.__index = FakeCourse

--- waypoints: {x, z, rowStart, rowEnd, headland (number), connecting}
function FakeCourse.new(o)
    local c = setmetatable({}, FakeCourse)
    c.waypoints = {}
    for i, wp in ipairs(o.waypoints or {}) do
        c.waypoints[i] = setmetatable({x = wp.x, z = wp.z, rowStart = wp.rowStart, rowEnd = wp.rowEnd,
                                       headland = wp.headland, connecting = wp.connecting}, FakeWaypoint)
    end
    c.name = o.name or "Field 7"
    c.workWidth = o.workWidth or 6
    c.multiTools = o.multiTools or 1
    c.headlands = o.headlands or 0
    c.length = o.length or 1000
    c.multiVehicleData = o.multiVehicleData
    return c
end
function FakeCourse:getAllWaypoints()
    return self.waypoints
end
function FakeCourse:getNumberOfWaypoints()
    return #self.waypoints
end
function FakeCourse:isOnConnectingPath(i)
    return self.waypoints[i].connecting == true
end
function FakeCourse:isOnHeadland(i, n)
    local h = self.waypoints[i].headland
    if n then
        return h == n
    end
    return h ~= nil
end
function FakeCourse:getWorkWidth()
    return self.workWidth
end
function FakeCourse:getMultiTools()
    return self.multiTools
end
function FakeCourse:getNumberOfHeadlands()
    return self.headlands
end
function FakeCourse:getLength()
    return self.length
end
function FakeCourse:getName()
    return self.name
end
function FakeCourse:copy(vehicle)
    local c = setmetatable({}, FakeCourse)
    for k, v in pairs(self) do
        c[k] = v
    end
    c.copiedFor = vehicle
    c.copyOf = self
    return c
end
function FakeCourse:setPosition(position)
    self.position = position
end

--- A course for several vehicles: lanes = {[position] = {{x, z, rowStart}...}}, position: the lane it is turned to
function FakeCourse.team(o)
    local data = {waypoints = {}, position = o.position or o.positions[1]}
    function data:getPosition()
        return self.position
    end
    for position, wps in pairs(o.lanes) do
        data.waypoints[position] = {}
        for i, wp in ipairs(wps) do
            data.waypoints[position][i] = setmetatable({x = wp.x, z = wp.z, rowStart = wp.rowStart}, FakeWaypoint)
        end
    end
    local c = FakeCourse.new({waypoints = o.waypoints or o.lanes[data.position], name = o.name, workWidth = o.workWidth,
                              multiTools = o.multiTools})
    c.multiVehicleData = data
    local setPosition = c.setPosition
    function c:setPosition(position)
        self.position = position
        -- a copy has its own data, turned to the lane
        local copy = {waypoints = self.multiVehicleData.waypoints, position = position}
        copy.getPosition = data.getPosition
        self.multiVehicleData = copy
    end
    return c
end

------------------------------------------------------------------------------------------------------------------------
-- Courseplay's status of a vehicle
------------------------------------------------------------------------------------------------------------------------
FakeStatus = {}
FakeStatus.__index = FakeStatus
function FakeStatus.new(o)
    o = o or {}
    return setmetatable({active = o.active or false, currentWaypointIx = o.ix, numberOfWaypoints = o.n,
                         timeText = o.time or "", balesText = o.bales, compaction = o.compaction}, FakeStatus)
end
function FakeStatus:getIsActive()
    return self.active
end
function FakeStatus:getTimeRemainingText()
    return self.timeText
end
function FakeStatus:getBalesText()
    return self.balesText
end
function FakeStatus:getCompactionText(withoutPercent)
    return withoutPercent and tostring(self.compaction) or (tostring(self.compaction) .. "%")
end
function FakeStatus:getSiloFillLevelPercentageLeftOver()
    return "40%"
end

------------------------------------------------------------------------------------------------------------------------
-- Vehicles
------------------------------------------------------------------------------------------------------------------------
FakeVehicle = {}
FakeVehicle.__index = FakeVehicle
VEHICLES = {}

--- o: name, x, z, dx, dz, farmId, and any of the flags read by the methods below
function FakeVehicle.new(o)
    o = o or {}
    local v = setmetatable(o, FakeVehicle)
    v.name = v.name or "Tractor"
    v.rootNode = newNode(v.x or 0, v.z or 0, v.dx or 0, v.dz or 1)
    v.farmId = v.farmId or 1
    v.calls = {}
    v.jobValue = v.jobValue or 1
    v.jobValues = v.jobValues or {1}
    v.jobSetting = FakeSetting.new({name = "selectedJob", values = v.jobValues, value = v.jobValue,
                                    texts = v.jobTexts})
    v.generator = v.generator or makeGeneratorSettings(v.generatorOptions)
    -- (Courseplay's specialization table: CpCourseGeneratorSettings.getSpec reads it)
    v["spec_FS25_Courseplay.cpCourseGeneratorSettings"] = v.generator
    v.cpSettings = v.cpSettings or makeVehicleSettings()
    v.status = v.status or FakeStatus.new()
    table.insert(VEHICLES, v)
    return v
end
local function called(v, name, ...)
    table.insert(v.calls, {name, ...})
end
function FakeVehicle:countCalls(name)
    local n = 0
    for _, c in ipairs(self.calls) do
        if c[1] == name then
            n = n + 1
        end
    end
    return n
end
function FakeVehicle:setPosition(x, z)
    setNodePosition(self.rootNode, x, z)
end
function FakeVehicle:getName()
    return self.name
end
function FakeVehicle:getOwnerFarmId()
    return self.farmId
end
function FakeVehicle:getRootVehicle()
    return self.root or self
end
function FakeVehicle:getIsCpActive()
    return self.cpActive == true
end
function FakeVehicle:getIsAIActive()
    return self.cpActive == true or self.aiActive == true
end
function FakeVehicle:getIsCpFieldWorkActive()
    return self.cpActive == true and self.jobValue == 1
end
function FakeVehicle:getIsCpCombineUnloaderActive()
    return self.cpActive == true and self.jobValue == 5
end
function FakeVehicle:getIsCpCourseRecorderActive()
    return self.recording == true
end
function FakeVehicle:getIsCpCourseRecorderPaused()
    return self.recordingPaused == true
end
function FakeVehicle:getCanStartCpCourseRecorder()
    return self.canRecord == true
end
function FakeVehicle:cpIsHudFieldWorkJobSelected()
    return self.jobSetting:getValue() == 1
end
function FakeVehicle:cpIsHudBaleFinderJobSelected()
    return self.jobSetting:getValue() == 2
end
function FakeVehicle:cpIsHudBunkerSiloJobSelected()
    return self.jobSetting:getValue() == 3
end
function FakeVehicle:cpIsHudSiloLoaderJobSelected()
    return self.jobSetting:getValue() == 4
end
function FakeVehicle:cpIsHudUnloaderJobSelected()
    return self.jobSetting:getValue() == 5
end
function FakeVehicle:cpGetHudSelectedJobSetting()
    return self.jobSetting
end
function FakeVehicle:getCanStartCp()
    if self.canStart ~= nil then
        return self.canStart
    end
    return self.course ~= nil
end
function FakeVehicle:getCanStartCpFieldWork()
    return self.canFieldWork ~= false
end
function FakeVehicle:getCanStartCpCombineUnloader()
    return self.canUnload == true
end
function FakeVehicle:hasCpCourse()
    return self.course ~= nil
end
function FakeVehicle:getFieldWorkCourse()
    return self.course
end
function FakeVehicle:setFieldWorkCourse(course)
    called(self, "setFieldWorkCourse", course)
    self.course = course
end
function FakeVehicle:cpGetFieldPolygon()
    return self.polygon
end
function FakeVehicle:getCurrentCpCourseName()
    return self.course and self.course:getName() or ""
end
function FakeVehicle:cpStartStopDriver(isStartedByHud)
    called(self, "cpStartStopDriver", isStartedByHud)
end
function FakeVehicle:getCourseGeneratorSettings()
    return self.generator
end
function FakeVehicle:getCourseGeneratorSettingsTable()
    return self.generator.list
end
function FakeVehicle:getCpSettings()
    return self.cpSettings
end
function FakeVehicle:getCpLaneOffsetSetting()
    return self.cpSettings.laneOffset
end
function FakeVehicle:getCpStartingPointSetting()
    return self.cpSettings.startingPoint
end
function FakeVehicle:cpIsFieldBoundaryDetectionRunning()
    return self.detecting == true
end
function FakeVehicle:closeCpHud()
    called(self, "closeCpHud")
end
function FakeVehicle:resetCpHud()
    called(self, "resetCpHud")
end
function FakeVehicle:resetCpCoursesFromGui()
    called(self, "resetCpCoursesFromGui")
    self.course = nil
end
function FakeVehicle:cpReverseCurrentCourse()
    called(self, "cpReverseCurrentCourse")
end
function FakeVehicle:cpCopyCourse(course)
    called(self, "cpCopyCourse", course)
end
function FakeVehicle:cpStartCourseRecorder()
    called(self, "cpStartCourseRecorder")
end
function FakeVehicle:cpStopCourseRecorder()
    called(self, "cpStopCourseRecorder")
end
function FakeVehicle:toggleCpCourseRecorderPause()
    called(self, "toggleCpCourseRecorderPause")
end
function FakeVehicle:getJob()
    return self.job
end
function FakeVehicle:getCpStatus()
    return self.status
end
function FakeVehicle:getIsControlled()
    return self.controlled == true
end
function FakeVehicle:getLastSpeed()
    return self.speed or 0
end
function FakeVehicle:appendLoadedCpCourse(file)
    called(self, "appendLoadedCpCourse", file)
    if file.course then
        self.course = file.course
    end
end
function FakeVehicle:saveCpCourses(file, name)
    called(self, "saveCpCourses", file, name)
    return self.saveResult ~= false
end
function FakeVehicle:requestActionEventUpdate()
    called(self, "requestActionEventUpdate")
end

--- The course generator settings of a vehicle (the ones the panel reads)
function makeGeneratorSettings(o)
    o = o or {}
    local g = {list = {}}
    local function add(setting)
        g[setting.name] = setting
        table.insert(g.list, setting)
    end
    add(FakeSetting.new({name = "workWidth", values = range(0.5, 57, 0.1), value = o.workWidth or 6, title = "Work width"}))
    g.workWidth.texts = {}
    for i, v in ipairs(g.workWidth.values) do
        g.workWidth.texts[i] = string.format("%.1f m", v)
    end
    for i, v in ipairs(g.workWidth.values) do
        if math.abs(v - (o.workWidth or 6)) < 1e-6 then
            g.workWidth.current = i
        end
    end
    add(FakeSetting.new({name = "multiTools", values = {1, 2, 3, 4, 5}, value = o.multiTools or 1, title = "Multiple tools",
                         visible = o.multiToolsVisible ~= false}))
    add(FakeSetting.new({name = "fieldMargin", values = range(-5, 6, 1), value = 0, title = "Field margin"}))
    add(FakeSetting.new({name = "numberOfHeadlands", values = range(0, 40), value = o.headlands or 2, title = "Headlands"}))
    add(FakeSetting.new({name = "automaticHeadlands", values = {false, true}, value = o.automatic ~= false,
                         title = "Automatic headlands"}))
    add(FakeSetting.new({name = "headlandWidth", values = range(10, 100, 5), value = o.headlandWidth or 40,
                         title = "Headland width"}))
    for i, v in ipairs(g.headlandWidth.values) do
        g.headlandWidth.texts[i] = string.format("%d m", v)
    end
    add(FakeSetting.new({name = "centerMode", values = {1, 2, 3, 4, 5}, value = o.centerMode or 1, title = "Row pattern"}))
    add(FakeSetting.new({name = "rowsPerLand", values = range(2, 24, 2), value = o.rowsPerLand or 6, title = "Rows per land",
                         visible = o.lands == true}))
    add(FakeSetting.new({name = "autoRowAngle", values = {false, true}, value = true, title = "Row direction"}))
    add(FakeSetting.new({name = "manualRowAngleDeg", values = range(0, 180, 10), value = 0, title = "Row angle"}))
    add(FakeSetting.new({name = "rowOverlapPercent", values = range(0, 20), value = 0, title = "Row overlap"}))
    add(FakeSetting.new({name = "useSameTurnWidth", values = {false, true}, value = false, title = "Same turn width"}))
    add(FakeSetting.new({name = "startOnHeadland", values = {false, true}, value = true, title = "Start on"}))
    add(FakeSetting.new({name = "sharpenCorners", values = {false, true}, value = true, title = "Sharpen corners"}))
    return g
end

function makeVehicleSettings()
    local s = {}
    s.toolOffsetX = FakeSetting.new({name = "toolOffsetX", values = range(-10, 10, 0.5), value = 0, title = "Tool offset"})
    s.laneOffset = FakeSetting.new({name = "laneOffset", values = {0}, title = "Lane offset"})
    s.startingPoint = FakeSetting.new({name = "startingPoint", values = {1, 2, 3}, value = 1,
                                       texts = {"nearest", "first", "last"}})
    s.showCourse = FakeSetting.new({name = "showCourse", values = {0, 1, 2, 3}, value = 1})
    s.convoyDistance = FakeSetting.new({name = "convoyDistance", values = range(40, 400, 5), value = 75,
                                        title = "Convoy distance"})
    s.baleCollectorOffset = FakeSetting.new({name = "baleCollectorOffset", values = range(-2, 2, 0.5), value = 0})
    s.levelerHeightOffset = FakeSetting.new({name = "levelerHeightOffset", values = {0, 1}})
    s.bunkerSiloWorkWidth = FakeSetting.new({name = "bunkerSiloWorkWidth", values = {3, 4}})
    s.loadingShovelHeightOffset = FakeSetting.new({name = "loadingShovelHeightOffset", values = {0, 1}})
    s.fullThreshold = FakeSetting.new({name = "fullThreshold", values = {80, 90}})
    s.combineOffsetX = FakeSetting.new({name = "combineOffsetX", values = {0, 1}})
    s.combineOffsetZ = FakeSetting.new({name = "combineOffsetZ", values = {0, 1}})
    return s
end

--- A square field outline around (cx, cz), side length size
function square(cx, cz, size)
    local h = size / 2
    return {{x = cx - h, z = cz - h}, {x = cx + h, z = cz - h}, {x = cx + h, z = cz + h}, {x = cx - h, z = cz + h}}
end

--- A course of n rows up and down in a square field around (cx, cz), with a headland round it
function fieldCourse(o)
    o = o or {}
    local cx, cz, size = o.cx or 0, o.cz or 0, o.size or 100
    local h = size / 2
    local wps = {}
    if o.headland ~= false then
        for _, p in ipairs({{-h + 3, -h + 3}, {h - 3, -h + 3}, {h - 3, h - 3}, {-h + 3, h - 3}, {-h + 3, -h + 3}}) do
            table.insert(wps, {x = cx + p[1], z = cz + p[2], headland = 1})
        end
    end
    local rows = o.rows or 4
    for r = 1, rows do
        local x = cx - h + 10 + (r - 1) * ((size - 20) / math.max(1, rows - 1))
        local z1, z2 = cz - h + 10, cz + h - 10
        if r % 2 == 0 then
            z1, z2 = z2, z1
        end
        table.insert(wps, {x = x, z = z1, rowStart = true})
        table.insert(wps, {x = x, z = (z1 + z2) / 2})
        table.insert(wps, {x = x, z = z2, rowEnd = true})
    end
    return FakeCourse.new({waypoints = wps, name = o.name or "Field 7", workWidth = o.workWidth or 6,
                           headlands = o.headlands or 1, length = o.length or 2500, multiTools = o.multiTools})
end

------------------------------------------------------------------------------------------------------------------------
-- The mission, Courseplay and AutoDrive
------------------------------------------------------------------------------------------------------------------------
g_currentMission = {
    vehicleSystem = {vehicles = VEHICLES},
    environment = {dayTime = 8 * 3600 * 1000},
    missionInfo = {timeScale = 1},
    warnings = {},
}
function g_currentMission:showBlinkingWarning(text, ms)
    table.insert(self.warnings, text)
end
g_currentMission.playerSystem = {}
function g_currentMission.playerSystem:getLocalPlayer()
    return {farmId = 1}
end

g_infoTextManager = {active = {}}
function g_infoTextManager:getActiveInfoTexts()
    return self.active
end

g_Courseplay = {currentVersion = "8.1.0.3-cc.8", globalSettings = {}}
g_Courseplay.globalSettings.isHudMoveable = FakeSetting.new({name = "isHudMoveable", value = true})
g_Courseplay.globalSettings.expertModeActive = FakeSetting.new({name = "expertModeActive", value = false})

g_localPlayer = {entered = {}}
function g_localPlayer:requestToEnterVehicle(v)
    table.insert(self.entered, v)
end

--- AutoDrive: FS25_AutoDrive with its input manager, send-to event and state module; markers in AD_MARKERS
AD_MARKERS = {}
function installAutoDrive()
    FS25_AutoDrive = {
        ADInputManager = {calls = {}},
        AutoDriveSendToEvent = {sent = {}},
        ADStateModule = {HELPER_CP = 1, HELPER_AIVE = 2},
        AutoDrive = {},
    }
    function FS25_AutoDrive.ADInputManager:onInputCall(vehicle, input)
        table.insert(self.calls, {vehicle, input})
        if input == "input_start_stop" and vehicle.ad then
            vehicle.ad.stateModule.active = not vehicle.ad.stateModule.active
        end
    end
    function FS25_AutoDrive.AutoDriveSendToEvent.sendEvent(vehicle, markerId)
        table.insert(FS25_AutoDrive.AutoDriveSendToEvent.sent, {vehicle, markerId})
    end
    function FS25_AutoDrive.AutoDrive:GetAvailableDestinations()
        return AD_MARKERS
    end
    g_Courseplay.autoDrive = FS25_AutoDrive.AutoDrive
end

--- AutoDrive's state of a vehicle
function giveAutoDrive(v, o)
    o = o or {}
    local state = {active = o.active or false, startHelper = o.startHelper or false, usedHelper = o.usedHelper or 2,
                   marker = o.marker}
    function state:isActive()
        return self.active
    end
    function state:getStartHelper()
        return self.startHelper
    end
    function state:getUsedHelper()
        return self.usedHelper
    end
    function state:getFirstMarkerName()
        return self.marker
    end
    v.ad = {stateModule = state}
    return state
end
