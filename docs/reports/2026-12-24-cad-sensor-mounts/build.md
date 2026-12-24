# Building it, step by step

New parts are orange. Nothing has been built yet, so where the real thing disagrees with this page, the real thing is right: write it down.

**Tools:** hex keys 1.5, 2, 2.5, 3 and 4 mm, 7 mm wrench, caliper, square, file, M5 tap, 5.5 mm drill, soldering iron (for the brass inserts), safety glasses.
**Parts:** [`make/README.md`](make/README.md). **Before cutting everything:** tests 1, 2 and 9 in [`tests.md`](tests.md).

**One rule for every joint:** put the screws in loosely, check it is square, then tighten.

## 1. The floor frame

![Step 1](build/step_1.png)

Two 600 rails outside, four 360 rails across, two 290 rails for the casters, the 130 rail in the nose. One bracket in every corner.
**Slide spare M5 nuts into the slots now:** six in the front cross rail, one in the 130 rail, ten for the drive plates and eight for the casters. They are hard to add later.
**Good when:** both diagonals measure the same within 1 mm and it does not rock on a table.

## 2. Motors and drive plates (frame upside down)

![Step 2](build/step_2.png)

Build each side on the desk first, see [one drive side](make/README.md#one-drive-side). Do test 10 on it. Then bolt both plates to the 600 rails, and join them with the two
347 rails.
**Good when:** each shaft turns by hand without a tight spot.

## 3. Wheels and casters (still upside down)

![Step 3](build/step_3.png)

**Hub first, wheel second:** once the wheel is on, its clamp screw is hard to reach. Slide the hub on the shaft until the shaft's end is 1.5 mm inside it, with its flat side
outwards, and tighten its clamp screw. Then hold the wheel against it and put in the four M4 x 14 from the outside.
Casters: four M5 x 12 each, **two washers under each**, or the screw touches the bottom of the slot.
**Good when:** 5 mm of air between tyre and frame, and both casters swing all the way round. Turn it over.

## 4. The floor

![Step 4](build/step_4.png)

Tight in the two round holes, only snug in the long ones: the plastic grows in the sun and must be able to slide.

## 5. The bucket frame

![Step 5](build/step_5.png)

Four 160 uprights, then the two 450 rails and four 360 rails, then the square tube across the front. The two middle rails carry the bucket.
Slide two nuts into the top slot of each middle rail now.
**Good when:** the top is square and level with the bottom.

## 6. The two posts

![Step 6](build/step_6.png)

The front post (20 x 40) on its foot plate; the rear mast (640) behind both rear rails, with the E-stop plate on its left. **Do tests 4, 5 and 12 now,** before anything that costs money goes on.

## 7. Sensors and lights

![Step 7](build/step_7.png)

Screw each sensor to its plate or print first, then the plate to the cart. **Never use a longer screw than the list says:** it goes into the sensor.
Headlights: one M5 x 45 each, down through the light's own bracket and the square tube, lock nut below.

## 8. Electronics

![Step 8](build/step_8.png)

Strap and wire everything on the tray at a desk, then slide the tray in from the side. Battery last, and not connected until the wiring has been checked by the electrical team.

## 9. Bucket

![Step 9](build/step_9.png)

Drill four 5.5 mm holes in its floor, on the two middle rails, and put in four M5 x 10 with wide washers. Then tests 6, 7, 8 and 11.

Pictures come from the model: `cd cad && cad run src/build_steps.py`.
