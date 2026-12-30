# How the robot works, and what is proven

**As of 25 December 2026, nothing on this page has been done by a real cart.** No cart is built and no part of it is ordered.
What exists is a design, a model of the campus, simulators, and software that has only met pretend sensors.

The cart is two driven wheels, two casters, an open frame and a cargo box. [The current design](current-design.md) shows the newest
drawing. It is not ready to build.

This page is the overview in plain words. Each part links to the page that has the details.

## How sure are we?

Every claim in this repo should fit one of these levels. A higher level is never assumed from a lower one.

| Level | Means | Example |
| --- | --- | --- |
| **Idea** | Written down, not checked | One drive with the real lidar gives the map the cart finds its place on |
| **Calculated** | Sums, drawings or tests of the code alone | The battery lasts about 2.4 hours |
| **Simulated** | A simulated cart did it | The cart drives the whole route in Unity |
| **Bench** | A real part did it on a table | Nothing yet |
| **Real** | The real cart did it on campus | Nothing yet |

## One delivery, step by step

| Step | How it is meant to work | Level today | Details |
| --- | --- | --- | --- |
| 1. Load it | Someone puts up to 5 kg in the box on top. There is no lid or lock | Calculated | [current design](current-design.md) |
| 2. Pick a route | A map of the campus walks gives the way from the Student Union to Calumet Hall, 325.5 m on the map (not measured on foot), with no street to cross. Later, Andre's rerouting picks another way when one is slow, from the average time each stretch took before | Map and its connection to the planner checked; rerouting on the cart: idea | [routing](wiki/Routing-Interface.md) |
| 3. Know where it is | What the 3D lidar sees is laid onto a saved map; GPS with corrections, wheel turns and a motion sensor help | Simulated, with everything made up: within half a metre in 45 of 47 runs. **On the real cart this is the biggest missing piece.** Older simulated drives were told their true position | [architecture](architecture.md#the-gaps-that-matter-most) |
| 4. Follow the path | ROS 2's navigation package, Nav2, steers along the route and round what stands on it. With no way round, the cart calls a person | Simulated, with a made-up cart and lidar and a position that is nearly right. In Unity a simple path follower does it | [steering](../cart_navigation/README.md), [Unity cart tests](unity/python-bridge.md#the-cart-in-play-mode-tests) |
| 5. See what is ahead | A flat LiDAR looks 0.30 m above the ground, a 3D LiDAR looks for benches, two small sensors look for curbs, and a camera names what it sees | Simulated in the old simulator, Gazebo. Not in Unity. The camera part has never run | [perception](../cart_perception/README.md) |
| 6. Stop in time | The safety monitor sits between every command and the motors. It slows the cart, or stops it for obstacles and curbs | Simulated in Gazebo; its code tests pass. The newer rules, such as stopping when a sensor goes silent, have only run on a computer | [the rules](current-design.md#how-it-sees-and-stops) |
| 7. Turn the wheels | A Raspberry Pi tells the motor controller how fast each of the two wheels should turn | Idea. The driver has not been tried | [design, software](design-v2.md#software) |
| 8. Hand it over | Someone takes the delivery out at Calumet Hall's glass entrance (D-025) | Idea | |

A person walks beside the cart the whole time, with a hand near the stop.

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

There are two computers, and one rule decides what runs where: **the cart must drive, steer and stop with the AI computer switched
off.** The Raspberry Pi 5 picks the route, drives, listens to the gamepad and keeps the cart safe. The Jetson runs only the AI: naming
what the camera sees and, later, helping a stuck cart choose between waiting, going round, taking another route or calling the
person (D-033). That helper is being tested in simulation only, and nothing in this repo does it yet.

## What happens when something fails

| If this fails | What should happen | True today? |
| --- | --- | --- |
| The AI computer | The cart keeps driving on its LiDAR and curb sensors, and can still change its route | Driving: simulated in Gazebo. Changing the route: idea |
| A sensor or the commands go silent | The cart stops. If it is a LiDAR, a person can creep the cart home with a button held | In code, yes: tests pass, and it did so in ROS 2 on a computer. No real sensor yet |
| The Raspberry Pi or its cable | The motor controller stops by itself | **Not yet.** Our driver code sets its timeout and checks it, but has only met a pretend controller, and nothing uses it yet ([cart_base](../cart_base/README.md)) |
| Someone presses the stop button on a ramp | The cart stops and stays put | **On paper.** A spring brake on each drive wheel holds it by our sums, with less margin than we want. None is bought ([how it stops](cart-explained.md#how-it-stops)) |
| GPS near a building or under a roof | It carries on for a short way by its wheels, then asks for help | Idea; only [simulated](reports/2026-12-25-failure-rate/README.md) |

## What the numbers say

All simulated or calculated. The first row and the 32 of 100 come from [the failure tests](reports/2026-12-25-failure-rate/README.md). They use two other
simulators, MuJoCo and our own top view, not Unity. The trip exam has a third one of its own, round the real programs. The class change row comes from SUMO.

| Question | Answer | Good enough? |
| --- | --- | --- |
| How often does a hard 12 m test go wrong? | 15.8 % in one simulator, 11.2 % in the other | **No**, the goal is under 5 % in both |
| How often does it not finish the whole route without help? | With the cart's real software: 68 of 100 trips, 4 of them dangerous, all after shoves that the exam deals out more often than life ([trip exam](reports/2026-12-30-trip-exam/README.md)). About 32 of 100 in the older simulators, with steering that exists only there | **No**, the goal is under 5 |
| Does it stay on the path in Unity? | Yes: the whole route with nobody around, never on the lawn | Yes, for an empty campus |
| Does it get through a class change? | Yes, on 60 of 60 trips in SUMO, among invented people. No sensor was simulated ([campus crowds](campus-crowds.md)) | Unknown until real people are counted |
| Does it stop at curbs in Unity? | Yes: it stopped at all 4 curbs and climbed both ramps | Yes, in that test. The curb itself stops it there, not a sensor |
| Does it get over lips? | Unity and Gazebo disagree for a slow cart | Unknown |
| Where is a tracked person, compared with the truth? | 0.15 m off in Gazebo | **No**, the target is 0.10 m |
| How long does the battery last? | About 2.4 hours of driving on the flat, 1.8 up a steep ramp | Yes, on paper |

## What to measure first

Real measurements now matter more than more simulation:

1. **The height of every lip on the route**, with a ruler ([issue 14](https://github.com/pnw-delivery-robot/campus-delivery-robot/issues/14)).
2. **How long GPS drops out along the route**, with the cart's own receiver.
3. **One motor, one wheel and one brake on a bench.**

And one thing to ask rather than measure: Purdue's permission, which takes at least 30 days. Everything that waits for a
person is in [BLOCKERS.md](../log/BLOCKERS.md).

## Where to read more

| You want to know | Read |
| --- | --- |
| Why we are doing this | [GOAL.md](GOAL.md) |
| What was tried and what came of it | [ideas](ideas/README.md) |
| The newest cart and perception work, and why it is not ready | [current-design.md](current-design.md) |
| The reasons and risks written on 2 December, before the brakes | [design-v2.md](design-v2.md) |
| The drawing as code | [the CAD](../cad/README.md) |
| Every layer of the system and what is missing | [architecture.md](architecture.md) |
| Which readings the programs wait for, and who sends them on the real cart | [readings-the-cart-needs.md](readings-the-cart-needs.md) |
| The simulated campus, and how to run it | [Unity](unity/README.md), [how accurate it is](campus-accuracy.md) |
| The made-up people on campus | [campus-crowds.md](campus-crowds.md) |
| How the cart sees and stops | [cart_perception](../cart_perception/README.md) |
| What comes next | [roadmap.md](roadmap.md) |
| What was decided and why | [DECISIONS.md](../log/DECISIONS.md) |
| What happened, day by day | the files in `log/entries/`, and [LOG.md](../log/LOG.md) up to 30 December |

The team's other parts live in their own repos: [rerouting](https://github.com/pnw-delivery-robot/rerouting),
[perception](https://github.com/pnw-delivery-robot/perception) and [firmware](https://github.com/pnw-delivery-robot/firmware).
