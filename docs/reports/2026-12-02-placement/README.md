# Where the bought parts go, and whether that makes sense

**Geometry on paper, 2026-12-02. Nothing here has been mounted or measured on a robot.**
Tool: `python tools/placement_eval.py --out docs/reports/2026-12-02-placement`. Parts and sizes:
`params/components.yaml` (from the team budget sheet). Rules: the `component-placement` skill.

![inside](../../../cad/renders/cart_inside.png)

## What did not match the budget

| In the sim and CAD until now | In the budget | Effect |
| --- | --- | --- |
| 2 × Benewake TF-Luna (2° beam, 0.2–8 m, UART) for curbs | 2 × Pololu VL53L1X (27° cone, up to 4 m in the dark, I2C) | different beam, different wiring, different curb logic; see below |
| 6 driven wheels | 5 motors (4 + 1 spare) | one motor short, no spare |
| 150 mm solid wheels | 6–8 in pneumatic wheels (estimate) | RG-D1 |
| no parts inside the body | Jetson, RoboClaw, Teensy, Pi 5, LTE router, converters, fuse block, contactor, battery | now in `cad/src/components.py` (`cart_inside`) |
| one battery | two budgeted: 20 Ah (Electrical) and 50 Ah (Mechanical) | the 50 Ah case is about 104 mm taller than the tray (typical case size; no product chosen) |

## Curb sensors (answers issue #16)

Stopping distance at the 1.0 m/s service speed is 0.65 m (braking at 1 m/s² plus latency).

| Candidate | height, tilt down | looks ahead of the front tyre | a legal 1:12 ramp reads as | smallest drop it can tell from a ramp | fastest speed it can still stop from |
| --- | --- | --- | --- | --- | --- |
| A  what the sim models: TF-Luna, 2 deg beam | 0.20 m, 30.0000701530499° | 0.31 m | +7.6 cm of range | 8.5 cm | 0.73 m/s |
| B  bought VL53L1X, full 27 deg cone, same pose | 0.20 m, 30.0000701530499° | 0.30 m | +6.0 cm of range | 4.0 cm | 0.70 m/s |
| C  VL53L1X, 15 deg region of interest, same pose | 0.20 m, 30.0000701530499° | 0.31 m | +7.0 cm of range | 4.5 cm | 0.72 m/s |
| D  VL53L1X two zones, same pose | 0.20 m, 30.0000701530499° | 0.42 m | slope 0.055 | 4.0 cm | 0.83 m/s |
| E  best found: VL53L1X two zones, z 0.25 m, pitch 26 deg | 0.25 m, 26° | 0.65 m | slope 0.047 | 4.5 cm | 1.06 m/s |

![side view](placement_side_view.png)

What this says:

1. **One beam cannot tell a ramp from a drop.** Whatever the sensor, a 1:12 ramp falls by (look-ahead ÷ 12),
   so a single range reads it as a drop of that size. That is the stall in issue #16, and the bought sensor
   has the same problem in the old pose (rows B, C).
2. **The bought sensor can do something the modelled one cannot.** The VL53L1X lets the host move a small
   region of interest across its receiver. Reading a near zone and a far zone (±6°) from the same sensor gives
   two ground points, and the slope between them: about 0.05 on a legal ramp, far more at a curb. No extra
   hardware.
3. **Best pose found (row E):** same front corners, 5 cm higher (0.25 m) and tilted 26° down instead of 30°.
   It looks 0.65 m ahead of the tyre, enough to stop from service speed, and tells drops of 4.5 cm or more
   from a ramp. The old pose can only stop in time from about 0.7 m/s.
