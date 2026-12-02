# Drive through what blocks the helper (GHOST)
A helper held up for a long time by something that does not move (a deadlocked harvester, a parked machine, a bale,
a tree) stops colliding with it and drives through until it is clear. A helper whose unloading pipe has caught on
something beside it drives the pipe through it. Server side only, like all helper logic: no network event.

## The setting
- **GHOST-001** The global setting `driveThroughWhenBlocked` ("Drive through what blocks the helper", with its
  tooltip) is on by default. Off, nothing in this area happens. It works only where the physics run: never on a
  client (a vehicle that isn't the server's).

## Blocked by an obstacle
- **GHOST-010** The proximity sensors report the closest shape they hit (its id) along with the vehicle or object
  it belongs to.
- **GHOST-011** Blocked means: the sensor made the helper stop (the obstacle closer than the stop distance) while
  the drive strategy wanted to move, and not because of the terrain. After 10 s of being blocked without a
  break the helper drives through the obstacle, unless the obstacle is a vehicle that is moving (1 km/h or more):
  then it waits another 10 s.
- **GHOST-012** Driving through removes from the helper's collision masks the obstacle's collision groups that may
  be driven through: vehicle, dynamic object, tree, static object, building and player, never the terrain. A
  vehicle obstacle always adds the vehicle group. An obstacle with none of these can't be driven through: the
  helper tries again 10 s later.
- **GHOST-013** The masks changed are those of every collision shape of the helper and everything attached to it:
  the components and the compound children and rigid bodies under them, at most 40 levels deep (the components
  alone when the engine can't list children). For a vehicle obstacle the vehicle group is also removed from all
  of its shapes, so its wheels don't catch on the helper.
- **GHOST-014** While driving through, the sensors ignore that obstacle (the same vehicle, shape or object): the
  helper doesn't stop or slow down for it and the "blocked by object" info text goes.
- **GHOST-015** The helper becomes solid again (the masks restored) when at least 8 s have passed and, for a
  vehicle obstacle, no part of either vehicle (bounding circles) is within 3 m of the other, for another obstacle,
  the helper has driven its whole length (all its parts) plus 3 m or 90 s have passed; at once when either
  vehicle is gone.
- **GHOST-016** When the driver stops (its strategy is deleted), any driving through ends and the masks are
  restored.

## Shared masks
- **GHOST-020** A shape's mask is remembered from before the first change; with two helpers driving through each
  other's shapes, each one's removed groups stay removed until it is done, and the original mask comes back only
  when the last of them is.

## The pipe caught on something
- **GHOST-030** Stalled: the strategy wants to move, the sensors see nothing ahead, the helper isn't held back by
  them, yet it stands still (under 1 km/h), with an unloading pipe out (open, or in an unloading state). After 10
  s of that the pipe's collision shapes stop colliding with everything that may be driven through (GHOST-012);
  a pipe without shapes of its own (an animated one) takes the whole vehicle along.
- **GHOST-031** It ends as for an obstacle that isn't a vehicle: 8 s at least, then once the helper has driven its
  length plus 3 m, or after 90 s.
