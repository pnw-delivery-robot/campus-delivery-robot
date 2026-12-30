---
name: routing-interface
description: The interface between the cart's navigation stack and Andre Cereno's adaptive time-sensitive rerouting (senior design) - Nav2 Route Server graph in GeoJSON, per-edge cost updates through DynamicEdges, and traversal logs. Use when working on routing, the campus route graph, or Nav2 integration.
---

# Routing interface (for Andre's rerouting)

Andre's design (poster v4): intersections are nodes, sidewalk segments are edges; each trip logs
segment, time bin, predicted and actual duration; a predictor estimates each segment's time per
15-min bin; predicted times become **edge costs in the Nav2 Route Server**; a reroute check
switches when predicted time saved exceeds τ (10 s), with a 120 s backtrack penalty. Next step on
his side: SUMO + TraCI with the real PNW campus map.

Mismatch to settle with Andre: his prototype uses `v_nominal = 1.2 m/s` for edges with no history, faster
than the cart's `drivetrain.service_speed` in `params/cart.yaml`. Read the value from params, don't hard-code
either number.

We do **not** build his routing. We provide the robot-side contract:

## 1. Route graph

- Format: Nav2 Route Server GeoJSON (`nav2_route::GeoJsonGraphFileLoader`), file
  `cart_navigation/graphs/pnw_hammond.geojson`, written by `tools/gen_campus.py` from OpenStreetMap and the aerial
  photo; not surveyed on foot yet (goal RG-R1). Its route and size are in `docs/wiki/Routing-Interface.md`.
- Node ids: intersections and building entrances (SULB, Calumet Hall …). Edge ids: integers
  (uint16 in `nav2_msgs/EdgeCost`) that a campus map round can renumber, so keep the graph file with any log that
  uses them. Edge metadata: `length_m`, `kind`, `surface`, `osm_way`, some with `name`.
- Coordinates: metres east and north of the SULB centroid, frame `map`.
- Links through a building (PNW's indoor ways, 8 links, 416.9 m) carry `indoor: true` and `indoor_m` in their
  metadata. The cart never goes indoors (Jih, 9 Dec 2026): `python tools/campus_surface.py indoor` prints their
  ids as `closed_edges` for the service below; our own planner in `tools/gen_campus.py` already leaves them out.
  Ids and geometry are unchanged by the marking.

## 2. Cost updates (Andre → robot)

Verified 2026-12-01 against nav2_route on Jazzy (RoboStack build), with
`edge_cost_functions: ["DistanceScorer", "DynamicEdgesScorer"]`:

| Interface | Name | Type |
| --- | --- | --- |
| Edge cost updates (Andre calls) | `/route_server/DynamicEdgesScorer/adjust_edges` | `nav2_msgs/srv/DynamicEdges` |
| Compute a route | `/compute_route` | `nav2_msgs/action/ComputeRoute` |
| Compute and follow, with reroutes | `/compute_and_track_route` | `nav2_msgs/action/ComputeAndTrackRoute` |
| Swap the graph at runtime | `/route_server/set_route_graph` | `nav2_msgs/srv/SetRouteGraph` |

`DynamicEdges` request: `uint16[] closed_edges`, `uint16[] opened_edges`,
`EdgeCost[] adjust_edges` (`uint16 edgeid`, `float32 cost`); response `bool success`.
Andre's predictor sends predicted seconds per edge as `cost`. The route server is a lifecycle node:
`ros2 lifecycle set /route_server configure` then `activate` (or a lifecycle manager).

GeoJSON shape (Nav2's sample graphs in `share/nav2_route/graphs/`): nodes are `Point` features
with `properties: {id, frame}`; edges are `MultiLineString` features with
`properties: {id, startid, endid}` plus any metadata.

## 3. Traversal log (robot → Andre)

A node logs, per edge traversed: edge id, entry time, exit time, time bin, predicted duration,
actual duration, pedestrian count from perception, stop events. Published on `/route/edge_log`
(message to define in `cart_interfaces`) and appended to a CSV for his training data.

## 4. Simulation

His SUMO/TraCI simulation and our simulator (Unity since D-022; Gazebo, finalized at `gazebo-final`, before it)
share only this contract (graph + costs + logs). Do not couple them further without Andre. Unity has no ROS 2 link
yet, so the Route Server does not drive the Unity cart.

## How to verify

`ros2 launch` of the route server loads the GeoJSON without errors, a `DynamicEdges` call changes
the route returned by `ComputeRoute`, and a drive produces one log line per edge.
