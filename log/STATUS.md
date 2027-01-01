# Status

_True on 31 December 2026. This page is short on purpose: what changed and when is in `log/entries/` (up to 30 December in [LOG.md](LOG.md)), and every test is in the
[reports](../docs/reports/README.md). The long version of this page is in git before 27 December._

**No cart is built, nothing is bought, and nothing has been tried on real hardware.** "Working" below means working on a computer, with proof.
The simulator is Unity (D-022). A result marked "Gazebo" comes from the old simulator, kept at the tag `gazebo-final` (D-024), and says
nothing about Unity.

## Per deliverable

| Deliverable | State |
| --- | --- |
| The cart's design | working on paper and in simulation, **not ready to build**: two driven wheels, two casters, two small front wheels, goBILDA 5204 motors, 12 V 15 Ah battery, 20.53 kg on paper, limit 23.0, 3,407 USD of the 3,500 it may cost ([why not ready](../docs/cart-explained.md)). Jih decides; the teams have not reviewed it |
| CAD | working: 545 parts drawn, with files to cut and print and a [shopping list](../docs/parts-list.csv) that a check holds to the drawing and to 3,500 USD; the checks in `tools/check_cart.py` pass (the circuit boards' own check and Unity's were not run on 30 Dec) |
| Params to the simulated cart | working: `cart.json` is written from `params/cart.yaml` and checked. The front wheels are not in Unity's cart yet |
| The simulator in Unity | in progress: the campus, people, traffic and the driving cart run. It has no LiDAR, curb sensor, IMU or GPS, and the link to Python was never connected |
| The campus, one to one | working: round 7 (29 December, outdoors only) redraws streets, driveways, walks and wheelchair ramps; it ran in Unity on 30 December with no new failure and the cart drives the route, but its pictures showed nine faults. Round 8 (30 December) corrects seven of them, first the Student Union's east ramp, which ended in grass; it ran in Unity the same day with no new failure, but the pictures still show a thin green line at the edge of 173rd and 169th Street and kerb stubs beside ramps, both corrected in round 9; round 10 takes away a pale line round the model's own edge and draws the main drive's east ramp round its corner, and ran in Unity on 30 Dec with no new failure; round 11 (31 December) adds the street at the west edge, drops the whole kerb round the corner north of Calumet Hall, leads Gyte's outside stair and ramp down to a basement door, sinks its yard and window wells, and gives the Student Union's north front twelve piers, and ran in Unity on 1 January with no new failure ([what changed, and what to look at on campus](../docs/reports/2026-12-27-what-marks-are-for/), [accuracy](../docs/campus-accuracy.md)) |
| Interiors, render speed | working. The interiors themselves are private (D-027) |
| Driving in Unity | working: route, curbs, ramps, braking and a 20 mm lip pass. **Slow lips and hard tipping fail.** Getting back off the grass passes only with a short motor burst (4.59 N.m, allowed by Jih), not at the 2.29 N.m a motor may give all day ([tests](../docs/unity/python-bridge.md#the-cart-in-play-mode-tests)) |
| Driving by hand | working in code tests with a pretend gamepad: a dead or frozen pad stops the cart; with a dead LiDAR a person may creep it home at 0.2 m/s ([how](../docs/drive-by-hand.md)) |
| Steering round things (`cart_navigation/`) | in progress: the real Nav2 with a made-up cart, lidar and people, not in Unity: 39 of 39 short drives arrive, long routes fail, 12 of 15; since 30 Dec a trip waits for Start ([record](../docs/ideas/2026-12-26-nav2-steering.md)) |
| The Raspberry Pi 5 carrying all of it | estimated on a cloud computer, **not tested on hardware**: 4 GB is probably enough, 8 GB would not help; one command tests the real board ([record](../docs/ideas/2026-12-30-pi5-load.md)) |
| Where the cart is (`cart_navigation/position.py`) | in progress: the 3D lidar on a saved map, with wheels, gyro and GPS, all made up: within 0.5 m in 45 of 47 runs, the whole route 2 of 2, long pieces fail, 18 of 21; 8 of 95 planted faults still fool it ([record](../docs/ideas/2026-12-26-position.md)). Three switches, on since 31 December (Jih), took the trips lost over the position from 26 to 0 of 60 in the exam, together with a slab edge change that is still off, and from 11 to 0 of 24 alone; 6 of 124 planted faults still fool them ([record](../docs/ideas/2026-12-30-position-parked-cars.md)) |
| GPS receiver | in progress: `gps` sends campus metres from a made-up LG290P; no corrections yet, the 1.3 m datum question needs a check on campus; never on hardware ([how](../cart_sensors/docs/gps.md)) |
| Seeing and stopping | in progress: worked in Gazebo; the newer rules only pass code tests. Position of a tracked person is 0.15 m off, the target is 0.10. It stops for nothing 21 to 58 times per 100 m beside people; three rules against it were thrown away ([report](../docs/reports/2026-12-30-false-stops/README.md)). Since 31 Dec nobody can drive it onto something that a lidar has seen, backwards and turning too ([report](../docs/reports/2026-12-31-never-onto-things/README.md)) |
| Sensors | in progress: LiDAR and curb sensor sizes from datasheets; stereo depth and IMU noise not yet ([list](../docs/sensors.md)) |
| Curb sensors | in progress: `tof` sends `/tof/left` and `/tof/right` from pretend sensors; never on hardware, and the chip may be blind in the sun ([how](../cart_sensors/docs/curb-sensors.md)) |
| Sensors behind the cart | in progress: `near` sends `/near/ranges` from two pretend ultrasonic sensors, and the safety monitor stops for them once they are fitted; not bought ([how](../cart_sensors/docs/near-sensors.md)) |
| Tilt sensor | in progress: `imu` sends `/imu` from a pretend BNO085; never on hardware ([how](../cart_sensors/docs/tilt-sensor.md)) |
| Scoring how well it sees | in progress: compares with the truth in Gazebo; no real recordings, nothing to compare against |
| Measuring the route | the sheet and the scripts that turn a walk into exam numbers pass their tests on made-up data; **nobody has walked it yet**, and no GPS receiver was tried ([how](../tools/campus_walk/README.md)) |
| The cart's log | working with made-up messages and on simulated drives; since 30 Dec it also holds what tells why a trip was lost ([how](../docs/cart-log.md)) |
| Learning from every drive (`tools/drive_loop/`) | working on simulated drives: one small log for each, its cause, one page, cases for the simulator. From the cart's own log it named the cause in 21 of 27 new drives; **no real drive yet** ([report](../docs/reports/2026-12-30-drive-loop/README.md)) |
| ROS 2 launch files | working: hand driving and the choice of who drives. Nothing links ROS 2 to Unity |
| Wheels: where they went, and the motors | in progress: `cart_base` sends `/odom` and can drive a pretend motor board; motors off by default; wires that break end the pulses for the brake relay and so close the brakes; before it drives by itself it tests both brakes standing, each by itself; roll watch not connected; never on hardware ([how](../cart_base/README.md)) |
| Route map and rerouting | in progress: 285 nodes, 678 edges, 325.5 m from SULB to Calumet Hall on the map; Andre's code waits in a pull request in `rerouting` |
| The walk map | in progress: made from the campus model, the whole route fits; not measured on site, no drive on it yet ([how](../cart_navigation/README.md)) |
| The route on the real cart | in progress: `route_sender` gives it piece by piece and leaves two stretches to a person; simulation only ([how](../cart_navigation/README.md#the-route)) |
| People on campus | in progress: invented people walked by SUMO; no real count yet ([crowds](../docs/campus-crowds.md)) |
| Failure tests | working, **goal not met**: 15.8 % and 11.2 % of hard tests fail in two simulators, the goal is under 5 % ([report](../docs/reports/2026-12-25-failure-rate/README.md)) |
| The trip exam (`exam/`) | working, **not passed**, simulation only: the real Nav2, position program, route_feed and safety monitor in a simulated campus lose 68 of 100 whole trips (58 to 76), 4 of them dangerous (all shoves, dealt seven times as often as thought); the line is 4 and none. Slab edges cost 23, losing its place 34 ([report](../docs/reports/2026-12-30-trip-exam/README.md)). Version 3 mends a fault in how slabs were drawn; on it, with the old cart, `main` brings 20 of 60 trips home and the position fix with the slab edge fix 34, none dangerous; the edge fix is not ready ([record](../docs/ideas/2026-12-30-both-fixes-together.md)). With the redrawn cart, on 40 other trips: `main` 9, with the position fix 21, and on top of it the guard (143) 20, more distance to parked things (131) 21, slab edges (127) 17; none dangerous. Edges of 30 mm and more end 44 of the 58 lost drives of the last three without 127 ([record](../docs/ideas/2026-12-31-position-fix-on-the-redrawn-cart.md)) |
| The attacker's cases (`exam/attacks/`) | working, simulation only: 29 cases with the cart's real programs and 10 close-up ones. Worst: lifted while its wheels turn and GPS is away, it drives on lost (9 of 9); a 3D lidar that repeats itself drives into somebody lying there (6 of 6). Crowds, puddles and leaves stop it. Nothing is fixed ([cases](../exam/attacks/README.md)) |
| Ask the cart why it stopped | working on a pretend cart ([result](../docs/ideas/2026-12-25-ros-mcp.md)) |
| Overview docs, agent skills, code checks, CI | working. GitHub does not protect `main` yet |
| What the real cart still lacks | working: every reading with nobody to send it, on one page ([list](../docs/readings-the-cart-needs.md)) |
| Computer setup | in progress: Linux checked, Mac partly, Windows not |
| Team goals, decision logger | in progress: goals are GitHub issues; the logger reads the chat daily, and its first approved decision reached this log on 24 December |

## Missing

- **The cart does not know where it is.** The program for it is in `cart_navigation/`, simulation only: the programs that send it wheels, tilt and GPS have met pretend parts only, there is no saved map from a real drive, and the program that sends the route is off by default.
- **Nothing connects the software to a motor.** `cart_base/` has a program for it since 30 Dec, off by default, and has only met a pretend motor controller.
- **The stop circuit** is a [draft on paper](../docs/reports/2026-12-24-whole-cart-check/details/wiring.md).
- **A camera that names what it sees**, and depth from its two lenses.

## Known problems

- Two brakes hold a loaded cart on a 1:12 ramp 2.0 times over, just our aim, with 44 g to spare. Badly placed cargo tips it at 1.62 times the brakes' most
  (aim 1.5), but only with the foam block in the front of the box: 1.19 without it (sums, not tests).
- The remote stop is a drawing (30 Dec, Electrical; about 46 USD and its circuit board): until it is built and tried, losing the gamepad while the cart drives itself does not stop it. So it does not drive itself before that; by hand it may, on three conditions (D-036).
- **A hard push by a person tips the cart:** a steady 60 to 85 N sideways at the box's rim on paper, whatever the drawing does inside our limits. Bumps, gusts and nudges did not, in 1,500 simulated trips ([study](../docs/reports/2026-12-30-cad-buy-once/tipping_and_edges.md)).
- **Slab edges over 20 mm stop it, over 15 mm from a stand** (simulation, same study); bigger casters would not help. Nobody has measured the edges on the route.
- One caster meeting a lip alone can stop a slow cart: 20 mm needs 0.5 m/s (Gazebo; Unity disagrees when slow).
- Until the 3D LiDAR is bought and checked, the cart would drive under a bench seat. No sensor looks behind the cart until the two ultrasonic ones are on it: it backs into whoever steps in there.
- The full list is in [state.yaml](state.yaml).

## Blocked, and by whom

[BLOCKERS.md](BLOCKERS.md) has every open point. The ones that hold up the most:

1. **Walk the route with a ruler** (Jih, Justin, Andre; issue #14).
2. **Ask Purdue for permission** (Jih with Dr. Ni). It takes at least 30 days.
3. **Test one motor's shaft and one brake** before any plate is cut (Ian, Hunter, Adrian; issue #3).
4. **Hand the [shopping list](../docs/parts-list.csv) to the school** (Jih), from 10 January.
5. **Which Unity licence we may use** (Jih asks Dr. Ni; issue #45).

## Next up

- LiDARs and curb sensors in Unity, then the curb, furniture and people tests there.
- The Python link: `docs/unity/README.md`, step 8, on a machine with Unity.
- One real drive recorded with the L2 and a GPS receiver, to test the position on.
- Branch protection on `main`, and the `#goals` webhook (Jih; [how](../docs/wiki/How-We-Work.md)).
