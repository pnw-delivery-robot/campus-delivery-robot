# The cart for 3,500 USD, drawn to be bought and built once (30 Dec 2026)

**Provisional. Drawing, sums and one old simulation only: nothing is bought, cut, weighed or tested.**
Jih, 29 Dec: 3,500 USD in all, stop circuit, cutting and tools included, no tax and no shipping. The lab lends the tools, a band saw and a drill press.

| | Before (27 Dec) | Now | Aim |
| --- | --- | --- | --- |
| Price of everything | about 4,000, cutting and tools not in it | **3,383 USD:** 2,779 read at the shops on 30 and 31 Dec, 582 from their pages as stored earlier, 22 a guess | 3,500 |
| Empty weight | 22.51 kg | **20.32 kg**, about 2.6 of it guessed; the borrowed Jetson (0.18) is in it | 23 |
| Tipping: badly placed food behind the block, hard stop down a 1:12 ramp | 1.12 | **1.63** | 1.5 |
| Two brakes holding the full cart on 1:12 | 1.86 | **2.02, 0.25 kg to spare** as long as a caster weighs 1.0 kg. Standing askew on the ramp about 1.7 by the brakes alone; the tyres' scrub should bring the rest: test 13 | 2 |
| One brake alone | 0.93 | 1.01: does not hold | - |
| Trips it tips over in, 1,500 simulated ones with something wrong in each | 12 (without the small front wheels in the model) | 0 (with them) | 0 |
| Drop off a kerb that never tipped it, simulated | - | 8 cm. From 12 cm forwards, 10 backwards, it can tip with food in it: keep half a metre away | - |
| Slab edge it gets over, simulated | - | 20 mm moving, 15 mm from a stand | not known: the route is not measured |

Check it: `python tools/check_cart.py` (everything), `python tools/budget_check.py` (the money). The list to buy from: [`docs/parts-list.csv`](../../parts-list.csv).
Build it: [`build.md`](../2026-12-24-cad-sensor-mounts/build.md), [cut files, saw list, layouts](../2026-12-24-cad-sensor-mounts/make/README.md), [tests](../2026-12-24-cad-sensor-mounts/tests.md).

## What changed

- **Balance:** a stiff foam block, 125 mm deep, fills the front of the cargo box. Without it: 1.19. With 5 kg put on top of it: about 1.26, so nothing goes there. It is hollow, with a rib in the middle and a sheet on top, so that a bag put down on it does not break it ([sums](stool_and_block.py)). It leaves 231 x 256 mm for food, so that a 9 in meal box lies flat. The battery is the 15 Ah one, further back.
- **Frame:** one kind of rail, ten 1 m bars, sawn by hand. The front post goes down through the floor and is screwed straight into two cross rails; so is the rear mast. The square tube, five foot plates and the camera plate are gone.
- **Mast:** one 20 x 20 rail, two screws. Pressing the stop button with 200 N bends it to an eighth of its strength; the same from the side is 1.3 times to yield and tips a free cart first ([sums](post_and_mast.py)).
- **Brakes:** as before, but drawn the way their maker's drawing shows: own screws into a threaded plate, hub filed and put on first. Four brake resistors, not two, so that one loose wire does not swing the cart, and relay K12, with all their wires in the [wire list](../2026-12-24-whole-cart-check/sims/wiring/wire_list.csv).
- **The stop button faces up,** 0.655 m high: a slap pushes the cart down. Facing left, a hard slap could tip the empty cart (200 N for a tenth of a second, simulated). The switch panel is printed now, not sawn.
- **Room for hands and wires** in the electronics box: the relays, the RoboClaw and the boards moved apart, the lid got a drawing, and its fan sits outside on the wall.
- **Stop loop in two cables:** the two halves that must never touch no longer share one. The motor commands go over a serial link with an isolator, as the RoboClaw's maker advises, not over USB.
- **Plates:** all from one 1/8 in and one 1/4 in sheet, straight cuts and round holes, with printable layouts. The bearing plates of a side are drilled as one stack.
- **The three circuit boards** have the sizes and holes of Electrical's own files (30 Dec): control 100 x 100, brakes 100 x 94 with a capacitor that stands 64 mm high, radio stop 90 x 62. The box's insides moved for them. The wiring goes to electrical for review; tray and lid are cut last.
- **Weight:** the wires of K12 and of the second resistors added 0.14 kg, the real boards and a published weight of the fuse block 0.1, and the brakes fell to 1.98. So the foam block became hollow (0.10 kg), and the 2D LiDAR's stool stands on two screws in the front rail instead of three, without a rail and two brackets of its own (0.10 kg). A last check of all weights then gave 20.57. With what the shops really sell the foam strip is 29 g heavier and the wires 20 g, the large washers 19 g lighter; hollow curb-sensor blocks (26 g) keep the brakes at 2.00.
- **Places** for the GPS board and the borrowed Jetson (the cart drives and stops without it).
- **Not bought in this build:** camera, headlights, rear light. The camera's place stays free.

