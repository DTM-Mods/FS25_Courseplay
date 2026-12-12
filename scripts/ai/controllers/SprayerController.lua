--- Controller for sprayers and fertilizer spreaders
--- Main motivation as of now is to turn the sprayer off while the vehicle is not moving
--- for whatever reason, for instance in a convoy waiting to start.
---@class SprayerController : ImplementController
SprayerController = CpObject(ImplementController)

--- Dummy placeholder for now
function SprayerController:init(vehicle, sprayer)
    self.sprayer = sprayer
    self.sprayerSpec = sprayer.spec_sprayer
    ImplementController.init(self, vehicle, self.sprayer)
    local fillUnitIndex = self.implement:getSprayerFillUnitIndex()
    if self.implement:getFillUnitCapacity(fillUnitIndex) > 0 then
        self:addRefillImplementAndFillUnit(self.implement, self.implement:getSprayerFillUnitIndex())
    end
    for _, supportedSprayType in ipairs(self.sprayerSpec.supportedSprayTypes) do
        for _, src in ipairs(self.sprayerSpec.fillTypeSources[supportedSprayType]) do
            self:debug("Found additional tank for refilling: %s|%d", src.vehicle, src.fillUnitIndex)
            if src.vehicle:getFillUnitCapacity(src.fillUnitIndex) > 0 and not src.vehicle.spec_sprayer then
                self:addRefillImplementAndFillUnit(src.vehicle, src.fillUnitIndex)
            end
        end
    end
end

-------------------------
--- CourseCorrect: sprayers the game left out (ORCH-053)
-------------------------

--- True when the game left this sprayer out of the field worker's AI implements (the Beans & Alpacas Pack's Kuhn
--- AFS 600 orchard sprayer): the game then never starts or ends its lines, so it would stay raised and off.
function SprayerController:isLeftOutByGame()
    if type(self.implement.aiImplementStartLine) ~= "function" or self.vehicle.getAttachedAIImplements == nil then
        return false
    end
    for _, implement in pairs(self.vehicle:getAttachedAIImplements()) do
        if implement.object == self.implement then
            return false
        end
    end
    return true
end

--- Lowers, unfolds and turns on the sprayer like the game does for its own AI implements (the same call the
--- cutter controller makes), only for a sprayer the game left out.
function SprayerController:onLowering()
    if self:isLeftOutByGame() then
        if not self.leftOutLogged then
            self.leftOutLogged = true
            self:info("Sprayer is not one of the game's AI implements: Courseplay lowers and turns it on itself")
        end
        self.implement:aiImplementStartLine()
    end
    self:aimNozzle(false)
end

function SprayerController:onRaising()
    if self:isLeftOutByGame() then
        self.implement:aiImplementEndLine()
    end
    self:aimNozzle(true)
end

--- ORCH-054: the start of a line lowers a tool only when its own AI setting says so (Attachable.lua:1721,
--- <ai><needsLowering>). The AFS 600 says no, like the base game's vineyard sprayer: it sprays raised, lowered it drags
--- on the ground. So Courseplay doesn't lower the hitch of a left-out sprayer either (cc.18 did, taken out in cc.20).

-------------------------
--- CourseCorrect: the turning nozzle of an orchard sprayer (ORCH-055)
-------------------------
--- The Kuhn AFS 600 sprays to one side only: its nozzle turns (the player holds the left mouse button) to spray the
--- two rows on the left or on the right. On a vine course Courseplay turns it at every row: toward the next row of the
--- course, where the rows not sprayed yet are (on the last row, away from the row before), which keeps it pointing at
--- the same side of the field while the direction of travel changes from row to row.

--- Smallest side offset (m) of the spray area from the sprayer that tells which side the nozzle points to.
SprayerController.NOZZLE_SIDE_OFFSET = 0.3
--- Share of the turn after which the nozzle has arrived at its new side (it turns slowly with the turn, ORCH-060).
SprayerController.NOZZLE_TURN_SHARE = 0.9

--- True when node is somewhere below parent.
function SprayerController.isBelow(node, parent)
    local n = node
    for _ = 1, 64 do
        if n == nil or n == 0 then
            return false
        end
        if n == parent then
            return true
        end
        n = getParent(n)
    end
    return false
end

