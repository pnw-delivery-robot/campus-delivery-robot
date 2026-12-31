# The cart, explained

One page for a new teammate: what it does, why each part is there, and how sure we are. State of 30 Dec 2026: the cart for 3,500 USD in all.

**Nothing is built, bought, weighed or tested.** Every number is a maker's figure, a sum, a simulation or a guess, and the tables say which. Where this page and [`params/cart.yaml`](../params/cart.yaml) differ, the params are right.

![The cart](../cad/renders/cart_iso.png)

## In numbers

| | | How we know |
| --- | --- | --- |
| Size | 757 x 554 x 868 mm | drawing |
| Weight | 20.3 kg empty (limit 23), 5 kg of cargo | published weights and drawn volumes; about 2.6 kg guessed, the casters alone 2 kg |
| Price | 3,380 USD of 3,500, tools lent by the lab, no tax, no shipping | [the shopping list](parts-list.csv), 2,775 of it read at the shops on 30 and 31 Dec, 582 from their pages as stored earlier, 23 a guess; `python tools/budget_check.py` adds it up and fails over 3,500 |
| Speed | 0.55 m/s, never over 0.60 | chosen: at more, simulated carts had no motor power left to steer |
| Driving time | 1.8 h on the flat, 1.4 h up a steep ramp | calculated |

## How it drives

Two wheels in front are driven, one motor each. It steers by turning them at different speeds. Two swivel casters carry the rear. Two small wheels hang 32 mm above the ground in front and touch only when the cart pitches forward.

