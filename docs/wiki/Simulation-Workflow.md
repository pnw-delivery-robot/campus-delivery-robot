# Simulation workflow

> Simulation is for development, never for performance claims. Label results "simulation only".
> Since 10 Dec 2026 (D-022) the simulator is **Unity 6 with ML-Agents**. The Gazebo simulator is finalized at the
> tag `gazebo-final` and kept as history.

| Command | What it does |
| --- | --- |
| `python tools/unity_look/build_all.py` | runs the campus generator, writes the truth and look layers into `unity/com.pnw.campus-sim/Campus/` and checks every layer (no Unity needed) |
| `unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll` | builds the campus scene, the cart and the walk-around camera (if it exits 2, run the same line again) |
| `... CampusBatch.Report -outDir <dir>` | `campus_report.json`: layers, colliders, doors, NavMeshes, anchors at 1:1; fails on any error |
| `... CampusBatch.Screenshot -outDir <dir>` | three pictures: the overview, the main walk at eye height, the Student Union's west side; and close-ups, listed in `docs/unity/life.md` |
| `unity test unity/CampusSim --mode EditMode` | the EditMode tests (124 pass, none fails, on 25 Dec) |
| `python -m pytest unity_bridge/tests` | the Python side of the bridge, no Unity (Python 3.10.12) |
| `python -m unity_bridge.run_vision --model unity_bridge.demo_models:walkway_follower --steps 300` | a vision model drives the cart from its camera; press Play within 120 s (never run yet) |

Full steps: `docs/unity/README.md` and the `unity-campus` skill. Python gets the `ego` camera (640 × 360) and four
numbers (east, north, heading, speed: the simulator's truth) and sends a forward speed and a turn rate
(`docs/unity/python-bridge.md`).

Not in Unity yet: the 2D and 3D LiDARs, the ToF curb sensors, IMU, GPS, the safety monitor.
Unity tests drive the cart along the route, against curbs, up ramps and over a 20 mm lip, and these pass. The lawn test passes only
with a short motor burst (`log/STATUS.md`).
Slow lips and hard tipping fail: for those two the Gazebo tests at `gazebo-final` stay the evidence.

![Campus map](https://raw.githubusercontent.com/pnw-delivery-robot/campus-delivery-robot/main/docs/img/pnw_hammond_map.png)

Changing the campus: `worlds_src/` and the generator, never the Unity scene (the `campus-replica` skill).
Adding a sensor: datasheet first (`docs/sensors.md`), then the `add-sensor` skill.

## Gazebo (finalized, history)

`git checkout gazebo-final` (or the branch `gazebo-archived`) gives the Gazebo simulator as it was finalized: `ros2 launch cart_bringup sim.launch.py`,
`bash tests/ros_smoke.sh`, `python tests/drive_test.py --lip 0.03`, `python tests/campus_route_drive.py`,
`python tools/dr_batch.py`. Nobody keeps them passing, and their results say nothing about Unity until reproduced
there.