**Different from the parts group's list, paid inside it:** the SSI box (+17.16) instead of the Sterilite, which is 222 mm wide inside at the floor, too narrow for a 9 in meal box, and heavy enough to put the brakes under 2; a second corrugated sheet instead of HDPE (-6.17); a cheaper roll of ASA (-6.00). Together +4.99.

## Four driven wheels later: what would be thrown away

On hold (Jih). If it comes: both casters (41), the motor controller, which is too small for four motors (100), the two rails beside the casters and the floor sheet (10). **About 150 USD lost.** Frame, post, mast, box, anti-tip arms, stop circuit, brakes and both drive sides stay. It would add two more drive sides without brakes and a larger controller, about 435 USD and 2 kg: **about 3,700 in all, over the budget,** and the two brakes would be under 2.

## What is still a guess, worst first

| # | Guess | If it is wrong | Settled by |
| --- | --- | --- | --- |
| 1 | **The brakes hold 2.0 N.m,** their maker's word, and a highest value; they must be run in | anything under 2.0 misses the aim (1.9 allows 3.7 kg of food, 1.8 2.5); under 1.0 the full cart rolls on a ramp | test 0a, before any plate is cut |
| 2 | **The filed hub holds on the motor's shaft** | the drive side is drawn again | test 0a |
| 3 | **The motor's shaft stands a sideways skid**; its steel is published nowhere | a new axle, a new drive side | test 0 |
| 4 | **The radio stop exists on paper only** (Electrical, 30 Dec): it is to cover a lost signal while the cart drives itself. No radio, no ESP32 was tried | nobody may let it drive itself | Electrical, before the first drive by itself |
| 5 | **The casters weigh 1.0 kg each**; the shop gives no weight. A reseller prints 1.12 kg for one in its box, so it cannot be more (read 31 Dec) | up to **1.12 kg each** the brakes still hold 2.0 times; without the borrowed Jetson up to 1.22 | the scale, on the day they come. Heavier: leave the Jetson off, or the Tente 2470PJP150P52 (same holes, price only on request) |
| 6 | The rail's slot, bore and strength; the nuts and brackets that go with it. No maker's name, no figures | other rail or brackets (about 60 USD), before sawing | tests 2 and 2b |
| 7 | The anti-tip wheels, sawn by us: 179 kg standing by our sum, no rating | they crack in the first real shove | press one in the vice; test 14 |
| 8 | The three circuit boards and the wiring: go to electrical for review; some part shapes guessed. Tray, lid and switch panel are cut last. **A warm cart may not start again when its battery is below about 12.4 V:** warm relays need more voltage (three better diodes are in, 0.5 V gained) | it stands until it cools or is charged: it fails on the safe side | the bench, `wiring.md` section 9 |
| 9 | **Slab edges on the route,** nobody has measured them | over 20 mm the cart gets stuck, more often if it meets them askew or slowly ([study](tipping_and_edges.md)) | an hour with a ruler |
| 9b | **How hard people push or lean on it** | a steady 60 to 85 N (6 to 9 kg) sideways at the box's rim tips it ([study](tipping_and_edges.md)) | a person beside it, the label "do not lean, sit or climb" |
| 10 | The GPS antenna's size, holes and bands | another antenna, 78 USD | when it comes |
| 11 | The foam block stays in the box, nothing on top of it | tipping 1.19 or 1.26 instead of 1.62 | the words on it, and a look before each drive |
| 12 | 582 USD come from shop pages stored before 30 Dec, 22 are a guess | the 117 left cover a small rise, not a big surprise: stronger brakes, if test 0a asks for them, are about 325 more and would go over | the orders |
| 13 | The stop's soft start, capacitor C1. If it fails, brakes and resistors act together: 3.1 to 4.4 m/s2 on the flat, by how heavy the motors' insides turn, and badly placed food tips it from 4.35. Close: the small front wheels must catch it | a pitch forward onto the small wheels | test 13, and the Pi times every stop |

