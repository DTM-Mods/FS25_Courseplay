"""Drawing (docs/specs/draw.md, DRAW): CpHudDraw.lua as shipped, on the engine stubs that record every overlay and
text drawn (tests/lua/stubs.lua: DRAWN)."""
import math

from harness import check, near, runtime, test

FILES = ["scripts/gui/CpGuiUtil.lua", "scripts/gui/hud/CpHudDraw.lua"]

ENV = "Courseplay = {BASE_DIRECTORY = MOD_DIR}; GuiUtils = {}"


def draw_runtime():
    return runtime(files=FILES, before=ENV)


def overlays(lua, path_end=None):
    out = []
    for d in lua.eval("DRAWN").values():
        if d["kind"] == "overlay" and (path_end is None or d["path"].endswith(path_end)):
            out.append(d)
    return out


@test
def colors_to_linear():
    lua = draw_runtime()
    c = lua.eval("CpHudDraw.linear({0.5, 0.25, 1})")
    check(near(c[1], 0.5 ** 2.2) and near(c[2], 0.25 ** 2.2) and c[3] == 1, "DRAW-001 each channel to the power 2.2")
    check(c[4] == 1, "DRAW-001 the alpha 1 when missing")
    check(lua.eval("CpHudDraw.linear({0.5, 0.5, 0.5, 0.3})")[4] == 0.3, "DRAW-001 the alpha kept")
    check(lua.eval("(function() local t = {0.1, 0.2, 0.3} return CpHudDraw.linear(t) == CpHudDraw.linear(t) end)()"),
          "DRAW-001 converted once per color table")
    lua.execute("clearDrawn(); CpHudDraw.rect(0.1, 0.1, 0.2, 0.2, {0.5, 0.5, 0.5, 0.8})")
    d = overlays(lua)[0]
    check(near(d["color"][1], 0.5 ** 2.2) and near(d["color"][4], 0.8), "DRAW-001 overlays get the linear color")
    lua.execute("clearDrawn(); CpHudDraw.text(0.1, 0.1, 0.01, 'Hi', {0.5, 1, 1, 1})")
    check(near(lua.eval("DRAWN[1].color[1]"), 0.5 ** 2.2), "DRAW-001 texts get the linear color")


@test
def round_rectangles_and_discs():
    lua = draw_runtime()
    lua.execute("clearDrawn(); CpHudDraw.roundRect(0.1, 0.1, 0.3, 0.2, 0.02, {1, 1, 1, 1})")
    parts = overlays(lua)
    circles = [d for d in parts if d["path"].endswith("hudCircle.dds")]
    rects = [d for d in parts if d["path"].endswith("graph_pixel.dds")]
    check(len(circles) == 4 and len(rects) == 3, "DRAW-002 four quarters of the disc and three rectangles")
    rx = 0.02 / (1920 / 1080)
    check(all(near(d["w"], rx) and near(d["h"], 0.02) for d in circles), "DRAW-002 the corners: the radius, in width units")
    lua.execute("clearDrawn(); CpHudDraw.roundRect(0.1, 0.1, 0.3, 0.02, 0.05, {1, 1, 1, 1})")
    circles = overlays(lua, "hudCircle.dds")
    check(all(near(d["h"], 0.01) for d in circles), "DRAW-002 the radius held to half the height")
    check(len(overlays(lua, "graph_pixel.dds")) == 1, "DRAW-002 no side rectangles when the corners fill the height")
    lua.execute("clearDrawn(); CpHudDraw.roundRect(0.1, 0.1, 0.004, 0.3, 0.05, {1, 1, 1, 1})")
    check(all(near(d["w"], 0.002) for d in overlays(lua, "hudCircle.dds")), "DRAW-002 held to half the width")
    lua.execute("clearDrawn(); CpHudDraw.roundRect(0.1, 0.1, 0.3, 0.2, 0, {1, 1, 1, 1})")
    check(len(overlays(lua)) == 1 and overlays(lua)[0]["path"].endswith("graph_pixel.dds"),
          "DRAW-002 a radius of 0: a plain rectangle")
    lua.execute("clearDrawn(); CpHudDraw.disc(0.5, 0.5, 0.01, {1, 1, 1, 1})")
    d = overlays(lua)[0]
    check(near(d["w"], 0.02 / (1920 / 1080)) and near(d["h"], 0.02) and near(d["x"], 0.5 - 0.01 / (1920 / 1080))
          and near(d["y"], 0.49), "DRAW-002 a disc: the whole texture round its center")


