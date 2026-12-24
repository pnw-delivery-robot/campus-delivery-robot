# Sensor mounts and frame, first version: read this first

A CAD draft, checked on the computer only. Nothing has been cut, printed, bought or loaded. It is not wired into `cart.py` or the params.

![From the front](front.png)

Blue: plates for the water jet. Orange: 3D prints. Light grey: bought rail. White: plastic floor. Dark boxes are the sensors, grey boxes
the bucket, battery and Pi. The drive wheels, motors and casters are not drawn here; the wheels get their own round.

## The idea

| Piece | How we get it | Why |
| --- | --- | --- |
| Frame | bought MISUMI 2020 rail and corner brackets, cut to length | nothing to design; bolts together and comes apart |
| 3D LiDAR holder, camera holder, foot of the post | 5 flat plates (4 shapes) from one 1/8 in sheet of 6061 aluminium | the printed LiDAR holder failed its strength check (safety factor 0.6) |
| 2D LiDAR stand, two curb-sensor blocks | 3D printed in ASA | odd shapes, small loads |
| Floor | one flat 1/4 in HDPE sheet | cuts easily, does not conduct; carries no sensor |

## What we picked, provisionally

Anyone can change these in the CAD file (D-031). Biggest consequence first.

1. **A square aluminium tube across the front of the bucket frame** (1-1/4 in, 0.39 kg). A single rail twists like a noodle, so the tall
   post would swing by centimetres. The tube stops most of it. This changes the frame.
2. **Two short extra rails**, one under the 2D LiDAR and one under the battery, so nothing heavy or precise sits on plastic.
3. **HDPE floor, not aluminium.** It sags and creeps under load, which is why of 2. It must not carry the drive motors.
4. **6061-T6 aluminium.** The team chat says "6160"; we read it as 6061. Thomas to confirm.
5. **A sensor's position in the params means the point it sees from** (laser, lens), not the middle of its body.
6. Ready parts and their makers: [`make/README.md`](make/README.md).

## What is not good enough yet

- **The post still moves too much.** Pushed with 11 lb at the 3D LiDAR it leans about 3 mm on the computer, and the real bolted one will lean
  more. That puts its natural shake at 29 a second at best; we asked for 30 (R6). Next version: carry the post down to the lower frame.
- **One bought bracket at the post's foot is not proven.** The computer shows a stress peak above its limit in one corner; by hand it carries
  about 72 % of the load its maker allows for that family. Test 4 in [`tests.md`](tests.md) settles it.
- **Edges:** 3.2 mm plate cannot be rounded by 2 mm (R19). File the edges until they do not catch a cotton bud.
- Not checked: heat, rain, vibration over time, how the cable plugs fit, the depth of the rail's slot.

## Is it lighter?

**No, about the same: 6.1 kg before and after** for the frame, floor and mounts, out of about 17 kg (37 lb) for the empty cart. The lighter floor
and shorter rails pay for the stiffer post. All estimates; nothing has been weighed.

| | Before, kg | This draft, kg |
| --- | --- | --- |
| Rails | 2.9 | 2.5 |
| Brackets, screws, nuts | 0.8 | 1.0 |
| Floor | 1.9 (aluminium) | 1.3 (HDPE) |
| 3D LiDAR, its post, plates and tube | 0.5 | 1.1 |
| Printed mounts | not counted | 0.2 |
| **Sum** | **6.1** | **6.1** |

Where weight really is: battery 2.4, rails 2.5, wheels 2.0, casters 1.4, floor 1.3, motors 1.0 (goBILDA lists 501 g each), bucket 1.0.
So plates and plastic do not make it much lighter. What would:

- **Lower the bucket onto the main frame** and lose the upper frame: roughly 1.5 kg (3 lb). It needs a new place for the electronics. This is the big one.
- Tube with a 1/16 in wall: about 0.2 kg, but the post moves more.
- Cut-outs in the floor: up to about 0.3 kg.

## Next

Test 1 and test 2 need only one scrap plate, one piece of rail and one print. After them: post foot, then the drive wheel and its bearing.
