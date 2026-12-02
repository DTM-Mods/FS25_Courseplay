# The panel (PANEL)
The CourseCorrect panel is Courseplay's HUD as one compact panel, drawn new every frame from the vehicle's state.
Everything it changes goes through Courseplay's own functions and settings. This area is its frame: header, status,
tabs, position, the progress line, messages, the player's saved choices, and the setting rows, lists and switches
the tabs use.

## Header
- **PANEL-001** The header shows the title "CourseCorrect", the Courseplay version (`8.1.0.3-cc.8`) after it when
  known, and under them the vehicle's name. × closes the panel (Courseplay's close HUD); – minimizes it and + makes
  it whole again, closing an open list.
- **PANEL-002** The panel is 360 px wide on a 1920 x 1080 screen; every size is scaled with the game's UI scale.
- **PANEL-003** The status pill right of the title shows the vehicle's status with a dot in the status color. A
  status too long for the room left of the buttons is cut short; with less than 70 px of room there is no pill.
- **PANEL-004** The status, the first that applies: the recorder records ("Recording paused" in the warning color,
  "Recording" in red); Courseplay drives the vehicle (its info text in the warning color, else "Working · N%" in
  green for field work with progress, else "Working"); AutoDrive drives it ("AutoDrive · <first marker>" or
  "AutoDrive", green); another helper drives it ("Other helper active", muted); Courseplay has an info text for it
  (warning color); it can start ("Ready", text color); field work is selected without a course ("No course",
  muted); otherwise "Can't start" (muted).
- **PANEL-005** A vehicle's info text is the first of Courseplay's active info texts that belongs to it.

## Place and size
- **PANEL-010** By default the panel's left edge is 24 px from the screen's left and its top at 78 % of the
  screen's height. It is always kept on screen: its left edge between 0 and 1 minus its width, its top between
  its height and 1.
- **PANEL-011** With Courseplay's "HUD moveable" setting on, pressing the left button on the panel where nothing
  else takes the click picks the panel up, it follows the mouse, and releasing the button puts it down. The place
  is the same for every vehicle.

## Tabs
- **PANEL-020** Under the header: the tabs Course, Saved, Team, Fleet and Settings. The shown one is highlighted
  and takes no click; a click on another shows it. The minimized panel has no tabs.
- **PANEL-021** Showing a tab closes an open list, the delete question, Call truck, the lane picker and another
  vehicle's course, and scrolls its lists to the top; showing Saved reads Courseplay's course storage again
  (SAVED-001).
- **PANEL-022** The tab shown, minimized, the settings page, the map zoom, More settings, the details and the
  map shown or hidden are the same for every vehicle.

## Progress
- **PANEL-030** How far the course is done is the waypoint the driver is at over the number of waypoints, held to
  0 to 1, and only while Courseplay drives; otherwise there is none.
- **PANEL-031** The waypoint text is "820/1834" (as Courseplay's own HUD) while driving, "--/1834" otherwise, and
  "--/--" without a course.
- **PANEL-032** The finish time is the game's clock when the course will be done: Courseplay's remaining time
  ("1h:23m", "12m:5s", "45s") is real seconds, the clock runs at the game's time scale, so the time of day plus
  seconds times the time scale, past midnight from 00:00 again, as "HH:MM". Without a time to read (or the
  game's clock) there is none.
- **PANEL-033** The progress line: a bar filled to the done part and "N%", then " · 820/1834" while driving, then
  " · <time> left · done HH:MM" while there is time left and the course isn't done. With a name (another vehicle,
  the combine) the name is in front of the bar, taking at most 35 % of the width.

## Messages
- **PANEL-040** A message (what a button did) shows under the content for 6 seconds, wrapped to the panel's width
  in at most 4 lines (the last one cut short); an error in red, otherwise muted.

## Open and close
- **PANEL-050** Opening or closing the panel ends dragging, closes an open list, ends moving the map and the clear
  question; closing it, or deleting it, gives the keys back to the game (KEYS-010).
- **PANEL-051** The mouse is over the panel only while it is open and inside its box; it hovers the panel only
  while the mouse cursor is shown. A closed panel takes no mouse input, and clicks need the mouse cursor shown.

## Setting rows
- **PANEL-060** A setting row is the setting's title, its value and the - and + buttons, which go to the setting's
  previous and next value. A disabled setting has no buttons and shows its value muted (or a text in its place,
  as "automatic").
- **PANEL-061** A row whose setting has 2 to 60 values opens a list of them with a click on the value, the current
  one highlighted: 9 shown at once, scrolled so the current one is the third, the mouse wheel scrolls it. A click
  on an option sets it and closes the list; a click elsewhere, or on the value again, closes it. The list closes
  when its row isn't drawn any more.
- **PANEL-062** While a helper drives the vehicle only live rows (the ones Courseplay lets change while driving,
  as the tool and lane offsets) can be changed; the others are drawn muted and take no click.
- **PANEL-063** A tab shows at most so many rows at once (Course 7, Team 4, Settings 12); the mouse wheel over
  them scrolls the others in, a thin bar shows where, and scrolling closes an open list.
- **PANEL-064** A value too wide for its place is drawn smaller, down to three quarters of the text size, and
  then cut short.
- **PANEL-065** A section heading row is its title in green, without buttons.

## Switches
- **PANEL-070** A switch shows its options side by side, the selected one highlighted and without a click; a
  click on another selects it. A disabled switch takes no click. A switch for a Courseplay setting shows the
  setting's values (with its texts, or shorter ones per value) and sets the value clicked; it is disabled while
  the setting is.

## Saved choices
- **PANEL-080** The player's choices are saved with Courseplay's user settings under `ModernHud`: the place
  (`#posX`, `#posTop`, only once the panel was moved), `#minimized`, `#startOnArrival` and `#showMap`. Read back
  with the defaults: not minimized, start on arrival, map shown, the default place.

## Look
- **PANEL-090** The panel's look (round corners, shadow, accent line, spacing, colors of hover and selection)
  matches the CourseCorrect design on screen. [manual]
