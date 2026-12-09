# Furnishing the main walk by rule, from two sources (9 Dec 2026)

**Simulation only.** Positions are measured on a photo, kinds are seen from above, every size is a typical one.
Nothing here was measured on site.

Jih, 9 Dec: "use multiple data as reference", then "ok build."

## What was built

19 things now stand at known places beside the main walk and in its car park (there was one, a bench).

| What | How many | Where from | What from |
| --- | --- | --- | --- |
| lamp post at the joint of walk and apron, (-65.9, -134.3) | 1 | 2023 state photo: a dark mark 0.6 m by 2 m | satellite view: a post with a thin shadow there |
| sign post at the head of each accessible stall | 13, **by rule** | stall lines of the 2023 state photo | satellite view: a short post at every stall in view |
| light pole on a concrete island in the car park | 2 | 2023 state photo: square islands, a dark foot in the middle | satellite view: the same |
| round planter at a corner of the planting bed | 2 | 2023 state photo: rings 1 m across with shadows | satellite view: round planters with flowers |

![what was placed](placed_on_the_2023_photo.jpg)

The satellite view is the picture Jih sent (`worlds_src/street_view/satellite_view_2026-12-09.yaml`: our notes;
the picture is not in the repo and carries no capture date).

## How "by rule" works

- `stall_rows` in `worlds_src/pnw_hammond_building_details.yaml` holds the two groups of accessible stalls as
  measured lines: 6 stalls and 4 hatched aisles in the north group (y -130.9 to -151.5), 7 and 4 in the south
  group (y -160.0 to -184.8). Lines are brightness peaks across the stalls on the 15 cm photo, +/- 0.2 m; a
  wheelchair symbol lies in each of the 13 stalls.
- `furniture_rules` says: one `sign_post` per stall, 0.3 m into the stall from its head, 0.45 m inside its north
  line. `tools/campus_buildings.py furniture_from_rules` turns that into 13 placed things. The two offsets are
  estimates; the five signs the satellite view shows clearly fall within 0.3 m of where the rule puts them.
- The same rows will hold parked cars next.

## Left out, and why

- **The south lamp post.** The 2023 photo has the same dark mark at (-66.0, -162.9). The satellite view shows
  clear paving there and a lamp post about 10 m further south, where the 2023 photo shows nothing. Two sources,
  two places: not built until someone looks (BLOCKERS).
- Four more planters round the same bed: one source only (the satellite view has them under a tree).
- A light bar in the bed and a light box at the walk's west edge: seen in both, kind unclear from above.
- Wheel stops in the stalls: painted in the ground picture, no collision (12 cm high, off the cart's way).

## New kinds (`tools/campus_furniture.py`)

`sign_post` (a 6 cm post 2.1 m tall with a plate), `light_pole` (a base 0.6 m across, a pole 8 m tall, a head),
`round_planter` (0.9 m across, 0.6 m tall). Weight 0: the random scatter does not use them, so the 60 random
items are where they were.

`python tests/furniture_detection_test.py --kinds sign_post,light_pole,round_planter,lamp_post`, 0.6 m/s:

| kind | 6 m straight ahead | the same without the 3D LiDAR | 1.3 m beside the cart's line |
| --- | --- | --- | --- |
| `sign_post` | stopped by both LiDARs, 1.37 m short | stopped by the LiDAR, 1.32 m short | reported, not slowed |
| `light_pole` | stopped by both LiDARs, 1.34 m short | stopped by the LiDAR, 1.29 m short | reported, not slowed |
| `round_planter` | stopped by both LiDARs, 1.32 m short | stopped by the LiDAR, 1.27 m short | reported, not slowed |
| `lamp_post` | stopped by both LiDARs, 1.34 m short | stopped by the LiDAR, 1.31 m short | reported, not slowed |

## Checks (simulation only)

**Not finished.** Passed so far, on this branch as it is:

- Buildings check (`buildings_check.json`), ground-look check, walk-lines check.
- Curb test 6/6 (`curb_test.json`).
- Route drive: Calumet Hall in 414.8 s, 0 m on lawn, at most 0.32 m from its line (`route_drive.json`), the
  same as before the furniture.
- Furniture detection for the three new kinds and the lamp post, with and without the 3D LiDAR (table above).

Still to run before this can be merged:

- `python tests/campus_covered_walkway_test.py` (about 55 minutes now, five drives). It was stopped after its
  first drive (Student Union, through: passed). Its new fifth drive, down the main walk past the lamp post and
  the stall signs, has **not run yet**: nothing shows so far that the cart passes them without stopping.
- `bash tests/ros_smoke.sh`.
- Pictures from the simulator (`tools/campus_snapshot.py`) of the lamp post, the signs and the planters.

