# Anti-tip wheels and the frame 30 mm forward (package S30)

**Superseded in part by the ninth CAD round ([`../2026-12-25-cad-round-9/`](../2026-12-25-cad-round-9/README.md)): another wheel, a web and a cleat behind each arm, other strength numbers. The geometry and the reasons below still hold.**

**Simulation and drawing only. Provisional (D-031). Nothing made, bought or tested.** The numbers below are those after the second check (last section).

The mechanical review of 25 Dec asked for package S30: the frame 30 mm further forward on the drive axle, and two small free wheels ahead of the drive
wheels that catch the cart when it pitches forward. This is what the CAD team drew, what did not fit as asked, and what the sums say.
To change it: [`cad/CHANGE-IT.md`](../../../cad/CHANGE-IT.md). To build and test it: step 10 of [`build.md`](../2026-12-24-cad-sensor-mounts/build.md), tests 14 and 15 of [`tests.md`](../2026-12-24-cad-sensor-mounts/tests.md).

## What is drawn

All x from the drive axle, forward positive, metres.

| | Asked | Drawn | Why different |
| --- | --- | --- | --- |
| Frame | -0.440 to +0.160 | the same | |
| Caster pins | x -0.360, y +-0.155 | the same | |
| Bucket | -0.420 to -0.020 | the same | |
| Mast | -0.450 | -0.4532 | it stands behind the rear upright on its foot plates, as before; 30 mm forward of where it was |
| Battery centre | -0.050 | the same | |
| Everything else on the frame | +0.030 | +0.030, **but the switch panel stays** | 30 mm forward its lower edge would stand 1.8 mm beside the top of the right tyre. It is still on the right lower rail, 14.4 mm from the tyre |
| Anti-tip wheels | 50 x 20 mm, axle x +0.230, y +-0.170, z 0.057 | 50.8 x 20.6 mm (2 x 13/16 in), **x +0.216, y +-0.182**, z 0.0574 | x: 14 mm back, so that the foam leads the wheels by its whole 15 mm. y: a flat arm lies on the rail's outer face (y 0.200); jam nut, washers and the wheel's 23.4 mm hub put the wheel's middle at 0.182. For 0.170 the arm must be bent or spaced |
| Air under them | 32 mm | 32.0 mm | they touch at 8.6 degrees nose-down (8.1 with the wheels at 0.230) |
| Arm | 6.35 mm 6061, from the front lower rail, about 420 N | one flat water-jet plate a side on the **side** lower rail's front end, 4 x M5 x 14 into slot nuts, wedge washers | the side rail's slot runs the right way for a flat plate; the front cross rail would need an angle |
| Bumper | soft foam meets an ankle first | foam on a new 400 mm rail between the two arms, its face at x 0.2565, z 0.092 to 0.112 | it leads the wheels, the arms and the bar by 15 mm |
| Envelope length | 0.760 | 0.760 (759.7 drawn) | was 0.680. Inside 0.680 the review found only a quarter to half of the gain |
| Mass | under 22.0 kg | 21.93 kg (`tools/placement_search.py`: body 18.87) | was 21.20. Arms 2 x 140 g, wheels 2 x 55 g, bar, foam and hardware: 0.76 kg; foam on the front rail and 14 g of drive plate gone |

