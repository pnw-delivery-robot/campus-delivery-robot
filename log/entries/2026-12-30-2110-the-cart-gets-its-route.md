## 2026-12-30 (the cart gets its route, piece by piece) · Claude, for Jih · feat/send-route
Goal: Jih, 30 Dec: "Write it", the program that sends the route to the real cart. Only the simulators sent one, so no trip could start.
Did: `cart_navigation`, program `route_sender`: the shortest way of the route graph, from where the cart stands to the next stretch that a person drives, there or back. `config/by_hand.json` lists those
stretches. Jih has not said which part the cart drives, so for now a person drives the service drive (16 to 57 m) and the last 33 m. `send_route:=true` switches it on.
It never starts a trip: a route goes out only while the autopilot is locked or just after a press of Start, and after every trip it locks the autopilot again.
The search in the graph moved from `tools/walk_map.py` into the package, so the walk map and the route come from the same lines. Andre's rerouting plans on the same graph, but nothing carries its way to
`/route` yet, and it needs the Route Server; the two must not run together.
Evidence, SIMULATION ONLY: `tests/route_sender_check.py`, 10 of 10: the real `route_sender`, `route_feed`, `hand_drive` and `twist_mux` with a pretend Nav2 that drives straight to its goals.
`tests/route_drive_check.py`, 5 of 5 pieces with the real Nav2 on an empty, flat campus with a cart without weight: before the service drive, round the two corners at 104 m, before the road to Calumet Hall,
and two on the way back. It stood 0.3 to 0.6 m before each end, never left the walk map and never went backwards.
A second agent attacked it: nine faults, mended with tests. The worst: a press of Start could drive on to Calumet Hall although the way back was asked for, and a `route_feed` that died was told to nobody.
GitHub found a tenth, in one run of three: a new `route_feed` that is heard late, or says the dead one's last words again, drove on without a new press of Start. `route_sender` now knows the programs apart, not only their words.
Open: a wrong place that the position program calls sure, by more than half a metre at the edge of a stretch.
Next: Jih decides which stretches the cart may drive.
