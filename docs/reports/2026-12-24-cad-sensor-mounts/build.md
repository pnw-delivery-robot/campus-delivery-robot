# Building it, step by step

New parts are orange. Nothing has been built yet, so where the real thing disagrees with this page, the real thing is right: write it down.

**Tools, saw list, drill and tap list, how tight:** [`make/README.md`](make/README.md). **Before you cut or buy everything:** tests 0, 1, 2, 2b and 9 in [`tests.md`](tests.md).

**One rule for every joint:** put the screws in loosely, check it is square, then tighten.

## 1. The floor frame

![Step 1](steps/step_1.png)

Two 600 rails outside, four 360 rails across, two 290 rails for the casters, the 130 rail in the nose. One bracket in every corner.
**Slide M5 nuts into the slots now.** The floor and the plates cover these slots later:

| Slot | Nuts | For |
| --- | --- | --- |
| front cross rail, top | 6 | LiDAR feet 2, curb blocks 4 |
| 130 rail, top | 1 | LiDAR foot |
| rear cross rail and battery rail, top | 2 each | floor |
| cross rail behind the drive wheels, top | 2 | floor |
| both 600 rails, top | 2 each | floor |
| both 600 rails, inner side | 5 each | drive plates |
| both 600 rails, underside | 2 each | casters |
| both 290 rails, underside | 2 each | casters |
| both 290 rails, top | 2 each | electronics tray |

**Good when:** both diagonals measure the same within 1 mm and it does not rock on a table.

## 2. Motors and drive plates (frame upside down)

![Step 2](steps/step_2.png)

Build each side on the desk first, **in the order of** [one drive side](make/README.md#one-drive-side): motor nose through the drive plate first, thin plate after. Do test 10 on it.
Then bolt both plates to the 600 rails, and join them with the two 347 rails.
**Good when:** each shaft turns by hand without a tight spot.

## 3. Wheels and casters (still upside down)

![Step 3](steps/step_3.png)

**Hub first, wheel second:** once the wheel is on, its clamp screw is hard to reach. Slide the hub on, flat side outwards, until the shaft's end is **1.5 mm inside
the flat flange the wheel sits against** (that is 3.5 mm inside the small raised ring in its middle). Measure from the flange, or the tyre ends up 2 mm too close to the frame. Tighten its clamp screw. Then hold the wheel against it and put in the four M4 x 14 from the outside.
Casters: four M5 x 12 each, **two washers under each**, or the screw touches the bottom of the slot.
**Good when:** 5 mm of air between tyre and frame, and both casters swing all the way round. Turn it over.

**Then the rock test, it matters more than it looks.** On a floor you know is flat, press on each corner. If the cart rocks, one caster is high: put thin washers under all four screws of the short one until nothing rocks and a sheet of paper is gripped under all four wheels. In the simulator a caster 3 mm off made a drive wheel lose grip, and more trips failed.

## 4. The floor

![Step 4](steps/step_4.png)

First, on the desk: screw the four 40 mm battery stops on the floor's top, two M5 x 12 each from below. They are the cheap part that keeps the battery from sliding.
Then lay the floor on the rails. Its screws: tight in the two round holes, only snug in the long ones: the plastic grows in the sun and must be able to slide. Put a rubber ring in each 22 mm hole.

## 5. The bucket frame

![Step 5](steps/step_5.png)

Four 160 uprights, then the two 450 rails (tapped end to the front) and four 360 rails, then the square tube across the front. The two middle rails carry the bucket.
Slide two nuts into the top slot of each middle rail now, and four into the back slot of the front and of the rear top cross rail.
**Good when:** the top is square and level with the bottom.

## 6. The two posts

![Step 6](steps/step_6.png)

The front post (20 x 40) on its foot plate. The rear mast (20 x 40, 640 long) behind both rear rails: screw a foot plate to the back of the top rear rail and one to the back of the lower rear rail (four M5 x 10 each),
then the mast behind both plates, six M5 x 10 each, put in from the front. E-stop plate on its left, GPS plate on top with two flat-head M5 x 16. A wedge washer under every head but the GPS plate's.
Then the 3D LiDAR's holder on the front post: two side plates, the 140 mm rail, the sensor plate, **without the LiDAR**.
**Do tests 4, 5 and 12 now,** with a 230 g stand-in on that plate, before anything that costs money goes on. Never pull the cart by the mast.

## 7. Sensors and lights

![Step 7](steps/step_7.png)

Screw each sensor to its plate or print first, then the plate to the cart. **Never use a longer screw than the list says:** it goes into the sensor.
Headlights: one M5 x 45 each, down through the light's own bracket and the square tube, lock nut below.

## 8. Electronics

![Step 8](steps/step_8.png)

Strap and wire everything on the tray at a desk. **Tray in:** from the left, held 32 mm above the floor so it passes over the frame's brackets, then straight down, four M5 x 16.
**Tray out:** lid off, unplug, four screws out, straight up 32 mm, out to the left. The bucket and its rails can stay.

The Raspberry Pi and the small IMU board sit on the floor, in front of the battery, not on the tray. Their holders are not drawn yet: use stand-offs for the Pi, and foam tape plus a cable tie for the IMU, flat and square to the cart (it feels which way is down).

Battery between its four stops, not connected until the wiring has been checked by the electrical team. Two 20 mm straps, down through the floor's slots beside it, under the floor and back, pulled tight.
**Good when:** you push the battery hard by hand in every direction and it does not move.
**Battery out:** straps off, up 26 mm, back 46 mm, out to the left. The bucket can stay.

**The lid is a draft** (75 mm high, a fan hole on the left, slots for the air on the right, notches for the cables). Off with the bucket in place: straight up 58 mm, forward 30 mm, out to the left. That is slow, so the main switch
and the fuse should be reachable without it: open, for Electrical.

## 9. Bucket

![Step 9](steps/step_9.png)

Drill four 5.5 mm holes in its floor, on the two middle rails, and put in four M5 x 10 with wide washers. If its floor is not 3 mm thick, choose the screw again: at most 6 mm may stand in the slot.
Clean the front rail with alcohol and stick the foam bumper on its front face, plus a cable tie at each end. Then tests 6, 7, 8, 11 and 13.

Pictures come from the model: `cd cad && cad run src/build_steps.py`.
