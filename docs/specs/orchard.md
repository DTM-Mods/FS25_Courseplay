# Orchard courses (ORCH)
Courseplay makes vine courses for orchard rows: the base game's grape and olive vineyards and the plantations of the
Beans & Alpacas Pack (coffee, bananas), which keep their rows in a different place. DTM brought upstream Courseplay's
orchard fix (upstream commits 47bed10c, d515a5b9 and b71e420e, November 2026) into CourseCorrect in 8.1.0.3-cc.12;
before it, a plantation stopped the field detection with a Lua error (`VineScanner.lua:64: attempt to index nil
with 'vineSegments'`) and no vine course could be made.

## Finding the rows
- **ORCH-001** The rows of a vineyard come from its vine data (`spec_vine`: its segments and its row width), as
  before. A plantation without vine data gives its rows through its fence: every fence segment with plant nodes
  (`vineNodes`) and a start and an end position is a row, and the row spacing is `getOrchardRowSpacing()`.
- **ORCH-002** Parallel rows of one crop at the same spacing give one line each (five coffee rows 3.5 m apart give
  five lines; five grape rows 3 m apart give five). A shorter row keeps its own ends, and plant nodes turned against
  their row don't change the lines.
- **ORCH-003** Rows are cut at the edge of the selected field or custom field, so a long row gives only its part
  inside the selection. The selection's points are not changed by the scan, also when the same custom field is
  scanned twice.
- **ORCH-004** Rows of another crop are not joined to the block, even at the same spacing and direction.
- **ORCH-005** A scan that finds nothing, or fails, leaves no lines from the field scanned before.
- **ORCH-006** A plantation that doesn't tell its row spacing (no `getOrchardRowSpacing()`, or not a number above 0)
  is still scanned (CourseCorrect, 8.1.0.3-cc.13): each row's spacing is the distance to its nearest parallel row
  that runs beside it, at least 0.5 m away, and the plantation's spacing is the middle value of them. Its rows then
  give lines as in ORCH-002 (42 coffee rows 262.5 m long and 3.5 m apart give 42 lines at 3.5 m).
- **ORCH-007** When none of a plantation's fence segments lists plant nodes, its fence segments are its rows, if the
  plantation has plant nodes in the game's vine system or tells its row spacing. A fence that lists plant nodes for
  some segments gives only those segments as rows, as in ORCH-001.

