# Ragged ground, round 2 (10 Dec 2026, late)

**Simulation only.** These are counts and fixes on the generated campus's painted ground (`tools/campus_paint.py`).
None of them is a measurement of the real campus. The follow-up of `../2026-12-10-campus-surfaces/`, which left
the paving the paint draws from the photo's outline, and the lawn islands it leaves, as they were.

## What was unsure, and what is now

Both builds are scratch builds (`scripts/build.sh`): `tools/gen_campus.py --world <scratch>`, with the graph and the
map written to scratch too. The scan is `../2026-12-10-campus-surfaces/scripts/doubt3.py`. It counts what a 1 m
opening and closing of the painted paving changes, leaving out the kerb band (0.75 m), walk lines (3 m) and site
patches.

| | main (cf5054b) | this branch |
|---|---|---|
| ragged paving off walks and kerbs | 94 places, 1,360 m² | **81 places, 1,018 m²** |
| paving islands on lawn | 9, 92 m² | 8, 64 m² |
| lawn islands in shadow (photo cannot tell) | 16, 973 m² | 16, 973 m² |
| slivers along walls (paving / lawn) | 16, 81 m² / 17, 82 m² | the same |
| lidar tree trunks | 362 | 355 |

The campus-surfaces report counted 102 places and 1,386 m² on the main of that afternoon. Main has changed since,
so the scan was run again on cf5054b.

Every one of the 94 places now has a verdict (`measurements.json`, `ragged_by_verdict` and `places`). They were
taken largest first and nearest the route first. Edges were read as brightness profiles (medians over stretches,
`tools/campus_photo_profile.py` and `../2026-12-10-campus-surfaces/scripts/prof.py`), never by eye. Street View was
used only to say what a strip is (`worlds_src/street_view/ground_2026-12-10_round2.yaml`, gr2-01 to gr2-04).

