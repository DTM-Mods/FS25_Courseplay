# Specs

What DTM's fork of Courseplay must do, as numbered requirements. This repository is a fork: the specs cover only
what DTM added on top of upstream Courseplay (the CourseCorrect panel, the classic HUD's new look, drive through
what blocks the helper, harvesters that never unload into a harvester, automatic headlands, row overlap, keep
implements running in turns, the bale finder changes, Courseplay's starts on a dedicated server, the drive back to the starting
point, upstream's orchard fix and the build itself). Upstream's own behavior is upstream's
to specify. The offline tests in `tests/` name the IDs they check (`python tests/run_all.py`); `spec_coverage.py`
lists the requirements no test covers (DTM-Mods/.github, `ci/README.md`, section "Specs"), and the CI build runs it
with `spec-check: report`, as every fork does.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**PANEL-012**~~ Retired in 8.1.0.3-cc.9, replaced by PANEL-031.`); its number is never
used again.

| File | Area | IDs |
|------|------|-----|
| [package.md](package.md) | modDesc, version, shipped files, texts in every language, Courseplay's hooks for the panel | `PKG-` |
| [style.md](style.md) | The HUD style global setting: the CourseCorrect panel or the classic HUD | `STYLE-` |
| [classic.md](classic.md) | The classic HUD's new look: colors, toolbar buttons, cut texts, setting pills | `CLASSIC-` |
| [draw.md](draw.md) | Drawing the panel and its course map (CpHudDraw) | `DRAW-` |
| [panel.md](panel.md) | The panel's frame: header, status, tabs, position, minimize, messages, setting rows, lists | `PANEL-` |
| [course.md](course.md) | The Course tab: the course on the map, its information and settings, Start, the helper jobs, the minimized panel | `COURSE-` |
| [autodrive.md](autodrive.md) | Start away from the field with AutoDrive, unloaders and their combine, Call truck, Call unloader | `AD-` |
| [fleet.md](fleet.md) | The Fleet tab and another vehicle's course on the panel | `FLEET-` |
| [team.md](team.md) | The Team tab: several vehicles on one field, lanes, Fill lanes, Start all | `TEAM-` |
| [saved.md](saved.md) | The Saved tab: saved courses, the ones on this field, Load, Go, Save, folders | `SAVED-` |
| [settings.md](settings.md) | The Settings tab: Courseplay's settings pages in the panel | `PSET-` |
| [keys.md](keys.md) | The keys the panel takes while the mouse is over it | `KEYS-` |
| [ghost.md](ghost.md) | Drive through what blocks the helper, an unloading pipe caught on something, harvesters within 10 m drive through each other | `GHOST-` |
| [pipe.md](pipe.md) | Harvesters never unload into a harvester | `PIPE-` |
| [generator.md](generator.md) | Course generator: automatic headlands, row overlap, new courses from the first waypoint, settings out of expert mode | `GEN-` |
| [keeprunning.md](keeprunning.md) | When lifted: keep running (implements stay on in turns) | `KEEP-` |
| [bales.md](bales.md) | The bale finder: stay on the field, stuck at a bale, wrap while driving on | `BALE-` |
| [server.md](server.md) | Courseplay's starts (AutoDrive's hand-over) on a dedicated server | `SRV-` |
| [return.md](return.md) | Return to starting point: the drive back in pieces of at most 50 m | `RET-` |
| [orchard.md](orchard.md) | Orchard courses: vineyard and plantation rows, scan errors, vine turns (upstream's orchard fix) | `ORCH-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, plow; cover crop, not `catch crop`):
the spec check reports British spellings and terms. Upstream's own texts stay as upstream wrote them (they would
conflict on every upstream merge), so the check still finds a few British words there.
