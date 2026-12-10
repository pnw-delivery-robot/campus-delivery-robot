# The gap in 170th Street at the lidar's east edge (10 Dec 2026)

Simulation only: this changes where the campus model's road level is on a street next to the campus; it says
nothing about the real cart. Off the campus, not on any route.

![before and after, and the 2018 echo](before_after.jpg)

## What was wrong

The car-surface mask (`worlds_src/indiana/car_surface_2018.png`, made by `tools/campus_lidar.py`) drew 170th
Street as road level at x = 236 to 254 (4 m wide) and from x = 272 (9 m), with lawn in between: about 18 m of
lawn, 15 cm up, across a street the 2023 aerial shows.

## Why the mask missed it

Two causes, one after the other along the street (`measurements.json`, `by_x`; the street is y = 241 to 247):

| x (m) | lidar points per m² | single-return ground echo, whole street / middle 3 m | weak echo (< 22,000) in the middle 3 m |
|---|---|---|---|
| 234 to 242 | 0.50 | 19,440 / 19,080 | 93 % |
| 242 to 250 | 0.46 | 29,300 / 19,530 | 70 % |
| 250 to 256 | 0.50 | 28,100 / 23,770 | 50 % |
| 256 to 262 | 0.53 | 28,900 / 28,800 | 0 % |
| 262 to 272 | 0 | none | none |

1. **Not sparse points: the surface.** The density is the same 0.5 points per m² all along. In 2018 only a strip in
   the street's middle echoed weakly like asphalt, about 4 m wide, with strong echoes at both edges (which is why
   the west stretch is drawn only 4 m wide). That strip fades out between x = 250 and 256, and east of it the
   whole street echoes like concrete. Street View (May 2024, `worlds_src/street_view/streets_2026-12-10.yaml`,
   sw-03) shows one pale, coarse, worn paving there, the same west to the stop sign and east past x = 300; no
   joints seen, so concrete or chip seal; no raised curb, lawns and a driveway flush with it.
2. **Then no lidar, but still "covered".** The 12 lidar tiles end at x = 262.5. `car_surface` draws
   OpenStreetMap roads only outside `covered`, and `covered` is any 1 m cell whose 25 × 25 m window has a ground
   point in more than 5 % of its cells, which reaches about 9 m past the last point (to x = 271.5 here). Between
   x = 262.5 and 272 neither the lidar nor OpenStreetMap draws anything.

## The fix

`CONCRETE_STREETS` in `tools/campus_lidar.py` already draws a street from OpenStreetMap's line at a measured
width and middle, per stretch, on the 0.5 m cells. 170th Street gets one stretch: x = 250 to 274, 6.0 m wide, its
middle 0.4 m south of the line. The stretch overlaps both drawn neighbours, so it joins them.

- Width, from `tools/campus_street_width.py "170th Street"` over the whole street (the lidar step has 2 readings
  only and catches the lawn rise 11 m apart, not a curb): photo brightness 6.16 [5.49, 7.54] m, 13 stretches;
  saturation 6.04 [5.82, 7.36] m, 11 stretches.
- Middle: in this stretch 9 of 10 readings lie south of the line (medians -0.24 brightness, -0.58 saturation),
  where the 2018 asphalt strip west of it lies too.
- A street concrete only along part of its length stays in the asphalt width median and keeps its OpenStreetMap
  drawing outside the tiles (`WHOLLY_CONCRETE`). For 171st, 172nd and Woodmar nothing changes.

The rest of 170th is left as it was (see below).

## Checks (simulation only)

- **The mask:** one piece added, 464 cells of 0.5 m = 116 m², x = 250 to 272.5, y = 240.5 to 246.5; nothing
  removed. Re-running the tool on the commit before reproduced the committed files byte for byte, so the change
  is this alone.
- `worlds_src/pnw_hammond_trees.json`: byte-identical (1,135 trees). `lidar_measurements.json`: the new stretch
  in `concrete_street_width_m`; the curb-height sample has 40 fewer edge places (2,086 to 2,046), the share of
  edges with a step over 8 cm 0.34 to 0.35, the median step unchanged.
- `tools/gen_campus.py --world <scratch>/campus.sdf`, before and after: the committed route graph and map are
  byte-identical (not in this commit); the SULB to Calumet Hall route the same (356.2 m, the same 11 edges); 101
  curb ramps at the same places; 1,105 trees; raised boxes 3,519 to 3,517. The height grid differs in 465 cells,
  all 150 mm to 0 at x = 249.5 to 272.5, y = 240.5 to 246.5; the painted ground, turf and aerial textures change
  only within x = 248 to 274, y = 238 to 249.
- `tests/campus_ground_look_check.py`: all pass before and after. Road level dark 0.885 to 0.884 (50 cm
  picture) and 0.959 to 0.958 (15 cm, 1,643 to 1,636 samples): the check draws 20,000 random road-level cells
  with a fixed seed, so adding cells changes the draw everywhere. The new stretch itself is painted dark with
  light patches where the photo's paving is pale (209 dark, 111 light of 320), as the stretch east of x = 272.
- `tests/campus_walk_lines_check.py`: all pass, every number the same.
- `tools/unity_look/build_all.py` into a scratch folder (not the Unity project): every layer check passes (truth
  57, ground 26 of 26, buildings 14 of 14, props all). The open Unity project was not rebuilt.
- Not run: `tests/campus_curb_test.py` and the route drive. Gazebo is frozen (D-018).

## Found, not changed

- **The same margin leaves gaps in other streets** where they leave the tiles: Wicker Avenue at the north edge
  (x ≈ 224 to 230, y ≈ 338 to 346) and 173rd Street at the east edge (x ≈ 264 to 270, y ≈ -362 to -356), about
  10 m each, with no car surface on the line. Along the north and south edges OpenStreetMap maps 1,630 m² of car
  parks in the margin, of which 1,290 m² is not drawn (not looked at on the photo; the service drives there are
  mostly drawn from the photo, 570 of 763 m²). Making `covered` follow the points (say, within 3 m of one) would
  fill these, and would change those streets: not done here.
- **170th's width either side of the new stretch:** the west stretch (x = 236 to 250) is drawn 4 m, the 2018
  asphalt strip only, and the east stretch (from x = 272) 9 m, the default for a street with no measured width;
  the photo reads about 6 m along the whole street.
- 170th Street has no raised curb (sw-03), but the model puts a 15 cm curb along every car-surface edge, as on
  172nd Street.

## Files

- `before_after.jpg`: the 2023 aerial (IndianaMap, 50 cm, CC0) with the mask before and after, and the 2018
  lidar ground points by echo (USGS 3DEP, public domain).
- `measurements.json`: the echo along the street by x, the mask change, and the width tool's readings.
