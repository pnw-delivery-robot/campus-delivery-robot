# Building it, step by step

New parts are orange in the pictures. Nothing has been built yet, so where the real thing disagrees with this page, the real thing is right: write it down.

**Tools, saw list, drill and tap list, how tight, what to buy:** [`make/README.md`](make/README.md). **Before you cut or buy everything:** tests 0a, 0, 1, 2, 2b and 9 in [`tests.md`](tests.md). **The brake comes first:** nobody has published how long it is, so measure one before cutting any drive plate.

**One rule for every joint:** put the screws in loosely, check it is square, then tighten.

**Words used here.** A *rail* is the aluminium bar with a slot along each of its four sides; its number is its length in millimetres. A *slot nut* is a small nut that slides in such a slot: a screw through a plate into that nut clamps the plate to the rail. A *bracket* is the small cast corner piece that joins two rails at a right angle, with one screw and one slot nut into each. A *bore* is the round hole in a rail's end. To *tap* is to cut a thread in a hole. A *wedge washer* is a pair of ridged washers that keeps a screw from shaking loose: both halves go under the screw's head, glued together as they come.
**Sides:** front is where the foam bumper and the small sensors are; left and right are as you stand behind the cart and look forward.
**Lifting the finished cart:** two people, by the two top side rails (the 450 rails beside the bucket). Never by the bucket's rim, the mast or the post.

## 0. Before step 1: saw, tap, drill, sort

Do the dirty work first. Metal chips and cutting oil must stay away from the electronics.

