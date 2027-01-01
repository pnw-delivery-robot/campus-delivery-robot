# How the robot works, and what is proven

**As of 30 December 2026, nothing on this page has been done by a real cart.** No cart is built and no part of it is ordered.
What exists is a design, a model of the campus, simulators, and software that has only met pretend sensors.

The cart is two driven wheels, two casters, an open frame and a cargo box. [The cart, explained](cart-explained.md) shows the
newest drawing, redrawn on 30 and 31 December to cost $3,380 of the $3,500 we may spend. It is not ready to build.

This page is the overview in plain words. Each part links to the page that has the details.

## How sure are we?

Every claim in this repo should fit one of these levels. A higher level is never assumed from a lower one. How a claim moves up a level:
[how we test](how-we-test.md).

| Level | Means | Example |
| --- | --- | --- |
| **Idea** | Written down, not checked | One drive with the real lidar gives the map the cart finds its place on |
| **Calculated** | Sums, drawings or tests of the code alone | The battery lasts about 1.8 hours |
| **Simulated** | A simulated cart did it | The cart drives the whole route in Unity |
| **Bench** | A real part did it on a table | Nothing yet |
| **Real** | The real cart did it on campus | Nothing yet |

## One delivery, step by step

| Step | How it is meant to work | Level today | Details |
| --- | --- | --- | --- |
| 1. Load it | Someone puts up to 5 kg in the box on top. There is no lid or lock | Calculated | [the cart, explained](cart-explained.md) |
| 2. Pick a route | A map of the campus walks gives the way from the Student Union to Calumet Hall, 325.5 m on the map (not measured on foot), with no street to cross. Later, Andre's rerouting picks another way when one is slow, from the average time each stretch took before | Map and its connection to the planner checked. **No program sends the route to the real cart yet.** Rerouting on the cart: idea | [routing](wiki/Routing-Interface.md) |
| 3. Know where it is | What the 3D lidar sees is laid onto a saved map; GPS with corrections, wheel turns and a motion sensor help | Simulated, with everything made up: within half a metre in 45 of 47 runs. **On the real cart this is the biggest missing piece.** Older simulated drives were told their true position | [where the cart is](../cart_navigation/README.md#where-the-cart-is), [the gaps](roadmap.md#the-gaps-that-matter-most) |
| 4. Follow the path | ROS 2's navigation package, Nav2, steers along the route and round what stands on it. With no way round, the cart calls a person | Simulated, with a made-up cart and lidar and a position that is nearly right. In Unity a simple path follower does it | [steering](../cart_navigation/README.md), [Unity cart tests](unity/python-bridge.md#the-cart-in-play-mode-tests) |
| 5. See what is ahead | A flat LiDAR looks 0.30 m above the ground, a 3D LiDAR looks for benches, two small sensors look for curbs. A camera may come later: the first cart has none | Simulated in the old simulator, Gazebo. Not in Unity | [perception](../cart_perception/README.md) |
| 6. Stop in time | The safety monitor sits between every command and the motors. It slows the cart, or stops it for obstacles and curbs, and nobody can drive it onto something that it has seen | Simulated in Gazebo; its code tests pass. The newer rules, such as stopping when a sensor goes silent, have only run on a computer | [the rules](cart-explained.md#how-it-sees-and-decides-to-stop) |
| 7. Turn the wheels | A Raspberry Pi tells the motor controller how fast each of the two wheels should turn | Calculated: our program `wheels` drives a pretend motor controller and reports how far the wheels went. It obeys no driving command unless a person starts it that way. On a bench without the stop circuit the motors are live even so | [the software](cart-explained.md#the-software-on-the-cart) |
| 8. Hand it over | Someone takes the delivery out at Calumet Hall's glass entrance (D-025) | Idea | |

One person walks with the cart the whole time, behind on the left with a hand near the stop, never ahead of the wheels. Everyone else keeps 1.5 m away.

## Who is in charge of the wheels

```
gamepad ──┐
keyboard ─┼─► the highest one wins ─► safety monitor ─► motor controller ─► two wheels
autonomy ─┘                              ▲
                          LiDAR, 3D LiDAR, curb sensors

stop button ─► cuts the motors' power, no software involved
```

The gamepad beats the keyboard, and the keyboard beats the cart driving itself. All three go through the safety monitor, so a
person driving is stopped for a curb too. When that person lets go, the cart stays stopped until someone tells it to drive itself again
([driving by hand](drive-by-hand.md)). A log on the cart is meant to show why it stopped ([the cart's log](cart-log.md)). No real gamepad
has been tried.

## Which computer does what

Two computers, joined by one USB cable (D-015, D-033; that link has not been tried, and since 30 December the cart's programs talk only inside the Pi, so it has to be built first). One rule decides what runs where: **the cart must drive, steer and stop with
the Jetson switched off, or not there at all.** We have no Jetson yet and hope to borrow one.

| | Raspberry Pi 5 (4 GB): the robot computer | Jetson Orin Nano: the AI computer |
| --- | --- | --- |
| Runs | everything needed to pick a route, drive and stop: motor driver, safety monitor, LiDAR and curb sensors, position, steering, routing, the gamepad, the log | the AI only: later, helping a stuck cart, and naming what a camera sees once there is one |
| Plugged into it | flat LiDAR and GPS (USB); motor controller (serial pins through an isolator, USB only on the bench); gamepad (Bluetooth, or a cable); motion sensor and curb sensors (I2C; for the motion sensor we recommend [one serial wire](../cart_sensors/docs/tilt-sensor.md) instead); 3D LiDAR (the Pi's own Ethernet socket) | nothing in the first build; a camera later (USB 3) |
| If it dies | the cart stops | the cart drives on, and can still change its route. A stuck cart gets no advice, so it calls the person |

Why split: only the Jetson can run a neural network at camera speed, and work on models means new versions and things that break. None of
that should be able to stop the wheels or the safety stop. Leo Rover is built the same way, and TurtleBot 4 and JPL's Open Source Rover
also drive from a Raspberry Pi ([sources](reports/2026-12-02-bare-bones-design/README.md#sources)).

- **Rerouting is not AI.** Andre's method averages how long each stretch of walk took before, per 15 minutes of the day, and compares
  routes with that.
- **The AI is for a stuck cart.** It chooses between waiting, going round, taking another route or calling the person. It never reverses
  the cart: the two sensors that look behind it are drawn and programmed, not bought. Whatever it picks goes through the safety monitor. It is being tested in simulation only,
  and nothing in this repo does it yet.
- **Not measured on a real Pi 5: whether it is fast enough** for everything together. On a cloud computer slowed to its likely speed, a recorded trip played back kept every limit and used 1.6 GB, so 4 GB is
  probably enough. The real sensors' drivers were not in it, and the slowdown may be too kind. At the slow end of the estimate the stops were still in time, but the processor was over our limit ([record](ideas/2026-12-30-pi5-load.md)). The old way out was to move Nav2's
  planner to the Jetson. That no longer works, because the cart must run without one. No other way out is chosen, so the test runs the day the board arrives.
  TurtleBot 4's manual says that Nav2 runs much better on a bigger computer.

## What happens when something fails

| If this fails | What should happen | True today? |
| --- | --- | --- |
| The AI computer | The cart keeps driving on its LiDAR and curb sensors, and can still change its route | Driving: simulated in Gazebo. Changing the route: idea |
| A sensor or the commands go silent | The cart stops. If it is a LiDAR, a person can creep the cart home with a button held. **Two exceptions today:** a silent GPS, because the LiDAR and wheels carry on; and wheel readings that never came at all, until that check (`require_odom`) is switched on | In code, yes: tests pass, and it did so in ROS 2 on a computer. No real sensor yet |
| The Raspberry Pi or its cable | The motor controller stops by itself | **Only with a pretend controller.** Our program sets the controller's timeout and checks it. It also holds the brakes open with a pulse 40 times a second, so a program that hangs lets them close ([cart_base](../cart_base/README.md)) |
| Someone presses the stop button on a ramp | The cart stops and stays put | **On paper.** A spring brake on each drive wheel holds it twice over by our sums, just what we want and about 1 % to spare. None is bought ([how it stops](cart-explained.md#how-it-stops)) |
| The battery is empty, a wire comes off, or a motor runs away | The motors lose power and the brakes clamp | **On paper, and in code with a pretend cart.** A broken wire to the motor controller, or of one wheel sensor at driving speed, closes the brakes: the cart moves 0.4 m at most and turns up to 30 degrees. **A wheel sensor that loses part of its counts is worse:** with a third missing the cart went up to 5 m, and a fifth or less is not noticed. A runaway motor that is noticed in time still moves the cart 0.3 to 0.5 m on the flat and up to 0.7 m down a steep ramp; 6 of 60 shorted motors were noticed late, and the worst wheel rolled 3 m first (simulated). Everyone keeps 1.5 m away, which does not cover that worst case |
| Another program starts, crashes, or a laptop looks in over weak Wi-Fi | Nothing: the safety monitor goes on sending | Fixed on 30 December, simulated: before, it could fall silent for up to 2 s, or for as long as the laptop's radio was jammed. The cart's programs talk only inside the Pi now, so a laptop looks in through `ssh` ([why](../cart_perception/README.md)) |
| One brake does not hold | Before the cart drives itself it tests each brake standing, about 15 s, and refuses Start when one doesn't hold ([how](../cart_base/README.md#the-brake-test-before-a-trip)). A bad brake is remembered when its program starts again. On the way nobody notices. Whoever drives by hand has to start the test, or check both brakes, by hand | Tried on a pretend cart only: it can't yet say how strong the real brake is. One brake alone does not hold the loaded cart on a steep ramp: with one dead, nobody drives |
| The gamepad dies or goes out of range | The cart stops, and does not start again by itself | While a person drives: in code, yes, with a pretend gamepad. **While it drives itself: no**, not until the remote stop is built, and that is a drawing. So it does not drive itself before that ([D-036](../log/DECISIONS.md)) |
| GPS near a building or under a roof | The 3D LiDAR on the saved map and the wheels carry it on. When it is not sure where it is, it stands still, and calls a person after 90 s | Only [simulated](ideas/2026-12-26-position.md). A wrong GPS or a shove can still fool it: 6 of 124 planted faults did. In the trip exam it lost 34 of 100 trips here. Three rules, on since 31 December, took that from 26 to 0 of 60 trips, driven together with a slab edge change that is still off ([record](ideas/2026-12-30-position-parked-cars.md)) |

The full list of what can break, part by part (an *FMEA*), is from 24 December and several rows are already out of date:
[failure list](reports/2026-12-24-whole-cart-check/details/failures.md), [wiring faults](reports/2026-12-24-whole-cart-check/details/wiring.md).

## What the numbers say

All simulated or calculated. The first row and the 32 of 100 come from [the failure tests](reports/2026-12-25-failure-rate/README.md), with the cart of 25 December, and the 32 on
a route 50 m longer than the map says. They use two other simulators, MuJoCo and our own top view, not Unity. The trip exam has a third one of its own, round the real programs, and
also drove the cart from before the redrawing. The class change row comes from SUMO.

| Question | Answer | Good enough? |
| --- | --- | --- |
| How often does a hard 12 m test go wrong? | 15.8 % in one simulator, 11.2 % in the other | **No**, the goal is under 5 % in both |
| How often does it not finish the whole route without help? | With the cart's real software: 68 of 100 trips, 4 of them dangerous, all after shoves that the exam deals out more often than life ([trip exam](reports/2026-12-30-trip-exam/README.md)). About 32 of 100 in the older simulators, with steering that exists only there | **No**, the goal is under 5 |
| Does it stay on the path in Unity? | Yes: the whole route with nobody around, never on the lawn | Yes, for an empty campus |
| Does it get through a class change? | Yes, on 60 of 60 trips in SUMO, among invented people. No sensor was simulated ([campus crowds](campus-crowds.md)) | Unknown until real people are counted |
| Does it stop at curbs in Unity? | Yes: it stopped at all 4 curbs and climbed both ramps | Yes, in that test. The curb itself stops it there, not a sensor |
| Does it get over lips? | Up to 20 mm when rolling and 15 mm from a stand, for the cart drawn on 30 December ([study](reports/2026-12-30-cad-buy-once/tipping_and_edges.md)) | Unknown until the route is measured |
| Can it tip over? | Yes: a steady push of 6 to 9 kg at the side of the box does it, and so does driving off a curb at an angle (same study) | **No.** Nobody leans on it, and it keeps half a metre from every drop |
| Where is a tracked person, compared with the truth? | 0.15 m off in Gazebo | **No**, the target is 0.10 m |
| How long does the battery last? | About 1.8 hours of driving on the flat, 1.4 up a steep ramp | Yes, on paper |

Two real measurements matter more than any new simulation: the height of the lips on the route, and how long GPS drops out.
[How we test](how-we-test.md#these-need-a-measurement-not-a-test) says how to take them.

## What exists of each part

"In Unity" is the simulator we use now, and "in Gazebo" is the one it replaced on 10 December. **On a real cart, every row is: nothing.**

| Part | In Unity | In Gazebo (history) | Still missing | Whose |
| --- | --- | --- | --- | --- |
| Frame and wheels | drives the route, curbs, ramps, braking and grass; slow lips and hard tipping fail their tests | drove, climbed 30 mm lips and 1:12 ramps | bench tests of motor shaft, brake and front wheels | Mechanical, Mechatronics |
| Power and stop circuit | not modelled | not modelled | Electrical's review of the [draft wiring](reports/2026-12-24-whole-cart-check/details/wiring.md) and of the three circuit boards, a bench test, the remote stop | Electrical |
| Motor control | two wheel speeds, motors with real limits | a plugin stood in for it | the motor controller on a bench; the watch for a rolling cart, not connected yet; the brake test before a trip, never on a real brake | Mechatronics |
| Sensors | a camera only | LiDARs, curb sensors, camera, motion sensor, perfect GPS | our programs for the wheels, motion sensor, GPS and curb sensors have met pretend parts only; the two LiDARs' drivers are not installed ([every reading](readings-the-cart-needs.md)); each sensor's measured place | Perception, Mechatronics |
| Seeing and stopping | none | obstacles, curbs, the safety monitor | a camera detector, depth | Perception |
| **Knowing where it is** | **told its true position** | **told its true position** | the program exists and ran in [a light simulator of its own](../cart_navigation/README.md#where-the-cart-is). Missing: real parts feeding it, and a saved map from a real drive | Perception, Routing |
| **Steering along the route** | a simple path follower | a simple path follower | Nav2 ran in the same light simulator; long pieces of the route miss their pass line. A walk map is made from the campus model and the whole route fits on it; the last 26 m are a guess. Missing: a drive on that map, a try in Unity, a timing on a real Pi | Perception, Routing |
| Routing | the map's route, 325.5 m | the map, its link to the planner, and `route_sender`, which gives the cart its route in pieces and leaves two stretches to a person (off by default) | Jih's choice of those stretches; rerouting on the cart, a second route | Routing |
| Running it | build, report and pictures from a command line | headless runs | start on boot, network, LTE | Comms, Perception |
| Scoring | pass lines for the cart, none for seeing | scored against the truth | scoring from recorded real drives | Perception |

## Where to read more

| You want to know | Read |
| --- | --- |
| Why we are doing this | [GOAL.md](GOAL.md) |
| What was tried and what came of it | [ideas](ideas/README.md) |
| The cart, part by part, and why it is not ready | [cart-explained.md](cart-explained.md) |
| Which tests count, and which become real tests | [how-we-test.md](how-we-test.md) |
| The drawing as code | [the CAD](../cad/README.md) |
| Which readings the programs wait for, and who sends them on the real cart | [readings-the-cart-needs.md](readings-the-cart-needs.md) |
| The simulated campus, and how to run it | [Unity](unity/README.md), [how accurate it is](campus-accuracy.md) |
| The made-up people on campus | [campus-crowds.md](campus-crowds.md) |
| How the cart sees and stops | [cart_perception](../cart_perception/README.md) |
| How it steers round things and knows where it is | [cart_navigation](../cart_navigation/README.md) |
| What comes next | [roadmap.md](roadmap.md) |
| What waits for a person | [BLOCKERS.md](../log/BLOCKERS.md) |
| What was decided and why | [DECISIONS.md](../log/DECISIONS.md) |
| What happened, day by day | the files in `log/entries/`, and [LOG.md](../log/LOG.md) up to 30 December |

The team's other parts live in their own repos: [rerouting](https://github.com/pnw-delivery-robot/rerouting),
[perception](https://github.com/pnw-delivery-robot/perception), [firmware](https://github.com/pnw-delivery-robot/firmware) and
[what the motors must deliver](https://github.com/pnw-delivery-robot/modeling-for-drivetrain).