@test
def lines_in_pieces():
    lua = draw_runtime()
    lua.execute("clearDrawn(); CpHudDraw.line(0.1, 0.5, 0.5, 0.5, 0.002, {1, 1, 1, 1})")
    check(len(overlays(lua)) == 1 and near(overlays(lua)[0]["w"], 0.4), "DRAW-003 a flat line is one piece")
    lua.execute("clearDrawn(); CpHudDraw.line(0.1, 0.1, 0.1, 0.1, 0.002, {1, 1, 1, 1})")
    check(len(overlays(lua)) == 0, "DRAW-003 a line of length 0 draws nothing")
    lua.execute("clearDrawn(); CpHudDraw.line(0.1, 0.1, 0.2, 0.3, 0.002, {1, 1, 1, 1})")
    pieces = overlays(lua)
    dx, dy = 0.1, 0.2 / (1920 / 1080)
    length = math.sqrt(dx * dx + dy * dy)
    n = math.ceil(length * 1920 / 10)
    check(len(pieces) == n, f"DRAW-003 a turned line in 10 px pieces: {len(pieces)} of {n}")
    step = length / n
    check(all(near(p["w"], step * 1.2) for p in pieces[:-1]) and near(pieces[-1]["w"], step),
          "DRAW-003 each piece 20 % longer than its share, the last one not")
    for i, p in enumerate(pieces):
        check(near(p["x"], 0.1 + 0.1 * i / n) and near(p["y"] + 0.001, 0.1 + 0.2 * i / n),
              "DRAW-003 each piece starts exactly on the line")
    check(near(pieces[0]["rotation"], math.atan2(dy, dx)), "DRAW-003 turned to the line's direction")


@test
def text_and_fit():
    lua = draw_runtime()
    lua.execute("""
        clearDrawn()
        CpHudDraw.text(0.2, 0.3, 0.02, "Start", {1, 1, 1, 1}, RenderText.ALIGN_CENTER, true)
        renderText(0, 0, 0.01, "after")
    """)
    t = lua.eval("DRAWN[1]")
    check(t["bold"] is True and t["align"] == 1 and t["text"] == "Start", "DRAW-004 drawn bold, centered")
    a = lua.eval("DRAWN[2]")
    check(a["bold"] is False and a["align"] == 0 and list(a["color"].values()) == [1, 1, 1, 1],
          "DRAW-004 reset afterwards: left, not bold, white")
    check(lua.eval("CpHudDraw.fit('Field 7', 0.02, 1)") == "Field 7", "DRAW-005 a text that fits stays")
    cut = lua.eval("CpHudDraw.fit('A long vehicle name here', 0.02, 0.06)")
    check(cut.endswith("...") and lua.eval(f"CpHudDraw.textWidth(0.02, '{cut}')") <= 0.06,
          f"DRAW-005 cut short to fit, ending in '...': {cut}")
    umlaut = lua.eval("CpHudDraw.fit('Mähdrescher Größe', 0.02, 0.05)")
    umlaut.encode("utf-8")  # (lupa decodes it: a half letter would raise here)
    check(umlaut.endswith("..."), f"DRAW-005 whole characters only: {umlaut}")
    raw = lua.eval("CpHudDraw.fit('ääääääääää', 0.02, 0.0001)")
    check(raw == "ää...", f"DRAW-005 stops cutting at 4 bytes or fewer: {raw}")


@test
def textures_not_ready():
    lua = draw_runtime()
    lua.execute("""
        clearDrawn(); CpHudDraw.disc(0.5, 0.5, 0.01, {1, 1, 1, 1})
        local id = DRAWN[1].id
        OVERLAY_READY[id] = false
        clearDrawn(); CpHudDraw.disc(0.5, 0.5, 0.01, {1, 1, 1, 1}); CpHudDraw.roundRect(0.1, 0.1, 0.3, 0.2, 0.02, {1, 1, 1, 1})
    """)
    check(len(overlays(lua, "hudCircle.dds")) == 0, "DRAW-006 a disc texture not loaded yet isn't drawn")
    check(len(overlays(lua, "graph_pixel.dds")) == 3, "DRAW-006 (the rectangles are)")
    lua.execute("""
        clearDrawn(); CpHudDraw.arrow(0.5, 0.5, 0.03, 0); OVERLAY_READY[DRAWN[1].id] = false
        clearDrawn(); CpHudDraw.arrow(0.5, 0.5, 0.03, 0)
    """)
    check(len(overlays(lua)) == 0, "DRAW-006 nor an arrow")


