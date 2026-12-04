# Drawing (DRAW)
How the CourseCorrect panel draws (CpHudDraw): shapes, text and the course map, in screen units (0 to 1, origin
bottom left). Client only; nothing here changes the game.

## Colors and shapes
- **DRAW-001** The panel's colors are written as they look on screen (sRGB, 0 to 1); overlays and texts get them
  as linear values, each channel to the power 2.2, the alpha kept (1 when missing).
- **DRAW-002** A rectangle with round corners is four quarters of the disc texture and up to three rectangles;
  its radius (screen height units) is held to half its height and, turned into width units, to half its width; a
  radius of 0 draws a plain rectangle. A disc is the whole disc texture, as wide as the radius turned into width
  units.
- **DRAW-003** A line between two points is a pixel overlay turned to the line's direction; a line that isn't
  flat is drawn in pieces of 10 px, each starting exactly on the line and 20 % longer than its share (the last one
  not), so a long turned line neither ends short nor long. A flat line is one piece; a line of length 0 draws
  nothing.
- **DRAW-004** Text is drawn with its color, alignment and boldness, and those are reset afterwards (left, not
  bold, white).
- **DRAW-005** A text too wide for its room is cut short and ends in "...", by whole characters (never half of a
  multi-byte letter like ä), and it stops cutting once 4 bytes or fewer are left; a text that fits stays as it
  is.
- **DRAW-006** A texture that isn't loaded yet (disc, arrows) isn't drawn.

## The course map
- **DRAW-010** The map shows the whole course and the field outline (and the other lanes of a team course) in its
  box, with the same meters per pixel in both directions, at 94 % of the box; north up: a larger world z is lower
  on the screen.
- **DRAW-011** Zoomed in (zoom above 1), the scale is zoom times larger and the map is centered on the given
  point; lines are cut at the box's edge and the start and end markers are drawn only inside the box.
- **DRAW-012** The course is drawn in runs of the same part (COURSE-010; the first waypoint takes the second's
  part), each run starting where the one before ends: headland blue
  (0.24, 0.56, 0.95), row orange (0.96, 0.70, 0.18), turn pink (0.93, 0.32, 0.48), connecting path gray (0.62,
  0.64, 0.68). The part of the course already done (up to the waypoint the driver is at) is drawn at 0.3 alpha;
  the rest at 0.95 for rows and headland, 0.7 for turns and connecting paths, which are also 0.7 times as thick.
- **DRAW-013** Each run is simplified (Douglas-Peucker) to what can be seen: points less than 0.8 px off the line
  between the points kept are dropped; the first and last points always stay.
- **DRAW-014** The field outline is drawn as a closed line in green (0.55, 0.75, 0.45) at 0.6 alpha.
- **DRAW-015** The course's start is a green disc, its end a red disc, each on a larger dark disc.
- **DRAW-016** The vehicle is an arrow (the green arrow texture) at its place, pointing where it heads (screen
  direction, the aspect ratio taken into account); away from the map it stays at the map's edge: its middle is
  held inside the box, a little way from the edge.
- **DRAW-017** Every other vehicle given is an arrow of the tinted texture in its color, a little smaller, held
  at the edge in its "away" color when it is off the map; where each arrow is drawn is kept for clicks
  (`plot.markers`: vehicle, position, size, inside the box or not). Deleted vehicles are left out.
- **DRAW-018** The other lanes of a team course are drawn under the vehicle's own course in their lane color at
  0.5 alpha, 0.8 times as thick, in pieces of 30 px.
- **DRAW-019** An arrow held at the map's edge (DRAW-016, DRAW-017) stays on the map as a whole: its middle is
  at least half the arrow's size from every edge of the box, so no part of it sticks out.

## Lifetime
- **DRAW-040** The overlays (pixel, disc, both arrows) are made the first time they are drawn and deleted when
  the map is unloaded; drawing again afterwards makes them anew.
