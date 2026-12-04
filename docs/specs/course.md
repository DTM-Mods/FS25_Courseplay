# Course tab (COURSE)
The Course tab shows the job selected in Courseplay's HUD. For field work: the vehicle's course on a map with
what is in it, the settings that matter and Start; for the helper jobs (bales, bunker silo, silo loader,
unloader): what the job does, how far it is and its settings. The minimized panel is a short form of it.

## The job
- **COURSE-001** The tab shows field work when it is selected in Courseplay's HUD, otherwise the selected helper
  job: bales, bunker silo, silo loader or unloader.
- **COURSE-002** When the vehicle can do more than one job and no helper drives it, a switch at the top shows the
  jobs with short names (Field work, Bales, Silo, Loader, Unloader; the setting's own text for any other) and a
  click selects one in Courseplay's HUD setting.

## What is in the course
- **COURSE-010** Each waypoint belongs to the part of the course it ends: a connecting path; a turn (a row start
  right after a row end); a connecting path (any other row start, as from the headland to the first row); the
  headland; or a row.
- **COURSE-011** The course's numbers: rows are the row starts not on a headland, turns the waypoints that end a
  turn, the working length the length of the headland and row parts; the length, headlands, work width and number
  of vehicles are the course's own. They are worked out again only when the course or its waypoints change.
- **COURSE-012** The field's outline is the field Courseplay last detected for the vehicle when at least 70 % of
  the course's waypoints are inside it (of about 20 looked at, spread evenly over the course: every n/20th one, all
  of them in a course under 40), otherwise there is none (a course loaded from the saved ones may be on another
  field). The area comes from the outline.
- **COURSE-013** Without an outline, the field the other helpers count as on is the course's longest unbroken run
  of waypoints on the outermost headland (at least 3), with half the work width added round it.
- **COURSE-014** The summary under the map: "1.0 ha · 2 headlands · 24 rows · 3.1 km" (without an outline:
  "2 headlands · 24 rows · 3.1 km"). A click on it shows or hides the details (+ / -).
- **COURSE-017** One headland or one row is counted in the singular in the summary: "1 headland", "1 row"
  (texts of their own, `CP_cc_summary_headland` and `CP_cc_summary_row`, so every language can say it its way).
- **COURSE-015** The details, label and value in two columns: Course (its name, when it has one), Waypoint
  (PANEL-031), Time left and Done at (while driving, when Courseplay gives a time), Area "0.99 ha", Length
  "2.5 km", Working "2.1 km", Headlands, Rows, Turns, Work width "6.0 m", and Vehicles when there is more than one.
- **COURSE-016** Settings changed: when a course generator setting differs from its value when the panel first
  saw the course, "Settings changed: New course makes the course with them" shows in the warning color and New
  course turns green. A new, generated or loaded course is the new starting point. Not while Courseplay drives.

## Settings
- **COURSE-020** The rows: Work width, Vehicles (when Courseplay shows multiple tools), Field margin (always, also
  outside expert mode), Row overlap, Headlands, Row pattern, Row direction and Row angle (those Courseplay shows),
  then Tool offset and Lane offset, both live. More settings adds every other course generator setting.
- **COURSE-021** Headlands is one row. Automatic: "auto · 42 m (7)", for a team "auto · 48 m (2 each)", the
  width being the number (GEN-002) times the vehicles times the work width, rounded; - and + change the headland
  width; its list is "Set the number" and then the widths, and "Set the number" switches automatic off. Manual:
  the number; its list is "Automatic (by width)" and then the numbers, and that one switches automatic on.
- **COURSE-022** With a plow, Courseplay turns the tool offset setting off and sets the offset itself; the row
  then shows "automatic · 1.4 m", the plows' automatic offsets added up the way Courseplay's plow controller works
  them out ("automatic" without a plow, or while a turning plow is half way round).
- **COURSE-023** More settings and Fewer settings show and hide the other settings (the same for every vehicle),
  scroll the rows back to the top and close an open list.
- **COURSE-024** Start at: Nearest, First, Last, as one switch for Courseplay's starting point; not while a helper
  drives.
- **COURSE-025** On arrival: Start or Stay (AD-011), shown only when AutoDrive is there.
- **COURSE-026** Course lines (with a course): Off, Ends, Near, All, for Courseplay's show course setting (each
  player's own: also while driving).

## Buttons
- **COURSE-030** On the left, while Courseplay doesn't drive: "Make course" (no course yet) or "New course";
  usable when no helper drives, no course is being made and a field implement is attached. On the right: "Start"
  (usable when Courseplay can start, AD-010), "Stop" while Courseplay drives, "Stop AutoDrive" while AutoDrive
  drives (AD-012), "Stop helper" while another helper drives.
