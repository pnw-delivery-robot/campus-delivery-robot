# Cart v2: bare bones

Decided by Jih (co-lead) on 2026-12-02, drafted by Claude. Decision record: D-013 in `log/DECISIONS.md`.
Proof for the base and the motors: `docs/reports/2026-12-02-base-sizing/` (**simulation only**).

**Status: decided on paper.** `params/cart.yaml`, the Gazebo model and the CAD still describe the six-wheel
cart. They change in the next pull request, and Adrian reviews the kinematics and mass there (repo rule).
Nothing below has been tried on hardware.

## The idea

An open aluminium frame on two driven wheels and two casters, a bucket on top, the sensors on a mast, and
bought parts talking to the Jetson over USB. ROS 2 stays, but only as the glue between packages other people
maintain, plus the two things this team actually researches: perception and time-sensitive rerouting.

## What changed, and the proof

| # | Before | Now | Proof |
| --- | --- | --- | --- |
| 1 | Six driven wheels on a rocker-bogie | Two driven wheels in front, two swivel casters behind | The six-wheel cart does not turn at rated or half-stall torque (`docs/spikes/2026-12-01-domain-randomization/`). Two wheels and casters turn at the commanded rate with every motor tried (base-sizing report). In the campus model the route crosses curbs on ramps, and a legal walkway lip is 13 mm at most (ADA 303), so a compliant route needs no rocker-bogie. The real ramps and lips are not surveyed yet (issue #14). |
| 2 | 7 × Pololu 37D 24 V 50:1 | 2 × goBILDA 5203 Yellow Jacket 71.2:1 (+1 spare), 12 V | Two 37D motors need 58 % of stall on the ramp and the 100:1 version stalls there; the goBILDA 71.2:1 needs 14 %, and crosses 13 and 20 mm lips from a standstill at half of stall (base-sizing report). A bought base is out: the AgileX Scout Mini is $4,500 to $5,000, more than the whole budget. |
| 3 | RoboClaw behind a Teensy running micro-ROS | RoboClaw 2x30A on USB, straight to the Jetson | The RoboClaw has a USB serial port, reads two quadrature encoders, runs closed-loop speed control itself, reads motor current and has E-stop inputs (Pololu product page, RoboClaw user manual). Basicmicro publishes a ROS 2 driver built on ros2_control. So the Teensy's drive firmware is work nobody has to write. |
| 4 | RTK GPS "when needed" | RTK GPS in the first order | Nothing localises the cart today: every simulated drive uses Gazebo's true position (`docs/architecture.md`). Nav2 has an official GPS tutorial built on `robot_localization`, and INDOT's InCORS network gives free centimetre-level corrections over NTRIP. |
| 5 | ROS 2 plus custom firmware and nodes | ROS 2 with stock packages only, plus `cart_perception` and the rerouting package | Each bought part has a maintained ROS 2 driver (table below); JetPack 7.2 puts Ubuntu 24.04 on the Orin Nano, where ROS 2 Jazzy installs from packages. Without ROS 2 the team would write those drivers, the logging and the time stamps itself. |

Removed with D-013: the shell and lid, the lid lock, the LTE router with its antennas and SIM, the six
ultrasonic sensors, the rear camera, the security hardware (Raspberry Pi 5, TPMs, NFC reader, tamper switch,
tracker, RTL-SDR, ATECC608A), both Teensy boards, the custom PCB, the INA226, the ESP32 GPS bridge, the
rocker and bogie arms, the differential and five motors.

## The cart

Proposal for `params/cart.yaml`. The numbers are the ones the simulator test used.

| Item | Value | Note |
| --- | --- | --- |
| Layout | two driven wheels in front, two swivel casters behind | casters in front fail the 30 mm lip in the simulator |
| Drive wheels | 200 mm (8 in) pneumatic, 0.48 m apart, axle 0.17 m ahead of the frame centre | on their own bearings: a gearmotor shaft is not an axle (Pololu puts the 37D's limit at 1 to 1.5 kgf; goBILDA publishes none) |
| Casters | 125 mm (5 in) swivel, 0.22 m behind the frame centre, 0.34 m apart | the weak point on lips and rough ground |
| Motors | 2 × goBILDA 5203-2402-0071: 12 V, 84 rpm, 9.2 N·m stall, encoder | top speed about 0.85 m/s. The 50.9:1 version (same price, same mounting) gives about 1.2 m/s and less lip margin |
| Motor controller | RoboClaw 2x30A, USB to the Jetson | stall current is 9.2 A per motor, inside 30 A |
| Battery | 12 V LiFePO4 (4 cells), product not chosen | **changed from 24 V** because the motors are 12 V. Samudra and JacJac to confirm |
| Frame | 2020 extrusion, about 0.60 × 0.40 m, one deck plate | battery low and just behind the drive axle |
| Cargo | a bucket or tote strapped on top | no lid, no lock |
| Mass | about 19 kg empty, 25 kg with 5 kg of cargo | estimate, mostly typical weights |
| Speed on slopes | 0.5 m/s (already the curb detector's rule) | |

Sensor places (to be checked with `tools/placement_eval.py` when the model is rebuilt):

- RPLIDAR C1 on a front mast above the bucket rim, with a clear view all round. That is why the rear camera goes.
- OAK-D Lite on the same mast, under the LiDAR.
- 2 × VL53L1X at the front corners, same pose as today (0.25 m up, 28° down), so the curb-detector results carry over until re-tested.
- BNO085 IMU near the centre of the deck.
- ZED-F9P GPS: antenna on a metal plate at the highest point at the rear, receiver on USB.
- E-stop mushroom button on top of the mast.
- Electronics in a lidded plastic box on the deck. **An open frame keeps no rain off anything**: no driving in rain or slush until that box is real.

## Wiring

```
12 V battery ── fuse + main disconnect ─┬─ E-stop contactor ── RoboClaw ── 2 motors (+ 2 encoders)
                                        ├─ 12 V regulated converter ── Jetson Orin Nano
                                        └─ 5 V converter ── USB hub, sensors

Jetson USB:  RoboClaw · RPLIDAR C1 · OAK-D Lite · ZED-F9P
Jetson I2C:  BNO085 · VL53L1X left · VL53L1X right        (to be bench-tested)
E-stop button and the remote kill relay open the contactor coil; the same signal goes to a RoboClaw E-stop input.
```

The E-stop works without any software: the button cuts motor power. Software stops (curb ahead, person
ahead) go through the safety monitor as they do in the simulator.

## Software

| Job | Package | Whose | State |
| --- | --- | --- | --- |
| Motors, wheel odometry | `basicmicro_ros2` (ros2_control) + `diff_drive_controller` | Basicmicro, ros-controls | exists; not tried by us; which ROS 2 versions it is tested on is not checked |
| LiDAR | Slamtec's ROS 2 driver | Slamtec | not tried by us; Jazzy support not checked |
| Camera | `depthai-ros` | Luxonis | not tried by us; Jazzy support not checked |
| GPS + corrections | `ublox_dgnss` (has its own NTRIP client node), or `ntrip_client` | community | `ublox_dgnss` lists the ZED-F9P over USB on Ubuntu 24.04; `ntrip_client` is released for Jazzy |
| Position | `robot_localization` (wheel odometry + IMU + GPS) | community | Nav2's GPS tutorial uses exactly this |
| Driving a path, avoiding obstacles | Nav2 | Open Navigation | Route Server already verified on Jazzy here |
| **People, curbs, safety stops** | `cart_perception` | **ours (Jih, Justin): the perception paper** | runs in simulation |
| **Which route, re-planned as conditions change** | rerouting package on the Nav2 Route Server | **ours (Andre): the time-sensitive rerouting paper** | interface verified |
| Start-up, simulation | `cart_bringup`, `cart_gazebo` | ours | working |

Nothing of either paper is removed. "Our own navigation" in the earlier advice meant only the low-level
driving (follow a path, steer round a person), which Nav2 already does. Andre's work decides *which* path,
and feeds edge costs into Nav2's Route Server; Nav2 then drives it. The perception rule also stands: a LiDAR
detection is never discarded because the camera sees nothing.

## Risks, and the test that settles each

| Risk | Test | Who |
| --- | --- | --- |
| Lips over 13 mm on the real route (casters, and 30 mm from a standstill) | walk SULB to Calumet Hall with a ruler: every lip, crack and joint over 10 mm, with a photo of the ground only (issue #14) | Jih, Justin, Andre |
| Forward tip when braking hard downhill (driven wheels in front) | brake test in the rebuilt model on the flat and on a 1:12 down-ramp, cargo high; add two nose skids if the margin is thin | Claude with Adrian |
| 12 V instead of 24 V: currents double, the Jetson shares a battery with the motors | battery product named; Jetson on its own regulated converter; fuse sizes redone | Samudra, JacJac |
| USB link to the RoboClaw under motor noise; what happens when the Jetson stops talking | wheels off the ground, pull the USB cable while driving: the wheels must stop. The manual read here describes no communication-loss stop, so the driver must send commands that expire | Ian, Hunter |
| VL53L1X and IMU straight on the Jetson's I2C pins | bench test of the two-zone read on the Jetson. Fallback: one Teensy as a plain sensor reader, outside the drive and safety path | Jih, Justin |
| RTK corrections need internet on the cart, and the LTE router is gone | phone hotspot in the bucket for the first tests; INDOT account requested (credentials go in the team Discord, never in the repo) | Andre, Comms |
| GPS next to buildings (both doors are beside walls) | log the fix quality along the route before trusting it; wheel odometry and IMU carry the gaps | Andre |
| goBILDA motor: no continuous rating published (the 25 % rule is Pololu's) | one motor on a bench supply with a brake load for 10 minutes: current and temperature | Ian, Hunter |
| Speed 0.85 m/s is slower than a person | accept, or swap to the 50.9:1 motor after the lip survey | Jih |

## Who starts on what

- **Mechanical (Adrian):** frame sketch to the numbers above; drive wheels on bearings; bucket mount; mast; electronics box.
- **Mechatronics (Ian, Hunter):** confirm the motor and the wheel; RoboClaw speed loop with one motor and encoder; the cable-pull stop test.
- **Electrical (Samudra, JacJac):** name the 12 V battery; fuse, disconnect, contactor and E-stop chain on a bench; the Jetson's converter.
- **Perception (Jih, Justin):** JetPack 7.2 and ROS 2 Jazzy on the Jetson; LiDAR and camera drivers; VL53L1X two-zone bench test.
- **Routing (Andre):** InCORS account; Nav2's GPS tutorial in our simulator; the route graph and rerouting stay as designed.
- **Comms and security:** lab network, hotspot for corrections, remote kill, SSH keys. Security hardware returns only if a paper or a grant line needs it: **Jih to check the grant proposals, which are not in this repo.**

## Buying list

`docs/budget-plan-2026-12.md`, section "Plan v2": $2,842.26, which leaves about $1,158 under $4,000.

## Sources

- RoboClaw 2x30A: https://www.pololu.com/product/3684 ; user manual https://www.generationrobots.com/media/roboclaw_user_manual.pdf
- Basicmicro ROS 2 driver: https://github.com/basicmicro/basicmicro_ros2
- Nav2, navigating using GPS localization: https://docs.nav2.org/tutorials/docs/navigation2_with_gps.html
- INDOT InCORS real-time corrections: https://incors.in.gov/rtk.aspx
- `ntrip_client`: https://index.ros.org/p/ntrip_client/ ; `ublox_dgnss`: https://index.ros.org/r/ublox_dgnss/
- JetPack 7.2 and ROS 2 Jazzy on the Orin Nano (NVIDIA forum, September 2026): https://forums.developer.nvidia.com/t/is-ros2-jazzy-the-correct-version-to-use-with-jetpack-7-2-1-ubuntu-24-04/382439
- Motors and the Scout Mini price: see the base-sizing report.
