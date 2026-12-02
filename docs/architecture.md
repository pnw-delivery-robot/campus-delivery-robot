# Architecture: what exists and what is missing

> Decision D-013 (2026-12-02) changes the drive, the firmware layer and the parts: read `docs/design-v2.md`
> next to this page. The layers and the gaps below are otherwise unchanged.

## Which computer does what (D-015, 2026-12-02)

Two computers, joined by one Ethernet cable. The rule that decides every case: **the cart must drive, steer
and stop with the Jetson switched off.**

| | Raspberry Pi 5 (4 GB): the robot computer | Jetson Orin Nano: the AI computer |
| --- | --- | --- |
| Plugged into it | RoboClaw (USB), RPLIDAR C1 (USB), ZED-F9P GPS (USB), gamepad receiver (USB), BNO085 and 2 × VL53L1X on its own I2C pins; approved, not bought: Unitree L2 3D LiDAR (Ethernet through a USB adapter) | OAK-D Lite (USB 3) |
| Runs | motor driver and wheel odometry, command mux, **safety monitor**, curb detector, LiDAR obstacle tracker, localisation (`robot_localization`), Nav2 path following and obstacle avoidance, logging | camera driver, camera detector, camera + LiDAR fusion, the rerouting AI (Andre's paper), any training or model evaluation |
| If it dies | the cart stops: the RoboClaw gets no more commands (the driver must send commands that expire) and the E-stop still cuts power | the cart keeps driving on LiDAR and curb sensors, with no camera labels and on the last route it was given |
| Start it in the simulator with | `perception.launch.py ai:=false` | `perception.launch.py` (default `ai:=true` adds the camera fusion node) |

Why split at all: the Jetson is the only part that can run a neural network at camera rate, and model work
means reflashing, new JetPack versions and containers that break. None of that should be able to stop the
wheels or the safety stop. Three robots that work are built this way:

- **Leo Rover**: a Raspberry Pi is the rover's computer; the maker's Vision Pack adds a Jetson Orin Nano
  and a stereo camera, joined to the rover's network by Ethernet.
- **TurtleBot 4**: a Raspberry Pi 4B runs the robot and sensor nodes (RPLIDAR, OAK-D Lite). Its manual says
  Nav2 and SLAM run much better on a bigger computer, which is the warning for us: a Pi 5 is faster than a
  Pi 4, but whether it carries Nav2 with a GPS-based position at our speed **is not measured yet**.
- **JPL Open Source Rover**: a Raspberry Pi is the brain and RoboClaw controllers drive the motors, with ROS 2.

The fallback if the Pi turns out too slow: Nav2's planner moves to the Jetson and the safety monitor,
mux and motor driver stay on the Pi. Nothing in the wiring changes.

Sources: https://turtlebot.github.io/turtlebot4-user-manual/software/overview.html ·
https://open-source-rover.readthedocs.io/en/stable/ · Leo Rover Vision Pack integration guide
(fictionlab docs, "Vision Pack Integration", ROS 2 Jazzy version) · https://www.generationrobots.com/en/404467-vision-pack-for-leo-rover.html

## Layers

Written 2026-12-02. One row per layer of the system, bottom to top. "In simulation" is what runs today in
ROS 2 + Gazebo. "On the real cart" is what exists as hardware or code that would run on it: today, nothing.
To-do lists: `docs/roadmap.md` and the team issues it links.

| # | Layer | In simulation today | On the real cart | Missing piece | Owner |
| --- | --- | --- | --- | --- | --- |
| 1 | Frame, suspension, wheels | model generated from `params/cart.yaml`; drives, climbs 3 cm lips and 1:12 ramps | nothing | frame-first design (D-012); **steering decision: the cart cannot turn at rated torque** | Mechanical, Mechatronics |
| 2 | Power and safety chain | not modelled | nothing | battery product, wiring diagram, E-stop that cuts motor power, remote stop | Electrical |
| 3 | Motor control | Gazebo's diff-drive plugin stands in for it | nothing | RoboClaw on USB to the Pi with Basicmicro's ROS 2 driver (D-013, D-015); commands that expire when the Pi goes quiet | Mechatronics |
| 4 | Sensor drivers | Gazebo sensors bridged to ROS: `/scan`, `/camera/image`, `/tof/left`, `/tof/right`, `/imu`, `/gps/fix` (an ideal RTK fix) | nothing | real drivers: RPLIDAR, OAK-D, BNO085, and a VL53L1X driver that sends two zone ranges | Perception, Mechatronics |
| 5 | Robot description | SDF generated for Gazebo | nothing | a URDF and transform tree for the real cart (sensor poses as measured) | Perception |
| 6 | Perception | LiDAR tracks, two-zone curb detector, camera overlay, safety monitor | nothing | a camera detector (RF-DETR Nano), stereo depth, curb detection from depth, running on the Jetson | Perception |
| 7 | **Localisation and mapping** | **none: the cart is told its true position by Gazebo.** A simulated GPS fix is published since 2026-12-02 but nothing uses it yet | nothing | `robot_localization` fusing wheel odometry, IMU and GPS (Nav2's GPS tutorial); SLAM only if GPS beside the buildings is not good enough | Perception, Routing |
| 8 | **Navigation** | a simple route follower on that true position | nothing | Nav2: local planner, costmap from the LiDAR, recovery behaviours, the Route Server | Perception, Routing |
| 9 | Routing | campus graph generated; Route Server interface checked | nothing | the rerouting nodes, edge cost updates, a second route | Routing |
| 10 | Operations | Foxglove view, headless launch, tests | nothing | joystick driving, start on boot, logging, lab network, LTE | Comms, Perception |
| 11 | Evaluation | scoring against Gazebo ground truth | nothing | scoring from recorded real drives, camera-only and LiDAR-only baselines | Perception |
| 12 | Simulation world | PNW Hammond campus (see `docs/campus-accuracy.md`) | n/a | survey numbers, eye-level looks | Perception |

## The gaps that matter most

1. **The cart does not know where it is.** Every drive in simulation uses Gazebo's true position. Layers 7 and 8 do
   not exist. This is the largest piece of software still to write, and it can start now, in simulation:
   the simulated GPS fix (`/gps/fix`), IMU and wheel odometry are there to feed `robot_localization`.
2. **Nothing connects ROS to motors.** Layer 3 is a plugin until a RoboClaw and one motor are on a bench.
3. **No power or safety design on a bench.** The battery maths is done (`docs/reports/2026-12-03-iteration/`),
   the wiring is a sketch. Nothing may drive near people before the E-stop chain exists.
4. **The 2D LiDAR sees one slice of the world, 0.30 m up.** A bench approached between its legs, a scooter's
   deck and a car-park wheel stop are missed. A forward 3D LiDAR closes this in simulation (D-016,
   `docs/reports/2026-12-04-front-3d-lidar/`); the part is approved (D-017) but not bought or bench-checked.
   How the commercial robots do it: Starship uses cameras with radar, ultrasonics and time-of-flight and no
   LiDAR; Serve, Avride, Ottonomy and Coco 2 use a 3D LiDAR with cameras. None relies on one 2D LiDAR.

(The steering gap of the six-wheel cart is closed by D-013: two driven wheels and casters turn as commanded.)

## Order that keeps people unblocked

- Now, in parallel: wiring diagram and E-stop chain (2), RoboClaw on a bench (3), localisation and Nav2 in
  simulation (7, 8), rerouting against the simulated campus (9).
- When parts arrive: bench tests of 2, 3, 4; then the rolling chassis; then sensors and 5; then 7 and 8 on real data.
