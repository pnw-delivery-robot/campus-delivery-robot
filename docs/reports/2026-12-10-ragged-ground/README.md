# Ragged ground, round 2 (10 Dec 2026, late) — simulation only

Work in progress: the log entry, STATUS and state.yaml are not updated yet.

Unsure ground on the painted campus surface (scan: `../2026-12-10-campus-surfaces/scripts/doubt3.py`), scratch builds of main cf5054b and this branch:

| | main | this branch |
|---|---|---|
| ragged paving off walks and kerbs | 94 places, 1,360 m² | 81, 1,018 m² |
| paving islands on lawn | 9, 92 m² | 8, 64 m² |
| lawn islands in shadow (cannot tell) | 16, 973 m² | 16, 973 m² (unchanged) |
| lidar tree trunks | 362 | 355 (7 trunks from a demolished roof dropped) |

Every one of the 94 places has a verdict in `measurements.json` (fixed, real and kept, cannot tell, or handed over to the streets, walks or buildings work).
Fixed with site patches in `worlds_src/pnw_hammond_extra.yaml` ("10 Dec, round 2"):
- Woodmar Avenue's west sidewalk south of the jog: the earlier piece lay on the front lawns, so it is now lawn, and the sidewalk next to the street is drawn.
- The walk to Lawshe Hall's east door.
- 173rd Street's north sidewalk, x 66 to 80.
- Four planting beds south of Gyte.
- The strip along the parking garage's east wall that D-021 uncovered.
- Seven phantom lidar trees on the lawn north of Gyte, where a building stood until after 2018.

The route, the committed graph and the ground levels are unchanged. On the scratch build these checks pass: `campus_ground_look_check` and `campus_walk_lines_check`, and walk lines over lawn are identical before and after. The `build_all.py` layer checks all passed one patch earlier and are being rerun.
The Street View notes are in `worlds_src/street_view/ground_2026-12-10_round2.yaml`. `before_after.jpg` shows the 2023 aerial, the paint before, and the paint after.
