# Changelog

Versions are `<Courseplay version>-cc.<CourseCorrect build>`. The release workflow takes the notes for a
version from its `## <version>` section here.

## 8.1.0.3-cc.15

Untested in the game.

- Vine courses: on field 38 the course was made (42 rows, 41 lanes), but the MB-trac stopped after its first lane
  with "left the course". That was upstream's strict check at the end of a vine turn: a machine not within 0.25 m
  and 5 degrees of the next row was stopped. Now the turn ends as any other turn and the row's own steering lines it
  up; the log tells how far off it was (`Vine turn ended ... m beside the row`).
- Multiplayer: changing a vine course setting (Position of the course, Tools per course, rows to skip) gave the
  server a Lua error (`VehicleSettingsEvent.lua:139: attempt to index nil with 'readStream'`) and the server never
  got the setting. The server now looks among the vine settings too. This was in upstream Courseplay as well.

## 8.1.0.3-cc.14

Untested in the game.

- Plantations: cc.13's new log line showed the real reason field 38 gave no "Generate course": the plantation does
  tell its spacing (3.5 m), but the field outline cut its 42 coffee rows into 44 pieces, and the scan took the cut
  as a gap in the plantation (`CP_error_plantation_layout`). A row cut in two by a notch in the field is now one
  line from its first piece to its last, and so is the driving lane between rows. Only the ends of a row are cut at
  the field's edge.
- No more "gaps or irregular row spacing" refusal: every row of the crop inside the field is used as it is. A gap in
  a row is driven through, and rows that aren't exactly one spacing apart keep their real places. The log line lists
  them after `notes:`. (Upstream still refuses; the message stays in the language files, unused.)

## 8.1.0.3-cc.13

Untested in the game.

- Plantations: on field 38 of the server save (42 coffee rows) the field detection drew the field but no "Generate
  course" came up. The likely cause: the Beans & Alpacas plantation doesn't give its row spacing the way upstream's
  fix expects (`getOrchardRowSpacing()`), so the scan stopped with "This plantation does not provide supported row
  data." Courseplay now measures the spacing from the rows themselves (each row's distance to its nearest parallel
  row, the middle value of them) when the plantation doesn't tell it, and also takes a plantation's fence segments
  as its rows when they don't list their plants.
- Every scan that meets orchard rows writes one line to the game log, starting with `VineScanner:`: rows found or
  not, lines, spacing, error, and for each plantation where its rows came from. One test in the game now shows what
  the plantation gives.

## 8.1.0.3-cc.12

Untested in the game.

- Orchard courses on Beans & Alpacas plantations: Courseplay now finds the rows of coffee and banana plantations
  and makes a vine course for them. Before, the field detection stopped with a Lua error
  (`VineScanner.lua:64: attempt to index nil with 'vineSegments'`) and Courseplay made a normal field course over
  the plantation, or none. Grape and olive vineyards work as before. This is upstream Courseplay's orchard fix
  (November 2026), brought into CourseCorrect.
- A plantation Courseplay can't read, rows with gaps or uneven spacing, or rows with no lane between them now show
  a message ("This plantation has gaps or irregular row spacing...") instead of a Lua error, and no course is made.
  The messages are in every language (German in German, English in the others).
- Vine courses keep the ends of the rows as planted: rows are no longer made longer or cut at the field edge, and
  between rows of different lengths the lane runs only where both rows are.
- Vine turns: the curve ends before the front of the machine reaches the plants, so it drives straight into the
  next row. It goes back to work only when it is lined up with the row (within 0.25 m, front of the machine
  included, and 5 degrees). If the turn ends and it still isn't lined up, Courseplay stops the helper with an error
  instead of turning around and trying to reach the row from the other side.
- "When lifted: keep running" works in vine turns as before.

## 8.1.0.3-cc.11

- Return to starting point (and Restart course at the end): the drive back to the first waypoint is
  cut into pieces of at most 50 m. The pathfinder could make straight pieces of 100 m and more across
  open field, and Courseplay stops a helper that is more than 50 m from both ends of the piece it
  drives, so sprayers and other helpers stopped with "vehicle off track" halfway back, right on the line.
- Harvesters never unload into a harvester, now for real: the check came too late (after the game had already
  picked the other harvester as the target, and pipes that unload by themselves never reached it), so two
  harvesters side by side still opened their pipes over each other and stopped. It now drops the other harvester
  before the game takes it as a target, also for harvesters pulled by a tractor. The pipe also closes again when
  the only thing beside it is another harvester.
- Harvesters drive through each other: when two harvesters Courseplay drives come within 10 m of each other
  (header included), they stop colliding with each other and stop braking for each other, wheels included, and
  both keep going. They are solid again once they are more than 12 m apart. While that lasts, their wheels pass
  through every vehicle. Follows the setting *Drive through what blocks the helper*.

## 8.1.0.3-cc.10

- Course summary: one headland or one row now reads "1 headland" and "1 row", not "1 headlands".
- Map: the vehicle arrows held at the map's edge (a vehicle away from the field) stay on the map as a
  whole; they stuck out over the edge by a few pixels before.
- AutoDrive marker for a field: a marker named after the field's number still counts ("Field 7",
  "Field7"), but no longer one where a letter follows the number ("Silo 7b" is not field 7).
- Errors in AutoDrive's marker list or in Courseplay's plow offset are no longer hidden; they show in
  the log like any other error.
- Two texts that were never shown are gone.

## 8.1.0.3-cc.9

