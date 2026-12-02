# Bale finder (BALE)
DTM's changes to Courseplay's bale finder (collect or wrap the bales on a field): it stays on the field, it gives up
on a bale it gets stuck at, a wrapper drives on to the next bale while it wraps, and backing up never leaves the
field.

## Routes
- **BALE-001** The route to a bale avoids leaving the field: the pathfinder's off-field penalty is 100 (upstream's
  default is 7.5).

## Stuck on the way
- **BALE-010** Stuck: driving to a bale or approaching it, the pathfinder not running, a speed above 0 wanted, and
  the vehicle not moving for 15 s without a break. The bale it was going for is left for later, the bales are
  unlocked and the next bale is collected.
- **BALE-011** The stuck spot is remembered per bale: an area in front of where the vehicle is (from 4 m left and
  2 m behind, 8 m wide and 10 m long) that the next route to that bale avoids, and the route comes at the bale
  from another direction: turned 180°, then 90°, then -90° from the direction it first got stuck in.
- **BALE-012** A bale it got stuck at 4 times is left on the field: it is no longer among the bales to collect.
  The remembered spots go when the job ends.

## Backing up
- **BALE-020** Backing up after a failed route or an obstacle ahead stops as soon as the back of the last
  implement would leave the field; the finder then looks for the next bale.
- **BALE-021** Stopped at the field's edge, a failed route or an obstacle at the start tries another bale instead
  of backing up again (each bale once, then it gives up as before). A route that is found ends that.

## Wrapping while driving on
- **BALE-030** A bale wrapper doesn't stop while it wraps: once it has grabbed a bale the finder takes the next
  one, ignoring the bale on the wrapper on its route, and drives on at half the field work speed while the
  wrapper is busy.
- **BALE-031** While the wrapper is still busy, the finder stops when it is about to grab the next bale; once the
  wrapper is done, the bale it dropped (found from the network id the game keeps) is the one ignored on routes.
- **BALE-032** Done with the field, it waits for the wrapper to finish the last bale before the job ends.
