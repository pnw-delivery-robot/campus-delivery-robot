# Trying it in real life

The computer check assumes perfect parts, perfect joints and perfect material. A real test looks for what we assumed wrong. Engineers do it like this:

1. **Say the pass number before you test.** Otherwise any result looks fine.
2. **Cheapest first.** One scrap plate can save five.
3. **Change one thing at a time,** or you will not know what fixed it.
4. **Write down what you measured, also when it fails.** A photo with a ruler in it is enough. The number goes back into the CAD.
5. **Load slowly, with a stand-in for the sensor.** A bag of rice or a printed block, never the real LiDAR.

You need: digital calipers, a luggage scale, a phone, a paint marker, hex keys, safety glasses. Tests are in the order to do them.

## 1. Does our water jet cut to size? (one small plate)

- **Make:** `make/cut_coupon.dxf` in 1/8 in aluminium.
- **Do:** measure every hole. Try the M3, M4 and M5 screws. Slide the open notch over a piece of rail.
- **Pass:** the holes are within 0.2 mm of 3.2, 3.4, 3.6, 4.3, 4.5, 4.7 (top row) and 5.1, 5.3, 5.5, 5.8 (bottom row); a screw drops through the 3.4, 4.5 and 5.3;
  the notch slides on without rattling.
- **Fail tells you:** all holes off by the same amount means the jet's width setting is off; fix it on the machine. Holes wider on one side mean the jet
  tapers; cut slower. If a screw does not fit, use the next hole up and change that number in the CAD.

## 2. Do the screws and the rail agree? (one piece of rail)

- **Do:** measure how deep the slot is. Put a nut in, then an M5 x 8 through the coupon, then an M5 x 20 through 14 mm of washers. Tighten each.
- **Pass:** each clamps hard, and the screw does not touch the bottom of the slot.
- **Fail tells you:** if it feels tight but the plate still turns, the screw hit the bottom. Use one 2 mm shorter.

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

- **Do:** run the bare motor at 12 V with no wheel and read the current. Build the side, tighten it, read again.
- **Pass:** the shaft turns by hand without a tight spot, and the current goes up by less than 0.15 A (goBILDA gives 0.25 A for the bare motor).
- **Fail tells you:** the bearings and the motor are not in line. Loosen the four long nuts, turn the shaft, tighten again. If it stays, make the motor plate's outer
  holes 0.5 mm bigger.

## 11. Do the wheels stay straight? (cart on its wheels)

- **Do:** put 5 kg in the bucket. Measure from the floor to the shaft's end, and hold a square against the wheel. Roll it by hand off a 30 mm board ten times. Measure again.
  Then push the cart sideways by hand until the wheels slide, ten times, and measure once more: this is the worst load for the motor's shaft.
- **Pass:** the wheel leans less than 1 degree (3.5 mm over its height), and nothing changed after the drops and the pushes. Spin the wheel: its rim wobbles less than 1 mm more than before.
- **Fail tells you:** wobble that was not there before means the motor's shaft bent. **Stop and tell the team:** it needs its own thicker axle. A lean without wobble means a joint slipped.

## 12. Can you hit the E-stop hard?

- **Do:** pull 10 kg (22 lb) backwards, forwards and sideways at the button's height with the luggage scale. The button faces left, so sideways is how it gets hit.
- **Pass:** the mast moves less than 5 mm there and comes back (a hand sum says 2 without the joints).
- **Fail tells you:** the brackets turn on the rail; add two more, or use a 20 x 40 mast like the front post.
