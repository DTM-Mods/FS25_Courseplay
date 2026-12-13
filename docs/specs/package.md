# Package (PKG)
What makes this build DTM's: the version and the name in the mod list, the scripts and images DTM added, the texts
DTM added in every language file, and the places in Courseplay's own code that hand over to the panel.

## modDesc
- **PKG-001** `<version>` is `<upstream Courseplay version>-cc.<build>`: four numbers, then `-cc.` and a build
  number (8.1.0.3-cc.8). The build number keeps counting across upstream merges (8.1.0.3-cc.25 was followed by
  8.2.0.0-cc.26). The README's example version has the same form.
- **PKG-002** The author is `DTM Mods, Fennell (based on Courseplay by the Courseplay.devTeam)` and the English
  title is `CourseCorrect`.
- **PKG-003** modDesc loads `scripts/ai/CollisionGhost.lua` right before `scripts/ai/ProximityController.lua`, and
  `scripts/gui/hud/CpHudDraw.lua` then `scripts/gui/hud/CpModernHud.lua` after the classic HUD's files
  (`HudElements.lua`, `CpBaseHud.lua` and its pages), all of them files that exist.

## Shipped files
- **PKG-010** The panel's textures `img/hudArrow.dds`, `img/hudArrowTint.dds` and `img/hudCircle.dds` ship with
  the mod (DDS files git tracks).
- **PKG-011** Every text key the panel's scripts ask for (`CP_cc_...` and the other keys named in
  `CpModernHud.lua`, the helper job descriptions `CP_cc_info_<job>` among them) is in the English translation file.
- **PKG-012** Every text key DTM added to the English file (the panel's `CP_cc_` keys, the HUD style, drive
  through, automatic headlands, headland width, row overlap and When lifted settings, and the orchard scan's
  error texts `CP_error_plantation_` of ORCH-013) is in every translation file of the mod.
- **PKG-013** The unit tests of upstream (`scripts/test`, `scripts/courseGenerator/test`,
  `scripts/pathfinder/test`) are left out of the zip by `.modignore`.
- **PKG-014** Every text key DTM added (PKG-012) is in `config/MasterTranslations.xml`, from which upstream's
  tooling makes the language files, with the German and English texts that `translation_de.xml` and
  `translation_en.xml` have (runs of spaces and line breaks aside), so making the language files again from it
  keeps every DTM text.
- **PKG-015** The scripts DTM added (`CpHudDraw.lua`, `CpModernHud.lua`, `CollisionGhost.lua`) call no `pcall`
  or `xpcall`: GIANTS' mod checks reject them, and they hide errors (in AutoDrive's API, in Courseplay's plow
  controller) instead of showing them in the log.
- **PKG-016** Every `CP_cc_` text in the English file is one the panel uses: named in `CpModernHud.lua`, or a
  helper job's description `CP_cc_info_<job>` (PKG-011). No dead texts.

## Courseplay's hooks
- **PKG-020** Courseplay's user settings file registers, loads and saves the panel's own values next to the
  classic HUD's (see PANEL-080).
- **PKG-021** Every frame, Courseplay's update runs the panel's pending AutoDrive starts (AD-030) and gives the
  keys back when the panel doesn't need them (KEYS-011), also while no panel is open.
- **PKG-022** When the map is unloaded, the panel's drawing textures are deleted (DRAW-040).
