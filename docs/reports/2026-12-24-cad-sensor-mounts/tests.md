# Trying it in real life

The computer check assumes perfect parts, perfect joints and perfect material. A real test looks for what we assumed wrong. Engineers do it like this:

1. **Say the pass number before you test.** Otherwise any result looks fine.
2. **Cheapest first.** One scrap plate can save five.
3. **Change one thing at a time,** or you will not know what fixed it.
4. **Write down what you measured, also when it fails.** A photo with a ruler in it is enough. The number goes back into the CAD.
5. **Load slowly, with a stand-in for the sensor.** A bag of rice or a printed block, never the real LiDAR.

You need: digital calipers, a luggage scale, a phone, a paint marker, hex keys, safety glasses. Tests are in the order to do them; 0a, 0, 1, 2, 2b and 9 come before the big orders.

## 0a. Is the brake what we think it is? (one brake, before cutting any drive plate)

The whole drive side is drawn around a brake whose length nobody has published. We drew 32 mm. One brake is about $33; wrong plates cost more.

- **Buy:** one SWB-03 brake. You also need the motor from test 0 and a 24 V supply.
- **Measure and write down:** its length over everything that sticks out, how far its hub sticks out and to which side, its three screw holes (we drew M4 on a 48 mm circle, thread 8 mm deep): **are they threaded, or plain?** Its set screws: how many, what size, and **the angle between them**. Where the wire comes out.
- **Do:**
  1. 24 V off: try to turn the hub by hand. 24 V on: it must turn freely, and the current is 0.48 A, plus or minus 10 %. Turn the supply down to 21.6 V: it must still let go. Then turn it down slowly and **write down the voltage where it clamps**: the delay depends on it (we assumed 8 V).
  2. Slide it on the motor's shaft. Tighten its set screws on two flats.
  3. Screw it to a scrap plate, 24 V off. Fix the wheel to the shaft and pull at the edge of the tyre with the luggage scale, along the direction it rolls. Five times each way. Then mist the brake with water and do it again.
  4. Paint a line across hub and shaft. **50 reversals at 2 N.m:** still clamped, pull the tyre to 2.1 kg one way, then the other way; that is one. Fifty of them.
  5. With its printed cover on, leave it at 24 V for one hour. Measure the coil and the plastic.
