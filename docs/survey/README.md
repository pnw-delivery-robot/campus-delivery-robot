# Route survey: SULB to Calumet Hall

Planned for Friday 2026-12-04 by Jih. Issue #14 (RG-R1). Written by Claude for Jih on 2026-12-02.

Everything the simulator knows about this path is a guess from maps, a 2018 lidar scan and a 2023 aerial photo.
No curb, ramp or lip on it has been measured. This walk replaces the guesses with numbers.

![Stops on the route](route_survey_stops.png)

Yellow: the path the simulator drives. Red: where the model puts the path at road level, with a ramp at each
end. The stop positions come from the model, so a real ramp may be a few metres from its pin, or not there.

## What is needed, and why

| Need | Where | Decides |
| --- | --- | --- |
| The lip at the bottom of each ramp, and whether it is higher on one side | B1, B2, C1, C2, E1, E2 | whether the two casters can stay (issue #25): one caster meeting a lip alone stops the cart above 13 mm when slow |
| The three worst lips on the walkway, and whether each runs the full width | D | the same |
| Is there a ramp at all, and its slope | the six ramp stops | whether the route is drivable; the model assumes a 1:12 ramp (4.8°) everywhere |
| Narrowest clear width | D | the model assumes 2.5 to 3 m; the rule minimum is 1.22 m and the cart is 0.54 m wide |
| Benches within 1 m of the path, and one bench's seat height | D | where the 3D LiDAR has to look (the cart's bucket is 385 to 635 mm up) |
| Door thresholds, and which doors | A, F | where a delivery starts and ends; Calumet Hall is a car park in the 2023 photo |
| A GPS track of the walk | all | the route graph and the GPS tests |
| Is the SULB door under a roof, and how far to open sky | A | GPS has no fix under a roof; the model has the door in the open |
| The round tables and slab benches of the covered walkway: seat heights, how far the seats stick out past their legs, the narrowest gap between them | V | whether the cart can pass there at all, and how far the 2D LiDAR misjudges a table (added 2 Dec from Jih's videos, `video-notes-2026-12-02.md`) |
| One brick paver and one walkway panel | V | with those two sizes the rest of the videos can be scaled by counting |
| The drop at the walkway's edge; the sign on two posts | D, V | a wheel leaving the slab; the cart is 875 mm tall |

That is 67 rows marked "must" (about an hour and three quarters) and 46 marked "if time": `route_survey_rows.csv`.
Three of the "must" rows were added on 4 December, after the roads were traced from the aerial photo: what the
walking lane beside the wall is made of, the kerbs of the diagonal drive, and where walks meet that drive.
Twelve of the "must" rows were added on 2 December from Jih's videos and ten on 3 December from the Street View
survey (`worlds_src/street_view/`). Stop "V" is the covered walkways and the places in those videos; it is
not a pin on the map. Since 3 December the model has no ramp at stops B2 and C1: it has one road-level
stretch from B1 to C2, as the 2023 aerial photo shows. The rows for B2 and C1 stay: write "flush" if that is
what is there. If time runs short, the ramps and
lips (stops B to E) come first: they decide the casters. The fill-in
copy is a Sheet in Jih's Claude account; this CSV is the same list for anyone else.

## Stops

| Stop | What the model has there | Metres from the SULB door | Latitude, longitude |
| --- | --- | --- | --- |
| A | SULB door, the start | 0 | 41.584472, -87.474729 |
| B1 | ramp down onto the drive | 17 | 41.584399, -87.474906 |
| B2 | ramp back up | 37 | 41.584246, -87.474979 |
| C1 | ramp down | 49 | 41.584137, -87.474980 |
| C2 | ramp back up | 58 | 41.584055, -87.474981 |
| D | the long walkway south | 60 to 337 | 41.583536, -87.474931 (D1 on the map) |
| E1 | ramp down in front of Calumet Hall | 338 | 41.581971, -87.475355 |
| E2 | ramp back up | 344 | 41.581920, -87.475355 |
| F | Calumet Hall door, the end | 364 | 41.581743, -87.475355 |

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
