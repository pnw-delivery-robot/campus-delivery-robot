# Cart v2: bare bones

Decided by Jih (co-lead) on 2026-12-02, drafted by Claude. Decision record: D-013 in `log/DECISIONS.md`.
Proof for the base and the motors: `docs/reports/2026-12-02-base-sizing/` (**simulation only**).

> **Read [the current design](current-design.md) and [the cart, explained](cart-explained.md) first.** This page is from 2 December. Its
> table "The cart" is kept up to date; its wiring has no brakes yet
> ([newer wiring](reports/2026-12-24-whole-cart-check/details/wiring.md)). Nothing here is ready to build.

**Status: built in simulation and CAD (2026-12-02).** `params/cart.yaml` v0.3, the Gazebo model, the CAD, the
placement check and every test now describe this cart; results are in `docs/reports/2026-12-02-cart-v2/`
(**simulation only**). Adrian reviews the kinematics and mass in that pull request (repo rule).
Nothing below has been tried on hardware, and no part is bought.
Every "in simulation" below is a Gazebo result. Since 10 Dec 2026 the simulator is Unity (D-022); Gazebo is
finalized at the tag `gazebo-final`, and none of these results is reproduced in Unity yet.

Building the model changed four details of the first draft of this page, each for a measured reason:
the casters are 150 mm, not 125 (125 mm ones fail the 30 mm lip test); the LiDAR sits low on the front of the
deck, not on a mast (a mast looks over children, benches and bollards); the two curb sensors and the IMU go
through a small USB-to-I2C bridge (their cable runs to the Jetson would be over 0.5 m); and base_link is under
the drive axle, the point the cart turns about. Decision record: D-014.

**D-015 (2026-12-02) changed five more things**, with the numbers in `docs/reports/2026-12-03-iteration/`:
a Raspberry Pi 5 is the robot computer and the Jetson does only the AI (`docs/architecture.md` has the
table of who runs what); the curb sensors and the IMU go on the Pi's own I2C pins, so the USB-to-I2C bridge is
gone; the battery is a named 12 V 20 Ah pack with a 30 A BMS; the LiDAR is 4 cm higher (0.30 m) because at
0.26 m it saw the cart's own curb-sensor brackets; and there are two small headlights.

**D-016 (2026-12-02) proposes one more sensor and corrects the lip story.** A forward 3D LiDAR (Unitree L2,
about $420 to $480) on the camera's post at 0.80 m, on the Pi: in simulation the cart then stops for all 14
kinds of campus furniture, the bench included (`docs/reports/2026-12-04-front-3d-lidar/`). It is not bought.
And lips: one caster meeting a lip alone is what stops the cart, not the driven wheels
(`docs/reports/2026-12-04-lip-margin/`). D-017: Jih approved the buy, and the two casters stay until the
route's lips are measured.

## The idea

An open aluminium frame on two driven wheels and two casters, a box on top, the sensors on a mast, and
bought parts talking over USB to a Raspberry Pi that drives the cart, with the Jetson beside it for the AI. ROS 2 stays, but only as the glue between packages other people
maintain, plus the two things this team actually researches: perception and time-sensitive rerouting.

## What was chosen, and the proof