A **Raspberry Pi 5** does everything needed to pick a route, drive and stop: it reads the laser scanners, GPS, tilt sensor and curb sensors and tells the motor driver how fast each wheel should turn. A **Jetson** runs only the AI: later advice for a stuck cart ([which computer does what](how-it-works.md#which-computer-does-what)). We hope to borrow one, and it has a place on the floor. The cart must work without it: with no Jetson, or a dead one, it still drives and stops. There is no camera and no light in the first build: it drives by day.

A person with a gamepad comes before the keyboard, and the keyboard before the program. All of them go through one safety program that can only slow or stop the cart.

## How it stops

1. **By the program**, for a person, a curb or a stale sensor. The motors slow the wheels.
2. **By the red button on the mast.** It cuts the motors' power with no computer involved. Relays join each motor to two resistors, which slows the cart at about 2 m/s². About 0.6 s later (both calculated) a spring clamps each wheel's shaft. The delay keeps the two from adding up and tipping the cart.
3. **By itself**, the same way, when something fails: the Pi hangs, the battery is flat or trips, a wire comes off, a motor runs away, the electronics box gets hotter than 50 °C.

The brakes are clamped **without** power and open only while everything is well. Two relays feed them, K9 in their plus wire and K11 in their minus wire, so one stuck relay cannot hold them open. Only the green button starts the cart again, after the cart has tested its own stop circuit for 5 to 20 seconds.

One thing beats it: the brake release button jammed in, or held. The motors still stop, but the brakes stay open, so on a slope the cart rolls. The next start test finds it. All cases: [`wiring.md`](reports/2026-12-24-whole-cart-check/details/wiring.md), section 6.

## How it sees and decides to stop

| Sensor | Where | What it is for |
| --- | --- | --- |
| RPLIDAR C1, a flat LiDAR | 0.30 m up at the front | legs, bins, posts and walls, over the front 230 degrees |
| Unitree L2, a 3D LiDAR | 0.80 m up on the front post, looking down | benches, tables and other things the flat one misses |
| 2 x VL53L1X, short-range sensors | front corners, 0.25 m up | curbs and drops |
| No camera in the first build | its place, 0.445 m up on the same post, stays free | saying what a thing is |

Every command to the motors goes through one program, the safety monitor. It can slow or stop the cart, and nothing can cancel its
stop.

| Situation | What the program does |
| --- | --- |
| A sensor or the commands go silent | It tells the motors to stop within 0.3 to 0.55 s. A silent LiDAR means stop. One exception: a person may creep it home at 0.2 m/s with a button held, as the lookout ([how](drive-by-hand.md#the-lidar-is-dead-creep-home)) |
| A silent sensor comes back | It lets a person drive again. Driving itself waits until someone presses Start ([driving by hand](drive-by-hand.md)) |
| Something is in front | It slows down, then stops, whoever drives. The one exception: with **both** LiDARs dead and a person creeping it home, only a drop-off stops it, so that person is the brake |
| Very close to a curb | It sees the drop, and only lets the cart back away |
| Something close beside it, or a curb down | It slows down, then refuses the turn or curve that would bring it there. Every other way stays free |
| Backing towards something it has seen | It slows down, then stops: it remembers what stood there, whoever drives ([how](../cart_perception/README.md#never-onto-something)) |
| Someone walks in from the side | It stops if they would meet within 1.8 s. This needs wheel speeds: our wheel program sends them, tried with a pretend controller only |

**What is proven:** the code tests pass, and silent sensors stopped it in the real robot software (ROS 2) on a computer. In simulation, 6 of 200
curb runs drove off the edge before these rules and none after.

**What is not:**

- It has never run on a cart, and how hard the real cart brakes is assumed.
- In simulation it still stops for nothing 21 to 58 times per 100 m with people beside it, depending on how noisy the sensors are guessed to be. Three
  rules against it were tried on 30 December and thrown away, because each missed something real ([report](reports/2026-12-30-false-stops/README.md)).
- **Straight behind it nothing looks.** It backs into whoever steps in there, and into what stood there when it was switched on. Two ultrasonic sensors for that are drawn and programmed,
  not bought. In simulation the cart then hit 8 of 96 such things instead of all ([report](reports/2026-12-31-never-onto-things/README.md)).

The details: [cart_perception](../cart_perception/README.md). Driving it by hand: [drive-by-hand.md](drive-by-hand.md). Finding out why it
stopped: [cart-log.md](cart-log.md).

## How it is powered

One 12 V battery. Its own 30 A fuse and the main switch come first, then a fuse block with a fuse for each branch.

- The motor driver, through the big relay K1 that the red button opens.
- The brakes, through a 24 V converter and K9 and K11.
- The Pi (5 V), the Jetson and the 3D scanner, each through a converter of its own, so one dead converter does not blind everything.
- The fan. It is not optional: the relays are rated to 55 °C (the maker's figure for the first ones we picked; check the ones we buy).

Worst case on paper: 28.2 A of the battery's 30.

## Why these parts

"How sure" is about the reason for the choice. **Maker** = the maker's published figure. **Calculated** = our sum. **Simulated** = simulation only. **Guess** = nobody has checked. Nothing in this table is measured.

| Part | Why this one | What was rejected | How sure |
| --- | --- | --- | --- |
| Two driven wheels, two casters | it turns, with few parts of our own | six wheels on rocker arms: did not turn; four fixed wheels: turned only near stall ([D-013](../log/DECISIONS.md)) | simulated |
| Motors: 2 goBILDA 5204, 71.2:1 | steep ramp at 1.30 N·m of 9.2 at stall; 80 mm shaft reaches through two bearings | 5203: shaft 24 mm; RobotShop's planetary motor: 20 A at stall, heavier wire and driver; Pololu 37D: too weak ([D-030](../log/DECISIONS.md)) | maker, calculated. How long it may work warm: guess |
| Wheels: goBILDA 192 mm | first pick with a matching hub; no air to lose | a 200 mm air tyre with no product behind it | guess, Jih to decide |
| Casters: Zoro 406P71, 6 in, rubber | softer and quieter, for sensors and people ([D-032](../log/DECISIONS.md)); $20 each, in a US shop | Blickle LKPA-VPA 150G: price only by quote. 125 mm casters: failed the 30 mm lip | size: shop page. Its **weight is a guess**, 1.0 kg each; lip simulated |
| Brakes: StepperOnline SWB-03, one a wheel | holds without power; short; $33 each | Miki Pulley: quote only, too long by 1.1 mm; Inertia Dynamics: too heavy; pin or pad: shock, wet tyres ([`brake.md`](reports/2026-12-24-whole-cart-check/details/brake.md)) | torque and length: maker's drawing, not measured. Hold on 1:12: calculated, 2.0 times what is needed, aim 2, about 1 % to spare |
| Motor driver: RoboClaw 2x15A | isolated serial link (USB only on the bench), reads the wheel sensors, holds the speed, has a stop input | our own firmware on a Teensy: work nobody has to do ([D-013](../log/DECISIONS.md)) | maker. Our driver program ran only against a pretend one |
| Computers: Raspberry Pi 5, and a Jetson Orin Nano if we can borrow one | the part that stops the cart stays simple | the Jetson alone: the cart would need the AI computer to stop ([D-015](../log/DECISIONS.md)) | curb stop without the camera: simulated |
| Battery: Bioenno 12 V 15 Ah, 30 A | matches the 12 V motors; 1.9 kg; same 30 A as the 20 Ah one, which still fits | the 20 Ah one: 0.5 kg more; a pack with a 20 A limit: too small ([D-015](../log/DECISIONS.md)) | maker (weight, limit); time calculated |
| Flat laser scanner: RPLIDAR C1, 0.30 m up | the lowest height at which it does not see the cart itself | 0.26 m: it saw its own brackets and stopped for good ([D-015](../log/DECISIONS.md)) | simulated |
| 3D laser scanner: Unitree L2, 0.80 m up | sees the benches and tables the flat one passes under | a depth camera: blind at night; Livox Mid-360: $899 or more ([D-016, D-017](../log/DECISIONS.md)) | 14 of 14 kinds of furniture, simulated with an ideal sensor |
| Near sensors: 2 DFRobot SEN0591, ultrasonic, at the back | see what stands or steps in behind the cart when it backs up; the lidars are blind there | two more at the sides: in simulation no difference for people, and no weight left for them | 64 to 70 of 72 backing drives stopped in simulation; whether a thick coat answers is a guess: test 7b |
| Curb sensors: 2 VL53L1X | see a drop 0.64 m ahead of the wheels; work without the camera | TF-Luna, one beam: a ramp reads as a drop ([D-011](../log/DECISIONS.md)) | 4 of 4 curb stops simulated |
| GPS: Waveshare LG290P kit | centimetres, with free corrections from InCORS | leaving it for later: nothing else tells the cart where it is ([D-013](../log/DECISIONS.md)) | maker. How often it drops out on campus: guess, and it decides many trips |
| Anti-tip wheels: two discs of acetal, sawn and bored by us | catch the cart; $7 for both | Blickle PO 50/8G, nylon: price only by quote; a soft rubber wheel: rated too low for a hard shove ([ninth round](reports/2026-12-25-cad-round-9/README.md)) | **no maker's rating**, 179 kg standing by our sum. Arm: calculated, factor 1.69. Fewer dangerous trips: simulated |
| Frame: 20 x 20 mm aluminium rail | easy to change with one key | a closed shell first: only if there is time ([D-012](../log/DECISIONS.md)) | calculated |
| Box for the cargo: SSI Schaefer ELB4220, **a 125 mm foam block in its front** | 0.59 kg, sold one by one. The block keeps food from standing over the drive axle, where a hard stop on a ramp tips the cart. Left for food: 231 x 256 mm | Utz EUROWAVE: sold from 1,000 pieces. Sterilite 25 qt, $17 cheaper: 222 mm wide inside, too narrow for a 9 in meal box, taller and heavier | dealer's sheet; its rim's strength is unknown: do not lift by it |
| Floor: 4 mm corrugated plastic, metal sleeves under the screws | 0.13 kg, $10 | 1/8 in HDPE: 0.4 kg more | calculated; softer to step on or lean on |

## The software on the cart

ROS 2 joins packages that other people maintain with the parts this team researches. Everything runs on the cart's own two computers.

| Job | Package | Whose | State |
| --- | --- | --- | --- |
| Motors and wheel sensors | our driver in [`cart_base`](../cart_base/README.md); the maker's `basicmicro_ros2` was the first plan | ours | a program since 30 December; it has only met a pretend controller, and obeys no driving command unless a person starts it that way |
| Flat LiDAR | Slamtec's driver | its maker | not tried by us |
| 3D LiDAR | Unitree's driver or a volunteer's ([both](readings-the-cart-needs.md#unitree-l2-lidar3dpoints)) | its maker or community | not installed, Jih chooses |
| GPS and its corrections | our program `gps` in [`cart_sensors`](../cart_sensors/README.md); `ntrip_client` for the corrections | ours and community | tried on a made-up receiver only; no corrections yet |
| Tilt sensor and curb sensors | our programs `imu` and `tof` in [`cart_sensors`](../cart_sensors/README.md) | ours | tried on pretend sensors only. The curb sensor's maker calls it an indoor or shade sensor: try it in the sun before the big order |
| Position | our program in [`cart_navigation`](../cart_navigation/README.md): the 3D LiDAR on a saved map, with wheels, motion sensor and GPS | ours | simulated in a light simulator of its own; wheels, tilt sensor and GPS have programs that met pretend parts only; the 3D LiDAR's driver is not chosen, and there is no saved map |
| Following the path, going round things | Nav2, with our settings and route feeder in `cart_navigation` | Open Navigation and ours | simulated in the same place: short drives pass, long pieces of the route miss their pass line; timed on a slowed cloud computer, not on a Pi |
| **People, curbs, safety stops** | `cart_perception` | **ours: the perception paper** | ran in Gazebo; code tests pass |
| **Which route, and when to change it** | [rerouting](https://github.com/pnw-delivery-robot/rerouting), on Nav2's Route Server | **ours, Andre: the rerouting paper** | connection checked; until it steers, [`route_sender`](../cart_navigation/README.md#the-route) sends the shortest way (off by default, simulation only) |
| Who has the cart | `joy`, `hand_drive`, `twist_mux`, `tools/wasd_teleop.py` | community and ours | works with a pretend gamepad |

**Without internet** everything works except the GPS corrections, and plain GPS is a metre or two off, too much for a 1.2 m walk. For now a
phone hotspot brings the free corrections from INDOT. The way out is our own base station: a second receiver and antenna, $344.95 plus a
radio pair.

## Tested, simulated or only calculated

- **Tested on real hardware: nothing.** Program tests run on a computer: motors, wheel sensors and stop circuit (`cart_base/`, 371), seeing and stopping (`cart_perception/`, 327), steering and position (`cart_navigation/`, 153), GPS, tilt and curb sensors (`cart_sensors/`, 246).
- **Simulated:** driving the route, turning, curbs, furniture, shoves, faults. The trip exam of 30 Dec, with the cart's real software, lost 68 of 100 whole trips, 4 of them dangerous ([trip exam](reports/2026-12-30-trip-exam/README.md)). In the older frozen test of 25 Dec 11 to 16 % of the hard trips failed or were dangerous; the goal is under 5 % ([failure rate](reports/2026-12-25-failure-rate/README.md)). Both drove the cart from before the redrawing. The drawing of 26 Dec was tried on part of those trips and did no worse than that cart; the one of 30 Dec was tried on the 1,500 trips of 24 Dec and fails as often as the one before, about 12 of 100 ([the redrawn cart](reports/2026-12-30-cad-buy-once/README.md), [what tips it](reports/2026-12-30-cad-buy-once/tipping_and_edges.md)). If the walkways are as flat as Jih remembers them (nobody measured), about 95 of 100 simulated trips arrive alone, with steering that exists only in the simulators.
- **Checked on the drawing:** 518 parts, none inside another; a tool reaches 159 of 167 screws (eight have no head drawn); everything drawn has a line on the shopping list; the stop circuit with one part broken at a time, and in pairs.
- **Calculated:** weight, balance, tipping, brakes, motors, battery, arms ([30 Dec](reports/2026-12-30-cad-buy-once/README.md)).

## Not ready to build: what is left

**First, before cutting or ordering in number:**

1. Measure both brakes, and file their hubs. They decide every drive plate (test 0a in [`tests.md`](reports/2026-12-24-cad-sensor-mounts/tests.md)).
2. Load one motor's shaft sideways. Nobody publishes how much it takes (test 0).
3. Cut two small plates, one print, one piece of rail with its screws and bracket (tests 1, 2, 2b, 3).
4. Electrical builds the stop circuit on the bench, small supply first ([`wiring.md`](reports/2026-12-24-whole-cart-check/details/wiring.md), section 9).
5. Measure the lips on the route ([sheet](reports/2026-12-25-failure-rate/lip_survey_sheet.md)) and how long the GPS drops out.

**Not good enough on paper:**

- Two brakes hold 2.0 times what a steep ramp needs, just what we want, **with next to nothing to spare**: any extra weight and it is under, and with the cart standing askew on the ramp the brakes alone give about 1.7. The tyres should bring the rest, which test 13 has to show. One alone does not hold: with one dead, do not drive.
- Tipping forward with badly placed cargo, braking down a steep ramp: 1.62 times the brakes, we want 1.5. **Without the foam block in the box it is 1.2.**
- In simulation a runaway motor that is noticed in time is stopped in 0.3 to 0.5 m on the flat and up to 0.7 m down a steep ramp. **6 of 60 shorted motors were noticed late, and the worst wheel rolled 3 m first.** Keep everyone 1.5 m away, which does not cover that worst case.
- A brake that stops holding on the way is not noticed: the watch for a rolling cart is written, not connected. Before the cart drives itself it tests both brakes standing, so far on a pretend cart only.

**On paper only:** the remote stop. Its board is drawn; until it is built and tried, losing the gamepad while the cart drives itself does not stop it. **So it does not drive itself before that** ([D-036](../log/DECISIONS.md)). A person may drive it by hand before, on [three conditions](drive-by-hand.md#before-the-remote-stop-is-there). **Not drawn or not decided:** a rainproof electronics box (lid and covers are drafts); part of the cable clips.

**Not done:** trying any of our programs on a real part; which part of the route the cart may drive by itself (our guess is about 250 of 325 m, Jih decides); a map from a real drive; Purdue's permission ([`approval.md`](reports/2026-12-24-whole-cart-check/details/approval.md)); the teams' review of motors, wheels, fuses and size, then Jih's yes.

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
