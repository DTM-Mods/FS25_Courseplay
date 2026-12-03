# Classic HUD look (CLASSIC)
DTM gave Courseplay's classic HUD (HUD style Classic) a new look: one dark panel with round corners, round icon
buttons in a toolbar, values on pills between arrow buttons, and long texts cut short. What it shows and does is
upstream's; these are the parts DTM changed.

## Colors
- **CLASSIC-001** HUD colors are written as screen colors (0-255, like a hex color) and converted to the linear
  values the engine takes: c/255/12.92 up to 0.04045 (of c/255), else ((c/255 + 0.055)/1.055)^2.4; the alpha is
  kept, 1 when not given.
- **CLASSIC-002** The palette: off 150,157,166; recorder 229,72,77; on 51,184,115 (also the header's accent);
  half on 240,180,41; white 236,238,240; background 18,21,25 at 0.9; secondary text 156,163,172; divider white at
  0.08; blue 77,163,255. Texts: 236,238,240 by default, 110,220,160 while hovered, 110,116,124 while disabled.
- **CLASSIC-003** A text element that is disabled is drawn in the disabled color (it used to read a field that
  was never set and stayed white).
- **CLASSIC-004** Behind the icons: a round icon button is white at 0.07 (the toolbar's buttons); the header's
  close and help buttons and a setting row's arrows are see-through (white at 0) until hovered (CLASSIC-013); the
  square behind the icon of a line's text button with an icon is 32,36,42.
- **CLASSIC-005** The header's right text, the field work page's time left and its waypoint progress are in the
  secondary text color, the selected job's name in the on color.

## Toolbar
- **CLASSIC-010** The round buttons in the vehicle name's row are 22 px with 4 px between them, counted from the
  row's right end: slot 1 start/stop and pause recording, slot 2 show course and record, slot 3 clear course and
  drive now, slot 4 reverse course. Slot n is (n - 1) * 26 px left of slot 1.
- **CLASSIC-011** The start/stop button's background is the on color while the driver runs, the default
  otherwise; its icon is always white.
- **CLASSIC-012** While recording, the record button has the recorder color as background with a white icon, and
  the pause button shows: in the half on color while paused, the off color otherwise. Not recording: default
  background, the icon in the recorder color, no pause button.
- **CLASSIC-013** An icon button lights up while the mouse is over it: its background color goes 30 % of the way
  to white and its alpha to the larger of its alpha and 0.1, plus 0.1.

## Texts and settings
- **CLASSIC-020** A text with a limit width that would be wider is cut short to fit, ending in "..."; without a
  limit, or when it fits, it stays whole. The copied course's name leaves room for two toolbar buttons.
- **CLASSIC-021** A setting row shows its value on a pill between a left and a right arrow button, sized for
  "-100.0 m"; the label is cut short before the pill. The arrows and the pill show only while the setting can be
  changed: not while it is disabled or hidden.
- **CLASSIC-022** The panel with round corners (10 px), the accent bar before the title, the dividers, the
  buttons' layout, and the room the vehicle name (four toolbar buttons) and the course name (80 px of waypoint
  progress) leave look as designed on screen. [manual]
