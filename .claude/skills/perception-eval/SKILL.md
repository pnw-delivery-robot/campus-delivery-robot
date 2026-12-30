---
name: perception-eval
description: The rules, metrics and method for evaluating the cart's perception (camera, LiDAR, fusion, ToF curb detection, SLAM) against the funded research proposal's targets, per lighting preset, with baselines. Use when building or running the evaluation harness or reporting perception results.
---

# Perception evaluation

Status: the MVP harness for simulation was Gazebo's and is at the tag `gazebo-final` (D-024):
`tests/campus_perception_eval.py` (people, campus) and `tests/curb_eval.py` (ToF on the test track). No Unity
version and no rosbag input for real data yet. These are the fixed rules it must follow.

## Targets (from the research proposal)

| Metric | Target |
| --- | --- |
| Obstacles/pedestrians detected within 3 m | ≥ 95 % in day, dusk and dark |
| Curbs/drop-offs detected within 2 m | ≥ 90 % |
| Median distance error | < 10 cm |
| Sensor reading → detection result | < 150 ms (measured on the Jetson, not in sim) |
| Localization drift | < 1 % of distance driven; slam_toolbox vs RTAB-Map |
| Baselines | every result vs camera-only and LiDAR-only |

## Rules

- **Simulation is for development, never for performance claims.** Every sim report is stamped
  "SIMULATION ONLY" in its title. The simulator (Unity since D-022) has no glare, rain or snow.
- Fusion rule: never discard a LiDAR detection because the camera sees nothing.
- Ground truth in sim: the simulator's own poses (in Unity the cart's 4-number observation and the scene's
  objects; in Gazebo, history at `gazebo-final`, `/ground_truth` and actor poses), never the system under test.
  The live-sim scoring (`tests/campus_perception_eval.py`) ran in Gazebo; no Unity version yet.
- Latency = detection publish time − sensor header stamp. Claims only from the Jetson.
- Detector: RF-DETR Nano (Apache-2.0). YOLO (Ultralytics) is AGPL-3.0: do not add it.
- The OAK-D Lite is passive stereo: no depth in the dark. Night detection relies on LiDAR.
- The harness takes a rosbag + ground-truth source, so the same code scores real bags later.

## Report format

`docs/reports/<date>-<what>/README.md`, with a line in `docs/reports/README.md`: setup (world, preset, commit), per-preset table with all metrics
and both baselines, plots, failures with example frames, and what changed since the last report.

## How to verify

The report names its commit, every number traces to a bag in the run folder, and the title says
SIMULATION ONLY.
