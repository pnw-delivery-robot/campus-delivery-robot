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
| Gyte, south wing | solid | an open floor under the upper storey on 19 round columns in two rows (11 and 8; the first pass counted 10 and 7), bins, benches, picnic tables | the floor, the two rows and the counts: seen. Column spacing 5.6 m, the rows' positions, 3.0 m height: estimated |
| Gyte, middle | solid | a courtyard open to the sky, 43 × 15.5 m, entered from the open floor | lidar, ± 0.5 m; seen from the open floor |
| Gyte Annex | two storeys, 49 m long | one tall storey, 42 m long | seen; lidar |
| The drive west of the Student Union | road level, then a raised stretch from y −11 to −23, then road level | one road-level stretch; two generated curb ramps on the route are gone (104 → 102 on the campus) | 2023 aerial photo: asphalt 8 m wide and continuous, with a marked walking lane on it; 2011 Street View: the lane is on the asphalt |

The column spacing at Gyte has one check in its favour: with 11 columns in the south row, only a spacing
between 5.3 and 5.8 m puts exactly 8 columns between the east wing and the glass lobby (lidar: 43 m), and 8
is what the second pass counted in that row.

Pictures from the simulator: `sulb_walkway_from_west.jpg`, `sulb_north_side.jpg`, `gyte_from_south_lawn.jpg`,
`gyte_under_south_wing.jpg`, `gyte_above.jpg`.

## Tests (simulation only)

| Test | Result | File |
| --- | --- | --- |
| `tests/campus_buildings_check.py` (new, no simulator) | pass: 2 buildings, 34 columns, 28 placed things, 6 structures; the route goes through no wall and near no column or wall | `buildings_check.json` |
| `tests/campus_curb_test.py` | 6 of 6 | `curb_test.json` |
| `tests/campus_route_drive.py` (physics only) | reaches Calumet Hall, 427.6 s, as before, also with the walls in | `route_drive.json` |
| `tests/campus_drop_test.py --ai false` | 4 of 4 (run before the second pass; the ground has not changed since) | `drop_test_without_ai.json` |
| `tests/campus_covered_walkway_test.py` (new, sensors and safety monitor in the loop) | 4 of 4 | `covered_walkway.json` |

The covered-walkway test, at 0.9 m/s:

- Student Union: 27 m along the lane by the window wall and out by the west end, never slowed. The ceiling,
  the piers and the benches and tables beside the lane did not trigger anything.
- Gyte: 30 m along the open floor between the tables and the north columns, never slowed.
- Peregrine Path on the service drive: 26 m down the walking lane with the screen wall 3.4 m to one side and
  the dock walls' ends to the other. One brief slowing to 0.73 of speed by the 2D LiDAR, no stop.
- Gyte, down the middle: slowed to a stop 1.37 m before a picnic table, by the 3D LiDAR.

What that does and does not show: the cart is not confused by a roof 3 m up or by columns 2 m to the side.
The lane widths are estimates, so "it fits" is not shown. Nothing was run without the 3D LiDAR here. The
simulated GPS still works under the roofs; on the real cart it will not.

## Second pass, later on 3 December: Peregrine Path, the walls, the bell tower

Jih asked to keep going and to do "peregrine path", which "has a wall and weird level stuff ... and the bell".
Three agents this time; the connection held.

**The name.** Peregrine Path is not the path to Peregrine Hall. It is PNW's own name for the outdoor walk
between Lawshe Hall and the Gyte building (PNW Hammond campus map, Aug 2020): the line the delivery route
follows. One agent first surveyed the housing area as asked (level walks, doors at grade, no wall, no steps,
no bell) and found the name on PNW's map; it then surveyed the right place.

**What Google can and cannot show there.** The walk imagery is from July 2011. The path was rebuilt after
that and the bell tower went up in 2021-22, so the tower was seen only from Woodmar Avenue, 75 m away (2024).
Positions therefore come from the 2023 aerial photo (15 cm pixels, CC0), which shows all of it.

