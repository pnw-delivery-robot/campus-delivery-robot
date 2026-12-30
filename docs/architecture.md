# Architecture: what exists and what is missing

> New here? Read [how the robot works](how-it-works.md) first: the same system in plain words, with how sure we are of each part.

> The cart itself: [the current design](current-design.md) and [the cart, explained](cart-explained.md). Since 10 Dec 2026 (D-022) the simulator is Unity 6 with ML-Agents (`docs/unity/`); the
> Gazebo simulator is finalized at the tag `gazebo-final` and kept as history. The real cart's software below
> (ROS 2 on the Pi and the Jetson) is unchanged.

## Which computer does what (D-015, 2 Dec 2026; D-033, 26 Dec 2026, moved the routing to the Pi)

Two computers, joined by one USB cable (the second one, a Jetson, is borrowed and not arranged yet). The rule that decides every case: **the cart must drive, steer
and stop with the Jetson switched off.**

| | Raspberry Pi 5 (4 GB): the robot computer | Jetson Orin Nano: the AI computer |
| --- | --- | --- |
| Plugged into it | RoboClaw (USB), RPLIDAR C1 (USB), LG290P GPS (USB), gamepad receiver (USB), BNO085 and 2 × VL53L1X on its own I2C pins; approved, not bought: Unitree L2 3D LiDAR (the Pi's own Ethernet socket) | nothing in the first build; a camera later (USB 3) |
| Runs | motor driver and wheel odometry, command mux, **safety monitor**, curb detector, LiDAR obstacle tracker, localisation (`robot_localization`), Nav2 path following and obstacle avoidance, **routing** (the route, and Andre's rerouting from average travel times), the gamepad, logging | the AI only: camera driver, camera detector, camera + LiDAR fusion, the helper for a stuck cart (see below), any training or model evaluation |
| If it dies | the cart stops: the RoboClaw gets no more commands (the driver must send commands that expire) and the E-stop still cuts power | the cart keeps driving on LiDAR and curb sensors, with no camera labels. It can still change its route, because routing is on the Pi. A stuck cart gets no advice, so it has to call the person |
| Start it with (Gazebo did this at `gazebo-final`; no Unity link to ROS 2 yet) | `perception.launch.py ai:=false` | `perception.launch.py` (default `ai:=true` adds the camera fusion node) |

Why split at all: the Jetson is the only part that can run a neural network at camera rate, and model work
means reflashing, new JetPack versions and containers that break. None of that should be able to stop the
wheels or the safety stop. Three robots that work are built this way:

- **Leo Rover**: a Raspberry Pi is the rover's computer; the maker's Vision Pack adds a Jetson Orin Nano
  and a stereo camera, joined to the rover's network by Ethernet.
- **TurtleBot 4**: a Raspberry Pi 4B runs the robot and sensor nodes (RPLIDAR, OAK-D Lite). Its manual says
  Nav2 and SLAM run much better on a bigger computer, which is the warning for us: a Pi 5 is faster than a
  Pi 4, but whether it carries Nav2 with a GPS-based position at our speed **is not measured yet**.
- **JPL Open Source Rover**: a Raspberry Pi is the brain and RoboClaw controllers drive the motors, with ROS 2.

**Rerouting is not AI.** Andre's method averages how long each stretch of walk took before, per 15 minutes of the day, and compares
routes with that ([routing](wiki/Routing-Interface.md)). It belongs on the Pi (D-033).

**What the AI is for:** the cart is stuck, and something has to choose between waiting, going round, taking another route or calling the
person. It never reverses the cart, because nothing looks behind it. The helper is being tested in simulation only, and nothing in this repo
does it yet. Whatever it picks still goes through the safety monitor.

The fallback if the Pi turns out too slow: Nav2's planner moves to the Jetson and the safety monitor,
mux and motor driver stay on the Pi. Nothing in the wiring changes.

Sources: https://turtlebot.github.io/turtlebot4-user-manual/software/overview.html ·
https://open-source-rover.readthedocs.io/en/stable/ · Leo Rover Vision Pack integration guide
(fictionlab docs, "Vision Pack Integration", ROS 2 Jazzy version) · https://www.generationrobots.com/en/404467-vision-pack-for-leo-rover.html

## Layers

Written 2026-12-02; the Unity column added 2026-12-10 (D-022). One row per layer of the system, bottom to top.
"In Unity" is what the simulator of record has today (`docs/unity/`), simulation only. "In Gazebo" is what the
finalized Gazebo simulator had at `gazebo-final`: history, not reproduced in Unity. "On the real cart" is what
exists as hardware or code that would run on it: today, nothing. To-do lists: `docs/roadmap.md` and the team
issues it links.

| # | Layer | In Unity (simulator of record) | In Gazebo (history, `gazebo-final`) | On the real cart | Missing piece | Owner |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Frame and wheels | `cart.json` from `params/cart.yaml`; since 18 Dec on motors, tyres and swivel casters; in Play mode the route, curbs, ramps, braking and grass tests pass, slow lips and hard tipping fail ([tests](unity/python-bridge.md#the-cart-in-play-mode-tests)) | model generated from `params/cart.yaml`; drove, climbed 3 cm lips and 1:12 ramps | nothing | the [current design](current-design.md) is drawn but not ready to build: motor shaft, brake and front wheels need bench tests | Mechanical, Mechatronics |
| 2 | Power and safety chain | not modelled | not modelled | nothing. On paper: a battery product (D-015) and a [draft wiring](reports/2026-12-24-whole-cart-check/details/wiring.md) with an E-stop that cuts motor power and clamps the brakes | Electrical's review of the draft, proper schematics (that project started on 26 Dec), a bench test, the remote stop | Electrical |
| 3 | Motor control | two wheel speeds, motors on their torque line up to a current limit (`DiffDrive`, `WheelMotor`, `LawnDrag`); run in Play mode since 18 Dec | Gazebo's diff-drive plugin stood in for it | nothing | RoboClaw on USB to the Pi with Basicmicro's ROS 2 driver (D-013, D-015); commands that expire when the Pi goes quiet | Mechatronics |
| 4 | Sensor drivers | the `ego` camera (640 x 360) to Python through ML-Agents; no LiDAR, ToF, IMU or GPS yet | Gazebo sensors bridged to ROS: `/scan`, `/camera/image`, `/tof/left`, `/tof/right`, `/imu`, `/gps/fix` (an ideal RTK fix) | nothing | real drivers for the RPLIDAR, the L2, the BNO085, the GPS and the curb sensors: [which exist and where they do not fit](readings-the-cart-needs.md) | Perception, Mechatronics |
| 5 | Robot description | `cart.json`, written from `params/cart.yaml` | SDF generated for Gazebo | nothing | the sensor poses as measured, in `params/cart.yaml`: the programs on `main` read them there and need no URDF | Perception |
| 6 | Perception | none in Unity; a Python vision model can drive from the camera (`run_vision`), never run | LiDAR tracks, two-zone curb detector, camera overlay, safety monitor (the ROS 2 code in `cart_perception/`) | nothing | a camera detector (RF-DETR Nano), stereo depth, curb detection from depth, running on the Jetson | Perception |
| 7 | **Localisation and mapping** | **none: Python is told the cart's true position** (the 4-number observation) | **none: the cart was told its true position by Gazebo.** A simulated GPS fix was published but nothing used it | nothing | readings for `cart_position` (`cart_navigation/`: LiDAR on a saved map, wheels, GPS; simulation only), and that map | Perception, Routing |
| 8 | **Navigation** | a simple route follower on the true position, in a test; a cart NavMesh agent type that nothing uses yet | a simple route follower on that true position | nothing | Nav2: local planner, costmap from the LiDAR, recovery behaviours, the Route Server | Perception, Routing |
| 9 | Routing | the generator's route (325.5 m since round 5, 25 Dec) in the manifest | campus graph generated; Route Server interface checked | nothing | the rerouting nodes, edge cost updates, a second route | Routing |
| 10 | Operations | the Unity CLI and `CampusBatch` (build, report, screenshots), a walk-around camera | Foxglove view, headless launch, tests | nothing | joystick driving, start on boot, logging, lab network, LTE | Comms, Perception |
| 11 | Evaluation | PlayMode tests with pass lines for the cart (`CartDriveTests`, `CartCampusTests`); nothing scores perception | scoring against Gazebo ground truth | nothing | scoring from recorded real drives, camera-only and LiDAR-only baselines | Perception |
| 12 | Simulation world | the PNW Hammond campus at 1:1 in layers: ground, hollow buildings with 76 doors, props, people (`docs/unity/layers.md`) | the same campus from the same generator (see `docs/campus-accuracy.md`) | n/a | survey numbers, eye-level looks | Perception |

## The gaps that matter most

1. **The cart does not know where it is.** Every simulated drive used Gazebo's true position, and Unity gives
   Python the true position too. On the real cart layers 7 and 8 do not exist: since 26 December a position program and
   Nav2's settings are in `cart_navigation/`, tried only in a light simulator of their own, and nothing feeds them yet ([what they wait for](readings-the-cart-needs.md)). Gazebo had the simulated GPS fix (`/gps/fix`), IMU and wheel odometry to feed `robot_localization`
   (the unfinished work is kept as the tag `archive/feat/localization`); Unity has no IMU, GPS or ROS 2 link yet.
2. **Nothing connects ROS to motors.** Layer 3 is simulated until a RoboClaw and one motor are on a bench.
3. **No power or safety design on a bench.** The battery maths is done (`docs/reports/2026-12-03-iteration/`). The wiring is a draft,
   with every single fault checked on paper ([wiring.md](reports/2026-12-24-whole-cart-check/details/wiring.md)); a project for the
   electrical schematics started on 26 December. Nothing may drive near people before the E-stop chain exists.
4. **The 2D LiDAR sees one slice of the world, 0.30 m up.** A bench approached between its legs, a scooter's
   deck and a car-park wheel stop are missed. A forward 3D LiDAR closed this in Gazebo (D-016,
   `docs/reports/2026-12-04-front-3d-lidar/`); the part is approved (D-017) but not bought or bench-checked.
   How the commercial robots do it: Starship uses cameras with radar, ultrasonics and time-of-flight and no
   LiDAR; Serve, Avride, Ottonomy and Coco 2 use a 3D LiDAR with cameras. None relies on one 2D LiDAR.

## Order that keeps people unblocked

- Now, in parallel: electrical schematics and E-stop chain (2), RoboClaw on a bench (3), the LiDARs and the drive in
  Unity (1, 3, 4), localisation and Nav2 (7, 8), rerouting against the campus graph (9).
- When parts arrive: bench tests of 2, 3, 4; then the rolling chassis; then sensors and 5; then 7 and 8 on real data.
