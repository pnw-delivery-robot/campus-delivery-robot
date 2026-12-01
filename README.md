# Last-Mile Campus Delivery Robot

Simulation playground and design source for a six-wheel rocker-bogie delivery cart at Purdue University
Northwest (Hammond), driving between SULB and Calumet Hall. The cart is described once in `params/cart.yaml`;
the build123d CAD, the Gazebo model and the test worlds are all generated from it.

| CAD (build123d) | In Gazebo |
| --- | --- |
| ![CAD v0](cad/renders/cart_iso.png) | ![The cart in Gazebo](docs/img/cart_three_quarter.png) |

> **Simulation is for development, never for performance claims.** Results from this repo are labelled
> "simulation only". Gazebo does not reproduce glare, rain or snow.

## What works today (2026-12-01)

| Piece | State | Evidence |
| --- | --- | --- |
| `params/cart.yaml` → Gazebo model, with param checks | working | `python tools/gen_model.py` |
| Rocker-bogie with differential, driving in Gazebo Harmonic | verified | [spike report](docs/spikes/2026-12-01-rocker-differential.md) |
| IMU, 2D LiDAR (RPLIDAR C1 datasheet range; 240° arc the body leaves clear), colour camera, two TF-Luna ToF curb sensors | working, headless | `tests/ros_drive_check.py` |
| ROS 2 Jazzy launch + bridge (`/cmd_vel`, `/odom`, `/tf`, `/imu`, `/scan`, `/camera/image`, `/tof/left`, `/tof/right`, `/joint_states`, `/ground_truth`) | working | `bash tests/ros_smoke.sh` |
| build123d CAD → STEP, renders, sim meshes, design checks | working (concept v0, for Adrian) | `cad/README.md`, `cad/checks.json` |
| Nav2 Route Server interface for Andre's rerouting | interface verified, no campus graph yet | `routing-interface` skill |
| Stereo depth, ultrasonics, IMU noise from datasheets | not started | `docs/sensors.md` |
| Campus walkway world, lighting presets, pedestrians | not started (route survey RG-R1) | |
| Dev container | not started | |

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

CAD (separate toolchain, see [`cad/README.md`](cad/README.md)):

```bash
uv tool install cad && cad telemetry off && cad server start
cd cad && cad run src/checks.py && cad run src/exports.py
```

Watch the sim from a browser: `ros2 launch foxglove_bridge foxglove_bridge_launch.xml`, then open
Foxglove and connect to `ws://localhost:8765`.

macOS, Windows (WSL2) and the dev container are planned; see `docs/` once they are verified. RoboStack ships
the same packages for osx-arm64 and win-64, but nobody has run them for this repo yet.

## Layout

```
params/cart.yaml        single source of truth: geometry, masses, motors, sensors
cad/                    build123d CAD of the cart: src/, renders/, checks.json (STEP is a build output)
tools/                  gen_model.py (SDF), gen_world.py (test track), snapshot.py, compare_renders.py
cart_description/       ROS package; builds the model from params at colcon build time; meshes/ from CAD
cart_gazebo/            worlds, bridge config, rocker_differential.py (the differential)
cart_bringup/           sim.launch.py
tests/                  drive_test.py, ros_drive_check.py, ros_smoke.sh
docs/                   sensors.md (cited specs), references.md (reading list), spikes/, wiki/ (wiki source)
goals/                  research goals; seeded as GitHub issues by .github/workflows/seed-issues.yml
log/                    project log: read it before working, update it before finishing
.claude/skills/         skills for Claude Code agents (see VENDORED.md)
```

## How we work

- Research goals and tasks are [GitHub issues](../../issues); the team board is the org Project.
- The `#goals` channel in the team Discord shows issue and PR activity (GitHub webhook).
- Every PR updates `log/` (see [`CLAUDE.md`](CLAUDE.md)). The wiki has onboarding per OS and per role.

## Rules

Read [`CLAUDE.md`](CLAUDE.md). The short version: never commit `.env` files, keys, webhook URLs, PUIDs,
emails or footage of real people; real values live in the team Discord's private resources channel.

License: Apache-2.0.
