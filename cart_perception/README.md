# cart_perception: perception MVP

Ran in the Gazebo simulator, finalized at the tag `gazebo-final` (D-021); the same nodes are meant for the
Jetson with the real sensors later. The simulator is Unity now, and Unity has no ROS 2 link or LiDAR/ToF sensors
yet, so today only the logic tests run these nodes.

```
/scan ──► lidar_obstacles ──► /perception/obstacles (vision_msgs/Detection3DArray, tracked, base_link)
             │  clusters → tracks (odom frame, alpha-beta)      /perception/markers (Foxglove / RViz)
             ▼
/camera/image ─► camera_fusion ──► /perception/image_annotated, /perception/detections_2d
                 (projects LiDAR tracks into the image; optional RF-DETR labels; LiDAR never dropped)
/tof/left,right ─► curb_detector ──► /perception/curb, /perception/drop_ahead
/scan + drop_ahead + /cmd_vel_in ─► safety_monitor ──► /cmd_vel, /perception/stop, /perception/safety
```

| Node | Does | Key parameters |
| --- | --- | --- |
| `lidar_obstacles` | splits the scan where neighbouring points are > 0.35 m apart; clusters ≤ 1.8 m wide are obstacles, wider ones are structure (walls); nearest-neighbour tracking with velocity; "moving" above 0.4 m/s | `cluster_gap`, `max_width`, `gate` |
| `curb_detector` | each VL53L1X is read as a near and a far zone: two ground points give the slope ahead. Up to a legal 1:12 ramp either way is `ok`; steeper falling is `drop` (so is no reading), steeper rising is `rise`. Median of 3, slope offset zeroed at start-up. Also publishes a walking-pace speed limit while the ground ahead slopes at all |
| `camera_fusion` | draws every LiDAR track as a box on the camera image; with `detector:=rfdetr` labels tracks that overlap a camera detection (not run yet in this repo) | `detector`, `detector_every` |
| `safety_monitor` | corridor = cart width + 15 cm; stop inside the stopping distance (v²/2a + v·0.3 s + 0.6 m, min 0.8 m), slow down up to 2x that + 1 m, stop on a drop-off; resumes after 1 s clear; turning in place allowed | `decel`, `margin`, `buffer` |

Mount poses come from `params/cart.yaml` (installed copy in `cart_description/share/.../params`).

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
