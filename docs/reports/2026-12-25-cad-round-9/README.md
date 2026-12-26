# Ninth CAD round: front wheels that hold a hard shove, a weight budget with sources, open placeholders

**Drawing, hand sums and a linear strength study only. Provisional (D-031). Nothing made, bought, weighed or tested.**
Parts were picked from makers' pages read on 25 Dec 2026; nothing was ordered and nobody was contacted.

## What changed and why

| What | Before | Now | Why |
| --- | --- | --- | --- |
| Anti-tip wheel | Alco AL-87501, soft rubber, rated 356 N rolling | Blickle PO 50/8G, nylon, 50 x 18 mm, 8 mm bore, 0.1 kg, **1,864 N standing**, 736 N rolling | a hard shove gives 560 to 1,000 N on one wheel for an instant |
| Its axle | 5/16 in bolt | M8 x 50 screw, class 10.9, clamped to the arm between two 24 mm washers | spreads the wheel's leverage over the plate |
| How an arm is held | 4 screws in the rail's slot, by friction; slipped at 530 N | the same 4 screws, plus a 1/8 in plate (web) across the frame's front, a bolted angle in the corner, a screw into the rail's tapped end and a block under a rear lug | nothing but the web's 4 slot screws relies on friction, and the slot's lip backs those |
| One arm alone, sideways | yielded at about the load | holds (below) | the bar between the arms is no longer needed for strength; it carries the foam |
| Casters | Zoro 406P71, weight guessed 0.7 kg | Blickle LKPA-POA 150G, nylon wheel, **0.8 kg published**, plate 90 x 66, holes 75 x 45 | a published weight and bolt pattern. **Open decision 1** |
| Bucket | a box guessed at 1.0 kg, 250 high | Utz EUROWAVE 400 x 300 x 220, 0.81 kg, 19.4 L inside | a real box with a published weight |
| Bucket's two angles | 3/4 x 1/8 in | 3/4 x 1/16 in | 5.8 kg at a 3 g bump: 52 MPa of 241, 0.6 mm of sag (was 28 MPa, 0.33 mm) |
| Rear mast | 20 x 40 rail | 20 x 20 rail | antenna and E-stop only: a 200 N slap on the button gives about 80 MPa and 3 mm; about 38 Hz by hand |
| Floor | 3/16 in HDPE | 1/8 in HDPE, two windows under the tray | the battery stands over two cross rails, the tray on the caster rails and the rib |
| Tray | 1/8 in HDPE | 4 mm corrugated polypropylene | carries about 1 kg, lies on the floor's rib; knife-cut |
| GPS plate | two screws | one centre screw into the 20 x 20 mast's end | the mast is narrower |
| Electrical's boxes | K4, K5, K8, watch board, two big converters | K9, control board, bigger brake board, minus bar, D1, three small converters (two in front beside the Pi) | their request of this round; minus bar and D1 2 mm further in than asked (the lid) |
| parts.csv | no links | link and price where a page was read | asked |

## Strength of one arm alone, 800 N up with 480 N sideways at its wheel

By hand (`cad run src/anti_tip.py`, and `cad run src/checks.py` fails under 1.5):

| Part or joint | Factor |
| --- | --- |
| M8 axle screw, bent | 1.98 (the least) |
| web's four slot screws before one slips (5 kN preload and friction 0.15 assumed) | 2.11; the slot's lip after a slip 5.1 |
| screw in the rail's tapped end, shear | 2.47; bearing in the web 3.1 |
| cleat's leg, bent | 2.6 |
| arm between web and wheel | 2.68 |
| cleat screws | 4.9 shear, 9.0 pulled |
| block screw 11, web in its plane 17 | |
| wheel: standing rating over 800 N | **2.33** (asked 1.4). Rolling rating over 800 N: 0.92 |

Linear study, 3 mm mesh, every touching face bonded, 6061-T6 at 275 MPa (`fea/`, studies and result summaries):

| Case | Arm | Web | Cleat |
| --- | --- | --- | --- |
| up only | 3.7 | 19 | 3.8 |
| up and outwards | 3.5 | 5.6 | 2.4 |
| up and inwards (worst) | 1.35 at one node, **1.59** 4 mm away | 3.7 | 1.05 at the same node, **1.59** away |
| arm with no web, up and outwards | 1.0 | | |

**Not reached:** in the worst case the peak node, on the edge where arm and cleat are glued together in the model, is under 1.5 (1.35 and 1.05). Such an edge
has no true value in this kind of study; everything 4 mm away is at 1.59. A real bolted cleat is softer than glue. So: 1.5 by hand everywhere, 1.5 in the study
except at that corner. The first two cases were run before the wheel moved 2 mm inwards for its washer; the worst case was run again after. Not studied: fatigue,
impact, the rail's thin slot walls under the tapped end screw, the nylon wheel at a sharp edge.

