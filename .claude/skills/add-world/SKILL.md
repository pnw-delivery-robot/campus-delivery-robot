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

## SULB → Calumet Hall walkway (planned, issue RG-R1 first)

Build it from the route survey (GPS track, photos, measured lips and ramps), not from guesses.
Until the survey: generic 400 m walkway, a 1:12 ramp, a 30 mm lip, one driveway crossing.
Features to include: curbs and curb cuts, drop-offs, benches, trash cans, bikes/scooters, light
poles, building entrances.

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
