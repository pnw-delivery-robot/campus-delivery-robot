# The 5204 motor and its pillow blocks: numbers, fit, load (2026-12-24)

D-030 replaces the goBILDA 5203 of D-013 with the 5204 and gives each drive wheel a pillow block (a bearing in a mount
on the frame). This is what that changes in the design files, on paper. Nothing was bought, weighed or tried.

**In short.** The motor fits, and so does a pillow block up to 17 mm thick, with the wheels where they are. The cart gets
0.10 kg heavier. One pillow block between the motor and the wheel does **not** take the weight off the motor: the team
has to settle that before buying blocks (`log/BLOCKERS.md`).

## The motor's numbers

goBILDA's [product page](https://www.gobilda.com/5204-series-yellow-jacket-planetary-gear-motor-71-2-1-ratio-80mm-length-8mm-rex-shaft-84-rpm-3-3-5v-encoder/)
for 5204-8002-0071, its spec table and its drawing, read 2026-12-24:

| | 5204-8002-0071 | In the files before (5203) |
| --- | --- | --- |
| Price | $56.99 | $54.99 |
| Shaft | 8 mm REX: a rounded hexagon, 8 mm across, 7 mm flat to flat; 79.5 mm beyond the face on the drawing ("80 mm" in the table) | 24 mm |
| Body | 125.1 mm long without the shaft, 37.5 mm at its widest, gearbox 36 mm | 115 × 38 mm, a typical size |
| Weight | 501 g | 450 g, a typical weight |
| Stall torque, 12 V | 93.6 kg·cm = 9.18 N·m | the same |
| Stall current, 12 V | 9.2 A | the same |
| No-load speed, 12 V | 84 rpm | the same |
| No-load current, 12 V | 0.25 A | not in the files |

The [spec sheet](https://www.gobilda.com/content/spec_sheets/5204-8002-0071_spec_sheet.pdf) has the same figures and says the
shaft runs in two ball bearings inside the motor. Not published in either: how much sideways load the shaft takes, where
those bearings sit, the shaft's steel, and a continuous torque (the 2.29 N·m in `params/cart.yaml` stays a rule of thumb, 25 % of stall).

## Does it fit?

Yes, on paper, at the present track width (0.480 m). `cad/src/checks.py` now checks it (`drive_axle_mm`).

![Left drive wheel from the front](axle_fit.png)

| Left side, from the middle of the cart | mm |
| --- | --- |
| Motor's face, in line with the inside of the frame rail | 180 |
| Inside of the tyre | 210 |
| **Room between motor and tyre** | **30** |
| Plate that carries motor and block (placeholder) | 8 |
| Pillow block as drawn (placeholder) | 6 |
| **Left between block and tyre** | **16** |
| Thickest block that still leaves 5 mm of air | 17 |
| Shaft past the middle of the wheel | 19.5 |
| Between the backs of the two motors | 109.8 |

- Beside the rail there are only 10 mm, so the block hangs **under** the rail. The shaft is 85 mm below it.
- goBILDA's own blocks for this shaft, as examples and not a choice, are 6 mm (1603-0032-4008), 7 mm (1602-0032-4008,
  1605-0024-4008) and 16 mm thick (1614-0016-4008, two bearings). All fit; the last leaves 6 mm.
- The wheel is not chosen, so its hub is unknown. goBILDA's 1310-0016-4008 hub is 20 mm long, more than the 16 mm left:
  it would have to sit inside the wheel. A wheel whose hub sticks out over 16 mm on the inside does not fit as drawn.

## Does the block take the weight off the motor?

Not one block alone, by this hand estimate. The wheel sits outside the block, so the shaft works like a see-saw: the
ground pushes the wheel's end up, the block is the pivot, and the other end presses down on the motor's bearing.

| One block, wheel where it is | Force on the motor's bearing, as a share of the wheel's load |
| --- | --- |
| As drawn, block beside the motor | 2.3 to 4.5 times |
| Block as close to the tyre as it goes (5 mm) | 1.2 to 1.7 times |
| The same, and the motor moved 19.5 mm inward; the shaft then only reaches the wheel's middle | 0.7 to 0.9 times |

With D-030's 20 to 25 lb per wheel the first row is 47 to 111 lb on the motor's own bearing. `params/cart.yaml` gives 14 lb
(62 N) per drive wheel, level and loaded, standing still.

Assumed: a stiff shaft; a narrow block that lets the shaft tilt; the motor's front bearing 0 to 10 mm behind its face
(that is the range in the table); its second bearing ignored. Bumps and braking come on top. A 16 mm block with two bearings
resists some of the tilt; how much is not published.

Ways out, for Adrian, Ian and Hunter to choose from:

1. **Two blocks per wheel, both inside**, about 30 mm apart, with the motor moved inward. The blocks then carry the
   wheel (about 1.3 and 2.3 times its load) and the motor mostly turns it. Fits the present width, but the shaft then
   only reaches the wheel's middle, and three bearings on one shaft must line up well.
2. **A bearing on each side of the wheel**, which goBILDA's page shows as the sturdier way. Not with the present layout: the
   shaft ends 10.5 mm short of the tyre's outer side, and only 10 mm are left there inside the 0.560 m width limit.
3. **A separate axle on its own two bearings**, joined to the motor by a coupler. The motor carries nothing. More parts;
   not checked for room.

## What changed with the weight

| | Before | Now |
| --- | --- | --- |
| Body, without wheels and casters | 13.48 kg | 13.58 kg |
| Cart, empty | 16.88 kg | 16.98 kg |
| Weight on the driven wheels | 62 % | 62 % |
| Braking at which it starts to tip, loaded, down a 1:12 ramp | 4.92 m/s² | 4.92 m/s² (needs 3.75) |
| Worst-case battery current | 24.5 A of 30 A | 24.5 A of 30 A |
| Height above ground of the lowest fixed part | 70 mm | 70 mm |

The pillow blocks are not in the mass, since none is chosen; goBILDA's own weigh 8 to 24 g each. Adrian approves mass
changes. Checks run: `log/LOG.md`, 24 Dec.
