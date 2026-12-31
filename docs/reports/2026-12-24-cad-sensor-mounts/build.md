# Building it, step by step

New parts are orange in the pictures. **Drawing of 31 Dec 2026, after the first attack round: the cart for 3,500 USD in all.** Nothing has been built yet, so where the real thing disagrees with this page, the real thing is right: write it down.

**Tools, saw list, drill and tap list, how tight, what to buy:** [`make/README.md`](make/README.md). **Before you cut or buy everything:** tests 0a, 0, 1, 2, 2b and 9 in [`tests.md`](tests.md). **The brake comes first:** its maker's drawing says 32 mm long and a D-shaped hole that does not go on our shaft as it is. Measure one and file it before cutting any drive plate.

**One rule for every joint:** put the screws in loosely, check it is square, then tighten.

**Words used here.** A *rail* is the aluminium bar with a slot along each of its four sides; its number is its length in millimetres. A *slot nut* is a small nut that slides in such a slot: a screw through a plate into that nut clamps the plate to the rail. A *bracket* is the small cast corner piece that joins two rails at a right angle, with one screw and one slot nut into each. A *bore* is the round hole in a rail's end. To *tap* is to cut a thread in a hole. A *lock nut* has a nylon ring and stays where it is. A *wedge washer* is a pair of ridged washers that keeps a screw from shaking loose: both halves go under the screw's head, glued together as they come. *Threadlock* is a drop of glue for threads: metal only, never on plastic.
**Sides:** front is where the foam bumper and the small sensors are; left and right are as you stand behind the cart and look forward.
**It can be pushed over.** On paper a steady push of 60 to 85 N (6 to 9 kg) at the bucket's rim tips it sideways, 50 to 60 N at the top of the mast. So nobody leans on it: put a label **"do not lean, sit or climb"** on the bucket's rim.
**Nobody rides on it.** The brakes balance about 51 kg in all on a 1:12 ramp: with a child of 31 kg on the empty cart it rolls away. Never leave it standing on a ramp without somebody at it.
**Keep half a metre from any drop higher than 8 cm, cross a kerb only at a ramp, and never drive backwards near one.** In simulation it tips off a drop of 12 cm met at an angle, backwards already at 10.
**Not in rain, snow or slush:** covers keep splashes off, not water.
**With a dead battery the brakes are locked:** it does not roll by itself. **To move it:** food out first. Tie a rope to **both ends** of the bumper bar, beside the arms (the bar is only 10 cm above the ground). One person lifts the front by it until the drive wheels are off the ground, about 9 kg, and rolls it on its casters; **a second one walks beside it and holds the bucket's rim:** lifted like that it goes over sideways from about 20 to 30 N, a third of the usual (sums, not tried). Or two people lift the whole cart.
**Lifting the finished cart:** two people, by the two top side rails (the 450 rails beside the bucket). Never by the bucket's rim, the mast or the post.

## 0. Before step 1: saw, tap, drill, sort

