# Trying it in real life

The computer check assumes perfect parts, perfect joints and perfect material. A real test looks for what we assumed wrong. Engineers do it like this:

1. **Say the pass number before you test.** Otherwise any result looks fine.
2. **Cheapest first.** One scrap plate can save five.
3. **Change one thing at a time,** or you will not know what fixed it.
4. **Write down what you measured, also when it fails.** A photo with a ruler in it is enough. The number goes back into the CAD.
5. **Load slowly, with a stand-in for the sensor.** A bag of rice or a printed block, never the real LiDAR.

You need: digital calipers, a luggage scale, a phone, a paint marker, hex keys, a torque wrench, safety glasses. Tests are in the order to do them, but for test 9, which has two halves: its motor plate comes before anything is cut, its tray before the tray is cut. 0a, 0, 1, 2, 2b and that half of 9 come before the rest is cut.

## 0a. Is the brake what we think it is? (both brakes, before cutting any drive plate)

The whole drive side is drawn around this brake. Its maker's drawing (picture dated 23 Aug 2023) says 32 mm long, a D-shaped hole, its own three M4 x 8. **Nobody has measured one.** Both are bought as test parts.

- **You need:** the two SWB-03 brakes, the motor from test 0, the 24 V converter or a bench supply, a needle file, a piece of any 3 mm metal scrap with a 16 mm hole and three M4 threads on a 48 mm circle (not from our own sheet, all of it is laid out), and four 4.5 mm holes at the corners of a 16 mm square round the same middle, **countersunk on the brake's side** so that no head stands proud under the brake: they hold the motor.
- **Measure and write down, on both:** its length over everything that sticks out; that the thin 3 mm plate is the side with the screw ends; how far the three screws stick out (we drew 4.0 mm); the flat inside the hub, from the middle (3.1 to 3.3 on the drawing); its two set screws, and that they are 60 degrees apart. Where the wire comes out.
- **Do:**
  0. **Run it in first:** the maker's 2.0 N.m is a highest value, and a new brake often holds less. Six to eight times, let it slip round once, clamped, slowly, by the tyre (after step 3 of this list), then measure.
  1. 24 V off: try to turn the hub by hand. 24 V on: it must turn freely, and the current is 0.48 A, plus or minus 10 %. Turn the supply down to 21.6 V: it must still let go. Then turn it down slowly and **write down the voltage where it clamps**: the delay depends on it (we assumed 8 V).
  2. File the hub's flat about 0.4 mm deeper until the motor's shaft slides in without a hammer. Put the hub on, tighten its two set screws on flats, threadlock. Before that, screw the motor to the back of the scrap plate with four M4 x 10 flat heads: with nothing holding it, it would turn with the shaft and the reading with the brake open would mean nothing. Then slide the brake over the shaft and screw it to the front. Clamp the plate in a vice.
  3. Fix the wheel to the shaft and pull at the edge of the tyre with the luggage scale, along the direction it rolls: **once with the brake open (24 V on), once clamped.** The difference is the brake. Five times each way. Then mist the brake with water and do it again.
  4. Paint a line across hub and shaft. **50 reversals at 2 N.m:** still clamped, pull the tyre to 2.1 kg **plus the reading with the brake open from step 3,** one way, then the other way; that is one. Fifty of them.
  5. With its printed cover on, leave it at 24 V for one hour. Measure the coil and the plastic. **Still hot:** write down the current, 0.33 A or more at 24 V (the cart stops itself under 0.30). Off for 5 seconds, then on at 21.8 V: the hub must turn freely. Five times. A brake that opens cold may stay shut warm, and then the motors push against it.
