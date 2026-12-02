# A forward 3D LiDAR to see what the 2D LiDAR misses (issue #23)

2026-12-02, Claude for Jih. **Simulation only, and a proposal: nothing is bought, nothing is measured on
hardware.** The sensor is modelled on the Unitree 4D LiDAR L2 from its published figures. The model is kind to
it in ways listed at the end.

## The problem, and what was tried

The cart drove under a bench seat and a picnic-table seat until the bucket hit, with the safety monitor
reporting "clear" (`docs/reports/2026-12-03-iteration/`). Its 2D LiDAR sees one slice 0.30 m above the ground.

Tried here: a second LiDAR that scans a whole hemisphere, on the camera's post at 0.80 m, looking forward and
down. A small node on the robot computer turns its cloud into one number: how far the cart can drive before
something is inside the space it is about to sweep. The safety monitor acts on the smaller of that number and
the 2D LiDAR's. It can add a stop and cannot remove one.

## Result

| Thing | Before (2D LiDAR + curb sensors) | Now | Stopped by | First inside the 3D clearance at | Passing 1.3 m beside it |
| --- | --- | --- | --- | --- | --- |
| Bench, long side across the path | drove into or under it (-0.18 m) | stopped 1.33 m before it | 3D | 5.64 m | no slowing |
| Picnic table, across the path | drove into or under it (-0.18 m) | stopped 1.27 m before it | 3D | 5.12 m | slowed: clear, slow |
| Litter bin | stopped 1.29 m before it | stopped 1.34 m before it | 2D + 3D | 5.57 m | no slowing |
| Recycling station | stopped 1.30 m before it | stopped 1.35 m before it | 2D + 3D | 5.62 m | no slowing |
| Lamp post | stopped 1.32 m before it | stopped 1.35 m before it | 2D + 3D | 5.71 m | no slowing |
| Bollard | stopped 1.33 m before it | stopped 1.37 m before it | 2D + 3D | 5.79 m | no slowing |
| Bike rack | stopped 1.23 m before it | stopped 1.27 m before it | 2D + 3D | 5.04 m | no slowing |
| Parked bicycle | stopped 1.35 m before it | stopped 1.39 m before it | 2D + 3D | 5.85 m | no slowing |
| Kick scooter parked across the path | stopped 0.38 m before it | stopped 1.37 m before it | 3D | 5.81 m | no slowing |
| Hydrant | stopped 1.32 m before it | stopped 1.37 m before it | 2D + 3D | 5.75 m | no slowing |
| Planter | stopped 1.28 m before it | stopped 1.32 m before it | 2D + 3D | 5.37 m | no slowing |
| A-frame sign | stopped 1.34 m before it | stopped 1.39 m before it | 2D + 3D | 5.84 m | no slowing |
| Traffic cone | stopped 1.26 m before it | stopped 1.30 m before it | 2D + 3D | 5.73 m | no slowing |
| Car-park wheel stop (12 cm high) | curb sensors, tyres 3 cm from it | stopped 1.35 m before it | 3D | 5.78 m | no slowing |

`python tests/furniture_detection_test.py` → `furniture.json`: each thing 6 m ahead on flat ground, the cart
driving at it at 0.6 m/s, then once more past it 1.3 m to the side. "Before" is the run of
`docs/reports/2026-12-03-iteration/`.

- **All 14 kinds are now stopped for, 1.27 to 1.39 m before them.** The bench and the picnic table are
  stopped for by the 3D LiDAR alone: the 2D LiDAR still reports a clear corridor.
- The two low things changed most: the scooter's deck from 0.38 m (0.17 m in an earlier run) to 1.37 m, the
  wheel stop from 3 cm to 1.35 m. Before, they were caught late and half by luck.
- Nothing got worse driving straight at a thing. The ten kinds the 2D LiDAR already handled stop 3 to 5 cm
  earlier, with both sensors agreeing.
- **One change when passing beside:** the cart no longer squeezes past the picnic table at 1.3 m. The end
  of the table is 13 cm from the tyres there, 2 cm inside the 15 cm margin, and the cart slows to a crawl
  1.1 m before it. The 2D LiDAR let it pass because it sees only the legs, which stand 20 cm further in.
  At 1.5 m to the side the cart passes without slowing (`furniture_beside_1p5m.json`). By the monitor's own
  margin the new behaviour is the correct one, but the cart has no planner to steer round, so it waits.
- Every thing was inside the 3D clearance from 5.0 to 5.9 m, which is as far as the node looks (6 m). That
  is the ideal sensor talking; see "What the model leaves out".
- Control run, same build with `--lidar3d false` (`furniture_without_3d.json`): the cart drives 15 cm under
  the bench seat again and reaches the wheel stop to 3 cm. So the change comes from the sensor.

