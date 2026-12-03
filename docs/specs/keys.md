# Keys (KEYS)
While the mouse cursor is shown and over the panel, the panel takes the game's menu keys (as Courseplay's menus do:
Enter, Space, Backspace, Esc, X, C, Q / E and the arrows, as the player has them bound) in an input context of its
own, so they don't also drive. The game's key help shows what they do.

## Taking them
- **KEYS-001** The panel takes the keys while it is open for the vehicle the player sits in, the mouse cursor is
  shown, no game menu is open, and the mouse is over it or one of its lists or questions is open (a list, the clear
  or delete question, Call truck, the lane picker).
- **KEYS-002** Taking them: its own input context `CP_COURSECORRECT_PANEL` with the menu actions (accept,
  activate, cancel, extra 1 and 2, page back and forward, back, up/down, left/right) and Courseplay's mouse key
  and open/close HUD key, which keep working there. Only one panel has the keys at a time.

## Giving them back
- **KEYS-010** Giving them back: the game's context again, and the vehicle's own controls (camera, lights...)
  registered anew, so the camera still zooms.
- **KEYS-011** Every frame, also with the panel closed, the keys go back as soon as the panel doesn't want them
  any more; a context of the panel left over (under a menu) is closed once the menu is.
- **KEYS-012** The key help shows only the keys that do something now, with what they do.

## What they do
- **KEYS-020** Q and E (page back / forward) show the tab before or after, round from the last to the first;
  Backspace (back) is Courseplay's reset HUD (back to driving), unless the view uses it (Cancel, back to the
  list).
- **KEYS-021** Enter (accept) is the right button (Start, Stop, Start all, Clear in the question...); C (extra 2)
  the left one (New course, Fill lanes) or the next settings page; X (extra 1) More settings or the next group.
- **KEYS-022** In the setting rows: up and down select a row (skipping headings, scrolled into view with its
  heading), left and right change it, Space (activate) opens its list.
- **KEYS-023** In an open list: up and down move through it, Enter or Space picks, Backspace or Esc closes it.
- **KEYS-024** On the Saved tab: up and down select a row, X loads, Enter is Go, C saves, Esc deletes (asks
  first; then Esc and Backspace cancel), Space opens a folder or goes back to all folders.
- **KEYS-025** Esc (cancel) is Clear wherever the map's Clear chip shows (it asks first, COURSE-041); in the clear
  question, Call truck and the lane picker, Esc and Backspace are Cancel.
