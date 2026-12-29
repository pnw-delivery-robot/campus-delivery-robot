# The cart, explained

One page for a new teammate: what it does, why each part is there, and how sure we are. State of 27 Dec 2026, tenth CAD round.

**Nothing is built, bought, weighed or tested.** Every number is a maker's figure, a sum, a simulation or a guess, and the tables say which. Where this page and [`params/cart.yaml`](../params/cart.yaml) differ, the params are right.

> **The cart is being redesigned** (29 December 2026) to fit a budget of $3,500. Parts, weight, drawing and wiring on this page are the tenth CAD
> round, from before that, and will change. Do not order from it.

![The cart](../cad/renders/cart_iso.png)

## In numbers

| | | How we know |
| --- | --- | --- |
| Size | 760 x 554 x 868 mm | drawing |
| Weight | 22.5 kg empty (limit 23), 5 kg of cargo | published weights and drawn volumes; about 2.6 kg guessed |
| Speed | 0.55 m/s, never over 0.60 | chosen: at more, simulated carts had no motor power left to steer |
| Driving time | 2.4 h on the flat, 1.8 h up a steep ramp | calculated |

## How it drives

Two wheels in front are driven, one motor each. It steers by turning them at different speeds. Two swivel casters carry the rear. Two small wheels hang 32 mm above the ground in front and touch only when the cart pitches forward.