- **ORCH-008** A row that the edge of the selection cuts into pieces (a notch in the field's outline) is still one
  line, from the start of its first piece to the end of its last, and so is a driving lane between rows
  (CourseCorrect, 8.1.0.3-cc.14). Only the row's ends are cut at the selection.
  On field 38 of the user's save the field outline cut 42 coffee rows into 44 pieces and the scan failed with
  `CP_error_plantation_layout`.

## Errors instead of a Lua error
- **ORCH-010** A placeable in the game's vine system that gives no usable rows (no vine data and no fence rows) no
  longer stops the scan with a Lua error: the scan fails with the error text `CP_error_plantation_unsupported`
  ("This plantation does not provide supported row data.").
- **ORCH-011** Every row of the crop inside the selection is used as it is (CourseCorrect, 8.1.0.3-cc.14; the user:
  "it's all coffee, make it do coffee stuff"). A gap in a row is driven through (the row is one line from its first
  plant to its last), and rows that are not exactly one row spacing apart keep their real places. Neither is an
  error any more; the log line of ORCH-014 tells about them. (Upstream fails both with `CP_error_plantation_layout`;
  that text stays in the language files but CourseCorrect no longer shows it.)
- **ORCH-012** When there is no lane to drive between the rows (driving between them, with neighboring rows that
  don't overlap), the course generator gets no field border and the error is `CP_error_plantation_no_rows` ("There
  is no usable driving lane between these rows.").
- **ORCH-013** The three error texts are in every language file of the mod (German in `translation_de.xml`, English
  in the others) and in `config/MasterTranslations.xml` (see PKG-012, PKG-014). Upstream lost them in its next
  translation update; CourseCorrect keeps them.

- **ORCH-014** Every scan that meets orchard rows or plant nodes writes one info line to the game log, starting
  with `VineScanner:`: rows found or not, the number of lines, the spacing, the error text's name or `none`, and for
  each orchard placeable its type, where its rows came from (vine data, fence rows, the spacing method or the
  measured spacing, or why it has none), its spacing and how many of its rows lie in the selection. A gap
  driven through or rows not one spacing apart (ORCH-011) are listed after `notes:`, with the row and the size of the
  gap or the distance between the rows. A scan of a field
  without any orchard writes nothing.

## The field work job
- **ORCH-020** When the scan fails with an error, the field detection finishes as failed with that error's text,
  the field is not drawn, and the course can't be generated. Generating anyway gives no course, neither a normal
  one nor a vine course.
- **ORCH-021** Generating scans the field again for this vehicle, so whether a vine course is made doesn't depend on
  another vehicle's preview. Without orchard rows a normal course is made; with rows, a vine course.
- **ORCH-022** The rows of a vine course keep the ends the scan measured: they are not made longer and not cut again
  at the field edge or a headland. Driving between rows of different lengths, the lane covers only the part where
  both neighbors are.

- **ORCH-023** A vine course generator setting changed in multiplayer (Position of the course, Tools per course,
  rows to skip, ...) reaches the server: the server looks the setting up among the vine settings too (upstream
  looked only among the normal ones and the server logged `VehicleSettingsEvent.lua:139: attempt to index nil with
  'readStream'`). A setting the server doesn't know is logged as an error, not a Lua error. (CourseCorrect,
  8.1.0.3-cc.15)

- **ORCH-024** "Position of the course" has a fourth choice, "Middle of the row (between two rows)" (value 2,
  German "Zwischen den Reihen (Mitte der Gasse)"), for a tool that drives between the rows, like the Kuhn AFS 600
  (ORCH-055): the course runs down the middle of each lane between two neighboring rows, the same lanes as the
  left and right choices, and "On the vine" stays the default. A saved choice keeps its value. (CourseCorrect,
  8.1.0.3-cc.18; the MB-trac had "On the vine" and drove on the coffee rows.)

- **ORCH-025** The vine course settings have "Start on row" (0 to 5, default 1; German "Mit Reihe beginnen"): the
  course starts on that driving row, counted from the edge where the course starts, and the rows before it are left
  out; the rows to skip count from there. A number above the rows there are starts on the last row. 0, with the
  course between the rows, adds a driving row half a row spacing outside the first plant row, along that row's whole
  length, and starts there; the field border includes it. With the AFS 600 spraying the two rows toward the next
  driving row (ORCH-055), start 0 and one row to skip spray every plant row: rows 1 and 2 from outside, then 3 and 4,
  and so on; on the last driving row it sprays away from the row before, which covers the last plant row.
  (CourseCorrect, 8.1.0.3-cc.18; start 0 in cc.19)

## Vine turns
- **ORCH-030** A vine turn plans its curve to end before the front of the machine reaches the plants, by the front
  marker distance plus the steering's lookahead distance, so the machine drives straight into the next row.
- **ORCH-031** A vine turn goes back to field work (lowers and works) only when the steering node has reached the
  start of the next row, is within 0.25 m of the row's line, and so is the front of the machine (front marker
  distance ahead), and the machine points within 5 degrees of the row's direction. Other turns go back to field work
  as before, as soon as everything is lowered.
- **ORCH-032** When a vine turn's course ends and the machine is not lined up with the next row like that, the turn
  ends as any other turn and the row's own steering lines the machine up (CourseCorrect, 8.1.0.3-cc.15; upstream
  stops the helper with "left the course", which stopped the user's MB-trac after its first row on field 38). The
  log gets one info line: `Vine turn ended <m> m beside the row (front <m> m), <m> m into it, direction ...`.
- **ORCH-033** A row's first waypoint is marked as a row start only and its last as a row end only, also for a row
  that was turned around.
- **ORCH-034** "When lifted: keep running" works in vine turns as in every other turn (KEEP-010).

## Tools
- **ORCH-050** A sprayer counts as a field tool when Courseplay can work out its width itself, from its work areas
  or its AI markers, also when the game doesn't offer it for field work, so field work and vine courses are
  offered for it. The AI markers are read only when the sprayer has the game's AI part (`getAIMarkers`); a sprayer
  without it is judged by its work areas and causes no Lua error. (CourseCorrect, 8.1.0.3-cc.16; the Kuhn AFS 600
  orchard sprayer of the Beans & Alpacas Pack left the MB-trac only "Silo work".)
- **ORCH-051** For each tractor and sprayer the log gets one info line: `Sprayer <name>: game offers field work
  <true/false>, game AI part <true/false>, AI markers <true/false>, work areas <true/false> -> Courseplay field work
  <true/false>`, only once even though the check runs every frame.
- **ORCH-053** A sprayer the game left out of the field worker's AI implements (the AFS 600: the game offers no field
  work for it) gets no start or end of line from the game, so it stayed raised and off. Courseplay's sprayer
  controller then starts and ends its lines itself when the implements are lowered and raised (the same call the
  cutter controller makes), which unfolds, lowers and turns it on and back. A sprayer that is one of the game's AI
  implements is left to the game, as before. The log gets one info line per run: `<sprayer>: Sprayer is not one of
  the game's AI implements: Courseplay lowers and turns it on itself`. (CourseCorrect, 8.1.0.3-cc.17)
