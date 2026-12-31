# What comes next: from simulation to a cart that drives the route

Written 2026-12-02. **The live copy is the GitHub issue [pnw-delivery-robot/campus-delivery-robot#18](https://github.com/pnw-delivery-robot/campus-delivery-robot/issues/18)**: tick boxes there.
This file is the same list for people reading the repo; it is refreshed when a gate changes.

The cart itself: [the cart, explained](cart-explained.md). What each test must show: [how we test](how-we-test.md).

## The gaps that matter most

1. **The real cart does not know where it is.** A position program and Nav2's settings are in [`cart_navigation/`](../cart_navigation/README.md)
   since 27 December, tried only in a light simulator of their own. The programs that feed them are written since
   30 December, for wheels, motion sensor, GPS and curb sensors, and have met pretend parts only. The 3D LiDAR's driver is not chosen. There is no saved map from a real drive. [What each program waits for](readings-the-cart-needs.md) is listed. In Unity and Gazebo the cart was told its true position.
2. **Nothing has turned a real motor, and the route is sent in simulation only.** `route_sender` gives the cart its route in pieces, off by default. The motor program drives a pretend
   controller only. That stays simulated until a motor controller and one motor are on a bench.
3. **No stop circuit on a bench.** The wiring is a draft, checked on paper with one part broken at a time. Nothing may drive near people
   before it exists.
4. **The flat LiDAR sees one slice of the world, 0.30 m up.** It misses a bench approached between its legs, a scooter's deck and a wheel
   stop. The 3D LiDAR closed this in Gazebo; it is approved (D-017), not bought.
5. **Two numbers nobody has measured:** the lips on the route, and how long GPS drops out
   ([how to](how-we-test.md#these-need-a-measurement-not-a-test)).

## What can go on at the same time

- **Now:** the electrical schematics and stop circuit, one motor on a bench, the LiDARs in Unity, rerouting on the campus map, walking the route with a ruler.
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
  [position](ideas/2026-12-26-position.md)). The whole route arrived 2 of 2 times; long pieces 18 of 21, under the 90 % pass line. With
  everything that can go wrong, the trip exam lost 68 of 100 trips ([report](reports/2026-12-30-trip-exam/README.md)). Not in Unity,
  which has no IMU, GPS or ROS 2 link yet

### Gate 1: every part chosen — end of December
- [x] Steering decision (#12): two driven wheels and casters, D-013
- [ ] Battery product named (#13): 12 V 15 Ah, Bioenno BLF-1215A (D-034); Jih to decide, Electrical reviews
- [ ] Wheel, hub, caster and bearing (#6, firmware#1): first picks drawn, Jih to decide, Mechanical and Mechatronics review; the motor is the goBILDA 5204 (D-030)
- [ ] Frame and mounts reviewed by working in the CAD file (D-031)
- [ ] What must be tested before the big orders: motor shaft and brake ([why](cart-explained.md#not-ready-to-build-what-is-left))
- [x] [The new parts list](parts-list.csv) fits $3,500: $3,407 (31 December)
- [ ] The teams have reviewed it and Jih has said yes
- [ ] Route surveyed on foot (#14): not walked yet; field guide in `docs/survey/`

### Gate 2: parts ordered and working on a bench — January
- [ ] The new parts list ordered through the school
- [ ] One motor turning from the RoboClaw over USB from a laptop; the cable-pull stop test done
- [ ] Battery, fuse, converters and E-stop working on a bench
- [ ] On blocks, wheels in the air: the gamepad's radio is taken away with the stick held, and the real wheels stop. Nobody drives on the ground before that
- [ ] Radio stop built, tested and in the stop loop: the cart does not drive itself before that ([D-036](../log/DECISIONS.md)). By hand it may, on [three conditions](drive-by-hand.md#before-the-remote-stop-is-there)
- [ ] Raspberry Pi 5 running ROS 2 Jazzy with the LiDAR. If a Jetson is there: the two talk over USB, a link that has to be built first
- [ ] VL53L1X two-zone test done on the Pi's I2C pins
- [ ] 3D LiDAR: driver running on the Pi under Jazzy; a plank at seat height stopped for in sun and at night
- [ ] GPS fix with corrections logged along the route

### Gate 3: it rolls — February
- [ ] Frame built, two driven wheels and two casters on
- [ ] Drives by gamepad on flat ground (`control.launch.py`); E-stop cuts motor power; the seven hardware checks of `docs/drive-by-hand.md`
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
- Lips on the real route are unmeasured; in simulation an edge over 20 mm stops the cart, over 15 mm from a stand (#14).
- The motor shaft may bend in a hard sideways skid, and nobody has measured the spring brake ([what is left](cart-explained.md#not-ready-to-build-what-is-left)).
- Two sensors that look behind the cart are drawn; no program uses them yet. An open frame keeps no rain off the electronics.
- goBILDA publishes no continuous rating for the motor: one motor on a bench for 10 minutes, current and temperature.
- Whether a real Raspberry Pi 5 carries Nav2, position and routing together. On a slowed cloud computer: probably ([record](ideas/2026-12-30-pi5-load.md)).
- GPS beside the buildings: both doors are next to walls.
- Curb sensing by two-zone VL53L1X and braking at the params' limit exist only in simulation.
- Without a shell the electronics are in the weather.
- The ceiling is $3,500 in all since 29 Dec 2026; [the parts list](parts-list.csv) adds up to $3,407: a quarter of it from shop pages stored before 30 Dec, $23 a guess.
- No Jetson is in hand and no camera is bought: nothing names what is in the way. The cart stops for it all the same.
