# Return to starting point (RET)
When the field work is done and *Return to starting point* (with a course that starts on the headland) or *Restart
course at the end* is on, the helper drives back to the course's first waypoint on a path from the pathfinder.
Across open field the pathfinder smooths its path into straight pieces that can be 100 m long or more, and the pure
pursuit controller stops the helper ("vehicle off track") when it is more than 50 m from both ends of the piece it
drives, which on such a piece happens halfway along, right on the line. Upstream's controller and pathfinder are not
changed; only the return path is.

## The drive back
- **RET-001** No piece of the course the helper drives back to the first waypoint is longer than 50 m
  (`AIDriveStrategyFieldWorkCourse.maxReturnSegmentLength`); a longer piece of the pathfinder's path is cut into
  equal pieces, as few as that takes.
- **RET-002** The path keeps its shape: every point of the pathfinder's path stays, in its order, and the points
  added lie on the straight line between two of them. A piece of 50 m or less gets no points.
- **RET-003** A point added drives in the gear of the end of its piece (forward, or reverse where the pathfinder
  reverses).
- **RET-004** RET-001 to RET-003 hold for both drives back: the one that stops at the first waypoint (*Return to
  starting point*) and the one that starts the course again there (*Restart course at the end*). Other pathfinder
  drives (to the next row, to the start of the work) are not changed.
- **RET-005** A sprayer whose drive back crosses open field gets back to the first waypoint without stopping with
  "vehicle off track". [manual]