The wheel is an [Alco AL-87501](https://www.alcosales.com/products/87501.asp): soft rubber on a hard rubber core, plain 5/16 in bore, 80 lb, $4.74 (page read 25 Dec 2026). Also read: Apollo 88412 (80 lb, sold by eight),
[Zoro 40L516](https://www.zoro.com/zoro-select-caster-wheel-polyurethane-2-in-330-lb-40l516/i/G8525842) (330 lb, $29.59, 1-1/4 in wide, hub 1-3/8 in, 5/16 in bore: it does fit, see the last section).

## The arm's strength, by hand (`cad run src/anti_tip.py`)

420 N upward on one wheel. Assumed: 5 N.m on each M5, so 5,000 N of clamp; friction 0.15 between plate and rail; 6061-T6 yields at 275 MPa.

| | Load | Limit | Factor |
| --- | --- | --- | --- |
| Front rail screw, shear from the moment and the direct load | 596 N | 750 N before the plate slips | **1.26** |
| The slot's lip, if it has slipped and bears | | | 3.0 |
| Screw pulled out of its slot nut (the wheel is 18 mm inboard of the arm) | 223 N | | large |
| Arm, bending in its own plane | 14 MPa | 275 | 20 |
| Arm bent sideways by 0.6 of the load (the wheel grips sideways), one arm alone, through the window's legs | 128 MPa | 275 | 2.15 |
| Axle bolt, 5/16 in grade 5, bending | 155 MPa | 634 | 4.1 |
| The wheel itself | 420 N | rated 356 N rolling | **0.85** |

## Strength study (linear static, CalculiX; files in [`fea/`](fea/))

A first-pass check, not a certification. No pictures: the machine has no display.

| Case | Peak stress | Factor on yield | Moves |
| --- | --- | --- | --- |
| 420 N up, the four screw holes held | 48.9 MPa at the window's front corner | 5.6 | 0.21 mm |
| 420 N up and 252 N sideways, **one arm alone**, bonded to a piece of rail | 414 MPa reported, at the edge of the bonded joint (a peak that kind of joint makes) | **0.66 as reported: it yields there** | 7.6 mm |
| the same on both arms with the bar between them (bar ends bonded: stiffer than its one real screw) | 103 MPa, beside the bar's end | 2.7 | 0.77 mm |

So the bar is not only the bumper's holder: **without it one arm bends sideways at about its design load.** `build.md` says never to drive without it.

## What the checks say (`cad run src/checks.py`, all pass)

- 536 parts, none inside another. Envelope 759.7 x 554.0 x 867.7 mm.
- Air round turning parts: drive tyres 5.1 mm (to the lower rails), anti-tip wheels 6.4 mm (to their own arm), casters 15.9 mm at any of 12 swivel angles.
- Foot of a 1:12 ramp, driving up: 14.2 mm under the anti-tip wheels, 28.0 under arm, bar and foam (8 wanted). A 150 mm kerb face: the foam meets it first.
- Ground clearance under parts that do not roll: 46.4 mm, under the arms (was 65.7; 40 wanted).
- 2D LiDAR: its plane at 300 mm is 95 mm above the arms. Curb sensors: the nearest point of arm, wheel, bar or foam is 28.9 degrees off the beam's axis, the beam's half-width 13.5. Camera: 26.8 degrees clear.
  3D LiDAR: it does see the arms and the bar; every such point is inside the footprint, which the software drops.
- Switch panel: nothing in a 100 mm reach in front of it; 113 mm to the right arm.
- Wiring (`tools/placement_eval.py`): every run within its limit; tightest the right curb sensor to the Pi, 0.44 of 0.50 m.
- Tipping (`tools/gen_model.py`): braking that lifts the casters 4.74 m/s2 empty, 4.59 loaded, 3.76 loaded down 1:12 (3.3 wanted); badly placed cargo down 1:12 2.54, which is 1.15 times max_decel (aim 1.5).
  A push on the mast at 0.70 m: 38 N lifts the casters, 86 N takes it over the anti-tip wheels (46 and 98 N with 2.5 kg in the bucket).
- Power (`tools/power_budget.py`): flat day 95.6 W, 2.4 h; worst case 28.1 A of 30.

## What the simulators should copy

`params/cart.yaml`: `anti_tip` (axle x 0.216, y +-0.182, wheel radius 0.0254, width 0.0206, 32 mm air, mass 0.055 each, friction 0.8 chosen), footprint x -0.5035 to 0.2565, half width 0.277,
body 18.87 kg at [-0.115, 0, 0.281], whole cart 21.93 kg at [-0.123, 0, 0.255], caster pins x -0.360, every sensor +0.030. `cart.json` carries the block since this round; Unity's `CartBuilder` does not build the wheels yet.

## Open doubts, worst first

1. **The wheel is too weak for the event it is there for.** Rated 356 N rolling; a shove that nearly tips the cart gives about 550 to 1,000 N on each wheel for an instant (below). The Zoro 40L516 (1,468 N) would do, and needs about 0.2 kg.
2. **Mass: 21.93 of 22.0 kg, and nothing is weighed.** The two casters are guessed at 0.7 kg each; a steel 6 in one may well be over 1 kg, and then the cart is over the limit already. Weigh one caster first. The team then decides on 22.0.
3. The front rail screw slips at about 530 N on one wheel (torque and friction assumed). After that the slot's lip holds, 1.6 times at 800 N, on assumed lip strength. A bolt right through the arm and the rail would settle it.
4. One arm alone yields sideways. The bar's single M5 into a tapped rail end on each side makes them a frame, and that joint is not in the study as a screw.
5. The wheels at x 0.216 were not simulated: the review's trips had them at 0.230 (and, for another cart, 0.200).
6. 0.760 m of length: nobody on the team has agreed to it.
7. y 0.182 instead of 0.170, and the switch panel not moved with the frame: both checked, both fine.

## What the second check found

Done on 25 Dec by a session that had not built it. Hand sums, a flat model and drawings only.

**Redone from the geometry, and agreeing:** 21.93 kg; centre of mass x -0.123, z 0.255; 74 N on each drive wheel, 33 N on each caster (empty); casters lift at 38 N on the mast; braking tip 4.74 m/s2 level, 3.76 loaded down 1:12; ramp foot 13.0 mm (14.2 now).
Rails, plates, floor and screws measured in the CAD add up to the weights in `placement_search.py`.

**Is 420 N the right number? No, not for a hard catch.** It is 1.6 times the loaded cart's weight, a standing load. `nose_down.py` lets the cart fall onto the wheels (stiffness guessed at 100 to 400 N/mm, both wheels sharing):

| Event | On each wheel |
| --- | --- |
| all wheels locked from 0.60 m/s, also down 1:12 with 5 kg | 0: it pitches 4.9 degrees and falls back |
| the same from 0.85 m/s down 1:12 | 160 to 300 N |
| nose lifted 8 degrees and dropped | 0: the drive tyres take it |
| shove on the mast that pitches it to 13 degrees | 290 to 520 N |
| the hardest shove it survives | 560 to 1,000 N; landing on one wheel first: more, not worked out |

So `peak_load_n: 800` stands beside the 420 N in `components.yaml`, and `checks.py` now also asks that the metal holds at 800: slot lip 1.6, one arm sideways 1.13, axle bolt 2.2. The screws' grip (0.66) and the wheel (0.45) do not reach it; the check reports both and does not fail on them.

**Fixed:**
- Wheels 14 mm back: the foam leads everything hard by 15 mm (was 1.1), and `checks.py` holds it there. Cost: 86 N instead of 91 to push the cart over. The front screw gains (1.14 to 1.26). The arm slopes back under the bar. Strength study redone.
- Wrong text: caster load in test 14 (39.7 N is with 2.5 kg in the bucket; empty it is 33), "40L516 too wide beside the tyre" (it is never beside the tyre), the wheel's core, sideways tip 40.6 degrees, not 39.9.
- `drive_side.png` drawn again.

**Not fixed, on purpose:** the stronger wheel (at a guessed 0.15 kg each the cart is about 22.1 kg, over the limit) and the mass margin. No small, sure cut was found: a thinner tube under the front post would be crushed by its own screws, 3/16 in arms bend, a thinner floor sags under the battery. The next thing to look at is a lighter 20 x 20 rail from the same maker; its data could not be read here.

**Can beginners build it?** On the drawing, yes: a hex key and a 1/2 in wrench reach every new screw and nut, each hole has its nut or tapped end, the battery comes out the way `build.md` says with the bucket on, and nothing stands within 100 mm in front of the switch panel, which is below the bucket. Wires: every run inside its limit.
