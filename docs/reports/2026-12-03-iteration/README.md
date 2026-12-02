# Iteration after cart v2: two computers, battery, placement, furniture, night, GPS

2026-12-02, Claude with Jih. Decision record: D-015. **Every simulator result here is simulation only**: simple
shapes, a 2D LiDAR that sees one slice of the world, an uncalibrated renderer. The power numbers are an
estimate from typical figures. Nothing is measured on hardware, and no part is bought.

## What was asked, and what came out

| Asked | Result |
| --- | --- |
| Jetson only for the AI, another computer for the rest: what is the best architecture? | Raspberry Pi 5 (4 GB) drives the cart, the Jetson does the AI, one Ethernet cable. The curb-stop test passes 4/4 with the camera node off. Table of who runs what: `docs/architecture.md` |
| A 12 V battery, if the maths checks out | It does with a 20 Ah pack and a 30 A BMS: worst case 23.3 A. About 5 h of driving. A 20 A BMS is too small |
| Best spots for the parts | Searched, applied: battery behind the axle on the centre line, Pi beside the LiDAR, LiDAR 4 cm higher |
| Benches and other campus furniture: what does the cart detect? | 10 of 14 kinds stopped for at about 1.3 m. **A bench and a picnic table approached between the legs are not seen: the cart drove under the seat.** Two low things are caught by the curb sensors only |
| The cause of the false detections | Found: on curb ramps the tilted scan plane meets the ground. All 107 false-track samples of the run fall in three 2-second spells on ramps. They now carry a label (83 of 107 caught, no real thing labelled); nothing is dropped |
| Two lights, and how it does at night | The aim matters more than the lights: 15° down lights legs only, 5° down lights whole figures from 4 m. Renderer not calibrated |
| GPS and a phone SIM | A simulated GPS fix is published; nothing uses it yet. The GPS stays in the first order and a data SIM is added (plan v3, $3,057.25) |

## 1. Two computers

The rule: the cart drives, steers and stops with the Jetson switched off.

- Raspberry Pi 5 (4 GB): RoboClaw, LiDAR, GPS, IMU and curb sensors; motor driver, command mux, safety
  monitor, curb detector, LiDAR tracker, localisation, Nav2.
- Jetson Orin Nano: the camera; camera detector, camera + LiDAR fusion, the rerouting AI.

Check: `python tests/campus_drop_test.py --ai false` starts perception without the camera node
(`drop_test_without_ai.json`): the cart stops 0.40 and 0.42 m before two curbs and drives down two ramps, 4/4.

Robots built the same way: Leo Rover (a Raspberry Pi runs the rover; the maker's Vision Pack adds a Jetson
Orin Nano over Ethernet), TurtleBot 4 (a Raspberry Pi 4B with 4 GB runs the robot and sensor nodes; its manual
says Nav2 and SLAM run much better on a bigger computer) and the JPL Open Source Rover (a Raspberry Pi with
RoboClaw motor controllers). Links: `docs/architecture.md`.

Not measured: whether a Pi 5 carries Nav2 with a GPS-based position at 0.85 m/s. If it does not, the planner
moves to the Jetson and the safety monitor, mux and motor driver stay on the Pi.

## 2. Battery: 12 V 20 Ah LiFePO4 with a 30 A BMS

`python tools/power_budget.py` → `power_budget.json`. Reference product: Bioenno BLF-1220A (256 Wh, 2.4 kg,
30 A continuous, 40 A for 3 s, $192.99). Assumed: rolling resistance 0.025, drive efficiency 35 %, converters
90 %, 90 % of the capacity usable, electronics at typical draw (Jetson 16 W, Pi 8 W, sensors 6 W).

| Case | Power | Current | Runs for | SULB → Calumet Hall trips |
| --- | --- | --- | --- | --- |
| Standing still, everything on | 33.6 W | 2.6 A | 6.9 h | |
| Driving on the flat at 0.85 m/s, day | 46.3 W | 3.6 A | 5.0 h | 41 |
| The same at night with both lights | 52.9 W | 4.1 A | 4.4 h | 36 |
| A long 3 % slope | 61.5 W | 4.8 A | 3.7 h | 31 |
| Up a 1:12 ramp at 0.5 m/s | 65.9 W | 5.1 A | 3.5 h | 29 |