- **Pass:** 32 mm long or less; it goes on the shaft; the set screws are reachable when it is on its plate; both set screws stand on flats; the three holes are threaded; nothing slips under **2.1 kg** at the tyre, dry and wet; after the 50 reversals the paint line is whole, there is no play, and the set screws have not moved; the plastic stays under 70 degrees.
- **Fail tells you:** 33 to 34 mm long: it still fits with 38 mm spacers ([`CHANGE-IT.md`](../../../cad/CHANGE-IT.md)). Longer: stop, the drive side must be drawn again. Will not go on: see "the brake and this shaft" in
  [`make/README.md`](make/README.md#one-drive-side). The hub slips, or its set screws are 90 degrees apart: bolt a goBILDA clamp hub with a REX bore to the brake's rotor. That needs more length, so the drive side is drawn again. **Do not drill a hole through the shaft:** it is the axle. Plain holes instead of threads: tell the team, the fixing changes. Too hot: more openings, or no cover.

## 0. Is the motor's shaft strong enough? (one spare motor, before buying both sides)

The shaft is the axle, and goBILDA does not say which steel it is. If it is soft, a hard sideways skid bends it. So find out for the price of **one** side.

- **Buy:** one motor (it stays the spare), one wheel, one hub, two bearing blocks, one thin collar with its shim, one 3.5 mm ring, one pack of each spacer, and the brake from test 0a. Cut one of each drive-side plate, or use scrap plates with the same holes.
- **Do:** build the side and clamp its plate upright to a bench. Put 24 V on the brake. Run the motor at 12 V without load and write down the current. Turn the wheel by hand and measure how much its rim wobbles, against a fixed
  ruler or dial gauge. Then hook the luggage scale to the **bottom** of the tyre and pull **sideways, along the axle**: 11 kg for 10 seconds, away from the plate and then towards it. Measure again. Repeat at 22 kg. Keep hands and
  face out of line with the pull.
- **Pass:** after both pulls the rim wobbles less than 0.2 mm more than before, the current has not gone up, it turns without a rough spot, and **the wheel has not moved in or out** (measure from the plate to the hub). 11 kg is a wheel skidding on dry ground, 22 kg is twice that.
- **Fail tells you:** more wobble means the shaft bent: **stop, do not buy the second side.** The wheel needs its own thicker axle. The wheel moved out: the thin collar slipped. File a small flat for its screw, or use a stronger collar. It moved in: the hub slipped. More current without wobble means the gearbox was pushed: check collar and ring. Pass at 11 but not at 22: usable
  with care, check the wobble every 10 km.

## 1. Does our water jet cut to size? (two small plates)

- **Make:** `make/cut_coupon.dxf` in 1/8 in **and** in 1/4 in aluminium. The jet's cut widens or narrows with depth, and the drive plates are 1/4 in.
- **Do:** measure every hole **on both faces**. Try the M3, M4 and M5 screws. Slide the open notch over a piece of rail.
- **Pass:** the holes are within 0.2 mm of 3.2, 3.4, 3.6, 4.3, 4.5, 4.7 (top row) and 5.1, 5.3, 5.5, 5.8 (bottom row); a screw drops through the 3.4, 4.5 and 5.3;
  the notch slides on without rattling.
- **Fail tells you:** all holes off by the same amount means the jet's width setting is off; fix it on the machine. Holes wider on one side mean the jet
  tapers; cut slower. If a screw does not fit, use the next hole up and change that number in the CAD.

## 2. Do the screws and the rail agree? (one piece of rail)

- **Do:** measure how deep the slot is. Put a nut in, then an M5 x 8 through the coupon, then an M5 x 20 through 14 mm of washers. Tighten each.
- **Pass:** each clamps hard, and the screw does not touch the bottom of the slot.
- **Fail tells you:** if it feels tight but the plate still turns, the screw hit the bottom. Use one 2 mm shorter.

## 2b. How big is the corner bracket? (one bracket, before cutting the drive plates and the floor)

- **Buy:** one HBLFSN5-SEP. Its maker's drawing gives 30, 18, 12 and 4.5 mm without saying what is what. The CAD leaves room for legs of 20 to 30 mm.
- **Do:** measure the length of a leg, how wide it is, how thick its wall is, and how far the hole is from the corner. Screw it to two pieces of rail.
- **Pass:** legs 30 mm or less, 18 mm wide or less, and both nuts hold.
- **Fail tells you:** write the real length in `BRACKET_LEG` in `cad/src/hybrid_frame.py`, run the check, and make the notches bigger where it complains. Then cut.

## 3. Is the print strong enough? (one curb-sensor block)

- **Make:** print one. Melt in the two brass inserts. Bolt it to a rail with its sleeves.
- **Do:** hook the luggage scale where the sensor sits. Pull back, forward, left, right: 5 kg (11 lb), 10 seconds each. Then pull until it breaks.
- **Pass:** no crack or white line at 5 kg, and it breaks above 10 kg. The computer says it has about 2.4 times the strength needed.
- **Fail tells you:** a clean flat break between layers means the layers did not bond: hotter nozzle, no fan, warm enclosure. A break at the foot means thicker foot.

## 4. Does the post hold? (the important one)

- **Make:** the post, its foot plate, brackets, the tube and the two top rails, clamped to a table. Put a 230 g stand-in on the 3D LiDAR plate.
- **Do:** draw a paint line across every joint, so slipping shows as a broken line. Stand a ruler next to the top. Pull 5 kg at the top with the scale: back,
  forward, left, right.
- **Pass:** the top moves less than 4 mm (the computer says 2, and bolts always give more), comes back to within 1 mm, and no paint line is broken.
- **Fail tells you:** broken paint line: the joint slips; more torque or one more screw. No broken line but it stays bent: the front brackets gave way; use bigger ones.
  More than 4 mm but it comes back: strong but too soft; look for the joint that opens, and stiffen that one first.

## 5. How fast does it shake? (same setup)

- **Do:** film the top against the ruler in slow motion (240 pictures a second). Flick it with a finger. Count the pictures for 5 full swings; swings per second
  = 5 x 240 / pictures.
- **Pass:** 30 a second or more, so 5 swings in 40 pictures or fewer. The computer says 32 at best, so **it may well fail**.
- **Fail tells you:** how much stiffer it must get. Twice as fast needs four times as stiff. Under 20, change the design before the LiDAR goes on: it takes about 10 scans a second.

## 6. Does it look level? (sensors on)

- **Do:** put the cart on a flat floor. Point the 2D LiDAR at a wall 3 m away and find its light with a phone camera, or a card if the phone does not show it.
  Measure its height at the LiDAR and at the wall. Do not stare into any laser.
- **Pass:** the two heights differ by less than 52 mm (1 degree over 3 m).
- **Fail tells you:** put a thin shim under the low foot. A 1 mm shim under the rear foot turns it by 0.8 degrees.

## 7. Do the curb sensors see a curb?

- **Do:** put the cart on flat ground and write down the reading for one minute. Roll it slowly to a real curb, by hand.
- **Pass:** steady on the flat within 18 mm, and a clear jump before the wheels get to the edge.
- **Fail tells you:** a steady reading that is off means the angle is off: about 18 mm for each degree. A jumpy one may be sun; repeat in the shade.

## 8. Does it survive a hot car and a rough path?

- **Do:** leave the printed parts bolted to a rail in a sunny car for an afternoon, then repeat test 3 at 5 kg. Then roll the cart by hand over 500 m of the real path
  with the stand-ins on, and look at every paint line.
- **Pass:** nothing sagged, no paint line broken.
- **Fail tells you:** sagging: the plastic crept; check the metal sleeves are in. Broken lines: that screw needs a wedge-lock washer.

## 9. Does the motor plate fit? (do this one early)

- **Make:** print `cut_motor_plate` 3 mm thick in any plastic, before cutting metal. Print `cut_tray` on paper at 100 % and lay the RoboClaw on it.
- **Do:** hold the plate on the motor and start all four screws by hand. Its holes come from goBILDA's drawing, so this should just work.
- **Pass:** four holes line up with the motor's threads and the shaft sits in the middle of the large one. The RoboClaw's four holes line up.
- **Fail tells you:** measure the real hole spacing with calipers; it is one number in `drive_mount.py` or `hybrid_frame.py`.

## 10. Is the motor squeezed? (one drive side on the desk)

- **Do:** put 24 V on the brake for the whole test. Run the bare motor at 12 V with no wheel and read the current. Build the side, tighten it, read again.
- **Pass:** the shaft turns by hand without a tight spot, and the current goes up by less than 0.15 A (goBILDA gives 0.25 A for the bare motor).
- **Fail tells you:** the bearings and the motor are not in line. A brake that rubs does the same: listen for it. Loosen the nuts, turn the shaft, tighten again. If it stays, make the motor plate's outer
  holes 0.5 mm bigger.

## 11. Do the wheels stay straight? (cart on its wheels)

- **Do:** put 5 kg in the bucket. Measure from the floor to the shaft's end, and hold a square against the wheel. Roll it by hand off a 30 mm board ten times. Measure again.
  Then push the cart sideways by hand until the wheels slide, ten times, and measure once more: this is the worst load for the motor's shaft.
- **Pass:** the wheel leans less than 1 degree (3.5 mm over its height), and nothing changed after the drops and the pushes. Spin the wheel: its rim wobbles less than 1 mm more than before.
- **Fail tells you:** wobble that was not there before means the motor's shaft bent. **Stop and tell the team:** it needs its own thicker axle. A lean without wobble means a joint slipped.

## 12. Can you hit the E-stop hard?

- **Danger first:** on paper about 63 N (6.4 kg on the scale) sideways at the button's height tips the empty cart over onto its side, and about 36 N forwards lifts its casters (test 14). This test pulls with 98 N. **So never do it on a cart that stands free.**
- **Set up:** brakes clamped. Hold the lower frame down: two bar clamps from the lower side rails to a heavy bench, or a ratchet strap over both lower side rails round the bench. Push at a top rail by hand: the frame must not lift or slide. One person pulls, one watches the clamps; nobody stands on the side the mast is pulled towards.
- **Do:** pull 10 kg (98 N, 22 lb) backwards, forwards and sideways at the button's height with the luggage scale, slowly, and let go slowly. The button faces left, so sideways is how it gets hit.
- **Pass:** the mast moves less than 5 mm there, comes back, and no paint line on its two foot plates is broken. (By hand, for the 20 x 20 mast: a 200 N slap gives about 3 mm and 80 MPa, a third of what the rail stands; joints that cannot slip assumed. Not measured.)
- **Fail tells you:** a broken paint line: a joint slips; more torque. Too much movement without that: the rear cross rails twist; add a bracket at their ends.

## 13. Does the E-stop stop it on a ramp? (tethered)

Pressing the E-stop cuts the power, the resistors slow the wheels, and about 0.6 seconds later the two brakes clamp and stay clamped. The same must happen when the battery is dead. Do this only after test 0a, and when Electrical says the stop circuit is ready.

- **Set up:** a 1:12 ramp (8 cm up over 1 m, a sheet of plywood will do), nobody below it, a soft wall at its foot. **A rope from the lower frame to something solid at the top, too short for the cart to reach the end.** One person only holds the rope's
  spare end, one presses the button.
- **Do, standing:** cart empty, nose uphill. Press. Put a mark on the ground at a tyre and wait 10 minutes. Then hook the scale on and pull downhill with 2.1 kg. Do it again with the nose downhill, and both again with 5 kg in the bucket.
- **Do, moving:** drive down at 0.2 m/s and press, then 0.4, then 0.6. Mark where it stops. Do it again with 5 kg.
- **Do, dead battery:** switch the main switch off instead of pressing, standing and at 0.2 m/s. Release the button at the end: the cart must not start by itself.
- **Do, brakes without power** (wheels off the ground, wait 2 seconds after the green button each time): pull fuse F11: the motors must stop and not start again. Put it back and unplug **one** brake: the relay K7 does **not** see this, the Pi must, from the sensor in that coil's wire: everything stops within 1 second.
- **Do, a hanging computer** (wheels off the ground): while the wheels turn slowly, freeze the Pi's program, then in a second run pull the wire that carries its pulses. The motors must stop within 0.5 seconds and both brakes clamp within 1.7. Let the program run on: the wheels must stay still until the green button.
- **Pass:** it **holds still: under 5 mm in 10 minutes**, also with the pull. From 0.6 m/s it stops within 0.35 m and the casters stay down.
- **On paper:** each wheel needs 1.08 N.m to hold a loaded cart (27.51 kg) on 1:12, and a brake gives 2.0, so 1.86 times enough. **With 5 kg in the bucket it should slip at about 2.0 kg on the scale, just under the 2.1 asked** (empty: 2.4), so this test may fail as drawn. Do not lower the 2.1: write down the pull at which it slips. **One brake alone is not enough** (2.00 against 2.15 needed), and the cart would swing round it. So if one brake fails, do not drive.
- **Fail tells you:** it creeps: a brake is wet, oily or worn, or its hub slips on the shaft (paint a line across hub and shaft). It rolls on for more than a second: the brakes still get power. It stops so hard that the casters lift: brakes and
  resistors act together; the delay (C1) is missing. It moves on release: the stop must stay latched. **Do not drive on any slope until this passes.**

## 14. Do the front wheels catch it? (luggage scale on the mast)

Two small wheels in front catch the cart when it pitches forward (build step 10). This test measures how hard a push it takes, without them and with them.

- **Set up:** flat floor, brakes clamped (E-stop pressed), bucket empty, a folded blanket in front of the cart, **one person ready to catch the mast**. Hook the luggage scale on the rear mast 0.70 m above the floor and pull forward, level, slowly.
- **Do, without the front wheels** (take both wheels off their bolts; the arms and the bar stay on): pull until both casters leave the floor, read the scale, let it down again. Three times. Do not go further: nothing catches it.
- **Do, with the front wheels:** the same pull. Read the scale when the casters lift, keep pulling until the front wheels are on the floor (8.6 degrees, the casters about 60 mm up), then until the drive wheels start to lift, read again, and let it down. Three times. Then again with 2.5 kg in the middle of the bucket.
- **Pass:** on paper (`python tools/gen_model.py`, forward_push_on_the_mast; nothing slides, rigid cart): casters lift at **36 N** (3.7 kg on the scale) either way; with the front wheels it then takes **87 N** (8.8 kg) to go over them. With 2.5 kg: 44 N and 98 N (these follow the drawing's weights; `cad/src/docs.py` fails when this line and the model differ).
  Within 20 % of these is a pass. Afterwards no paint line on the arms' and webs' screws is broken and both wheels still spin.
- **Fail tells you:** casters lift much earlier: the cart is more nose-heavy than the weights we assumed; weigh each caster (32 N each on paper with the bucket empty, 38 N with 2.5 kg in it) and tell the team. A broken paint line on a web screw: the web slipped in the cross rail's slot; clean, 5 N.m; on any other screw: stop and look at the hole, those hold by their shanks.
  The drive tyres slide before it tips: note the pull, that is the brakes or the floor, not the arms.

## 15. Does a board pass under the front wheels? (20 mm board, square and 25 degrees off)

- **Set up:** a board 20 mm thick and at least 1 m long, screwed or taped down so it cannot slide. Cart empty, then with 5 kg. A rope on the lower frame, held slack by a second person.
- **Do, standing:** push the cart by hand up to the board, square on, then turned 25 degrees so one side meets it first. Look from the side: the front wheels and the foam must pass over the board without touching.
- **Do, driving:** over the board at 0.3 m/s and at 0.55 m/s, square and 25 degrees off, both ways round, three times each. Film it from the side at wheel height. Then the same coming off the board.
- **Pass:** standing, at least 10 mm of air between the board and the front wheels (12 on paper: 32 - 20), on both sides. Driving, the cart gets over every time at 0.55 m/s, the front wheels touch the ground at most briefly while a caster climbs, and never the board on the way in.
  At 0.3 m/s and 25 degrees off the simulators say it may stop with one caster at the board (it stalls there, simulation only): write down which runs stopped. No broken paint line on the arm screws afterwards.
- **Fail tells you:** the front wheels hit the board on the way in: they are lower than drawn, or the frame's nose sags; measure the 32 mm. The cart pitches onto them and stays there: note the speed and the angle, that is the lip problem the review describes, not a fault of the arms.
  Then try a 25 mm and a 30 mm board, and the foot of the steepest ramp on the route (14 mm of air on paper at 1:12).

**Every day after that:** press the stop. The amber lamp goes out. Try to push the cart: it must not move. After the green button, wait 2 seconds before driving. Also daily: press the radio stop, and do test 5 of the [wiring draft](../2026-12-24-whole-cart-check/details/wiring.md), section 9.
