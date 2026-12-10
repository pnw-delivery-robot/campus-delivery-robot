# Streets, kerbs and curb ramps the known issues still flagged (10 Dec 2026)

Simulation only. Everything here is the generated campus that Unity is built from (D-022). Nothing was checked on
foot, and the Unity project itself was not rebuilt in the Editor.

Six known issues in `log/state.yaml` were about the campus streets, kerbs and curb ramps. Five are fixed where
they start, in the level data. The sixth (a flared curb ramp) is written down below as not done, with the reason.

| # | Known issue | Now |
|---|---|---|
| 1 | 172nd and 170th Street have no raised kerb, but the model gave every car surface a 15 cm kerb | **fixed** where the lidar reads flush: a new `ground.kerbs` list draws a street edge as a lawn slope instead of a kerb (4 edges, 242 m) |
| 2 | Holes in streets where the lidar coverage ends (the "covered" margin reached 9 m past the tiles) | **fixed**: the lidar decides only within 2 m of one of its points; elsewhere OpenStreetMap does (+1,784 m² of car surface) |
| 3 | 170th Street 4 m wide west of the filled stretch, 9 m east of it (about 6 m real) | **fixed**: 6 m along the whole street |
| 4 | Founders Plaza curb ramp carved about 2 m into Woodmar Avenue | **fixed** at its cause in `tools/campus_ground.py`; 20 other ramps away from the route moved back onto their kerbs the same way |
| 5 | Main walk's east edge: the lidar drop is at the walk's edge, but the model's step was 2.2 m further east | **fixed** with the 2018 lidar: a new `ground.lawn_at_road_level` puts the planting strip at road level, so the step stands at the walk's edge. Whether it is still a drop today stays open in `log/BLOCKERS.md` |
| 6 | Main walk's south end: the real curb ramp is not modelled (a bulge and a ramp out in the drive instead) | **not done**: see "Not done, and why" |

## 1. Street edges with no kerb: `ground.kerbs`

The model has two flat levels: car surfaces at 0 m, everything else 0.15 m up, with a vertical curb face between
them. Street View (May 2024, `worlds_src/street_view/streets_2026-12-10.yaml` sw-01, sw-03 and
`ground_2026-12-10_campus.yaml` gv-08) shows no raised curb along 172nd Street (Ontario to Wicker) or along 170th
Street. Street View only says what the edge is. The heights come from the 2018 lidar (USGS 3DEP ground points):

- **Step at the edge**: `tools/campus_edge_step.py` `steps()`, lawn 0.5 to 2 m outside the edge minus the street
  0.5 to 2 m inside it, in 4 m stretches (`lidar_edge_steps.json`).
  - 172nd north side, x 136–196: median −1 cm, 11 of 15 stretches read, all between −5 and +4 cm.
  - 172nd south side, x 136–176: median +0.5 cm, 10 of 10 read, all between −7 and +6 cm.
  - 172nd north side, x 196–218: 8 to 15 cm.
  - 172nd east of Wicker: 10 to 20 cm, from a few readings.
- **Ground across the street**: median heights in 0.5 m bins (`lidar_cross_profiles.json`).
  - 172nd: the lawn is about 10 cm above the street 3 m from the edge and 15 cm above it by 4.5 m.
  - 170th: the verges lie 5 to 25 cm *below* the street's middle, with no step up anywhere.

**What changed.** A new list in `worlds_src/pnw_hammond_extra.yaml`, `ground.kerbs`. Each entry is a line along
the street with a `kind`, `from`, `to`, `raised` side, `grade_m` and `source`. For each `flush` entry,
`tools/campus_ground.py` `grades_from()` does three things:
- It finds the street's edge in the level field (where it crosses one half) every 0.5 m along the line.
- It fits one straight line to that edge. The build stops if the edge is more than 0.45 m off that line anywhere,
  because past that the grade's road-level apron (0.5 m) would no longer cover the gap.
- It cuts the raised ground away over `grade_m` (3.5 m) and builds one sloping plane from the street up to the
  raised level. This is the same construction as a curb ramp, but as long as the edge, with lawn on top and no
  warning strip.

The four edges, as built (`flush_edges.json`):

| Edge | Length | Fit of the edge to one line |
|---|---|---|
| 172nd Street, north side, Ontario Avenue to x = 194 | 57.0 m | 0.13 m rms, 0.25 m worst |
| 172nd Street, south side, Ontario Avenue to the alley (x = 171) | 33.0 m | 0.01 m rms, 0.07 m worst |
| 170th Street, north side, x = 238 to 314 | 76.0 m | 0.13 m rms, 0.23 m worst |
| 170th Street, south side, x = 238 to 314 | 76.0 m | 0.13 m rms, 0.23 m worst |

