# Unsure ground checked in Street View and fixed at its source (10 Dec 2026)

Simulation only: this changes what the campus model's ground is and looks like; it says nothing about the real
cart. Jih: "keep going around campus through google maps and fix the blurred and unsured floors, grass patches
and rough places".

## How the places were found

The ground is three things in the model: lawn, pavement (both raised), car surface (road level). Pavement comes
from the 2023 aerial photo where it is light and colourless (`tools/campus_paint.py`), car surfaces from the
2018 lidar's weak asphalt echo (`tools/campus_lidar.py`). A scan of the painted surface map for what looks
unsure found, campus-wide:

| Kind | Places | m² |
|---|---|---|
| paving alone on a lawn (not touching a walk line, a car surface or a building) | 17 | 1,062 |
| lawn alone in paving | 292 | 11,994 |
| ragged paving edges (what a 1 m opening and closing of the paving changes) | 362 | 15,393 |

Each kind was looked at on the photo. The lawn in paving was nearly all real (car-park islands, the strip
between a sidewalk and the curb); the 14 that lie in shadow, where the photo cannot tell, were the ones worth a
Street View look. Five places were opened in Street View (`worlds_src/street_view/ground_2026-12-10.yaml`,
gv-01 to gv-05): three agree with the model, two did not.

## What was wrong and what changed

1. **Ontario Avenue was a lawn with pits in it** (gv-01, May 2024: a jointed concrete street with curbs). The
   lidar tells asphalt by its weak echo; a concrete street echoes like a sidewalk, so the car-surface mask found
   only pieces of it: 15 cm deep road-level holes in a lawn, 385 m long. 171st, 172nd and Woodmar are concrete
   too and are drawn from OpenStreetMap in `tools/campus_lidar.py`; adding Ontario to that list would also change
   their width (it is the median of the asphalt streets, and Ontario's own 5.5 m reading is one of them).
   Fixed instead by a site patch of a new material, `street` (`tools/campus_ground.py` `ROAD_LEVEL`): road
   level, drawn like every other street. Edges from the photo: x = 125.0 to 132.0 (medians of 63 stretches of
   5 m, quartiles 125 to 126 and 131 to 132.75, +/- 0.5 m), centred on OpenStreetMap's line.
2. **Bare soil drawn as a concrete patch** south of 173rd Street (gv-04, May 2024: worn soil in a lawn, no
   paving): a `grass` site patch over it.
3. **House roofs and driveways drawn as concrete patches.** Within 30 m of a campus building or car park the
   paint trusts the photo to show paving; next to the campus that is houses, which the model does not have.
   New `house_blocks` in `worlds_src/pnw_hammond_extra.yaml` (five rectangles between streets, none holding a
   campus building, car park or walkway line): inside them only streets and mapped walkways are drawn, as
   further from the campus (`tools/campus_paint.py` `houses`).

After the fixes: 13 places of paving alone on a lawn, 172 m² (from 1,062). What is left is real (a pad with a
bench west of a building, paving along a wall) or houses north of 170th Street. `before_after.jpg` shows the
three areas: the 2023 aerial, the model's ground before and after.

## Checks (simulation only)

- Generated with `tools/gen_campus.py` into a scratch folder: the SULB to Calumet Hall route, the route graph and
  map, the 101 curb ramps and the 1,100 trees are unchanged. Ontario Avenue at road level along its whole length.
- `tests/campus_ground_look_check.py` (on the scratch build): all pass. Road level on the 50 cm picture is 0.882
  dark (0.80 needed; 0.888 before: the photo's own light concrete shows through on Ontario, as on the other
  concrete streets).
- `tests/campus_walk_lines_check.py`: all pass, unchanged (route walks within 0.07 m, 40 m of line over lawn,
  20.5 m on unmarked links).
- `tools/unity_look/build_all.py` into a scratch folder (not the Unity project): every layer check passes (truth
  26/26, ground 14/14, buildings, props). Unity's pavement 52,677 -> 48,643 m², lawn 393,008 -> 395,719 m²,
  curb faces 14,291 -> 13,527 segments (the pits' edges became two straight curbs). The open Unity project was
  not rebuilt.

## Not done

- Ragged paving edges on the campus itself (plazas and car-park verges drawn from the photo's outline), and the
  lawn islands in paving: looked at, mostly real, left.
- Small road-level bits beside Ontario's east curb (driveways or an alley the lidar read as asphalt, 3 to 32 m²
  each) and the 172nd Street junction: left as the lidar has them.
- The sidewalks along Ontario Avenue and the west side of Woodmar Avenue are not in OpenStreetMap, so the model
  has lawn there.
- Planting and mulch beds are lawn in the model: it has only lawn, pavement and car surfaces.
- Gazebo curb test and route drive: not run, the simulator is frozen (D-018); no walkway line or ramp moved.
