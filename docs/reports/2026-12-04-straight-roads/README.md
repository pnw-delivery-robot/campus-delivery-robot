# Roads where the asphalt is, with straight edges

SIMULATION ONLY. This one changes the ground the cart drives on, not only its looks.

## Why

Jih, 4 Dec, on the repainted ground: "your roads are wrong use google maps for these dont use satelite, use
the walking around campus thing. some lines are not straight / make sense since diagonals are diagonals,
also, pic one destroys the walkpath and car. Use common sense like it looks like a walk path and a car path.
not grass".

He was right on all three counts:

1. **The car surfaces were in the wrong place.** They came from the 2018 lidar on a 0.5 m grid made from 1 m
   cells. On the diagonal drive south-west of the Student Union the grid's south-east edge was 1.5 m inside
   the real asphalt, and the car park east of Peregrine Path stopped 6 m short of its real kerb. The repaint
   coloured everything outside the grid green, so real asphalt and the kerb beside it turned into lawn.
2. **Diagonals were staircases**, in the picture and in the curb itself (0.5 m blocks).
3. **The kerb strip along the drive was painted as grass.** It is concrete.

## What changed

| | Before | Now |
|---|---|---|
| Where car surfaces end, along the route | 2018 lidar grid | outlines traced from the 15 cm aerial photo of 2023 (`tools/campus_roads.py` -> `worlds_src/indiana/car_outline_2023_route.json`, 3 outlines, 244 corners), then site patches as before |
| Elsewhere on campus | 2018 grid | 2018 grid (no 15 cm photo there) |
| The curb's shape | faces along 0.5 m cells | cut where a smoothed field crosses one half (marching squares between cell centres, smoothed over 0.5 m): straight lines, corners with a kerb's radius. Collision mesh and visual mesh are cut the same way |
| Walkway edges in the picture | the photo's pixels | outlines smoothed over 0.25 m and simplified to straight runs within 0.2 m |
| Along every car surface | lawn | a 0.4 m concrete band: the curb's top |

