# SIMULATION ONLY: perception MVP on the PNW campus world (2026-12-02)

> **SUPERSEDED CART (2026-12-02).** This report was made with the six-wheel rocker-bogie cart, which decision
> D-013 replaced with two driven wheels and two casters. The method and the campus world still apply; the
> cart numbers do not. Current results: `docs/reports/2026-12-02-cart-v2/` and `docs/reports/2026-12-03-iteration/`.

Setup: `ros2 launch cart_bringup campus.launch.py` (campus from OpenStreetMap, 12 walking people, 60 pieces
of street furniture, seed 1), cart driving SULB → Calumet Hall with pure pursuit on ground-truth pose,
perception from `cart_perception`. Cart is the **what-if model** (stall torque, grip 0.5) because the params
cart cannot turn (RG-D7). Ground truth: Gazebo poses. People are simple shapes (legs, torso, head).
Scored by `tests/campus_perception_eval.py` and `tests/curb_eval.py`. Software rendering, ~0.3x real time.

## People (LiDAR tracks vs ground truth, match radius 0.5 m)

| Metric | Target | Day (315 s, full route) | Night (110 s, 34 % of route) |
| --- | --- | --- | --- |
| Recall within 3 m | ≥ 95 % | **97.4 %** (156 samples) | **95.6 %** (91 samples) |
| Recall 3–8 m | – | 97.8 % (1067) | 100 % (156) |
| Median position error | < 10 cm | **12.5 cm: misses the target** | 15 cm: misses |
| Tracks within 8 m that match nothing real | – | 0 | 0 |
| Safety stops / closest approach / collisions | – | 5 / 0.53 m / 0 | 4 / 0.53 m / 0 |

- Night equals day here only because Gazebo's LiDAR ignores lighting. The camera image is nearly black at
  night; that part is realistic (the OAK-D Lite is passive).
- The position error is the gap between a person's centre and the centroid of the leg points the LiDAR
  sees, plus motion between scans at 10 Hz. A leg-pair model or camera depth should fix it.
- Baselines (camera-only, LiDAR-only) are not separate yet: this MVP *is* LiDAR-only detection with a
  camera overlay. No camera detector has been run.

![day](day_person.png) ![group](day_group.png)

In the second image two people further back have no box: at that moment they were hidden from the LiDAR
plane by the person in front (counted as not visible, so not as misses).

## Curbs and steps (ToF, test track, 0.5 m/s)

| Event | Flagged | Warning before the front tyre |
| --- | --- | --- |
| 30 mm bump, left side | yes | 0.25 m |
| 30 mm step up | yes | 0.27 m |
| 30 mm step down | yes | 0.29 m |
| 1:12 ramp start | yes | 0.17 m |
| False flags on flat ground | 0 of 110 samples | |

Detection target (≥ 90 % within 2 m) is not measurable with four events; all four were caught. **The
warning distance is the problem**: the beam meets the ground 0.31 m ahead of the front tyre, and the cart
needs ~0.5 m to stop from 0.5 m/s (0.3 s reaction + braking). Options for the hardware: pitch the TF-Lunas
at ~20° instead of 30° (reach ~0.55 m further, half the height resolution), mount them higher, or use the
depth camera for drop-offs. Auto-zero at start-up removed the false flags (sensor reads 0.393 m, not the
geometric 0.400 m, because the cart sits ~3 mm low on its suspension).

## What changed

First report. Files: `metrics_day.json`, `metrics_night.json`, `curb.json`.
