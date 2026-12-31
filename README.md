# Last-Mile Campus Delivery Robot

Simulation playground and design source for a bare-bones delivery cart at Purdue University Northwest
(Hammond), driving between SULB and Calumet Hall: two driven wheels, two casters, an open frame and a cargo box
(decision D-013). The cart is described once in `params/cart.yaml`; the build123d CAD and
the Unity campus and cart are generated from it and from the measured campus in `worlds_src/`.

**The goal:** a working robot that tries new technology in the open, documented well enough that anyone can see how it works
and what is really proven.

| Start here | |
| --- | --- |
| [The goal](docs/GOAL.md) | what we are building and how we work toward it |
| [How the robot works](docs/how-it-works.md) | one delivery from start to end, what happens when something fails, and how sure we are |
| [The cart, explained](docs/cart-explained.md) | how the cart drives, sees, stops and gets its power, why each part, and why it is not ready to build |
| [How we test](docs/how-we-test.md) | which simulation tests become real tests, with their pass lines, and which never will |
| [What comes next](docs/roadmap.md) | the gaps that matter most, the steps to May 2027, and each team's list |
| [The readings the cart needs](docs/readings-the-cart-needs.md) | what every program waits for, what sends it on the real cart, and what nobody has written yet |
| [Reports by subject](docs/reports/README.md) | every dated test and measurement, 2 December on |
| [Ideas we tested](docs/ideas/README.md) | what we tried, what we kept and what did not work, with a one-page template for the next one |

> **Since 10 Dec 2026 Unity is the project's simulator (decision D-022).** Unity 6 with ML-Agents (`unity/`,
> `unity_bridge/`, `docs/unity/`) is the simulator of record: every new simulation result comes from it. The
> Gazebo simulator is finalized and dropped, and its files left `main` (D-024); the finalized version is the tag
> `gazebo-final` (also the branch `gazebo-archived`). `worlds_src/`, the campus generator, `params/cart.yaml` and the CAD stay in
> use: the Unity campus and cart are built from them. The ROS 2 code for the real cart stays.

