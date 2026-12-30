# Route survey: SULB to Calumet Hall

**Not walked yet** (27 December 2026); it was first planned for 4 December. Map, stops and expected values redone on 2026-12-26 for today's route (325.5 m on the map). Issue #14 (RG-R1). Written by Claude for Jih on 2026-12-02.

Everything the simulator knows about this path is a guess from maps, a 2018 lidar scan and a 2023 aerial photo.
No curb, ramp or lip on it has been measured. This walk replaces the guesses with numbers.

![Stops on the route](route_survey_stops.png)

Yellow: the planned route. Red: where the model puts it at road level, with a ramp at each end. The stop positions come from the model, so a real ramp may be a few metres from its pin, or not there.

## What is needed, and why

| Need | Where | Decides |
| --- | --- | --- |
| The lip at the bottom of each ramp, and whether it is higher on one side | B1, B2, C1, C2, E1, E2 | whether the two casters can stay (issue #25): one caster meeting a lip alone stops the cart above 13 mm when slow |
| The three worst lips on the walkway, and whether each runs the full width | D | the same |
| Is there a ramp at all, and its slope | the six ramp stops | whether the route is drivable; the model assumes a 1:12 ramp (4.8°) everywhere |
| Narrowest clear width | D | the model assumes 2.5 to 3 m; the rule minimum is 1.22 m and the cart is 0.554 m wide |
| Benches within 1 m of the path, and one bench's seat height | D | where the 3D LiDAR has to look (the cart's cargo box is 387 to 607 mm up) |
| Door thresholds, and which doors | A, F | where a delivery starts and ends; Calumet Hall is a car park in the 2023 photo |
| A GPS track of the walk | all | the route graph and the GPS tests |
| Is the SULB door under a roof, and how far to open sky | A | GPS has no fix under a roof; the model has the door in the open |
| The round tables and slab benches of the covered walkway: seat heights, how far the seats stick out past their legs, the narrowest gap between them | V | whether the cart can pass there at all, and how far the 2D LiDAR misjudges a table (added 2 Dec from Jih's videos, `video-notes-2026-12-02.md`) |
| One brick paver and one walkway panel | V | with those two sizes the rest of the videos can be scaled by counting |
| The drop at the walkway's edge; the sign on two posts | D, V | a wheel leaving the slab; the cart is 868 mm tall |

That is 67 rows marked "must" (about an hour and three quarters) and 46 marked "if time": `route_survey_rows.csv`.
Three of the "must" rows were added on 4 December, after the roads were traced from the aerial photo: what the
walking lane beside the wall is made of, the kerbs of the diagonal drive, and where walks meet that drive.
Twelve of the "must" rows were added on 2 December from Jih's videos and ten on 3 December from the Street View
survey (`worlds_src/street_view/`). Stop "V" is the covered walkways and the places in those videos; it is
not a pin on the map. The model has no ramp at stops B2 and C1: it has one road-level
stretch from B1 to C2, as the 2023 aerial photo shows. The rows for B2 and C1 stay: write "flush" if that is
what is there. If time runs short, the ramps and
lips (stops B to E) come first: they decide the casters. Look at B1 and E2 first: the model only assumes a ramp there, while the ones at C2 and
E1 were read off the 2023 photo. The fill-in copy is a Sheet in Jih's Claude account, with the values from before
26 December; use this CSV.

## Stops

| Stop | What the model has there | Metres from the SULB door | Latitude, longitude |
| --- | --- | --- | --- |
| A | where the walk starts, about 7 m from SULB's west door | 0 | 41.584465, -87.474725 |
| B1 | ramp down onto the drive (assumed) | 17 | 41.584391, -87.474898 |
| B2 | nothing: still at road level | 37 | 41.584245, -87.474976 |
| C1 | nothing: still at road level | 49 | 41.584137, -87.474976 |
| C2 | ramp back up, at a slant (from the photo) | 56 | 41.584069, -87.474976 |
| D1 | the long walkway south, which runs from 59 to 291 m | 120 | 41.583536, -87.474911 |
| D2 | the same | 196 | 41.582852, -87.474911 |
| D3 | the same | 271 | 41.582174, -87.474911 |
| E1 | ramp down onto the drive north of Calumet Hall's lot (from the photo) | 293 | 41.581979, -87.474911 |
| E2 | ramp back up (assumed) | 299 | 41.581918, -87.474911 |
| F | Calumet Hall door, the end | 325.5 | 41.581722, -87.475018 |

## The short way: two pages and a script

[The measuring sheet](measuring-sheet.pdf) fits a phone or a pen: the steps and ramps first (20 minutes), then width, things in the way and the
two phone apps. `tools/campus_walk/` turns the answers into the trip exam's `survey.json`
([how](../../tools/campus_walk/README.md)). The long list below stays for whatever the sheet leaves out.

## How to measure

- **Bring:** a tape measure, a straight edge about 1 m long, a phone with a level app and a GPS tracking app,
  a coin or the ruler for scale in photos.
- **A lip:** lay the straight edge on the higher side so it sticks out over the lower side, and measure the
  gap under its end in millimetres. Do it at the left end, the middle and the right end of the joint.
- **A slope:** phone on the straight edge, lying on the ground in the direction of travel; read degrees.
- **Photos:** the ground only. No faces and no number plates (repo rule 3, IRB). One photo per measurement.
- **If the path differs from the map:** measure the real one and write where it is.

## Afterwards

The numbers go into `worlds_src/` (a new `pnw_hammond_route_survey.yaml`, then `pnw_hammond_extra.yaml` and
the generators), the campus tests are re-run, and issues #14 and #25 get the result. Until then every
campus result stays "simulation only, route not surveyed".