- **COURSE-031** New course makes a course for the field the vehicle stands on (its position, its course
  generator settings) through Courseplay's course generator with field detection. While the field detection
  still runs it refuses with Courseplay's message; a second click while one is being made (up to 20 s) does
  nothing; meanwhile the map's place reads "Finding the field and making the course..."; no course back:
  Courseplay's "could not generate" message.
- **COURSE-032** Record course (when Courseplay's recorder can start) starts the recorder. While it records, the
  map's place says so ("Recording a course: drive it, Stop saves it.", paused: "Recording paused: Resume goes on
  recording."), and the buttons are Pause / Resume and Stop recording. Without a course the line under the map
  reads "CourseCorrect records the way you drive." while it records.

## The map and its buttons
- **COURSE-040** With a course, the map (DRAW-010) shows it done up to the waypoint the driver is at, with chips:
  Clear (top left, whenever Courseplay doesn't drive), Reverse (top right, no helper driving: Courseplay's
  reverse course), Copy or Forget copy (bottom left) and Call truck on a combine (bottom right, AD-050).
- **COURSE-041** Clear asks first, in the map's place: "Clear the course from this vehicle?" with Clear (clears
  it, as Courseplay's HUD does) and Cancel; also while AutoDrive or another helper drives.
- **COURSE-042** Copy puts the course into Courseplay's copy (the one the classic HUD pastes) and says "Copied:
  <name>. Paste it on a vehicle without a course."; while another course is copied the chip is Forget copy, which
  empties it; on the vehicle whose course is copied there is no chip.
- **COURSE-043** Without a course: "No course yet. New course makes one for the field you are on.", a Saved
  courses button (opens the Saved tab), and with a copied course "Paste <name>" (Courseplay's paste; not while a
  helper drives).
- **COURSE-044** The map zooms 1, 2, 4 or 8 times with its - and + or the mouse wheel over it (at most one step
  per 120 ms). Zoomed in it is centered on the vehicle and follows it once it is 20 % of the map's width away;
  dragging the zoomed map moves it, and it stays there until the zoom changes.
- **COURSE-045** Hide map / Show map: with the map hidden its chips (Clear, Reverse, Copy) are in a row and the
  details always show; not while recording, making a course, asking to clear or calling a truck.
- **COURSE-046** The other helpers on the field (COURSE-047) are listed under the map, at most 4: a dot in their
  color, the name, and their info text or what they do (Unloader, AutoDrive, Field work, Helper); with more, the
  fourth line is "+N more". A click on a line, or on a helper's arrow on the map, enters that vehicle; with the
  mouse over an arrow its name shows above it.
- **COURSE-047** The other helpers are the farm's other vehicles (not attached ones) that Courseplay drives as
  unloader (on the field when its job's field position is), Courseplay drives at field work, AutoDrive drives, or
  another helper drives, and that are on the field or within 25 m of its edge. Field workers come first, then by
  name. Colors: unloader and AutoDrive amber, field work blue, helper gray blue. Looked for once a second.

## Helper jobs
- **COURSE-050** A helper job shows what it does (one sentence per job), a warning when field work isn't among the
  vehicle's jobs ("No field implement attached: ..."), its progress while it runs (bales left; compaction, as
  "x/99%" when it stops with a compacted silo; the silo's fill level), and its settings: bales: the bale offset
  (live; "automatic" when off) and the wrap type; bunker silo: driving forwards into the silo, wait at the park
  position, the leveler height and work width (live), stop with a compacted silo; silo loader: the work width
  and shovel height (live); unloader: the unload target, the full threshold and the combine offsets (live).
- **COURSE-051** The silo loader and the unloader have "Positions on map" on the left, which opens Courseplay's
  map to set where they load and unload (not while a helper drives); Start and Stop as COURSE-030.

## Minimized
- **COURSE-060** Minimized, the panel shows the header, the progress (the own course's, or for an unloader its
  combine's with the combine's name), the map (the own course with field work, otherwise the unloader's map), a
  Hide map chip, and the buttons: Make / New course (field work, Courseplay not driving) or Positions on map
  (unloader), and Start / Stop.
- **COURSE-061** Minimized with the map hidden: the summary, the first 4 details, Clear (as COURSE-041) and Show
  map.
- **COURSE-062** Minimized without a course or map: "No course", and why when it is known (the unloader's field
  isn't found, or no field implement is attached).
