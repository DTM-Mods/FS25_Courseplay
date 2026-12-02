# Course generator (GEN)
What DTM added to Courseplay's course generator settings: headlands by width, an overlap between rows, new courses
that start at their first waypoint, and settings that no longer need expert mode.

## Automatic headlands
- **GEN-001** The course generator setting "Automatic headlands" (manual / automatic) is automatic by default.
  "Headland width" (10 to 100 m in steps of 5, default 40 m) shows only while it is automatic, and the number of
  headlands (0 to 40) can't be changed while it is.
- **GEN-002** The automatic number of headlands is the headland width over the work width times the number of
  vehicles (multiple tools: each vehicle has that many, side by side), rounded up (a share up to 0.001 over a whole
  number doesn't count), at least 1 and at most 40. Without a work width it stays as it is.
- **GEN-003** With automatic headlands the number is set from the width after every settings update and right
  before a course is generated, only when it differs, and without a network event: every side works out the same
  from the synchronized settings.
- **GEN-004** The setting texts: "Automatic headlands" ("Automatic: as many headlands as make up the headland
  width with the work width."), "Headland width" ("With automatic headlands: how wide all headlands together are
  at least.").

## Row overlap
- **GEN-010** The course generator setting "Row overlap" goes from 0 to 20 % (default 0 %).
- **GEN-011** Neighboring up/down rows in the middle of the field are that share of the work width closer to each
  other: the distance between rows is the row spacing times (1 - overlap). The generator holds the overlap to 0
  to 50 %; headland passes keep their own overlap. The generator's log line shows the row overlap.

## New courses
- **GEN-020** A course that is generated, or loaded from the saved courses, starts at its first waypoint:
  Courseplay's starting point is set to First (not the nearest waypoint). A load that fails changes nothing.

## Out of expert mode
- **GEN-030** Multiple tools, same turn width (shown when there is more than one vehicle) and field margin, and the
  vehicle setting convoy distance, are no longer expert mode only.