@test
def textures_deleted_on_unload():
    lua = draw_runtime()
    lua.execute("""
        clearCalls()
        CpHudDraw.rect(0, 0, 0.1, 0.1, {1, 1, 1, 1}); CpHudDraw.disc(0.5, 0.5, 0.01, {1, 1, 1, 1})
        CpHudDraw.arrow(0.5, 0.5, 0.03, 0); CpHudDraw.arrow(0.5, 0.5, 0.03, 0, {1, 0, 0, 1})
        CpHudDraw.rect(0, 0, 0.1, 0.1, {1, 1, 1, 1})
        made = #callsNamed("createImageOverlay")
        CpHudDraw.delete()
        deleted = #callsNamed("delete")
        CpHudDraw.rect(0, 0, 0.1, 0.1, {1, 1, 1, 1})
        again = #callsNamed("createImageOverlay")
    """)
    check(lua.eval("made") == 4, "DRAW-040 four overlays, each made the first time it is drawn")
    check(lua.eval("deleted") == 4, "DRAW-040 all four deleted when the map is unloaded")
    check(lua.eval("again") == 5, "DRAW-040 drawing again afterwards makes them anew")


PLOT = """
function course(o)
    -- a 100 x 50 m field (x 0..100, z 0..50) with a headland, two rows and a turn between them
    local wps = {{x = 2, z = 2, t = "H"}, {x = 98, z = 2, t = "H"}, {x = 98, z = 48, t = "H"}, {x = 2, z = 48, t = "H"},
                 {x = 10, z = 10, t = "C"}, {x = 50, z = 10, t = "R"}, {x = 90, z = 10, t = "R"},
                 {x = 90, z = 20, t = "T"}, {x = 50, z = 20, t = "R"}, {x = 10, z = 20, t = "R"}}
    return {waypoints = wps, outline = {{x = 0, z = 0}, {x = 100, z = 0}, {x = 100, z = 50}, {x = 0, z = 50}},
            lanes = o and o.lanes}
end
box = {x = 0.1, y = 0.1, w = 0.3, h = 0.3}
function plot(c, zoom, center) return CpHudDraw.makePlot(c, box.x, box.y, box.w, box.h, zoom, center) end
"""


@test
def map_scale_and_north_up():
    lua = draw_runtime()
    lua.execute(PLOT)
    lua.execute("p = plot(course()); x1, y1 = p.toScreen(0, 0); x2, y2 = p.toScreen(100, 50)")
    x1, y1, x2, y2 = (lua.eval(v) for v in ["x1", "y1", "x2", "y2"])
    width_px = (x2 - x1) * 1920
    check(near(width_px, 0.3 * 1920 * 0.94, 1e-6), "DRAW-010 the course fills 94 % of the box (the longer side)")
    check(near((y1 - y2) * 1080 / 50, width_px / 100, 1e-6), "DRAW-010 the same meters per pixel both ways")
    check(y2 < y1, "DRAW-010 north up: a larger z is lower on the screen")
    check(near((x1 + x2) / 2, 0.25) and near((y1 + y2) / 2, 0.25), "DRAW-010 centered in the box")
    lua.execute("p = plot(course(), 4, {x = 90, z = 10}); cx, cy = p.toScreen(90, 10); ax, ay = p.toScreen(91, 10)")
    check(near(lua.eval("cx"), 0.25) and near(lua.eval("cy"), 0.25), "DRAW-011 zoomed in: centered on the point")
    check(near((lua.eval("ax") - lua.eval("cx")) * 1920, 4 * width_px / 100, 1e-6), "DRAW-011 zoom times the scale")


