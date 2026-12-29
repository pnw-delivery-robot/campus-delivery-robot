# What comes next: from simulation to a cart that drives the route

Written 2026-12-02. **The live copy is the GitHub issue [pnw-delivery-robot/campus-delivery-robot#18](https://github.com/pnw-delivery-robot/campus-delivery-robot/issues/18)**: tick boxes there.
This file is the same list for people reading the repo; it is refreshed when a gate changes.

The cart itself: [the cart, explained](cart-explained.md). What each test must show: [how we test](how-we-test.md).

## The gaps that matter most

1. **The real cart does not know where it is.** A position program and Nav2's settings are in [`cart_navigation/`](../cart_navigation/README.md)
   since 27 December, tried only in a light simulator of their own. On the cart nothing feeds them: no wheels, motion sensor or GPS, and no
   saved map from a real drive. In Unity and Gazebo the cart was told its true position.
2. **Nothing connects the software to a motor.** That stays simulated until a motor controller and one motor are on a bench.
3. **No stop circuit on a bench.** The wiring is a draft, checked on paper with one part broken at a time. Nothing may drive near people
   before it exists.
4. **The flat LiDAR sees one slice of the world, 0.30 m up.** It misses a bench approached between its legs, a scooter's deck and a wheel
   stop. The 3D LiDAR closed this in Gazebo; it is approved (D-017), not bought.
5. **Two numbers nobody has measured:** the lips on the route, and how long GPS drops out
   ([how to](how-we-test.md#these-need-a-measurement-not-a-test)).

## What can go on at the same time

- **Now:** the electrical schematics and stop circuit, one motor on a bench, the LiDARs in Unity, sending wheels, motion sensor and GPS to
  the position program, rerouting on the campus map, walking the route with a ruler.
- **When parts arrive:** bench tests, then the rolling frame, then the sensors, then position and navigation on real data.
- **Ask Purdue for permission early.** It takes at least 30 days ([what they want to know](reports/2026-12-24-whole-cart-check/details/approval.md)).

## Each team's list

| Team | Their list |
| --- | --- |
| Mechanical | [pnw-delivery-robot/campus-delivery-robot#19](https://github.com/pnw-delivery-robot/campus-delivery-robot/issues/19) |
| Mechatronics | [pnw-delivery-robot/firmware#1](https://github.com/pnw-delivery-robot/firmware/issues/1) |
| Electrical | [pnw-delivery-robot/firmware#2](https://github.com/pnw-delivery-robot/firmware/issues/2) |
| Perception | [pnw-delivery-robot/perception#1](https://github.com/pnw-delivery-robot/perception/issues/1) |
| Routing | [pnw-delivery-robot/rerouting#1](https://github.com/pnw-delivery-robot/rerouting/issues/1) |
| Comms | [pnw-delivery-robot/campus-delivery-robot#20](https://github.com/pnw-delivery-robot/campus-delivery-robot/issues/20) |

## Gates (proposed months; change them here when they move)

### Gate 0: it works in simulation — done in Gazebo, December; now in Unity (D-022)
> The ticked lines below are Gazebo results, finalized at the tag `gazebo-final`. Since 10 Dec 2026 the simulator
> is Unity 6 with ML-Agents (D-022). Driving the empty route, curbs, ramps, braking and grass work there too; seeing and stopping do not
> exist there yet.

- [x] Cart and sensors in Gazebo with ROS 2 (rebuilt for the two-wheel cart on 2026-12-02)
- [x] Campus world with roads, curbs, ramps, trees and people
- [x] Perception MVP drives SULB to Calumet Hall without hitting anyone and stops before curbs
- [x] Manual driving by gamepad or keyboard over autonomy (simulation; faked gamepad)
- [x] PRs #15, #17, #21 and #22 merged (on Jih's instruction; no teammate has reviewed them)
- [x] Two computers decided, battery maths done, parts placed, campus furniture and night tried in simulation (D-015)
- [x] Something that sees a bench seat found and proven in simulation: a forward 3D LiDAR (D-016)
- [x] Jih: yes to buying it (plan v4, D-017); two casters stay until the lips are measured (issue #25)
- [x] The campus built inside Unity at 1:1 through the Unity CLI (D-019, D-020, `docs/reports/2026-12-10-unity-first-run/`)
- [x] In Unity: Play mode, and the drive, curb, braking, grass and route tests (18 Dec; two of the cart's tests, slow lips and hard tipping, still fail)
- [ ] In Unity: the Python ML-Agents link, then the LiDARs, then the furniture tests
- [ ] Position and Nav2 steering in simulation: they run in a light simulator of their own ([steering](ideas/2026-12-26-nav2-steering.md),
  [position](ideas/2026-12-26-position.md)). The whole route arrived 2 of 2 times; long pieces 18 of 21, under the 90 % pass line. Not in Unity,
  which has no IMU, GPS or ROS 2 link yet

### Gate 1: every part chosen — end of December
> **The cart is being redesigned** (29 December: parts, drawing and wiring) to fit a budget of $3,500. The parts named here are from before that.
> Order nothing until it is done. Jih decides on every part; the teams read and review.

- [x] Steering decision (#12): two driven wheels and casters, D-013
- [ ] Battery product named (#13): proposed 12 V 20 Ah LiFePO4 with a 30 A BMS (D-015); Jih to decide, Electrical reviews
- [ ] Wheel, hub, caster and bearing (#6, firmware#1): first picks drawn, Jih to decide, Mechanical and Mechatronics review; the motor is the goBILDA 5204 (D-030)
- [ ] Frame and mounts reviewed by working in the CAD file (D-031)
- [ ] What must be tested before the big orders: motor shaft and brake ([why](cart-explained.md#not-ready-to-build-what-is-left))
- [ ] The new parts list fits $3,500, the teams have reviewed it and Jih has said yes
- [ ] Route surveyed on foot (#14): not walked yet; field guide in `docs/survey/`

### Gate 2: parts ordered and working on a bench — January
- [ ] The new parts list ordered through the school
- [ ] One motor turning from the RoboClaw over USB from a laptop; the cable-pull stop test done
- [ ] Battery, fuse, converters and E-stop working on a bench
- [ ] Raspberry Pi 5 running ROS 2 Jazzy with the LiDAR. If a Jetson is there: it runs the camera, and the two talk over Ethernet
- [ ] VL53L1X two-zone test done on the Pi's I2C pins
- [ ] 3D LiDAR: driver running on the Pi under Jazzy; a plank at seat height stopped for in sun and at night
- [ ] GPS fix with corrections logged along the route

### Gate 3: it rolls — February
- [ ] Frame built, two driven wheels and two casters on
- [ ] Drives by gamepad on flat ground (`control.launch.py`); E-stop cuts motor power; the six hardware checks of `docs/drive-by-hand.md`
- [ ] Real speed, braking and turning measured and written into `params/cart.yaml`

### Gate 4: it sees — March
- [ ] Sensors mounted; real poses in `params/cart.yaml`
- [ ] Route recorded by joystick; map built; localisation holds over the route
- [ ] Curbs and people detected on the real route, supervised

### Gate 5: it drives the route — April
- [ ] SULB to Calumet Hall autonomously, with a person walking beside it and a hand on the stop
- [ ] Rerouting takes the second path when an edge is made slow
- [ ] Ten runs in a row without a touch

### Gate 6: it is proven — May
- [ ] The proposal's perception numbers on real data, with baselines
- [ ] Rerouting results for senior design
- [ ] Demo, reports, papers

## For the team lead, every week
- [ ] Which gate are we at, and which box moved since last week?
- [ ] Who is blocked, and by whom? (each team list ends with "you block / you are blocked by")
- [ ] Any decision waiting on a person? (`log/BLOCKERS.md`, issues labelled `needs-human`)
- [ ] One update to the advisors from the `status` skill

## Open risks
- Lips on the real route are unmeasured; in simulation a 30 mm lip met slowly stops the cart (#14).
- The motor shaft may bend in a hard sideways skid, and the spring brake's length is assumed ([what is left](cart-explained.md#not-ready-to-build-what-is-left)).
- Nothing looks behind the cart; an open frame keeps no rain off the electronics.
- goBILDA publishes no continuous rating for the motor: one motor on a bench for 10 minutes, current and temperature.
- Whether a Raspberry Pi 5 carries Nav2, position and routing together is not measured.
- GPS beside the buildings: both doors are next to walls.
- Curb sensing by two-zone VL53L1X and braking at the params' limit exist only in simulation.
- The budget is [$3,500 in all](budget-plan-2026-12.md). The last order list came to $3,576.05 and the cart as drawn on 24 December to about $4,010, so
  neither fits; the redesign has to.
- No Jetson is in hand. Without one, nothing names what the camera sees.
