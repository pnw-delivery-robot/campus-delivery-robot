# A ground you can read: grass green, walkways light, car surfaces dark

SIMULATION ONLY. Looks only: no height, curb, ramp or collision changed (the ground meshes are byte-identical
before and after, see below).

## Why

Jih, 4 Dec: "walkway, street and grass does not look apart, they look blended in. please fix these".

The campus ground was the 2023 IndianaMap aerial photo laid on the ground as it is. It was taken in early
spring: the lawns are brown-grey, the concrete is grey-white, the asphalt is grey, and shadows of buildings and
bare trees lie across all three. From eye level in the simulator the three could not be told apart.

## What changed

`tools/campus_paint.py` (new, Pillow and numpy only) repaints the photo in three flat colours with a little of
the photo's own light and dark left in, and `tools/gen_campus.py` uses it by default
(`--ground-look clear`; `--ground-look photo` gives the photo as before).

Where each colour comes from:

| Colour | Source |
|---|---|
| dark (car surfaces) | the same car-surface grid the ground heights are built from (2018 lidar + site patches), so the dark area is exactly the area that is one curb lower. Painted lines on asphalt are kept from the photo |
| light (walkways) | the photo: bright grey pixels, plus shaded concrete found by contrast with its surroundings, kept only where they connect to a mapped walkway or a large paved area; OpenStreetMap walkway lines fill in where the photo is in deep shadow |
| green (everything else) | what is left |

Rules that keep it honest:

- The photo is trusted for paving only on campus: within 30 m of a campus building or car park, or 14 m of a
  campus walkway. Further out, light patches are house roofs and driveways, so only streets and mapped
  sidewalks are drawn there.
- Floors under a roof on columns (Student Union walkway, Gyte) and under canopies are painted as paving: the
  photo shows the roof there.
- Site patches (`worlds_src/pnw_hammond_extra.yaml`) are painted into the picture in the same colours instead
  of being drawn over it as separate polygons. Calumet Hall's lawn no longer shows the lines of the car park
  that was there in 2023.
- Curb ramps are painted as concrete (the ground model cuts them into the car surface).
- New site patch "bell tower pad": the tower's shadows cross the pad on the photo, so its south edge could not
  be found. Round, 8.4 m across (2023 aerial, +/- 0.5 m). Same level as the lawn: nothing changes in heights.
- The painted pictures are build outputs (`build/.../pnw_ground/materials/textures/`), not committed. Painting
  takes about half a minute and is skipped when its inputs have not changed (`painted.json`).

## Pictures (top: before, bottom: after; same camera, same world)

| File | View |
|---|---|
| `before_after_route_above.jpg` | from above the Student Union, looking down the route |
| `before_after_walk_start.jpg` | eye level on the drive west of the Student Union |
| `before_after_peregrine_path.jpg` | eye level on Peregrine Path, looking south to the bell tower |
| `before_after_plaza_above.jpg` | the plaza junction and the bell tower pad |
| `before_after_lawn.jpg` | eye level across a lawn and a walkway |
| `before_after_south_lot.jpg` | the south car park and the walk beside it |
| `before_after_calumet.jpg` | the drive and the crossing in front of Calumet Hall |

Camera poses: `views.json` (for `tools/campus_snapshot.py --views-json`).

## Checks

- Ground meshes: `collision.obj`, `ground.obj` and `curbs.obj` have the same md5 before and after the change,
  and the same with `--ground-look photo`. The cart drives on exactly the same ground.
- `python tests/campus_curb_test.py`: 6/6 (`curb_test.json`).
- `python tests/campus_buildings_check.py`: passes. `bash tests/ros_smoke.sh`: passes.
- `python tests/campus_ground_look_check.py` (new, no simulator, in CI; `ground_look_check.json`): reads the
  built picture back against the ground levels. Road-level ground is dark in 98% of samples on the 15 cm
  route picture and 88.5% on the 50 cm campus picture (the rest is painted lines and light concrete
  roadways kept from the photo), never green. The route's raised part is on painted walkway for 85.6% of its
  length. The model's own lawn at Calumet Hall is 100% green.
- `--ground-look photo`: the texture is the untouched photo (byte-identical to the source file).

## What the picture showed up (not fixed here)

With the three colours apart, two places where the model does not match the 2023 photo became visible. Both
are beside the route's last 60 m. Neither is new; they could not be seen before.

1. **The route runs along the edge of the sidewalk, not on it, for 35.5 m** (x -70.5 to -105, y -259) north of
   the drive in front of Calumet Hall: the map's walkway line is about 1 m north of the real sidewalk's
   middle. And it **cuts 7.5 m across a lawn corner** at (-65.7, -251.3) to (-62.2, -257.6), where the real
   walk goes straight south to the sidewalk. Total 43 m of 364 m.
2. **A small car park east of the path** (about x -62 to -50, y -240 to -256) is asphalt on the photo and
   raised lawn in the model: the 2018 car-surface grid does not have it. It is painted green, with the
   kerb outline of the real car park faintly showing.

Both need the walkway line or the levels changed, which means the route drive and the curb test again. In
`log/BLOCKERS.md`.

## What is not right yet

- The picture follows the 2018 car-surface grid, so where that grid is wrong the colour is wrong in the same
  way as the height. That is intended (what looks like road is road in the simulator), but it means the
  picture is not a check of the grid.
- Car-surface edges are stepped at 0.5 m (the grid) and smoothed for the picture; walkway edges come from the
  photo at 0.15 to 0.5 m. Edges are good to about half a metre, not better.
- The concrete curb strip along drives is too thin to be picked up and shows as a slightly lighter green line.
- Walkways under dense tree shadow are drawn from OpenStreetMap lines at standard widths (footway 2.0 m,
  sidewalk 1.8 m), not at their real width.
- The camera sees a cleaner ground than the real one. No perception code uses ground colour today; anything
  that later learns from these pictures would be learning from a drawing. Glare, wet ground, leaves and snow
  are not in it.
- Not rerun: the route drive, the drop test, the furniture test and the covered-walkway test. None of them
  reads the ground picture and the ground meshes did not change.
