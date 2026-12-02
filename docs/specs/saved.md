# Saved tab (SAVED)
Courseplay's saved courses (folders with course files on this PC) in the panel: the ones on the field the vehicle
stands on first, Load, Go, Rename, Delete and Save. Everything through Courseplay's own course storage; its full
course manager stays a click away.

## The list
- **SAVED-001** The tab lists the folders and courses of the open folder of Courseplay's course storage (the top,
  or a folder opened with Open); 6 rows at once, the mouse wheel scrolls. It is read again every 2 s, when the tab
  is shown, and after a save, rename or delete (Courseplay's storage reads the disk again).
- **SAVED-002** At the top, with no folder open, the courses on the field the vehicle stands on come first, from
  any folder: the ones made for its work width (within 0.05 m) before the others, each group by name, with a mark
  on the left (in the warning color when the width differs). The line above the list says "Field 7: 3 courses",
  "Reading the courses..." while the files are being read, or "Entries: N".
- **SAVED-003** A course file's header is read as Courseplay loads the file, without loading the course: its
  work width and its first waypoint (of the first lane for a team course), and the field at that waypoint. Two
  files are read per frame so the panel never stalls; a file that can't be read counts as read.
- **SAVED-004** A course row shows its name and what its file says: the folder (in the field's list), "Field 7"
  and its work width "6.0 m" (in the warning color when the implement's differs); with no room, only the width.
- **SAVED-005** A folder row shows its name, "Courses: N" and Open; an empty folder can be deleted.

## Buttons
- **SAVED-010** Load puts the course on the vehicle (Courseplay's load; not while a helper drives), says "Loaded:
  <name>" or, when the widths differ, "Loaded. The course is 6.0 m wide, the implement 12.0 m." (an error), and
  shows the Course tab; when no course is on the vehicle afterwards: "Could not load <name>." (an error).
- **SAVED-011** Go loads it the same way, shows the Course tab and starts it as Start does (AD-010), with the width
  warning when they differ. It needs a field implement and no helper driving: otherwise the tab says "Go (load,
  drive there with AutoDrive and start) needs a field implement attached." and Go is grayed.
- **SAVED-012** Rename and Save ask for a name in the game's text dialog (Save offers the course's name); the name
  is cleaned to a file name. A name that exists: "<name> already exists." Save stores the vehicle's course in the
  open folder ("Saved: <name>", or "Could not save <name>."); Save is there only when the vehicle has a course.
- **SAVED-013** Delete asks first in the row ("Delete <name>?", Delete and Cancel); then "Deleted: <name>", or
  "<name> is not empty." for a folder, "Could not delete <name>." for a course.
- **SAVED-014** New folder (at the top) asks for a name and makes the folder; "< All folders" goes back to the
  top.
- **SAVED-015** "Full course manager (move, copy, editor)" opens Courseplay's course manager.
- **SAVED-016** Without entries: "Nothing saved here yet."