| Added | What it is | Where the numbers come from |
| --- | --- | --- |
| Wall on the west edge of the service drive | free-standing concrete screen wall beside the yellow walking lane, x = −77, y −13.2 to 10.5 | position and length: aerial. Chest high, same level both sides, still there in 2024: seen. 1.3 m: estimated |
| Two walls of the Student Union's loading-dock court | concrete walls north and south of the court, east of the drive | positions: aerial. Chest high: seen. 1.3 m: estimated |
| Loading dock | a raised platform at the building, 1.2 m | extent: lidar and aerial. Waist high, steps, no ramp: seen. Height estimated |
| Bell tower | seven steel uprights, 3.5 to 15 m, on a round pad 10 m west of the path near y = −65 | pad: aerial. Seven uprights: counted from the street and as seven shadows on the aerial (PNW's page says five beams). Heights: shadow lengths, with the sun's angle taken from the Student Union's and Gyte's shadows (shadow = 1.3 × height), ± 2 m |
| Covered walk south of the Student Union | a roof on 7 brick piers, x −2 to 41 | extent and height: lidar. Open underneath, one row of at least 7 piers: seen |
| Stair on Gyte's north side | 10 steps up to a door, between Gyte and Powers | Jih said it is there; seen in 2011. Position and size estimated |
| Gyte's columns, corrected | 11 and 8 instead of 10 and 7; the rows 7.0 m apart instead of 10.3 m | recounted square-on; the rows' gap judged at one and a quarter spacings |

The generator can now build walls, raised ground, ramps, steps and one-off structures
(`structures:` in the details file). It cannot make sunken ground.

**What Jih said about the ground, and what the model does:**

- "Paths are slightly elevated than grass." The 2018 lidar has walkways level with the lawn beside them
  (median −1 cm over about 2,200 places), so the model keeps one level. A few centimetres are below what the
  lidar resolves; a survey row measures the edge.
- "Parking lots are lower than paths." Modelled: one 0.15 m curb.
- "Some paths have ramps, some have stairs, some have accessibility, some don't." The model puts a 1:12 ramp
  wherever a walkway meets a car surface. It cannot know where the real ones are stairs. That needs the walk.
- "Gyte has ... an accessibility on the left entrance in front of SULB." Written down, not built: which door
  and how high are not known, and the 2011 pictures show the doors there as level.

**Also found:**

- Trucks back into the dock court across the walking lane, at about y = −9 to 3 on the route. Not modelled.
- The walk from the Student Union meets the asphalt flush in 2011: no ramp, no warning strip.
- A test lane on Gyte's open floor was blocked by a bin beside a column (estimated position): the cart
  stopped for it, as it should. The test now uses the other lane (`covered_walkway_south_lane_blocked.json`).
- Calumet Hall is not in Google's 2024 street pictures (it opened in August 2026), so its outline and the
  drive in front of it cannot be checked from Google at all.

More pictures: `peregrine_path_drive.jpg`, `bell_tower.jpg`, `walls_and_dock_above.jpg`, `sulb_south_walk.jpg`.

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

## Still not looked at

The route between y = −78 and −146 (no panorama stands there); the Nils K. Nelson building (2020); anything
built on Peregrine Path after 2011 from close up. Seen and written down but not built: the Fitness and
Recreation Center's porches, the Police carport, Porter Hall's canopy on 5 columns, Lawshe Hall's covered
drop-off walk, the housing halls' porches and the crosswalk over 173rd Street
(`seen_not_built_elsewhere` in the details file).

## What to measure on Friday because of this

Seventeen rows added over the day to `docs/survey/route_survey_rows.csv` and the Sheet (now 110 rows, 64
must): the covered walkway's piers, depth and height; door C-2; the walking lane on the asphalt; where the
walkway runs near Lawshe Hall; the notice board; the walls' heights and whether the wall found is the one Jih
means; every level change on Peregrine Path and whether it is a ramp, stairs or flush; the bell tower's
uprights.
