# The concrete streets at the widths they have (10 Dec 2026)

Simulation only: this changes where the campus model's road level is next to the campus; it says nothing about
the real cart.

## What was wrong

`tools/campus_lidar.py` finds asphalt by its weak lidar echo. Concrete echoes like a sidewalk, so the concrete
streets (171st Street, 172nd Street, Woodmar Avenue) are drawn from OpenStreetMap's centreline instead. All three
got one width: the "default", the median of the asphalt streets' widths (Ontario 5.5, Wicker 9.5, 173rd 14.5),
9.5 m. Two things were off with that:

- Ontario's 5.5 m is a bad reading (the asphalt mask catches pieces of a concrete street; the lidar curb step
  says 9.3 m), so the median rests on one street, Wicker, and the asphalt mask reads Wicker 1.4 m narrower
  than its curbs (concrete gutters echo strongly: 9.5 against 10.9 m curb to curb).
- `line_mask` works on 1 m cells and draws every cell whose centre is within half the width, so a 9.5 m street
  was drawn 9 m wide (0.5 m cells after the upsampling and smoothing: 8.95 m, quartiles 8.95 to 9.55).

## How the widths were measured

`tools/campus_street_width.py` (new): every 5 m along a street's OSM line (not within 14 m of a crossing street),
a 30 m profile across it, read three ways:

| Reading | Rule | What it gets wrong |
|---|---|---|
| lidar curb step (2018, class-2 points within 5 m along) | from the gutter's lowest point outwards, the first place 6 cm higher, with at least 8 cm of rise within 2 m | needs about 2 points per m², which the lidar has west of x = 170 only |
| photo brightness (2023 IndianaMap, 50 cm) | half-way between the paving's and the verge's brightness | narrower where gutters, shade or parked cars are dark |
| photo saturation (same) | half-way between the paving's and the verge's colour | 0.2 to 0.8 m wider: dead grass, gravel and driveways are grey too |

Medians over stretches, with quartiles. The 15 cm picture reaches none of these streets. The lidar step is the
best reading where it exists: on the streets it covers well, the photo readings lie on either side of it.

| Street, stretch | lidar step: width [quartiles], n, middle from OSM | photo brightness | photo saturation |
|---|---|---|---|
| Woodmar, north of 171st | 9.18 [9.07, 9.38] m, 51, -0.39 | 8.98, -0.12 | 9.74, -0.08 |
| Woodmar, 171st to 173rd | 9.21 [9.12, 9.41] m, 49, +0.40 | 9.30, +0.65 | 9.85, +0.32 |
| Woodmar, south of 173rd | 9.40, 3 only, +0.63 | 8.29 | 9.29, -0.01 |
| 171st, west of Woodmar | 9.29 [9.23, 9.58] m, 11, -0.88 | - | 10.09, -0.64 |
| 171st, campus drive to Ontario | none | none | none |
| 171st, east of Ontario | none (sparse) | - | 10.01 [8.00, 10.88] m, 17, -0.74 |
| 172nd, east of Ontario | 1 only | 4.92 [4.55, 5.91] m, 21 | 6.22 [5.40, 7.47] m, 18 |
| *Ontario (check, not changed)* | 9.29 [9.20, 9.46] m, 55, +0.53 | 7.93 | 9.48 |
| *Wicker (check, asphalt)* | 10.93 [10.69, 11.09] m, 47 | 10.48 | 10.86 |

Middle: + is east of OSM's line on a north-south street, north on an east-west one. Every stretch is in
`widths.json`; `look_woodmar_north_of_171st.jpg` and `look_172nd.jpg` are two of the tool's straightened pictures
(`--look`: brightness edges blue, saturation orange, lidar steps magenta, each 5 m stretch one band).

Street View (`worlds_src/street_view/streets_2026-12-10.yaml`, May 2024, nothing kept) was opened only where the
lidar has no curb step: 172nd Street is narrow jointed concrete with no raised curb, lawns and driveways flush
with it (sw-01); 171st Street east of Ontario is a concrete street with a gravel strip along its north side
(sw-02), which is why the photo's saturation reads it wide there.

## What changed

`CONCRETE_STREETS` in `tools/campus_lidar.py` is now a width and a shift of the middle per street (per stretch,
if ever needed), each with its source in a comment, drawn on the 0.5 m cells at the exact distance from the line:

| Street | Width | Middle | From |
|---|---|---|---|
| Woodmar Avenue | 9.2 m | on OSM's line | lidar step, both stretches |
| 171st Street | 9.3 m | 0.9 m south of OSM's line | lidar step west of Woodmar; the photo east of Ontario agrees (-0.74) |
| 172nd Street | 5.5 m | on OSM's line | photo only, between the brightness and saturation readings |

