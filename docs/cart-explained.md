# The cart, explained

One page for a new teammate: what it does, why each part is there, and how sure we are. State of 30 Dec 2026: the cart for 3,500 USD in all.

**Nothing is built, bought, weighed or tested.** Every number is a maker's figure, a sum, a simulation or a guess, and the tables say which. Where this page and [`params/cart.yaml`](../params/cart.yaml) differ, the params are right.

![The cart](../cad/renders/cart_iso.png)

## In numbers

| | | How we know |
| --- | --- | --- |
| Size | 757 x 554 x 868 mm | drawing |
| Weight | 20.5 kg empty (limit 23), 5 kg of cargo | published weights and drawn volumes; about 2.6 kg guessed, the casters alone 2 kg |
| Price | 3,407 USD of 3,500, tools lent by the lab, no tax, no shipping | [the shopping list](parts-list.csv), 2,580 of it read at the shops on 30 and 31 Dec, 804 from their pages as stored earlier, 23 a guess; `python tools/budget_check.py` adds it up and fails over 3,500 |
| Speed | 0.55 m/s, never over 0.60 | chosen: at more, simulated carts had no motor power left to steer |
| Driving time | 1.8 h on the flat, 1.4 h up a steep ramp | calculated |

## How it drives

Two wheels in front are driven, one motor each. It steers by turning them at different speeds. Two swivel casters carry the rear. Two small wheels hang 32 mm above the ground in front and touch only when the cart pitches forward.

A **Raspberry Pi 5** does everything needed to pick a route, drive and stop: it reads the laser scanners, GPS, tilt sensor and curb sensors and tells the motor driver how fast each wheel should turn. A **Jetson** runs only the AI: later advice for a stuck cart ([which computer does what](architecture.md)). It is hoped for as a loan and has a place on the floor; without it the cart still drives and stops. There is no camera and no light in the first build: it drives by day.

A person with a gamepad comes before the keyboard, and the keyboard before the program. All of them go through one safety program that can only slow or stop the cart.

## How it stops

1. **By the program**, for a person, a curb or a stale sensor. The motors slow the wheels.
2. **By the red button on the mast.** It cuts the motors' power with no computer involved. The motors are joined to resistors, which slows the cart at about 2 m/s². About 0.6 s later a spring clamps each wheel's shaft. The delay keeps the two from adding up and tipping the cart.
3. **By itself**, the same way, when something fails: the Pi hangs, the battery is flat or trips, a wire comes off, a motor runs away, the electronics box gets hotter than 50 °C.

The brakes are clamped **without** power and open only while everything is well. Two relays, K9 and K11, feed them one after the other, so one stuck relay cannot hold them open. Only the green button starts the cart again, after the cart has tested its own stop circuit for 5 to 20 seconds.

One thing beats it: the brake release button jammed in, or held. The motors still stop, but the brakes stay open, so on a slope the cart rolls. The next start test finds it. All cases: [`wiring.md`](reports/2026-12-24-whole-cart-check/details/wiring.md), section 6.

## How it is powered

One 12 V battery. Its own 30 A fuse and the main switch come first, then a fuse block with a fuse for each branch.

- The motor driver, through the big relay K1 that the red button opens.
- The brakes, through a 24 V converter and K9 and K11.
- The Pi (5 V), the Jetson and the 3D scanner, each through a converter of its own, so one dead converter does not blind everything.
- The fan. It is not optional: the relays are rated to 55 °C.

Worst case on paper: 28.2 A of the battery's 30.

## Why these parts

"How sure" is about the reason for the choice. **Maker** = the maker's published figure. **Calculated** = our sum. **Simulated** = simulation only. **Guess** = nobody has checked. Nothing in this table is measured.

