# Harvesters never unload into a harvester (PIPE)
A beet harvester's bunker takes the same fill type as another harvester's pipe delivers, so two of them side by side
took each other for a trailer, opened the pipe over it and waited for good. A harvester never unloads into a
harvester.

## Rules
- **PIPE-001** A harvester is an object with a combine, or one whose root vehicle has a combine; nothing (nil) is
  not.
- **PIPE-002** Looking for a trailer under the pipe, Courseplay's pipe controller skips harvesters: only another
  object in the pipe's trigger that can take the fill type counts.
- **PIPE-003** When the pipe's raycast of a harvester that Courseplay drives (on its own, or pulled by a vehicle
  Courseplay drives) has found a harvester, the hit is dropped when the raycast finishes, before the game stores
  it as the discharge target (`Dischargeable.finishDischargeRaycast`): no discharge object, shape, fill unit or hit
  object, as if nothing were there; the distance and terrain stay. The game's pipe (automatic discharge
  included), `getDischargeTargetObject` and the discharge itself then see no object. A trailer found under the
  pipe stays, and any other discharge, or a harvester driven by the player, works as the game makes it.
  (Changed in 8.1.0.3-cc.11: the old hook on `handleDischargeRaycast` came after the target was stored and was
  never reached by pipes with automatic discharge.)
- **PIPE-004** Another harvester beside the pipe doesn't count as something in its range: the pipe closes when
  only a harvester is beside it, and after unloading the pipe doesn't wait for a harvester to leave.
