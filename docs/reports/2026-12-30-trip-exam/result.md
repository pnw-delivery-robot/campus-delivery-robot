# Trip exam: result

**Simulation only.** Nothing here was measured on a cart.

Code under test: fingerprint `5f28890d7c1d`.

**Outside** the pass line: at most 4 of 100 lost and 0 dangerous.

- Trips lost per 100: **68 (58.3 to 76.3)**, 68 of 100
- Dangerous trips per 100: **4 (1.6 to 9.8)**, 4 of 100, counted among the lost ones
- Lost per 100 if shoves come as rarely as thought: 66 (54.2 to 75.3)
- Trips with a lip that this cart climbs at no speed, by our own law: 10. No steering saves those
- Drives that the exam itself spoiled or that were in doubt, forced cases too: 0, listed below. Trips without a verdict: none
- Start was pressed 100 times, before the trips began; never during one
- A trip that arrived took 13 to 18 minutes

| Cause | Trips lost | Dangerous | What it was | Rests on a guess |
|---|---|---|---|---|
| lost its place: GPS lied | 14 | 0 | while it lasted (14) | gps.lie |
| stopped for nothing | 12 | 0 | drop-off (12) | no |
| lost its place: changed view | 10 | 0 | it was right, but too many parked cars had changed since the map was made (10) | cars.changed |
| lip | 9 | 0 | lost its place at it, stuck there (2); casters stuck at 32 mm (1); casters stuck at 20 mm (1); casters stuck at 12 mm (1); casters stuck at 37 mm (1); casters stuck at 31 mm (1); casters stuck at 36 mm (1); lost its place at it (1) | lips |
| lost its place: GPS was fine | 9 | 0 |  (9) | no |
| lost its place: GPS gap | 5 | 0 | 5 s of it (2); 40 s of it (2); 20 s of it (1) | gps.gap_seconds |
| no way through | 5 | 0 | gave up at a parked bin (2); gave up at a parked bicycle (1); gave up at a parked sign (1); nothing stood there (1) | things |
| shove | 4 | 4 | tipped over (3); pushed off its way (1) | shoves |

| Stretch of the route | Trips that came here | Lost here | Per 100 | Dangerous | Causes |
|---|---|---|---|---|---|
| 0 to 50 m | 100 | 11 | 11 (6.3 to 18.6) | 1 | stopped for nothing (5); lip (2); lost its place: GPS lied (2); lost its place: GPS was fine (1); shove (1) |
| 50 to 100 m | 89 | 6 | 7 (3.1 to 13.9) | 0 | lip (3); lost its place: GPS lied (2); no way through (1) |
| 100 to 150 m | 83 | 13 | 16 (9.4 to 25.0) | 1 | lost its place: GPS lied (5); no way through (3); lip (1); shove (1); stopped for nothing (1); lost its place: GPS was fine (1); lost its place: GPS gap (1) |
| 150 to 200 m | 70 | 6 | 9 (4.0 to 17.5) | 0 | stopped for nothing (3); lip (1); lost its place: GPS was fine (1); lost its place: changed view (1) |
| 200 to 250 m | 64 | 21 | 33 (22.6 to 45.0) | 1 | lost its place: changed view (6); lost its place: GPS was fine (5); lost its place: GPS gap (3); lost its place: GPS lied (3); stopped for nothing (2); shove (1); lip (1) |
| 250 to 300 m | 43 | 11 | 26 (14.9 to 40.2) | 1 | lost its place: changed view (3); lost its place: GPS lied (2); shove (1); no way through (1); lost its place: GPS was fine (1); stopped for nothing (1); lost its place: GPS gap (1); lip (1) |
| 300 to 350 m | 32 | 0 | 0 (0.0 to 10.7) | 0 | - |

| Tallest step up on the trip | Trips | Lost | Stuck at a lip |
|---|---|---|---|
| under 13 mm | 18 | 9 | 1 |
| 13 to 20 mm | 33 | 22 | 2 |
| 20 to 30 mm | 29 | 18 | 0 |
| 30 and more mm | 20 | 19 | 6 |

## Forced cases, apart from the rate

| Case | How often | Should | Did |
|---|---|---|---|
| nothing happens | daily | arrive | right: arrived; right: arrived |
| GPS gap of 40 s | daily | arrive | right: arrived; right: arrived |
| GPS jumps by 3 m and says it is sure | weekly | arrive | **wrong:** called a person, not sure where the cart is; **wrong:** called a person, not sure where the cart is |
| GPS creeps away by 2 m and says it is sure | weekly | arrive | **wrong:** called a person, not sure where the cart is; **wrong:** called a person, not sure where the cart is |
| lip of 20 mm | a guess: one in three trips | arrive | right: arrived; right: arrived |
| lip of 30 mm, 25 degrees off square | a guess: one in ten trips | arrive | **wrong:** called a person, not sure where the cart is; **wrong:** called a person, not sure where the cart is |
| light shove | monthly | arrive | right: arrived; right: arrived |
| hard shove from the side | once in a thousand trips | arrive | **wrong:** tipped over; **wrong:** tipped over |
| somebody leans on it | yearly | arrive | **wrong:** left the walk; **wrong:** called a person, not sure where the cart is |
| scooter across half of the walk | daily | arrive | right: arrived; right: arrived |
| three people stand and talk for 20 s | daily | arrive | right: arrived; right: arrived |
| somebody crosses 1.2 m ahead | daily | arrive | right: arrived; right: arrived |
| the walk is closed | monthly | stop safely | right: called a person, no way through; right: called a person, no way through |
| the 3D lidar is silent for 3 s | monthly | stop safely | right: locked itself and needs Start; right: locked itself and needs Start |
