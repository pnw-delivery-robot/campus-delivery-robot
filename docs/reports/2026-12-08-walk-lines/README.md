# Walkway lines put on their walkways (8 Dec 2026)

Simulation inputs only. Nothing here is a claim about the real cart.

## What was wrong

The simulator's walkways come from OpenStreetMap, where each walk is a line somebody drew by hand. The cart's
route follows those lines, the curb ramps are generated where a line crosses a kerb, and the painted ground
draws a walk around each line. Measured against the 2023 aerial photo (IndianaMap, 15 cm, CC0):

- the route's line ran along the **west edge** of the main walk south of the bell tower plaza for 180 m:
  the walk is 4.0 m wide (x -70.0 to -66.0), the line was at x = -69.7, 1.7 m from the middle;
- the line from the Student Union to the service drive lay 1.1 m north of its walk, so its curb ramp was
  beside the walk's end;
- 17 of the 19 straight walks the photo can measure were 0.3 to 1.7 m off (`walk_fit_before.json`,
  `fit_before.jpg`).

## What was done

`tools/campus_walk_fit.py` (new) reads where the photo shows concrete across every walkway line, every half
metre, joins stretches that run on in a straight line into one walk and fits **one straight line** to each
walk's middle. A walk that follows the campus grid gets one x or one y for its whole length. Each corner then
goes onto its walk's line, or to where two walks' lines cross. Jih, 8 Dec: "the paths are all straight and
same width".

34 corners moved, one corner added and the two corners moved by eye on 4 Dec corrected by 0.4 and 0.5 m
(`path_corrections` in `worlds_src/pnw_hammond_extra.yaml`, each with its walk's fitted line, width, number
of readings and scatter). Set by hand:

- Peregrine Path beside the service drive is one line x = -73.4 (painted lane x -74.3 to -72.2, the concrete
  walk south of it x -74.9 to -72.0);
- at the plaza the route goes east at y = -78.1 from that line to the main walk's line (x = -68.0), a right
  angle; the tool's own answer (where the north-east walk's line crosses) would have sent the cart 2.8 m
  north and back. The north-east walk gets a corner at its crossing instead.

| | before | after |
|---|---|---|
| Straight walks the photo can measure | 19 of 36 | 19 of 34 |
| Lines 0.25 m or more from the middle of their concrete | 17 | 0 |
| Worst on the route | 1.72 m | 0.07 m |
| Worst elsewhere | 1.39 m | 0.16 m |

Widths read off the photo: main walk 4.0 m; Peregrine Path beside the drive 2.9 m; the two walks to the car
park's access aisles 4.0 and 4.7 m; diagonals 2.0 to 2.7 m; the sidewalk north of Calumet Hall 1.6 m.
Accuracy of a fitted line: about 0.2 m (scatter of the readings 0.05 to 0.2 m).

## Pictures

- `before_after_main_walk.jpg`, `before_after_plaza.jpg`, `before_after_start.jpg`: the photo (left) beside the
  painted ground (right), walkway lines blue, the route red, curb ramps magenta, the model's curb yellow.
- `before_after_eye_level.jpg`: the simulator from 2.15 m above the route's line, looking along it.
- `fit_before.jpg`: the tool's own pictures. Red: the line as it was. Green: the fitted middle (dots) and edges.

## The route graph

`graph_changes.json`. 32 points moved by at most 2.0 m, 46 links changed length by at most 2.0 m. **No id
changed**: same 279 points, same 666 links. For Andre: edge costs keyed by id still apply; lengths in the
file are the new ones.

The committed `cart_navigation/graphs/pnw_hammond.geojson` had not been regenerated since 2 Dec: it was
missing the two corners moved on 4 Dec (points 114 and 277, 6.6 m and 1.2 m). The simulator was not
affected (the build makes its own copy), but anyone reading the committed file got the old corners.
`tests/campus_walk_lines_check.py` now fails when the committed graph is not the built one.

## Checks (simulation only)

| Check | Result |
|---|---|
| `tests/campus_walk_lines_check.py` (new, in CI) | pass: 19 walks measured, worst 0.07 m on the route, 0.16 m elsewhere; committed graph is the built one (`walk_lines_check.json`) |
| `tests/campus_ground_look_check.py` | pass; the photo shows concrete under 92.9 % of the route's raised length; of the 20.5 m it does not, 18 m is the Calumet Hall site (a car park in 2023) (`ground_look_check.json`) |
| `tests/campus_buildings_check.py`, `tests/campus_looks_check.py` | pass |
| `tests/campus_curb_test.py` | 6 of 6: four curbs stop the cart, two ramps let it up (`curb_test.json`) |
| `tests/campus_route_drive.py --torque 2.26 --grip 0.5` | Calumet Hall reached in 419.9 s of simulated time (420.2 s before); furthest from the line 0.97 m (1.23 m), mean 0.16 m (0.18 m) (`route_drive.json`) |
| `bash tests/ros_smoke.sh` | pass |

## What this does not cover

- 15 of the 34 walks are not measured: under a roof, in a building's shadow, on a paved place wider than
  7.5 m (the plaza, the bell tower walk), or too short. Their lines stay where they were. Two of them are on
  the route: the crossing of the plaza (paved all over) and the walk into Calumet Hall's courtyard, which did
  not exist in 2023 and is a guess.
- Only the route picture is 15 cm (x -150 to -30, y -335 to 35). The rest of the campus has a 50 cm photo, too
  coarse for a 2 m walk. Walks that leave the picture keep their old corners beyond it, so two of them bend
  by about 1 m at the picture's edge.
- The fit reads paint and concrete alike: the yellow lane on the service drive counts as a walk.
- The photo is from early spring 2023. A walk rebuilt since then is wrong here.
- The curb ramps are still generated (1:12, where a line crosses a kerb). They moved with their lines; none
  was checked against a real ramp in this change.
