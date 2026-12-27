# The 5204 motor and its pillow blocks: numbers, fit, load (2026-12-24)

D-030 replaces the goBILDA 5203 of D-013 with the 5204 and holds each drive wheel with pillow blocks (a bearing in a mount
on the frame). This is what that changes in the design files, on paper. Nothing was bought, weighed or tried.

**In short.** The motor fits with **two** pillow blocks per wheel, both between the motor and the tyre, with the wheels
where they are. One block alone does not take the weight off the motor. The cart gets 0.10 kg heavier. This layout is a
first version, for the team to change in the CAD. Two things are not settled by it: whether the shaft survives hard
bumps, and which blocks to buy.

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

Yes, on paper, at the present track width (0.480 m). `cad/src/checks.py` checks it (`drive_axle_mm`).

![Left drive wheel from the front](axle_fit.png)

| Left side, from the middle of the cart | mm |
| --- | --- |
| Back of the motor | 35.4 |
| **Between the backs of the two motors** (chosen: at least 20, for their plugs) | **70.8** |
| Motor's face, moved 19.5 inward from the frame rail's inner side | 160.5 |
| Middle of the inner block, on the outside of the bracket's inner wall | 171.5 |
| Middle of the outer block, on the outside of the outer wall | 202 |
| **Air between the outer block and the tyre** (chosen: at least 5) | **5** |
| Inside of the tyre | 210 |
| End of the shaft, which is the middle of the wheel | 240 |
| **Shaft inside the wheel** (at least 20, the length of goBILDA's hub) | **30** |

- **The bracket** is one piece with two 8 mm walls and a top that bolts under the lower rail. Nothing of it, the blocks,
  the motor or the shaft is inside another part of the cart. 16.5 mm are free between the inner block and the outer wall.
- **The numbers to change** are in `params/components.yaml`: `power.pillow_blocks` (size, thickness, bore) and `drive_axle`
  (spacing, air to the tyre, bracket). The CAD follows. With the rest as it is, a block may be up to 16 mm thick, or the
  spacing up to 40 mm; both were tried and pass, with 20 mm of shaft left in the wheel.
- **Example blocks**, not a choice: goBILDA's 1603-0032-4008 is 6 mm thick, 1602-0032-4008 and 1605-0024-4008 are 7 mm,
  1614-0016-4008 is 16 mm with two bearings.
- **The hub** has to grip the shaft in the inner half of the wheel. goBILDA's 1310-0016-4008 is 20 mm long and 30.7 mm
  across, so it fits if the wheel is open that far on its inner side. The wheel is not chosen.

**Since the second CAD round (24 Dec) a flat plate replaces this bracket:** `cad/src/drive_mount.py`, `docs/reports/2026-12-24-cad-sensor-mounts/`. As first written:

Not drawn, for whoever designs the bracket: its screw holes, and how a screwdriver reaches the inner block, which sits
behind the outer wall. Drawn solid, a bracket is about 0.37 kg in aluminium, 0.74 kg for both. The mass list has 0.8 kg
for all brackets and fasteners of the cart, so it needs to be lighter or the list needs more.

## Why not one block?

The wheel sits outside the block, so the shaft works like a see-saw: the ground pushes the wheel's end up, the block is
the pivot, and the other end presses down on the motor's bearing. By a hand estimate that bearing gets:

| One block, wheel where it is | Share of the wheel's load |
| --- | --- |
| Block beside the motor (the first drawing) | 2.3 to 4.5 times |
| Block as close to the tyre as it goes (5 mm) | 1.2 to 1.7 times |
| The same, and the motor moved 19.5 mm inward | 0.7 to 0.9 times |

Assumed: a stiff shaft, a narrow block that lets the shaft tilt, the motor's front bearing 0 to 10 mm behind its face, its
second bearing ignored.

## What do two blocks carry?

| Load on one wheel | Outer block (2.25 times) | Inner block (1.25 times) |
| --- | --- | --- |
| 62 N (14 lb): `params/cart.yaml`, loaded, level, standing | 139 N | 77 N |
| 111 N (25 lb): the top of D-030's estimate | 250 N | 139 N |

**This only works if the motor can move a little.** The motor's own bearing is a third support on the same shaft. If
all three are perfectly stiff and in line, the motor's bearing still gets 0.5 to 1.3 times the wheel's load, no better
than one block. The shaft moves only 0.01 to 0.02 mm there, so that much play takes the load away. The other way round, a
motor screwed down hard 0.1 mm out of line presses on its own bearing with roughly 300 to 1,400 N. So hold the motor
against turning, with some play or a soft washer, and do not clamp it hard in line with the blocks. How to do that is
not designed.

## Is the shaft strong enough?

**Standing: probably. In hard bumps: not shown.** The wheel's middle is 38 mm outside the outer block, and the shaft bends
most at that block. Counted as a 7 mm round bar (its flats, on the safe side):

| Load on one wheel | Bending | Stress | With the motor's 4.59 N·m limit of the simulation as well |
| --- | --- | --- | --- |
| 62 N | 2.4 N·m | 70 MPa | 147 MPa |
| 111 N | 4.2 N·m | 125 MPa | 180 MPa |
| 62 N, bump of three times the load | 7.1 N·m | 210 MPa | not added up |
| 111 N, bump of three times the load | 12.7 N·m | 376 MPa | not added up |

- **The limit is unknown.** goBILDA does not publish the shaft's steel. For comparison only: a common soft stainless steel
  (type 304, annealed) starts to bend for good at 205 MPa, the minimum in ASTM A240. Against that, standing has a margin of
  2.9 (62 N) and 1.6 (111 N); a bump of three times the load has none. Three times is chosen, not measured.
- The motor's full stall torque alone would put 236 MPa into the same bar, so the real steel is probably stronger than
  that. This is a guess from the motor's rating, not a published fact.
- The shaft turns, so the bending reverses every turn. A limit for that (fatigue) is lower, and unknown too.
- Sideways pushes on the tyre, as in a turn on the spot, add to it: 0.3 times the wheel's load adds 55 and 99 MPa.

What would settle it: goBILDA's answer on the shaft (steel, sideways load), the cart on a scale, and a narrower wheel or
one that sits closer, since every millimetre of the 38 counts.

## Why not a separate axle?

An own axle with its own two bearings, joined to the motor by a coupler, would be the stronger way: 12 mm REX has about a
quarter of the stress. It does not fit with this motor as bought. goBILDA's coupler (4007-4008-4012) is 21 mm long, and
with the uncut 80 mm shaft behind it the two motors would overlap by 93 mm in the middle of the cart. It fits with the
shaft cut to 20 mm (25.8 mm between the motors) and nearly with the 5203's 24 mm shaft (17.8 mm), which D-030 dropped. If
goBILDA's answer or a test says the shaft is too weak, this is the next layout to draw.

A bearing on each side of the wheel, which goBILDA's page shows, does not fit either: the shaft ends in the middle of the
wheel, and only 10 mm are left outside the tyre within the 0.560 m width limit.

## What changed with the weight

| | Before | Now |
| --- | --- | --- |
| Body, without wheels and casters | 13.48 kg | 13.58 kg |
| Cart, empty | 16.88 kg | 16.98 kg |
| Weight on the driven wheels | 62 % | 62 % |
| Braking at which it starts to tip, loaded, down a 1:12 ramp | 4.92 m/s² | 4.92 m/s² (needs 3.75) |
| Worst-case battery current | 24.5 A of 30 A | 24.5 A of 30 A |
| Height above ground of the lowest fixed part | 70 mm | 70 mm |

The pillow blocks are not in the mass, since none is chosen; goBILDA's own weigh 8 to 24 g each, so four are 0.03 to
0.10 kg. The heavier bracket is not either (see above). Moving the motors inward changes neither the weight nor its balance,
because left and right move the same. Checks run: `log/LOG.md`, 24 Dec.