4. Needs: the body pitch from the IMU (±3° of pitch is as big as the ramp's slope), short-distance mode
   (sunlight cuts the VL53L1X's range; the readings here are under 0.9 m), a clear window in front of each
   sensor, and one XSHUT line each so the two share the I2C bus.

Not done: the simulator still models the TF-Luna beam and the old pose, and the curb detector is unchanged.
Changing them is the decision in issue #16.

## LiDAR (RPLIDAR C1, one unit)

| Candidate | scan plane | clear arc | sees shins | sees a 15 cm curb | hits the ground ahead when the cart is on a ramp | note |
| --- | --- | --- | --- | --- | --- | --- |
| current: notch at the front of the tray | 0.23 m | 240° | yes | no | 2.7 m | rear 120 deg blocked by the body: rear ultrasonics and rear camera cover it |
| low: under the front bumper | 0.12 m | 172° | yes | yes | 1.44 m | front wheels cut the arc; sees curbs but every ramp looks like a wall |
| high: mast above the lid, rear corner | 0.62 m | 360° | no | no | 7.44 m | full circle, but looks over small obstacles and curbs, shakes, and the lid opens past it |
| brow: slot under the lid rim, front | 0.47 m | 200° | no | no | 5.64 m | hip height: misses shins of children, benches' legs, bollards under 0.47 m |

Keep the current place. No single height sees both people's legs and a 15 cm curb without also seeing every
ramp as a wall, so **curbs are not the LiDAR's job**: they belong to the ToF pair up close and the stereo
camera further out. The rear 120° stays blind to the LiDAR.

## Stereo camera (OAK-D Lite)

| Candidate | ground visible from | whole 1.8 m person from | depth on the ground from | rules |
| --- | --- | --- | --- | --- |
| current: behind the visor, level | 0.86 m | 2.67 m | 0.79 m | pass |
| visor, 10 deg down | 0.58 m | 4.45 m | 0.54 m | fails a rule |
| visor, 5 deg up | 1.09 m | 2.18 m | 0.99 m | fails a rule |
| low: front of the tray, level | 0.51 m | 3.02 m | 0.47 m | fails a rule |

Keep it level behind the visor. Tilting it down loses people's heads inside 4 m. Its depth image reaches the
ground from 0.79 m, beyond the stopping distance: a curb can be found in the depth image before the ToF
sensors see it. That is the second curb detector worth building (the proposal asks for curbs within 2 m).

## Ultrasonics (6 × JSN-SR04T)

At 0.255 m high and level, the edge of a 60° beam meets the ground 0.44 m out, inside the range
they are meant to cover, and they are blind inside 0.25 m. Mount them as high as the shell allows and tilt them
up about 23°, or expect ground echoes. The beam angle is a seller's figure, not a datasheet one: measure it first.

## Inside the tray

10 parts on the base plate, no overlaps, nothing in the LiDAR notch; tray inside is 588 × 348 × 111 mm.
The parts weigh 6.6 kg with their centre 47 mm behind the middle axle and 4 mm off the centre line.

| Cable | kind | length with 25 % slack | limit | |
| --- | --- | --- | --- | --- |
| OAK-D Lite -> Jetson | USB 3 | 0.57 m | 2.0 m | ok |
| RPLIDAR C1 -> Jetson | USB 2 | 0.25 m | 5.0 m | ok |
| ToF left -> Teensy | I2C | 0.47 m | 0.5 m | ok |
| ToF right -> Teensy | I2C | 0.32 m | 0.5 m | ok |
| IMU -> Teensy | I2C | 0.38 m | 0.5 m | ok |
| Teensy -> RoboClaw | UART | 0.5 m | 3.0 m | ok |
| Teensy -> Jetson | USB 2 | 0.27 m | 5.0 m | ok |
| battery -> fuse block | power | 0.36 m | 0.6 m | ok |
| fuse block -> RoboClaw | power | 0.21 m | 0.6 m | ok |

- Battery in the middle on the centre line; motor controller, fuse block and contactor behind it (short thick
  leads, motor noise at the rear); Jetson, Teensy and Pi in front (short USB to the camera and LiDAR).
- The left ToF's I2C run is close to the 0.5 m limit: put the Teensy on the centre line or use an I2C extender.
- The Jetson needs 9–19 V, not the 24 V bus: one of the two converters is for it alone.
- The 20 Ah battery uses 110 of the 111 mm of height: no room above it for anything.

## Needs a person

- Which ToF sensor is really being bought, and whether to rework the curb detector for two zones (issue #16).
- The 50 Ah battery does not fit under the cargo tub (RG-E1).
- A sixth motor and a spare (budget).
- Sizes marked "typical" in `params/components.yaml` are stand-ins until products are chosen.