| The cart as drawn on 30 Dec 2026, not ready to build | The campus in Unity (10 Dec 2026, simulation only) |
| --- | --- |
| ![The cart: two driven wheels, two casters, a cargo box and two small wheels in front against tipping](cad/renders/cart_iso.png) | ![The Student Union's west side in Unity](docs/reports/2026-12-10-unity-first-run/student_union_west.jpg) |

> **Simulation is for development, never for performance claims.** Results from this repo are labelled
> "simulation only". The Unity campus has no glare, rain or snow.

## What works today

As of 30 December 2026. **No cart is built and nothing has been tried on hardware.** "Simulated" means a simulated cart did it;
[how the robot works](docs/how-it-works.md) explains the levels and walks through one delivery. `log/STATUS.md` is the full list.

| Piece | How far it is | Evidence |
| --- | --- | --- |
| The PNW Hammond campus in Unity at 1:1, from OpenStreetMap, the 2023 aerial photo and public lidar | **simulated**: runs in Play mode with people and traffic; about 70 places still look wrong, and nobody has measured it on foot | [streets](docs/reports/2026-12-25-streets-and-rules/README.md), [accuracy](docs/campus-accuracy.md), top of [the log](log/LOG.md) |
| The cart driving in Unity | **simulated**: the empty route, four curbs, two ramps, braking, grass and a 20 mm lip pass; slow lips and hard tipping fail their tests | [cart tests](docs/unity/python-bridge.md#the-cart-in-play-mode-tests) |
| People on campus from a class timetable, walked by SUMO | **simulated**, invented people: the cart gets through; how many people is not known until somebody counts | [campus crowds](docs/campus-crowds.md) |
| How often the cart fails with things going wrong | **simulated, not good enough**: 68 of 100 whole trips lost with the cart's real software, 4 of them dangerous, all after shoves that the exam deals out more often than life (30 Dec); 15.8 % and 11.2 % of hard 12 m tests in two other simulators; the goal is under 5 % | [trip exam](docs/reports/2026-12-30-trip-exam/README.md), [failure rate](docs/reports/2026-12-25-failure-rate/README.md) |
| The cart's CAD: real mounts, brakes, front wheels, cut and print files | **calculated, not ready to build**: checked on the drawing only; $3,407 of the $3,500 it may cost, and the brakes just meet their aim with next to nothing to spare | [the cart, explained](docs/cart-explained.md) |
| Seeing and stopping: obstacles, curbs, safety monitor (ROS 2) | **simulated in Gazebo only**; code tests pass; Unity has no such sensors yet | [cart_perception](cart_perception/README.md) |
| Stopping when a sensor or command goes silent | **calculated**: code tests, and a run in ROS 2 on a computer; no real sensor | [how it sees and stops](docs/cart-explained.md#how-it-sees-and-decides-to-stop) |
| Driving by hand: one checked gamepad over keyboard over autonomy; a dead pad stops the cart ([how](docs/drive-by-hand.md)) | **calculated**: tests with a pretend gamepad, also on real ROS 2; no real gamepad tried | `python tests/teleop_mux_check.py`, `cart_perception/test/test_hand.py`, `test_pads.py` |
| The cart's log: why did it stop ([how](docs/cart-log.md)) | **calculated**: the real recorder with made-up messages; not on the cart | `tests/test_cart_log.py`, `tests/cart_log_check.py` |
| The loop that learns from every drive: what failed, why, what changed, and a test case of it ([how](tools/drive_loop/README.md)) | **simulated**: named the cause of 21 of 27 new drives from the cart's own log; no real drive yet | [report](docs/reports/2026-12-30-drive-loop/README.md) |
| Campus route map and its link to Andre's rerouting | **calculated**: map made and checked, connection tried on ROS 2; no route is re-planned on the cart yet | [routing](docs/wiki/Routing-Interface.md) |
| Python driving the Unity cart through its camera | **calculated**: tests pass without Unity; the two were never connected | [Python bridge](docs/unity/python-bridge.md) |
| Steering round things with Nav2, and knowing where it is | **simulated** in a light simulator of its own, not in Unity: the whole route 2 of 2, but long pieces 18 of 21 miss the 90 % pass line. Nothing on the real cart feeds it | [cart_navigation](cart_navigation/README.md) |
| Programs for the motors and every sensor of the real cart | **calculated**: wheels, tilt sensor, GPS and curb sensors work with pretend parts ([cart_base](cart_base/README.md), [cart_sensors](cart_sensors/README.md)); the two LiDARs' drivers are not installed, and the program that sends the route is off by default, tried in simulation only | [what each program waits for](docs/readings-the-cart-needs.md) |
| Stereo depth, a camera that names what it sees | **missing** | [sensors](docs/sensors.md) |

## Quickstart: the campus in Unity (simulation only)

On a Mac with Unity 6000.3.30f1 and the Unity CLI (checked on Jih's Mac, 10 Dec). Full steps: `docs/unity/README.md`
and the `unity-campus` skill.

```bash
pip install pyyaml numpy pillow matplotlib trimesh pygltflib scipy shapely opencv-python-headless
python tools/unity_look/build_all.py       # generator, truth and look layers, every check -> unity/com.pnw.campus-sim/Campus/
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll   # twice on a fresh project
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Report     # must report no errors
unity test unity/CampusSim --mode EditMode
```

The Python bridge (mlagents-envs 1.1.0 needs Python 3.10.1 to 3.10.12):

```bash
uv venv --python 3.10.12 .venv-unity && uv pip install --python .venv-unity/bin/python "./unity_bridge[test]"
.venv-unity/bin/python -m pytest unity_bridge/tests
```

## The real cart's ROS 2 code (Linux, conda/RoboStack, verified)

```bash
micromamba create -f environment.yml && micromamba activate cart-sim
export COLCON_LOG_PATH=build/colcon_log     # colcon's default log/ is our project log
colcon build && source install/setup.bash
python -m pytest cart_perception/test        # perception, curb detector, safety monitor logic
python -m pytest cart_navigation/test        # steering: local ground, snow filter, route
python tests/teleop_mux_check.py             # gamepad over keyboard over autonomy
```

CAD (separate toolchain, see [`cad/README.md`](cad/README.md)):

```bash
uv tool install cad && cad telemetry off && cad server start
cd cad && cad run src/checks.py && cad run src/exports.py
```

The finalized Gazebo simulator (history): `git checkout gazebo-final` (or the branch `gazebo-archived`), then that version's README
(`ros2 launch cart_bringup sim.launch.py`, `bash tests/ros_smoke.sh`, `python tests/drive_test.py --lip 0.03`).
Nobody keeps it passing.

macOS for the ROS 2 env, Windows (WSL2) and the dev container are not verified. RoboStack ships the same packages
for osx-arm64 and win-64, but nobody has run them all for this repo yet.

## Layout

```
params/cart.yaml        single source of truth: geometry, masses, motors, sensors
cad/                    build123d CAD of the cart: src/, renders/, checks.json (STEP is a build output)
unity/                  the simulator: Unity package com.pnw.campus-sim and project CampusSim
unity_bridge/           Python side of the ML-Agents bridge: camera in, drive commands out
worlds_src/             campus OSM extract (ODbL), Indiana aerial photo and elevation (CC0), USGS lidar tiles
                        (public domain) + hand additions
tools/                  gen_campus.py (campus generator) and the campus_*.py it uses, unity_export.py and
                        unity_look/ (the Unity campus), placement_search.py, power_budget.py, wasd_teleop.py
cart_perception/        perception, curb detector, safety monitor (ROS 2, for the real cart)
cart_bringup/           control.launch.py (command mux, gamepad)
cart_base/              the motor program: /odom, driving, the pulses for the brakes (pretend parts only)
cart_sensors/           the programs for GPS, tilt sensor and curb sensors (pretend parts only)
cart_navigation/        Nav2 round things on the walk, and where the cart is (simulation only), and graphs/: the Route Server's graph of the campus
                        walkways (generated from OSM)
cart_description/       ROS package: a copy of the params for the nodes and meshes/ from CAD
tests/                  unity_*_check.py and campus_*_check.py (no simulator), teleop checks; the Gazebo
                        tests are at the tag gazebo-final (D-024)
docs/                   unity/ (the simulator), sensors.md, references.md, reports/, spikes/, wiki/ (wiki source)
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