| verdict | places | m² before → after |
|---|---|---|
| fixed with a site patch (Woodmar west sidewalk, Lawshe Hall's east-door walk, 173rd Street, the beds south of Gyte) | 13 | 324.6 → 0 |
| real, kept (plaza beds, a T pad, a fork, a driveway) | 14 | 147.8 → 130.4 |
| cannot tell (shade or tree crowns on the photo) | 12 | 165.7 → 165.7 |
| left as painted (a yard of sheds and garden plots, 290 to 350 m from the route) | 6 | 75.2 → 75.2 |
| at an edge of the photo (the 15 cm picture's seam, the 50 cm picture's south edge) or of a house block | 4 | 42.3 → 42.3 |
| handed over: street, kerb and car-park edges | 40 | 493.7 → 493.7 |
| handed over: walk lines | 2 | 24.0 → 24.0 |
| handed over: building outlines | 3 | 86.4 → 86.4 |

The place nearest the route that is still flagged is the seam where the 15 cm picture meets the 50 cm one, 37.5 m
from the route. After it come a real fork (54 m) and a real T pad (69 m).

## What changed (`worlds_src/pnw_hammond_extra.yaml`)

- **Woodmar Avenue's west sidewalk south of the jog: "piece 1 of 3" corrected in place.** It lay at x = -180.4, on
  the front lawns, about 10 m west of the street. The 10 Dec scan searched only x -184.5 to -177.5, and Street View
  gv-07 was taken north of the jog. Read across the whole side (x -184 to -164), the only line runs beside the
  street. Its middle is at x = -170.4 in 8 of 8 windows, and in 30 of 31 clear 5 m stretches from y = -251 to -58
  (rms 0.11 m). It bends with the street to x = -180.0 at 173rd Street, and west with the jog to x = -177.7 at
  y = -10. Its width is 1.6 m ± 0.3: the median of the sunlit stretches times 1.12, the 10 Dec calibration
  (`woodmar_profile.json`). The piece keeps its name and its place in the list.
  - Street View Jun 2024 (gr2-01) shows a curb, a lawn strip, a concrete sidewalk, then front lawns, and nothing
    further west.
  - The old strip is now lawn: 71 of its 3,330 cells stay paving, where the west ends of driveways and a car pad
    cross it, painted from the photo as on main.
  - The new strip is paving in 6,426 of its 6,493 cells (5,103 on main).
  - Outside both shapes, 4.9 m² turned to paving and 3.2 m² to lawn. These are single cells and one-row runs on
    driveway edges that join the sidewalk. The paint straightens each connected paving outline to runs within 0.2 m
    (`tools/campus_paint.py`), so a changed outline moves its straightened edge by a cell.
  - The 213 cells that changed between the first version of this branch (a lawn patch over the piece) and the final
    one are the same effect: that lawn patch had cut the driveways where they cross x = -180.4.
- **The walk from the main walk to Lawshe Hall's east door.** The paint had stopped it 2.3 m short of the wall, at a
  tree's shadow. Edges y = -124.40 and -126.80 on the 15 cm picture, reaching the moved outline (D-021).
- **173rd Street's north sidewalk from the east campus drive to x = 80**, meeting the 10 Dec piece.
- **Four lawn and planting-bed patches south of Gyte**, where the paint grew blobs out of a walk under shade trees.
  Street View Jul 2011 (gr2-02) shows lawn and beds, no paving. The shade trees stay.
- **The strip along the 169th St. Parking Garage's east wall.** Moving the outline onto the lidar (D-021) uncovered
  it, and the paint drew it as a 12 m paving island. On the photo it is a bright strip 3.8 m wide, up to the walk;
  the lidar puts it at ground level.
- **Seven tree trunks north of Gyte dropped.** The 2018 lidar has a flat roof there, 6 m up with 9 m rooftop units,
  over x -106 to -47, y 139.5 to 169. Street View Jul 2011 (gr2-04) shows a two-storey brick building. The 2023
  aerial shows lawn crossed by new walks, so the building came down between the two. `tools/campus_lidar.py` had
  taken seven trunks from the old roof's edges. Three lawn patches on the painted lawn drop them and change nothing
  else.

Unchanged:
- the route (`route_sulb_calumet.json`, byte-identical);
- the committed graph (identical to the built one);
- the ground levels (`levels.npz`, 0 cells);
- the truth file, apart from the seven trunks;
- walk lines over lawn (`tools/campus_surface.py lines`, identical).

The Founders Plaza curb ramp is the generator's carve in `tools/campus_ground.py`, which the kerbs work owns. Nothing
here touches it.

`before_after.jpg` shows the 2023 aerial at 50 cm, the paint on main, and the paint on this branch.

## Checks (on the final commit, scratch builds)

- `tests/campus_ground_look_check.py`: all pass.
- `tests/campus_walk_lines_check.py --share <scratch>`: all pass. The committed graph is the built one.
- `tools/unity_look/build_all.py --out <scratch> --work <scratch>`: every layer and every layer check passes (see the
  log entry). The Unity files in `unity/com.pnw.campus-sim/Campus/` are not rebuilt here; that happens once, after
  the merges.
- Not checked: the cart on any of this. No Unity drive test exists yet, so nothing here says how the cart drives.

## D-021: slivers along the moved walls

Before D-021 (f765bca) there were 20 paving slivers (101 m²) and 17 lawn slivers (92 m²) along walls. On main there
are 16 (81 m²) and 17 (82 m²), so moving the outlines removed more slivers than it made.
- The new ones, at the north walls of Police, Powers, Potter and the Classroom Office Building, lie in shadow or in
  gaps between adjoining buildings. None is clearly wrong.
- The sliver at Lawshe Hall's west canopy is the walk under the canopy.
- D-021 also opened the Lawshe east-door gap and the garage's east strip (both fixed above). It added two lawn
  islands in deep shadow at the Classroom Office Building, (-126.6, 328.7) and (-96.5, 238.6), which stay
  "cannot tell".

## For the next round

Each of these belongs to another session's files. None of them was changed here.

- **Streets and kerbs** (`ground:`, the car-surface mask, `tools/campus_ground.py`):
  - Wicker Avenue reads 11.1 m curb to curb on the photo (x 221.6 to 232.7), against the model's ~8.5 m
    (222.5 to 231). Nine places.
  - 169th Street at the 50 cm picture's north edge: a concrete street north of y ≈ 435.5, its sidewalk peak at
    y 433.2 to 434.5. Nine places.
  - The north drive's road edges. Three places.
  - The south-east roads and car parks. Nine places.
  - Other car-park edges. Four places. West of the Lawshe walk the car park's edge is at x = -146.0 on the 15 cm
    picture (y -127 to -91), against the model's -145.5, which leaves a 0.5 m lawn sliver beyond the curb band.
  - The drive beside the Fitness Center. Two places.
  - The north-west drive's curve. Four places.
- **Walk lines** (`path_corrections`): Woodmar Avenue's east sidewalk north of y = 205 reads 1.6 m wide with its
  middle at x = -162.2 (edges -163.0 and -161.4, y 265 to 290). Its walk line runs at x = -163.45, 1.2 m west of
  that.
- **Buildings**: the Fitness Center's roof on the photo reaches y ≈ -403.5, against an outline at -410.7. Three
  places.
- **Everyone using the 2018 lidar**: it is out of date north of Gyte (x -106 to -47, y 139.5 to 169). The building
  there came down before 2023. Links 335/336 and 925/926 cross its site on the 2023 lawn, which is right.
- **Not settled**:
  - The 16 lawn islands in deep shadow (973 m²): no profile can read them, and Street View was not opened for them
    in this round.
  - A curved light line on the lawn at (253, -377), 8 m², left as painted.

## Files

- `measurements.json`: the totals, the verdict of every place, and the Woodmar cell accounting.
- `woodmar_profile.json`: the Woodmar stretches.
- `before_after.jpg`: the before/after picture.
- `scripts/`:
  - `build.sh`: the scratch build;
  - `look.py` and `sheet.py`: photo and paint crops;
  - `slivers.py`: the wall slivers;
  - `strip2.py`: a strip patch from a middle line, cut 0.4 m short of car cells.

  The scan and profile scripts are in `../2026-12-10-campus-surfaces/scripts/`.
