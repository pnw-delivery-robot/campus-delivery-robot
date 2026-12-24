# cart_perception: perception MVP

Ran in the Gazebo simulator, finalized at the tag `gazebo-final` (D-022); the same nodes are meant for the
Jetson with the real sensors later. The simulator is Unity now, and Unity has no ROS 2 link or LiDAR/ToF sensors
yet, so today only the logic tests run these nodes.

```
/scan ──► lidar_obstacles ──► /perception/obstacles (vision_msgs/Detection3DArray, tracked, base_link)
             │  clusters → tracks (odom frame, alpha-beta)      /perception/markers (Foxglove / RViz)
             ▼
/camera/image ─► camera_fusion ──► /perception/image_annotated, /perception/detections_2d
                 (projects LiDAR tracks into the image; optional RF-DETR labels; LiDAR never dropped)
/tof/left,right ─► curb_detector ──► /perception/curb, drop_left, drop_right, drop_ahead
/lidar3d/points ─► front_clearance ──► /perception/clear_3d
/scan + clear_3d + drop_left, drop_right + /cmd_vel_in ─► safety_monitor ──► /cmd_vel, /perception/stop, /perception/safety
```

| Node | Does | Key parameters |
| --- | --- | --- |
| `lidar_obstacles` | splits the scan where neighbouring points are > 0.35 m apart; clusters ≤ 1.8 m wide are obstacles, wider ones are structure (walls); nearest-neighbour tracking with velocity; "moving" above 0.4 m/s | `cluster_gap`, `max_width`, `gate` |
| `curb_detector` | each VL53L1X is read as a near and a far zone: two ground points give the slope ahead. Up to a legal 1:12 ramp either way is `ok`; steeper falling is `drop` (so is no reading), steeper rising is `rise`. Median of 3, slope offset zeroed at start-up. Also publishes a walking-pace speed limit while the ground ahead slopes at all |
| `camera_fusion` | draws every LiDAR track as a box on the camera image; with `detector:=rfdetr` labels tracks that overlap a camera detection (not run yet in this repo) | `detector`, `detector_every` |
| `safety_monitor` | corridor = cart width + 15 cm; stop inside the stopping distance (v²/2a + v·0.3 s + 0.6 m, min 0.8 m), slow down up to 2x that + 1 m, stop on a drop-off; resumes after 1 s clear; turning in place allowed, slowly; no movement at all while an input is silent (next section) | `decel`, `margin`, `buffer` |

Mount poses come from `params/cart.yaml` (installed copy in `cart_description/share/.../params`).

## Silence means stop

The safety monitor sends `/cmd_vel` 20 times a second, whether or not anyone commands the cart. It sends zero:

| When | Limit (parameter) | First word of `/perception/safety` |
| --- | --- | --- |
| no command | 0.3 s (`cmd_timeout`) | `no-command` |
| no 2D scan, or under 10 returns that are not the cart itself | 0.4 s (`scan_timeout`, `scan_min_points`) | `no-data:2d-lidar` |
| no 3D clearance; `front_clearance` sends none for a cloud with under 100 points in the cart's path | 0.5 s (`clear3d_timeout`; `min_cloud` in `front_clearance`) | `no-data:3d-lidar` |
| a curb sensor is dead or never finished calibrating, each side by itself | 0.4 s (`curb_timeout`) | `no-data:curb-left`, `no-data:curb-right` |
| ROS time stands still (`use_sim_time:=true` without a simulator) | 0.5 s (`clock_timeout`) | `clock-stopped` |

It starts stopped, and after missing data it waits for 1 s of good data. Missing data also stops reversing and
turning. `perception.launch.py lidar3d:=false` drives without the 3D LiDAR; the status then says
`clear3d_m=none(not-required)`. Nothing looks behind the cart, so reversing is limited to 0.3 m/s and turning to
0.4 rad/s (`reverse_limit`, `yaw_limit`); forward speed drops with the yaw rate, so the curve stays the same.

**All these numbers are provisional**: chosen by hand, tried only in the logic tests (`test/test_silence.py` injects
the faults), never on hardware. In a wide open place the 2D LiDAR may really get under 10 returns within 12 m, and
the cart then stops; a 3D driver that sends partial turns needs a lower `min_cloud`.

Changed topics: `/perception/drop_left` and `/perception/drop_right` (Bool) are new and are what the monitor reads.
`/perception/drop_ahead` is now also true while a side is silent or calibrating. `/perception/curb` can say
`calibrating` and `silent`. `/perception/clear_3d` is no longer sent for an empty cloud. Do not run
`tools/wasd_teleop.py --raw` beside the monitor: both would write to `/cmd_vel`.

**What the RoboClaw driver must do** (no driver is in this repo yet). If the monitor, the Pi or the USB cable dies,
nobody is left to send zero, so the motors must stop by themselves:

1. Set the RoboClaw's own timeout at start (`SetTimeout`, command 14, steps of 0.1 s) to 0.2 to 0.3 s, read it back,
   and refuse to start if it differs. Test that polling the encoders does not keep the timeout from firing.
2. Run its own 20 Hz timer on the steady clock: no `/cmd_vel` for 0.3 s means zero to both motors.
3. Keep sending stop after read errors; never drop a stop command because the link is marked down.
4. Publish `/odom` from the encoders.

TODO, once something publishes measured wheel speeds: `core.WheelFault` (one per wheel) compares them with the
speed the motor driver is really asking of that wheel, and latches a stop after 0.2 s outside its band, until a person resets it. It is tested
but **not wired in**: no node here publishes `/odom`, so today nothing notices a dead motor or encoder.
Do not feed it the monitor's `/cmd_vel`: when a motor is at its limit the driver slows both wheels to keep the curve, and
in simulation that stopped 27 of 60 healthy trips; against the driver's own target, none. It cannot see a dead wheel
below 0.15 m/s, which is all of turning on the spot at 0.4 rad/s (about 0.10 m/s a wheel).

```bash
python -m pytest cart_perception/test                       # logic tests, no ROS needed
ros2 launch cart_perception perception.launch.py            # on the real cart, or with a sim launch at gazebo-final
```

At the tag `gazebo-final` (history): `ros2 launch cart_bringup campus.launch.py` (campus, people, route and
perception), `python tests/campus_perception_eval.py --lighting day` (score against ground truth, simulation
only) and `python tests/curb_eval.py` (ToF curb detection on the test track).

Known limits (MVP): 2D LiDAR only sees what crosses its plane at 22.5 cm (low curbs, tables and
overhangs are invisible to it); no classification without a camera detector; tracks live in the drifting
wheel-odometry frame; no stereo depth yet; the RF-DETR path is untested.
