# Routing interface (Andre ↔ robot)

The rerouting runs on the cart's Raspberry Pi 5, not on the Jetson (Jih, 26 Dec 2026). It is Andre's averages of how long each stretch of
walk took before, not AI. Andre's rerouting and the robot share a contract, nothing else:

1. **Route graph**: Nav2 Route Server GeoJSON, `cart_navigation/graphs/pnw_hammond.geojson`, generated from
   OpenStreetMap by `tools/gen_campus.py`: 335 nodes (junctions, path ends, SULB and Calumet Hall doors),
   798 directed edges with `length_m`, `kind`, `surface`, `osm_way`. SULB → Calumet Hall is 325.5 m on the map,
   along the middle of the walks, with no street crossing. Nobody has measured it on foot. It starts where the walk
   ends, about 7 m from SULB's west door; the last 34 m, over the drive to Calumet Hall's glass door, are estimated.
   A campus map round can renumber the ids (last on 26 Dec 2026): look points up by position, and use them only with the graph file they came from.
2. **Edge costs, Andre → robot**: service `/route_server/DynamicEdgesScorer/adjust_edges`
   (`nav2_msgs/srv/DynamicEdges`: `closed_edges`, `opened_edges`, `adjust_edges[{edgeid, cost}]`).
   Predicted seconds per edge go in `cost`.
3. **Traversal log, robot → Andre**: per edge: id, entry/exit time, time bin, predicted and actual duration,
   pedestrian count, stops.

Routes: `/compute_route`, `/compute_and_track_route` actions. Verified on ROS 2 Jazzy, 2026-12-01.
Full details: the `routing-interface` skill in `campus-delivery-robot`.
Open item: Andre's prototype assumes 1.2 m/s nominal speed; the cart is slower: `drivetrain.service_speed` in
`params/cart.yaml` is its normal speed. Read it from there.
Until Andre's rerouting steers, `route_sender` in `cart_navigation` gives the cart the shortest way in this graph, on `/route` (`nav_msgs/Path`, frame `map`).
Whoever steers instead has to send `/route` in its place, and only while the autopilot is locked or just after a press of Start.