Woodmar's middle is not moved. The lidar puts its curbs at x = -175.8 and -166.5, one straight line from
y = 10 to 106, and OSM's line wanders about 0.4 m either side of it; the stretch medians (-0.39 and +0.40) are that
wander, not a shift. A first try moved the two stretches 0.4 m apart at y = 47: the step at the corner lost the
Founder's Plaza curb ramp and raised a 10 by 5 m island in the street (see below).

The asphalt streets and the default (9.5 m, and how it is drawn) are not changed.

## What the change did (simulation only)

Measured against an unchanged re-run of `tools/campus_lidar.py`, not against the committed files: those were made
on 2 Dec, and Gyte Science Building's and Gyte Annex's outlines in `worlds_src/pnw_hammond_extra.yaml` have moved
since. The unchanged re-run alone takes 41 m² of road level away at y = 122 to 123 (x = -69 to -28, under the new
Gyte outline) and brings back 3 trees (1,130 to 1,133). That drift is in this commit too.

- **Mask** (`worlds_src/indiana/car_surface_2018.png`): +547 m², -1,052 m², every changed cell within 9 m of the
  three streets (Woodmar +246 / -114, 171st +303 / -310, 172nd -628). Widths now on the mask, median of the
  same stations: Woodmar 9.45 / 9.05 / 9.45 m (quartiles 8.95 to 9.45: half-metre cells), middle 0.0; 171st 9.35,
  9.45 and 9.2 m, middle -0.8 to -0.87; 172nd 5.45 m (was 8.95). `before_after.jpg` shows three places.
- **Trees** (`worlds_src/pnw_hammond_trees.json`, `lidar_measurements.json`): 1,133 to 1,135, dropped on paving
  121 to 119. Gone: one at (-175.5, -338.5) on Woodmar's west edge. Back: one at (-200.5, 49.5) beside 171st
  west of Woodmar, two at (239.5, -164.5) and (260.5, -157.5) beside 172nd. The generator places 1,105 (was
  1,100, Gyte's three included).
- **Measurements**: the street lidar steps: edges with a step over 8 cm 0.35 to 0.34 of all car-surface edges
  (172nd has no curb and is narrower now); new `concrete_street_width_m`.

## Checks (simulation only)

Generated with `tools/gen_campus.py --world <scratch>/campus.sdf` before (the committed tree) and after:

- The SULB to Calumet Hall route: the same. The committed route graph and map: unchanged, so not in this commit.
- Curb ramps: 101 before and after, at the same places. The Founder's Plaza ramp at (-168.5, 46.8)
  sits about 2 m into Woodmar in both: the generator carves a walk stretch whose end lies on car surface and
  puts the ramp at the cut. That is older than this change (see the follow-ups).
- `tests/campus_ground_look_check.py`: all pass. Road level dark on the 50 cm picture 0.882 to 0.885, on the
  15 cm picture 0.963 to 0.959 (1,613 to 1,643 samples).
- `tests/campus_walk_lines_check.py`: all pass, the same numbers (lawn under walk lines 40 m campus-wide, none
  on the route picture). `tools/campus_surface.py lines`: the same.
- The level grids differ only along the three streets and at Gyte (the drift above).
- `tools/unity_look/build_all.py` into a scratch folder (not the Unity project): every layer
  check passes (truth 57 checks, ground 26 of 26, buildings 14 of 14, props all). 101 ramps, 1,105 trees, car
  surfaces 136,990 m². The open Unity project was not rebuilt.
- Not run: `tests/campus_curb_test.py` and the route drive. Gazebo is frozen (D-018).

## Found, not changed

- **Ontario Avenue is about 9.3 m curb to curb** (lidar step, 55 stretches; curbs near x = 124.4 and 133.7,
  middle 0.5 m east of OSM), but its `street` site patch in `worlds_src/pnw_hammond_extra.yaml` is 7.0 m
  (x = 125 to 132, read off the photo in that survey; this tool's brightness rule gives 7.9 m there and its
  saturation rule 9.5 m). Left alone as asked.
- The asphalt streets' widths come from the asphalt-echo mask and read about 1.4 m narrower than curb to curb on
  Wicker (9.5 against 10.9 m). The default for unlisted streets rests on them.
- 172nd Street has no raised curb, but the model puts a 15 cm curb along every car-surface edge.
- The Founder's Plaza curb ramp is in the street (above).
