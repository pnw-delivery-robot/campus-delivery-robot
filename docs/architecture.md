# Architecture: what exists and what is missing

> Decision D-013 (2026-12-02) changes the drive, the firmware layer and the parts: read `docs/design-v2.md`
> next to this page. The layers and the gaps below are otherwise unchanged.

Written 2026-12-02. One row per layer of the system, bottom to top. "In simulation" is what runs today in
ROS 2 + Gazebo. "On the real cart" is what exists as hardware or code that would run on it: today, nothing.
To-do lists: `docs/roadmap.md` and the team issues it links.

| # | Layer | In simulation today | On the real cart | Missing piece | Owner |
| --- | --- | --- | --- | --- | --- |
| 1 | Frame, suspension, wheels | model generated from `params/cart.yaml`; drives, climbs 3 cm lips and 1:12 ramps | nothing | frame-first design (D-012); **steering decision: the cart cannot turn at rated torque** | Mechanical, Mechatronics |
| 2 | Power and safety chain | not modelled | nothing | battery product, wiring diagram, E-stop that cuts motor power, remote stop | Electrical |
| 3 | Motor control | Gazebo's diff-drive plugin stands in for it | nothing | Teensy firmware (micro-ROS) and RoboClaw; decide the ROS interface: `/cmd_vel` in, wheel odometry and IMU out | Mechatronics |
| 4 | Sensor drivers | Gazebo sensors bridged to ROS: `/scan`, `/camera/image`, `/tof/left`, `/tof/right`, `/imu` | nothing | real drivers: RPLIDAR, OAK-D, BNO085, and a VL53L1X driver that sends two zone ranges | Perception, Mechatronics |
| 5 | Robot description | SDF generated for Gazebo | nothing | a URDF and transform tree for the real cart (sensor poses as measured) | Perception |
| 6 | Perception | LiDAR tracks, two-zone curb detector, camera overlay, safety monitor | nothing | a camera detector (RF-DETR Nano), stereo depth, curb detection from depth, running on the Jetson | Perception |
| 7 | **Localisation and mapping** | **none: the cart is told its true position by Gazebo** | nothing | wheel odometry + IMU fusion, SLAM (`slam_toolbox` vs RTAB-Map), a map of the route | Perception |
| 8 | **Navigation** | a simple route follower on that true position | nothing | Nav2: local planner, costmap from the LiDAR, recovery behaviours, the Route Server | Perception, Routing |
| 9 | Routing | campus graph generated; Route Server interface checked | nothing | the rerouting nodes, edge cost updates, a second route | Routing |
| 10 | Operations | Foxglove view, headless launch, tests | nothing | joystick driving, start on boot, logging, lab network, LTE | Comms, Perception |
| 11 | Evaluation | scoring against Gazebo ground truth | nothing | scoring from recorded real drives, camera-only and LiDAR-only baselines | Perception |
| 12 | Simulation world | PNW Hammond campus (see `docs/campus-accuracy.md`) | n/a | survey numbers, eye-level looks | Perception |

## The four gaps that matter most

1. **The cart does not know where it is.** Every drive in simulation uses Gazebo's true position. Layers 7 and 8 do
   not exist. This is the largest piece of software still to write, and it can start now, in simulation.
2. **Nothing connects ROS to motors.** Layer 3 is a plugin. The interface between the firmware and the rest
   (issue #10) has to be agreed before Mechatronics writes firmware and before Nav2 is tuned.
3. **The cart cannot turn** at the torque the motors can hold (issue #12). Layer 1 is not settled until this is.
4. **No power or safety design.** Layer 2 has no diagram. Nothing may drive near people before the E-stop chain exists.

## Order that keeps people unblocked

- Now, in parallel: steering decision (1), battery and wiring diagram (2), firmware interface (3), localisation and
  Nav2 in simulation (7, 8), rerouting against the simulated campus (9).
- When parts arrive: bench tests of 2, 3, 4; then the rolling chassis; then sensors and 5; then 7 and 8 on real data.