| # | Part | Choice | Proof |
| --- | --- | --- | --- |
| 1 | Base | Two driven wheels in front, two swivel casters behind | Two wheels and casters turn at the commanded rate with every motor tried (base-sizing report). In the campus model the route crosses curbs on ramps, and a legal walkway lip is 13 mm at most (ADA 303), so a compliant route needs no climbing suspension. The real ramps and lips are not surveyed yet (issue #14). |
| 2 | Motors | 2 × goBILDA 5204 Yellow Jacket 71.2:1 (+1 spare), 12 V (D-030; D-013 had the 5203: same gearing, torque, speed and stall current, a 24 mm shaft instead of 80 mm) | The goBILDA 71.2:1 needs 14 % of stall on the ramp, and crosses 13 and 20 mm lips from a standstill at half of stall (base-sizing report). A bought base is out: the AgileX Scout Mini is $4,500 to $5,000, more than the whole budget. |
| 3 | Motor controller | RoboClaw 2x30A on USB, straight to the robot computer (a Raspberry Pi since D-015) | The RoboClaw has a USB serial port, reads two quadrature encoders, runs closed-loop speed control itself, reads motor current and has E-stop inputs (Pololu product page, RoboClaw user manual). Basicmicro publishes a ROS 2 driver built on ros2_control. So there is no drive firmware of our own to write. |
| 4 | Position | RTK GPS in the first order | Nothing localises the cart today: every simulated drive used Gazebo's true position, and Unity gives the true position too (`docs/architecture.md`). Nav2 has an official GPS tutorial built on `robot_localization`, and INDOT's InCORS network gives free centimetre-level corrections over NTRIP. |
| 5 | Software | ROS 2 with stock packages only, plus `cart_perception` and the rerouting package | Each bought part has a maintained ROS 2 driver (table below); JetPack 7.2 puts Ubuntu 24.04 on the Orin Nano, where ROS 2 Jazzy installs from packages; Ubuntu 24.04 also runs on the Raspberry Pi 5 (the TurtleBot 4's Jazzy setup uses Ubuntu 24.04 on its Pi 4; not tried by us). Without ROS 2 the team would write those drivers, the logging and the time stamps itself. |

Removed with D-013: the shell and lid, the lid lock, the LTE router with its antennas and SIM, the six
ultrasonic sensors, the rear camera, the security hardware (Raspberry Pi 5, TPMs, NFC reader, tamper switch,
tracker, RTL-SDR, ATECC608A), both Teensy boards, the custom PCB, the INA226 and the ESP32 GPS bridge.

## The cart

These are the numbers in `params/cart.yaml`. x is measured forward from the drive axle.

| Item | Value | Note |
| --- | --- | --- |
| Layout | two driven wheels in front, two swivel casters behind | casters in front fail the 30 mm lip in the simulator |
| Drive wheels | 192 mm goBILDA, rubber on a plastic core, no air (200 mm pneumatic until 24 Dec), 0.48 m apart | on the motor's 80 mm shaft, held by two pillow blocks (a bearing in a mount on the frame) per wheel, both between motor and tyre (D-030; a provisional layout, the team changes it in the CAD; no block chosen). It fits; whether the shaft survives hard bumps is not known: `docs/reports/2026-12-24-motor-5204/`. A gearmotor shaft is not an axle (Pololu puts the 37D's limit at 1 to 1.5 kgf; goBILDA publishes none) |
| Casters | 150 mm (6 in) swivel, rubber tyre (Zoro Select 406P71, 20.29 USD each; weight not published, 1.0 kg guessed; provisional product; rubber decided 26 Dec, D-032), pins 0.36 m behind the axle (0.39 until 25 Dec), 0.305 m apart | still the weak point on rough ground |
| Motors | 2 × goBILDA 5204-8002-0071: 12 V, 84 rpm, 9.2 N·m stall, encoder, 501 g | 0.84 m/s with no load on the 192 mm wheel; we limit the cart to 0.60 m/s, and to 0.55 m/s when it drives itself, so that the motors keep room to steer. The 50.9:1 version (same price, same mounting) gives about 1.2 m/s |
| Motor controller | RoboClaw 2x15A, USB to the Raspberry Pi (2x30A until 29 Dec) | stall current is 9.2 A per motor, inside 15 A |
| Computers | Raspberry Pi 5 (4 GB) drives the cart and does the routing; a borrowed Jetson Orin Nano (not arranged yet) runs only the AI; one USB cable between them | the cart drives and stops with the Jetson off (D-015) |
| Battery | 12 V 15 Ah LiFePO4, Bioenno BLF-1215A, picked 29 Dec (20 Ah before) | about 1.8 h of driving on the flat; worst case 28.2 A against the 30 A limit (`tools/power_budget.py`, an estimate). Samudra and JacJac to confirm |
| Lights | none in the first build (3,500 USD): it drives by day only | the places stay free |
| Frame | 2020 extrusion, 0.60 × 0.40 m, deck plate 0.21 m above the ground | battery low and just behind the drive axle: 62 % of the weight on the driven wheels |
| Cargo | a plastic box on the top rails, SSI Schaefer ELB4220, 400 x 300 x 220, with a 125 mm foam block in its front, rim at 0.607 m (30 Dec) | no lid, no lock |
| Size | 0.757 × 0.554 × 0.868 m with the mast (25 Dec; 0.678 long before the anti-tip wheels) | from the CAD checks |
| Anti-tip wheels (25 Dec, provisional) | two free 51 mm acetal discs 0.216 m ahead of the drive axle, 32 mm off the ground, on flat arms; the frame 30 mm forward on the axle | package S30 of the mechanical review, simulation and drawing only: `docs/reports/2026-12-25-anti-tip-s30/` |
| Mass | 20.53 kg empty on paper (31 Dec), 25.53 kg with 5 kg of cargo; limit 23.0 kg empty (D-032, 26 Dec) | published weights and CAD volumes, about 2.6 kg still guessed, nothing weighed (`tools/placement_search.py`, `tools/gen_model.py`). This row said "17.0 kg empty, 22.0 kg with 5 kg of cargo" until 26 Dec: a first estimate of 2 Dec. The old 22.0 kg limit for the empty cart was taken from it by mistake |
| Speed on slopes | 0.5 m/s (the curb detector's rule) | |

![The cart, CAD concept](../cad/renders/cart_iso.png)

Where the sensors are (`tools/placement_eval.py` passes; output in the cart v2 report):

- RPLIDAR C1 on a riser at the front of the deck, 0.30 m up: the lowest height at which it does not see the
  cart's own parts. It sees shins, bins, bollards, posts and bike racks; it does **not** see a bench or picnic
  table approached between the legs, or anything lower than 0.30 m (iteration report). Clear arc 230°. **Nothing looks behind**: the rear camera and ultrasonics are
  gone, the cart does not reverse on its own, and in a turn on the spot the tail sweeps sideways at up to
  0.46 m/s through the blind arc.
- Approved, not bought (D-017): Unitree L2 3D LiDAR on the same post, 0.80 m up, looking forward and 15° down, on the Pi
  on the Pi's own network socket. About 10 W, counted in the 1.8 h of driving.
- Camera: not bought in the first build, its place stays free. Drawn before: OAK-D Lite on a post on the front top rail, 0.445 m up, 0.03 m ahead of the drive axle since 25 Dec: the ground is in view from 0.87 m, a whole person from 2.7 m.
- 2 × VL53L1X on the front rail, 0.25 m up, 28° down, the same height and angle as before. They look
  0.64 m ahead of the front of the driven tyres, which are the first wheels to reach a drop.
- BNO085 IMU on the deck near the axle. Raspberry Pi 5 on the sensor shelf beside the LiDAR, so the I2C wires
  to the IMU and the two curb sensors are 0.17 to 0.45 m long.
- Battery on the centre line just behind the drive axle; Jetson and RoboClaw side by side in the rear box.
  These spots come from `tools/placement_search.py`, which tried every arrangement that fits and kept the one
  with about 70 % of the empty weight on the driven wheels and the shortest cables.
- GPS: Waveshare LG290P kit (ZED-F9P until 29 Dec), antenna on a 100 mm metal plate on top of the rear mast, receiver on USB.
- E-stop mushroom button on the rear mast, facing up.
- Jetson, RoboClaw, converters, fuse and contactor in one lidded plastic box at the rear of the deck.
  **An open frame keeps no rain off anything**: no driving in rain or slush until that box is real.

## Wiring

```
12 V battery ── fuse + main disconnect ─┬─ E-stop contactor ── RoboClaw ── 2 motors (+ 2 encoders)
                                        ├─ 12 V regulated converter ── Jetson Orin Nano
                                        ├─ 5 V 5 A converter ── Raspberry Pi 5
                                        └─ (free: 2 headlights later)
Fuses: main 30 A, motor feed 25 A, electronics 10 A (power budget; Electrical to confirm).

Raspberry Pi USB:   RoboClaw · RPLIDAR C1 · GPS (LG290P) · Jetson · gamepad receiver (optional)
Raspberry Pi I2C:   BNO085 · VL53L1X left · VL53L1X right                        (to be bench-tested)
Jetson USB 3:       free (a camera later)
Raspberry Pi ── Ethernet ── Jetson
E-stop button and the remote kill relay open the contactor coil; the same signal goes to a RoboClaw E-stop input.
A power diode across the contactor gives braking energy a path back to the battery (RoboClaw manual); Electrical sizes it.
The 3D LiDAR needs a steady 12 V: a step-up/step-down converter, because the battery runs from about 10 to 14.6 V.
```

The E-stop works without any software: the button cuts motor power. Software stops (curb ahead, person
ahead) go through the safety monitor as they did in Gazebo.

## Software

| Job | Package | Whose | State |
| --- | --- | --- | --- |
| *Where it runs* | *Raspberry Pi: every row except the camera and the camera part of perception, which run on the Jetson (routing moved to the Pi, 26 Dec)* | | |
| Motors, wheel odometry | `basicmicro_ros2` (ros2_control) + `diff_drive_controller` | Basicmicro, ros-controls | exists; not tried by us; which ROS 2 versions it is tested on is not checked |
| LiDAR | Slamtec's ROS 2 driver | Slamtec | not tried by us; Jazzy support not checked |
| Camera | `depthai-ros` | Luxonis | not tried by us; Jazzy support not checked |
| GPS + corrections | `ublox_dgnss` (has its own NTRIP client node), or `ntrip_client` | community | `ublox_dgnss` lists the ZED-F9P over USB on Ubuntu 24.04; `ntrip_client` is released for Jazzy |
| Position | `robot_localization` (wheel odometry + IMU + GPS) | community | Nav2's GPS tutorial uses exactly this |
| Driving a path, avoiding obstacles | Nav2 | Open Navigation | Route Server already verified on Jazzy here |
| **People, curbs, safety stops** | `cart_perception` | **ours (Jih, Justin): the perception paper** | ran in Gazebo; logic tests pass; not in Unity yet |
| **Which route, re-planned as conditions change** | rerouting package on the Nav2 Route Server | **ours (Andre): the time-sensitive rerouting paper** | interface verified |
| Manual driving, and who has the cart | `joy` (gamepad), `hand_drive` in `cart_perception` (what the pad may do, since 25 Dec; it replaces `teleop_twist_joy`), `tools/wasd_teleop.py` (keyboard), `twist_mux` | ROS community; `hand_drive` and the keyboard tool are ours | works with a faked gamepad; a real gamepad is not tried |
| Start-up | `cart_bringup` (`control.launch.py`) | ours | working; its Gazebo launches and `cart_gazebo` are finalized at `gazebo-final` |
| Simulation | Unity 6 + ML-Agents: `unity/`, `unity_bridge/` (D-022) | ours, on Unity's packages | campus and cart run in Unity, also in Play mode (`docs/unity/python-bridge.md`); no ROS 2 link |

Nothing of either paper is removed. "Our own navigation" in the earlier advice meant only the low-level
driving (follow a path, steer round a person), which Nav2 already does. Andre's work decides *which* path,
and feeds edge costs into Nav2's Route Server; Nav2 then drives it. The perception rule also stands: a LiDAR
detection is never discarded because the camera sees nothing.

## Driving it by hand

One mux decides who has the cart: gamepad first, then keyboard, then autonomy. Whoever wins still goes through
the safety monitor, so a person driving is also stopped for people and curbs. Since 25 Dec a person who lets go
leaves the cart stopped: autonomy drives again only when someone says so, and a pad that dies stops the cart
instead of handing it over. Only one checked pad can drive (`tools/check_pad.py`), and
after a silent sensor autonomy waits for Start. How to pair and drive: `docs/drive-by-hand.md`. Why it stopped: `docs/cart-log.md`.

```
ros2 launch cart_bringup control.launch.py gamepad:=true     # let go, then hold LB / L1 and push the left stick; + RB / R1 = full speed; A / Cross = inch
python tools/wasd_teleop.py                                  # W A S D in a terminal; Space = stop and hold; R = go again
```

Checked with a faked gamepad (`tests/teleop_mux_check.py`, no simulator; `tests/campus_manual_override_check.py`,
in Gazebo, at the tag `gazebo-final`, with the hand-over as it was then): the cart follows the route, reverses while the gamepad says so, and took the route up again by itself.
Not checked: a real gamepad (button numbers differ between pads), Bluetooth range, any of it on the real cart.
A gamepad is not an E-stop: the E-stop button cuts motor power without any software.

## Can it run with no internet?

Everything on the cart runs on its two computers and needs no network. The one exception is the GPS corrections,
and there are two ways round it:

- **Our own base station**: a second ZED-F9P on a tripod with a clear view of the sky, sending its
  corrections to the cart over a pair of 915 MHz serial radios. SparkFun's tutorial does exactly this with
  the board in our budget and reports a 14 mm fix. Cost: a second receiver ($259.95) and antenna ($85), plus
  the radio pair (price not checked). Fully offline; the base has to be set up before each session or
  mounted somewhere permanent.
- **No corrections**: plain GPS is good to a metre or two, which is not enough to stay on a 1.2 m walkway
  by itself.

The free route for now is INDOT's network through a phone hotspot. If the team wants the cart independent of
any network, the base station fits in the money left over.

## Risks, and the test that settles each

| Risk | Test | Who |
| --- | --- | --- |
| **The 2D LiDAR sees one slice, 0.30 m up.** Without a second sensor the cart drove under a bench seat in simulation. The proposed forward 3D LiDAR closes it in simulation (14 of 14 kinds stopped for) | buy decision (issue #23); then on a bench: the driver on Jazzy on a Pi 5, a plank at 0.40 to 0.46 m approached at 0.60 m/s at noon and at night, a wheel stop, dark wet asphalt, low sun | Jih, Justin |
| The 3D LiDAR model is an ideal sensor: no motion distortion, no warm-up, 5.5 turns a second, nothing under 8 cm reported | the same bench checks; keep the 2D LiDAR and the curb sensors, which do not depend on it | Jih, Justin |
| Does a Raspberry Pi 5 carry Nav2 with a GPS position at 0.60 m/s? | run the navigation stack on a real Pi 5 against a recorded drive and watch the CPU. Fallback: the planner moves to the Jetson, the safety monitor stays on the Pi | Jih, Justin, Andre |
| Lips on the real route. In simulation one caster meeting a lip alone stops the cart: 13 mm passes at any speed, 20 mm needs 0.5 m/s, 25 mm needs 0.6, 30 mm needs 0.85, more than the 0.60 m/s the cart is limited to; bigger wheels or more torque do not help (issue #25 for the casters) | walk SULB to Calumet Hall with a ruler: every lip, crack and joint over 10 mm, with a photo of the ground only (issue #14) | Jih, Justin, Andre |
| Forward tip when braking hard downhill (driven wheels in front). Simulated: no caster lift at 2.5 m/s² on the flat or down a 1:12 ramp, empty or with 5 kg at the bucket rim; by hand it tips at about 5 m/s² | repeat on the real cart at walking pace with a spotter before any ramp | Ian, Hunter, Adrian |
| Nothing sees behind the cart | decide after the first drives: slow turns on the spot, or put the $30 rear camera back | Jih, Justin |
| 12 V instead of 24 V: currents double, the Jetson shares a battery with the motors | battery product named; Jetson on its own regulated converter; fuse sizes redone | Samudra, JacJac |
| USB link to the RoboClaw under motor noise; what happens when the Pi stops talking | wheels off the ground, pull the USB cable while driving: the wheels must stop. The maker's Python library documents a communications timeout (`SetTimeout`, command 14: with no valid command in that time the motors are stopped; steps of 0.1 s). The ROS 2 driver never sets it (its code read 2026-12-23), so set it ourselves and save it to the controller; 0.5 s is a starting value. Not tested by us | Ian, Hunter |
| VL53L1X two-zone read and the IMU on the Pi's I2C pins | bench test with one sensor on a breadboard. Fallback: a USB-to-I2C bridge or one Teensy as a plain sensor reader | Jih, Justin |
| RTK corrections need internet on the cart, and the LTE router is gone | a phone hotspot or a spare phone with a data SIM in the bucket (the SIM is in the buying list); INDOT account requested (credentials go in the team Discord, never in the repo); or our own base station (see "Can it run with no internet?") | Andre, Comms |
| GPS next to buildings (both doors are beside walls) | log the fix quality along the route before trusting it; wheel odometry and IMU carry the gaps | Andre |
| goBILDA motor: no continuous rating published (the 25 % rule is Pololu's) | one motor on a bench supply with a brake load for 10 minutes: current and temperature | Ian, Hunter |
| **After an E-stop on a ramp the cart may roll.** With motor power cut and no brake, a loaded cart (25.53 kg) has 1.00 N·m per wheel of gravity on a 1:12 ramp against about 0.3 N·m of motor friction. Since 24 Dec a spring brake per wheel is drawn, holding 2.00 times that on paper, next to nothing to spare: not bought, not tested (hand estimates) | press the E-stop on a ramp with a spotter and nobody downhill, before any ramp on the route | Ian, Hunter, Samudra, JacJac |
| Our limit of 0.60 m/s is slower than a person | accept for the first build; a pair of 50.9:1 motors ($109.98) swaps in for about 1.2 m/s once the lip survey and the first drives are in | Jih |
| Gamepad button numbers and range | plug the real pad in, `ros2 topic echo /joy`, correct `cart_bringup/config/gamepad.yaml` | whoever brings the pad |

## Who starts on what

- **Mechanical (Adrian):** review `params/cart.yaml` and the CAD concept (`cad/renders/`, `cad/STEP/cart.step` from CI); drive wheels on bearings; caster plates; bucket mount; mast; electronics box.
- **Mechatronics (Ian, Hunter):** confirm the motor and the wheel; RoboClaw speed loop with one motor and encoder; the cable-pull stop test.
- **Electrical (Samudra, JacJac):** confirm the 12 V 15 Ah battery (30 A BMS) and the fuse sizes; fuse, disconnect, contactor and E-stop chain on a bench; the Jetson's and the Pi's converters.
- **Perception (Jih, Justin):** Ubuntu 24.04 and ROS 2 Jazzy on the Raspberry Pi 5 with the LiDAR; JetPack 7.2 and ROS 2 Jazzy on the Jetson with the camera; VL53L1X two-zone bench test on the Pi's I2C pins.
- **Routing (Andre):** InCORS account; Nav2's GPS tutorial (Gazebo had a simulated GPS; Unity has none yet); the route graph and rerouting stay as designed.
- **Comms and security:** lab network, hotspot for corrections, remote kill, SSH keys. Security hardware returns only if a paper or a grant line needs it: **Jih to check the grant proposals, which are not in this repo.**

## Buying list

`docs/budget-plan-2026-12.md`: plan v4, $3,650.05, approved by Jih on 2026-12-02 (D-017). It is plan v3 plus the 3D
LiDAR, its adapter and the OAK-D Lite's current price ($269 since July 2026). Nothing is ordered yet.

## Sources

- RoboClaw 2x30A: https://www.pololu.com/product/3684 ; user manual https://www.generationrobots.com/media/roboclaw_user_manual.pdf
- Basicmicro ROS 2 driver: https://github.com/basicmicro/basicmicro_ros2
- Nav2, navigating using GPS localization: https://docs.nav2.org/tutorials/docs/navigation2_with_gps.html
- INDOT InCORS real-time corrections: https://incors.in.gov/rtk.aspx
- `ntrip_client`: https://index.ros.org/p/ntrip_client/ ; `ublox_dgnss`: https://index.ros.org/r/ublox_dgnss/
- JetPack 7.2 and ROS 2 Jazzy on the Orin Nano (NVIDIA forum, September 2026): https://forums.developer.nvidia.com/t/is-ros2-jazzy-the-correct-version-to-use-with-jetpack-7-2-1-ubuntu-24-04/382439
- Our own GPS base station: https://learn.sparkfun.com/tutorials/setting-up-a-rover-base-rtk-system/all
- Motors and the Scout Mini price: see the base-sizing report.
- Two-computer robots: TurtleBot 4 manual https://turtlebot.github.io/turtlebot4-user-manual/software/overview.html ;
  JPL Open Source Rover https://open-source-rover.readthedocs.io/en/stable/ ; Leo Rover Vision Pack
  https://www.generationrobots.com/en/404467-vision-pack-for-leo-rover.html
- Raspberry Pi 5 prices in 2026: https://www.tomshardware.com/raspberry-pi/component-shortages-drive-raspberry-pi-prices-up-by-up-to-23-percent-escalating-lpddr4-lpddr5-costs-trigger-the-third-price-hike-of-the-year
- Battery (reference product): Bioenno Power BLF-1220A, maker's page.