@test
def runs_and_colors():
    lua = draw_runtime()
    lua.execute(PLOT)
    lua.execute("p = plot(course())")
    runs = [(r["t"], len(r["pts"])) for r in lua.eval("p.runs").values()]
    check([r[0] for r in runs] == ["H", "C", "R", "T", "R"], f"DRAW-012 runs of the same part: {runs}")
    check(lua.eval("p.runs[2].pts[1].x == p.runs[1].pts[#p.runs[1].pts].x"), "DRAW-012 each run starts where the last ends")
    lua.execute("c = course(); c.waypoints[1].t = 'X'; p2 = plot(c)")
    check(lua.eval("p2.runs[1].t") == "H", "DRAW-012 the first waypoint takes the second's part")
    colors = lua.eval("CpHudDraw.COLORS")
    check(list(colors["H"].values()) == [0.24, 0.56, 0.95] and list(colors["R"].values()) == [0.96, 0.70, 0.18]
          and list(colors["T"].values()) == [0.93, 0.32, 0.48] and list(colors["C"].values()) == [0.62, 0.64, 0.68],
          "DRAW-012 headland blue, row orange, turn pink, connecting gray")
    lua.execute("clearDrawn(); CpHudDraw.drawPlot(p, 7, nil, 0.002)")
    lines = [d for d in overlays(lua, "graph_pixel.dds")]
    row_done = [d for d in lines if near(d["color"][1], 0.96 ** 2.2) and near(d["color"][4], 0.3)]
    row_todo = [d for d in lines if near(d["color"][1], 0.96 ** 2.2) and near(d["color"][4], 0.95)]
    turn = [d for d in lines if near(d["color"][1], 0.93 ** 2.2)]
    check(row_done and row_todo, "DRAW-012 done rows at 0.3, the rest at 0.95")
    check(turn and all(near(d["color"][4], 0.7) and near(d["h"], 0.0014) for d in turn),
          "DRAW-012 a turn to do at 0.7, 0.7 times as thick")
    check(all(near(d["h"], 0.002) for d in row_todo), "DRAW-012 rows at full thickness")
    outline = [d for d in lines if near(d["color"][1], 0.55 ** 2.2) and near(d["color"][2], 0.75 ** 2.2)]
    check(len(outline) >= 4 and all(near(d["color"][4], 0.6) for d in outline),
          "DRAW-014 the outline is drawn, green at 0.6, all four sides")


@test
def runs_simplified():
    lua = draw_runtime()
    lua.execute(PLOT)
    lua.execute("""
        wps = {}
        for i = 0, 100 do table.insert(wps, {x = i, z = 10 + (i % 2) * 0.01, t = "R"}) end
        table.insert(wps, {x = 100, z = 40, t = "R"})
        p = CpHudDraw.makePlot({waypoints = wps}, 0.1, 0.1, 0.3, 0.3)
    """)
    pts = lua.eval("p.runs[1].pts")
    check(len(pts) == 3, f"DRAW-013 points less than 0.8 px off the line are dropped: {len(pts)} kept")
    check(lua.eval("p.runs[1].pts[1].ix") == 1 and lua.eval("p.runs[1].pts[#p.runs[1].pts].ix") == 102,
          "DRAW-013 the first and last points stay")


@test
def start_end_and_clipping():
    lua = draw_runtime()
    lua.execute(PLOT)
    lua.execute("p = plot(course()); clearDrawn(); CpHudDraw.drawPlot(p, 0, nil, 0.002)")
    discs = overlays(lua, "hudCircle.dds")
    green = [d for d in discs if near(d["color"][2], 0.85 ** 2.2)]
    red = [d for d in discs if near(d["color"][1], 0.93 ** 2.2) and near(d["color"][2], 0.36 ** 2.2)]
    dark = [d for d in discs if near(d["color"][1], 0.08 ** 2.2)]
    check(len(green) == 1 and len(red) == 1 and len(dark) == 2, "DRAW-015 a green start and red end, on dark discs")
    check(dark[0]["h"] > green[0]["h"], "DRAW-015 the dark disc is larger")
    lua.execute("p = plot(course(), 8, {x = 90, z = 10}); clearDrawn(); CpHudDraw.drawPlot(p, 0, nil, 0.002)")
    lines = overlays(lua, "graph_pixel.dds")
    inside = all(0.1 - 1e-6 <= d["x"] <= 0.4 + 1e-6 and 0.1 - 0.002 <= d["y"] <= 0.4 + 1e-6 for d in lines)
    check(lines and inside, "DRAW-011 zoomed in, lines are cut at the box's edge")
    check(len(overlays(lua, "hudCircle.dds")) == 0, "DRAW-011 the start and end, outside the box, aren't drawn")


