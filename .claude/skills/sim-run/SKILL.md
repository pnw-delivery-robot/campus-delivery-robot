---
name: sim-run
description: Run the campus delivery cart simulation in Unity (the simulator since D-022) - build the campus scene through the Unity CLI, walk it or drive the cart in Play mode, drive it from Python through ML-Agents, save frames and screenshots as evidence, and check it with the CampusBatch report and the EditMode tests. Also how to reach the finalized Gazebo simulator (tag gazebo-final) as history. Use whenever someone needs the sim running, a recording, or evidence from a drive.
---

# Running the simulation (Unity)

The simulator is Unity 6 with ML-Agents (D-022, `docs/unity/README.md`). Building and checking the campus inside
Unity, step by step and with the failure fixes, is the `unity-campus` skill: follow it for anything that builds.
This page is the short version for running, driving and taking evidence. Every result is **simulation only**.

## Build and start

```bash
python tools/unity_look/build_all.py                       # generator, truth and look layers, every check
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll   # if it exits 2, run it again
unity open unity/CampusSim --until-ready                   # the Editor opens the campus scene
```

Then press Play (`unity command editor.playmode start`, or in the Editor). Never change the campus in the scene:
change `worlds_src/`, the generator or `params/cart.yaml` and rebuild.

## Drive

- **By hand:** click in the Game view, W A S D and the mouse walk the campus (Shift runs, F flies); **C** gives
  W A S D to the cart while Python is not connected (`docs/unity/life.md`, walk-around camera).
- **From Python** (Python 3.10.12, `docs/unity/python-bridge.md`): start this, then press Play within 120 s.

```bash
python -m unity_bridge.run_vision --model unity_bridge.demo_models:walkway_follower \
    --steps 300 --save-frames runs/<date>-<what>
```

Any function frame -> (forward m/s, turn rad/s) can be the model. Python gets the `ego` camera (640 x 360) and four
numbers (east, north, heading, speed): the simulator's truth, never a measurement.

## Record and see it

- Frames: `--save-frames` writes one PNG per step and a `steps.csv`. `runs/` holds no real people, but keep the
  habit: recordings of real people never go in git (IRB).
- Pictures: `unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Screenshot -outDir <dir>`
  (overview, the main walk at eye height, the Student Union's west side, and close-ups listed in `docs/unity/life.md`). Look at every one: pink is a missing
  shader, black is no light or a camera inside a wall.

## How to verify

`CampusBatch.Report` with no errors (anchors "1:1, X east, Z north", layers, doors, NavMeshes) and
`unity test unity/CampusSim --mode EditMode` exit 0. The Python link has never been run yet
(`log/BLOCKERS.md`): its first run is itself the result to write in a log entry (`log/entries/`).

Not in Unity yet: the LiDARs, ToF curb sensors, IMU, GPS, the safety monitor, curb lips on the campus. Drives over lips,
against curbs, on grass and along the route: `CartDriveTests` and `CartCampusTests` (PlayMode). Some of them are red: `CLAUDE.md` section 6 and `log/STATUS.md`.

## Gazebo (finalized, history)

The Gazebo simulator is finalized at the tag `gazebo-final` (`0449e7f`, also the branch `gazebo-archived`) and nobody keeps
it passing. To look at
it: `git checkout gazebo-final`, the `cart-sim` conda env, `colcon build`, then `ros2 launch cart_bringup
sim.launch.py` (headless; `gui:=true` for the window) or `campus.launch.py` (route follower, people, perception),
`bash tests/ros_smoke.sh` and `python tests/drive_test.py`. That version of this skill has the topics, the
rosbag command and the known behaviour. A Gazebo result says nothing about Unity until it is reproduced there.
