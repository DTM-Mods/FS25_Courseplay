# Starting on a dedicated server (SRV)
AutoDrive hands a vehicle back to Courseplay on the server: its StartCP and RestartCP call the vehicle's
`startCpAtLastWp` (older versions `startCpAtFirstWp`). Upstream Courseplay takes the job's farm from the local player
and sends the start request through the client's connection, and a dedicated server has neither, so the hand-over
stopped with a Lua error there. These starts now work on every kind of game; Start in the HUDs and Courseplay's keys
are not changed.

## The farm
- **SRV-001** A start at the first or the last waypoint takes the job's current state for the local player's farm,
  as before; where there is no local player (a dedicated server), for the farm that owns the vehicle.

## Starting the job
- **SRV-010** When the job is valid and this game has a connection to a server (single player, the host of a listen
  server, a client), the start request (`AIJobStartRequestEvent`) for the farm that owns the vehicle goes through
  it, as before, and the server's own checks decide; the start returns true.
- **SRV-011** When the job is valid and this game is a server without that connection (a dedicated server), the
  server starts the job itself with the game's AI system (`aiSystem:startJob`) for the farm that owns the vehicle,
  without a Lua error; no start request is sent, and the start returns true.
- **SRV-012** A job that isn't valid, or a vehicle that can't start it, starts nothing and sends nothing; the start
  doesn't return true.

## Which starts
- **SRV-020** SRV-001 to SRV-012 hold for every start at the first and at the last waypoint: field work, and the
  starts that take over when there is no field work to start: the bale finder, the combine unloader, the bunker
  silo and the silo loader. None of them reads the local player's farm or the client's connection directly any
  more.
- **SRV-021** With AutoDrive and Courseplay on a dedicated server, AutoDrive hands a vehicle to Courseplay at the
  field (its helper set to Courseplay) and Courseplay drives on from the last waypoint, with no Lua error in the
  server's log. [manual]

## Package
- **SRV-030** modDesc loads `scripts/ai/CpJobStart.lua`, the file that does this, right before
  `scripts/ai/CollisionGhost.lua` (see PKG-003).
