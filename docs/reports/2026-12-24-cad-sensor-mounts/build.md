# Building it, step by step

New parts are orange. Nothing has been built yet, so where the real thing disagrees with this page, the real thing is right: write it down.

**Tools, saw list, drill and tap list, how tight:** [`make/README.md`](make/README.md). **Before you cut or buy everything:** tests 0a, 0, 1, 2, 2b and 9 in [`tests.md`](tests.md). **The brake comes first:** nobody has published how long it is, so measure one before cutting any drive plate.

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
| right 600 rail, outer side | 3 | switch panel |
| both 600 rails, outer side, front end | 4 each | anti-tip arms (step 10) |
| both 600 rails, underside | 2 each | casters |
| both 290 rails, underside | 2 each | casters |
| both 290 rails, top | 2 each | electronics tray |

**Good when:** both diagonals measure the same within 1 mm and it does not rock on a table.

## 2. Motors and drive plates (frame upside down)

![Step 2](steps/step_2.png)

![One drive side, cut in half](drive_side.png)

Each side now has a **brake**: a spring clamps the shaft, and only electricity lets go. So the wheel is locked when the E-stop is pressed or the battery is dead.
Build each side on the desk first, **in the order of** [one drive side](make/README.md#one-drive-side). The three screws that hold the brake's plate go in from the motor's side, so no nut is hidden behind the brake. Do test 10 on it.
To turn the shaft by hand, the brake needs its 24 V from a bench supply (0.5 A). Without it, it should not turn: that is the brake working.
Then bolt both plates to the 600 rails, and join them with the two 347 rails. Since 25 Dec the plates stand 30 mm further back on the frame (the frame moved forward on the axle): the notch in a plate's top goes over the cross rail right above the motor, two of its five screws are behind the notch and three in front.
Screw one brown resistor to the inside of each drive plate, four M3 x 16 with lock nuts, with heat paste under it. It gets hot when it slows the cart: keep wires off it.
**Good when:** with the brake's 24 V on, each shaft turns by hand without a tight spot. With it off, neither turns.

## 3. Wheels and casters (still upside down)

![Step 3](steps/step_3.png)

**Hub first, wheel second:** once the wheel is on, its clamp screw is hard to reach. Slide the 3.5 mm ring on the shaft, then the hub, flat side outwards. **Push the hub hard against the ring, and the ring against the bearing**, and tighten its clamp screw. The ring keeps the wheel from
moving in; the thin collar on the other side of that bearing keeps it from moving out. Pull and push the hub: it must not move. Then hold the wheel against it and put in the four M4 x 14 from the outside.
Casters: four M5 x 12 each, **two washers under each**, or the screw touches the bottom of the slot.
**Good when:** 5 mm of air between tyre and frame, and both casters swing all the way round. Turn it over.

**Then the rock test, it matters more than it looks.** On a floor you know is flat, press on each corner. If the cart rocks, one caster is high: put thin washers under all four screws of the short one until nothing rocks and a sheet of paper is gripped under all four wheels. In the simulator a caster 3 mm off made a drive wheel lose grip, and more trips failed.

## 4. The floor

![Step 4](steps/step_4.png)

The floor is 3/16 in thick now, not 1/4: that saved 0.33 kg. First, on the desk: screw the four 40 mm battery stops on the floor's top, two M5 x 10 each from below. They are the cheap part that keeps the battery from sliding.
Then lay the floor on the rails. Its screws: tight in the two round holes, only snug in the long ones: the plastic grows in the sun and must be able to slide. Put a rubber ring in each 22 mm hole.

## 5. The bucket frame

![Step 5](steps/step_5.png)

Four 160 uprights, then the two 450 rails (tapped end to the front) and two 360 rails, then the square tube across the front.
Slide two nuts into the top slot of each 450 rail now, and four into the back slot of the front and of the rear top cross rail.
Then the bucket's two aluminium angles, flat leg on top of the 450 rails, upright leg hanging between them, one M5 x 8 at each end. They are lighter than rails, and the bucket stands on both.
**Good when:** the top is square and level with the bottom.

## 6. The two posts

![Step 6](steps/step_6.png)

The front post (20 x 40) on its foot plate. The rear mast (20 x 40, 640 long) behind both rear rails: screw a foot plate to the back of the top rear rail and one to the back of the lower rear rail (four M5 x 10 each),
then the mast behind both plates, six M5 x 10 each, put in from the front. E-stop plate on its left, GPS plate on top with two flat-head M5 x 16. It is aluminium now, so the antenna's magnet does not hold: screw the antenna on from below (two M4) before the plate goes on. A wedge washer under every head but the GPS plate's.
Then the 3D LiDAR's holder on the front post: two side plates, the 140 mm rail, the sensor plate, **without the LiDAR**.
**Do tests 4, 5 and 12 now,** with a 230 g stand-in on that plate, before anything that costs money goes on. Never pull the cart by the mast.

## 7. Sensors and lights

![Step 7](steps/step_7.png)

Screw each sensor to its plate or print first, then the plate to the cart. **Never use a longer screw than the list says:** it goes into the sensor.
Headlights: one M5 x 45 each, down through the light's own bracket and the square tube, lock nut below.

## 8. Electronics

![Step 8](steps/step_8.png)

Strap and wire everything on the tray at a desk. **Tray in:** from the left, held 32 mm above the floor so it passes over the frame's brackets, then straight down, four M5 x 14.
**Tray out:** lid off, unplug, four screws out, straight up 32 mm, out to the left. The bucket and its two angles can stay.

The Raspberry Pi and the small IMU board sit on the floor, in front of the battery, on nylon stand-offs screwed into the floor: four of 10 mm for the Pi, four of 5 mm for the IMU.
**Hold the real IMU board on its four marks before drilling:** its hole spacing is a guess. It must lie flat and square to the cart, because it feels which way is down. The Pi has no rain cover yet.

**On the tray, under the lid:** the big relay (K1), the small ones (K2 to K5, K8), the low-battery relay (K6), the fuse block, the Jetson, the RoboClaw, two 12 V converters (Jetson; 3D LiDAR alone), the board that watches the Raspberry Pi and the brake coils, and a small board for the brakes: relay K7, capacitor C1 with its resistor R5, two diodes. R5 can get very hot if C1 fails, so keep it 10 mm clear of plastic and wires. The 24 V converter for the brakes sits beside the battery.
**Every electrical part, also the small ones,** is a line in [`make/parts.csv`](make/parts.csv) marked **Electrical decides**: fuses F1 to F13 (F11, 4 A, is the brakes'), diodes, resistors, capacitor, lamps, wire. The circuit is [`wiring.md`](../2026-12-24-whole-cart-check/details/wiring.md).
Many of these boxes have guessed sizes. Lay the real parts on `cut_tray` printed on paper at 100 % before cutting it.

**The switch panel** goes on the right side of the cart, outside the lid: main switch (a breaker with a black toggle), green restart button, brake release button, and three lamps: amber = brakes off, red = motor power on, white = press green now. **Press green only when the white lamp stays on:** before that the cart tests its own stop circuit, 5 to 20 seconds. Start on level ground. Three M5 x 10 with wedge washers. You can reach all three with the lid on.
**The brake release lets the cart roll.** Use it only to push the cart by hand, never on a slope. Its button must spring back by itself.

Battery between its four stops, not connected until the wiring has been checked by the electrical team. Two 20 mm straps, down through the floor's slots beside it, under the floor and back, pulled tight.
**Good when:** you push the battery hard by hand in every direction and it does not move.
**Battery out:** straps off, up 26 mm, back 46 mm, out to the left. The bucket can stay.

**The lid is a draft** (4 mm corrugated plastic, 75 mm high, a fan hole on the left, slots for the air on the right, notches for the cables). Off with the bucket in place: straight up 72 mm, forward 30 mm, out to the left. The fuses are
under it, so changing one means taking it off.

## 9. Bucket

![Step 9](steps/step_9.png)

Drill four 5.5 mm holes in its floor, over the inner holes of the two angles, and put in four M5 x 14 with wide washers, lock nuts underneath. If its floor is not 3 mm thick, choose the screw again: it must come through the nut.

## 10. Anti-tip wheels and bumper (new, 25 Dec)

![Step 10](steps/step_10.png)

Two small wheels ahead of the drive wheels, 32 mm off the ground. They do nothing until the cart pitches forward (a hard stop, a shove on the mast, a caster on a lip): then they catch it at 8.6 degrees.
Each arm is one flat 1/4 in plate ([`cut_antitip_arm.dxf`](make/cut_antitip_arm.dxf)) on the **outside** of a 600 rail, at its front end.

1. On the desk, each arm: the 5/16 in bolt from outside with a washer under its head, through the arm's low hole; **tighten the thin nut hard against the arm's inner face**: the bolt must not turn. Then washer, wheel, washer, lock nut.
   Leave the lock nut just free: the wheel must spin and not rattle. Left and right arms are mirror images: the wheels are on the inside.
2. Four M5 x 14 with wedge washers per arm into the nuts in the rail's outer slot. Loose.
3. The 400 rail (both ends tapped M5) between the two arms, one M5 x 20 with a wedge washer through each arm into its end. Turn the rail so one face looks straight ahead.
4. Square it up, then tighten the eight rail screws to 5 N.m and paint a line over each. **These eight carry the arm by friction. On paper the front one slips at about 530 N on one wheel** (friction assumed 0.15). A shove that nearly tips the cart can give 550 to 1,000 N, so after any real catch look at the lines, the wheels and the arms. The arm then sits a hair higher, it does not come off.
5. Clean the rail's front face with alcohol and stick the foam on it, 413 mm long so it also covers the arms' front edges, plus a cable tie at each end.

**Good when:** both wheels spin freely; a 30 mm board slides under both with the cart level (32 mm on paper); the foam is the first thing a flat board held upright against the front touches (it stands 15 mm ahead of the wheels and the arms).
**Never drive without the rail between the arms:** alone, one arm bends sideways at about the load it is drawn for.
Then tests 6, 7, 8, 11, 13, 14 and 15.

Pictures come from the model: `cd cad && cad run src/build_steps.py`.