## 31 December: near sensors at the back

Jih, 31 Dec: ultrasonic sensors at the back, so that the cart does not back into something. Two DFRobot SEN0591 look straight back from under the rear top rail, 352 mm up, 150 mm left and right of the middle; one small converter beside the Raspberry Pi. 52 USD with a small fuse, and 1 USD of screws. None at the sides: in simulation two more there changed nothing for people, and there is no weight left for them. They miss drop-offs, somebody sitting on the ground close behind, and perhaps a thick coat ([test 7b](../2026-12-24-cad-sensor-mounts/tests.md)).

- **Room for them, 109 g:** a 36.5 mm hole in each front arm, each of their webs, the three plates behind the 3D LiDAR, the stop button's shelf and the GPS plate. Same hole saw as the drive plates. Finite elements before and after: front arm 1.44 to 1.39 times its limit (one arm alone, wheel pushed up and in with 800 N), lidar plates 7.0 to 6.7 and 0.06 mm softer at 50 N. Thrown out: a second hole in the arms (2.2 times weaker), any hole in the drive plates (12 to 18 % softer).
- **They weigh 88 g with holders, converter and cable if one sensor is 22 g: a guess from its size.** Up to 40 g each fits since the twelve screws below are gone.
- **The money does not cover everything:** if the curb sensors fail in the sun, their fallback for two places (136 USD) fits only while the third one, below, is not bought: 12 USD would be left, and 19 USD too little with it. With three places the fallback would cost about 204 USD: 56 over. So the sun test comes first, and the third sensor is bought after it.

## 31 December: twelve screws fewer

Asked for by the team, decided by Jih. 177 screws were drawn then, 189 before; 36 g and 3 USD less. Nothing on brakes, wheels, motors, casters, catch wheels or the stop button changed.

| Gone | Why it can go |
| --- | --- |
| 8 on the four brake resistors | **the bought part has two ears, not four:** the maker's drawing of the 25 and 50 W sizes shows two holes, at opposite corners. The old drawing had four. Cooling: it takes 14 W with no metal behind it at all; long creep gives 0.3 W in each, being towed at 1 m/s about 19, and then the 1/4 in plate has to carry it off: two screws and heat paste, and no long towing with the motors dead and the brakes held open |
| 2 on the floor, on the side rails | they stood 30 mm from two of the tray's screws, which clamp the same floor to the same rail |
| 2 on the 3D LiDAR's side plates, the middle one of three on the post | 50 N on the LiDAR gives up to about 70 N on a screw that is left, and one starts to slip at about 750 N; by strength simulation the side plates stay 8.5 times under their limit, and the LiDAR moves 0.39 mm instead of 0.38 |

Also new: [test 16](../2026-12-24-cad-sensor-mounts/tests.md), slowly backwards, to compare drive wheels at the rear for a second version.

## 31 December: attacked again and again, and made lighter