The 0.13 m on three edges is the 2018 grid's 0.5 m staircase along a street that is not square to the grid.

Carried through:
- `truth.json` `ground.grades`.
- The painter (`tools/campus_paint.py`): lawn there, and no kerb band along it.
- The Unity ground layer (`tools/unity_look/ground.py`): a new node `ground_grades`, lawn, on the collision's
  slope.
- The generator's stats: `flush_edges`.
- A walk line that crosses a grade gets no curb ramp there. None does today.
- Trees on a grade stay. No tree count changed.

**Kept with their kerb.** 172nd north side x 196–218 and 172nd east of Wicker (8 to 20 cm in the lidar), and
172nd south side east of the alley (no lidar reading).

**Only `flush` is drawn.** No street edge here measured as a low kerb, so there is no `low` kind.

![172nd and 170th](before_after_172nd_170th.jpg)

## 2. Holes where the lidar coverage ends

`tools/campus_lidar.py` let the lidar decide what is car surface inside a "covered" area. That area came from a
25 m window filter and reached about 9 m past the last lidar point at the tiles' edges. In that margin neither the
lidar nor OpenStreetMap drew anything. The result was 10 m gaps in Wicker Avenue (north edge) and 173rd Street
(east edge), and 1,290 m² of mapped car parks missing.

The lidar now decides only within `COVERED_M` = 2 m of one of its points (any class). The 25 m window is kept only
for the photo's service drives.

Change in the car-surface mask:
- **Added: 1,784.5 m².** Car parks along the north edge (y 337 to 348.5); Wicker Avenue's north end (x 222–231,
  y 336.5–346.5); 173rd Street's east end (x 261.5–272.5, y −367 to −352); two strips along the south edge
  (x −109 to −43 and x 182.5 to 229, y −397 to −387); 170th Street.
- **Removed: 161 m²** (item 3).
- `car_surface_share` goes from 0.236 to 0.239. The tree file is byte-identical.
- The curb statistics in `worlds_src/indiana/lidar_measurements.json` move by a hair: 2,054 places instead of
  2,046; 36 % with a step over 8 cm instead of 35 %; median step 0.145 m instead of 0.14.

![lidar gaps](before_after_lidar_gaps.jpg)

## 3. 170th Street's width

The photo across the whole street (`tools/campus_street_width.py`, `street_widths_170th.json`, 13 stretches):
- Width: 6.16 m by brightness and 6.04 m by saturation.
- Middle: −0.11 m and −0.40 m from OpenStreetMap's line, both south.

`CONCRETE_STREETS["170th Street"]` is now 6 m wide along its whole length, centred 0.25 m south of the line. It
was 4 m west of x = 250 (the 2018 asphalt strip) and 9 m east of x = 274 (the default width outside the tiles).

## 4. The Founders Plaza ramp, and why it was 2 m out in Woodmar Avenue

In step 1 of `campus_ground.build()`, a walk line that runs over car surface is either a crossing (car on both
sides) or a sidewalk the lidar merged with the road. The choice is made by a majority vote over ±1 m along the
line.

At the end of a crossing, the samples already on the raised walk have lawn on both sides, and they voted
"raised". That raised the crossing's last metre, so the kerb was carved out into the road by the walk's half
width: 2.3 m at Founders Plaza. Only samples on the car surface vote now.

The Founders ramps moved 2.5 m and 1.5 m back onto Woodmar's kerb line. Twenty other ramps away from the route
moved 0.1 to 1.5 m the same way.

![Founders Plaza](before_after_founders_plaza.jpg)

## 5. The main walk's east edge: `ground.lawn_at_road_level`

The 2018 lidar (`docs/reports/2026-12-08-car-park-edge/lidar_steps.json`):
- The walk's east edge stands 10 cm above the planting strip (median of 8 places, 6 to 30 cm).
- The strip is flush with the asphalt across its kerb (0.5 cm).
- The walk's west edge is flush with its lawn (−4 cm).

The model had no "low ground that is not a car surface", so its step was at the car park's edge, 2.2 m further
east.

The new list `ground.lawn_at_road_level` holds outlines of lawn at road level. The strip, x −66.1 to −63.8 and
y −189.7 to −246.6 (125 m²; edges from the 15 cm photo, ±0.2 m), now lies at road level, so the model's 0.15 m
step stands at the walk's own edge. It is drawn as lawn by the painter and by a new Unity node `ground_lawn_low`.
It gets no turf (turf is raised ground only), so it has no lawn drag.