**The metal plates come from the waterjet:** [what to bring, check and finish](make/README.md#plates-on-the-waterjet). Do the dirty work first. Metal chips and cutting oil must stay away from the electronics.

1. **Try one bar first:** a slot nut, a bracket and an M5 x 8 on a piece cut from the bar with the most left over (bar 10). If the nut does not go in, or an M5 x 8 through a 1/8 in plate touches the slot's bottom, stop and tell the team. Then saw every rail as the [bar table](make/README.md#saw) lays them out, file the ends square and write each length on it.
2. **Tap every rail end the list marks, now, all M6:** both 600 rails at one end (that end is the front), the 640 mast at one end (top), the 400 rail and both 347.3 rails at both ends, the two 20 mm offcuts and the 80 mm offcut at one end. How: [drill and tap](make/README.md#drill-and-tap).
3. Drill the mast, the 80 mm offcut and the two 568 rails of the front post straight through, two 5.5 mm holes each, as that list says. Drill and countersink the plates and the angles. **Break every edge of every plate and rail with a file, and every corner:** waterjet and saw leave them sharp enough to cut a hand, and wires lie on some of them. Brush the chips out of every slot.
4. Sort the screws by size into labelled cups. **Never use a longer screw than the list says:** a long one bottoms out in a slot, or goes into a sensor.

## 1. The floor frame

![Step 1](steps/step_1.png)

A flat ladder of eight rails, all lying on the table. Work on a flat table, right way up.

1. Lay the two **600** rails along the table, parallel, 360 mm of air between them, tapped ends at the same end: that end is the front.
2. Put the four **360** rails across between them. Measure from the rear ends of the 600 rails to the rear face of each cross rail: **0** (flush with the rear ends), **310** (under the battery), **430** (at the drive axle) and **580** mm (flush with the front ends).
3. The two **290** rails lie along the cart between the first and the second cross rail, each with 55 mm of air to the 600 rail beside it. The casters hang under them later.
   Where the big parts sit, all measured along a 600 rail from its rear end, to check the drawing against the metal:

   | Part | mm from the rear end |
   | --- | --- |
   | casters: middle of the plate's four holes | 80 |
   | wheel shaft (middle of the drive plates' large hole) | 440 |
   | bucket's two angles: middle of their flat leg | 120 and 320 |
   | electronics tray's four screws | 95 and 200 |

4. Join them with 10 brackets, in the inside corners the picture shows: 6 where the first three cross rails meet the 600 rails, 4 at the ends of the 290 rails. **The front cross rail has none:** point 5 holds it. A bracket comes with its two screws and two nuts; its nuts can be put into a slot from the side, also later.

5. **The two webs** ([`cut_antitip_web.dxf`](make/cut_antitip_web.dxf), 1/8 in) go flat across the frame's front face, one left, one right, their long part hanging down: hold the frame's front end over the table's edge, or turn it upside down. Each: one M6 x 20 into the 600 rail's tapped end, four M5 x 8 into nuts in the front cross rail's **front** slot (eight nuts, slide them in first). Check the diagonals, then tighten, threadlock and a paint line.
   **Only these four slot screws hold by friction;** on paper one slips at about 1,350 N on the anti-tip wheel (friction assumed 0.15) and the slot's lip then holds. The M6 holds by its shank.

**Slide the loose M5 slot nuts in now.** Most of these slots are covered later by the floor or a plate, and a nut cannot be added then without taking things off. Leave each nut roughly where its part will be (step pictures 2 to 9) and put a strip of tape over the slot's open end so none falls out.

<!-- cad:nuts_frame -->
| Rail | Slot | Nuts | For |
| --- | --- | --- | --- |
| left 600 rail | inner side | 5 | drive plates to the lower side rails 5 |
| left 600 rail | outer side | 4 | anti-tip arms to the lower side rails 4 |
| left 600 rail | top | 3 | floor to the rails 1, electronics tray, through its tabs and the floor into the lower side rails 2 |
| left 600 rail | underside | 2 | casters, up into the rails 2 |
| right 600 rail | inner side | 5 | drive plates to the lower side rails 5 |
| right 600 rail | outer side | 7 | anti-tip arms to the lower side rails 4, switch panel 3 |
| right 600 rail | top | 3 | floor to the rails 1, electronics tray, through its tabs and the floor into the lower side rails 2 |
| right 600 rail | underside | 2 | casters, up into the rails 2 |
| rear cross rail (360) | rear side | 1 | rear mast, straight through into the two rear cross rails 1 |
| cross rail at the drive axle (360) | front side | 2 | front post, straight through each rail into the two cross rails behind it 2 |
| cross rail at the drive axle (360) | top | 2 | floor to the rails 2 |
| front cross rail (360) | front side | 8 | webs into the front cross rail 8 |
| front cross rail (360) | top | 6 | 2D LiDAR's printed stool to the rails 2, curb-sensor blocks to the front cross rail 4 |
| cross rail under the battery (360) | top | 2 | floor to the rails 2 |
| left 290 rail | underside | 2 | casters, up into the rails 2 |
| right 290 rail | underside | 2 | casters, up into the rails 2 |
| **all** | | **56** | |
<!-- /cad:nuts_frame -->

The two nuts for the battery stops are not in this table: they go into the stops themselves, in step 4. **From here to the end of step 3 the frame lies upside down.**
**Good when:** both diagonals measure the same within 1 mm and it does not rock on the table.

## 2. Motors and drive plates (frame upside down)

![Step 2](steps/step_2.png)

![One drive side, cut in half](drive_side.png)

Each side now has a **brake**: a spring clamps the shaft, and only electricity lets go. So the wheel is locked when the E-stop is pressed or the battery is dead.
Build each side on the desk first, **in the order of** [one drive side](make/README.md#one-drive-side). No nut is hidden behind the brake. Do test 10 on it.
To turn the shaft by hand, the brake needs its 24 V from a bench supply (0.5 A). Without it, it should not turn: that is the brake working.
Then bolt both plates to the 600 rails, and join them with the two 347.3 rails (one M6 x 20 with threadlock through the plate into each tapped end). Each plate is held to its 600 rail by five M5 x 12 with wedge washers, into the five nuts of the rail's inner slot. The notch in a plate's top goes over the cross rail right above the motor, two of its five screws are behind the notch and three in front.
Screw two brown resistors to the inside of each drive plate, one lying above the motor, one standing behind it, **two** M3 x 20 with lock nuts each, with heat paste under them. A resistor has two ears, at opposite corners. The plate's file has four holes for each, because the left and the right plate use different ones: use the two under the real resistor's ears. Two and not one: if a wire comes off one of them, the cart still stops nearly straight. They get hot when they slow the cart: keep wires off them.
**Good when:** with the brake's 24 V on, each shaft turns by hand without a tight spot. With it off, neither turns.

## 3. Wheels and casters (still upside down)

![Step 3](steps/step_3.png)

**First, a soft strip beside each tyre:** the soft side of adhesive hook-and-loop, 110 mm long, on the outside of both lower rails right above the axle. It closes the gap to the turning tyre to 3 mm, so that no finger is pulled in (1.5 to 4 mm is right).
**Then a ring inside each wheel:** cut two rings from what is left of the corrugated sheet, 136 mm across with a 60 mm hole, lay one inside each wheel against its web and tie it through the openings with four cable ties. A finger would otherwise fit through the turning wheel. Measure the real openings: the ring must cover them.
**Hub first, wheel second:** once the wheel is on, its clamp screw is hard to reach. Slide the 3.5 mm ring on the shaft, then the hub, flat side outwards. **Push the hub hard against the ring, and the ring against the bearing**, and tighten its clamp screw. The ring keeps the wheel from
moving in; the thin collar on the other side of that bearing keeps it from moving out. Pull and push the hub: it must not move. Then hold the wheel against it and put in the four M4 x 16 from the outside, **each with a 9 mm washer: the wheel is plastic, tighten to 1 N.m only, no threadlock** (it can crack the plastic). A paint line over each, and look at them after the first kilometre: plastic creeps.
Casters: four M5 x 10 each, **one large washer, 20 mm across and about 1.3 mm thick, under each head**, up into the nuts in the undersides of the 600 and the 290 rails. Not longer: an M5 x 12 touches the bottom of the slot before it clamps. The caster's plate is drawn 4 mm thick; if the real one is thinner or thicker, tell the team before tightening. The casters have rubber tyres (decided 26 Dec). **Weigh them:** they are drawn as 1.0 kg each, and the brakes hold twice the cart's pull on a ramp only up to 20.57 kg for the whole empty cart.
**Good when:** 3 mm of air between the tyre and the soft strip, never more than 4, and both casters swing all the way round.

**Then the anti-tip arms and the bumper, still upside down:** nothing is in the way yet.
Two small wheels ahead of the drive wheels, 31.6 mm off the ground. They do nothing until the cart pitches forward (a hard stop, a shove on the mast, a caster on a lip): then they catch it at 8.6 degrees.
Each arm is one flat 1/4 in plate ([`cut_antitip_arm.dxf`](make/cut_antitip_arm.dxf)) on the **outside** of a 600 rail, at its front end. An 84 mm piece of 1-1/4 in angle joins it to the web of step 1, and a 20 mm rail offcut lies under its rear lug: with them one arm alone holds a hard shove, up and sideways.

1. On the desk, each arm: the M8 x 50 screw (class 10.9, **threaded all the way to its head**: the thin nut sits only 10 mm from the head) from outside with a **large** washer under its head, through the arm's low hole, a second large washer inside, then **the thin nut tightened hard**: the screw must not turn,
   and the two large washers must clamp the plate. Then washer, wheel, washer, lock nut. The nuts take a 13 mm wrench; hold the thin nut with a second one. Leave the lock nut just free: the wheel must spin and not rattle. Left and right arms are mirror images: the wheels are on the inside.
2. On the desk: the angle piece to the arm, two M5 x 16 from outside with lock nuts on the angle. Finger tight.
3. **Lay the frame on two pieces of wood 40 mm high:** the next parts stand past the rails' top. The front end of each 600 rail and one end of each 20 mm offcut were tapped in step 0. Put the offcut on the rail under the arm's rear lug: one M6 x 20 through the lug into its tapped bore.
4. Four M5 x 12 with wedge washers per arm into the nuts in the rail's outer slot, then the angle piece to the web, two M5 x 16 with lock nuts behind the web. Loose.
5. The 400 rail (both ends tapped M6) between the two arms, one M6 x 20 through each arm into its end. Turn the rail so one face looks straight ahead.
6. Square it up, then threadlock and tighten everything to 4 N.m, and paint a line over each. After any real catch look at the lines, the wheels, the arms and the webs.
7. Clean the rail's front face with alcohol and stick the foam on it (bought as 3/4 x 5/8 in, the 5/8 forwards), 413 mm long so it also covers the arms' front edges, plus a cable tie at each end.

**Good when:** both wheels spin freely, and after turning it over: a 30 mm board slides under both with the cart level (31.6 mm on paper); the foam is the first thing a flat board held upright against the front touches (it stands 15 mm ahead of the wheels and the arms).
**The wheels are two discs of acetal that we saw and bore ourselves: nobody rates them.** On paper they take 179 kg standing, and under 10 kg while rolling. They are there to catch, not to roll on: a cart that drives on them has a fault.

**Now turn it over.**

**Then the rock test, it matters more than it looks.** On a floor you know is flat, press on each corner. If the cart rocks, one caster is high: put thin washers under all four screws of the short one until nothing rocks and a sheet of paper is gripped under all four wheels. **Longer screws with it, or they barely hold:** 1 or 2 mm of washers need M5 x 12, 3 mm need M5 x 14 (twelve spares are on the list). In the simulator a caster 3 mm off made a drive wheel lose grip, and more trips failed.

## 4. The floor

![Step 4](steps/step_4.png)

The floor is one sheet of 4 mm corrugated plastic, 572 x 400 mm, flutes along the cart, cut with a knife from `cut_floor` printed at 100 %, with two windows under the electronics tray. The battery stands over two cross rails; the tray lies on the 290 rails and on the rib between the windows.

1. On the desk: screw the two 36 mm battery stops on the floor's top, behind the battery's place, one M5 x 10 each **from below** into a slot nut in the stop: a wide washer under the head, a sleeve through the sheet, a thin washer between the sleeve and the stop. Each has two round holes: the front one is for the 15 Ah battery (137 mm), the rear one, 23 mm back, for a 20 Ah one (160 mm). Punch the rear pair only if that one is ever bought. In front the front post stops the battery.
2. Lay the floor on the frame. In each of its six screw holes, first a **thin washer** (10 mm across) on the rail, then a metal sleeve (8 mm outside, 3 long) on it: the screw then presses on metal and not on the soft sheet. **Never the sleeve without the washer:** it is hardly wider than the rail's slot and sinks into it. Six M5 x 10 with wide washers: two in the round holes over the cross rail at the drive axle, four in long holes. Behind the battery the tray's four screws hold the floor, in step 8.
3. A nut that is not under its hole: push it along with a small screwdriver through the hole.
4. Fold a strip of the soft hook-and-loop over the edge of each 22 mm hole. The motors' wires go through them, the thick motor wires on one side, the thin encoder cable on the other, as far apart as the hole allows.

**Good when:** the floor lies flat, and no screw head stands proud of its washer.

## 5. The bucket frame

![Step 5](steps/step_5.png)

1. Four **160** rails stand upright on the two 600 rails: one at each rear end, and one over each end of the cross rail at the drive axle (430 mm from the rear ends). Two brackets each. **The lower bracket of each rear upright lies across the cart,** on the rear cross rail, all others along it: those two keep the frame square when somebody pushes from the side.
2. On top of them the two **450** rails, along the cart, and between those the two remaining **360** rails: one at the rear ends, one flush with the front ends. Brackets as in the picture (12 in this step).
3. The bucket's two aluminium angles (3/4 x 1/16 in, 398 mm) go across the cart: flat leg on top of the two 450 rails, upright leg hanging between them. One M5 x 8 at each end with a **large washer, 20 mm across and about 1.3 mm thick**, under its head. The large washer spreads the load over the thin tab: with a small one the tab bends if someone lifts the cart by the bucket.

Slot nuts for this step, before the rails are closed in:

<!-- cad:nuts_top -->
| Rail | Slot | Nuts | For |
| --- | --- | --- | --- |
| left 450 rail | top | 2 | the bucket's two angles to the top side rails 2 |
| right 450 rail | top | 2 | the bucket's two angles to the top side rails 2 |
| rear top cross rail (360) | rear side | 1 | rear mast, straight through into the two rear cross rails 1 |
| rear top cross rail (360) | underside | 2 | near sensors' holders under the rear top cross rail 2 |
| front top cross rail (360) | front side | 2 | front post, straight through each rail into the two cross rails behind it 2 |
| **all** | | **9** | |
<!-- /cad:nuts_top -->

**Good when:** the top is square and level with the bottom.

## 6. The two posts

![Step 6](steps/step_6.png)

Slot nuts first:

<!-- cad:nuts_posts -->
| Rail | Slot | Nuts | For |
| --- | --- | --- | --- |
| rear mast | left side | 2 | stop button's rail piece to the mast 2 |
| front post, left rail | left side | 2 | 3D LiDAR's two side plates 2 |
| left 140 piece behind the 3D LiDAR | front side | 2 | 3D LiDAR's plate to its two rail pieces 2 |
| left 140 piece behind the 3D LiDAR | left side | 2 | 3D LiDAR's two side plates 2 |
| front post, right rail | right side | 2 | 3D LiDAR's two side plates 2 |
| right 140 piece behind the 3D LiDAR | front side | 2 | 3D LiDAR's plate to its two rail pieces 2 |
| right 140 piece behind the 3D LiDAR | right side | 2 | 3D LiDAR's two side plates 2 |
| **all** | | **14** | |
<!-- /cad:nuts_posts -->

**Front post:** two **568** rails side by side, 40 mm across together. They stand on nothing: they lean flat against the **front** of two cross rails, the lower one at the drive axle and the front top one, their feet level with the underside of the frame; the floor has a window for them. Each rail is held by two M5 x 25, straight through it from the front, a wide washer under each head, into a nut in the slot of the cross rail behind: one 10 mm above the foot, one 180 mm higher. The low two are reached straight from the front, below the floor: 110 mm are free ahead of them. The front post has 4 M5 x 25 in all.

**Rear mast.** The rear mast (20 x 20, 640 long) leans in the same way against the **back** of the two rear cross rails, tapped end up, its foot level with the underside of the frame. The mast has 2 M5 x 25, from behind.

**Push hard on each before you go on:** nothing may turn or creak. These six screws hold the 3D LiDAR and the stop button: threadlock, a paint line, and look at them first after the first kilometre.

On the mast, from the top down:

1. **GPS plate on top with one flat-head M6 x 16** into the mast's tapped end, a drop of threadlock on it, no washer. **The plate first, the antenna after:** the antenna sits over that screw. The hole is 20 mm from the plate's edge, not in the middle: **the long side of the plate points to the right,** so that a hand comes straight down on the stop button. Only that one screw keeps the plate from turning (about 60 N at its long end does it): a paint line across plate and mast, and a daily look, or it ends up over the stop button. Stick foam tape round the plate's edges: they are at a child's eye height. Then the antenna on the plate. How it is fixed depends on the antenna that comes in the GPS kit: nobody publishes its size or holes. Look first, then drill. The plate is aluminium, so the antenna's magnet does not hold it.
2. **The stop button faces UP,** on the mast's left side, so a hard slap pushes the cart onto the ground and not over. The 80 mm rail offcut goes against the mast's left face, its tapped end up, 554 mm above the ground: two M5 x 25 straight through it into the mast's left slot, a wide washer under each head. On top the stop button's shelf with one flat-head M6 x 16, threadlock, **its long end to the rear, its sunk face up**; the shelf's straight edge lies against the mast, so it cannot turn. Then the box on the shelf with the screws that fit the real one. **Only the box's left knock-out can be reached here.** The second gland goes into its blank rear wall: drill 20.5 mm there with the step drill, before the box goes on the shelf. The button's top is 655 mm above the ground; Above it the way is free for a fist: the GPS plate stands to the right of the mast. A narrow hand comes straight down; a flat one comes from the left or from behind; from the right the mast is in the way.
3. Three cable clips in the mast's left slot, 435, 340 and 245 mm above the ground, for the cables of the E-stop and the antenna.

Then the 3D LiDAR's holder. On the desk: the sensor plate on the two 140 rails with four M5 x 8, **without the LiDAR**. Then the two side plates, four M5 x 8 each with threadlock: two into the post, two into the 140 rail. **Foam tape on the front and top edges of these three plates:** they stand at a child's eye height.
**Do tests 4, 5 and 12 now,** with a 230 g stand-in on that plate, before anything that costs money goes on. Never pull the cart by the mast.

**Near sensors, at the back** (tests 7a and 7b first, with one of them). Each sensor goes into its printed holder from behind, two M2.5 x 8 through its ears, turned in by two fingers: they cut their own thread. The holder hooks over the rear edge of the rear top cross rail from below, 150 mm left and right of the middle: one M5 x 10 with a wide washer up into the rail's lower slot. The sound face looks straight back, 352 mm above the ground. Keep cables and straps out of its view, 40 degrees to every side.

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
| middle of the E-stop button | 636 |
| bucket rim | 607 |
| place kept for a camera, the middle of its lenses | 445 |
| 2D LiDAR, its top | 312 |
| 2D LiDAR, its scanning plane | 300 |
| curb sensors | 250 |
| top of the floor | 209 |
| underside of the frame | 185 |
<!-- /cad:heights -->

## 7. Sensors

![Step 7](steps/step_7.png)

Screw each sensor to its plate or print **on the desk first**, then the plate to the cart. **Never use a longer screw than the list says:** it goes into the sensor.

- **3D LiDAR:** take its plate off the 140 rails again, screw the LiDAR on from behind with four M3 x 8 flat heads (threadlock, about 0.6 N.m). **Its cable must leave straight up, between the two upper M5 screws:** the holes fit in four positions, and in the other three the cart sees the ground as a wall and stands still. The four holes are not the same left and right, so look which face of the plate is the front: the screw heads sink into the back. Then put the plate back with its four M5 x 8.
- **2D LiDAR:** four M2.5 x 8, each with a 0.5 mm washer, up through the printed stool, **0.2 N.m, two fingers:** they press on plastic now, their little sleeves are gone. Then the stool on the front cross rail: under its whole foot the metal strip of 96 x 18 x 1.6 mm (saw list), then two M5 x 16, each through a metal sleeve in the print, its head straight on the sleeve. No single washers under the foot: the LiDAR would rock.
- **Curb sensors:** each board on its printed block with two M2 x 5, which cut their own thread in the print: turn them in once, by two fingers. The board weighs 1 g. Solder the pins straight, not angled, and bend the wires down right at the plug and tie them: a wire in front of the sensor stops the cart. Each block on the front cross rail, its middle 150 mm left or right of the cart's middle, with two M5 x 16, each through a sleeve; a **thin washer lies under each sleeve,** in the round recess below the foot. **The left and the right block are different: both sensors look 18 degrees outward.** Swapped, they look at each other's side and a kerb beside the path is missed. **The third board goes on the slanted seat at the front of the 2D LiDAR's stool,** two M2 x 5 again, straight ahead: put it on before the stool goes on its rail. Its wires run down the stool's front, tied through its side windows, never across a view.

**No camera and no lights are bought.** The place for a camera is the front of the post, 445 mm above the ground: keep it free of cables. Without lights the cart drives by day only.

## 8. Electronics

![Step 8](steps/step_8.png)

Strap and wire everything on the tray at a desk. The tray is 4 mm corrugated plastic, cut with a knife from `cut_tray` printed at 100 %. It has four tabs that reach out to the two 600 rails.

**What is screwed to the tray, before it goes in:** push a metal sleeve (8 mm outside, 7 long, it goes through the floor too) into each of the four tab holes: it stands on a thin washer on the rail and carries the screw's force, so the soft sheet is not crushed. The control board and the brake board on four 6 mm stand-offs each (M3 x 20 from below, lock nuts on top), the fuse block (two M4 x 12 flat heads from below), the RoboClaw (four M3 x 20 on 6 mm nylon spacers, snug). Everything else is held by hook-and-loop straps through the tray's slots.

**Tray in:** from the left, held 32 mm above the floor so it passes over the frame's brackets, then straight down. Four M5 x 14 with wide washers, sleeves and the thin washers below them, through the tabs and the floor into the nuts in the top slots of the two 600 rails, 95 and 200 mm from the rails' rear ends. The four screws stand outside the lid, so you reach them with the lid on. Snug only, about 1.5 N.m.
**The rectifier D1** (the square black block with one hole in its middle) stands on the tray, held by a cable tie through the two slots beside it. No screw: its hole is made for a thinner one than M5. It works for a moment only, when the power is cut, so it needs no cooling.
**Tray out:** not a quick job: about 45 wires end on it. Put a numbered label on every wire end when you make it (the numbers of the [wire list](../2026-12-24-whole-cart-check/sims/wiring/wire_list.csv)). Then: battery unplugged, lid off, wires off, the four tab screws out, straight up 32 mm, out to the left. The bucket and its two angles can stay.

The Raspberry Pi and the small IMU board sit on the floor, in front of the battery on the left, on nylon stand-offs through the floor with a nylon nut below: four of 10 mm for the Pi, four of 5 mm for the IMU.
**The Pi lies with its USB sockets towards the cart's middle.** Its Bluetooth antenna (for the gamepad) is then in the outer front corner, 20 mm from any metal: do not turn it, and never put a metal cover over it.
**Hold the real IMU board on its four marks before drilling:** its hole spacing is a guess. It must lie flat and square to the cart, because it feels which way is down, **with the x arrow printed on it pointing to the cart's FRONT:** turned round it fits as well, and then the cart takes a ramp up for a ramp down.
The Pi's small converter stands behind the Pi on three M2 x 12 with 4 mm spacers and nuts: 25.4 mm square, and where its three holes are is a guess, so mark them with the real board. The 24 V converter for the brakes sits on the right beside the battery, under a strap; the 3D LiDAR's converter behind it, held by sticky hook-and-loop. In the front right corner: the GPS board on foam tape, and the **radio stop's board** on four 6 mm stand-offs through the floor (M3 x 20 from below), **its antenna towards the cart's middle.** Keep 10 mm in front of that edge free of metal and lay no wire over it.
**The borrowed Jetson** has its place on the floor left of the battery, under two straps, with its converter behind it. It is not arranged yet, and the cart drives and stops without it.
**Four splash covers** (draft, 4 mm corrugated plastic, open below): over the Pi and its converter, with windows under its roof at both ends so the warm air gets out (**on the bench first: 30 minutes of `tools/pi5_load` with the cover on, the chip must stay under 80 degrees; if not, leave this cover off in dry weather**), held by one strap through two slots in the floor, its side towards the cart's middle open low down, so the cables come out and one USB socket stays reachable; over the 3D LiDAR's converter; one over the GPS board and the radio stop's board together, one wide window at the rear for all their wires, so **lay the GPS board with its USB end to the rear** (in front the curb sensor's block is in the way), and cut that window with the real board in hand; over the Jetson, both ends open for its fan.
**Small parts with no place in the drawing:** fuses F9 and F10 hang in their wires beside the RoboClaw; the Pi's signal isolator (12 x 10 mm) is taped to the tray between the RoboClaw and relay K6; the 2D LiDAR's USB board is strapped behind the 2D LiDAR; the I2C splitter lies under the Pi's cover. Tape or a strap, nothing screwed.
**Fuse F1** (30 A, the battery's own) is in a holder in the wire, strapped to the floor right of the battery, outside the lid: you can change it without opening anything.

**On the tray, under the lid:** the big relay (K1), four relays in sockets (K2, K3, K9, K12), the low-battery relay (K6), the fuse block with its minus bar, D1, the RoboClaw, the control board (relays K4, K5, K8, the heartbeat circuit and the temperature switch TH1 are on it) and the brake board (relays K7, K10 and K11, capacitor C1 standing up with its resistor R5, the two current sensors). The brakes get their power through K9 and K11, one after the other, so one stuck relay cannot hold them off. Fuse F14 (1 A) is in a small holder in the wire beside K1; a cable tie through the two small holes in the tray holds it. R5 can get very hot if C1 fails: keep it 10 mm clear of plastic and wires.
**Every electrical part, also the small ones,** is a line in [`make/parts.csv`](make/parts.csv) marked **Electrical decides**: fuses F1, F2, F4 to F11, F13 and F14 (there is no F3 and no F12; F11, 5 A, is the brakes'), diodes, resistors, capacitor, lamps, wire. The circuit is [`wiring.md`](../2026-12-24-whole-cart-check/details/wiring.md); its part names are older than the shopping list, see the note at its top.
Many of these boxes have guessed sizes. Lay the real parts on `cut_tray` printed on paper at 100 % before cutting it. **Cut the tray and the lid last, when the real boards lie on the print.** The three boards are laid out since 30 Dec (Electrical, reviewed by nobody), but some of their parts have guessed shapes. The brake board's capacitor stands 64 mm high; under the lid are 71.
**Cables:** clip the motors' leads to the frame 30 mm from each motor, and clip every plug of the Pi and the Jetson within a hand's width, so a tug does not pull on the socket. Keep the two brakes' wires apart: one along the left of the floor's middle line, one 25 mm to the right of it, each in its own row of clips. These clips are not drawn.

**Write the names on the panel with the paint marker:** the green button START, the black one above it **BRAKES OFF, NEVER ON A SLOPE,** the breaker MAIN SWITCH, and beside the lamps: amber BRAKES OFF, red MOTORS LIVE, white PRESS GREEN NOW. Without words the two buttons look alike, 47 mm apart, and the black one lets the cart roll.
**Measure both real buttons, with their contact blocks, and the main switch before you print the panel:** they are drawn 42 mm high with 5 mm between them, and that is not their maker's figure.
**The switch panel** goes on the right side of the cart, outside the lid: main switch (a breaker with a black toggle), green restart button, brake release button, and three lamps: amber = brakes off, red = motor power on, white = press green now. **Press green only when the white lamp stays on:** before that the cart tests its own stop circuit, 5 to 20 seconds. Start on level ground. It is printed, and it also fits turned over, which is wrong: **the cut-away corner goes low and to the FRONT, away from the turning tyre; the main switch is at the rear.** Its front edge stands 385 mm from the 600 rail's rear end. Three M5 x 10 with wide washers into the outer slot of the right 600 rail, snug, about 1.5 N.m, no threadlock on plastic. You can reach all three with the lid on.
**Hold the real brake release with its four contact blocks behind the panel first:** two blocks deep, about 74 mm. It sits in the upper hole, where that much is free.
**The brake release lets the cart roll.** Use it only to push the cart by hand, never on a slope. Its button must spring back by itself.

Battery on the floor: its rear end against the two stops, a strip of foam tape 3 mm thick between its front end and the front post. Not connected until the wiring has been checked by the electrical team. Two 20 mm straps, down through the floor's slots beside it, under the floor and back, pulled tight. Where a strap crosses the sheet's flutes, press them flat first with a ruler's edge: they would crush later and the strap would go loose. The same under the tray.
**Good when:** you push the battery hard by hand in every direction and it does not move.
**Battery out:** its plug apart, both straps off, straight up between the two angles and out. How far, and past what: [battery out](make/README.md#battery-out). The bucket stays.

**The lid is a draft** (4 mm corrugated plastic, 75 mm high, a fan on the left, slots for the air on the right, a notch low in the left side, three in the front and two in the rear for the cables). **The large rear notch, on the right, is for wire 4:** the fuse block's rear stud stands 1 mm from the wall, so its thick minus wire goes straight out through it. The rings on the block's front stud point to the cart's middle, away from K1. The fan is not optional: the relays are rated to 55 degrees. Keep 20 mm free in front of the fan inside. It is held by two straps over it, each down through a slot in the floor on both sides and round the lower side rails. The fan sits outside on its left wall with a guard over it; its two wires end in lever splices, so it comes off with the lid. Lid off with the bucket in place: straps open, straight up 72 mm, forward 30 mm, out to the left. The fuses are under it, so changing one of those means taking it off.

## 9. Bucket

![Step 9](steps/step_9.png)

Stand the bucket on its two angles. Drill four 5.5 mm holes in its floor, over the inner holes of the two angles, and put in the bucket's four screws (M5 x 16) from above with wide washers, lock nuts underneath. The floor is drawn 5 mm thick; if the real one differs, choose the screw again: it must come through the nut.
**Then the foam block, it is not packing material. It stands at the FRONT of the bucket: write FRONT with an arrow on the block and on the bucket.** The bucket's four holes fit turned round too; with the block at the rear, food tips the cart much sooner (about 1.25 times a hard stop on a ramp instead of 1.6). So look at the arrow whenever the bucket has been off. What it does: it keeps 5 kg of food from standing right over the drive axle, where a hard stop on a ramp would tip the cart. Five pieces of 1 in insulation board, glued (**foam-safe glue only:** ordinary contact glue melts it) and taped to a hollow block 125 mm deep, as wide and as high as the box inside: a back of 256 x 211, two sides and a middle rib of 100 x 185 and a top of 100 x 256, with a piece of the corrugated sheet glued on top. The rib and the sheet are there because the top is a shelf: a 5 kg bag put down on it would have broken it (on paper 1.3 times its strength, now 0.65). It is open to the box's front wall and to its floor, so nothing can be put into it. Cut the lower edge of each side free of the front screw heads. Push it against the box's **front** wall. Behind it two M5 x 12, one through each side wall, heads outside, so it cannot slide back; where each nut presses, glue a 40 x 40 mm piece of the corrugated sheet on the block. Write **"never take out, nothing on top"** on it: its top is a shelf level with the rim, and 5 kg up there brings the tipping margin from 1.60 down to about 1.26, under the 1.5 we ask.
**Do not lift the cart by the bucket's rim:** two people, by the two top side rails (450), one on each side. Nobody has published how strong the rim is. The large washers of step 5 are there in case somebody does it anyway.

Then tests 6, 7, 7c, 11, 13, 8, 14 and 15, in this order. Tests 7a, 7b and 7d are done on the bench, long before.

Pictures come from the model: `cd cad && cad run src/build_steps.py`.
