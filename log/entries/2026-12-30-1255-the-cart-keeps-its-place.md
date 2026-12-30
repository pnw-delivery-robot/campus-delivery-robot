## 2026-12-30 (the cart keeps its place when parked cars change and GPS lies) · Claude, for Jih · fix/place-among-parked-cars
Goal: Jih, 30 Dec: "i dont want the robot getting stuck or tipped. say 5-10 for every 100 trips." The trip exam lost 34 of 100 trips because the cart lost its place, more than anything else.
Did: three changes to `cart_navigation/`, each behind a switch that is off by default: `cars_out` (what stands in a car park is no landmark), `witnesses` (the map or today's surroundings decide between GPS
and the wheels), `unsure_for` (stand and wait 90 s for a sure position, not 30 s). `tools/position_trips/` drives the position program over a whole trip in a minute and a half, for trying things out.
Result, SIMULATION ONLY, 24 fresh trips of the frozen exam driven with and without, counted by an agent that did not write the change: **lost over the position 11 before, 0 after; arrived 3 before, 14 after.** Four of
the eleven additional arrivals are luck at slab edges and a chair. Nobody ended sure of a wrong place on either side. In 5 trips it was the longer wait that saved it.
Planted faults: of 124, 19 end sure of a wrong place with the switches off and 6 with them on, all six a push or spinning wheels while GPS is gone or wrong. With every guess drawn over a wide range 40 of 48 quick trips
arrive and 8 call a person; what matters most is whether cars stand where our list of car parks says.
Mistakes of mine on the way: the first exam run was stopped after 7 trips, because a cart with slipping wheels at a slab edge stayed unsure for good; it was changed and the seeds moved on. A reviewing agent found
five holes in the first version, all closed with tests.
Evidence: `docs/ideas/2026-12-30-position-parked-cars.md`; `python -m pytest cart_navigation/test`, 106 passed; the recordings are in the project files, not here.
Not done: nothing on hardware; the Pi's load with the switches on is not measured. The switches are off until Jih turns them on.
Next: the 10 of 24 trips still lost are slab edges (6), a bin (2), a shove and the time limit. In January: how long GPS lies on the route, and where cars really stand (BLOCKERS).