The blocker's question stays open in `log/BLOCKERS.md`: is it still a drop today, and is it a drop or a steep
slope? The model's step is one curb height, as everywhere.

![Main walk](before_after_main_walk.jpg)

## Before and after, whole campus

Before: `main` at `cf5054b`. After: this branch. Both are scratch builds of `tools/unity_look/build_all.py`.

| | before | after |
|---|---|---|
| Curb ramps | 101 | 102 |
| Street edges drawn as a grade | 0 | 4 (242 m) |
| Lawn at road level | 0 | 125 m² |
| Car-surface share of the grid | 0.235 | 0.239 |
| Route SULB → Calumet Hall | 356.2 m, 11 edges | 356.2 m, the same 11 edges and waypoints |
| Curb ramps within 2.5 m of the route | 4 | the same 4, unmoved |
| Trees (with a solid trunk) | 1,087 (362) | 1,087 (362) |
| Committed route graph `cart_navigation/graphs/pnw_hammond.geojson` | | unchanged: the built graph is byte-identical |

The curb ramps, one by one (`curb_ramps_before_after.json`):
- **Unchanged: 77.**
- **Moved: 22.** All are item 4: a ramp moved back to the kerb line at the end of its crossing. Most moved
  1.0 to 1.5 m; the Founders ramp moved 2.5 m; a few moved 0.1 to 0.6 m.
- **Gone: 2.** A down-and-up pair at x ≈ −10, y −199.5 to −206. There the walk beside a car park dipped onto the
  car surface for 6 m. The photo shows continuous walk concrete, and the walk now stays raised.
- **New: 3.** Two where a footway at x ≈ 211 crosses the street the south-edge fill added (y −397 and −392). One
  where a walk at x ≈ −11 ends in a north car park that the fill added (y 351.5).

## Checks (simulation only)

| Check | Result |
|---|---|
| `python tools/unity_look/build_all.py` (generator, truth, ground, buildings, props, every layer check) | pass |
| `tests/campus_ground_look_check.py` | pass, all four parts (`ground_look_check.json`). On the route picture 0.8 % of the road-level samples read green, against a 1 % limit (0 % before). Every green road-level cell in that picture (215 of 36,137) lies in the planting strip of item 5, which is lawn at road level by design. |
| `tests/campus_walk_lines_check.py` | pass, the same as before: worst 0.07 m on the route, 0.46 m elsewhere; the committed graph is the built one (`walk_lines_check.json`) |
| `python tools/campus_surface.py lines` | identical output before and after |

Not run:
- The Unity Editor rebuild (`CampusBatch.BuildAll`, `Report`, EditMode tests, screenshots).
- `unity_bridge` tests: the cart did not change.
- No drive over a grade or down the new step: there is no Unity test for either yet.

## Not done, and why

- **Item 6: the curb ramp at the main walk's south end.** The photo shows the real ramp, with a red warning strip,
  at x ≈ −72 to −67, y ≈ −262. Three things stop it:
  - **The walk line.** The bulge of raised ground in the drive and the ramp out in the lane (−61, −263.5) are made
    by the OpenStreetMap footway (−68.0, −260.4) → (−58.4, −264.7), which ends in the drive. Walk lines belong to
    the walks session (`path_corrections`).
  - **Vertical sides.** A ramp at the real place cuts 1.8 m across the 1.6 m sidewalk exactly where the route
    turns west. With vertical return curbs, the model's only kind, that is a sideways drop of up to 8 cm for the
    cart, worse than today.
  - **Flares.** Flared sides need a curb face whose height tapers from 0 to the curb. The truth layer's check
    (`tests/unity_export_check.py`: "curb faces vertical, from u = 0 up to exactly the curb height") forbids that.
    `tools/unity_export.py` and the Unity look's curb band do not draw it either.

  Doing it means a flared-ramp kind in `tools/campus_ground.py` (cut, heights, collision), the export, the ground
  layer and both checks, plus the walk-line correction. It stays a known issue.
- **170th Street's verges are lower than the street.** The model has nothing below road level, so they are
  drawn as a gentle grade up (1:23).
- **Grades and the strip carry no turf.** The truth layer files a grade's collision with the raised ground
  (surface `walk`) and the strip's with the road plane, so Unity's lawn drag does not act on either.
- **The 2018 lidar and the 2024 Street View are what we have.** Nothing was surveyed. The 172nd stretches without
  a lidar reading keep their kerb.
