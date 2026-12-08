"""Return to starting point (docs/specs/return.md, RET). Runs AIDriveStrategyFieldWorkCourse.splitReturnPath and
onPathfindingDoneToReturnToStart as shipped (taken unchanged from the shipped file) and CpMathUtil.pointsToGameInPlace,
on pathfinder paths in pathfinder coordinates (x/y, as the pathfinder returns them), with a Course stand-in that
records the waypoints it was given."""
import math
import re

from harness import check, function_source, read, runtime, test

REL = "scripts/ai/strategies/AIDriveStrategyFieldWorkCourse.lua"

ENV = """
AIDriveStrategyFieldWorkCourse = {}
Gear = {Forward = 1, Backward = 2}
CpMathUtil = {}
g_currentMission = {time = 0}
COURSES = {}
function Course(vehicle, waypoints, temporary)
    local c = {waypoints = waypoints, temporary = temporary}
    table.insert(COURSES, c)
    return c
end
--- a pathfinder path in pathfinder coordinates: {x, y, reverse} triples
function path(points)
    local p = {}
    for i, pt in ipairs(points) do
        p[i] = {x = pt[1], y = pt[2], gear = pt[3] and Gear.Backward or Gear.Forward}
    end
    return p
end
--- a strategy stand-in, Restart course at the end on or off
function strategy(restart)
    local s = setmetatable({}, {__index = AIDriveStrategyFieldWorkCourse})
    for k, v in pairs({states = {RETURNING_TO_START = 'RETURNING_TO_START'}, vehicle = {}, fieldWorkCourse = {},
               settings = {restartCourseAtEnd = {getValue = function() return restart end}},
               waitingForPrepare = {set = function() end}}) do s[k] = v end
    function s:debug() end
    function s:startCourse(course, ix) self.started = course end
    function s:startAlignmentTurn(fwc, ix, course) self.started = course end
    s.vehicle.stopCurrentAIJob = function() s.stopped = true end
    return s
end
AIMessageSuccessFinishedJob = {new = function() return {} end}
"""

# (points (x, y, reverse) in pathfinder coordinates, what it is)
PATHS = [
    ([(0, 0, False), (10, 0, False), (20, 0, False)], "short pieces only"),
    ([(0, 0, False), (5, 0, False), (175, 0, False), (180, 3, False)], "one 170 m piece across the field"),
    ([(0, 0, False), (0, 50, False), (0, 150, False), (100, 250, False)], "exactly 50 m, 100 m, a diagonal 141 m"),
    ([(0, 0, False), (0, -120, True), (3, -125, True), (3, -10, False)], "120 m in reverse, then 115 m forward"),
]


def start_runtime():
    lua = runtime(fakes=False, before=ENV)
    g = lua.globals()
    g.__load_chunk(function_source("scripts/util/CpMathUtil.lua", "CpMathUtil.pointsToGameInPlace"), "@CpMathUtil.lua")
    const = re.search(r"^AIDriveStrategyFieldWorkCourse\.maxReturnSegmentLength = .*$", read(REL), re.M)
    check(const is not None, "RET-001 the longest piece is a named value of AIDriveStrategyFieldWorkCourse")
    g.__load_chunk(const.group(0), "@" + REL)
    for name in ["AIDriveStrategyFieldWorkCourse.splitReturnPath",
                 "AIDriveStrategyFieldWorkCourse:onPathfindingDoneToReturnToStart"]:
        g.__load_chunk(function_source(REL, name), "@" + REL)
    return lua


def lua_path(points):
    return "path({" + ",".join(f"{{{x},{y},{str(r).lower()}}}" for x, y, r in points) + "})"


def drive_back(lua, points, restart):
    """The waypoints of the course the helper drives back on: [(x, z, reverse)]"""
    lua.execute(f"COURSES = {{}}; S = strategy({str(restart).lower()}); "
                f"S:onPathfindingDoneToReturnToStart({lua_path(points)})")
    check(lua.eval("S.started ~= nil and S.started == COURSES[1] and not S.stopped"),
          "RET-004 the drive back starts on the course made from the path")
    wps = lua.eval("COURSES[1].waypoints")
    return [(wps[i].x, wps[i].z, wps[i].gear == 2) for i in range(1, len(wps) + 1)]


def on_line(p, a, b):
    """p lies on the straight line between a and b"""
    cross = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    dot = (p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])
    return abs(cross) < 1e-6 and -1e-6 <= dot <= (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + 1e-6


@test
def the_longest_piece_is_50_m():
    lua = start_runtime()
    check(lua.eval("AIDriveStrategyFieldWorkCourse.maxReturnSegmentLength") == 50, "RET-001 the longest piece is 50 m")


@test
def no_piece_of_the_drive_back_is_longer_than_50_m():
    lua = start_runtime()
    for restart in [False, True]:
        for points, what in PATHS:
            wps = drive_back(lua, points, restart)
            longest = max(math.dist(a[:2], b[:2]) for a, b in zip(wps, wps[1:]))
            check(longest <= 50 + 1e-6, f"RET-001 RET-004 {what} (restart {restart}): longest piece {longest:.1f} m")
            # as few pieces as that takes: every original piece of d meters becomes ceil(d / 50)
            expected = 1 + sum(math.ceil(math.dist(a[:2], b[:2]) / 50 - 1e-9) for a, b in zip(points, points[1:]))
            check(len(wps) == expected, f"RET-001 {what}: {len(wps)} waypoints, {expected} expected")


@test
def the_path_keeps_its_shape_and_gears():
    lua = start_runtime()
    for points, what in PATHS:
        wps = drive_back(lua, points, False)
        game = [(x, -y, r) for x, y, r in points]
        # every point of the path stays, in its order
        idx = []
        for p in game:
            found = [i for i, w in enumerate(wps) if abs(w[0] - p[0]) < 1e-6 and abs(w[1] - p[1]) < 1e-6 and i > (idx[-1] if idx else -1)]
            check(found, f"RET-002 {what}: path point {p[:2]} stays")
            idx.append(found[0])
        check(idx[0] == 0 and idx[-1] == len(wps) - 1, f"RET-002 {what}: the drive starts and ends on the path's ends")
        for k, (a, b) in enumerate(zip(game, game[1:])):
            added = wps[idx[k] + 1:idx[k + 1]]
            if math.dist(a[:2], b[:2]) <= 50:
                check(not added, f"RET-002 {what}: a piece of 50 m or less gets no points")
            for w in added:
                check(on_line(w, a, b), f"RET-002 {what}: added point {w[:2]} lies between {a[:2]} and {b[:2]}")
                check(w[2] == b[2], f"RET-003 {what}: added point {w[:2]} drives in the gear of its piece's end")


@test
def no_path_still_stops_the_job():
    lua = start_runtime()
    lua.execute("COURSES = {}; S = strategy(false); S:onPathfindingDoneToReturnToStart(nil)")
    check(lua.eval("S.stopped == true and #COURSES == 0"), "RET-004 without a path the job stops, as before")


@test
def only_the_drive_back_is_split():
    text = read(REL)
    check(text.count("splitReturnPath(") == 2, "RET-004 splitReturnPath is defined once and called once")
    body = function_source(REL, "AIDriveStrategyFieldWorkCourse:onPathfindingDoneToReturnToStart")
    check("splitReturnPath(CpMathUtil.pointsToGameInPlace(path))" in body,
          "RET-004 the return path is split before its course is made")