Worst case, both motors stalled and every computer at its peak: **23.3 A against the 30 A limit**, 6.7 A to
spare. Fuses: main 30 A, motor feed 25 A, electronics 10 A. Most of the energy goes to the computers, not the
motors. With no load the cart does 1.06 m/s on a full battery and 0.81 m/s at 11.0 V.

## 3. Where the parts go

`python tools/placement_search.py` tried every LiDAR height from 0.20 to 0.50 m and every deck arrangement that
fits (`placement_search.json`); `python tools/placement_eval.py` checks the result (`placement.json`, passes).

- **LiDAR scan plane 0.30 m** (was 0.26). At 0.26 m the scan saw the cart's own curb-sensor brackets
  (10 returns at 0.13 to 0.17 m), the safety monitor read that as an obstacle touching the cart, and the cart
  would not move. Earlier campus runs did not show it because the installed model was a stale one with box
  shapes instead of the CAD meshes (a build dependency was missing; fixed). 0.30 m is the lowest plane clear
  of the cart: 3.8 cm above the brackets, 10 cm above the tyres. Returns inside the cart's footprint are also
  dropped in software now.
- Battery on the centre line, its middle 5 cm behind the drive axle. Pi on the sensor shelf, left of the
  LiDAR: the I2C wires to the IMU and the two curb sensors are 0.17, 0.28 and 0.45 m. Jetson (left) and
  RoboClaw (right) in the rear box with the fuse, contactor and converters.
- Result: 16.4 kg empty, 62 % of the weight on the driven wheels, forward tip under braking at 5.1 m/s²
  loaded down a 1:12 ramp (the cart brakes at 2.5).

![What each sensor sees at a curb ramp and at a curb, side view, geometry only](placement_side_view.png)

## 4. Lips: one step worse with the lighter battery

> **Correction, 2026-12-02 (`docs/reports/2026-12-04-lip-margin/`, 291 runs):** two statements in this section
> are wrong. The cart does **not** cross 30 mm from 0.3 m/s at stall torque: it was turned by the bump and
> left the track, and the test judged by distance only (fixed). And weight on the driven wheels is not the
> lever: the driven wheels never stop the cart, one caster meeting the lip alone does. The speed table holds.

