# Path or grass: the simulator now knows which, and where its paths are not paths (8 Dec 2026)

Simulation inputs only.

Jih, 8 Dec: "find where some paths are not how 'human' walkable is. like, say, path and grass are merged, we
need that split and like parking lots everything should be like a replica of pnw."

## The split

A walk and the lawn beside it are the same height and the same collision mesh in the simulator. Only the
painted picture told them apart, and nothing could read the picture. Now:

- `tools/campus_paint.py` writes what each pixel is beside the picture it paints, from the same masks:
  lawn, pavement, car surface, paving at road level (`route_surface.png` at 7.5 cm, `aerial_surface.png` at
  25 cm). `surface_map_campus.jpg` shows the whole campus: 67 % lawn (building footprints included), 9.5 %
  pavement, 23 % car surface.
- `tools/campus_surface.py` (new) reads it: `at x,y`, `trace <file>` (what a recorded drive drove on),
  `lines` (the review below). Buildings the simulator has as solid blocks count as `building`.
- `tests/campus_route_drive.py` reports `metres_driven_on` and fails when more than 2 m of the drive is on
  lawn. Today: 308 m on pavement, 42 m on car surface (the walking lane on the service drive and the
  crossing at Calumet Hall), **0 m on lawn**.
- `tests/campus_walk_lines_check.py` fails when more than 5 m of walkway line on the route picture has
  lawn under it (0 m today), and lists every line that crosses a solid building.

This is a split in what the simulator knows, not yet in what the cart feels: lawn and pavement still have
the same grip and the same height. In `log/BLOCKERS.md`.

## The review: every walkway line on the campus, 9,444 m (`lines.txt`, `lines.json`)

| | Route picture (15 cm) | Whole campus |
|---|---|---|
| Line with lawn under it and 0.6 m either side | 0 m of 1,279 m | 56 m |
| Line inside a building that is a solid block | 29 m | 308 m, 14 stretches |

**Lines through solid buildings, 308 m.** Two kinds:

1. **Lawshe Hall's west front, 29 m** (x = -127, y -141 to -169). The walk along the west car park runs under
   the building's overhang there: Street View (Jul 2011) shows a covered drop-off walk on about 6 brick
   piers. The model has Lawshe Hall as one solid block, so the walk's line is inside a wall. Not built yet.
   It also means the fitted line there (PR #34) is less sure than it reported: beside a tall cream-coloured
   wall the photo shows the leaning wall face as a light strip, which the fit read as concrete.
2. **Peregrine Path north of the Student Union, about 280 m.** OpenStreetMap's "Peregrine Path" runs through
   the buildings (y 78 to 360): it is PNW's indoor way from building to building, with doors. Only Gyte's
   open ground floor is open in the model. The route graph has these links like any other, so a route
   planned north of the Student Union would send the cart through walls.

**Lawn under the line, 56 m, all outside the route picture:** 31 m on the Calumet Hall site's west edge (an
old car park's path; the site is a guess), 15 m east of the campus. Nothing on the delivery route.

**What this review cannot see.** The surface map is the painter's own reading of the 2023 photo, so a walk
the painter drew in the wrong place is "pavement" here too. Against the photo itself
(`tools/campus_walk_fit.py`), 92 m of line on the route picture have no concrete within 0.6 m, mostly under
bare trees; the longest are the Calumet Hall courtyard walk (18 m, a guess) and the walk from the Student
Union's south-west corner toward the plaza (11 m). Outside the route picture the photo is 50 cm: too coarse to
fit a walk or read a car park's edge. That is what stands between this and "a replica of PNW" for the rest
of the campus: a 15 cm photo of all of it (Indiana's, CC0), which only the browser can fetch.

## Checks (simulation only)

| Check | Result |
|---|---|
| `tests/campus_ground_look_check.py`, `campus_walk_lines_check.py`, `campus_buildings_check.py`, `campus_looks_check.py` | pass |
| `tests/campus_curb_test.py` | 6 of 6 (`curb_test.json`) |
| `tests/campus_route_drive.py --torque 2.26 --grip 0.5` | Calumet Hall reached in 419.7 s of simulated time; 308.1 m on pavement, 42.0 m on car surface, 0 m on lawn (`route_drive.json`) |
| `bash tests/ros_smoke.sh` | pass |
