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

## In the game
- **ORCH-040** On a coffee or banana plantation of the Beans & Alpacas Pack the field detection finds the rows, the
  generated course runs along them, and a coffee harvester drives from one row into the next without turning
  around. [manual]
</content>
</invoke>
<invoke name="Bash">
<parameter name="command">cd "/c/Users/groov/OneDrive/Documents/My Games/FarmingSimulator2025/MOD PROJECTS/FS25_Courseplay"; python -I - <<'EOF'
import pathlib
p=pathlib.Path('docs/specs/README.md'); t=p.read_bytes().decode('utf-8'); nl='\r\n' if '\r\n' in t else '\n'
old='| [return.md](return.md) | Return to starting point: the drive back in pieces of at most 50 m | `RET-` |'
assert old in t
t=t.replace(old, old+nl+'| [orchard.md](orchard.md) | Orchard courses: vineyard and plantation rows, scan errors, vine turns (upstream\'s orchard fix) | `ORCH-` |')
t=t.replace("the drive back to the starting\npoint and the build itself)", "the drive back to the starting\npoint, upstream's orchard fix and the build itself)").replace("the drive back to the starting\r\npoint and the build itself)", "the drive back to the starting\r\npoint, upstream's orchard fix and the build itself)")
p.write_bytes(t.encode('utf-8'))
p=pathlib.Path('docs/specs/package.md'); t=p.read_bytes().decode('utf-8')
old='through, automatic headlands, headland width, row overlap and When lifted settings) is in every translation\n  file of the mod.'
nl='\r\n' if '\r\n' in t else '\n'; old=old.replace('\n',nl)
assert old in t
t=t.replace(old,('through, automatic headlands, headland width, row overlap and When lifted settings, and the orchard scan\'s\n  error texts `CP_error_plantation_` of ORCH-013) is in every translation file of the mod.').replace('\n',nl))
p.write_bytes(t.encode('utf-8')); print('ok')
EOF
git diff docs/specs/README.md docs/specs/package.md | grep "^[+-]" 