- **Pass:** 32.7 mm long or less; it goes on the filed hub; nothing slips under a difference of **2.1 kg** at the tyre, dry and wet (that is the 2.0 N.m its maker gives, and what holds a loaded cart twice over on a 1:12 ramp); after the 50 reversals the paint line is whole and there is no play; the plastic stays under 70 degrees; hot, it opens five times out of five.
- **Fail tells you:** 33 to 34 mm long: it still fits with 38 mm spacers ([`CHANGE-IT.md`](../../../cad/CHANGE-IT.md)). Longer: stop, the drive side must be drawn again. It slips earlier than 2.1 kg: **the brakes hold less than twice the cart's pull; write the number down and tell the project lead, do not lower the target.** Under 1.05 kg two of them do not hold the loaded cart at all. What twice over still allows: at 1.9 N.m 3.7 kg of food instead of 5, at 1.8 2.5 kg, at 1.5 none.
  The hub slips on the shaft: stop, see "One drive side" in [`make/README.md`](make/README.md#one-drive-side). **Do not drill a hole through the shaft:** it is the axle. Too hot: more openings, or no cover.

## 0. Is the motor's shaft strong enough? (one motor, before cutting the second side)

The shaft is the axle, and goBILDA does not say which steel it is. If it is soft, a hard sideways skid bends it. So find out for the price of **one** side.

- **You need:** one of the two motors, one wheel, one hub, two bearing blocks, one thin collar with its shim, one 3.5 mm ring, one pack of each spacer, and a brake from test 0a. One of each drive-side plate: the waterjet's first day, or the saw. **There is no spare motor in the budget:** if the shaft bends here, a new one is about 57 USD and a week.
- **Do:** build the side and clamp its plate upright to a bench. Put 24 V on the brake. Run the motor at 12 V without load and write down the current. Turn the wheel by hand and measure how much its rim wobbles, against a fixed
  ruler or dial gauge. Then hook the luggage scale to the **bottom** of the tyre and pull **sideways, along the axle**: 11 kg for 10 seconds, away from the plate and then towards it. Measure again. Repeat at 22 kg. Keep hands and
  face out of line with the pull.
- **Pass:** after both pulls the rim wobbles less than 0.2 mm more than before, the current has not gone up, it turns without a rough spot, and **the wheel has not moved in or out** (measure from the plate to the hub). 11 kg is a wheel skidding on dry ground, 22 kg is twice that.
- **Fail tells you:** more wobble means the shaft bent: **stop, do not cut the second side.** The wheel needs its own thicker axle. The wheel moved out: the thin collar slipped. File a small flat for its screw, or use a stronger collar. It moved in: the hub slipped. More current without wobble means the gearbox was pushed: check collar and ring. Pass at 11 but not at 22: usable
  with care, check the wobble every 10 km.

## 1. Do the saw and the drill press cut to size? (one 3D LiDAR side plate)

**Only if the plates are sawn.** From the waterjet: measure its test piece instead ([how](make/README.md#plates-on-the-waterjet)), and try the M4 threads on the spare brake plate.

- **Make:** one `cut_l2_cheek` from the printed layout: the easiest plate, and the cheapest to lose.
- **Do:** measure its five holes and the distances between them. Drop M5 screws through. Lay a piece of rail in its long edge. On the same scrap, drill 3.3 mm and tap M4 three times: these are the brake plate's threads.
- **Pass:** the holes are 5.3 to 5.5 mm wide and within 0.3 mm of their place; a screw drops through; each M4 thread holds a screw at 1.5 N.m.
- **Fail tells you:** the holes wander: punch deeper, start with a 2 mm drill, clamp harder. The threads tear out: straighter tap, more oil; if it stays so, the brake plate needs 1/4 in sheet and the drive side changes. Stop and say so.

## 2. Do the screws and the rail agree? (first bar out of the pack)

**The maker of this rail and of these nuts publishes neither the slot nor a load.** Six more parts hang on this test, so do it the day the pack arrives.

- **Do:** measure the slot: its mouth (we drew 6 mm; **over 8 mm, tell the team:** a 10 mm washer then has nothing left to stand on), its depth (6 mm), the bore in the end (5 mm). Weigh a bar (0.45 kg). Put a nut in, then an M5 x 8 through a 3.2 mm plate (any scrap, not our own sheet), tighten to 4 N.m. Tap one end M6, 20 mm deep, tighten an M6 x 20 to 5 N.m. **Then the joint that holds the mast and the post:** an M5 x 25 with a wide washer straight through a piece of rail into a nut in a second piece, 4 N.m, ten times on and off; it goes only 3.8 mm into the slot, so few threads carry it. Hang 30 kg on the plate for a minute.
- **Pass:** each clamps hard, the screw does not touch the bottom of the slot, no thread comes out with the screw, the plate has not moved.
- **Fail tells you:** if it feels tight but the plate still turns, the screw hit the bottom: 2 mm shorter, or a washer. The slot opens or the nut pulls through: other rail, before anything is sawn.

## 2b. How big is the corner bracket, and does it hold? (one bracket, before cutting the drive plates and the floor)

- **Do:** measure one bracket of the pack: the length of a leg, how wide it is, how far the hole is from the corner. The CAD leaves room for legs of 20 to 30 mm, 20 wide. Screw it to two pieces of rail, 4 N.m, paint a line. **Hang 60 kg on the end of one rail, 28 mm from the corner** (two people, or bags in a bucket), nobody's feet below.
- **Pass:** legs 30 mm or less, 20 mm wide or less, both nuts hold, nothing slipped or bent under 60 kg.
- **Fail tells you:** longer legs: write the length in `BRACKET_LEG` in `cad/src/hybrid_frame.py`, run the check, make the notches bigger where it complains. It bends or slips: other brackets (about 60 USD, a guess), before the frame is built.

## 3. Is the print strong enough? (one curb-sensor block)

- **Also the 2D LiDAR's stool,** on its two screws, a wooden block in the LiDAR's place: 5 kg back, forward, left, right. On paper 65 % of its strength, so it must not crack.
- **Make:** print one. Turn an M2 x 5 into each of its two small holes once, with two fingers, and out again. Bolt it to a rail with its sleeves.
- **Do:** hook the luggage scale where the sensor sits. Pull back, forward, left, right: 5 kg (11 lb), 10 seconds each. Then pull until it breaks.
- **Pass:** no crack or white line at 5 kg, and it breaks above 10 kg. The computer says it has about 2.5 times the strength needed (right at a bolt hole's edge, where the sum holds it rigid, 1.75).
- **Fail tells you:** a clean flat break between layers means the layers did not bond: hotter nozzle, no fan, warm enclosure. A break at the foot means thicker foot.

## 4. Does the post hold? (the important one)

- **Make:** the finished frame with both front post rails on it (four M5 x 25, 4 N.m), the frame clamped to a table: **both lower side rails on wood 190 mm high or more, wheels hanging free, a clamp near each end of both.** Standing on its rubber tyres the frame rocks, and that alone can use up the last 0.7 mm. Put a 230 g stand-in on the 3D LiDAR plate.
- **Do:** draw a paint line across every joint, so slipping shows as a broken line. Stand a ruler next to the top. Pull 5 kg at the top with the scale: back,
  forward, left, right.
- **Pass:** the top moves less than 4 mm (by hand 2.5 to 3.3, and bolts always give more), comes back to within 1 mm, and no paint line is broken.
- **Fail tells you:** broken paint line: the joint slips; clean it, threadlock, 4 N.m, and one corner bracket beside each rail on the upper cross rail (18 are spare; each needs two M5 x 8 and two slot nuts). No broken line but it stays bent: the rail itself gave way; stop, stronger rail.
  More than 4 mm but it comes back: strong but too soft; add a third screw between the two, into the same slots with a bracket, and measure again.

## 5. How fast does it shake? (same setup)

- **Do:** film the top against the ruler in slow motion (240 pictures a second). Flick it with a finger. Count the pictures for 5 full swings; swings per second
  = 5 x 240 / pictures.
- **Pass:** 30 a second or more, so 5 swings in 40 pictures or fewer. By hand about 30 at best with this rail, so **it may well fail**.
- **Fail tells you:** how much stiffer it must get. Twice as fast needs four times as stiff. Under 20, change the design before the LiDAR goes on: it takes about 10 scans a second.

## 6. Does it look level? (sensors on)

- **Do:** put the cart on a flat floor. Point the 2D LiDAR at a wall 3 m away and find its light with a phone camera, or a card if the phone does not show it.
  Measure its height at the LiDAR and at the wall. Do not stare into any laser.
- **Pass:** the two heights differ by less than 52 mm (1 degree over 3 m).
- **Fail tells you:** the stool stands on two screws in one rail, on a metal strip 18 mm deep. Beam too high at the wall: put kitchen foil under the strip's rear edge; too low: under its front edge. 0.1 mm turns it by about 0.3 degrees, 17 mm at the wall.
- **Then: does each LiDAR look the right way?** Put a box 1 m in front of the cart's middle, nothing else within 2 m, and look at both pictures. The box must be straight ahead and the floor flat. 2D LiDAR turned: set its yaw ([how](../../readings-the-cart-needs.md)). 3D LiDAR turned: it is screwed on in the wrong one of its four positions; its cable must leave straight up.
- **And the tilt sensor, screwed down, motors off:** lift the nose by hand: pitch goes negative. Lift the left side: roll goes positive. The other way round: the board is turned on its place, its x arrow must point to the front ([steps](../../../cart_sensors/docs/tilt-sensor.md)).

## 7. Do the curb sensors see a curb?

- **First a rope** from the lower frame to something solid, too short for a tyre to reach the edge. Red button in, main switch on: one person holds the black "brakes off" button, a second one pushes slowly at the lower frame, a third reads. Nobody stands below the curb.
- **Do:** put the cart on flat ground and write down the reading for one minute. Roll it slowly towards a real curb, by hand, until the rope stops it.
- **Then almost along it:** push the cart by hand towards the curb at 5 and at 10 degrees, motors off, left side first, then right side. Each sensor looks 18 degrees outward for this.
- **Pass:** steady on the flat within 18 mm, and a clear jump before the wheels get to the edge, **also at 5 and 10 degrees: the drop is reported before the tyre reaches the edge.**
- **Fail tells you:** the jump comes only when a tyre is at the edge: the left and the right block are swapped. A steady reading that is off means the angle is off: about 18 mm for each degree. A jumpy one may be sun; repeat in the shade.

## 7a. Do they still see in full sun? (on the bench, before anything more is bought for the cart's nose or tail)

**With the first two boards. The third one, for the middle, is bought only after this has passed:** it is the same chip, so it would fail too, and the fallback needs its money.

A time-of-flight sensor sends light and times it. Sunlight can drown that. Nobody has measured it on our ground.

- **You need:** one curb sensor on its lead, the Raspberry Pi, a bright day around noon, the darkest and the lightest paving of the route or pieces like them, dry and then wet.
- **Do:** clamp the sensor 250 mm above the ground, 28 degrees down, as on the cart. Write down 5 minutes of readings on each surface, in the sun, then in the shade: `ros2 run cart_sensors tof --ros-args -p measure_flat:=true` says how much light comes back and how many readings are lost. Then push the edge of a board or a real kerb into its view.
- **Pass:** on every surface, every run: 99.5 of 100 pairs of readings good, the near and the far spot together; it trembles 10 mm at most and stays within 10 mm of the reading in the shade; it reports every edge. At exactly 99.5 the cart still stops for nothing about once in a ten-minute trip, so write down the real number.
- **Fail tells you:** one edge missed, or under these numbers: not for outdoors. **Stop: do not buy the near sensors.** The fallback, four longer-range sensors, needs that money. Tell the project lead.

## 7b. Do the near sensors see a person? (the first one, before the second goes on)

Two ultrasonic sensors look straight back from under the rear top rail. In simulation they stop the cart in 64 to 70 of 72 backing drives onto something no other sensor had seen. How well a coat or a dog answers sound is a guess there.

- **When:** after the curb sensors have passed in full sun, test 7a. Not bought before that: if those fail, their fallback needs this money.
- **You need:** one sensor, its converter, the tested Raspberry Pi, a kitchen scale, a steel rule. Somebody in jeans, somebody in a thick winter coat, a child or a doll, a dog or a plush one, a pole 4 cm across.
- **Do:** weigh the sensor with its lead. Clamp it 35 cm above the floor, looking level. Each of them comes from 1 m to 70, 50, 30 and 10 cm, standing and sitting on the ground, straight in front. Again with the sensor wet. Then 30 degrees to the side, down to 10 cm, and sitting: only write down what it sees there.
- **Pass:** 60 g or less. Straight in front and standing, each one is seen in 19 of 20 readings from 1 m to 30 cm, within 3 cm. To the side or closer than 30 cm it may miss: 30 degrees is the edge of what its maker promises, and close up it looks over anything lower than 29 cm. Pull the plug: the program must say that nobody looks there, never that it is clear.
- **Fail tells you:** it misses a coat: it stays off the cart. Heavier than 60 g: write it down, the brakes have 0.23 kg to spare in all; far heavier and they no longer hold twice the full cart on a ramp (test 13), something else has to get lighter.

## 7c. Does the GPS still hear the satellites with everything running? (cart outdoors, wired, wheels off the ground)

- **Do:** stand the cart under open sky, everything off but the Pi and the GPS. Wait 5 minutes, write down how many satellites it uses and what kind of fix it has. **Same spot:** switch on the 3D LiDAR, then the converters and the fan, then the motors, one after the other, one minute each.
- **Pass:** never more than two satellites fewer, and the fix does not fall back.
- **Fail tells you:** the last thing you switched on is the noisy one. Its wires away from the antenna's lead first, then a ring of ferrite on them.

## 7d. Does the heat switch close again? (on the bench, a cup of warm water and a thermometer)

- **Do:** TH1 in a thin plastic bag into water of 40 degrees, a meter across it that beeps while it is closed. Add hot water slowly and stir; note the temperature when the beep stops: it must lie between 45 and 55, which is what its maker allows. Let the water cool and write down the temperature at which it closes.
- **Pass:** it opens as said. When it closes is only written on the lid: **under 40 degrees the cart has to stand in the shade or indoors after a hot stop, or it will not start again.**

## 8. Does it survive a hot car and a rough path?

- **Do:** leave the printed parts bolted to a rail in a sunny car for an afternoon, then repeat test 3 at 5 kg. **After test 13 has passed,** not before (the brakes are locked without power, and nobody holds the release for 500 m): drive it by gamepad over 500 m of the real path
  with the 230 g stand-in in place of the 3D LiDAR, the 2D one on (without any LiDAR the cart only creeps) and `lidar3d:=false` at the start, at 0.55 m/s, and look at every paint line.
- **Pass:** nothing sagged, no paint line broken.
- **Fail tells you:** sagging: the plastic crept; check the metal sleeves are in. Broken lines: clean the joint, threadlock again, and put that screw on the daily look.

## 9. Do the motor plate and the tray fit?

- **First half, before any metal is cut:** print `cut_motor_plate` 3 mm thick in any plastic. Hold it on the motor and start all four screws by hand. Its holes come from goBILDA's drawing, so this should just work.
- **Second half, before the tray is cut:** print `cut_tray` on paper at 100 % and lay the real RoboClaw and the three boards on it.
- **Pass:** four holes line up with the motor's threads and the shaft sits in the middle of the large one. The holes of the RoboClaw and of the boards line up.
- **Fail tells you:** measure the real hole spacing with calipers; it is one number in `drive_mount.py` or `hybrid_frame.py`.

## 10. Is the motor squeezed? (one drive side on the desk)

- **Do:** put 24 V on the brake for the whole test. **Before the side is built,** run the bare motor at 12 V with no wheel and read the current. Build the side, tighten it, read again.
- **Pass:** the shaft turns by hand without a tight spot, and the current goes up by less than 0.15 A (goBILDA gives 0.25 A for the bare motor).
- **Fail tells you:** the bearings and the motor are not in line. A brake that rubs does the same: listen for it. Loosen the nuts, turn the shaft, tighten again. If it stays, make the motor plate's outer
  holes 0.5 mm bigger.

## 11. Do the wheels stay straight? (cart on its wheels)

- **Do:** put 5 kg in the bucket. The 230 g stand-in stands in for the 3D LiDAR. Measure from the floor to the shaft's end, and hold a square against the wheel. For the rolling: red button in, main switch on, one person holds the black "brakes off" button. Roll it by hand off a 30 mm board ten times. Measure again.
  Then push the cart sideways by hand until the wheels slide, ten times, and measure once more: this is the worst load for the motor's shaft. **Push only at the lower side rail, never at the bucket or the top rails:** sliding takes 90 N or more, and at the bucket's rim the cart falls over at about 70 (sums). A second person holds the top side rail on the pusher's side, and nobody stands on the far side. **Last, look with a lamp for cracks round the four screws in each wheel,** and try the screws: 1 N.m, none may have come loose.
- **Pass:** the wheel leans less than 1 degree (3.5 mm over its height), and nothing changed after the drops and the pushes. Spin the wheel: its rim wobbles less than 1 mm more than before.
- **Fail tells you:** wobble that was not there before means the motor's shaft bent. **Stop and tell the team:** it needs its own thicker axle. A lean without wobble means a joint slipped.

## 12. Can you hit the E-stop hard, and does the frame stay square?

- **Danger first:** on paper about 60 N (6.1 kg on the scale) sideways at the button's height tips the empty cart over onto its side, and about 35 N forwards lifts its casters (test 14). This test pulls with 98 N. **So never do it on a cart that stands free.**
- **Set up:** brakes clamped. Hold the lower frame down: two bar clamps from the lower side rails to a heavy bench, or a ratchet strap over both lower side rails round the bench. Push at a top rail by hand: the frame must not lift or slide. One person pulls **by a cord 3 m long, standing at its far end, out of reach of a falling cart** (forwards, the cord goes round the front post in a loop as in test 14); one watches the clamps from the side. Nobody else stands where the mast is pulled to.
- **Do:** pull 10 kg (98 N, 22 lb) backwards, forwards and sideways at the button's height with the luggage scale, slowly, and let go slowly. **On paper the offcut's two screws hold about 200 N forwards or backwards by friction; beyond that it turns by a degree in its holes and does not fall.** Then press the button from above with 20 kg (a hand and a bathroom scale), and slap it hard five times. Paint lines first: on the mast's screws, the offcut's, the shelf, **and every bracket of the four uprights,** which is where a sideways pull goes.
- **Pass:** the mast moves less than 7 mm there (3.5 on paper for the mast alone, about 5 with the frame), comes back, and no paint line is broken. (By hand: pressed down with 200 N the mast bends to 15 MPa of 110. Hit from the side with 200 N, which the button no longer asks for and which tips a free cart first: 85 MPa, 1.3 times to yield, 1.2 before the joint slips. Friction 0.15 assumed, nothing measured. [`post_and_mast.py`](../2026-12-30-cad-buy-once/post_and_mast.py))
- **Fail tells you:** a broken paint line: a joint slips; clean it, threadlock, 4 N.m, and do it again; if it slips again, a third screw through the mast. Too much movement without that: the rear cross rails twist; add a bracket at their ends.

## 13. Does the E-stop stop it on a ramp? (tethered)

Pressing the E-stop cuts the power, the resistors slow the wheels, and about 0.6 seconds later the two brakes clamp and stay clamped. The same must happen when the battery is dead. Do this only after test 0a, and when Electrical says the stop circuit is ready.

- **Set up:** a built ramp of 1:12, at least 2 m long and with ground or a wall on both sides, as in test 16; standing tests may use a sheet of plywood, 8 cm up over 1 m, on which the cart has no room to run. Nobody below it, a soft wall at its foot. **A rope from the lower frame to something solid at the top, too short for the cart to reach the end, and visibly slack all the time: a run or a wait in which it goes tight does not count,** the rope held the cart and not the brakes.
  One person only watches the rope, one presses the button.
- **Do, standing:** cart empty, nose uphill. Press. Put a mark on the ground at a tyre and wait 10 minutes. Then the pull. **First on level ground with the brakes held open** (red in, main switch on, black button held): how many kg does it take to keep the cart just rolling, at 1 cm a second and no faster (the brake resistors add 0.1 kg for each cm a second), with the same load in the bucket? That is the motors' and the tyres' own drag, about 1.2 kg empty and 1.3 with 5 kg, and it must not count as brake. **Hook the cord to the lower frame, never to the mast:** up there 3 kg lifts the casters. Now on the ramp, brakes shut, pull **straight downhill** with 2.1 kg **plus that,** by a cord of 3 m, the puller behind the soft wall. Pulled at an angle, the scale shows more than the cart feels. Do it again with the nose downhill, and both again with 5 kg in the bucket, once with the food at the very rear. **Then standing askew, about 35 degrees across the ramp, wet too:** there the weight behind the axle also tries to turn the cart, and only the brakes and the tyres' scrub hold that. On paper 1.7 times by the brakes alone, about 2 with the scrub.
- **Do, moving:** the ramp runs out onto level ground here, and the soft wall stands **3.5 m or more beyond the mark where you press:** nearer, and the safety program slows the cart by itself. **Nobody stands between the cart and the wall, or behind it:** without brakes the cart would come down at 1.9 m/s. Whoever drives and presses walks beside the cart; the others stand to the side of the ramp. The rope is as long as that needs, and slack. Drive down at 0.2 m/s and press, then 0.4, then as fast as it goes, 0.55 or more. Write down the speed `/odom` shows at the press; a run at under 0.5 does not count as the fast one. Mark where it stops. Do it again with 5 kg.
- **Do, a dead cart:** main switch off, on level ground, empty. One person lifts the front by a rope tied to both ends of the bumper bar and rolls it 5 m on its casters, a second one holds the bucket's rim. Write down how heavy it was (9 to 10 kg on paper).
- **Do, dead battery:** switch the main switch off instead of pressing, standing and at 0.2 m/s. Release the button at the end: the cart must not start by itself.
- **Do, brakes without power** (wheels off the ground, wait 2 seconds after the green button each time): pull fuse F11: the motors must stop and not start again. Put it back and unplug **one** brake: the relay K7 does **not** see this, the Pi must, from the sensor in that coil's wire: everything stops within 1 second.
- **Do, no soft stop** (capacitor C1 on the brake board pulled out of its circuit, rope on, 0.3 m/s, then 0.55): brakes and resistors now act together. On paper it stops at 3.1 to 4.4 m/s2 and tips from 4.35 with badly placed food, close: the small front wheels must catch it. Write down how far it pitches.
- **Do, a hanging computer** (wheels off the ground): while the wheels turn slowly, freeze the Pi's program, then in a second run pull the wire that carries its pulses. The motors must stop within 0.5 seconds and both brakes clamp within 1.7. Let the program run on: the wheels must stay still until the green button.
- **Pass:** it **holds still: under 5 mm in 10 minutes**, also with the pull. From full speed it stops within 0.35 m and the casters stay down.
- **On paper:** each wheel needs 0.99 N.m to hold a loaded cart (25.34 kg) on 1:12, and a brake gives 2.0 by its maker's word: 2.02 times enough, **with little to spare: a cart 0.23 kg heavier, or a brake that gives 1.9, is under it.** With 5 kg in the bucket it should slip at about 2.1 kg on the scale plus the drag, just what is asked (empty: 2.56 plus the drag). Do not lower the 2.1: write down the pull at which it slips. **One brake alone just balances and is not enough** (2.0 against 1.98 needed, the word of a maker), and the cart would swing round it. So if one brake fails, do not drive.
- **Fail tells you:** it creeps: a brake is wet, oily or worn, or its hub slips on the shaft (paint a line across hub and shaft). It rolls on for more than a second: the brakes still get power. It stops so hard that the casters lift: brakes and
  resistors act together; the delay (C1) is missing. It moves on release: the stop must stay latched. **Do not drive on any slope until this passes.**

## 14. Do the front wheels catch it? (luggage scale on the mast)

Two small wheels in front catch the cart when it pitches forward (build step 3). This test measures how hard a push it takes, without them and with them.

- **Set up:** flat floor, brakes clamped (E-stop pressed), bucket empty, the 230 g stand-in in place of the 3D LiDAR, a folded blanket in front of the cart, **one person beside it ready to catch the mast**. The front post stands in the way of a straight pull: lay a loop of the rope round the rear mast 0.70 m above the floor, one side of it to the left and one to the right of the front post, 3 m long. **The puller stands 2 m or more ahead of the bumper,** out of reach of a falling cart. Hook the luggage scale on there and pull forward, level, slowly.
- **Do, without the front wheels** (take both wheels off their bolts; the arms and the bar stay on): pull until both casters leave the floor, read the scale, let it down again. Three times. Do not go further: nothing catches it.
- **Do, with the front wheels:** the same pull. Read the scale when the casters lift, keep pulling until the front wheels are on the floor (8.6 degrees, the casters about 60 mm up), then on to 4.5 kg **and no further: at about 5 kg the brakes slip and the cart rolls towards you.** Let it down. Three times. Then with 2.5 kg in the middle of the bucket, only until the casters lift.
- **Pass:** on paper (`python tools/gen_model.py`, forward_push_on_the_mast; nothing slides, rigid cart): casters lift at **35 N** (3.6 kg on the scale) either way; with the front wheels it then takes **81 N** (8.3 kg) to go over them. With 2.5 kg: 46 N and 96 N (these follow the drawing's weights; `cad/src/docs.py` fails when this line and the model differ).
  The casters lift within 20 % of these, and empty it stands on its front wheels at 4.5 kg: a pass. The 81 and 96 N to go over the front wheels are sums, not tested here, because the brakes give way first. Afterwards no paint line on the arms' and webs' screws is broken and both wheels still spin.
- **Fail tells you:** casters lift much earlier: the cart is more nose-heavy than the weights we assumed; weigh each caster (30 N each on paper with the bucket empty, 39 N with 2.5 kg in it) and tell the team. A broken paint line on a web screw: the web slipped in the cross rail's slot; clean, threadlock, 4 N.m; on any other screw: stop and look at the hole, those hold by their shanks.
  The drive tyres slide before it tips: note the pull, that is the brakes or the floor, not the arms.

## 15. Does a board pass under the front wheels? (20 mm board, square and 25 degrees off)

- **Set up:** a board 20 mm thick and at least 1 m long, screwed or taped down so it cannot slide. Cart empty, then with 5 kg. A rope on the lower frame, held slack by a second person.
- **First the bumper's foam:** press a 50 mm wide block into it on a bathroom scale. It must take about 20 kg to press it 11 mm flat: much softer and a shin meets the metal behind it, much harder and it does not give. From ISO/TS 15066 as we remember it (about 260 N for an instant on a lower leg), not read again.
- **Do, standing:** push the cart by hand up to the board, square on, then turned 25 degrees so one side meets it first. Look from the side: the front wheels and the foam must pass over the board without touching.
- **Do, driving:** over the board at 0.3 m/s and at 0.55 m/s, square and 25 degrees off, both ways round, three times each. Film it from the side at wheel height. Then the same coming off the board.
- **What to expect** (1,000 random edges, simulation only, [study](../2026-12-30-cad-buy-once/README.md#tipping-and-slab-edges)): moving at 0.55 m/s and straight, 20 mm every time and 25 nearly; turned 25 degrees, 20 mm nearly every time; from a stand with the casters at the edge, 15 mm.
- **Pass:** standing, at least 10 mm of air between the board and the front wheels (11.6 on paper: 31.6 - 20), on both sides. Driving, the cart gets over every time at 0.55 m/s, the front wheels touch the ground at most briefly while a caster climbs, and never the board on the way in.
  At 0.3 m/s and 25 degrees off the simulators say it may stop with one caster at the board (it stalls there, simulation only): write down which runs stopped. No broken paint line on the arm screws afterwards.
- **Fail tells you:** the front wheels hit the board on the way in: they are lower than drawn, or the frame's nose sags; measure the 31.6 mm. The cart pitches onto them and stays there: note the speed and the angle, that is the lip problem the review describes, not a fault of the arms.
  Then try a 25 mm and a 30 mm board, and the foot of the steepest ramp on the route (14 mm of air on paper at 1:12).

## 16. Does it drive better with the wheels at the rear? (slowly backwards, for a second version)

Driven backwards, this cart is one with its drive wheels at the rear. That answers part of the question whether a second version should have them there, and costs nothing. **By hand only, and only after test 13 has passed.**

- **Safety, all of it, every run:** 0.3 m/s at most. A built ramp with **ground or a wall on both sides, no open side, no kerb or drop near. Not the plywood of test 13:** backwards off a 10 cm drop it tips over with badly placed food (simulation), and plywood is that high after 1.2 m. Empty, or 5 kg strapped low in the box. A rope on the lower frame, held by a second person who takes up the slack from uphill **and to the side, out of the cart's path: backwards up the ramp, uphill is where it is going.** Turn the casters round by pushing it a hand's width first: they swing its tail when it sets off. Whoever drives walks **beside** it, never behind: backwards, that is where it is heading. Nobody else behind it either. One person has a hand at the stop button.
- **Set up:** a built ramp of 1:12 or flatter, dry, then wet. The 20 mm board of test 15 on level ground. The luggage scale.
- **Do:** each of these three times forwards and three times backwards, at the same 0.3 m/s: up the ramp from a stand; down the ramp, letting go of the stick at a mark; down the ramp, pressing the stop at the mark; over the board, straight and turned 25 degrees.
- **Write down:** how far it rolls after the mark, whether a drive wheel spins or slides (chalk on the tyre), whether the board stops it.
- **On paper** (simulation, 5 kg, ramp down): from 0.3 m/s it stops in 4 cm forwards and 4 to 5 backwards at a grip of 0.45 or more, and in 4 against 8 at 0.30, a slippery ramp. Uphill it needs a grip of 0.18 backwards and 0.20 forwards; wet concrete gives 0.45 or more.
- **Pass:** there is none. It is a comparison, nothing on this cart changes because of it.
- **What it does NOT show: that rear wheels stop well at 0.55 m/s.** There the cart has more than three times the energy, and in simulation a stop on a wet ramp takes 14 cm with the wheels at the rear and 7 with them in front. Never try 0.55 backwards.

**Every day after that:** press the stop. The amber lamp goes out. **Hook the luggage scale to the lower frame and pull it along to 4 kg, on level ground: it must not move** (not higher up: there 3.5 kg lifts the casters). Both brakes together slip at about 5.4 kg, one alone at about 3.3: a gentle push would not show that one is gone. It does not prove the full 2.0: once a month pull until it slips, take off the drag measured in test 13 (about 1.2 kg, bucket empty) and write the number down. **Under 4.2 kg after that, the brakes give less than their 2.0 N.m: tell the project lead.** Then spin the two small front wheels: they must turn and stand 31 mm off the ground. A step of 3 to 9 cm hits them and not the foam, and can bend their screws (on paper from about 1,580 N; a hit at full speed gives that much). Two spare screws are on the list. After the green button, wait 2 seconds before driving. Also daily: press the radio stop, and do test 5 of the [wiring draft](../2026-12-24-whole-cart-check/details/wiring.md), section 9.