1. Saw every rail of the [saw list](make/README.md#saw), or order them cut, and write its length on each with the marker.
2. **Tap every rail end the list marks, now:** both 600 rails at one end (that end is the front), both 450 rails at one end (front), the 640 mast at one end (top), the 400 rail and both 347.3 rails at both ends, the two 20 mm offcuts at one end, the 368 post in both bores of one end (bottom). How: [drill and tap](make/README.md#drill-and-tap).
3. Drill and countersink the plates, the angles and the square tube as that list says. Brush the chips out of every slot.
4. Sort the screws by size into labelled cups. **Never use a longer screw than the list says:** a long one bottoms out in a slot, or goes into a sensor.

## 1. The floor frame

![Step 1](steps/step_1.png)

A flat ladder of nine rails, all lying on the table. Work on a flat table, right way up.

1. Lay the two **600** rails along the table, parallel, 360 mm of air between them, tapped ends at the same end: that end is the front.
2. Put the four **360** rails across between them. Measure from the rear ends of the 600 rails to the rear face of each cross rail: **0** (flush with the rear ends), **310** (under the battery), **430** (at the drive axle) and **580** mm (flush with the front ends).
3. The two **290** rails lie along the cart between the first and the second cross rail, each with 55 mm of air to the 600 rail beside it. The casters hang under them later.
4. The **130** rail lies along the cart's middle line between the third and the fourth cross rail. The 2D LiDAR stands on it later.
5. Join them with 18 brackets, in the inside corners the picture shows: 10 where the cross rails meet the 600 rails, 4 at the ends of the 290 rails, 4 at the ends of the 130 rail. A bracket comes with its two screws and two nuts; its nuts can be put into a slot from the side, also later.

**Slide the loose M5 slot nuts in now.** Most of these slots are covered later by the floor or a plate, and a nut cannot be added then without taking things off. Leave each nut roughly where its part will be (step pictures 2 to 10) and put a strip of tape over the slot's open end so none falls out.

<!-- cad:nuts_frame -->
| Rail | Slot | Nuts | For |
| --- | --- | --- | --- |
| left 600 rail | inner side | 5 | drive plates to the lower side rails 5 |
| left 600 rail | outer side | 4 | anti-tip arms to the lower side rails 4 |
| left 600 rail | top | 4 | floor to the rails 2, electronics tray, through its tabs and the floor into the lower side rails 2 |
| left 600 rail | underside | 2 | casters, up into the rails 2 |
| right 600 rail | inner side | 5 | drive plates to the lower side rails 5 |
| right 600 rail | outer side | 7 | anti-tip arms to the lower side rails 4, switch panel 3 |
| right 600 rail | top | 4 | floor to the rails 2, electronics tray, through its tabs and the floor into the lower side rails 2 |
| right 600 rail | underside | 2 | casters, up into the rails 2 |
| rear cross rail (360) | rear side | 4 | three foot plates to their cross rails 4 |
| rear cross rail (360) | top | 2 | floor to the rails 2 |
| cross rail at the drive axle (360) | top | 2 | floor to the rails 2 |
| front cross rail (360) | front side | 8 | webs into the front cross rail 8 |
| front cross rail (360) | top | 6 | 2D LiDAR's printed stool to the rails 2, curb-sensor blocks to the front cross rail 4 |
| cross rail under the battery (360) | top | 2 | floor to the rails 2 |
| 130 rail in the nose | top | 1 | 2D LiDAR's printed stool to the rails 1 |
| left 290 rail | underside | 2 | casters, up into the rails 2 |
| right 290 rail | top | 1 | rectifier D1, through tray and floor into the right 290 rail 1 |
| right 290 rail | underside | 2 | casters, up into the rails 2 |
| **all** | | **63** | |
<!-- /cad:nuts_frame -->

The eight nuts for the battery stops are not in this table: they go into the stops themselves, in step 4.
**Good when:** both diagonals measure the same within 1 mm and it does not rock on the table.

## 2. Motors and drive plates (frame upside down)

![Step 2](steps/step_2.png)

![One drive side, cut in half](drive_side.png)

Each side now has a **brake**: a spring clamps the shaft, and only electricity lets go. So the wheel is locked when the E-stop is pressed or the battery is dead.
Build each side on the desk first, **in the order of** [one drive side](make/README.md#one-drive-side). The three screws that hold the brake's plate go in from the motor's side, so no nut is hidden behind the brake. Do test 10 on it.
To turn the shaft by hand, the brake needs its 24 V from a bench supply (0.5 A). Without it, it should not turn: that is the brake working.
Then bolt both plates to the 600 rails, and join them with the two 347.3 rails (one M5 x 20 with a wedge washer through the plate into each tapped end). Each plate is held to its 600 rail by five M5 x 12 with wedge washers, into the five nuts of the rail's inner slot. Since 25 Dec the plates stand 30 mm further back on the frame (the frame moved forward on the axle): the notch in a plate's top goes over the cross rail right above the motor, two of its five screws are behind the notch and three in front.
Screw one brown resistor to the inside of each drive plate, four M3 x 16 with lock nuts, with heat paste under it. It gets hot when it slows the cart: keep wires off it.
**Good when:** with the brake's 24 V on, each shaft turns by hand without a tight spot. With it off, neither turns.

## 3. Wheels and casters (still upside down)

![Step 3](steps/step_3.png)

**Hub first, wheel second:** once the wheel is on, its clamp screw is hard to reach. Slide the 3.5 mm ring on the shaft, then the hub, flat side outwards. **Push the hub hard against the ring, and the ring against the bearing**, and tighten its clamp screw. The ring keeps the wheel from
moving in; the thin collar on the other side of that bearing keeps it from moving out. Pull and push the hub: it must not move. Then hold the wheel against it and put in the four M4 x 14 from the outside.
Casters: four M5 x 10 each, **one wide washer under each head**, up into the nuts in the undersides of the 600 and the 290 rails. Not longer: an M5 x 12 touches the bottom of the slot before it clamps. The caster's plate is drawn 4 mm thick; if the real one is thinner or thicker, tell the team before tightening. The casters have rubber tyres (Blickle LKPA-VPA 150G, decided 26 Dec); the nylon ones fit the same holes but grip less.
**Good when:** 5 mm of air between tyre and frame, and both casters swing all the way round. Turn it over.

**Then the rock test, it matters more than it looks.** On a floor you know is flat, press on each corner. If the cart rocks, one caster is high: put thin washers under all four screws of the short one until nothing rocks and a sheet of paper is gripped under all four wheels. In the simulator a caster 3 mm off made a drive wheel lose grip, and more trips failed.

## 4. The floor

![Step 4](steps/step_4.png)

The floor is one sheet of 1/8 in plastic (HDPE), 572 x 400 mm, with two windows under the electronics tray. The battery stands over two cross rails; the tray lies on the 290 rails and on the rib between the windows.

1. On the desk: screw the four 40 mm battery stops on the floor's top, two M5 x 8 each **from below**, a wide washer under each head, into two slot nuts in the stop. The stops keep the battery from sliding.
2. Lay the floor on the frame. Ten M5 x 8 with wide washers hold it: two in the round holes over the cross rail at the drive axle, eight in long holes. Tighten the two in the round holes; only snug in the long ones, because the plastic grows in the sun and must be able to slide.
3. A nut that is not under its hole: push it along with a small screwdriver through the hole.
4. Put a rubber ring in each 22 mm hole. The motors' wires go through them.

**Good when:** the floor lies flat, and no screw head stands proud of its washer.

## 5. The bucket frame

![Step 5](steps/step_5.png)

1. Four **160** rails stand upright on the two 600 rails: one at each rear end, and one over each end of the cross rail at the drive axle (430 mm from the rear ends). Two brackets each.
2. On top of them the two **450** rails, along the cart, **tapped end to the front**, and between those the two remaining **360** rails: one at the rear ends, one flush with the front ends. Brackets as in the picture (14 in this step).
3. The square tube lies across the front of the two 450 rails, its two drilled sides front and back. One M5 x 45 through each end, front to back, into the tapped front end of a 450 rail. Under each end of the tube an angle slice: two M5 x 8 into the front slot of the upright behind it.
4. The bucket's two aluminium angles (3/4 x 1/16 in, 398 mm) go across the cart: flat leg on top of the two 450 rails, upright leg hanging between them. One M5 x 8 at each end with a **large washer, 20 mm across and 2 mm thick**, under its head. The large washer spreads the load over the thin tab: with a small one the tab bends if someone lifts the cart by the bucket.

Slot nuts for this step, before the rails are closed in:

<!-- cad:nuts_top -->
| Rail | Slot | Nuts | For |
| --- | --- | --- | --- |
| left 450 rail | top | 2 | the bucket's two angles to the top side rails 2 |
| upright 1 left | front side | 2 | end angles of the square tube 2 |
| right 450 rail | top | 2 | the bucket's two angles to the top side rails 2 |
| upright 1 right | front side | 2 | end angles of the square tube 2 |
| rear top cross rail (360) | rear side | 4 | three foot plates to their cross rails 4 |
| front top cross rail (360) | rear side | 4 | three foot plates to their cross rails 4 |
| **all** | | **16** | |
<!-- /cad:nuts_top -->

**Good when:** the top is square and level with the bottom.

## 6. The two posts

![Step 6](steps/step_6.png)

Slot nuts first:

<!-- cad:nuts_posts -->
| Rail | Slot | Nuts | For |
| --- | --- | --- | --- |
| rear mast | front side | 6 | foot plates to the front post and the rear mast 6 |
| rear mast | left side | 2 | E-stop plate to the mast 2 |
| rear mast | rear side | 2 | rear light's plate to the mast 2 |
| front post | front side | 6 | the two front brackets of the post 2, camera plate to the post 4 |
| front post | left side | 3 | 3D LiDAR's two side plates 3 |
| front post | rear side | 6 | foot plates to the front post and the rear mast 6 |
| front post | right side | 3 | 3D LiDAR's two side plates 3 |
| 140 mm piece behind the 3D LiDAR | front side | 4 | 3D LiDAR's plate to its rail piece 4 |
| 140 mm piece behind the 3D LiDAR | left side | 2 | 3D LiDAR's two side plates 2 |
| 140 mm piece behind the 3D LiDAR | right side | 2 | 3D LiDAR's two side plates 2 |
| **all** | | **36** | |
<!-- /cad:nuts_posts -->

**Front post** (the 20 x 40 rail, 368 long, tapped end down). It stands on the middle of the front top cross rail. Two M5 x 35 with wedge washers go up through the two holes drilled in that cross rail into the post's two tapped bores. Behind it the foot plate, in front the two one-sided brackets down onto the square tube. The front post's foot plate has 10 M5 x 10 with wedge washers: four into the rear slot of the cross rail, six into the two rear slots of the post.

**Rear mast.** The rear mast (20 x 20, 640 long) stands behind the two rear cross rails, tapped end up, its foot level with the underside of the frame. Two foot plates carry it, one on the back of the top rear cross rail and one on the back of the lower one, and each of the mast's two foot plates has 7 M5 x 10 with wedge washers: four into the rear slot of its cross rail, three into the mast's front slot. Plates on the rails first, then the mast behind the plates. The three mast screws of each plate are put in from the front, through the part of the plate that stands clear of its cross rail.

On the mast, from the top down:

1. **GPS plate on top with one flat-head M5 x 16** into the mast's tapped end, a drop of threadlock on it, no washer. **The plate first, the antenna after:** the antenna sits over that screw. Then the antenna on the plate, two M4 x 10 from below into the antenna's own threads; you reach them beside the mast with the short end of the key. The plate is aluminium, so the antenna's magnet does not hold it.
2. **E-stop plate** on the mast's left side, two M5 x 10 with wedge washers; the button's box on the plate with the screws that fit the real box. The button is 705 mm above the ground.
3. **Rear light's plate** on the mast's back, two M5 x 10 with wedge washers; the light pushes into the 19 mm hole with its rubber ring, to the right of the mast, 560 mm above the ground.
4. Three cable clips in the mast's left slot, 590, 440 and 290 mm above the ground, for the cables of the E-stop, the antenna and the light.

Then the 3D LiDAR's holder on the front post: two side plates (five M5 x 10 with wedge washers each: three into the post, two into the 140 mm rail), the 140 mm rail between them, the sensor plate on that rail with four M5 x 8, **without the LiDAR**.
**Do tests 4, 5 and 12 now,** with a 230 g stand-in on that plate, before anything that costs money goes on. Never pull the cart by the mast.

How high everything ends up, measured from the ground with the cart on its wheels (check with a tape measure after step 7):

![Heights](heights.png)

<!-- cad:heights -->
| What | mm above the ground |
| --- | --- |
| rail and plate behind the 3D LiDAR (highest point) | 868 |
| top of the GPS antenna | 851 |
| 3D LiDAR, its highest point | 848 |
| top of the rear mast (cut the rail 640 mm) | 825 |
| 3D LiDAR, the middle of its window (tilted 15 degrees down) | 800 |
| top of the front post | 753 |
| middle of the E-stop button | 705 |
| bucket rim | 607 |
| middle of the rear light | 560 |
| camera, the middle of its lenses | 445 |
| top of the square tube under the post | 385 |
| 2D LiDAR, its top | 312 |
| 2D LiDAR, its scanning plane | 300 |
| curb sensors | 250 |
| top of the floor | 208 |
| underside of the frame | 185 |
<!-- /cad:heights -->

## 7. Sensors and lights

![Step 7](steps/step_7.png)

Screw each sensor to its plate or print **on the desk first**, then the plate to the cart. **Never use a longer screw than the list says:** it goes into the sensor.

- **3D LiDAR:** take its plate off the 140 mm rail again, screw the LiDAR on from behind with four M3 x 8 flat heads (threadlock, about 0.6 N.m), put the plate back with its four M5 x 8.
- **Camera:** two M4 x 8, each with a thin M4 washer, through the camera plate into the camera's back. Then the plate on the front of the post, four M5 x 8.
- **2D LiDAR:** four M2.5 x 8, each with a 0.5 mm washer, up through the printed stool. Then the stool on the rails: three M5 x 20, each through a metal sleeve in the print, two thin washers on top and one under the foot.
- **Curb sensors:** each board on its printed block with two M2 x 5 into the brass inserts. Each block on the front cross rail with two M5 x 20, each through a sleeve, three thin washers under the head.
- **Headlights:** one M5 x 45 each, down through the light's own bracket and the square tube, lock nut below.

## 8. Electronics

![Step 8](steps/step_8.png)

Strap and wire everything on the tray at a desk. The tray is 4 mm corrugated plastic, cut with a knife from `cut_tray` printed at 100 %. It has four tabs that reach out to the two 600 rails.

**What is screwed to the tray, before it goes in:** push a metal sleeve (7 mm outside, 4 long) into each of the four tab holes, and a small one (5 mm outside) into each of the RoboClaw's four holes: the sleeves carry the screws' force, so the soft sheet is not crushed. The two circuit boards on 6 mm stand-offs (M3 x 10 from below), the minus bar (two M5 x 12 from below, with nuts), the fuse block (two M4 x 12 flat heads from below), the Jetson's small converter (two M2 x 10 on 4 mm spacers), the RoboClaw (four M3 x 12 on 6 mm nylon stand-offs). Everything else is held by hook-and-loop straps through the tray's slots.

**Tray in:** from the left, held 32 mm above the floor so it passes over the frame's brackets, then straight down. Four M5 x 12 with wide washers through the tabs and the floor into the nuts in the top slots of the two 600 rails, 95 and 200 mm from the rails' rear ends. The four screws stand outside the lid, so you reach them with the lid on. Snug only, about 1.5 N.m.
**The rectifier D1** (the square black block with one hole in its middle) stands on the tray over the right 290 rail. Its own screw, one M5 x 25 with two wide washers, goes through D1, the tray and the floor into a nut in that rail's top slot. Heat paste under D1 is not needed.
**Tray out:** lid off, unplug, D1's screw and the four tab screws out, straight up 32 mm, out to the left. The bucket and its two angles can stay.

The Raspberry Pi and the small IMU board sit on the floor, in front of the battery on the left, on nylon stand-offs screwed into the floor: four of 10 mm for the Pi, four of 5 mm for the IMU.
**The Pi lies with its USB sockets towards the cart's middle.** Its Bluetooth antenna (for the gamepad) is then in the outer front corner, 20 mm from any metal: do not turn it, and never put a metal cover over it.
**Hold the real IMU board on its four marks before drilling:** its hole spacing is a guess. It must lie flat and square to the cart, because it feels which way is down.
The Pi's small converter stands behind the Pi on two M2 x 8 with 4 mm spacers, in two M2 threads in the floor. The 3D LiDAR's converter sits on the right, held by sticky hook-and-loop. The 24 V converter for the brakes sits on the left beside the battery, under a strap.
**Two splash covers** (draft, 4 mm corrugated plastic, open below): the larger over the Pi and its converter, held by one strap through two slots in the floor; its side towards the cart's middle is open low down, so the cables come out and one USB socket stays reachable. The smaller over the 3D LiDAR's converter, held by sticky hook-and-loop.
**Fuse F1** (30 A, the battery's own) is in a holder in the wire, strapped to the floor right of the battery, outside the lid: you can change it without opening anything.

**On the tray, under the lid:** the big relay (K1), three relays in sockets (K2, K3, K9), the low-battery relay (K6), the fuse block, the minus bar, D1, the Jetson with its small 15 V converter, the RoboClaw, the control board (relays K4, K5, K8, the heartbeat circuit and the temperature switch TH1 are on it) and the brake board (relays K7, K10 and K11, capacitor C1 lying down with its resistor R5, the two current sensors). The brakes get their power through K9 and K11, one after the other, so one stuck relay cannot hold them off. Fuse F14 (1 A) is in a small holder in the wire beside K1; a cable tie through the two small holes in the tray holds it. R5 can get very hot if C1 fails: keep it 10 mm clear of plastic and wires.
**Every electrical part, also the small ones,** is a line in [`make/parts.csv`](make/parts.csv) marked **Electrical decides**: fuses F1, F2, F4 to F11, F13 and F14 (there is no F3 and no F12; F11, 5 A, is the brakes'), diodes, resistors, capacitor, lamps, wire. The circuit is [`wiring.md`](../2026-12-24-whole-cart-check/details/wiring.md).
Many of these boxes have guessed sizes. Lay the real parts on `cut_tray` printed on paper at 100 % before cutting it.
**Cables:** clip the motors' leads to the frame 30 mm from each motor, and clip every plug of the Pi and the Jetson within a hand's width, so a tug does not pull on the socket. Keep the two brakes' wires apart: one along the left of the floor's middle line, one 25 mm to the right of it, each in its own row of clips. These clips are not drawn.

**The switch panel** goes on the right side of the cart, outside the lid: main switch (a breaker with a black toggle), the small light switch under it, green restart button, brake release button, and three lamps: amber = brakes off, red = motor power on, white = press green now. **Press green only when the white lamp stays on:** before that the cart tests its own stop circuit, 5 to 20 seconds. Start on level ground. Three M5 x 10 with wedge washers into the outer slot of the right 600 rail. You can reach all three with the lid on.
**The brake release lets the cart roll.** Use it only to push the cart by hand, never on a slope. Its button must spring back by itself.

Battery between its four stops, not connected until the wiring has been checked by the electrical team. Two 20 mm straps, down through the floor's slots beside it, under the floor and back, pulled tight.
**Good when:** you push the battery hard by hand in every direction and it does not move.
**Battery out:** straps off, up 26 mm, back 46 mm, out to the left. The bucket can stay.

**The lid is a draft** (4 mm corrugated plastic, 75 mm high, a fan on the left, slots for the air on the right, a notch low in each side for the cables). The fan is not optional: the relays are rated to 55 degrees. Keep 20 mm free in front of the fan inside. Lid off with the bucket in place: straight up 72 mm, forward 30 mm, out to the left. The fuses are under it, so changing one of those means taking it off.

## 9. Bucket

![Step 9](steps/step_9.png)

Stand the bucket on its two angles. Drill four 5.5 mm holes in its floor, over the inner holes of the two angles, and put in the bucket's four screws (M5 x 14) from above with wide washers, lock nuts underneath. If its floor is not 3 mm thick, choose the screw again: it must come through the nut.
**Do not lift the cart by the bucket's rim.** Nobody has published how strong the rim is. The large washers of step 5 are there in case somebody does it anyway.

## 10. Anti-tip wheels and bumper (new, 25 Dec)

![Step 10](steps/step_10.png)

Two small wheels ahead of the drive wheels, 32 mm off the ground. They do nothing until the cart pitches forward (a hard stop, a shove on the mast, a caster on a lip): then they catch it at 8.6 degrees.
Each arm is one flat 1/4 in plate ([`cut_antitip_arm.dxf`](make/cut_antitip_arm.dxf)) on the **outside** of a 600 rail, at its front end. Since the ninth round each arm also has a 1/8 in plate across the frame's front face
([`cut_antitip_web.dxf`](make/cut_antitip_web.dxf)), an 84 mm piece of 1-1/4 in angle in the corner between the two, and a 20 mm rail offcut under its rear lug: with them one arm alone holds a hard shove, up and sideways.

1. On the desk, each arm: the M8 x 50 screw (class 10.9, **threaded all the way to its head**: the thin nut sits only 10 mm from the head) from outside with a **large** washer under its head, through the arm's low hole, a second large washer inside, then **the thin nut tightened hard**: the screw must not turn,
   and the two large washers must clamp the plate. Then washer, wheel, washer, lock nut. The nuts take a 13 mm wrench; hold the thin nut with a second one. Leave the lock nut just free: the wheel must spin and not rattle. Left and right arms are mirror images: the wheels are on the inside.
2. On the desk: the angle piece to the arm, two M5 x 16 from outside with lock nuts on the angle; then the web to the angle, two M5 x 16 with lock nuts behind the web. Finger tight.
3. The front end of each 600 rail and one end of each 20 mm offcut were tapped in step 0. Put the offcut on top of the rail under the arm's rear lug: one M5 x 16 through the lug into its tapped bore.
4. Four M5 x 12 with wedge washers per arm into the nuts in the rail's outer slot. Through the web: one M5 x 16 into the rail's tapped end, four M5 x 10 into nuts in the front cross rail's front slot. Loose.
5. The 400 rail (both ends tapped M5) between the two arms, one M5 x 20 with a wedge washer through each arm into its end. Turn the rail so one face looks straight ahead.
6. Square it up, then tighten everything to 5 N.m, the web's screws first, and paint a line over each. **Only the web's four slot screws hold by friction**; on paper one slips at about 1,700 N on the wheel (friction assumed 0.15)
   and the slot's lip then holds. The screws in the tapped ends and through the angle hold by their shanks. After any real catch look at the lines, the wheels and the arms.
7. Clean the rail's front face with alcohol and stick the foam on it, 413 mm long so it also covers the arms' front edges, plus a cable tie at each end.

**Good when:** both wheels spin freely; a 30 mm board slides under both with the cart level (32 mm on paper); the foam is the first thing a flat board held upright against the front touches (it stands 15 mm ahead of the wheels and the arms).
**The wheels are hard nylon, rated 75 kg rolling and 190 kg standing.** They are there to catch, not to roll on: a cart that drives on them has a fault.
Then tests 6, 7, 8, 11, 13, 14 and 15.

Pictures come from the model: `cd cad && cad run src/build_steps.py`.
