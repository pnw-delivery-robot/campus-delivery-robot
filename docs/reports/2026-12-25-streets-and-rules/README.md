# Streets, car parks and drives on the kerbs the photo shows, and Indiana's rules (25 Dec 2026)

_Superseded in part on 26 Dec by `docs/reports/2026-12-25-kerbs-in-the-shade/` (round 6): kerb counts, curb ramps and turning spaces._

Jih: some streets are "just black blobs here and there because they got blocked by trees", fix streets and paths "and run it
through indiana guidelines". SIMULATION ONLY: this is about the model's shape, not about the cart.

## What was wrong
Fitted street kerbs lay up to 0.55 m off (a step was found where the lawn's colour starts, not where it is halfway). Car parks, drives,
169th and 173rd Street were traced outlines made straight: up to 2 m inside the kerb, square corners rounded, beds cut by a tree's shade.

## What is done
- `tools/campus_streets.py` `kerb_path`: every straight side of a car surface follows the colour step the 2023 photo shows within 2.2 m of
  it and is laid where the colour is halfway; `_refine` does the same for the fitted streets, both kerbs of a block.
- 264 outlines marked `exact` (`worlds_src/pnw_hammond_extra.yaml`, "round 5"): beds, islands, corners, courts, walks and lawns read by
  hand off the photo where no straight side can be found, each with what was read and what is chosen.
- Missing walks drawn: both sides of Wicker Avenue and 171st Street, Woodmar Avenue south of 173rd Street, the south sides of 169th and
  173rd Street. Woodmar Avenue has a 3.9 m strip of street-level concrete on its east side (y -80 to -104) that was drawn as walk: the
  2018 lidar has its step at x -153 there. Invented and gone: a drive on 173rd Street, the "paving" in the Fitness Center's shadow.
- 44 more marks (638 in all): crossed boxes, hatched corners, bars, a ladder, stop line, aisles.
- Looked at twice by people who drew none of it: the first pair found about 45 spots off, the second about 50 smaller ones; all measured on
  the photo and redrawn but those listed at the end.

- `kerbs_not_shown.json`: the stretches of 5 m or more where the photo shows no step. `lidar: true`: the 2018 lidar has a step in echo
  strength or height there, so the kerb is confirmed from a second source. `lidar: false`: a guess, the kerb runs on straight.

| | m of kerb |
|---|---|
| all car-surface edges in the photo's frame, outside buildings | 18,769 |
| the photo shows no step | 2,056 |
| of it the lidar does | 1,143 |
| a guess (neither) | 912 |

Most guesses lie on Schneider Avenue and 172nd Street, east of campus. On campus the longest are the car park beside Campus Services
(x 206), the east sides of the two car parks at x 212.8, and the bed at the 173rd Street entrance (x -24 to -33, y -329 to -335).

## Indiana's rules (`tests/campus_rules_check.py`)
Rules read at the source: INDOT's inspection guide section 22 (curb ramps and sidewalks, after PROWAG) and the 2025 Indiana MUTCD
(in force since 16 Jan 2026). No Indiana or Hammond rule found gives a street's width, a corner's radius or a kerb's height. INDOT's
standard drawings E 605 (kerbs) were not read. The model keeps the campus's real shape where it breaks a rule; the table lists each place.

Walks: 99.8 % of 10.4 km at least 5 ft wide, all but 3 m at least 4 ft; cross slope within 2 %; all 166 curb ramps rise 8.3 % or less, 151 have a full
turning space; all 104 ends of the 52 crosswalks have a ramp or level ground. 27 places do not meet a rule:

| rule | x, y | found | what says so | where |
|---|---|---|---|---|
| clear width 4 ft | 76.2, -451.4 | 0.9 m wide over 3 m | photo or OpenStreetMap |  |
| turning space 4 x 4 ft | -73.1, -521.8 | 0 % of it is paved | photo or OpenStreetMap | footway |
| turning space 4 x 4 ft | -65.6, -10.9 | 83 % of it is paved | photo or OpenStreetMap | footway |
| turning space 4 x 4 ft | -162.3, 369.9 | 85 % of it is paved | photo or OpenStreetMap | sidewalk |
| turning space 4 x 4 ft | 38.5, 292.2 | 80 % of it is paved | photo or OpenStreetMap | footway |
| turning space 4 x 4 ft | 155.2, 242.2 | 65 % of it is paved | photo or OpenStreetMap | footway |
| turning space 4 x 4 ft | 235.7, 457.0 | 33 % of it is paved | photo or OpenStreetMap | crossing |
| turning space 4 x 4 ft | -177.3, -344.8 | 67 % of it is paved | photo or OpenStreetMap | Woodmar Avenue and 173rd Street, north-west, east side |
| turning space 4 x 4 ft | -161.0, -367.0 | 82 % of it is paved | photo or OpenStreetMap | Woodmar Avenue and 173rd Street, south-east, north side |
| turning space 4 x 4 ft | 235.9, -348.7 | 81 % of it is paved | photo or OpenStreetMap | Wicker Avenue and 173rd Street, crossing east end |
| turning space 4 x 4 ft | 237.7, 48.7 | 72 % of it is paved | photo or OpenStreetMap | Wicker Avenue and 171st Street, north-east, south side |
| turning space 4 x 4 ft | 237.4, 37.5 | 78 % of it is paved | photo or OpenStreetMap | Wicker Avenue and 171st Street, south-east, north side |
| turning space 4 x 4 ft | 337.2, 382.6 | 43 % of it is paved | photo or OpenStreetMap | Schneider Avenue crossing to the car park, east end |
| turning space 4 x 4 ft | -180.3, 52.6 | 80 % of it is paved | photo or OpenStreetMap | Woodmar Avenue and 171st Street, west crossing, north end |
| turning space 4 x 4 ft | -25.5, -257.8 | 10 % of it is paved | photo or OpenStreetMap | main drive north of Calumet Hall, west corner |
| turning space 4 x 4 ft | -10.8, -258.2 | 15 % of it is paved | photo or OpenStreetMap | main drive north of Calumet Hall, east corner |
| crosswalk 6 ft wide | 65.1, 121.1 | 1.70 m | photo | walk behind the Classroom Office Building, west |
| crosswalk 6 ft wide | 76.8, 115.5 | 1.70 m | photo | walk behind the Classroom Office Building, middle |
| crosswalk 6 ft wide | 100.2, 109.8 | 1.70 m | photo | walk behind the Classroom Office Building, east |
| crosswalk 6 ft wide | 103.3, -451.0 | 1.60 m | photo | housing west car park, crossing |
| crosswalk 6 ft wide | 183.4, -449.4 | 1.60 m | photo | housing east car park, crossing |
| stop line 4 ft before a crosswalk | 124.5, 464.2 | 1.0 m before it | photo | Ontario Avenue north at 169th Street, southbound |
| stop line 4 ft before a crosswalk | 152.8, 233.2 | 0.6 m before it | photo | drive south of University Police, at the garage road |
| stop line 4 ft before a crosswalk | 53.4, 243.2 | 0.2 m before it | photo | car park south of University Police, row end at x 54, y 243 |
| stop line 4 ft before a crosswalk | 72.1, 243.4 | 0.2 m before it | photo | car park south of University Police, row end at x 72, y 244 |
| stop line 4 ft before a crosswalk | -52.5, -440.4 | 0.0 m before it | photo | Fitness Center car park, x -52, y -438 |
| stop line 4 ft before a crosswalk | -52.6, -461.1 | 0.0 m before it | photo | Fitness Center car park, x -53, y -459 |

"Turning space" means the 4 x 4 ft of level paving a wheelchair turns on at a ramp's top. Widths are good to 0.2 m. Heights are the
model's own (curb 0.15 m, ramps 1:12, both chosen), so a slope that passes here says nothing about the real pavement: ramps, landings
and the curb's height need a tape and a level on foot.

## Left as it is
- The walk north of the Student Union (x -52 to -18): in the building's shadow the lawn's edge seems 1.5 m further south, but then the
  wall would stand 1.6 m further south too: look on site.
- Houses' drives and front walks off campus, the gravel alleys at x 179 and 279 south of y 378, the ball court's lines at (53, -503).
- Three doors on the Fitness Center's east side open onto lawn: the photo shows no paving there, only shadow.