function SprayerController:getSprayAreas()
    local areas = {}
    local spec = self.implement.spec_workArea
    for _, area in pairs(spec and spec.workAreas or {}) do
        if area.type == WorkAreaType.SPRAYER and area.start ~= nil and area.width ~= nil and area.height ~= nil then
            table.insert(areas, area)
        end
    end
    return areas
end

--- The moving tool that turns the spray: it rotates between two limits and the spray areas hang below it. Found once,
--- with one log line; false when the sprayer has none (or more than one, then Courseplay leaves them alone).
function SprayerController:getNozzle()
    if self.nozzle ~= nil then
        return self.nozzle or nil
    end
    local spec = self.implement.spec_cylindered
    local areas = self:getSprayAreas()
    local found, rotating = {}, 0
    for i, tool in ipairs(spec and spec.movingTools or {}) do
        if tool.node ~= nil and tool.rotSpeed ~= nil and tool.rotMin ~= nil and tool.rotMax ~= nil
                and tool.rotationAxis ~= nil and tool.rotMin ~= tool.rotMax then
            rotating = rotating + 1
            for _, area in ipairs(areas) do
                if SprayerController.isBelow(area.start, tool.node) then
                    table.insert(found, {tool = tool, index = i, limitFor = {}})
                    break
                end
            end
        end
    end
    if #found == 1 then
        self.nozzle = found[1]
        self:info("Turning nozzle: moving tool %d (axis %d, %.2f to %.2f): Courseplay turns it at every row of a vine course",
                found[1].index, found[1].tool.rotationAxis, found[1].tool.rotMin, found[1].tool.rotMax)
    else
        self.nozzle = false
        if rotating > 0 then
            self:info("No turning nozzle used: %d turning moving tools, %d of them above the %d spray areas",
                    rotating, #found, #areas)
        end
    end
    return self.nozzle or nil
end

--- The side (+1 or -1, in the tractor's frame) the spray points to, or nil when it is too close to the middle.
function SprayerController:getNozzleSide()
    local directionNode = self.vehicle:getAIDirectionNode()
    local areas = self:getSprayAreas()
    if directionNode == nil or #areas == 0 then
        return nil
    end
    local sum = 0
    for _, area in ipairs(areas) do
        for _, node in ipairs({area.start, area.width, area.height}) do
            local wx, wy, wz = getWorldTranslation(node)
            local x = worldToLocal(directionNode, wx, wy, wz)
            sum = sum + x
        end
    end
    local rx, ry, rz = getWorldTranslation(self.implement.rootNode)
    local offset = sum / (3 * #areas) - worldToLocal(directionNode, rx, ry, rz)
    if math.abs(offset) < SprayerController.NOZZLE_SIDE_OFFSET then
        return nil
    end
    return offset > 0 and 1 or -1
end

--- The rows of a course: first and last waypoint, middle point and direction.
function SprayerController.getCourseRows(course)
    local rows, startIx = {}, nil
    for i = 1, course:getNumberOfWaypoints() do
        local wp = course.waypoints[i]
        if wp:isRowStart() then
            startIx = i
        end
        if wp:isRowEnd() and startIx ~= nil then
            local s, e = course.waypoints[startIx], wp
            local dx, dz = e.x - s.x, e.z - s.z
            local length = math.sqrt(dx * dx + dz * dz)
            if length > 0.1 then
                table.insert(rows, {startIx = startIx, endIx = i, x = (s.x + e.x) / 2, z = (s.z + e.z) / 2,
                                    dx = dx / length, dz = dz / length})
            end
            startIx = nil
        end
    end
    return rows
end

--- The side (+1 or -1, in the frame of a vehicle driving the row) the nozzle must point to on row r: toward the
--- next row, or on the last row away from the row before. Nil for a course of one row.
function SprayerController.getNozzleSideForRow(rows, r)
    local row = rows[r]
    local ox, oz
    if rows[r + 1] then
        ox, oz = rows[r + 1].x - row.x, rows[r + 1].z - row.z
    elseif rows[r - 1] then
        ox, oz = row.x - rows[r - 1].x, row.z - rows[r - 1].z
    else
        return nil
    end
    -- x of the offset in the frame of the row (z along the row, y up)
    local x = ox * row.dz - oz * row.dx
    if math.abs(x) < 0.01 then
        return nil
    end
    return x > 0 and 1 or -1
end

--- ORCH-062: the side for every row, in the order the rows are driven: toward the vine line no row before has sprayed
--- yet, never back at a line already done; when both lines are still to do, toward the next row (getNozzleSideForRow).
--- The lines are numbered by where they lie across the field: line p between the p-th and (p+1)-th row from one
--- side, 0 and #rows the outer ones.
function SprayerController.getNozzleSides(rows)
    local sides, first = {}, rows[1]
    if first == nil then
        return sides
    end
    local function across(row)
        return (row.x - first.x) * first.dz - (row.z - first.z) * first.dx
    end
    local order = {}
    for i = 1, #rows do
        order[i] = i
    end
    table.sort(order, function(a, b)
        return across(rows[a]) < across(rows[b])
    end)
    local position = {}
    for p, i in ipairs(order) do
        position[i] = p
    end
    local sprayed = {}
    for r, row in ipairs(rows) do
        local function sideTo(other)
            local x = (other.x - row.x) * row.dz - (other.z - row.z) * row.dx
            if math.abs(x) < 0.01 then
                return nil
            end
            return x > 0 and 1 or -1
        end
        local p = position[r]
        local above, below = order[p + 1] and rows[order[p + 1]], order[p - 1] and rows[order[p - 1]]
        -- the side (in this row's frame) of line p, toward the rows further across
        local up = above and sideTo(above)
        if up == nil and below then
            local down = sideTo(below)
            up = down and -down
        end
        local side
        if up ~= nil then
            if sprayed[p] and not sprayed[p - 1] then
                side = -up
            elseif sprayed[p - 1] and not sprayed[p] then
                side = up
            else
                side = SprayerController.getNozzleSideForRow(rows, r)
            end
            if side ~= nil then
                sprayed[side == up and p or p - 1] = true
            end
        end
        sides[r] = side
    end
    return sides
end

--- Picks the side for the row being started (lowering) or the next row (raising, at the end of a row).
function SprayerController:aimNozzle(nextRow)
    local strategy = self.driveStrategy
    if strategy == nil or AIDriveStrategyVineFieldWorkCourse == nil or strategy.is_a == nil
            or not strategy:is_a(AIDriveStrategyVineFieldWorkCourse) or strategy.fieldWorkCourse == nil then
        return
    end
    if self:getNozzle() == nil then
        return
    end
    local course = strategy.fieldWorkCourse
    if self.nozzleRows == nil or self.nozzleCourse ~= course then
        self.nozzleRows, self.nozzleCourse = SprayerController.getCourseRows(course), course
        self.nozzleSides = SprayerController.getNozzleSides(self.nozzleRows)
    end
    local ix = course:getCurrentWaypointIx() or 1
    local rows = self.nozzleRows
    local r
    if not nextRow then
        self.nozzleHold = false
        -- lowered inside a row (back to work in the middle of it): that row
        for i, row in ipairs(rows) do
            if row.startIx <= ix and ix < row.endIx then
                r = i
                break
            end
        end
    end
    if r == nil then
        -- ORCH-061: raised at a row end, or lowered at the start of the next row: the next row. After a turn the
        -- course still stands on the last waypoint of the row before, and the row start comes twice (as the sprayer
        -- reaches the row, again when the driver goes back to work): both times it is the next row, never the one
        -- before (that turned the nozzle back after every turn)
        for i, row in ipairs(rows) do
            if row.startIx > ix then
                r = i
                break
            end
        end
    end
    local side = r and self.nozzleSides[r]
    if side ~= nil and side ~= self.nozzleSide then
        self.nozzleSide = side
        self.nozzleSettled = false
        -- ORCH-060: raised at a row end, the nozzle waits for the turn and then turns with it
        self.nozzleFrom = SprayerController.getToolRotation(self.nozzle.tool)
        self.nozzleTurnDone = 0
        self.nozzleHold = nextRow
        self:debug("Turning nozzle to side %d for row %d of %d", side, r, #rows)
    end
end

--- Turns the nozzle to the end of its swing that sprays to the wanted side. Which end that is, is learned by looking
--- where the spray areas are once it got there; when it is the wrong side, it turns to the other end.
function SprayerController:updateNozzle(dt)
    local nozzle = self.nozzle
    if not nozzle or self.nozzleSide == nil or self.nozzleSettled or nozzle.failed then
        return
    end
    local tool = nozzle.tool
    local target = nozzle.limitFor[self.nozzleSide] or tool.rotMax
    local goal = target
    local progress = self:getTurnProgress()
    if progress ~= nil and self.nozzleFrom ~= nil then
        -- in the turn: as far toward the new side as the turn is done, there at NOZZLE_TURN_SHARE of it
        -- (never back: a recovery turn in the middle of it starts its own course at 0)
        local f = math.max(self.nozzleTurnDone or 0, progress / SprayerController.NOZZLE_TURN_SHARE)
        self.nozzleTurnDone = f
        if f < 1 then
            goal = self.nozzleFrom + (target - self.nozzleFrom) * math.max(0, f)
        end
    elseif self.nozzleHold then
        -- raised at the row end, the turn hasn't started yet
        return
    end
    if ImplementUtil.moveMovingToolToRotation(self.implement, tool, dt, goal) then
        return
    end
    if goal ~= target then
        -- caught up with the turn, not there yet
        return
    end
    local side = self:getNozzleSide()
    if side == nil then
        nozzle.failed = true
        self:info("Turning nozzle: the spray areas don't move to a side, Courseplay stops turning it")
        return
    end
    local other = target == tool.rotMax and tool.rotMin or tool.rotMax
    nozzle.limitFor[side], nozzle.limitFor[-side] = target, other
    self.nozzleSettled = side == self.nozzleSide
end

--- The rotation of a moving tool now, on its rotation axis.
function SprayerController.getToolRotation(tool)
    local rot = {getRotation(tool.node)}
    return rot[tool.rotationAxis]
end

--- How far the turn is done (0 to 1, by distance along the turn course), nil when not turning.
function SprayerController:getTurnProgress()
    local strategy = self.driveStrategy
    if strategy == nil or strategy.isTurning == nil or not strategy:isTurning() then
        return nil
    end
    local turn = strategy.aiTurn
    local turnCourse = turn ~= nil and turn.getCourse ~= nil and turn:getCourse()
    if not turnCourse then
        return 0
    end
    local ix = turnCourse:getCurrentWaypointIx()
    local done, left = turnCourse:getDistanceFromFirstWaypoint(ix), turnCourse:getDistanceToLastWaypoint(ix)
    if done + left <= 0 then
        return 1
    end
    return done / (done + left)
end

function SprayerController:update(dt)
    self:updateNozzle(dt)
end

-------------------------
--- Refill handling
-------------------------

function SprayerController:needsRefilling()
    if self.sprayerSpec.isSlurryTanker and g_currentMission.missionInfo.helperSlurrySource > 1 or 
        self.sprayerSpec.isManureSpreader and g_currentMission.missionInfo.helperManureSource > 1 or 
        self.sprayerSpec.isFertilizerSprayer and g_currentMission.missionInfo.helperBuyFertilizer then 
             
        return false
    end
    ImplementUtil.hasFillLevelChanged(self.refillData.lastFillLevels)
    for implement, data in pairs(self.refillData.lastFillLevels) do 
        for fillUnitIndex, fillLevel in pairs(data) do
            if fillLevel <= 0 then 
                return true
            end
        end
    end
    return false
end

local function processSprayerArea(sprayer, superFunc, ...)
    local rootVehicle = sprayer.rootVehicle
    if rootVehicle.getIsCpActive and rootVehicle:getIsCpActive() then
        local specSpray = sprayer.spec_sprayer
        local sprayerParams = specSpray.workAreaParameters
        --- If the vehicle is standing, them disable the sprayer.
        if rootVehicle:getLastSpeed() < 0.1 then
            sprayerParams.sprayFillLevel = 0
            if sprayer:getFillUnitCapacity(sprayer.spec_sprayer.fillUnitIndex) <= 0 then 
                --- Needs to be set, as otherwise the sprayer will endlessly stop the fieldworker ...
                sprayerParams.sprayFillType = FillType.LIQUIDMANURE
            end
        end
    end
    return superFunc(sprayer, ...)
end
Sprayer.processSprayerArea = Utils.overwrittenFunction(Sprayer.processSprayerArea, processSprayerArea)