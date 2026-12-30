## 2026-12-30 (the cart gets its route, piece by piece) · Claude, for Jih · feat/send-route
Goal: Jih, 30 Dec: "Write it", the program that sends the route to the real cart. Only the simulators sent one, so no trip could start.
Did: `cart_navigation`, program `route_sender`: the shortest way of the route graph, from where the cart stands to the next stretch that a person drives, there or back. `config/by_hand.json` lists those
stretches. Jih has not said which part the cart drives, so for now a person drives the service drive (17 to 55 m) and the last 33 m. `send_route:=true` switches it on.
It never starts a trip: a route goes out only while the autopilot is locked or just after a press of Start, and after every trip it locks the autopilot again.
The search in the graph moved from `tools/walk_map.py` into the package, so the walk map and the route come from the same lines. Andre's rerouting plans on the same graph, but nothing carries its way to
`/route` yet, and it needs the Route Server; the two must not run together.
Evidence, SIMULATION ONLY: `tests/route_sender_check.py`, 6 of 6: the real `route_sender`, `route_feed`, `hand_drive` and `twist_mux` with a pretend Nav2 that drives straight to its goals. No drive with the
real Nav2 along these pieces yet.
Next: Jih decides which stretches the cart may drive.
