# HUD style (STYLE)
Each player chooses which HUD Courseplay shows: the CourseCorrect panel (new) or the classic HUD. The choice is a
global Courseplay setting of the player's own and takes effect at once.

## The setting
- **STYLE-001** The global setting `hudStyle` ("HUD style") is a user setting (each player's own, saved with
  Courseplay's user settings) with the values Classic (`HUD_STYLE_CLASSIC` = 0) and CourseCorrect
  (`HUD_STYLE_MODERN` = 1); the default is CourseCorrect.
- **STYLE-002** Its texts: title "HUD style", the tooltip "CourseCorrect: the new panel with the course map.
  Classic: the old HUD.", the values "Classic" and "CourseCorrect".

## The vehicle's HUD
- **STYLE-010** A vehicle's HUD is the classic HUD when HUD style is Classic and the CourseCorrect panel for any
  other value, both when the vehicle is loaded and when Courseplay sets it up again (`cpInit`); the vehicle
  remembers the style it was made with.
- **STYLE-011** When HUD style changes while playing, the next time the vehicle's HUD is drawn the old one is
  deleted and the other style is made in its place, open if the old one was open, closed if not.