| Part | Why this one | What was rejected | How sure |
| --- | --- | --- | --- |
| Two driven wheels, two casters | it turns, with few parts of our own | six wheels on rocker arms: did not turn; four fixed wheels: turned only near stall ([D-013](../log/DECISIONS.md)) | simulated |
| Motors: 2 goBILDA 5204, 71.2:1 | steep ramp at 1.30 N·m of 9.2 at stall; 80 mm shaft reaches through two bearings | 5203: shaft 24 mm; RobotShop's planetary motor: 20 A at stall, heavier wire and driver; Pololu 37D: too weak ([D-030](../log/DECISIONS.md)) | maker, calculated. How long it may work warm: guess |
| Wheels: goBILDA 192 mm | first pick with a matching hub; no air to lose | a 200 mm air tyre with no product behind it | guess, owners to confirm |
| Casters: Zoro 406P71, 6 in, rubber | softer and quieter, for sensors and people ([D-032](../log/DECISIONS.md)); $20 each, in a US shop | Blickle LKPA-VPA 150G: price only by quote. 125 mm casters: failed the 30 mm lip | size: shop page. Its **weight is a guess**, 1.0 kg each; lip simulated |
| Brakes: StepperOnline SWB-03, one a wheel | holds without power; short; $33 each | Miki Pulley: quote only, too long by 1.1 mm; Inertia Dynamics: too heavy; pin or pad: shock, wet tyres ([`brake.md`](reports/2026-12-24-whole-cart-check/details/brake.md)) | torque and length: maker's drawing, not measured. Hold on 1:12: calculated, 2.0 times what is needed, aim 2, nothing to spare |
| Motor driver: RoboClaw 2x15A | USB, reads the wheel sensors, holds the speed, has a stop input | our own firmware on a Teensy: work nobody has to do ([D-013](../log/DECISIONS.md)) | maker. Our driver program ran only against a pretend one |
| Computers: Raspberry Pi 5 and Jetson Orin Nano | the part that stops the cart stays simple | the Jetson alone: the cart would need the AI computer to stop ([D-015](../log/DECISIONS.md)) | curb stop without the camera: simulated |
| Battery: Bioenno 12 V 15 Ah, 30 A | matches the 12 V motors; 1.9 kg; same 30 A as the 20 Ah one, which still fits | the 20 Ah one: 0.5 kg more; a pack with a 20 A limit: too small ([D-015](../log/DECISIONS.md)) | maker (weight, limit); time calculated |
| Flat laser scanner: RPLIDAR C1, 0.30 m up | the lowest height at which it does not see the cart itself | 0.26 m: it saw its own brackets and stopped for good ([D-015](../log/DECISIONS.md)) | simulated |
| 3D laser scanner: Unitree L2, 0.80 m up | sees the benches and tables the flat one passes under | a depth camera: blind at night; Livox Mid-360: $899 or more ([D-016, D-017](../log/DECISIONS.md)) | 14 of 14 kinds of furniture, simulated with an ideal sensor |
| Near sensors: 2 DFRobot SEN0591, ultrasonic, at the back | see what stands or steps in behind the cart when it backs up; the lidars are blind there | two more at the sides: in simulation no difference for people, and no weight left for them | 64 to 70 of 72 backing drives stopped in simulation; whether a thick coat answers is a guess: test 7b |
| Curb sensors: 2 VL53L1X | see a drop 0.64 m ahead of the wheels; work without the camera | TF-Luna, one beam: a ramp reads as a drop ([D-011](../log/DECISIONS.md)) | 4 of 4 curb stops simulated |
| GPS: Waveshare LG290P kit | centimetres, with free corrections from InCORS | leaving it for later: nothing else tells the cart where it is ([D-013](../log/DECISIONS.md)) | maker. How often it drops out on campus: guess, and it decides many trips |
| Anti-tip wheels: two discs of acetal, sawn and bored by us | catch the cart; $7 for both | Blickle PO 50/8G, nylon: price only by quote; a soft rubber wheel: rated too low for a hard shove ([ninth round](reports/2026-12-25-cad-round-9/README.md)) | **no maker's rating**, 179 kg standing by our sum. Arm: calculated, factor 1.69. Fewer dangerous trips: simulated |
| Frame: 20 x 20 mm aluminium rail | easy to change with one key | a closed shell first: only if there is time ([D-012](../log/DECISIONS.md)) | calculated |
| Box for the cargo: SSI Schaefer ELB4220, **a 125 mm foam block in its front** | 0.59 kg, sold one by one. The block keeps food from standing over the drive axle, where a hard stop on a ramp tips the cart. Left for food: 226 x 256 mm | Utz EUROWAVE: sold from 1,000 pieces. Sterilite 25 qt, $17 cheaper: 222 mm wide inside, too narrow for a 9 in meal box, taller and heavier | dealer's sheet; its rim's strength is unknown: do not lift by it |
| Floor: 4 mm corrugated plastic, metal sleeves under the screws | 0.13 kg, $10 | 1/8 in HDPE: 0.4 kg more | calculated; softer to step on or lean on |

