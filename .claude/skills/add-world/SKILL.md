---
name: add-world
description: Create or extend a Gazebo world for the delivery cart - the test track, the SULB to Calumet Hall walkway, obstacles, pedestrians and day/dusk/night lighting. Use when a task needs a new world, new obstacles or lighting presets.
---

# Worlds

Worlds are generated, like the cart. `tools/gen_world.py` writes the test track (left-side bump,
full-width step, 1:12 ramp, two LiDAR posts). Generated worlds are never edited by hand.

## Add a world

1. Write a generator `tools/gen_world_<name>.py` (copy `gen_world.py`'s structure: `static_box`
   helpers, physics, the Physics/UserCommands/SceneBroadcaster systems, Sensors + Imu systems when
   `--sensors`, and `<include><uri>model://cart</uri>`).
2. Keep `real_time_factor` 1 for launches and 0 (as fast as possible) for tests.
3. Install it: add a custom command in `cart_gazebo/CMakeLists.txt` like the test track's.
4. Launch: `ros2 launch cart_bringup sim.launch.py world:=$(ros2 pkg prefix cart_gazebo)/share/cart_gazebo/worlds/<name>.sdf`.

## PNW Hammond campus (built 2026-12-01 from OpenStreetMap)

`tools/gen_campus.py` (see also the `campus-replica` skill and `docs/campus-sources.md`) builds `cart_gazebo/worlds/pnw_hammond.sdf` and the Nav2 route graph
`cart_navigation/graphs/pnw_hammond.geojson` from `worlds_src/pnw_hammond_osm.json` (OSM extract, ODbL,
local metres, origin at the SULB centroid) plus `worlds_src/pnw_hammond_extra.yaml` (things OSM lacks:
Calumet Hall's footprint is a guess; delivery endpoints).

- Flags: `--lighting day|overcast|dusk|night`, `--clutter N --seed S` (random benches, bins, poles,
  trees beside walkways), `--sensors`, `--rtf 0` for tests, `--route-json` for the SULB → Calumet route.
- Keep many small shapes in ONE static link (visuals and collisions with their own `<pose>`):
  hundreds of separate links made DART crawl.
- Replace guesses with the route survey (RG-R1): door positions, lips, ramps, curb cuts, surfaces.
  Edit `pnw_hammond_extra.yaml`, never the generated files. Re-extracting OSM changes graph ids:
  tell Andre first (his edge costs are keyed by id).
- Test: `python tests/campus_route_drive.py` drives the route with pure pursuit on ground truth.
- Ground is the 2023 IndianaMap aerial photo (`--ground photo`, default). People walk (`ped_N`, moved by
  `cart_gazebo/scripts/pedestrians.py`). Still missing: slopes (DART heightmaps misbehave), real curb
  cuts, street lights for night, facades.

## Lighting presets

One world, three `<light>` and `<scene>` settings selected by a generator flag: `day` (sun high,
ambient bright), `dusk` (sun low, warm, long shadows), `night` (sun off, street-light point lights).
The perception evaluation runs every preset.

## Pedestrians

Gazebo `<actor>` elements with scripted trajectories (walking skin from Gazebo Fuel, cached
offline in `cart_gazebo/models/` with its license). Actors give ground truth for detection metrics.

## How to verify

`gz sdf -k <world>.sdf` is valid, `python tools/snapshot.py`-style picture shows the scene, and
`tests/drive_test.py` (or a world-specific test) runs headless to completion.
