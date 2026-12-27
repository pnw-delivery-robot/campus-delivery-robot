# What Jih's three videos show (2 December 2026, about 8:10 pm)

Written by Claude for Jih on 2026-12-02. Three phone videos, 16.5 s, 4.2 s and 3.6 s, taken at night at the
Gyte building and SULB. **The videos are not in this repo and will not be:** people walk through them
(repo rule 3). This page is what was seen in them, in words.

**Nothing here is a measurement.** No tape was in the pictures. Every size below is an estimate from the
shape and from typical products, and is marked as one. The route survey, not walked yet, will replace them
(`route_survey_rows.csv`, the rows with stop "V").

Which building each video shows was not known when this was written. **Update, 3 December:** matched to
Street View of July 2011 (`worlds_src/street_view/`): video 1 starts on Gyte's open floor under its south wing
(round tiled columns); videos 2 and 3 are the Student Union's covered walkway on its north side (brick piers).
Both are now in the campus model (`worlds_src/pnw_hammond_building_details.yaml`), with estimated sizes.

## Video 1 (16.5 s): from under a building, along a lit walkway, to a junction

| Seen | What the simulator has | Matters for |
| --- | --- | --- |
| A covered area under the building's upper floor: round columns clad in small grey tiles, a row of them | buildings are solid blocks; no covered walkway anywhere | GPS (no sky under a roof); where a delivery can start |
| Brick paver patches set into the concrete floor, with brick bands round them | one smooth surface | lips at the patch edges; vibration |
| Wooden picnic tables under the roof | the `picnic_table` shape, scattered at random beside walkways | they are under the roof, not on the lawn |
| A six-sided concrete litter bin beside a column | a round green `bin` | nothing: solid from the ground up either way |
| A backless concrete slab bench in the mulch beside the walkway | a wooden bench with a back | seat height against the cart's bucket |
| A concrete walkway two panels wide, yellow lamps, hard shadows, dark between lamps | 2.5 to 3 m wide (a guess), one even light level | the night camera tests use even darkness, which is kinder |
| A lamp post on a round concrete base, in a mulch triangle where two walkways split | the `lamp_post` shape, at random places | the base is wider than the model's |
| A sealed crack across a panel, leaves on the ground | none | small false obstacles; the 3D node ignores anything under 8 cm |
| A dark edge where the slab meets mulch or lawn | walkway level with the lawn (2018 lidar, median) | a wheel that leaves the slab |
| People walking ahead of the camera in the same direction | pedestrians cross or stand in the tests | following someone slower on a narrow path |
| At the end: a junction, a sign on two posts beside the walkway, benches in the distance | no signs | could the cart pass between the posts and meet the board? |

## Video 2 (4.2 s): across a lawn towards a building entrance

| Seen | What the simulator has | Matters for |
| --- | --- | --- |
| A covered walkway along the building, brick piers, white wall panels, a double door | a solid block, the door in the open | the same GPS and start-point question |
| A handrail in front of the door | nothing | a rail usually means a step or a ramp at the door: check on Friday |
| A round litter bin, backless benches on legs, a yellow notice box on a post | bins and benches at random places | where they really stand |
| Picnic tables on the lawn, a walkway across the lawn, a tall lamp pole, trees | tables at random, trees from the 2018 lidar | placement |

## Video 3 (3.6 s): along a covered walkway

| Seen | What the simulator has | Matters for |
| --- | --- | --- |
| A long covered walkway: brick piers on one side, a window wall on the other, a door at the far end | nothing | this may be where a SULB delivery starts |
| A row of concrete slab benches on brick bases, one between each pair of piers, ten or more | nothing like it | they narrow the walkway on one side for its whole length |
| Round pedestal tables with seats that stick out, standing on the paver patches in the middle | nothing like it | **the seats are at the height of the cart's bucket and stick out past their legs** |
| One rectangular table with attached benches | `picnic_table` | as above |
| A moped parked between two piers, a bicycle against the far wall | `bicycle`, a kick `scooter` | parked things in the gaps |
| A shiny floor with reflections | dry, matt | wet smooth concrete: grip, and how the curb sensors and a depth camera read it |

## What was added to the simulator from this

Two shapes in `tools/campus_furniture.py`, used by `tests/furniture_detection_test.py` (Gazebo, at the tag `gazebo-final`). They are **not** placed
on the campus: where they stand is not measured.

| Shape | Sizes used (all estimates) |
| --- | --- |
| `slab_bench` | slab 1.40 × 0.50 m, top 0.45 m up; brick base 0.90 × 0.30 m, so the slab sticks out 0.10 m at the sides and 0.25 m at the ends |
| `round_table`, `round_table_diagonal` | top 1.16 m across, 0.76 m up; four seats 0.47 m up, reaching 0.98 m from the centre; each on a leg that leans outward and, 0.30 m above the ground, ends 0.26 m inside the seat's edge. "Diagonal" is the same table turned 45°, so the cart comes at the gap between two seats |

Results: `docs/reports/2026-12-02-campus-video-furniture/`.

## What is still missing from the simulator at these places

Not added, because each needs a measurement or a decision first:

1. **The covered walkways themselves** (roof, columns, piers). Buildings are extruded footprints. Adding them
   means knowing where the roof edge is and where the columns stand.
2. **Where the furniture really stands.** The simulator scatters furniture at random beside walkways.
3. **No GPS under a roof.** The simulated GPS works everywhere. If the SULB door is under the covered walkway,
   the first metres of every delivery have no fix.
4. **Brick paver patches** and any lip at their edges.
5. **Night as it is here:** yellow lamps with dark gaps on the walkway, white light under the roofs. The
   night tests use the cart's own headlights in even darkness.
6. **Wet ground.**
7. **The sign on two posts**, and the handrail at the door in video 2.