## Weight

| | Before | Now | How known now |
| --- | --- | --- | --- |
| Two casters | 1.40 | 1.60 | published (was a guess) |
| Anti-tip set | 0.76 | 1.41 | CAD volume; wheels published |
| Floor | 0.97 | 0.54 | CAD volume |
| Tray | 0.24 | 0.06 | area x sellers' 750 g/m2 |
| Rear mast | 0.56 | 0.32 | published kg/m |
| Bucket | 1.00 | 0.81 | published (was a guess) |
| Bucket's angles | 0.23 | 0.12 | CAD volume |
| Screws, nuts, washers | 0.95 | 0.99 | counted from the CAD at steel's density, bracket screws and slot nuts added (was a guess) |
| Wiring | 0.80 | 0.95 | Electrical's wire list, 0.85, plus terminals and clamps |
| Electrical's boxes on the deck | 3.84 | 3.90 | their figures |
| Everything else | 11.18 | 11.18 | unchanged |
| **Cart** | **21.93** | **21.88** | limit 22.0 |

**21.0 kg is not reached.** The honest corrections added 1.1 kg (casters, stronger front wheels, screws, wiring, Electrical's parts); the design changes took
1.15 kg off. With the rubber-tyred caster the cart is 22.28 kg.

The whole budget, heaviest first: P published, C from the CAD's volume or length, G guess.

| Item | kg |
| --- | --- |
| 20 x 20 rail, 5.61 m (C, 0.5 kg/m published) | 2.81 |
| battery (P) | 2.40 |
| 2 drive wheels (P, goBILDA) | 1.66 |
| 2 casters (P) | 1.60 |
| anti-tip set (C; wheels P) | 1.41 |
| drive plates, tie rails, blocks, spacers, collars (C) | 1.12 |
| 2 gearmotors (P) | 1.00 |
| screws, nuts, washers (C and G) | 0.99 |
| wiring (C and G) | 0.95 |
| 3D LiDAR (P), its post and plates (C) | 0.90 |
| 2 brakes (P, 0.4 kg each) and printed covers (C) | 0.82 |
| bucket (P) | 0.81 |
| LiDAR, camera, curb sensors, IMU (P), lights (G), prints (C) | 0.61 |
| floor (C); 36 corner brackets (P, 15 g) | 0.54 each |
| tube at the post's foot (C) | 0.41 |
| mast (C) | 0.32 |
| E-stop box (G) and plate; antenna (P) and plate; switch panel (C and G) | 0.25, 0.24, 0.23 |
| contactor, lid and fan (G), fuse block (P), Jetson (P, 0.175), brake board, battery stops, bucket angles, 24 V converter | 0.19 to 0.11 |
| relays K2, K3, K9, K6, Pi, mast plates, control board, minus bar | 0.09 to 0.08 each |
| RoboClaw (P, 62 g), tray, brake resistors, fuse holders, small parts | 0.06 and less |

Where another kilogram could come from, none drawn: a 0.4 kg/m rail of another maker (0.56 kg, its end bore and nuts unchecked); a lighter post foot for the
3D LiDAR (the post only just makes its stiffness goal, so no); fewer corner brackets (0.8 kg with their screws, needs a frame study).

## What the simulated cart sees (nothing simulated again)

| | Before | Now |
| --- | --- | --- |
| mass | 21.93 kg | 21.88 kg |
| centre of mass (cart) | x -0.123, z 0.255 | x -0.109, z 0.247 |
| footprint, length, width | unchanged | unchanged |
| weight on the driven wheels, empty | 0.69 | 0.73 |
| caster: pin y, width, mass, friction | 0.155, 0.030, 0.70, 0.9 | 0.1525, 0.032, 0.80, 0.4 |
| anti-tip wheel: y, radius, width, friction | 0.182, 0.0254, 0.0206, rubber | 0.1814, 0.025, 0.018, 0.4 |
| bucket rim | 0.638 | 0.607 |

By hand (`python tools/gen_model.py`), **forward tipping is worse, sideways better**:

| | Before | Now |
| --- | --- | --- |
| braking that lifts the casters: empty flat, loaded flat, loaded down 1:12 | 4.74, 4.59, 3.76 m/s2 | 4.34, 4.32, 3.49 |
| badly placed cargo, down 1:12 | 2.54 (1.15 x the brakes' most) | **2.25 (1.02 x; aim 1.5, fails at 1.0)** |
| push on the mast that lifts the casters / goes over the front wheels | 38 / 86 N | 34 / 83 N |
| side slope that tips it, empty / bad cargo | 36.2 / 28.5 degrees | 37.7 / 29.4 |

## Still open, worst first

1. **Forward tipping margin is nearly gone on paper** (1.02 with badly placed cargo down a ramp). The heavier arms sit in front, the weight saved was behind.
   The front wheels now hold what follows, but the cart lands on them sooner. `tools/placement_search.py` prefers the battery 80 mm further back, turned
   (driven-wheel share 0.69): not drawn, it moves straps, a cross rail and wires.
2. **Caster tyre: nylon or rubber (decision for the team).** Nylon (drawn) keeps the cart at 21.88 kg; rubber (LKPA-VPA 150G, same holes and height, 1.0 kg) is
   quieter and softer for the sensors and gives 22.28 kg. Caster friction in the params went from 0.9 to 0.4 with it and no trip was simulated again.
3. Weight margin is 0.12 kg with about 2.6 kg still guessed or estimated. Weigh the first parts.
4. The cleat's corner in the strength study (above). A pull test on one arm settles it: tests.md, 14.
5. Electrical's layout is drawn as boxes only: no holes for the two boards, the bar, D1 and the small converters; F1's holder, S2, the rear light's 19 mm
   hole, cable clamps, lid notches (40 x 15 each side) and a splash cover for the Pi and the two front converters are not drawn. The lid stays a draft.
   If the minus bar and D1 stay 2 mm further in, Electrical's `wire_list.py` table B needs their new places.
6. The tray is now a soft sheet over an 80 mm window each side: by hand about 0.1 mm of sag, on an assumed sheet stiffness. Press on it before trusting it.
7. Jetson: NVIDIA's text gives 103 x 90.5 x 34.77 mm and 0.175 kg but no hole positions (design files behind a login): held by straps. RoboClaw: the data
   sheet's 1.8 x 2.63 in pattern matches ours; still check on the board.
8. Not confirmed, as before: the front post's corner brackets, the brake's length, the corner bracket's leg, headlights (no product), E-stop box (0.19 kg guessed).
9. No price on Blickle's and Utz's pages: ask a dealer. Unity's cart still has no anti-tip wheels of its own.

---

# Tenth CAD round (26 Dec 2026): the review council's findings

> **Later the same day the project lead decided: rubber casters, limit 23.0 kg (D-032).** The cart is 22.51 kg and passes. Numbers at that weight: [`../2026-12-26-cad-round-10/`](../2026-12-26-cad-round-10/README.md). The weight section and open item 1 below are from before.

**Drawing, hand sums and automatic checks only. Provisional (D-031). Nothing made, bought, weighed or tested; nobody contacted.**
Everything above this line is the ninth round as it was written; where it differs from this section, this section is newer.

## The weight: the cart is over the limit on paper

| | Ninth round | Now | Why |
| --- | --- | --- | --- |
| Screws, nuts, washers | 0.99 | 1.07 | the floor's, tray's and D1's screws are drawn and counted now; the large washers under the bucket's angles; four more wedge washers |
| Electrical's second issue | | +0.05 | relay K11, temperature switch, third contact block, fuse F14 and its holder, more wire; the new E-stop box is 0.02 lighter |
| Two splash covers, rear light and its plate, three clips, light switch | | +0.11 | Electrical's open requests, drawn |
| **Cart, nylon casters** | **21.88** | **22.11** | **limit 22.0: over by 0.11 kg** |
| Cart, rubber casters | 22.28 | 22.51 | over by 0.51 kg |

`python tools/gen_model.py` now ends with `PARAM CHECK FAILED: mass 22.11 kg exceeds budget 22.0 kg` and exits 1. **The limit was not changed and the check was not edited.**
This is a decision for the project lead, together with the caster's tyre: take weight out (where: the list at the end of the ninth round's weight section), or set a new limit with its reasons.
Until then every tool that starts from that check says no, which is right.

## Finding by finding

| Finding | What was done | The check that fails on the old state |
| --- | --- | --- |
| B1: D1 stood on a tray screw | the tray's four screws are in tabs on the two 600 rails, outside the lid; D1 stands over the right 290 rail with its own M5 x 25 through tray and floor | every floor, tray, stop and D1 screw is a drawn solid in the fit check (`checks.py`, 635 parts, each pair) |
| B2: a tray hole ran into a strap slot | the same move; all cut-outs are counted | `check_all.py`, cut_files: each DXF is read back, its closed loops counted against the number meant, least material between two cut-outs 2 mm in metal and 3 mm in plastic. It found one more fault this round: 0.3 mm of floor beside a window's corner |
| B3: the antenna covered its plate's screw | plate first, antenna after, in the guide and in the build order | reach_and_order: a 6 mm driver, 100 mm long, must reach each of 208 screw heads past everything put on before it. It tests itself: with the old order it must fail, or the check is a fault |
| B4: mast 20 x 40 in the words, 20 x 20 in the drawing; screw counts | corrected; 10 screws on the front foot plate, 7 on each of the mast's, one on the GPS plate | `docs.py`: seven tables of the guide are written from the model, 13 single numbers are compared, 13 old phrases may not come back |
| B5: the floor does not fit a 12 x 24 in sheet; 3/16 | 1/8 in x 24 x 24 in everywhere | `sheets.py`: every piece laid on the sheets to buy with 3 mm gaps. 1/8 in aluminium needs three 12 x 12 in (not two), 1/4 in one 12 x 24 in |
| B6: computers, sensors and cables missing from parts.csv | 213 lines now; each drawn part belongs to a line and each line to a drawn part or to a named list of things not drawn | lists: both directions |
| Battery further back | **not done.** From about x -73 the front stops' washers land on the cross rail at the drive axle; the 25 mm that are free give 2.5 mm of centre of mass | |
| M3: a bucket angle's tab yields when the cart is lifted by the rim | a 20 x 2 mm steel washer under each of the four screws: it reaches the upright leg, so the tab is no longer a lever. The guide says where to lift | lifting: 2 g on the loaded cart, factor 1.5 asked. By hand 55 on the tab (washer yield 250 MPa assumed) and 16 on the bucket's floor (3 mm, 15 MPa assumed). The rim itself has no published figure |
| M4: M5 x 14 bottoms out | M5 x 12 on the drive plates and arms; casters M5 x 10 with one washer; floor and stops M5 x 8 | screw depth 3.5 to 5.5 mm (was up to 6.0): 123 screws, 3.6 to 5.5 |
| M5: test 12 pulled 98 N where 58 N tips the cart | the frame is clamped down first, and the test says why: 62 N sideways at the button tips the empty cart on paper (rigid, casters turned in) | the figure is compared with the model |
| Heights of camera, LiDAR, mast | a side view with 15 heights and the same numbers as a table, in step 6 | table from the model |
| Washer counts | wedge washers 87, all drawn; thin M5 washers 21 (four fewer than the review counted: the bucket's angles have large washers now) | compared |
| Tapping before electronics | a step 0 in the guide; the 600 rails and the 20 mm offcuts are in the tap list | |
| 13 mm wrenches, 208 mm of angle, sheets, sleeves, threadlock, heat paste, board fasteners, no F3 | in the lists | 208 and the sheets are compared |
| Part-threaded M8 for the anti-tip wheel | **answered, not changed.** The thin nut that clamps the arm sits 10 mm from the head, so the thread must reach there; the bending is greatest at that nut either way, and the 1.98 is worked out on the thread's root | |
| Jetson and RoboClaw over the tray's windows | the RoboClaw's four screws pass through metal sleeves in the tray; the Jetson is strapped (no hole positions published) | |
| Links and prices | carried from pages read on 24 and 25 Dec and from Electrical's list; none read again this round | |

## Electrical's requests, drawn

Holes in the tray for both boards, the minus bar, the Jetson's converter, the RoboClaw and D1, with room in the floor under each screw head; a notch low in each side of the lid; fuse F1's holder on the floor right of the battery with its strap slots; the light switch in the panel; the rear light on a small plate on the mast, 560 mm up; three cable clips on the mast; two splash covers of plastic; the second brake relay K11 on the brake board and the temperature switch on the control board (the boards' sizes and weights); the tie point of fuse F14 beside K1; the E-stop box XALK1786.
**The Raspberry Pi is turned a quarter:** its USB sockets face the cart's middle and the corner said to hold its Bluetooth antenna is 20 mm from any metal (`check_all.py`, pi_antenna). Which corner that is comes from pictures, not from the maker's drawing.
For Electrical's `wire_list.py`, table B: D1 is at y -115 (asked -124), F1 at (-100, -110), the Pi turned at (80, 110).

## Still open

1. **Weight: 22.11 kg against 22.0** (above), and the caster's tyre. Both for the project lead.
2. Not placed in the drawing: the GPS receiver board and the 3D LiDAR's USB-Ethernet adapter. They are lines in parts.csv.
3. Cable lengths and terminals wait for Electrical's last issue. Fourteen of 17 cable clips and the second clip row for the brake wires are words only.
4. Guesses in this round: D1's height (11 mm), the caster plate's thickness (4 mm: it decides the caster screws' length), hole positions of the Jetson's converter, the masses of the rear light, the E-stop box and the covers, the washer's and the bucket's strength.
5. Fuse holders F9 and F10 are in the wires, not drawn. The lid and both covers stay drafts.
6. Nothing was simulated again. The cart's centre of mass moved 1 mm.