- Dedicated servers: when AutoDrive hands a vehicle to Courseplay (AutoDrive's helper set to
  Courseplay), Courseplay now drives on from where it stopped. On a dedicated server that start
  stopped with a Lua error before (the server has no player of its own and no client connection),
  and the vehicle just stood there. The server now starts the job itself, for the farm that owns
  the vehicle. This holds for field work, the bale finder, the combine unloader, the bunker silo
  and the silo loader. Single player, listen servers and clients start Courseplay as before.

## 8.1.0.3-cc.8

- **Team tab**: several vehicles work one field together, side by side, each on its own lane
  (Courseplay's multi-tool course, no expert mode needed any more). Set how many (2 to 5) and make
  the course, then give every lane a vehicle: **Fill lanes** takes the nearest free vehicles of the
  farm with the same work width, or click a lane to choose one (a vehicle already on the team swaps
  lanes). **Start all** / **Stop all**, and one convoy distance for the whole team.
- Lands work with a team too: the Team tab has the field center pattern, and *Rows per land* shows
  how wide a land is (it counts passes of the whole team: 6 rows with two 12 m vehicles is 144 m).
- The course map shows the other vehicles' lanes in their lane's color, under this vehicle's own.
- Course tab: a *Vehicles* row under the work width.
- Automatic headlands share the headland width among the team: 40 m with two 12 m vehicles is now
  2 headlands each (48 m), not 4 each (96 m).
- Field margin, multiple tools, switching lanes and convoy distance no longer need expert mode. In
  single player the panel's Field margin did nothing without expert mode (Courseplay used its default).

## 8.1.0.3-cc.7

- The author now shows as **DTM Mods, Fennell** in the mod list, with credit to the Courseplay.devTeam, who made the original mod.

## 8.1.0.3-cc.6

- Unloading pipe caught on something: a helper that stands still for 10 seconds although it wants to
  drive, with nothing in front of its sensors and the pipe out, has hooked the pipe on a tree, a
  building or a vehicle beside it, where no sensor looks. The pipe's collision parts then pass through
  all of those (never the terrain) until the helper has driven its own length on.
- Drive through what blocks the helper now changes every collision part of the vehicles (the parts
  under the components, the pipe arms among them), not only the components themselves, which on most
  vehicles carry no collision of their own.

## 8.1.0.3-cc.5

- Clear (forget the course) is there whenever Courseplay itself is not driving the course: also while
  AutoDrive or another helper drives the vehicle. It asks first, in the map's place.
- Minimized panel: Clear on the map (or next to Show map when the map is hidden) and New course next
  to Start, as the full panel has them.

## 8.1.0.3-cc.4

- Harvesters never take another harvester for a trailer. Two beet harvesters working side by side
  each saw the other one's bunker as something to unload into, opened the pipe over it and waited
  for the unloading to finish, so both stood still for good. The pipe controller skips harvesters
  in its trigger, and a Courseplay-driven harvester's discharge ignores a harvester under the pipe.
- Drive through what blocks the helper (new global setting, on by default): a helper that the
  proximity sensor has held up for 10 seconds, while the obstacle itself does not move, stops
  colliding with that kind of obstacle (vehicles, bales, trees, static objects, never the terrain)
  and drives through it until it is clear, then becomes solid again. Both vehicles of a deadlock
  do this, so they pass through each other. Server side only, like all helper logic.

## 8.1.0.3-cc.3

- Saved tab: the courses on the field the vehicle stands on are listed first, from any folder, with
  the ones made for the implement's work width before the others. Course rows show the course's
  field and work width (warning color when the implement's differs), and Load / Go say so when the
  width does not match. The course files are read a few per frame, so the panel never stalls.

## 8.1.0.3-cc.2

- Finish time: next to the time left, the panel shows the game clock when the course will be done
  (progress bar, course details, fleet rows). Courseplay's remaining time is real time; the clock
  runs at the game's time scale.
- Fleet rows show the vehicle's main tank (grain tank, seeds, fertilizer, trailer) with what is in it
  and how full it is, and its fuel. Fuel under 15 % is shown in the warning color.
- Fleet rows have a Course button: the other vehicle's course, progress and position on your own
  panel, with the others on its field and the course details. Enter vehicle and Stop from there,
  Backspace goes back to the list.

## 8.1.0.3-cc.1

First build with its own version number. Courseplay 8.1.0.3 plus upstream main as of 2026-11-01
(fuel-save motor restart, bunker silo race fix, pathfinder and course display fixes, DLC seeder
configuration, BR/PT/CZ/RU/UK translations), with the CourseCorrect panel:

- Course, Saved, Fleet and Settings tabs; minimized panel with map, Start/Stop, Make course and
  Positions on map
- Unloaders see the combine's course, progress and position; Go to combine (AutoDrive leg, unloader
  starts on arrival); Call truck from the combine
- Clickable map arrows with name tooltip
- Row overlap course generator setting; new courses start at the first waypoint
- Automatic headlands (on by default): set the headland width and the number of headlands follows
  from the work width
- When lifted: keep running (vehicle setting, off by default): implements that were working stay
  switched on while they are lifted in a turn (mowers, forage harvesters, tedders)
- Bale finder: routes to the bales stay on the field; a helper stuck on its way to a bale for 15
  seconds tries the next one and later comes at it from another side (after 4 tries the bale is
  left); backing up stops at the field's edge; a bale wrapper drives on to the next bale while it
  wraps
- Fix: the panel no longer holds the keyboard (Tab, E) while the mouse cursor is shown but not over it
- The version shows next to the panel title