- **ORCH-054** The start of a line lowers a tool only when its own AI setting asks for it (`<ai><needsLowering>`);
  the AFS 600 says no, like the base game's vineyard sprayer: it sprays raised. Courseplay leaves the hitch of such a
  sprayer alone, so it stays up while it sprays (cc.18 lowered it, and the AFS 600 dragged on the ground; taken out
  in cc.20). A sprayer whose AI setting asks for lowering is lowered by the start of the line, as before.
  (CourseCorrect, 8.1.0.3-cc.20)

- **ORCH-055** A sprayer whose spray turns to one side (the AFS 600: its nozzle turns while the player holds the left
  mouse button, and it then sprays the two rows on that side) is turned by Courseplay on a vine course: at the end of
  each row it turns toward the row of the course after the next one (where the rows not sprayed yet are), or on the
  last row away from the row before, and it keeps that side while the row is driven. So it points at the same side of the field the whole time and
  changes between left and right every time the direction of travel changes. The nozzle is the one moving tool that
  rotates between two limits and has the spray areas below it; which limit sprays to which side Courseplay learns by
  looking where the spray areas are when the nozzle got there, and it turns to the other limit when that is the wrong
  side. A sprayer with no such tool, or more than one, or whose spray areas don't move to a side, is not turned; the
  log tells which with one line. Other courses don't turn it. (CourseCorrect, 8.1.0.3-cc.18; toward the next row since
  cc.19, away from it before)

- **ORCH-061** After a turn the nozzle stays on the new row's side. The course stands on the last waypoint of the row
  before for the whole turn, and the row start comes twice (as the sprayer reaches the row, and again when the driver
  goes back to work, before the course moves on): both times, as at the row end, the side is the one of the next row.
  Only a row start inside a row (back to work in the middle of it) uses that row. Nothing is remembered between the
  row end and the row start, so a second row start can't undo the first (cc.24 and the first cc.25 fix turned it back
  to the row just sprayed). (CourseCorrect, 8.1.0.3-cc.25)
- **ORCH-062** The nozzle never points at a vine line already sprayed. Taking the rows in the order they are driven,
  each row sprays toward the line on its side that no row before has sprayed; when both lines are still to do, toward
  the next row (so rows driven in order keep ORCH-055's sides). With rows skipped and driven back (1 3 5 6 4 2) every
  line is sprayed once. (CourseCorrect, 8.1.0.3-cc.25)
- **ORCH-060** The nozzle turns slowly with the turn: raised at the row end it waits for the turn to start, then
  turns as far toward the new side as the turn is done (by distance along the turn course), and reaches the new side
  at 90 % of the turn, so it comes into place as the tractor pulls up to the next row. It never turns back during the
  turn (a recovery turn starts its own course at 0). When it is not in a turn (the first row, or lowered again in the
  middle of a row) it turns straight to its side. (CourseCorrect, 8.1.0.3-cc.25)
- **ORCH-058** The thick mist of a mist-cannon sprayer (the AFS 600) needs two materials of the game's sprayer
  material holder (`data/effects/sprayer/sprayerMeshes_materialHolder.i3d`: liquid fertilizer `sprayerCannonSolid` and
  `sprayerCannonBillboard`). A map loads that holder itself; a map with its own copy that leaves them out (NF Marsch,
  whose copy adds liquid lime) has no mist, only the thin particles. The AFS 600's mist plates are fixed to liquid
  fertilizer and look their material up once, when the sprayer loads. So CourseCorrect checks for them when the game
  loads the mods' material holders (after the map's, before any vehicle; the first update is only a fallback) and,
  when one is missing, loads the game's own holder and logs it (`Sprayer mist: this map has no ... material`);
  every material the map or a mod had set before is put back, so only the missing ones are added. On a map that has
  them nothing is loaded. A dedicated server, which draws nothing, is left alone. (CourseCorrect, 8.1.0.3-cc.21)

## In the game
- **ORCH-040** On a coffee or banana plantation of the Beans & Alpacas Pack the field detection finds the rows, the
  generated course runs along them, and a coffee harvester drives from one row into the next without turning
  around. [manual]
- **ORCH-052** With the Kuhn AFS 600 on the MB-trac in a coffee plantation, Courseplay offers field work, makes a
  vine course, and the sprayer sprays fungicide along the rows. [manual]
