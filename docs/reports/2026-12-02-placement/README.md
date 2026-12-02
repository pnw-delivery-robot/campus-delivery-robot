# Where the bought parts go, and whether that makes sense

> **SUPERSEDED CART (2026-12-02).** This report was made with the six-wheel rocker-bogie cart, which decision
> D-013 replaced with two driven wheels and two casters. The method and the campus world still apply; the
> cart numbers do not. Current results: `docs/reports/2026-12-02-cart-v2/` and `docs/reports/2026-12-03-iteration/`.

**Geometry on paper plus simulation, 2026-12-01/02. Nothing here has been mounted or measured on a robot.**
Tool: `python tools/placement_eval.py --out docs/reports/2026-12-02-placement`. Parts and sizes:
`params/components.yaml` (from the team budget sheet). Rules: the `component-placement` skill.

![inside](../../../cad/renders/cart_inside.png)

## What did not match the budget, and what was done (D-011, 2026-12-01)

| In the sim and CAD before | In the budget | Now |
| --- | --- | --- |
| 2 × Benewake TF-Luna (2° beam) for curbs | 2 × Pololu VL53L1X (27° cone, I2C) | **VL53L1X in the sim**, two zones per sensor, new pose, new curb detector (below) |
| 6 driven wheels | 5 motors (4 + 1 spare) | **7 motors** (6 + 1 spare): `docs/budget-plan-2026-12.md` |
| one battery | 20 Ah and 50 Ah both budgeted | **20 Ah**; the 50 Ah is about 10 cm too tall for the tray and is not bought |
| no parts inside the body | Jetson, RoboClaw, Teensy, Pi 5, LTE router, converters, fuse block, contactor, battery | in `cad/src/components.py` (`cart_inside`) |
| 150 mm solid wheels | 6–8 in pneumatic wheels (estimate) | open: RG-D1 |

## Curb sensors (closes the stall in issue #16)

Stopping distance from the 1.0 m/s service speed is 0.35 m with the new 2.5 m/s² braking limit
(it was 0.65 m at 1 m/s²).

| Candidate (on paper) | looks ahead of the front tyre | a legal 1:12 ramp reads as | smallest drop it can tell from a ramp | fastest speed it can still stop from |
| --- | --- | --- | --- | --- |
| A  until 2026-12-01: TF-Luna, 2 deg beam, 0.20 m, 30 deg | 0.31 m | +7.6 cm of range | 8 cm | 1.11 m/s |
| B  VL53L1X, full 27 deg cone, one reading, old pose | 0.30 m | +6.0 cm of range | 4 cm | 1.06 m/s |
| C  VL53L1X, two zones, old pose | 0.42 m | slope up to 0.083 | 5 cm | 1.24 m/s |
| D  in the sim now (params/cart.yaml): VL53L1X, two zones | 0.59 m | slope up to 0.083 | 6 cm | 1.50 m/s |

![side view](placement_side_view.png)

1. **One beam cannot tell a ramp from a drop.** A 1:12 ramp falls by (look-ahead ÷ 12), so a single range reads
   it as a drop of that size, whatever the sensor or threshold. That was the stall.
2. **The VL53L1X can be read as two zones.** Its region of interest is moved 6° down, then 6° up: two ground
   points per sensor, so the slope ahead. Anything up to 1:12 either way is "ok" (the cart's own pitch on a ramp
   makes level ground look like 1:12 the other way, so the whole 1:12 is allowed); steeper falling is a drop.
   No extra hardware, no IMU needed.
3. **Pose in `params/cart.yaml`:** same front corners of the tray, 0.25 m high (was 0.20), 28° down (was 30°).
4. **The price:** drops under about 6 cm are no longer flagged (the old detector flagged 2.3 cm, and every ramp).
   The cart climbs 3 cm lips; a 15 cm curb reads four times over the limit.
5. **Two more changes were needed to actually stop in time** (found by the test below, not on paper): braking
   at 2.5 m/s² instead of 1 m/s² for a safety stop, and walking pace (0.5 m/s) while the ground ahead slopes at all.

### Test in the simulator, perception in the loop (`tests/campus_drop_test.py`, 0.9 m/s)

| Case | must | result | |
| --- | --- | --- | --- |
| curb, driving north | stopped | stopped with the front tyre 0.30 m before the edge | pass |
| curb, driving east | stopped | stopped with the front tyre 0.35 m before the edge | pass |
| ramp at (-139, -125) | passed | drove down to road level, no drop-off stop | pass |
| ramp at (-9, -200) | passed | drove down to road level, no drop-off stop | pass |

### Whole route with perception on (`perception_day.json`, day, 12 people walking)

| | flat-ground detector on the two-level campus (earlier today) | two-zone VL53L1X |
| --- | --- | --- |
| Route completed | 13 %, stalled at a ramp | **99.5 %** (reached Calumet Hall) in 423 s |
| Time stopped | 188 of 240 s | 6.4 s, 5 stops |
| People within 3 m tracked | 94 % (70 samples) | 97.5 % (204 samples) |
| Median position error | 10.3 cm | 8.8 cm |
| Tracks that match nothing real | 1 | 32 samples (precision 97 %) |
| Closest approach to a person, collisions | 0.54 m, 0 | 0.44 m, 0 |

The 32 false track samples are new. Likely the LiDAR plane meeting the ground while the cart is tilted on a ramp;
not checked yet.

The first run of the curb test failed on a ramp: the picture the sensors see had a 15 cm pit at the top of some ramps
that the collision mesh did not have. Fixed in `tools/campus_ground.py`.

Still needed on the real sensor: short-distance mode (sunlight cuts its range; readings here stay under 1 m),
a clear window, one XSHUT line each so both share the I2C bus, and a driver that sends the two zone ranges.
**None of this has been tried on a real VL53L1X**, and whether the real motors brake at 2.5 m/s² is untested.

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
| ToF left -> Teensy | I2C | 0.46 m | 0.5 m | ok |
| ToF right -> Teensy | I2C | 0.46 m | 0.5 m | ok |
| IMU -> Teensy | I2C | 0.31 m | 0.5 m | ok |
| Teensy -> RoboClaw | UART | 0.58 m | 3.0 m | ok |
| Teensy -> Jetson | USB 2 | 0.19 m | 5.0 m | ok |
| battery -> fuse block | power | 0.36 m | 0.6 m | ok |
| fuse block -> RoboClaw | power | 0.21 m | 0.6 m | ok |

- Battery in the middle on the centre line; motor controller, fuse block and contactor behind it (short thick
  leads, motor noise at the rear); Jetson, Teensy and Pi in front (short USB to the camera and LiDAR).
- The Teensy sits on the centre line so both ToF I2C runs are 0.46 m; with the sensors at 0.25 m it was 0.54 m on one side.
- The Jetson needs 9–19 V, not the 24 V bus: one of the two converters is for it alone.
- The 20 Ah battery uses 110 of the 111 mm of height: no room above it for anything.

## Still open

- Wheels (RG-D1), the real chassis and mounts (Adrian), and every size marked "typical" in `params/components.yaml`.
- A VL53L1X on the bench: two-zone readings outdoors in sun, on asphalt, concrete and wet ground.
- Braking at 2.5 m/s² with the real motors and RoboClaw (Ian, Hunter).
- A second curb detector from the OAK-D depth image, which sees the ground from 0.79 m.