Other checks, all with the 3D LiDAR fitted:

| Check | Result |
| --- | --- |
| Perception unit tests | 18 pass, 11 of them new (`cart_perception/test/test_sweep3d.py`): flat ground with 2 cm noise is clear, a ramp up ahead is clear, flat ground seen from a cart coming down a ramp is clear, a curb up is a step, a wheel stop is seen, a 5 cm plank is **not** |
| `python tests/campus_drop_test.py --ai false` | 4/4: stops 0.41 and 0.43 m before two curbs, drives down two ramps (`drop_test_without_ai.json`) |
| Campus route, day, first 240 s | 54.6 % of the route (54.5 % before); 1 safety stop, 1.3 s stopped (1 and 1.1 s before; the count now includes the wait for the first cloud at start-up); people within 3 m tracked 99.3 %; closest pass 0.57 m; no collision (`perception_day/metrics.json`). The 3D clearance did not slow the route |
| `bash tests/ros_smoke.sh` | passes: `/lidar3d/points` at 5.5 Hz; simulator speed 0.60 of real time with the sensor, 0.64 without (one run each). One earlier run failed on the camera rate (4.5 Hz) while other simulations were loading the machine |
| `python tests/drive_test.py --lip 0.02 --must-pass` | passes |
| `python tests/drive_test.py --lip 0.03` (0.6 m/s) | crosses with this cart (16.9 kg). It stopped at 16.4 kg. This lip sits on the edge: do not read it as fixed |
| `python tests/brake_tip_test.py` | passes: no caster lift at 2.5 m/s² in six cases (`brake_tip.json`) |
| `tools/placement_eval.py`, `tools/power_budget.py`, `cad run src/checks.py` | pass |

Not run: `tests/campus_curb_test.py` and `tests/teleop_mux_check.py` (neither uses the safety monitor), dusk and
night (a LiDAR does not use light; the simulator has no sun in the lens either).

## What it costs

