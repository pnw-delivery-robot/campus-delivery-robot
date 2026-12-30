# The cart with real mounts: read this first

**Older drawing (24 to 27 Dec 2026).** The cart was redrawn on 30 Dec to fit $3,500: read [that page](../2026-12-30-cad-buy-once/README.md) for the cart as it is now. The words, numbers and pictures below are kept as they were.

The cart we already had in the repo, reviewed and built on. Same layout, but its placeholder boxes are now mounts that can be made or bought.
Checked on the computer only: nothing has been cut, printed, bought or loaded.

**Want to change something?** [`cad/CHANGE-IT.md`](../../../cad/CHANGE-IT.md), one page. **Want to build it?** [`build.md`](build.md), the steps with pictures (kept current).

![The whole cart](../../../cad/renders/cart_iso.png)

**Where the electronics are** (bucket, upper frame and lid hidden):

![Electronics](inside.png)

**Where the motors are** (cart upside down):

![From below](underneath.png)

## What the review of the first design found

**Kept, because it works:** the size, the open frame, the bucket on top, wheels and casters where they were, every sensor's height and angle, the
electronics at the back, the battery low and in the middle.

| Problem in the first design | What we did |
| --- | --- |
| The motion sensor (IMU) sat **inside the battery** | moved 8 cm forward, in front of the battery |
| The motor bracket was a stand-in: no screw holes, no way to reach the screws | one flat cut plate per side, with two bought bearing blocks, and two rails joining left and right |
| **Nothing held the bucket up:** it is narrower than the opening it stood in, so it would have dropped onto the electronics | two rails under it, four screws through its floor (since then two lighter aluminium angles). The check now asks what the bucket stands on |
| The E-stop button and the headlights hung in the air | the button is a real boxed one on a flat plate, on the mast's left side; each headlight has one long screw through the square tube |
| The rear mast stood on a single rail, which twists | mast moved back 2 cm; it now runs down behind both rear rails, held by four brackets. The cart is 2 cm longer there |
| The 3D LiDAR post had the same fault | a square tube across the frame, and a stiffer post |
| Each caster plate had only one rail to screw to | one extra rail beside each caster, so all four bolts hold |
| Jetson, RoboClaw and converters lay loose in a closed box | a flat plastic tray they strap or screw to, which slides out sideways in one piece. The lid is see-through in the model |
| The check only looked at a few parts | it now looks at every pair of parts in the cart, and that is how the IMU was found |

## The idea

| Piece | How we get it | Why |
| --- | --- | --- |
| Frame | bought MISUMI 2020 rail and corner brackets, cut to length | nothing to design; bolts together and comes apart |
| 3D LiDAR holder, camera holder, foot of the post | 5 flat plates (4 shapes) from one 1/8 in sheet of 6061 aluminium | the printed LiDAR holder failed its strength check (safety factor 0.6) |
| 2D LiDAR stand, two curb-sensor blocks | 3D printed in ASA | odd shapes, small loads |
| Motor and wheel holder | one 1/4 in plate per side, a thin motor plate, 4 goBILDA bearing blocks, 2 pieces of rail | flat cuts and bought parts only |
| Electronics tray | one flat 1/8 in HDPE sheet | wire it on a desk, then drop it in |
| Floor | one flat 1/4 in HDPE sheet | cuts easily, does not conduct; carries no sensor |

## What we picked, provisionally

Anyone can change these in the CAD file (D-031). Biggest consequence first.

1. **A square aluminium tube across the front of the bucket frame** (1-1/4 in, 0.39 kg). A single rail twists like a noodle, so the tall
   post would swing by centimetres. The tube stops most of it. This changes the frame.
2. **Two short extra rails**, one under the 2D LiDAR and one under the battery, so nothing heavy or precise sits on plastic.
3. **HDPE floor, not aluminium.** It sags and creeps under load, which is why of 2. It must not carry the drive motors.
4. **6061-T6 aluminium.** The team chat says "6160"; we read it as 6061. Thomas to confirm.
5. **Bearing block, caster:** goBILDA 1603-0032-4008 and Zoro 406P71, picks so that the holes are real. Ian and Hunter can change them.
6. **A sensor's position in the params means the point it sees from** (laser, lens), not the middle of its body.
7. **Drive wheel and hub:** goBILDA's 192 mm Wasteland wheel and 1313-1632-4008 hub, from their drawings. The wheel is hollow, so the outer bearing sits inside it. It is
   72 mm wide, so the wheels moved in; the cart is 554 mm wide, limit 560. Top speed falls to 0.82 m/s (limited to 0.60 since the whole-cart check).
8. Ready parts and their makers: [`make/README.md`](make/README.md).

## What is not good enough yet

- **The motor shaft in a hard sideways skid is not proven.** In a straight bump it now carries about a quarter of the stress it did (87 MPa by hand, was 376). A
  wheel sliding sideways still bends it hard (about 285), and goBILDA does not publish the steel ([numbers](proof.md)). Test 11.
- **Some holes are unconfirmed.** The motor's are now read from goBILDA's drawing. The RoboClaw's are read off an unlabelled drawing, and the Jetson is held by straps,
  not screws (test 9).
- **Not designed:** air holes and cable holes in the lid. **Not chosen:** the bucket and the headlights. The E-stop's box is drawn from its maker's total depth, but the
  hole drawing was not found, so its plate is drilled with the box as the guide.
- **The post only just makes its stiffness goal.** Pushed with 11 lb at the 3D LiDAR it leans about 2 mm on the computer, a natural shake of about 32 a
  second; the goal is 30 (R6). Real bolted joints give more, so it may miss. Tests 4 and 5 in [`tests.md`](tests.md) say. Most of the lean was the thin post itself
  bending, so it is now a 20 x 40 rail instead of 20 x 20.
- **The two brackets in front of the post's foot are not proven.** The computer shows a stress peak near the limit in one corner; by hand each carries about
  36 % of the load its maker allows for that family. Test 4 settles it.
- **Edges:** 3.2 mm plate cannot be rounded by 2 mm (R19). File the edges until they do not catch a cotton bud.
- Not checked: heat, rain, vibration over time, how the cable plugs fit, the depth of the rail's slot.

## Is it lighter?

**No. The whole empty cart is now about 20.2 kg (44 lb), 19.0 before the mast, straps and bumper of the last round; the files said 17.0 kg (37 lb).** Most of that was always missing: the old list had no motor plates,
no rails between them, no real post. The limit is 22 kg. All estimates; nothing has been weighed.

| | First design, kg | Now, kg |
| --- | --- | --- |
| Rails, mast included | 2.9 (mast apart) | 3.5 |
| Brackets, screws, nuts | 0.8 | 1.0 |
| Floor and electronics tray | 1.9 (aluminium) | 1.6 (HDPE) |
| Motor and wheel holders | not counted | 1.0 |
| 3D LiDAR, its post, plates and tube | 0.5 | 1.3 |
| Printed mounts | not counted | 0.2 |

Where weight really is: battery 2.4, rails 3.5, wheels 1.7, casters 1.4, floor 1.3, motors 1.0 (goBILDA lists 501 g each), bucket 1.0.
So plates and plastic do not make it much lighter. What would:

- **Lower the bucket onto the main frame** and lose the upper frame: roughly 1.5 kg (3 lb). It needs a new place for the electronics. This is the big one.
- Tube with a 1/16 in wall: about 0.2 kg, but the post moves more.
- Cut-outs in the floor: up to about 0.3 kg.

## Next

Tests 1, 2 and 9 need only scrap, one piece of rail and the motor. The whole cart was then checked:
[whole-cart check](../2026-12-24-whole-cart-check/README.md).
