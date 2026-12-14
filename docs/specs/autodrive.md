# AutoDrive (AD)
With AutoDrive installed, the panel's Start takes a vehicle that is away from its field there with AutoDrive first
and starts it on arrival. Unloaders see their combine's field and go there the same way, and a combine can call a
free truck. Everything goes through AutoDrive's own send-to event and input, and Courseplay's own job start.

## AutoDrive and the field
- **AD-001** AutoDrive counts as there when the mod `FS25_AutoDrive` has its input manager, its send-to event and
  its state module, and the vehicle has AutoDrive's state. Otherwise Start just starts Courseplay.
- **AD-002** A vehicle is at the course's field when it is inside the field's outline or at most 40 m from its
  edge; without an outline, when it is at most 40 m from a waypoint of the course.
- **AD-003** The marker for a field is one of AutoDrive's destinations at most 400 m from the course's first
  waypoint: one whose name has the field's number in it (the field at that waypoint, or its farmland; a whole
  number on its own, so 7 doesn't match 17 or "Silo 7b", while "Field 7" and "Field7" match) before one inside or
  at most 15 m from the field's outline, before any other; the nearest of the best kind there is. None in range:
  no marker.

## Start away from the field
- **AD-010** Start, with AutoDrive there and the vehicle away from the course's field: AutoDrive is sent to the
  field's marker, and the panel says "AutoDrive takes it to <marker>, CourseCorrect starts the course there."
  (On arrival: Start) or "AutoDrive takes it to <marker>." (Stay). Without a marker: "No AutoDrive marker near
  this field: CourseCorrect starts from here." and Courseplay starts where it is. At the field, without AutoDrive,
  or when the send fails, Courseplay starts as usual.
- **AD-011** On arrival (Start or Stay, each player's own, saved with the user settings) decides whether the panel
  starts the course when AutoDrive has brought the vehicle there. When AutoDrive's own start helper is set to
  Courseplay, AutoDrive starts it and the panel doesn't: never both.
- **AD-012** Stop AutoDrive (while AutoDrive drives the vehicle) sends AutoDrive's start/stop input and forgets a
  start the panel was waiting for.

## Arriving
- **AD-030** Every frame, for each vehicle the panel sent: once AutoDrive has driven it and stopped, and 1.5 s
  later, the course is started (as Start does) when the vehicle is within 50 m of the marker or at the field, no
  helper drives it, it has a course and Courseplay can start; then the vehicle is forgotten. Stopped elsewhere,
  or taken over by a helper: nothing starts.
- **AD-031** AutoDrive that hasn't set off 15 s after the send means nothing to start: the vehicle is forgotten;
  so is a deleted vehicle, or one without AutoDrive.
- **AD-032** AutoDrive standing at the field or marker (slower than 1 km/h) for 10 s, blocked at the gateway, is
  stopped there with its start/stop input, once; then the course starts as in AD-030.

## Unloaders
- **AD-040** An unloader's map is its field: the field its job's field position is in, with the course of the
  farm's Courseplay combine working it. Courseplay's field outline is used when the vehicle has one round that
  position (with the first field worker on it that has a course), otherwise the course of a Courseplay field
  worker of the farm whose field (COURSE-012, COURSE-013, plus 25 m) holds the position, a driving one before one
  that stands. Without a field position: where the truck stands, also with a combine at most 300 m away. With
  the outline but no combine course: the field alone. Nothing found: no map, and the panel says "Its field shows
  here once the field is set on the map, or when it stands at a field a Courseplay combine is working."
- **AD-041** The unloader's panel shows the combine's progress with the combine's name, and the combine and the
  other helpers on the map and in the list under it.
- **AD-042** Start of an unloader away from the field (AutoDrive there, a combine course): the button reads "Go
  to combine", AutoDrive takes the truck to the field's marker ("AutoDrive takes it to <marker>, it unloads the
  combine from there."), and on arrival its Courseplay unloader job is started at its field position (or a working
  point of the combine's course), also when AutoDrive's own start helper is Courseplay. Without a marker:
  AD-010's message and Courseplay starts where it is.
- **AD-043** Starting an unloader job: not for a deleted vehicle, one a helper drives, or one without the
  unloader job or that can't start it; the job's field position is set (when given), the job takes the current
  state for the local player's farm, and when it is valid the start goes to the server; on arrival a reason it
  isn't valid shows as a blinking warning "CP: <reason>".
- **AD-044** A working point of a course is the row or headland waypoint nearest to its middle waypoint (number
  n/2, rounded down), or that waypoint when the course has no row or headland.

## Call truck, call unloader
- **AD-050** A combine (a vehicle with a combine, or with one attached) with a course has Call truck on its map.
  It lists, in the map's place, the farm's free trucks: vehicles that can start Courseplay's unloader job, that no
  helper, AutoDrive or player drives, nearest first, at most 5, each with its distance ("850 m", "1.2 km");
  "Which truck should come?", or "No free truck with a trailer on the farm."; Cancel.
- **AD-051** Calling a truck at the field, or one without AutoDrive, starts its unloader job at once at a working
  point of the combine's course ("<truck> unloads here now.", or the reason, or "<truck> could not start.").
  Away from the field it needs a marker ("<truck> has no AutoDrive marker near this field, drive it here
  first."); then its job's field position is set, AutoDrive brings it ("AutoDrive brings <truck> to <marker>, it
  unloads the combine from there.") and its unloader job starts on arrival.
- **AD-052** A vehicle that Courseplay lets call its unloaders while a player drives it (Courseplay 8.2.0.0's
  `cpCanCallManualUnloader`: a combine with a pipe that Courseplay isn't driving; a forage harvester only with a pipe
  that aims itself) has a switch "Unloader: Call | Off" in the field work view, under On arrival, with or without a
  course. It shows Courseplay's own state (`cpIsManualCombineCallingUnloader`), the same as the classic HUD's button
  and Left Ctrl + U. Choosing a side calls `cpSetManualUnloaderActive` with it: on a client that asks the server,
  which checks the farm's helper permission and sends the result to every player, so the switch shows the state
  the server accepted. A vehicle that can't call (Courseplay drives it, no combine, no pipe) has no such switch.
  (CourseCorrect, 8.2.0.0-cc.27)
