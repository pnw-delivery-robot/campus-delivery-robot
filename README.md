# Last-Mile Campus Delivery Robot

Simulation playground and design source for a bare-bones delivery cart at Purdue University Northwest
(Hammond), driving between SULB and Calumet Hall: two driven wheels, two casters, an open frame and a bucket
(decision D-013, `docs/design-v2.md`). The cart is described once in `params/cart.yaml`;
the build123d CAD, the Gazebo model and the test worlds are all generated from it.

> **9 Dec 2026: the Gazebo simulator is frozen (decision D-018).** The simulator is moving to Unity 6 with
> ML-Agents. The Gazebo files stay in the repo as they were on that day (branch `frozen/gazebo-2026-12-09`) and
> nobody keeps them passing. `worlds_src/`, the campus generator, `params/cart.yaml` and the CAD stay in
> use: the Unity campus and cart are built from them.

| CAD (build123d) | In Gazebo |
| --- | --- |
| ![CAD v2](cad/renders/cart_iso.png) | ![The cart in Gazebo](docs/img/cart_three_quarter.png) |

> **Simulation is for development, never for performance claims.** Results from this repo are labelled
> "simulation only". Gazebo does not reproduce glare, rain or snow.

## What works today (2026-12-02)

| Piece | State | Evidence |
| --- | --- | --- |
| `params/cart.yaml` → Gazebo model, with param checks | working | `python tools/gen_model.py` |
| Two driven wheels and two swivel casters, driving in Gazebo Harmonic: turns at the commanded rate, crosses a 30 mm lip at 0.6 m/s, no tip under 2.5 m/s² braking | working, simulation only | [cart v2 report](docs/reports/2026-12-02-cart-v2/) |
| Manual driving: gamepad or keyboard over autonomy, through one command mux | working in simulation; no real gamepad tried | `python tests/teleop_mux_check.py` |
| IMU, 2D LiDAR (RPLIDAR C1 datasheet range; 230° arc the frame leaves clear), colour camera, two VL53L1X ToF curb sensors (two zones each) | working, headless | `tests/ros_drive_check.py` |
| ROS 2 Jazzy launch + bridge (`/cmd_vel`, `/odom`, `/tf`, `/imu`, `/scan`, `/camera/image`, `/tof/left`, `/tof/right`, `/joint_states`, `/ground_truth`) | working | `bash tests/ros_smoke.sh` |
| build123d CAD → STEP, renders, sim meshes, design checks | working (concept v2, for Adrian) | `cad/README.md`, `cad/checks.json` |
| Nav2 Route Server interface for Andre's rerouting | interface verified, no campus graph yet | `routing-interface` skill |
| Stereo depth, IMU noise from datasheets | not started | `docs/sensors.md` |
| PNW Hammond campus world: 2023 aerial photo, roads at road level with lawns and walkways one curb (0.15 m) higher, generated curb ramps, real trees from public lidar, walking people, lighting presets, walkway route graph | working, unsurveyed (Calumet Hall traced ±5 m, ramps generated, one curb height) | `docs/reports/2026-12-02-campus-levels/`, `docs/img/campus_levels_map.png` |
| Domain randomization: 200 flawed carts on the test track | 93 % finish; steps ≥ 30 mm are the weak point | [spike](docs/spikes/2026-12-01-domain-randomization/README.md) |
| Turning (skid steer) | **fails at rated motor torque**: steering decision needed (RG-D7) | same spike, part 2 |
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

Campus and robustness:

```bash
ros2 launch cart_bringup sim.launch.py world:=$(ros2 pkg prefix cart_gazebo)/share/cart_gazebo/worlds/pnw_hammond.sdf
python tools/dr_batch.py --runs 50 --jobs 4      # domain randomization batch on the test track
python tests/turn_test.py --grid                 # can the cart turn?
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
tools/                  gen_model.py (SDF), gen_world.py (test track), gen_campus.py (campus), dr_batch.py,
                        snapshot.py, compare_renders.py
cart_description/       ROS package; builds the model from params at colcon build time; meshes/ from CAD
cart_gazebo/            worlds, bridge config, pedestrians, route follower
cart_bringup/           sim.launch.py, campus.launch.py, control.launch.py (command mux, gamepad)
cart_navigation/graphs/ Nav2 Route Server graph of the campus walkways (generated from OSM)
worlds_src/             campus OSM extract (ODbL), Indiana aerial photo and elevation (CC0), USGS lidar tiles
                        (public domain) + hand additions; tools/gen_campus.py builds the world,
                        tools/campus_lidar.py derives car surfaces and trees from the lidar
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

License: Apache-2.0. Campus map data © OpenStreetMap contributors, ODbL 1.0 (`worlds_src/`); aerial photo and
elevation: Indiana Geographic Information Office (CC0); lidar: USGS 3D Elevation Program (public domain).
