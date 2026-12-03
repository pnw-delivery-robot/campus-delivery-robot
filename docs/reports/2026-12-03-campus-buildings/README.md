# Campus buildings that are not solid blocks: the Student Union's covered walkway, Gyte's open floor and courtyard

2026-12-03, Claude for Jih. **Simulation only.** What is there and how many comes from Google Street View of
**July 2011**, looked at and written down in our own words; outlines come from the 2018 lidar; most sizes
under the roofs are **estimates**. Nothing was measured on site. Friday's walk replaces the estimates.

## What Jih asked

Use Google Maps and its street-level view to make the Gazebo campus match the real one, building by building,
down to the pillars; Gyte has a place to sit and a hole in the middle. Use several agents.

## A correction first

The log entry and `worlds_src/pnw_hammond_street_survey.yaml` of 2 December said Street View does not cover the
campus walkways. **That was wrong.** The July 2011 imagery covers most walkways, including under the Gyte
building and under the Student Union's covered walkway. The first look tried a few places and gave up. Jih
pointed it out.

## How it was done

1. **Five survey agents**, each with its own browser tab on Jih's Mac, each with one area: the Student Union,
   Gyte, the north-west buildings, the east and south buildings, the delivery route. Their brief is
   `survey-brief.md`; their files are `worlds_src/street_view/*.yaml`.
2. **Rule kept:** Google's pictures are looked at, never saved, traced or measured. The agents wrote counts
   and kinds ("10 round columns clad in small grey tiles", "flush, no ramp") and the camera positions the
   page itself reports. The screenshots the tools cached were deleted afterwards.
3. **Metres from data we may use:** building outlines, the courtyard and roof edges from the 2018 lidar
   (public domain); the asphalt drive from the 2023 aerial photo (CC0).
4. **The generator learned details:** `tools/campus_buildings.py` and
   `worlds_src/pnw_hammond_building_details.yaml`: open ground floors under upper storeys, courtyards, columns,
   furniture at a known place. `python tools/gen_campus.py --no-details` still builds the old campus; on the
   same inputs it is identical to what the old generator wrote, apart from the names of the window bands.

All five agents stopped at about 40 of their 100 to 130 views: **the browser connection to the Mac dropped**
and kept dropping. So the survey is incomplete (list below).

## What changed in the campus

| | Before | Now | Where the numbers come from |
| --- | --- | --- | --- |
| Student Union, outline | the OpenStreetMap outline | 2 to 3.5 m smaller on the north and west | lidar roof edge, ± 0.5 m |
| Student Union, north side | solid wall | a covered walkway under the upper floors, open at its west end, 8 brick piers, slab benches between them, round tables, bins | that it is there, 7 bays, 8 piers, the furniture: seen. Its 71.5 m length, 6.5 m depth, 3.0 m height, pier spacing and size: estimated |
| Where a delivery starts | at the building's corner, in the open | door C-2 is under that roof, one bay from the open west end; the route's first point is unchanged | seen; the door's position is estimated |
| Gyte, outline | a rectangle traced from the aerial photo | 2 to 3.5 m less on the south side, a step in the north side | lidar roof edge, ± 0.5 m |
| Gyte, south wing | solid | an open floor under the upper storey on 17 round columns in two rows (10 and 7), bins, benches, picnic tables | the floor, the two rows and the counts: seen. Column spacing 6.2 m, the rows' positions, 3.0 m height: estimated |
| Gyte, middle | solid | a courtyard open to the sky, 43 × 15.5 m, entered from the open floor | lidar, ± 0.5 m; seen from the open floor |
| Gyte Annex | two storeys, 49 m long | one tall storey, 42 m long | seen; lidar |
| The drive west of the Student Union | road level, then a raised stretch from y −11 to −23, then road level | one road-level stretch; two generated curb ramps on the route are gone (104 → 102 on the campus) | 2023 aerial photo: asphalt 8 m wide and continuous, with a marked walking lane on it; 2011 Street View: the lane is on the asphalt |

The column spacing at Gyte has one check in its favour: 9 bays over the lidar's 56 m put exactly 7 columns
between the east wing and the glass lobby, and 7 is what the survey counted in that row.

Pictures from the simulator: `sulb_walkway_from_west.jpg`, `sulb_north_side.jpg`, `gyte_from_south_lawn.jpg`,
`gyte_under_south_wing.jpg`, `gyte_above.jpg`.

## Tests (simulation only)

| Test | Result | File |
| --- | --- | --- |
| `tests/campus_buildings_check.py` (new, no simulator) | pass: 2 buildings, 25 columns, 28 placed things; the route goes through no wall and near no column | `buildings_check.json` |
| `tests/campus_curb_test.py` | 6 of 6 | `curb_test.json` |
| `tests/campus_route_drive.py` (physics only) | reaches Calumet Hall, 427.6 s, as before | `route_drive.json` |
| `tests/campus_drop_test.py --ai false` | 4 of 4 | `drop_test_without_ai.json` |
| `tests/campus_covered_walkway_test.py` (new, sensors and safety monitor in the loop) | 3 of 3 | `covered_walkway.json` |

The covered-walkway test, at 0.9 m/s:

- Student Union: 27 m along the lane by the window wall and out by the west end, never slowed. The ceiling,
  the piers and the benches and tables beside the lane did not trigger anything.
- Gyte: 30 m along the open floor between the south columns and the tables, never slowed.
- Gyte, down the middle: slowed to a stop 1.37 m before a picnic table, by the 3D LiDAR.

What that does and does not show: the cart is not confused by a roof 3 m up or by columns 2 m to the side.
The lane widths are estimates, so "it fits" is not shown. Nothing was run without the 3D LiDAR here. The
simulated GPS still works under the roofs; on the real cart it will not.

## Seen and not built

Listed with reasons in `pnw_hammond_building_details.yaml` (`seen_not_built`). The ones that matter for the cart:

- **Along the route:** lamp posts at the walkway's west edge (5 seen), a notice board on two posts near the
  Lawshe plaza whose board reaches from knee to head height, a drain grate. Not built, because of the next point.
- **The modelled walkway line near Lawshe Hall lies about 2 m west of the real walkway's centre** (2023 aerial
  photo, 15 cm pixels). Anything placed at the real edge would stand on the modelled route. The line comes
  from OpenStreetMap; moving it changes the route's geometry, which Andre's work reads.
- The Student Union: the shrub bed that closes the walkway's north edge, the uneven back wall, a low flat roof
  south of the building (open underneath or not: not known), a canopy on the west side, the ramp with rails
  at the east wing.
- One-storey links between the north-west buildings (the model has one height per building); a canopy on
  columns at Porter Hall; a porch at Powers.

## Not looked at

The connection dropped before these: the Police building, University Services, the Fitness and Recreation
Center, Peregrine and Griffin Halls, the route south of y = −200 (the last 150 m), most of the Student
Union's south and west sides, Gyte's west side and a recount of its columns. A second run can finish them
when the Mac stays connected; two or three tabs at a time, not five.

## What to measure on Friday because of this

Nine rows added to `docs/survey/route_survey_rows.csv` and the Sheet (now 102 rows, 59 must): the covered
walkway's piers, depth and height; door C-2 and the rail beside it; whether the marked lane is on the asphalt
for its whole length; where the walkway really runs near Lawshe Hall; the notice board.