How the tracing decides (in the tool's own header too): the 2018 grid still says which areas are car
surfaces. Within 2 m of a 2018 edge a pixel is car surface if it is asphalt-grey, not if it is lawn or
concrete, unchanged if it is paint, a parked vehicle or deep shadow. Plain asphalt that joins a known car
surface extends it by up to 12 m. Building outlines plus 3 m are never asphalt. Outlines are smoothed over
0.5 m and simplified to straight runs within 0.6 m.

## About "use the walk-around view, not satellite"

I looked (built-in browser, four views, notes in `worlds_src/street_view/roads_check_2026-12-04.yaml`), and it
cannot do this job on its own, for two reasons:

- **Google's walk-around pictures on the campus paths are from July 2011.** At (-74, -40), the place in Jih's
  picture one, the 2011 view shows an asphalt drive with the yellow ladder lane, lawn right beside it and no
  sidewalk. The 2023 aerial shows a concrete walk there and the drive bending away with a concrete kerb on
  both sides: the path was rebuilt (the bell tower went up in 2021-22). Following the 2011 view would rebuild
  a layout that is gone.
- **A street-level picture gives kinds, not positions**: it says "sidewalk directly along the drive", it does
  not say where the edge is to half a metre. The aerial does.

So the split is: Street View for what a strip is, the 2023 aerial for where it is, and Jih on site for what
changed since. Where the two could be compared (the drive's east kerb, the sidewalk along the drive at Calumet
Hall, Peregrine Path south of Lawshe) they agree.

## Pictures

Top: the photo as it lay on the ground until this morning. Bottom: now. Same camera.

| File | View |
|---|---|
| `before_after_peregrine_path.jpg` | Jih's picture one: eye level beside the diagonal drive, looking south |
| `before_after_plaza_above.jpg` | the plaza, the bell tower pad and the drive |
| `before_after_route_above.jpg` | from above the Student Union, looking down the route |
| `before_after_walk_start.jpg` | the drive west of the Student Union |
| `before_after_south_lot.jpg` | the east car park and Peregrine Path beside it |
| `before_after_calumet.jpg` | the drive and the crossing in front of Calumet Hall |
| `outlines_over_photo_north.jpg`, `..._south.jpg` | the traced outlines (blue, cyan edge) over the 2023 photo; red is the 2018 grid, smoothed |

## Numbers (simulation only)

| Check | Result | File |
|---|---|---|
| Diagonal drive, how far each curb line strays from a straight line over 28 m (built curb mesh) | 0.07 m rms / 0.18 m max on the north-west side, 0.004 m / 0.011 m on the south-east; width 6.4 m. Limits in the check: 0.1 m rms, 0.25 m max | `ground_look_check.json` |
| Road level is dark, lawn is green in the picture | 97.7 % dark on the route picture, never green; lawn 100 % green | `ground_look_check.json` |
| Route on painted walkway | 86.2 % of its raised length; 42 m not (the walkway line at Calumet Hall, see below) | `ground_look_check.json` |
| Levels changed against this morning | 6,796 of 2.3 million cells: 1,278 m2 more road, 421 m2 more raised ground. On the route 17 of 721 samples: three curb ramps moved by 1 to 2 m (at the Student Union walk, at y = -33, at Calumet Hall) | |
| Curb ramps on the campus | 99 (102 before) | |
| Route | unchanged: same 11 edges, 363.9 m | |
| `tests/campus_curb_test.py` | 6/6: stopped 0.09 to 0.11 m short of the curb face from four directions, climbed two ramps | `curb_test.json` |
| `tests/campus_route_drive.py` (physics only) | reaches Calumet Hall in 427.6 s of simulated time, as before; 375 s of real time | `route_drive.json` |
| `tests/campus_drop_test.py --ai false` | 4/4: front tyre stops 0.44 and 0.52 m before the edge, two ramps driven down | `drop_test_without_ai.json` |
| `tests/campus_covered_walkway_test.py` | 4/4, including 26 m down the walking lane of the service drive | `covered_walkway.json` |
| `tests/campus_buildings_check.py`, `bash tests/ros_smoke.sh` | pass | |

Not rerun: the furniture test (20 minutes or more; it does not stand on a curb) and the perception evaluation.

Run times (second pass): the first version cut the road-level sheet along the curb too and drew curb faces on both sides
(173,000 visual triangles); the drop test took 16 minutes with it and the covered-walkway test 29. With road
level as one sheet and one-sided curb faces (87,000 visual triangles; 47,000 before today) the drop test takes
9 minutes. The covered-walkway test was not timed again with the slimmer meshes; it passed with the fat ones,
and the collision mesh is the same in both.

## Third pass, same day: the service drive as Jih drew it

Jih, with a Street View frame and a sketch: "you got the wall right, that is pure asphalt since there is a
transition between peregrine path walkable to asphalt car drivable. then there is a yellow square to indicate
human path. ... its like, straight but there is an extra bit of concrete so just for the wall. and its a
square. its like, how it is drawn on paint. a lot of these constructions are straight, diagonals and squigles".

That answered the open question (the lane is paint on asphalt, not a concrete sidewalk) and showed what the
tracing had got wrong here: wobbly edges under the wall's shadow, and no pad. This stretch is now drawn by hand
with straight lines, read off the 15 cm aerial (+/- 0.3 m), as five site patches in `pnw_hammond_extra.yaml`:

| Thing | Where (campus metres) | Source |
|---|---|---|
| Drive, asphalt, straight, a dead end at the north | x -74.4 to -68.3, y -18.5 to 23.4 | aerial; asphalt: Jih |
| Yellow walking lane painted on it | x -74.3 to -72.2, y -30.7 to 23.3, cross lines every 1.53 m | Jih; Street View Jul 2011; aerial |
| Pad between the lane and the wall, concrete, at road level | x -76.55 to -74.4, y -13.3 to 8.3 | Jih ("an extra bit of concrete just for the wall ... a square"); aerial |
| Wall | x -76.7, y -13.2 to 8.3 (21.5 m; it was 23.7 m at x -77.0) | aerial at higher zoom; Jih: "you got the wall right" |
| Concrete walk turns into the asphalt drive | y 23.4 at the north, y -31 at the south | Jih; aerial |
| Mouth of the diagonal drive | straight kerb lines from (-74.4, -18.2) and (-68.3, -21.6) to x = -79 | aerial |

New in the tools: a site-patch material `concrete_at_road_level`, `markings:` (the ladder lane is drawn as
yellow lines in the ground picture), `picture: false` (a patch that sets levels only) and `walked_on: true`
(a walkway line down a marked lane on asphalt stays at road level; before, the generator raised the lane into
a sidewalk north of y = 8). Pictures: `lane_wall_pad.jpg`, `lane_pad_from_above.jpg`,
`service_drive_ground_picture.jpg`.

Tests after this pass (simulation only): curb test 6/6; route drive reaches Calumet Hall in 427.5 s; covered-walkway test 4/4, including 26 m down the walking lane with the wall 3.1 m to one side (it took 28 minutes; yesterday about 10, and the slimmer visual meshes did not bring it back, so the cause is not found: the collision mesh is 2.7 times bigger, or the machine was slower); look check and building check pass. The route is unchanged (363.9 m). The drop test was not run again after this pass (4/4 before it; nothing it uses changed).

Still a guess here: the lawn west of the lane is flush with the asphalt in Jih's frame, and the model has a
0.15 m curb there, as along every car surface. The pad's corners are rounded by the 0.5 m smoothing.

## Fourth pass, same day: paths are connected and straight

Jih, with Google's satellite picture of the paths beside the Student Union: "you see, these are paths and are
connected. not 2 squares and the tree is covering the paths but they are striaght. genuinly, go to google
maps, use the person mode and go around campus."

What he saw in the third-pass picture: two grey squares (curb ramps) at the drive with broken bits of walkway
behind them. The cause was two things. The painter drew a walkway only where the aerial photo showed concrete,
and under trees it shows pieces. And OpenStreetMap's line for the walk to the building's south-west corner
lay 3 to 4 m off the real one, so there was nothing to fill the gaps with.

- **Walked it in Street View** (six more views, rc-15 to rc-20 in the notes): the walks beside the Student
  Union are straight strips of concrete, one or two panels wide, each running without a gap from the drive to
  the building. Still all Jul 2011, but nothing was rebuilt on this side.
- **Every mapped walkway is now drawn as one straight strip** along its line, at its width, whatever the photo
  shows. What the photo shows is added to it (plazas, wider aprons).
- **Walkway lines moved onto the real walks** (`path_corrections:` in `pnw_hammond_extra.yaml`, new; the graph
  keeps its nodes and edges):
  - the walk from the Student Union's south-west corner to the dock court, fitted to the bright strip on the
    15 cm aerial (+/- 0.4 m);
  - Peregrine Path's corner at the sidewalk north of Calumet Hall, 6 m west, and that sidewalk's line 1.3 m
    south onto the sidewalk (this was the 42 m the first report found).
- **The route** keeps its 11 edges and is 356.2 m (363.9 before): the corner at Calumet Hall no longer swings
  out over the lawn.
- **The look check** now asks the photo, not the painted picture, what lies under the route (the picture
  draws every mapped walkway, so it would always say yes): concrete under 93.8 % of the raised route, cannot
  tell 0.2 %, not concrete 6.0 %, all of that the last 18 m on the Calumet Hall site, which is a car park on
  the 2023 photo.

Pictures: `paths_beside_student_union_ground_picture.jpg`, `paths_beside_student_union_from_above.jpg`,
`walk_from_sw_corner_to_drive.jpg` (the same view as Street View rc-17), `calumet_sidewalk_ground_picture.jpg`.

Tests after this pass (simulation only): curb test 6/6; route drive reaches Calumet Hall in 418.8 s (356.2 m;
largest body pitch 6.7 degrees, 5.5 before); look check and building check pass. Not rerun after this pass:
covered-walkway test (4/4 after the third pass; no building detail changed), drop test, furniture test.

Not done: the other walkway lines on campus have not been checked against the photo one by one. Where one
lies beside its real walk, the picture now shows two strips side by side. The line near Lawshe Hall (2 m off,
in BLOCKERS) is one.

## Fifth pass, same day: straight path lines

Jih, with a Street View frame of a walk (two straight parallel edges): "straighten the pathlines."

The strips of the fourth pass had the photo's ragged outline added to them, so every walkway bulged where the
photo happened to see a little more. Now each stretch of a mapped walkway is drawn as ONE strip with two
straight parallel edges, and the photo's own ragged version of that stretch is taken out:

- where the photo shows the walkway, the strip's two edges are read off it (the concrete across the line
  every half metre, the median over the stretch), so the width is the real one, +/- 0.2 m;
