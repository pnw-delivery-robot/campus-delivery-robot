# The readings the cart needs, and who sends them

**Nothing on this page has met a real part.** On 30 December 2026 all programs on `main` were started together with ROS 2 Jazzy on a cloud
computer, without a simulator. The table lists what they waited for and nobody sent. In every simulated drive so far, a simulator sent it.

Started: `control.launch.py`, `perception.launch.py`, `navigation.launch.py` and `position.launch.py`. The wheels program `cart_base` came
later and was not among them.

"Stops after" is the time from the last message until the cart is told to stop: the limit in the code. A run with pretend senders agreed
within 0.05 s (not tried: `/joy`). The rates are what the programs were tested with; the sensors' own are in [`params/cart.yaml`](../params/cart.yaml).

## The list

| Reading | Who needs it | How often; stops after | What sends it on the real cart | State |
| --- | --- | --- | --- | --- |
| `/cmd_vel`, the other way: from the safety monitor to the wheels | the motors | 20 a second; the wheel program must stop by itself when it goes quiet | RoboClaw 2x15A, from [`cart_base`](../cart_base/README.md) | written, not tested on hardware; the motors stay off unless started with `drive:=true`, and obey only a person without `remote_stop:=true` |
| `/odom` and the transform `odom` to `base_link` | safety monitor, `cart_position`, `lidar_obstacles`, Nav2 | 20 a second; **0.3 s**, but only once it was heard | the motors' encoders and the RoboClaw, from `cart_base` | written, not tested on hardware |
| `/scan`, a full circle | safety monitor, `lidar_obstacles` | 10 a second; **0.4 s** | Slamtec RPLIDAR C1 | ready-made driver, not installed, needs Jih's yes |
| `/lidar3d/points` | `front_clearance` (safety), `ground_points` (Nav2), `cart_position` | 5 a second; **0.5 s** | Unitree L2 | ready-made driver, not installed, needs Jih's yes |
| `/tof/left`, `/tof/right`: near and far distance | `curb_detector` (safety) | 20 a second; **0.4 s** each | two Pololu 3415 boards (VL53L1X), package `cart_sensors` | written, not tested on hardware ([how](../cart_sensors/docs/curb-sensors.md)) |
| `/near/ranges`: how far to the nearest thing behind | safety monitor, once `sensors.near.fitted` is true | 16 a second for two; after **0.6 s** it backs at 0.2 m/s at most, it does not stop | two DFRobot SEN0591, package `cart_sensors` | written, not tested on hardware, not bought ([how](../cart_sensors/docs/near-sensors.md)) |
| `/imu`: roll and pitch | `cart_position`, `lidar_obstacles` | 10 a second; never | Adafruit BNO085, package `cart_sensors` | written, not tested on hardware ([how](../cart_sensors/docs/tilt-sensor.md)) |
| `/gps`: metres on the campus map | `cart_position` | 5 a second; never | Waveshare LG290P, package `cart_sensors` | written, not tested on hardware ([how](../cart_sensors/docs/gps.md)) |
| `/gps/fix`: latitude and longitude | only the [log](cart-log.md) | never | the same package | written, not tested on hardware |
| `/battery_state`, `/diagnostics` | only the log | never | the wheel program could send both | nobody has written it |
| Transform `map` to `odom` | `route_feed`, Nav2 | with each `/odom`; never | `cart_position`, once `/odom` comes | written, not tested on hardware |
| Saved 3D map, a `.npz` file (`map:=`) | `cart_position`; without the file it ends at once | read once | one drive by hand with the L2, then a mapper (GLIM or RTAB-Map) | nobody has written it |
| Start place (`start:=`): x, y, heading, within 0.3 m and 4 degrees | `cart_position` | given once | a person types it; there is no marked place yet | nobody has written it |
| `/walk_map`, `/walk_map_wide` | `route_feed`, Nav2's two maps | sent once and kept; never | made from the campus map, `cart_navigation` | written, not tested on hardware; off unless started with `walk_maps:=true` ([how](../cart_navigation/README.md#the-walk-map)) |
| `/route` | `route_feed` | before each piece of a trip; never | `route_sender` in `cart_navigation`, from the route graph | written, not tested on hardware; off unless started with `send_route:=true` ([how](../cart_navigation/README.md#the-route)) |
| `/joy` | `hand_drive` | 20 a second; 0.2 s, only while driving by pad | the gamepad, with `gamepad:=true` and after `tools/check_pad.py` | ready-made (`joy`), started by our launch file; no real pad tried |
| `/cmd_vel_key`, `/drive/resume` | the mux, `hand_drive` | only when a person wants something | `tools/wasd_teleop.py`, on the cart through `ssh` from a laptop; Start on the pad does the second too | written, not tested on hardware |
| `/drive/hold`: a stop button on a laptop, not the emergency stop | `hand_drive` | never | `route_sender`, after each trip, and `wheels`, when somebody presses Start without the remote stop; no button on a laptop yet | half written |
| `/camera/image` | `camera_fusion` | never | no camera is planned: start perception with `ai:=false` | left out |

Nobody needs a robot description or fixed transforms (`/tf_static`): our programs take each sensor's place from `params/cart.yaml` and
ignore the frame name in its messages.

## What a silent reading does today

- **Stops the cart, driving by hand too:** `/scan`, `/lidar3d/points`, each curb sensor. With a silent LiDAR a person can still
  [creep it home](drive-by-hand.md#the-lidar-is-dead-creep-home).
- **`/odom`: stops it only if it was heard before.** Never heard is allowed (`require_odom` is false), and the cart drove. Switch
  `require_odom` on when the wheel program is on the cart. Until then nobody walking in from the side is foreseen.
- **`/imu`: nothing.** `cart_position` keeps the last tilt for ever and never says so. A tilt sensor that dies on a ramp leaves the
  position wrong. `lidar_obstacles` does drop an old tilt after 0.3 s.
- **`/gps`: nothing at first.** The LiDAR on the saved map carries on. "Unsure" comes once GPS has been silent for 2 s **and** the map match for 4 s, or
  when the guess gets too wide. Then `route_feed` stands still, and calls a person after 90 s.
- **Walk maps, route, position: no trip starts.** `route_feed` says what it waits for and gives up after 40 s.
- **No `/odom` when Nav2 starts: no trip at all.** Nav2 waits 60 s for `odom` to `base_link`, then gives up for good, even if `/odom` comes later (tried: at 20 s it
  started, at 75 s it did not). Start the wheel program first.

## Where the ready-made drivers do not fit our programs

Read in their source code, not run. "Computed" means our own functions were given made-up points laid out as that driver does.

### Slamtec C1, `/scan`

| Driver | Licence | Last change | Jazzy |
| --- | --- | --- | --- |
| [sllidar_ros2](https://github.com/Slamtec/sllidar_ros2), Slamtec's | BSD-2 | 17 June 2024, no releases | not stated; build it yourself |
| [rplidar_ros](https://github.com/Slamtec/rplidar_ros/tree/ros2), Slamtec's | BSD | 27 April 2025 | yes, but the packaged 2.1.4 is from August 2023, before the C1 was added: build it yourself |
| [rplidar_driver](https://github.com/frozenreboot/rplidar_driver), volunteers' | BSD-2 | 1.4.2, 5 October 2026 | yes; its page calls the ready package "coming soon" |

- **Fits:** topic, message, full circle, delivery setting (QoS). Slamtec's time stamp is the start of the turn, which errs to the safe side.
- **"No measurement" arrives as "nothing there" in all three.** So our check for a half-blind LiDAR sees no missing rays. Computed: 40 degrees
  dead ahead without one measurement still counted as a whole view. Then only the 3D LiDAR guards that part. Try tape over the front on the bench.
- **One stray return can become two.** Slamtec's `angle_compensate`, on in their C1 launch file, copies a return into the next ray.
  Two rays make an "obstacle" for `lidar_obstacles`.
- **Which way is forward?** Slamtec's two turn the scan by 180 degrees from the unit's own zero mark, and nobody has read where that mark
  points. Put a box in front first and set the angle in `params/cart.yaml`.
- **`rplidar_driver` needs settings:** `serial_baudrate` 460800; `symmetric_angle_range` true, or a person dead ahead is split in two;
  `publish_tf` false. If fewer than 72 rays of a turn come back, its rays lie over 5 degrees apart and the cart stops.
- **A pulled plug:** we found no reconnect in Slamtec's. `rplidar_driver` says it reconnects. In both cases the cart stops.

### Unitree L2, `/lidar3d/points`

| Driver | Licence | Last change | Jazzy |
| --- | --- | --- | --- |
| [unilidar_sdk2](https://github.com/unitreerobotics/unilidar_sdk2), Unitree's | BSD-3; its ROS 2 package says GPLv3; the core is a closed library, also for the Pi | 2.0.10, 10 March 2025 | not stated: they name Ubuntu 20.04 with Foxy. Needs PCL |
| [l2lidar_node](https://github.com/markgol/l2lidar_node), one volunteer's | GPL-3 | 2.1.1, 11 September 2026 | yes, says it was tried on a Pi 5. Needs Qt 6.11, or that person's ready-built program |

- **Fits:** x, y, z and a `time` for each point as 4-byte numbers, and delivery. Points in Unitree's layout went through all three of our programs.
- **Topic:** `unilidar/cloud` or `/points`. Set it to `/lidar3d/points`. The Pi's network port must be 192.168.1.2, the LiDAR is 192.168.1.62.
  Set both: without Unitree's own launch file its program has them the wrong way round.
- **Time stamp:** Unitree's is the first point's; `cart_position` describes the last one's. It still works, because each point's `time`
  counts on from that stamp. Without `time` it would be wrong by a turn, 0.18 s.
- **Half as many points per cloud.** Unitree sends 18 sweeps at a time, about 12 clouds a second. We tested with whole turns, 5 a second.
  Set `cloud_scan_num` to 39, or the Pi gets twice the clouds with half the points in each.
- **Measured from another point.** Unitree counts from the unit's base plate. `params/cart.yaml` gives the point it sees from, 44.5 mm further
  out. Unchanged, everything seems 43 mm farther away and 11 mm lower than it is (computed). The programs need the base plate's place.
- **Which way up.** Our programs assume the cable leaves straight up. Until 31 December the plate's holes in the CAD turned the unit by
  22.5 degrees. Computed for 22.5: flat ground reads as a thing at most 0.11 m ahead, and the cart never moves. The holes now put the
  cable straight up, by the maker's drawing (manual v1.1, pages 8 and 10). They still fit in four positions, so check it on the cart.
- **Its own motion sensor** is measured in the LiDAR's frame. Never feed it to `/imu`. In `l2lidar_node` set
  `imu_adjust` to false, or the points are levelled twice.

### Curb sensors, `/tof/left` and `/tof/right`

**No ROS 2 driver we found reads two zones.** [ROS2-VL53L1X](https://github.com/slaghuis/ROS2-VL53L1X) (Apache-2.0, December 2021) and
[vl53l1x_ros](https://github.com/okalachev/vl53l1x_ros) (BSD, ROS 1 only) send one distance as a `Range`. We wrote our own small program
([package `cart_sensors`](../cart_sensors/docs/curb-sensors.md)). What `curb_detector` expects:

- A `LaserScan` with exactly two `ranges`, near then far, in metres. No valid reading is `inf`, never the last value: `inf` counts as a drop.
- Near is the **lower** zone. If the two are swapped, the cart stays stopped with `no-data:curb-...` (computed).
- The 25 pairs a second in the params mean 50 readings. ST allows [15 or 20 ms](https://www.st.com/resource/en/user_manual/um2510-a-guide-to-using-the-vl53l1x-ultra-lite-driver-stmicroelectronics.pdf)
  for one in short mode and [changing the zone between readings](https://www.st.com/resource/en/user_manual/um2555-vl53l1x-ultra-lite-driver-multiple-zone-implementation-stmicroelectronics.pdf).
  We found nobody who shows 25 with switching. About 20 is a guess, and enough for the 0.4 s limit.
- Both sensors start with the same address, so one needs its shutdown pin wired to the Pi.

## In which order

1. **Wheels**: `/cmd_vel` in, `/odom` out. Nothing moves without them, and most of the rest needs `/odom`.
2. **C1, L2 and curb sensors.** Now a person can drive with every stop working. Try the curb boards in the sun first: their maker calls the chip an indoor or shade sensor.
3. **Tilt sensor and GPS.** Compare both with a hand-pushed drive.
4. **The saved 3D map**, from a recording of one slow drive. The cart cannot find its place without it.
5. **Walk maps, the remote stop, then `send_route:=true` and `remote_stop:=true`.** Only now can it drive itself.

Before step 2 Jih says yes or no to one driver for each LiDAR. What the programs do with the readings:
[cart_navigation](../cart_navigation/README.md), [cart_perception](../cart_perception/README.md). What the cart is as a whole: [how the robot works](how-it-works.md).