## Tested, simulated or only calculated

- **Tested on real hardware: nothing.** Program tests run on a computer: motor driver, start test and brake watch (`cart_base/`, 104) and seeing (`cart_perception/`, 153). `cart_base` is not connected to the cart's software yet.
- **Simulated:** driving the route, turning, curbs, furniture, shoves, faults. In the last frozen test of 25 Dec about 32 of 100 whole trips did not arrive without help, and 11 to 16 % of the hard trips failed or were dangerous; the goal is under 5 % ([failure rate](reports/2026-12-25-failure-rate/README.md)). The drawing of 26 Dec was tried on part of those trips and did no worse than that cart; the one of 30 Dec has not been simulated yet. If the walkways are as flat as Jih remembers them (nobody measured), about 95 of 100 simulated trips arrive alone, with steering that exists only in the simulators.
- **Checked on the drawing:** 545 parts, none inside another; a tool reaches 169 of 177 screws (eight have no head drawn); everything drawn has a line on the shopping list; the stop circuit with one part broken at a time, and in pairs.
- **Calculated:** weight, balance, tipping, brakes, motors, battery, arms ([30 Dec](reports/2026-12-30-cad-buy-once/README.md)).

## Not ready to build: what is left

**First, before cutting or ordering in number:**

1. Measure both brakes, and file their hubs. They decide every drive plate (test 0a in [`tests.md`](reports/2026-12-24-cad-sensor-mounts/tests.md)).
2. Load one motor's shaft sideways. Nobody publishes how much it takes (test 0).
3. Cut two small plates, one print, one piece of rail with its screws and bracket (tests 1, 2, 2b, 3).
4. Electrical builds the stop circuit on the bench, small supply first ([`wiring.md`](reports/2026-12-24-whole-cart-check/details/wiring.md), section 9).
5. Measure the lips on the route ([sheet](reports/2026-12-25-failure-rate/lip_survey_sheet.md)) and how long the GPS drops out.

**Not good enough on paper:**

- Two brakes hold 2.0 times what a steep ramp needs, just what we want, **with next to nothing to spare**: any extra weight and it is under. One alone does not hold: with one dead, do not drive.
- Tipping forward with badly placed cargo, braking down a steep ramp: 1.62 times the brakes, we want 1.5. **Without the foam block in the box it is 1.2.**
- A runaway motor is stopped in 0.5 to 0.8 m on the flat. Keep everyone 1.5 m away.

**On paper only:** the remote stop. Its board is drawn; until it is built and tried, losing the gamepad while the cart drives itself does not stop it. **Not drawn or not decided:** a rainproof electronics box (lid and covers are drafts); part of the cable clips.

**Not done:** connecting `cart_base` to the cart; finding its own position; Purdue's permission ([`approval.md`](reports/2026-12-24-whole-cart-check/details/approval.md)); the owners' yes to motors, wheels, fuses and size.

## Where things are

| I want to... | Go to |
| --- | --- |
| build it | [`build.md`](reports/2026-12-24-cad-sensor-mounts/build.md), [lists and cut files](reports/2026-12-24-cad-sensor-mounts/make/README.md) |
| wire it | [`wiring.md`](reports/2026-12-24-whole-cart-check/details/wiring.md) |
| change it | [`CHANGE-IT.md`](../cad/CHANGE-IT.md), then `python tools/check_cart.py` |
| know why something was decided | [`DECISIONS.md`](../log/DECISIONS.md) |
| know what blocks us | [`BLOCKERS.md`](../log/BLOCKERS.md) |