A **Raspberry Pi 5** does everything needed to pick a route, drive and stop: it reads the laser scanners, GPS, tilt sensor and curb sensors and tells the motor driver how fast each wheel should turn. A **Jetson** Orin Nano, if we can borrow one, runs only the AI: the camera, and later advice for a stuck cart ([which computer does what](how-it-works.md#which-computer-does-what)). The cart must work without it: with no Jetson, or a dead one, it still drives and stops.

A person with a gamepad comes before the keyboard, and the keyboard before the program. All of them go through one safety program that can only slow or stop the cart.

## How it stops

1. **By the program**, for a person, a curb or a stale sensor. The motors slow the wheels.
2. **By the red button on the mast.** It cuts the motors' power with no computer involved. The motors are joined to resistors, which slows the cart at about 2 m/s². About 0.6 s later a spring clamps each wheel's shaft. The delay keeps the two from adding up and tipping the cart.
3. **By itself**, the same way, when something fails: the Pi hangs, the battery is flat or trips, a wire comes off, a motor runs away, the electronics box gets hotter than 50 °C.

The brakes are clamped **without** power and open only while everything is well. Two relays, K9 and K11, feed them one after the other, so one stuck relay cannot hold them open. Only the green button starts the cart again, after the cart has tested its own stop circuit for 5 to 20 seconds.

One thing beats it: the brake release button jammed in, or held. The motors still stop, but the brakes stay open, so on a slope the cart rolls. The next start test finds it. All cases: [`wiring.md`](reports/2026-12-24-whole-cart-check/details/wiring.md), section 6.

## How it sees and decides to stop

| Sensor | Where | What it is for |
| --- | --- | --- |
| RPLIDAR C1, a flat LiDAR | 0.30 m up at the front | legs, bins, posts and walls, over the front 230 degrees |
| Unitree L2, a 3D LiDAR | 0.80 m up on the front post, looking down | benches, tables and other things the flat one misses |
| 2 x VL53L1X, short-range sensors | front corners, 0.25 m up | curbs and drops |
| OAK-D Lite camera | 0.445 m up on the same post | saying what a thing is. This part has never run |

Every command to the motors goes through one program, the safety monitor. It can slow or stop the cart. The camera can never cancel a
stop.

| Situation | What the program does |
| --- | --- |
| A sensor or the commands go silent | It tells the motors to stop within 0.3 to 0.55 s. A silent LiDAR means stop: the cart does not drive on with the camera. One exception: a person may creep it home at 0.2 m/s with a button held, as the lookout ([how](drive-by-hand.md#the-lidar-is-dead-creep-home)) |
| A silent sensor comes back | It lets a person drive again. Driving itself waits until someone presses Start ([driving by hand](drive-by-hand.md)) |
| Something is in front | It slows down, then stops, whoever drives. The one exception: with **both** LiDARs dead and a person creeping it home, only a drop-off stops it, so that person is the brake |
| Very close to a curb | It sees the drop, and only lets the cart back away |
| Something close beside it | It refuses a turn that would swing the cart into it |
| Someone walks in from the side | It stops if they would meet within 1.8 s. This needs wheel speeds, which nothing sends yet |

**What is proven:** the code tests pass, and silent sensors stopped it in the real robot software (ROS 2) on a computer. In simulation, 6 of 200
curb runs drove off the edge before these rules and none after.

**What is not:**

- It has never run on a cart, and how hard the real cart brakes is assumed.
- In simulation it still stops for nothing about 75 times per 100 m with people beside it.
- Nothing looks behind the cart.

The details: [cart_perception](../cart_perception/README.md). Driving it by hand: [drive-by-hand.md](drive-by-hand.md). Finding out why it
stopped: [cart-log.md](cart-log.md).

## How it is powered

One 12 V battery. Its own 30 A fuse and the main switch come first, then a fuse block with a fuse for each branch.

- The motor driver, through the big relay K1 that the red button opens.
- The brakes, through a 24 V converter and K9 and K11.
- The Pi (5 V), the Jetson and the 3D scanner, each through a converter of its own, so one dead converter does not blind everything.
- Lights and the fan. The fan is not optional: the relays are rated to 55 °C.

Worst case on paper: 28.2 A of the battery's 30.

## Why these parts

"How sure" is about the reason for the choice. **Maker** = the maker's published figure. **Calculated** = our sum. **Simulated** = simulation only. **Guess** = nobody has checked. Nothing in this table is measured.

| Part | Why this one | What was rejected | How sure |
| --- | --- | --- | --- |
| Two driven wheels, two casters | it turns, with few parts of our own | six wheels on rocker arms: did not turn; four fixed wheels: turned only near stall ([D-013](../log/DECISIONS.md)) | simulated |
| Motors: 2 goBILDA 5204, 71.2:1 | steep ramp at 1.40 N·m of 9.2 at stall; 80 mm shaft reaches through two bearings | 5203: shaft 24 mm; RobotShop's planetary motor: 20 A at stall, heavier wire and driver; Pololu 37D: too weak ([D-030](../log/DECISIONS.md)) | maker, calculated. How long it may work warm: guess |
| Wheels: goBILDA 192 mm | first pick with a matching hub; no air to lose | a 200 mm air tyre with no product behind it | guess, Jih to decide |
| Casters: Blickle LKPA-VPA 150G, rubber | softer and quieter, for sensors and people | the nylon version: 0.4 kg lighter for the pair, harder and louder ([D-032](../log/DECISIONS.md)). 125 mm casters: failed the 30 mm lip | maker (weight, size); grip is a guess; lip simulated |
| Brakes: StepperOnline SWB-03, one a wheel | holds without power; short; $33 each | Miki Pulley: quote only, too long by 1.1 mm; Inertia Dynamics: too heavy; pin or pad: shock, wet tyres ([`brake.md`](reports/2026-12-24-whole-cart-check/details/brake.md)) | torque: maker. Its **length is a guess**. Hold on 1:12: calculated, 1.86 times what is needed, aim 2 |
| Motor driver: RoboClaw 2x30A | USB, reads the wheel sensors, holds the speed, has a stop input | our own firmware on a Teensy: work nobody has to do ([D-013](../log/DECISIONS.md)) | maker. Our driver program ran only against a pretend one |
| Computers: Raspberry Pi 5, and a Jetson Orin Nano if we can borrow one | the part that stops the cart stays simple | the Jetson alone: the cart would need the AI computer to stop ([D-015](../log/DECISIONS.md)) | curb stop without the camera: simulated |
| Battery: Bioenno 12 V 20 Ah, 30 A | matches the 12 V motors; 2.4 kg | a pack with a 20 A limit: too small ([D-015](../log/DECISIONS.md)) | maker (weight, limit); time calculated |
| Flat laser scanner: RPLIDAR C1, 0.30 m up | the lowest height at which it does not see the cart itself | 0.26 m: it saw its own brackets and stopped for good ([D-015](../log/DECISIONS.md)) | simulated |
| 3D laser scanner: Unitree L2, 0.80 m up | sees the benches and tables the flat one passes under | a depth camera: blind at night; Livox Mid-360: $899 or more ([D-016, D-017](../log/DECISIONS.md)) | 14 of 14 kinds of furniture, simulated with an ideal sensor |
| Curb sensors: 2 VL53L1X | see a drop 0.64 m ahead of the wheels; work without the camera | TF-Luna, one beam: a ramp reads as a drop ([D-011](../log/DECISIONS.md)) | 4 of 4 curb stops simulated |
| GPS: ZED-F9P | centimetres, with free corrections from InCORS | leaving it for later: nothing else tells the cart where it is ([D-013](../log/DECISIONS.md)) | maker. How often it drops out on campus: guess, and it decides many trips |
| Anti-tip wheels: Blickle PO 50/8G, nylon | catch the cart; hold 190 kg standing | a soft rubber wheel: rated too low for a hard shove ([ninth round](reports/2026-12-25-cad-round-9/README.md)) | rating: maker. Arm: calculated, factor 1.98. Fewer dangerous trips: simulated |
| Frame: 20 x 20 mm aluminium rail | easy to change with one key | a closed shell first: only if there is time ([D-012](../log/DECISIONS.md)) | calculated |
| Box for the cargo: Utz EUROWAVE, 19.4 L | a real box with a published weight, 0.81 kg | an unnamed 30 L tote | maker; its rim's strength is unknown: do not lift by it |
| Floor: 1/8 in HDPE plastic | 0.54 kg | 3/16 in: 0.4 kg more | calculated |

## The software on the cart

ROS 2 joins packages that other people maintain with the parts this team researches. Everything runs on the cart's own two computers.

| Job | Package | Whose | State |
| --- | --- | --- | --- |
| Motors and wheel sensors | our driver in [`cart_base`](../cart_base/README.md); the maker's `basicmicro_ros2` was the first plan | ours | tested against a pretend controller, connected to nothing |
| Flat LiDAR, camera | Slamtec's driver, `depthai-ros` | their makers | not tried by us |
| GPS and its corrections | `ublox_dgnss` or `ntrip_client` | community | not tried by us |
| Position | our program in [`cart_navigation`](../cart_navigation/README.md): the 3D LiDAR on a saved map, with wheels, motion sensor and GPS | ours | simulated in a light simulator of its own; nothing on the cart feeds it yet |
| Following the path, going round things | Nav2, with our settings and route feeder in `cart_navigation` | Open Navigation and ours | simulated in the same place: short drives pass, long pieces of the route miss their pass line; not timed on the Pi |
| **People, curbs, safety stops** | `cart_perception` | **ours: the perception paper** | ran in Gazebo; code tests pass |
| **Which route, and when to change it** | [rerouting](https://github.com/pnw-delivery-robot/rerouting), on Nav2's Route Server | **ours, Andre: the rerouting paper** | connection checked |
| Who has the cart | `joy`, `hand_drive`, `twist_mux`, `tools/wasd_teleop.py` | community and ours | works with a pretend gamepad |

**Without internet** everything works except the GPS corrections, and plain GPS is a metre or two off, too much for a 1.2 m walk. For now a
phone hotspot brings the free corrections from INDOT. The way out is our own base station: a second receiver and antenna, $344.95 plus a
radio pair.

## Tested, simulated or only calculated

- **Tested on real hardware: nothing.** Program tests run on a computer: motor driver, start test and brake watch (`cart_base/`, 104), seeing and stopping (`cart_perception/`, 311), steering and position (`cart_navigation/`, 52). `cart_base` is not connected to the cart's software yet.
- **Simulated:** driving the route, turning, curbs, furniture, shoves, faults. In the last frozen test of 25 Dec about 32 of 100 whole trips did not arrive without help, and 11 to 16 % of the hard trips failed or were dangerous; the goal is under 5 % ([failure rate](reports/2026-12-25-failure-rate/README.md)). Today's drawing was tried on part of those trips on 26 Dec and did no worse than that cart. If the walkways are as flat as Jih remembers them (nobody measured), about 95 of 100 simulated trips arrive alone, with steering that exists only in the simulators.
- **Checked on the drawing:** 635 parts, none inside another; a tool reaches all 208 screws; the stop circuit with one part broken at a time, and in pairs.
- **Calculated:** weight, balance, tipping, brakes, motors, battery, arms ([tenth round](reports/2026-12-26-cad-round-10/README.md)).

## Not ready to build: what is left

**First, before cutting or ordering in number:**

1. Buy **one** brake and measure it. Its length decides every drive plate (test 0a in [`tests.md`](reports/2026-12-24-cad-sensor-mounts/tests.md)).
2. Load one spare motor's shaft sideways. Nobody publishes how much it takes (test 0).
3. Cut two small plates, one print, one piece of rail with its screws and bracket (tests 1, 2, 2b, 3).
4. Electrical builds the stop circuit on the bench, small supply first ([`wiring.md`](reports/2026-12-24-whole-cart-check/details/wiring.md), section 9).
5. Measure the lips on the route ([sheet](reports/2026-12-25-failure-rate/lip_survey_sheet.md)) and how long the GPS drops out.

**Not good enough on paper:**

- Tipping forward with badly placed cargo, braking down a steep ramp: 1.12 times the brakes, we want 1.5.
- Two brakes hold 1.86 times what a steep ramp needs, we want 2. One alone does not hold: with one dead, do not drive.
- A runaway motor is stopped in 0.5 to 0.8 m on the flat. Keep everyone 1.5 m away.

**Not drawn or not decided:** a place for the GPS receiver board and for the 3D scanner's USB-to-Ethernet adapter; a rainproof electronics box (lid and covers are drafts); part of the cable clips.

**Not done:** connecting `cart_base` to the cart; feeding the position program from real sensors, with a map from a real drive; Purdue's permission ([`approval.md`](reports/2026-12-24-whole-cart-check/details/approval.md)); Jih's yes to motors, wheels, fuses and size, after the teams have reviewed them.

## Where things are

| I want to... | Go to |
| --- | --- |
| build it | [`build.md`](reports/2026-12-24-cad-sensor-mounts/build.md), [lists and cut files](reports/2026-12-24-cad-sensor-mounts/make/README.md) |
| wire it | [`wiring.md`](reports/2026-12-24-whole-cart-check/details/wiring.md) |
| change it | [`CHANGE-IT.md`](../cad/CHANGE-IT.md), then `python tools/check_cart.py` |
| read the first design, with its sources (2 December) | [the bare-bones design](reports/2026-12-02-bare-bones-design/README.md) |
| know what it costs | [`budget-plan-2026-12.md`](budget-plan-2026-12.md) |
| know why something was decided | [`DECISIONS.md`](../log/DECISIONS.md) |
| know what blocks us | [`BLOCKERS.md`](../log/BLOCKERS.md) |
