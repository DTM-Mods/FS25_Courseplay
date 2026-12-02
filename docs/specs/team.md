# Team tab (TEAM)
Several vehicles work one field together, side by side, each on its own lane: Courseplay's course for several
vehicles (multiple tools), every vehicle driving a copy of it turned to its lane, with Courseplay's convoy keeping
them apart. The Team tab sets how many, gives the lanes their vehicles and starts or stops them all.

## How many
- **TEAM-001** "Vehicles" switches Courseplay's multiple tools setting (1 to 5), while field work is selected and
  no helper drives the vehicle. On the Course tab the same setting is a row, "1 (alone)" or "3 together" (also in
  its list).
- **TEAM-002** Without a team course the tab says what to do: field work isn't selected ("Teams work field
  courses: choose Field work on the Course tab."), one vehicle set ("Several vehicles can work this field
  together, ..."), a course for one vehicle ("This course is for one vehicle. Make a new one for N: ..."), or no
  course ("Make a course for N vehicles: ..."), and Make course / New course, usable with more than one vehicle set.

## Lanes
- **TEAM-010** The lanes are Courseplay's positions for the number of vehicles (2: left, right; 3: left, middle,
  right; 4: outer left, left, right, outer right; 5: all five), named "Outer left", "Left", "Middle", "Right",
  "Outer right", each with its own color.
- **TEAM-011** The team is the farm's vehicles with a copy of the same team course: the same name, the same
  number of vehicles and the same lanes (their ends and row starts within 1 m). Each is on the lane its running
  job drives, else the one its course is turned to. Looked for once a second.
- **TEAM-012** A lane row: its color and name, the vehicle on it ("(you)" for the panel's own, "+1" and the warning
  color when two share it) and its status, or "free" and "choose"; a vehicle whose work width differs from the
  course's by more than 0.05 m shows "12.0 m wide" in the warning color. A click opens the lane picker, not while
  the vehicle on it is driven.
- **TEAM-013** The course map shows the team's vehicles in their lanes' colors and the other helpers, and the other
  lanes of the course (DRAW-018); under it "2 vehicles · 12.0 m each · 24.0 m together".

## The lane picker
- **TEAM-020** The picker, in the map's place, lists the farm's vehicles that can take a lane (they can do
  Courseplay field work, nothing drives them, the panel isn't sending them anywhere): the panel's own vehicle
  first, then the nearest; with notes: its lane ("now Left") or its distance, "a player is in it", its work width
  when it differs. The vehicle already on the lane is left out, and for the own vehicle's lane only team members
  are listed. "Take <name> off the team" comes first for a lane another vehicle has. Cancel; 6 at once, the
  wheel scrolls.
- **TEAM-021** Picking a team member swaps the two lanes ("A and B swapped lanes."); picking another vehicle gives
  it the lane, and the one there leaves the team with its course cleared ("A drives lane Left. B is off the team,
  its course cleared."), or "A drives lane Left." on a free lane. The own vehicle's lane only swaps.
- **TEAM-022** Giving a lane: the vehicle gets a copy of the course turned to that lane, starts it from the first
  waypoint, and its Courseplay HUD job is set to field work.
- **TEAM-023** Taking a vehicle off the team clears its course ("<name> is off the team, its course cleared.").

## Buttons
- **TEAM-030** Fill lanes (while a lane is free) gives each free lane to the nearest vehicle that can take it, has
  the course's work width (0.05 m), isn't on the team, isn't the own one and has no player in it: "A drives lane
  Left.", "Lanes given to N vehicles." or "No free vehicle with a 12.0 m implement on the farm." (an error).
- **TEAM-031** Start all starts every team vehicle nothing drives, as Start does: field work selected in its HUD,
  AutoDrive first when it is away from the field and there is a marker (AD-010), else Courseplay at once; then
  "Started: N. On the way with AutoDrive: M.", plus "Can't start: <names>." (an error) for those that can't.
- **TEAM-032** While a team vehicle drives with Courseplay or is on its way to start, the right button is Stop all:
  every Courseplay driver of the team stops, and AutoDrive taking one to the field is stopped and its start
  forgotten.
- **TEAM-033** When the number of vehicles set differs from the course's, or the course generator settings
  changed (COURSE-016), the tab warns ("The course is for 2 vehicles, 3 are set: make a new course." or
  "Settings changed: make a new course.") and the left button is New course instead of Fill lanes.

## Settings
- **TEAM-040** The team's rows: Row pattern, Rows per land (when shown) as "6 · 144 m" (the rows times the vehicles
  set times the work width: a land counts passes of the whole team), Same turn width, and with a team course the
  Convoy distance; a change of the convoy distance goes to every vehicle of the team.