`python tests/drive_test.py --lip 0.03` (0.6 m/s, the repo's standard check) **now stops at the 30 mm lip.**
Sweep (`lip_sweep.json`), wheel torque capped at half of stall as everywhere in the simulator:

| Lip | 0.3 m/s | 0.5 m/s | 0.6 m/s | 0.85 m/s |
| --- | --- | --- | --- | --- |
| 13 mm (the ADA maximum) | crosses | crosses | crosses | crosses |
| 20 mm | stops | crosses | crosses | crosses |
| 25 mm | stops | stops | crosses | crosses |
| 30 mm | stops | stops | **stops** | crosses |

The cart of D-014, 2.5 kg heavier, has the same table except that it crosses 30 mm at 0.6 m/s. So does this
cart with 68 % of its weight on the driven wheels instead of 62 % (the frame about 35 mm further forward on
the axle); that is a kinematics change for one cell of the table and is not made. With the wheel torque at
stall (9.2 N·m) this cart crosses 30 mm from 0.3 m/s: what limits it is how much of stall the motor may use
for a second, which Ian and Hunter have to settle on a bench. The braking test still passes (no caster lift
at 2.5 m/s², flat and down a ramp, empty and loaded).

## 5. Campus furniture

`python tests/furniture_detection_test.py` → `furniture.json`. Fourteen kinds of thing a campus has, as
simple shapes (`tools/campus_furniture.py`; the campus world now scatters the same shapes beside its
walkways). Each stands 6 m ahead on flat ground. The cart drives at it at 0.6 m/s, and once more past it
1.3 m to the side. The safety monitor decides from the raw LiDAR points and the curb sensors.

| Thing | What the 0.30 m scan plane meets | Tracked | Driving straight at it |
| --- | --- | --- | --- |
| Bench, long side across the path | 2 parts, widest 40 cm | tracked from 5.3 m | **not stopped: drove 18 cm under the seat until the bucket hit it; safety monitor "clear" throughout** |
| Picnic table, across the path | 4 parts, widest 8 cm | tracked from 6.0 m | **not stopped: drove 18 cm under the seat until the bucket hit it; safety monitor "clear" throughout** |
| Litter bin | one part, 60 cm wide | tracked from 6.0 m | slowed and held 1.29 m before it |
| Recycling station | one part, 120 cm wide | tracked from 6.0 m | slowed and held 1.30 m before it |
| Lamp post | 2 parts, widest 30 cm | tracked from 6.0 m | slowed and held 1.32 m before it |
| Bollard | one part, 16 cm wide | tracked from 6.0 m | slowed and held 1.33 m before it |
| Bike rack | 6 parts, widest 5 cm | tracked from 5.4 m | slowed and held 1.23 m before it |
| Parked bicycle | 2 parts, widest 66 cm | tracked from 6.0 m | slowed and held 1.35 m before it |
| Kick scooter parked across the path | one part, 4 cm wide | tracked from 3.5 m | stopped 38 cm before the deck, on the handlebar stem at the edge of its corridor (17 cm in the first run); the deck is below the scan plane |
| Hydrant | one part, 24 cm wide | tracked from 6.0 m | slowed and held 1.32 m before it |
| Planter | one part, 100 cm wide | tracked from 6.0 m | slowed and held 1.28 m before it |
| A-frame sign | one part, 60 cm wide | tracked from 6.0 m | slowed and held 1.34 m before it |
| Traffic cone | one part, 14 cm wide | tracked from 6.0 m | slowed and held 1.26 m before it |
| Car-park wheel stop (12 cm high) | nothing | never tracked | LiDAR sees nothing; the curb sensors flagged it and the cart stopped with the tyres 3 cm from it |

- **Ten kinds are stopped for with about 1.3 m to spare**, and all of them are tracked from 5.4 to 6 m.
- **A bench or picnic table met between its legs is not seen as being in the way.** The legs stand outside
  the corridor the cart checks (its width plus 15 cm each side), the seat is 10 to 12 cm above the scan plane, and
  the bucket stands at seat height. The tracker does report the legs, as two things beside the path.
  A camera detector would not fix this by itself: it has to turn "a bench" into a distance.
- Anything lower than 0.30 m is outside the LiDAR's world. The two curb sensors catch some of it, late:
  3 cm for the wheel stop. They are built to find drops, not things lying on the ground.
- Passing 1.3 m beside each thing never slowed the cart: no false stops.
- Not tried: things approached at an angle, glass, chains between bollards, anything overhanging above
  0.30 m other than a seat (a truck's tail lift, a barrier arm), children, dogs.

What would close the bench gap, for Jih to choose (issue #23): the OAK-D's depth image turned into
"nearest thing in front of the bucket" (on the Jetson, so the stop would depend on the AI computer), or a
small range sensor at seat height on the Pi (cheap, short range in sunlight), or a second LiDAR tilted
down. None is tried.

## 6. Where the false detections come from

`python tests/campus_perception_eval.py --lighting day` → `perception_day/` (first 240 s of the route, 55 % of it,
12 walking people, Gazebo's ground truth; the run now logs every false track with the cart's tilt).

| | This cart, LiDAR at 0.30 m |
| --- | --- |
| People within 3 m tracked | 98.7 % (156 samples) |
| People 3 to 8 m tracked | 98.1 % (417 samples) |
| False-track samples within 8 m | 107 (precision 0.923) |
| Median position error | 0.15 m (target 0.10) |
| Collisions; closest pass to a person | 0; 0.54 m |

The same cart with the LiDAR at 0.26 m gave 134 false samples and 0.16 m (cart v2 report). The six-wheel
cart's reports give 0 to 32 false samples and 0.09 to 0.125 m, on runs of different lengths, so only the
direction is comparable: fewer false tracks and a smaller error than now.

**All 107 false-track samples fall in three spells of about 2 seconds, each while the cart was on a curb
ramp** (body tilted 1.9° to 6°; a 1:12 ramp is 4.8°). They lie 4 to 8 m from the cart, on the side the scan
plane tilts down towards. This cart has no suspension, so the LiDAR tilts with the body, and from 0.30 m up
a plane tilted 4.8° meets flat ground 3.6 m away; the lawn level, 0.15 m higher, even closer. The six-wheel
cart kept its body level over the same ramps and carried the LiDAR higher.

Earlier guesses that were wrong or unproven: the log said the cart's own parts were ruled out as a cause. That
check ran on a stale model with box shapes; with the real meshes the LiDAR at 0.26 m did see the cart's
brackets (section 3). That is fixed separately and is not what these 107 samples are.

What was done about it: **a label, not a filter.** While the IMU says the cart is tilted more than 1.5°, a
track that lies within 0.20 m of where the ground should be is published with the class `possible_ground`.
It is still published, and the safety monitor still acts on the raw points. In this run the label caught
83 of the 107 false samples and no real thing (no person, no furniture, no wall); setting labelled tracks
aside, precision is 0.982. The other 24 false samples sit further from the expected ground than the 0.20 m band.

Why not drop them: seen from a ramp, a person's shin 2 m ahead lands in the same band. This run had no person
in that spot, so the label's cost is **not measured**; it needs a run with people on and below the ramps.
A real fix needs the third dimension (camera depth, or a LiDAR that is not a single slice).

Still unexplained: the position error of tracked people, 0.15 m against a 0.10 m target.

## 7. Night, with two headlights

`python tests/night_lights_test.py` → `night/`. A dark flat scene, five figures 3 to 10 m ahead (plain
cylinders, light or dark grey) and a bench; one camera frame without lights and one for each aim.

![Lights off, 15° down, 5° down, level](night/night_comparison.png)

Top left: lights off. Top right: aimed 15° down. Bottom left: 5° down. Bottom right: level.

| Figure | Off | 15° down | 5° down | Level |
| --- | --- | --- | --- | --- |
| Light clothes, 3 m | 21 | 26 | 66 | 90 |
| Dark clothes, 4 m | 3 | 8 | 37 | 55 |
| Light clothes, 6 m | 21 | 54 | 146 | 159 |
| Dark clothes, 7 m | 3 | 13 | 48 | 51 |
| Light clothes, 10 m | 21 | 36 | 74 | 74 |

Mean brightness of the whole figure in the picture, 0 to 255.

- Aimed 15° down, the first guess, the lights put a bright patch on the ground and light figures up to the
  knees: the upper half of every figure is exactly as dark as with the lights off.
- Aimed 5° down, figures from 6 m on are lit from head to foot, and the near ones up to the waist.
  `params/cart.yaml` now has 5°.
- The bench 5 m ahead and 2 m to the side stays dark at every aim: a 70° flood does not reach it.
- What this cannot say: how bright a real 3 W LED is, what the OAK-D Lite's small sensor makes of it, or how
  much the lights dazzle a person walking towards the cart. The LiDAR does not need light. A night test of the
  real camera with the real lights is the only measurement that counts.

## 8. GPS in the simulator

The model has Gazebo's NavSat sensor at the antenna's place on the mast; the worlds carry the campus origin
(41.58434, −87.47409, the SULB centroid of the campus frame). `/gps/fix` arrives at 5 Hz. The smoke test
drives 1.47 m east by odometry and the fix moves 1.48 m east, −0.01 m north. The noise is an **ideal RTK
fix** (1.4 cm): no multipath, no dropouts beside buildings, no float periods. Real GPS next to SULB and
Calumet Hall will be worse.

Nothing uses the fix yet. `robot_localization` and Nav2 are not set up, and every drive still uses Gazebo's
true position. That is the next piece of software, and it is normal navigation (get from A to B, go round
things): Andre's rerouting was not touched.

## Not done

- Localisation and Nav2 in the simulator (above).
- The bench case: closed in simulation afterwards by a proposed forward 3D LiDAR (`docs/reports/2026-12-04-front-3d-lidar/`).
- Hardware: the Jetson and Pi set-up and the curb-sensor bench test need the parts on a desk.
- The position error of tracked people (median 0.15 m against the proposal's 0.10 m) is not explained.

## Reproduce

```
cd tools && python placement_search.py --apply --out ../docs/reports/2026-12-03-iteration/placement_search.json
python power_budget.py --out ../docs/reports/2026-12-03-iteration && python placement_eval.py --out ../docs/reports/2026-12-03-iteration
cd .. && colcon build && source install/setup.bash
python tests/furniture_detection_test.py --out docs/reports/2026-12-03-iteration/furniture.json      # about 20 min
python tests/campus_perception_eval.py --lighting day --out docs/reports/2026-12-03-iteration/perception_day   # about 25 min
python tests/campus_drop_test.py --ai false --out docs/reports/2026-12-03-iteration/drop_test_without_ai.json
python tests/night_lights_test.py --out docs/reports/2026-12-03-iteration/night
```
