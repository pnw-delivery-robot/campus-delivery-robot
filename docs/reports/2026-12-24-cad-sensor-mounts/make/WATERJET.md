# At the waterjet: one page for whoever runs it

For the cart of 31 December 2026. Provisional: nothing has been cut yet. Only somebody the lab has trained on the machine runs it. **There is no money for a second sheet.**

**1. The files, in this order**

| When | File | Cut | Sheet | Size of all its cuts, on the screen |
| --- | --- | --- | --- | --- |
| Visit 1 | [`waterjet_1_4_sheet.dxf`](waterjet_1_4_sheet.dxf) | layer CUT_FIRST: test piece, **stop and measure,** then the drive plate | 6061-T6, 1/4 in (6.35 mm), 12 x 24 in | 273.0 x 535.5 mm |
| Visit 1 | [`waterjet_1_8_sheet.dxf`](waterjet_1_8_sheet.dxf) | layer CUT_FIRST: spare brake plate, **stop and measure,** then one motor, brake and outer plate | 6061-T6, 1/8 in (3.18 mm), 12 x 24 in | 271.0 x 564.7 mm |
| Visit 2 | the same two | layer CUT: everything else | the same two sheets | |

The files are in **millimetres** and hold cuts only. Names and colours are in the pictures: [1/8 in](waterjet_1_8_sheet.svg), [1/4 in](waterjet_1_4_sheet.svg). Red is visit 1.

**2. Check on the machine first.** We assume an OMAX GlobalMAX 1530, from the university's page.

- **Units.** Its program may read a DXF as inches. The size on the screen must be the one in the table.
- **Width of the jet.** The lines are the plates' own edges: the path goes half the jet's width outside an outline and inside a hole. We assumed 0.76 mm; enter what the machine's own test cut gives.
- **Clamps.** 15 mm are free all round, little (another university's shop asks for 19). Not enough: weigh or screw the sheet down in the waste. Move the head round the sheet with the jet off: it must clear every clamp.

**3. Every cut.** Holes first, outlines last. Start in waste, never in a 3 mm strip between two plates. Tab each 36.5 mm disc, or stop and take it out: loose, it can tip up into the nozzle. Small plates get a tab too. Slow, fine cutting for the 1/4 in sheet. The smallest hole is 2.5 mm.

**4. Stop and measure** (bring a caliper, a motor, a brake and a bearing block)

- **Test piece:** 110.0 x 50.0 mm, holes 36.5, 8.2, 6.4, 5.3, 4.5 and 3.4 mm, on both faces. Within 0.2 mm: go on. Otherwise correct the jet's width and cut the next piece only then. The motor's 36.0 mm gearbox must slip through the large hole; file the tab's stub first.
- **Spare brake plate:** lay the bearing block on it, then the brake. In every hole of theirs you see a whole small hole with an even ring round it. An uneven ring: **stop,** the bought part is not as drawn, and the file must change.

**5. After visit 1: STOP.** Write down which corner of each sheet was zero, mark it, and mark each plate with its name and LEFT or RIGHT ([`plates.html`](plates.html)). Visit 2 waits until one drive side is built and its motor shaft has passed [test 0](../tests.md#0-is-the-motors-shaft-strong-enough-one-motor-before-cutting-the-second-side). Then set zero at the same corner: 1 mm beside it does no harm.

**6. Stays hand work:** six M4 threads in each brake plate (cut 2.5 mm), four holes in each outer plate (cut 3.8 mm), all countersinks, and the 36.5 mm holes in the GPS plate and the stop button's shelf, which are not in the files. How: [by hand afterwards](README.md#plates-on-the-waterjet).

**Before visit 1:** tests [0a, 2, 2b and 9](../tests.md) have passed. **At home:** rinse, dry and brush every hole; the jet's sand ruins bearings and brakes.