@test
def vehicle_and_others():
    lua = draw_runtime()
    lua.execute(PLOT)
    lua.execute("""
        me = {rootNode = newNode(90, 10, 1, 0)}       -- heading east (+x)
        far = {rootNode = newNode(5000, 10, 0, 1), name = "far"}
        near_ = {rootNode = newNode(50, 20, 0, -1), name = "near"}
        gone = {rootNode = newNode(50, 20, 0, 1), isDeleted = true}
        p = plot(course())
        clearDrawn()
        CpHudDraw.drawPlot(p, 0, me, 0.002, {{vehicle = near_, color = {0, 0, 1, 1}, awayColor = {0, 0, 1, 0.5}},
                                             {vehicle = far, color = {1, 0, 0, 1}, awayColor = {1, 0, 0, 0.5}},
                                             {vehicle = gone, color = {0, 1, 0, 1}}})
        sx, sy = p.toScreen(90, 10)
    """)
    own = overlays(lua, "hudArrow.dds")
    check(len(own) == 1, "DRAW-016 the vehicle is the green arrow")
    a = own[0]
    check(near(a["x"] + a["w"] / 2, lua.eval("sx")) and near(a["y"] + a["h"] / 2, lua.eval("sy")), "DRAW-016 at its place")
    check(near(a["rotation"], 0 - math.pi / 2), "DRAW-016 pointing east (the texture points up)")
    tinted = overlays(lua, "hudArrowTint.dds")
    check(len(tinted) == 2, "DRAW-017 the others as tinted arrows, deleted ones left out")
    check(tinted[0]["h"] < a["h"], "DRAW-017 a little smaller")
    check(near(tinted[0]["color"][3], 1) and near(tinted[0]["color"][4], 1), "DRAW-017 in its color on the map")
    check(near(tinted[1]["color"][1], 1) and near(tinted[1]["color"][4], 0.5), "DRAW-017 off the map in its away color")
    middle = tinted[1]["x"] + tinted[1]["w"] / 2
    check(0.39 < middle < 0.4, f"DRAW-017 held at the box's edge, its middle inside: {middle}")
    markers = lua.eval("p.markers")
    check(len(markers) == 2 and markers[1]["vehicle"]["name"] == "near" and markers[1]["inside"] is True
          and markers[2]["inside"] is False, "DRAW-017 where each arrow is, kept for clicks")
    lua.execute("NODES[me.rootNode].x = -3000; clearDrawn(); CpHudDraw.drawPlot(p, 0, me, 0.002)")
    a = overlays(lua, "hudArrow.dds")[0]
    middle = a["x"] + a["w"] / 2
    check(0.1 < middle < 0.12, f"DRAW-016 away from the map it stays at the edge, its middle inside: {middle}")

    def on_the_map(arrow):
        return (arrow["x"] >= 0.1 - 1e-9 and arrow["x"] + arrow["w"] <= 0.4 + 1e-9
                and arrow["y"] >= 0.1 - 1e-9 and arrow["y"] + arrow["h"] <= 0.4 + 1e-9)
    check(on_the_map(a), f"DRAW-019 the vehicle's arrow at the edge is on the map as a whole: {a}")
    for x, z in [(5000, 10), (-3000, 10), (50, 5000), (50, -3000), (5000, 5000), (-3000, -3000)]:
        lua.execute(f"NODES[me.rootNode].x = {x}; NODES[me.rootNode].z = {z}; NODES[far.rootNode].x = {x};"
                    f"NODES[far.rootNode].z = {z}; clearDrawn(); CpHudDraw.drawPlot(p, 0, me, 0.002, {{{{vehicle = far,"
                    "color = {1, 0, 0, 1}, awayColor = {1, 0, 0, 0.5}}})")
        own, other = overlays(lua, "hudArrow.dds")[0], overlays(lua, "hudArrowTint.dds")[0]
        check(on_the_map(own) and on_the_map(other),
              f"DRAW-019 off the map at ({x}, {z}) both arrows stay on the map as a whole: {own} {other}")


@test
def other_lanes_underneath():
    lua = draw_runtime()
    lua.execute(PLOT)
    lua.execute("""
        lane = {color = {0.36, 0.82, 0.76, 1}, waypoints = {{x = 10, z = 30}, {x = 90, z = 40}}}
        p = plot(course({lanes = {lane}}))
        clearDrawn(); CpHudDraw.drawPlot(p, 0, nil, 0.002)
    """)
    lines = overlays(lua, "graph_pixel.dds")
    lane = [i for i, d in enumerate(lines) if near(d["color"][1], 0.36 ** 2.2)]
    course = [i for i, d in enumerate(lines) if near(d["color"][1], 0.96 ** 2.2)]
    check(lane and course and max(lane) < min(course), "DRAW-018 the other lanes are drawn under the course")
    d = lines[lane[0]]
    check(near(d["color"][4], 0.5) and near(d["h"], 0.0016), "DRAW-018 at 0.5 alpha, 0.8 times as thick")
    sx = lua.eval("p.toScreen(90, 40) - p.toScreen(10, 30)")
    length = math.hypot(sx, (lua.eval("select(2, p.toScreen(90, 40))") - lua.eval("select(2, p.toScreen(10, 30))")) / (1920 / 1080))
    check(len(lane) == math.ceil(length * 1920 / 30), "DRAW-018 in pieces of 30 px")
