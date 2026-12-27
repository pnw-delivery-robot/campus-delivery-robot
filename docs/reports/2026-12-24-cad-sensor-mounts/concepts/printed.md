# Concept "printed": one ASA piece per sensor, metal foot

![Block model](printed.png)

Hand sums on a block model (`printed.py`); nothing built, tested or run through FEA. **No sensor or post is moved.** "Guess" has no source.

**Idea.** Five printed pieces; every tightened screw runs through a metal sleeve.
- **C1** (65 g): square tube, 3 mm walls; two M5 feet on the front rail, one on the deck.
- **Camera** (41 g): a T on the post's front, *above* the camera; two tabs hang down to its M4 holes, so its plug side stays free.
- **L2** (99 g): a neck on the post's *rear* face up to a disc behind the base, 3 mm off it on metal spacers.
- **Curb sensors** (28 g each): block with a 28 deg face, brass inserts, two M5 into the front rail.
- **Post foot, metal:** front angle, two corner brackets, an M5 up into the post's end, and a **30 x 30 x 3 aluminium tube** across the
  cart, bolted to both uprights and top-rail ends.

**Why the tube.** The post stands mid-way on a 360 mm rail, which twists. Its twist stiffness was not found; with our guess
(J 250 to 1,000 mm4) the L2 shakes at 5 to 10 Hz (the C1 turns at 10), moves 33 to 120 mm under 50 N and sags up to 0.30 mm. **Any concept
with only a foot on that rail has this problem.** The tube adds to the frame, so a person must agree.

**Load path.** C1, curb sensors: piece, sleeves, front rail (and deck). Camera, L2: piece, post, foot, tube, uprights.

**50 N at the sensor** (worse than 5 g, which is 11 N on the L2). Safety is against 9 MPa for ASA.

| Where | Sum (N.mm / mm3) | MPa | Safety |
| --- | --- | --- | --- |
| L2, disc on neck | 50 x 52 / 1,376 | 1.9 | 4.7 |
| Camera, all on one tab | 50 x 18 / 432 | 2.1 | 4.3 |
| C1, rear foot, ribs ignored | 67 x 10 / 256 | 2.6 | **3.4** (along the layers) |
| Curb block, root | 50 x 33 / 1,617 | 1.0 | 9 |
| Post at the foot | 50 x 415 / 742 | 28 | about 5 (145 MPa, typical) |
| Front angle slipping | 1,040 N against 2 x M5 x 5 kN x 0.15 = 1,500 N | | **1.4**, end screw not counted |

**L2 stiffness.** mm per N at 800 mm: post 0.046, neck 0.002, disc 0.011, tube 0.011, side frames 0.007, together 0.076. With 0.38 kg
moving: **about 30 Hz** (29.7), front-back and sideways. Sag at half stiffness: holder 0.075 + post 0.011 = **0.09 mm**. Joint give is not
included and makes both worse. The other mounts: under 0.01 mm.

**Mass and cost.** Printed 260 g, solid. Metal foot about 0.55 kg (guess). Cost guess: $30 spool plus $55 to $70 metal; no price read.

**Make, fit, level, remove.** Enclosed printer; all but the curb block need support. Drill the cross rail, tap three rail ends (assumes a
4.2 mm bore). Level the C1 with 0.1 mm shims under its feet, 0.08 deg a step. Off with hex keys, no other sensor touched: C1 3 x M5,
camera 2 x M5, L2 4 x M3 from behind, curb board 2 x M2.

**Two worst weaknesses.** (1) The L2 is barely stiff enough, and only with the tube. (2) Plastic near a hot L2: its base may reach 85 C and
ASA softens near 95 to 100 C (typical); screws carry heat past the 3 mm gap, so it may slowly tilt.

**Fails or might fail**
- **R20 (wish) fails:** $55 to $70 of metal against $25.
- **R5 fails if read literally:** all five pieces lie partly inside the L2's 96 deg view. View really lost: T and L2 holder none (the cart
  is behind them); C1 tube and curb blocks at most 5 mm past the cart's edge at deck height.
- R3, R4: exact in the model, not proven in print; only the C1 adjusts. R8: joint slip and frame corners not proven.
- R11: tabs cover about 25 % of the camera's back. R12: USB's place on the underside is unknown; the foot ends 11 mm below it.
- R15: no wedge-lock washers planned for M2 and M2.5. R19: edges not rounded yet.

**Checked in the model:** no overlaps except screws in their own holes; front at x 129; C1, camera and curb views clear; `cad model dfm` OK with
warnings, thinnest wall 3.0 mm (run as ABS, it has no ASA).
**Not checked:** rail twist and bore, deck material, L2 and C1 cable sides (L2 assumed sideways, which sets its holes), stress peaks,
sun-aged ASA, whether these sleeve lengths are sold.
