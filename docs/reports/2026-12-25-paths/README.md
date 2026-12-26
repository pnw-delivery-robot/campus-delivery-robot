# Can the cart roll on pavement from door to door? (2026-12-25)

Simulation only: this is about the campus model, not a site survey. The check is `tests/campus_paths_check.py`, version 1.0
(frozen: change the rules only with a new version number, and rerun the old build with it). It reads a finished build.

| | Before (292df66) | After |
| --- | --- | --- |
| Student Union to Calumet Hall: modelling faults | 0 | 0 |
| Student Union to Calumet Hall: real level changes | 8 | 9 |
| Whole campus: modelling faults | 111 | 52 |
| Whole campus: real level changes | 144 | 141 |
| Doors the pavement network reaches | 78 of 116 | 87 of 115 |
| Pairs of doors joined by pavement | 3003 of 6670 | 3741 of 6555 |
| The same without a step over 20 mm | 2353 | 3010 |

One Potter door left the count: the check now reads it as behind another door, in a walled yard. Private houses beside the
campus are counted apart (99 faults before, 84 after) and were not worked on.

![Before and after on the 2023 aerial](before_after.jpg)

Yellow and orange: edge of the modelled paving. Red: route graph. White: solid. Photo: IndianaMap 2023, 15 cm.

## Level changes on the route

Metres east and north in the campus frame. These are the model's heights (two flat levels, 1:12 ramps), **not measured on site**.
All 141 are in `levels.csv`; every finding with its id is in `before.json` and `after.json`.

| Where | What |
| --- | --- |
| (-69.4, -260.4) and (-66.6, -260.3) | 96 mm step at each side of the ramp, on the sidewalk that crosses it; the route itself goes down the ramp |
| (-65.4, -149.4) and (-65.4, -162.2) | 9.8 % over 2.3 m, on side links |
| (-68.0, -259.7) | 9.8 % over 1.5 m |
| (-73.4, -31.9) | 9.1 % over 2.3 m |
| (-68.0, -268.9) | 9.1 % over 2.3 m |
| (-67.5, 5.0) | 8.8 % over 2.1 m |
| (-68.0, -260.8) | 8.3 % over 0.9 m |

The cart's limits come from `params/cart.yaml`: 0.54 m wide, steps to 20 mm, slopes to 22 % on continuous torque.

## How far to trust the check

- Five faults planted in a copy of the data are all found, and a planted 40 mm lip is counted as real, not as a fault.
- By eye on the photo: about 5 of 20 random findings of the first draft were false, and the rules were corrected. Of 10
  random findings of the frozen version on the "before" build, none is clearly false and 1 lies in shadow too deep to tell.
  One person's eye, small samples: this does not show a rate near zero.
- What is left after the fixes holds more harmless findings: at least 4 of the 52 are right in the photo (three findings
  on one sign's concrete pad at (-137, 210), which does stand alone in the lawn, and a small pad at (340, 347)).

## Not fixed in the first round (see the second round below)

- Calumet Hall doors 01, 02, 03, 05 to 08: the hall opened after the photo. The crossing at x -68 follows the red warning
  strip on the 2023 photo; the plaza south of it is estimated. Both need a look on site.
- Asphalt that stops short of a wall (Gyte 11 and 12, Services 06 and 09, Anderson 01, Fitness 05, Schneider 04 and 05):
  car surfaces, worked on separately.
- Building colliders that shut a walk: Griffin 04, Powers 01, Porter 03 and 04, the shelter at (205, -442).
- No photo evidence (shadow or roof): Student Union 09 and 10, Nelson 01, Potter 04, Powers 08 and 14, Fitness 09,
  Peregrine 03, Schneider 02.
- Under roofs, some paving edges are estimated; each says ESTIMATED in `worlds_src/pnw_hammond_extra.yaml`.

## Second round (same day)

Same check, version 1.0, unchanged. "Before" is the merged branch (6125ada), rebuilt and rerun: the street rework that came in
after the table above had added faults, so it starts at 60, not 52. Simulation only.

| | First round | Merged branch (6125ada) | Second round |
| --- | --- | --- | --- |
| Whole campus: modelling faults | 52 | 60 | 27 |
| of them Calumet Hall doors, not worked on | 7 | 7 | 7 |
| Whole campus: real level changes | 141 | 141 | 133 |
| Doors the pavement network reaches | 87 of 115 | 83 of 115 | 101 of 117 |
| Pairs of doors joined by pavement | 3741 of 6555 | 3403 of 6555 | 5050 of 6786 |
| The same without a step over 20 mm | 3010 | 3004 | 4561 |
| Student Union to Calumet Hall: faults / real level changes | 0 / 9 | 0 / 9 | 0 / 9 |
| Private houses, not worked on: faults | 84 | 91 | 91 |

34 faults went and one came: (133, 150), a walk that ends 0.0 m from the parking garage's wall. The findings are in
`after_round2.json`, the 133 level changes in `levels_round2.csv`. The two steps beside the ramp near (-68, -260) are 54 mm in
the merged branch and here, 96 mm in the first round's build.

![Before and after, second round](before_after_round2.jpg)

What changed, each with its source in `worlds_src/pnw_hammond_extra.yaml` or the building's own part:

- Asphalt drawn up to the wall where the photo has it: Services 06 and 09, Gyte 11 and 12, Anderson 01, Fitness 05,
  Schneider 04 and 05 (its last 1.8 m are in shadow: ESTIMATED), Porter's north side.
- Porches people walk into are open at the ground: Griffin 04, Porter 03 and 04, Powers' west arcade and north porch.
- The "shelter" at (205, -442) was a guessed 7.5 x 6 m walled bin enclosure across the walk. The photo shows five bins and no
  wall, so the bins stand there now. A low fence that the photo does not resolve would be missing.
- Four walk ends that stopped beside their door or paving, the fork by the bins, the Fitness side walk's turn, and the
  walking lane at (-43, 134 to 177), which is paint on asphalt and no longer a raised walk.
- Paving drawn over lawn taken away, and lone pads kept.

**Eight of the faults became real steps, not free doors**: Anderson 01, Fitness 05, Gyte 11 and 12, Schneider 04 and 05,
Services 06 and 09 now have asphalt at the door and a 150 mm step up. The step comes from the model's two flat levels (road 0,
walks and floors 0.15 m); it was not seen on site and is probably wrong at some of them.

**A layer check was changed**: `tests/unity_look_landmarks_check.py` held a building's collision walls to its whole outline. It
now holds them to the outline less the porches that a part names with `kit.open_front`; those may take at most a fifth of the
footprint and must state a reason. Porter and Powers use it.

### The 20 findings left, beside Calumet Hall's seven

- **Look on site: no paving seen at the door.** Student Union 09 and 10, Fitness 09, Nelson 01, Schneider 02, Powers 08 and 14,
  Potter 04, Peregrine 03. The photo shows lawn at Nelson 01 and Fitness 09, shadow or roof at the others. They may be exits onto
  grass, which is right and no fault. No paving was invented for them.
- **Judged right or harmless on the photo** (one person's eye): both corners of the sign's pad at (-137, 210), the light well's
  kerb at (-114, 250), fenced yards at (114, 285), (118, 313) and (129, 250), the walk by a short slab at (-83, 209), the new one at
  (133, 150).
- **Known and small**: the garage's mulch bank read as paving at (126, 88) and (126, 92); paving inside Anderson's collider at
  (-69, 394).

Walks that still cross a kerb with no ramp to be seen, for the site visit: (-38.1, 280.5), and (-41.6, -519.8) and (399.8, 433.4)
at the edge of the photo. No ramp was added there.