| | Cart of D-015 | With the 3D LiDAR |
| --- | --- | --- |
| Money | | $419 at the maker, $477.80 in stock at RobotShop, plus about $15 for a USB-Ethernet adapter (the Pi's one Ethernet port is the Jetson link). In no buying plan yet |
| Driving time on the flat (estimate) | 5.0 h | 3.9 h |
| At night with the lights | 4.4 h | 3.5 h |
| Worst-case current against the 30 A limit | 23.3 A | 24.5 A |
| Mass, empty | 16.4 kg | 16.9 kg |
| Forward tip under braking, loaded, down a 1:12 ramp | 5.13 m/s² | 4.92 m/s² (the cart brakes at 2.5) |
| Sideways tip angle (CAD estimate) | 40.7° | 39.1° |
| Battery position | 5 cm behind the axle | 8 cm behind, to keep 62 % of the weight on the driven wheels |

- **Low things.** Nothing lower than 8 cm is reported unless it is a full-width step of 4 cm or more. The cart
  crosses 2 cm lips. Between 2 and 8 cm nothing warns it: a 5 cm plank is not seen (a unit test says so).
  The 8 cm floor is four times the assumed 2 cm range noise; with a quieter sensor it could come down.
- **Speed of the sensor.** One cloud every 0.18 s. At 0.85 m/s the cart moves 15 cm between clouds.
- **A new way to stand still.** With the sensor fitted, no fresh cloud means no driving. A loose Ethernet plug
  stops the cart. That is the intent, and it will also be the first thing that annoys people.
- **Closer margins.** The cart now waits where it used to squeeze past (the picnic table above).
- **Simulator.** 0.60 of real time with the sensor against 0.64 without, one run each on this machine.

## How it works

- **The sensor in the simulator.** A Gazebo `gpu_lidar` whose axis lies along the unit's axis. The L2 scans
  "spokes" from its axis out to 6° past its base plane: 216 spokes a second and 5.55 turns a second. The model
  has 38 spokes of 296 points each, 11,248 points per turn against the real 11,532, and the same spokes every
  turn. Range noise 2 cm (assumed). Range limit 15 m, the maker's figure for dark surfaces.
- **The mount** was chosen by geometry (`python tools/lidar3d_mount.py`, `lidar3d_mount.json`): it counts
  the returns that land on seven test shapes 1 to 4 m ahead.

  | Height | Pitch | Rays lost on the cart | Ground seen from | Fewest returns on any shape at 2 m | at 3 m | Bench seat at 3 m | Wheel stop at 3 m |
  | --- | --- | --- | --- | --- | --- | --- | --- |
  | 0.53 m | 70° | 8.1 % | 0.35 m | 10 | 6 | 17 | 23 |
  | 0.53 m | 90° | 13.2 % | 0.35 m | 9 | 6 | 92 | 76 |
  | 0.53 m | 105° | 19.0 % | 0.35 m | 23 | 6 | 21 | 92 |
  | 0.53 m | 120° | 26.4 % | 0.35 m | 9 | 6 | 9 | 38 |
  | 0.80 m | 70° | 0.5 % | 0.12 m | 9 | 6 | 15 | 24 |
  | 0.80 m | 90° | 3.2 % | 0.12 m | 10 | 7 | 66 | 59 |
  | 0.80 m | 105° | 6.1 % | 0.0 m | 32 | 15 | 48 | 198 |
  | 0.80 m | 120° | 10.3 % | 0.12 m | 10 | 6 | 17 | 42 |

  Chosen: 0.80 m up, the unit's axis 15° below level (pitch 105°). The top of the unit is at 0.845 m, under
  the mast (0.85 m) and the 0.875 m limit. The post is the camera's post made longer; it stands in front of
  the bucket, which still loads from above.
- **The swept space** (`cart_perception/sweep3d.py`, numpy only): the cart's width plus 15 cm each side, from
  the ground up to 0.90 m (the cart is 0.85 m tall), out to 6 m. Things lower than the frame's underside
  (0.185 m) count only within 5 cm of the tyres: a curb edge beside the cart is not in its way.
- **The ground.** On a 1:12 ramp the ground ahead is 0.25 m higher or lower 3 m away, so a fixed "anything
  above 6 cm" rule would stop the cart at every ramp. Instead the ground is followed outward in 10 cm steps:
  in each step the ground is the median height of the returns, and it may rise no faster than 0.12 m per
  metre. A return more than 8 cm above that ground is part of an obstacle; three of them within 20 cm of each
  other make one. Ground that jumps up by more than 4 cm beyond what a ramp could do is a step, and a step is
  an obstacle too: the cart cannot climb a curb.
- **The safety monitor** takes `min(2D corridor distance, 3D clearance)`. With the 3D LiDAR fitted it also
  refuses to drive when the 3D clearance is missing or older than one second, so a dead sensor or driver
  stops the cart. `perception.launch.py lidar3d:=false` runs the cart of D-015 for comparison.
- It runs with `ai:=false`: nothing here needs the Jetson or the camera.

## What the model leaves out

- **Motion.** A real cloud is collected over 0.18 s while the cart moves and turns; here every point of a
  cloud is taken at one instant.
- **The scan pattern.** The spokes fall in the same places every turn, and all of them meet at the unit's
  axis, which here points at the ground 3 m ahead. Whether the real unit has returns right at its axis is
  not in the research. Counts close to the axis are the most flattering numbers in this report.
- **The surface.** No dark wet asphalt, no glass, no sun in the lens, no rain, no dust. Every surface returns
  a range with 2 cm of noise, out to 15 m.
- **Warm-up and failures.** The real unit heats itself and gives no cloud until warm; open issues on the
  maker's driver report wrong time stamps and missing clouds.
- **The driver.** The maker's ROS 2 driver is verified on Foxy only; Jazzy on a Raspberry Pi 5 is an open
  request. A community Jazzy node exists. Nothing is tried by us.
- **The computer.** The node takes about 6 ms per cloud on this x86 machine. Not measured on a Pi 5.
- **Turning.** Like the 2D check, the swept space is straight ahead. Nothing here looks where the tail
  swings.

## Before trusting it on the real cart

The research's bench list stands (driver on the Pi at full rate, a plank at seat height approached at
0.85 m/s at noon and at night, a 5 cm lip and a wheel stop on dark wet asphalt, low sun, a cold start, a curb
ramp). Add: check the size of the unit against its drawing before making the bracket, and measure the
range noise, because the 8 cm floor is four times an assumed 2 cm.

## Reproduce

```
python tools/lidar3d_mount.py --out docs/reports/2026-12-04-front-3d-lidar/lidar3d_mount.json
cd tools && python placement_search.py --apply --out ../docs/reports/2026-12-04-front-3d-lidar/placement_search.json
python placement_eval.py --out ../docs/reports/2026-12-04-front-3d-lidar && python power_budget.py --out ../docs/reports/2026-12-04-front-3d-lidar
cd .. && colcon build && source install/setup.bash && (cd cart_perception && python -m pytest -q test)
python tests/furniture_detection_test.py --out docs/reports/2026-12-04-front-3d-lidar/furniture.json
python tests/furniture_detection_test.py --lidar3d false          # the cart of D-015, for comparison
python tests/campus_drop_test.py --ai false --out docs/reports/2026-12-04-front-3d-lidar/drop_test_without_ai.json
```
