# Routing interface (Andre ↔ robot)

Andre's rerouting and the robot share a contract, nothing else:

1. **Route graph**: Nav2 Route Server GeoJSON, `cart_navigation/graphs/pnw_hammond.geojson`, generated from
   OpenStreetMap by `tools/gen_campus.py`: 277 nodes (junctions, path ends, SULB and Calumet Hall doors),
   662 directed edges with `length_m`, `kind`, `surface`, `osm_way`. SULB → Calumet Hall is 276 m with no street
   crossing. Ids are stable for one OSM snapshot; re-extracting changes them.
2. **Edge costs, Andre → robot**: service `/route_server/DynamicEdgesScorer/adjust_edges`
   (`nav2_msgs/srv/DynamicEdges`: `closed_edges`, `opened_edges`, `adjust_edges[{edgeid, cost}]`).
   Predicted seconds per edge go in `cost`.
3. **Traversal log, robot → Andre**: per edge: id, entry/exit time, time bin, predicted and actual duration,
   pedestrian count, stops.

Routes: `/compute_route`, `/compute_and_track_route` actions. Verified on ROS 2 Jazzy, 2026-12-01.
Full details: the `routing-interface` skill in `campus-delivery-robot`.
Open item: Andre's prototype assumes 1.2 m/s nominal speed; the cart is slower: `drivetrain.service_speed` in
`params/cart.yaml` is its normal speed. Read it from there.
