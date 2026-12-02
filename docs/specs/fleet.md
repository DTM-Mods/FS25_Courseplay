# Fleet tab (FLEET)
Every Courseplay and AutoDrive vehicle of the farm in one list: what it does, how far it is, its tank and fuel. A
click enters a vehicle; its Course button shows that vehicle's course on the player's own panel.

## The list
- **FLEET-001** The list holds the farm's vehicles (not attached ones, not deleted) that have Courseplay or
  AutoDrive, the panel's own among them: field workers first, then unloaders, AutoDrive, other helpers and the
  idle ones, each group by name. It is looked for again once a second.
- **FLEET-002** A row: a dot in the vehicle's role color (muted when idle), its name ("(you)" after the panel's
  own vehicle), and its status: as PANEL-004 for a Courseplay vehicle, "AutoDrive · <marker>" / "AutoDrive",
  "Other helper active", or "Idle".
- **FLEET-003** While Courseplay drives it, a row shows its progress: a bar and "N%", then " · <time left> · done
  HH:MM" (PANEL-032) while it isn't done.
- **FLEET-004** The third line: how far away it is ("850 m", "1.2 km"; not for the own vehicle), its main tank
  ("Wheat 54 %", or "Empty" when nothing is in it) and its fuel ("Fuel 12 %", in the warning color under 15 %).
- **FLEET-005** The main tank is the largest fill unit of the vehicle and what is attached to it (up to 6 deep),
  leaving out DEF, air and the motor's own consumers; it is named after its fill type when it holds more than
  0.5 l. The fuel is the motor's diesel, electric charge or methane, the first one it has.
- **FLEET-006** A click on a row (not the own vehicle's) enters that vehicle. 7 rows show at once, the mouse wheel
  scrolls; under the list "N of M working" and, when scrolled, "a-b / M". Without any: "No Courseplay or
  AutoDrive vehicle on the farm."

## Another vehicle's course
- **FLEET-010** A row of another vehicle with a course has a Course button: the panel then shows that vehicle's
  name and status, its progress, its course on the map with the others on its field, the summary and the details,
  instead of the list.
- **FLEET-011** There, Enter vehicle (also the Enter key) enters it; Stop, Stop AutoDrive or Stop helper stops what
  drives it (as COURSE-030 and AD-012); the Fleet chip (also Backspace) goes back to the list.
- **FLEET-012** When that vehicle no longer has a course (or is deleted, or is the panel's own) the list shows
  again.
