# When lifted: keep running (KEEP)
Implements are lifted in turns, and the game switches them off as it lifts them. With "keep running", what was
running stays on through the turn, which saves the time spinning down and up again (mowers, forage harvesters,
tedders).

## The setting
- **KEEP-001** The vehicle setting `keepImplementsRunning` ("When lifted": "switch off" / "keep running") is off
  (switch off) by default and shows where Courseplay shows the course settings.

## In a turn
- **KEEP-010** In a turn from one row to the next (not the finish of a row before a connecting path), with keep
  running on, an implement that was switched on when it is raised is switched on again right after the game
  lifts it, and the drive strategy keeps it.
- **KEEP-011** While turning, every 500 ms the kept implements that are off again are switched on, when they can
  be and aren't deleted. Once the turn is over the list is forgotten.
- **KEEP-012** With switch off (or a strategy without the setting) turns work as before: nothing is switched on.