- where it shows nothing (trees, shadow), the strip has the map's standard width, centred on the line;
- a paved place 7.5 m wide or more (the plaza) keeps the photo's outline;
- paving the photo "sees" within 2.5 m of a building outline is no longer trusted (it is the roof's own
  bright edge, leaning out over the wall), unless the map has a walkway there.

On the route picture: 31 stretches with edges read off the photo, 28 at map width, 4 paved places. On the
whole-campus picture (50 cm pixels): 365, 264, 55.

Looks only: the ground meshes are byte-identical before and after. New in the look check: the two painted
edges of the walk from the Student Union's south-west corner each wander 0.06 m (standard deviation) along
25 m; its width reads 1.6 m (Street View: one panel wide). Pictures: `walk_edges_before_after.jpg`,
`paths_from_above_before_after.jpg`, `route_north_half_ground_picture.jpg`, `peregrine_path_eye_level.jpg`.

Not straightened: the edges of the car parks where cars and painted stalls stood in the photo (the traced
outline still has teeth of up to a metre there), and anything the map has no line for.

## What is still wrong

- **Edges under shadow and parked cars keep the 2018 outline**, smoothed: up to 1.5 m off. The west car park's
  west edge and the lots' edges where cars stood in the photo are the least sure.
- **Only the route strip** (x -150 to -30, y -335 to +35) has 15 cm pixels. The rest of the campus keeps the 2018
  grid, now with smoothed edges but the same position errors. Where the strip ends, an edge can jump by up to
  1.5 m.
- **It sees colour, not height.** A kerb, a flush edge and a painted line look alike from above. The model still
  puts a 0.15 m curb along every car surface and a 1:12 ramp where a walkway meets one. Jih's route survey is
  the only thing that can say where the real kerbs, flush edges and ramps are.
- **The curb band** is drawn along every car surface, also where the real edge has no kerb (the 2011 view shows
  none on the west side of the service drive).
- **Smoothing over 0.5 m removes raised strips under about 1 m wide** (thin kerbed islands in car parks) and rounds
  every corner.
- **Meshes are bigger**: 102,000 collision triangles (38,000 before), 87,000 visual ground and curb triangles
  (47,000 before). The drop test takes 9 minutes instead of about 6.
- `tests/campus_curb_test.py` now measures where the curb face stands from the smooth edge instead of assuming
  a cell edge. The pass rule is unchanged: the axle stops one wheel radius short of the face.