Asked for by Jih. Agents who had built none of it attacked the build, the strength, the wires, the shopping list, daily use and the place of every part; [what they found](review.md#the-attack-rounds-of-31-december). In short:

| | Morning of 31 Dec | After |
| --- | --- | --- |
| Parts drawn | 545 | 518 |
| Screws | 177 | 167 |
| Build steps after sawing | 10 | 9 |
| Weight | 20.53 kg | 20.32 kg |
| Brakes, full cart on 1:12 | 2.00, 44 g to spare | 2.02, 0.25 kg to spare |
| Tipping | 1.62 | 1.63 |
| Price | 3,407 USD | 3,383 USD |

- **Three curb sensors: two look 18 degrees outward, a third one straight ahead in the middle.** A draft, for a test. Two looking straight ahead let a tyre go over a kerb met at 10 degrees or less; two turned outward drove into 32 of 180 simulated holes in the casters' track. The third one sits on the front of the 2D LiDAR's stool: no bracket, no M5 screw. It costs 31 USD (22.95 the board, 8.35 a pack of leads) and 14 g by sums. **This changes when the cart stops, and no program reads the third one yet** ([what is missing](../../../cart_sensors/docs/curb-sensors.md)).
- **Gone:** two of four battery stops (the front post is the front one) and the long holes they could slide in, four corner brackets, two rear floor screws, two stops behind the foam block, eight small sleeves, one splash cover, edge trim and rubber rings that did not fit our sheet, one length each of M3, M5 and M6 screw.
- **New:** a thin washer under every sleeve that would have stood on a rail's slot, washers under the wheels' screws, air windows in the Pi's cover, 30 mm cut off the lower part of each drive plate.

## Choices taken on the safe side, to be overruled

- **On day one the radio stop holds up all driving,** by hand too: its contact sits in the stop loop. Until its board exists, a marked bridge between wires 40 and 41 closes the loop, on the bench and for a person driving with the gamepad ([D-036](../../../log/DECISIONS.md)), never for the cart driving itself.
- With a dead battery the brakes stay locked: one person lifts the front by a rope on both ends of the bumper bar, about 9 kg, a second one holds the rim, and it rolls on its casters; not tried.
- **No gap for a finger beside the turning tyres:** a soft strip on the rail (3 mm left), the front arms and the switch panel cut back to 25 mm, and a ring of corrugated sheet inside each wheel over its openings. The GPS plate moved 30 mm to the right, clear of a hand on the stop button.
- The bumper bar may dent against a post (114 of 110 MPa on paper): it is the part meant to give, an offcut replaces it.
- The metal plates are cut on the university's waterjet, free (Jih, 30 Dec). [Files and what to finish by hand](../2026-12-24-cad-sensor-mounts/make/README.md#plates-on-the-waterjet). The team runs it. The band saw files stay as the fallback; both ways use the same two sheets.
- First orders, because they may run out: **both brakes at once, from the China warehouse by express (none left in the US on 31 Dec)**, relay K1 (3, then 14 weeks), the stop button (124, no longer made), the yellow lamp (6), the surge parts MOV1 (7) and TH1 (19), the main switch (5), the 3D LiDAR only after a written yes that it is in stock. Pololu shows no stock for the three converters and the pin housings: ask for a shipping date.

**One thing the drawing cannot promise:** a cart that finishes its trips. In the 24 Dec simulation (1,500 trips, something wrong with the cart in each, same trips for both) this cart fails as often as the one before: 12.2 and 12.1 %; tipped or rolled away in 17 and 16. So the redraw made it no worse and no better. The frozen exam of the whole campus trip still has to judge it. [What tips it, what it gets stuck on](tipping_and_edges.md).

## How it was checked

`cad/src/check_all.py`: 518 parts, none inside another; every cut file read back; a hex key reaches 159 of 167 screws in the build order (the other eight have no head drawn: four on the 3D LiDAR, put in on the desk, four behind the foam block); every rail fits on ten bars and every plate on its sheet; battery, lid and tray come out; what can be adjusted was moved and touches nothing. `tools/check_cart.py`: wiring, lists, weight, tipping, brakes, power, money, program tests. [`review.md`](review.md): what other agents found when they tried to break it, round by round.
