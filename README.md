# Last-Mile Campus Delivery Robot

Simulation playground and design source for a six-wheel rocker-bogie delivery cart at Purdue University
Northwest (Hammond). The cart is described once in `params/cart.yaml`; the Gazebo model, the test worlds and
(soon) the build123d CAD are generated from it.

![The v0 cart in Gazebo](docs/img/cart_three_quarter.png)

> **Simulation is for development, never for performance claims.** Results from this repo are labelled
> "simulation only". Gazebo does not reproduce glare, rain or snow.

## What works today (2026-12-01)

| Piece | State | Evidence |
| --- | --- | --- |
| `params/cart.yaml` → Gazebo model, with param checks | working | `python tools/gen_model.py` |
| Rocker-bogie with differential, driving in Gazebo Harmonic | verified | [spike report](docs/spikes/2026-12-01-rocker-differential.md) |
| IMU, 2D LiDAR (RPLIDAR C1 placeholder specs), colour camera | working, headless | `tests/ros_drive_check.py` |
| ROS 2 Jazzy launch + bridge (`/cmd_vel`, `/odom`, `/tf`, `/imu`, `/scan`, `/camera/image`, `/joint_states`, `/ground_truth`) | working | `bash tests/ros_smoke.sh` |
| Datasheet-accurate sensor specs, depth camera, ToF, ultrasonics | not started | |
| Campus walkway world, lighting presets, pedestrians | not started | |
| build123d CAD, STEP export, renders | not started | |
| Dev container, CI | not started | |

## Quickstart (Linux, conda/RoboStack, verified)

```bash
micromamba create -f environment.yml && micromamba activate cart-sim
export COLCON_LOG_PATH=build/colcon_log     # colcon's default log/ is our project log
colcon build
source install/setup.bash
ros2 launch cart_bringup sim.launch.py            # headless; add gui:=true for the Gazebo window
# in a second terminal (same env, sourced):
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.5}}"
```

Tests:

```bash
bash tests/ros_smoke.sh                      # launches the sim, checks every topic and a 5 s drive
python tests/drive_test.py --lip 0.03        # Gazebo-only obstacle test, prints JSON
python tools/snapshot.py                     # saves pictures of the cart to docs/img/
```

macOS, Windows (WSL2) and the dev container are planned; see `docs/` once they are verified. RoboStack ships
the same packages for osx-arm64 and win-64, but nobody has run them for this repo yet.

## Layout

```
params/cart.yaml        single source of truth: geometry, masses, motors, sensors
tools/                  generators: gen_model.py (SDF), gen_world.py (test track), snapshot.py
cart_description/       ROS package; builds the model from params at colcon build time
cart_gazebo/            worlds, bridge config, rocker_differential.py (the differential)
cart_bringup/           sim.launch.py
tests/                  drive_test.py, ros_drive_check.py, ros_smoke.sh
docs/spikes/            short experiment reports with data
log/                    project log: read it before working, update it before finishing
goals/                  research goals for the team (also loaded by the Discord bot)
discord-bot/            team goals bot
```

## Rules

Read [`CLAUDE.md`](CLAUDE.md). The short version: never commit `.env` files, keys, webhook URLs, PUIDs,
emails or footage of real people; real values live in the team Discord's private resources channel.

License: Apache-2.0.
