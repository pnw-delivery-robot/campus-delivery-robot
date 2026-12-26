# Everything needed to make it

Draft files. [`parts.csv`](parts.csv) is the same list counted by the model. **Cut the coupon first** (test 1 in [`../tests.md`](../tests.md)) and check its holes before cutting the rest. Prices were read on 2026-12-24 or 25
where a price is given; "not read" means check it on the page. Nothing has been ordered. `parts.csv` has a link and a price for every line where a page was read.

## Water jet (DXF, millimetres, true size, no allowance for the width of the jet)

| File | Cut | Material | Size |
| --- | --- | --- | --- |
| `cut_coupon.dxf` | 2: one in 1/8 in, one in 1/4 in | 6061-T6 | 110 x 40 |
| `cut_l2_cheek.dxf` | 2 (turn one over) | same sheet | 68 x 141 |
| `cut_l2_plate.dxf` | 1, then countersink the four small holes by hand for M3 flat heads, on the back. Screw the LiDAR on before the plate goes on its rail | same sheet | 62 x 110 |
| `cut_camera_plate.dxf` | 1 | same sheet | 92 x 64 |
| `cut_estop_plate.dxf` | 1. Hold the button's box on it, mark its holes, drill them, and buy screws to fit | same sheet | 68 x 110 |
| `cut_gps_plate.dxf` | 1, then countersink its one hole for an M5 flat head, on top | same sheet. The antenna's magnet does not hold on aluminium: it is screwed on from below with two M4. Hold the real antenna on the plate, mark its two holes beside the mast, drill 4.5 mm | 100 round |
| `cut_rear_light_plate.dxf` | 1. The 19 mm hole is the light's, the two small ones go on the mast | same sheet | 62 x 44 |
| `cut_foot_tee.dxf` | 3: front post, and top and bottom of the rear mast | same sheet | 116 x 100 |
| `cut_switch_panel.dxf` | 1. The slot is for the main switch, a breaker with a toggle: hold the real one on it, mark its two screws, drill. The three 8 mm holes are for the lamps, the 12.2 mm one under the slot for the light switch | same sheet | 95 x 114 |
| `cut_floor.dxf` | 1 | **1/8 in** HDPE, cut from a 24 x 24 in sheet (two windows under the tray; small holes and bays leave room for screw heads under the tray) | 572 x 400 |
| `cut_tray.dxf` | 1. Four tabs reach out to the side rails. Holes for both boards, the minus bar, the Jetson's converter, the RoboClaw and D1 are in the file; **check each on the real part first**. The fuse block has none yet: lay the real block down, mark, drill, and screw it from below with two M4 flat heads | 4 mm corrugated polypropylene: print the outline 1:1 and cut it with a knife, flutes across the cart | 238 x 396 over the tabs |
| `cut_drive_plate.dxf` | 2 (turn one over). Recut on 25 Dec: the notch and the five rail holes moved | **1/4 in** 6061-T6 | 155 x 135 |
| `cut_antitip_arm.dxf` | 2 (turn one over). Ninth round, provisional: the arm of an anti-tip wheel, with a rear lug. The low hole is 8.2 mm, for an M8 screw | same sheet | see the file |
| `cut_antitip_web.dxf` | 2 (turn one over). Ninth round: the plate behind an arm, on the frame's front face | 1/8 in 6061-T6 | see the file |
| `cut_motor_plate.dxf` | 2. The holes follow goBILDA's drawing. Countersink the four M4 holes nearest the middle, on the wheel's side | 1/8 in 6061-T6 | 70 x 54 |
| `cut_brake_plate.dxf` | 2, then **tap the three 3.3 mm holes M4**, and countersink the three for the brake on the motor's side. If the real brake's own holes are not threaded, stop first (test 0a) | same sheet | 70 x 60 |
| `cut_outer_plate.dxf` | 2, then countersink the four holes for the bearing block on the motor's side | same sheet | 70 x 54 |

Countersink = widen the hole's mouth into a cone, so a flat screw head sits level. Use a 90 degree bit and stop when the head is just level: these plates are only 3.2 mm thick.

**Sheets to buy,** laid out by the computer with 3 mm between the pieces and to the sheet's edge (`cad run src/sheets.py`; the check fails when a piece no longer fits):

<!-- cad:sheets -->
| Material | Sheet to buy | Count | Pieces on it | Area used |
| --- | --- | --- | --- | --- |
| 1/8 in 6061-T6 | 1/8 x 12 x 12 in | 3 | 20 | 58 % |
| 1/4 in 6061-T6 | 1/4 x 12 x 24 in | 1 | 5 | 61 % |
| 1/8 in HDPE | 1/8 x 24 x 24 in | 1 | 1 | 62 % |
<!-- /cad:sheets -->

The 1/8 in aluminium does not fit on two 12 x 12 in sheets, and not on one 12 x 24 in. The 1/4 in pieces (two drive plates, two anti-tip arms, one coupon) fit on one 12 x 24 in, or on three 12 x 12 in. The floor is 572 mm long: a 12 x 24 in sheet is too narrow, so 24 x 24 in. **Do not cut `cut_drive_plate` or `cut_floor` before you have measured one real corner bracket** (test 2b), **nor any drive, motor, brake or outer plate before you have measured one real brake** (test 0a). File every edge smooth.

## 3D print (STL, ASA)

| File | Print | About |
| --- | --- | --- |
| `print_c1_stool.stl` | 1, top face down as in the file; needs support under the feet | 74 g |
| `print_brake_cover.stl` | 2. Goes round the brake against splashes; the long opening faces down. **A brake coil makes 11.5 W of heat inside it: test 0a says if ASA stands that** | 10 g each |
| `print_tof_block.stl` | 3: two for the cart, one to break in test 3; as it stands, little support | 43 g each |

Weights are for solid plastic. Use at least 5 walls and 50 % infill, or solid: the strength check assumed solid.

## Saw

<!-- cad:saw -->
| Rail 20 x 20, MISUMI HFS5-2020 | Length, mm | Count |
| --- | --- | --- |
| rear mast, **top end tapped M5** | 640 | 1 |
| lower side, **front end tapped M5** | 600 | 2 |
| top side, **front end tapped M5** | 450 | 2 |
| between the anti-tip arms, carries the bumper, **both ends tapped M5** | 400 | 1 |
| cross (4 low, 2 top) | 360 | 6 |
| between the drive plates, **both ends tapped M5** | 347.3 | 2 |
| beside the casters | 290 | 2 |
| upright | 160 | 4 |
| under the 2D LiDAR | 130 | 1 |
| battery stops, offcuts will do | 40 | 4 |
| under the anti-tip arms' lugs, **one end tapped M5** | 20 | 2 |
| | | |
| **Rail 20 x 40, MISUMI HFS5-2040** | | |
| sensor post, **both bores at the bottom tapped M5** | 368 | 1 |
| behind the 3D LiDAR | 140 | 1 |
<!-- /cad:saw -->

About 7.5 m of 20 x 20 and 0.5 m of 20 x 40; the table is counted from the model, saw cuts not counted. MISUMI cuts to length. **The rear mast is a 20 x 20 rail** (it was 20 x 40 before the ninth round).

Also to saw:

- the square tube at 400 mm;
- 208 mm of 1-1/4 x 1-1/4 x 1/8 in angle: two 20 mm slices for the ends of the square tube and two 84 mm pieces, four 5.5 mm holes each, for the anti-tip arms (hole places: `cad/src/anti_tip.py`, `cleat()`). Buy 300 mm;
- **the bucket's two angles**: 3/4 x 3/4 x 1/16 in, 398 mm long each. On each, cut the upright leg away for 19.5 mm at both ends, so the flat leg lies on the rails and the upright one hangs between them;
- sleeves from thin tube, see the end of the screw list.

## Drill and tap

Tap = cut a thread. For M5: drill 4.2 mm (a rail's end bore already has that size), then the M5 tap with oil, one turn in, half a turn back. At least 15 mm deep in rail ends. **Do all of this before step 1 of the build guide,** and brush the chips out: no chips near the electronics.

| Part | What |
| --- | --- |
| 2 lower side rails (600) | tap one end M5: that end is the front. A screw through each anti-tip web goes in here |
| 2 offcuts of 20 mm | tap one end M5, right through. They sit under the anti-tip arms' rear lugs |
| 2 top side rails (450) | tap the front end M5. The tube's long screws go in here |
| 2 rails between the drive plates (347.3) | tap both ends M5 |
| rail between the anti-tip arms (400) | tap both ends M5 |
| rear mast (640) | tap its one bore at the top end M5 |
| sensor post (368, the 20 x 40 rail) | tap both bores at the bottom end M5 |
| front top cross rail (360) | two 5.5 mm holes straight through, top to bottom, 10 mm left and right of its middle |
| square tube | two 5.5 mm holes front to back, 190 mm left and right of its middle; two 5.5 mm holes top to bottom, 150 mm left and right, for the lights; two M5 taps in its top wall for the two front brackets, 10 mm left and right: hold the brackets there and mark |
| 2 angle slices | two 5.5 mm holes each: hold them in place and mark |
| the bucket's two angles | four 5.5 mm holes each in the flat leg, in the middle of its free part: 189 and 100 mm left and right of the angle's middle |
| 2 brake plates | three M4 taps, straight, right through (the jet has cut 3.3 mm) |
| floor | the eight small marks: drill 2.1 mm, tap M2.5, for the stand-offs of the Pi and the IMU. Check the IMU's four on the real board first. The two marks behind the Pi: drill 1.6 mm, tap M2, for the Pi's converter |
| 3D LiDAR plate, GPS plate (its one hole), and the small plates of the drive sides | countersink as in the table above |
| bucket | four 5.5 mm holes in its floor, over the inner holes of the two angles |

**Tools:** saw with a metal blade, drill, 2.1, 3.3, 4.2, 4.5 and 5.5 mm drill bits, 90 degree countersink, M5, M4 and M2.5 taps and handle, file, caliper, square, hex keys 1.5 (a **long** one, for the thin collar), 2, 2.5, 3 and 4 mm, **5.5, 7 and 8 mm wrenches** (lock nuts M3, M4 and M5), **two 13 mm wrenches** (the anti-tip wheels' M8 screws and nuts),
torque wrench for 1.5 to 7 N.m, soldering iron, 1.6 mm drill and M2 tap, medium threadlock, heat paste, paint marker, a sharp knife and a steel rule for the corrugated plastic, safety glasses. For the wires: crimper and stripper.

## Buy

| Part | Maker and number | Need | Price read |
| --- | --- | --- | --- |
| Rail | [MISUMI HFS5-2020](https://us.misumi-ec.com/vona2/detail/110302683830/) | cut list above | not read |
| Rail for the post | [MISUMI HFS5-2040](https://vn.misumi-ec.com/vona2/detail/110302684350) | cut list above | not read |
| Corner bracket, with its 2 screws and nuts | MISUMI [HBLFSN5](https://my.misumi-ec.com/vona2/detail/110300437260/)**-SEP**. Not -SET: its nuts only go in from a rail's end | 34 + 2 spare. **Buy one first** | not read |
| Corner bracket, tab on one side only (front of the post) | MISUMI [HBLFSNK5](https://vn.misumi-ec.com/vona2/detail/110302245360) | 2 | not read; maker gives no load on that page |
| Slot nut M5 | MISUMI [HNTA5-5](https://uk.misumi-ec.com/pdf/fa/2014/P2_0561-0562_F40_EN.pdf) | 133, spares included (10) | not read |
| Aluminium sheet, 1/8 x 12 x 12 in, 6061-T6 | [Online Metals 1246](https://www.onlinemetals.com/en/buy/aluminum/0-125-aluminum-sheet-6061-t6/pid/1246) | 3 | $32.50 |
| Angle 3/4 x 3/4 x 1/16 in, 6061-T6, under the bucket (ninth round) | any | 0.8 m | not looked up |
| Square tube, 1-1/4 x 1/8 in, 24 in, 6063-T52 | [Online Metals 1194](https://www.onlinemetals.com/en/buy/aluminum/1-25-x-0-125-aluminum-square-tube-6063-t52-extruded/pid/1194) | 1 | $28.11 |
| Aluminium sheet, 1/4 x 12 x 24 in, 6061-T6 | any metal shop | 1 | not looked up |
| Pillow block, 8 mm REX bore, 32 x 32 mm holes | [goBILDA 1603-0032-4008](https://www.gobilda.com/8mm-rex-bore-face-thru-hole-pillow-block-32mm-x-32mm-mounting-pattern/) (not the plain 8 mm one, 1603-0032-0008) | 4 | $7.99 |
| Spacer, 4 mm hole, 6 mm wide, 36 mm long, 4-pack | [goBILDA 1502-0006-0360](https://www.gobilda.com/1502-series-4mm-id-spacer-6mm-od-36mm-length-4-pack/) | 2 | $4.09 |
| The same, 6 mm long, 4-pack | goBILDA 1502-0006-0060 | 2 | not read |
| **Brake that clamps without power**, 24 V, 2.0 N.m, 8 mm bore (provisional). **Buy one, do test 0a, then the second** | [StepperOnline SWB-03](https://www.omc-stepperonline.com/dc-electromagnetic-brake-24v-2-0nm-283oz-in-for-nema-23-24-stepper-motor-swb-03) | 2 | $32.67 |
| Thin clamp collar, 8 mm bore, 20 across, 5.5 wide. goBILDA's 9 mm one does not fit beside the brake | Ruland ENCL20-8MM-SS | 2 | not read; how hard it holds is not published |
| Shim ring 8 x 10 x 0.5 mm, steel | any | 2 | not looked up |
| Ring for the shaft, 8 mm hole, 10 outside, 3.5 long in all (3 + 0.5 shim) | goBILDA 1522-0010-0030, a pack of 4, with the shim ring above | 2 | not read |
| 12 to 24 V converter for the brakes, sealed | [78DCCON12V24V](https://www.elexp.com/products/78dccon12v24v-72w-converter-regulator) | 1 | $16.95 |
| K1, big relay, 50 A, 12 V coil | Altran ALEV50**-BN**, not the plain -B, whose contacts have a plus and a minus side | 1 | JPY 5,167 |
| K2, K3, relay 12 V with two changeover contacts, with socket | Schneider RPM22JD, RPZF2 | 2 | not read |
| **Electrical's list changes often** (K9, K10, K11, control board, brake board, minus bar, D1, small converters, TH1, F14): `parts.csv` and [`wiring.md`](../../2026-12-24-whole-cart-check/details/wiring.md) section 8 are right where this table differs | | | |
| Computers and sensors (Jetson, Raspberry Pi, both LiDARs, camera, GPS antenna and receiver, IMU, curb sensors, headlights, battery, RoboClaw) | every one is a line in [`parts.csv`](parts.csv) | | |
| Small board for K8: 2 transistors, 3 capacitors, 4 diodes, 3 resistors | values in `parts.csv` | 1 set | not looked up |
| Current sensor for each brake coil | Adafruit [4226](https://www.adafruit.com/product/4226) (INA260) | 2 | $9.95 |
| 12 V converter for the 3D LiDAR alone | Pololu [S18V20F12](https://www.pololu.com/product/2577/specs) | 1 | $29.95 |
| K5, small relay 12 V | Omron G5V-2-DC12 | 1 | not read |
| K7, small relay **9 V**: tells the stop chain that the brakes have their 24 V. With zener Z1, 15 V 3 W | Omron G5V-2-DC9, 1N5929B | 1 each | not read |
| C1, 22 mF 35 V; R5, 22 ohm 5 W flameproof; D7, Schottky 3 A 40 V; a small board for them and K7 | any; D7 is 1N5822 | 1 each | not read |
| K6, low-battery relay | Broyce LBVR/A 12-24VDC | 1 | not read |
| Resistor 1.5 ohm, 50 W | Arcol HS50 1R5 | 2 | not read |
| Fuse block, 8 ways, with cover | Blue Sea [5046](https://www.bluesea.com/products/5046) | 1 | not read |
| In-line fuse holders: F1 (on the floor beside the battery), F9, F10; and a small one for F14 | Blue Sea 5064; Littelfuse FHAC0001ZXJ for F14 | 3 + 1 | not read |
| Main switch, a 30 A breaker with a black toggle | Blue Sea [7220](https://www.bluesea.com/products/7220) | 1 | not read |
| Restart button, green | Schneider XB5AA31 | 1 | not read |
| Lamps for 8 mm holes: amber 24 V (brakes off), red 12 V (motor power on), white 12 V (press green now) | **not chosen** | 1 each | |
| All other diodes, resistors, fuses and wire | [`parts.csv`](parts.csv), every line marked **Electrical decides** | | |
| Brake release button, springs back, guarded | **not chosen**, for Electrical | 1 | |
| Nylon stand-offs M2.5: four of 10 mm, four of 5 mm, **thread at most 4 mm long** (cut it) | any | 8 | not looked up |
| Swivel caster 150 mm, grey rubber tyre (150 x 30 mm, 80 Shore A), plate 90 x 66 mm, holes 75 x 45, 1.0 kg (provisional product; rubber decided by the project lead on 26 Dec 2026, D-032). The nylon-wheel LKPA-POA 150G fits the same holes and is 0.2 kg lighter each; one line in `params/cart.yaml` swaps them | Blickle LKPA-VPA 150G, blickle.co.uk/product/LKPA-VPA-150G-286971 | 2 | not on the page |
| Bucket: stacking box 400 x 300 x 220 mm, 0.81 kg (ninth round, provisional) | Utz EUROWAVE, article 21296082, utzgroup.ch | 1 | not on the page |
| E-stop button in a yellow box, twist to release (a safety part, so Electrical decides). It needs **two** opening contacts: the box's own, which also opens if the contact comes off the button, and one more block | Schneider XALK1786 with one ZBE102 | 1 | see `parts.csv` |
| Headlights, 12 V, about 3 W, with their own U bracket | **not chosen**: those with a drawing are 12 W and 80 mm across | 2 | |
| Hook-and-loop straps | any | 2 of 20 x 500 mm for the battery, 13 of 10 x 300 mm, 4 sticky pieces of 20 x 40 mm | not looked up |
| Bumper: firm closed-cell foam, 15 thick, 20 high, 413 long, sticky back. Goes on the rail between the anti-tip arms | any | 1 | not looked up |
| **Anti-tip wheel** (ninth round, provisional): 50 x 18 mm nylon, plain 8 mm bore, hub 22 mm, 0.1 kg. Rated 75 kg rolling and 190 kg standing; a hard shove gives up to about 100 kg for an instant, standing | Blickle PO 50/8G, blickle.us/en-us/product/PO-50-8G-387316 | 2 | not on the page |
| Its axle: hex screw M8 x 50, **threaded to the head**, class 10.9, with two large washers (24 mm across, 2 thick), a thin nut, two flat washers and a nylon lock nut. Not a part-threaded screw: the thin nut sits 10 mm from the head and needs thread there | any | 2 sets | not looked up |
| Rubber grommet for a 22 mm hole | any | 2 | not looked up |
| Lid for the electronics, two splash covers and a 60 x 60 x 25 mm fan, 12 V, with a filter | **draft**: lid 236 x 338 x 75 mm and the two small covers, folded from one 500 x 600 mm sheet of 4 mm corrugated polypropylene (sign board); Electrical decides | 1 | |
| Large washers M5, 20 mm across, 2 mm thick, steel (under the screws of the bucket's angles) | any | 4 | not looked up |
| Cable clips that snap into a rail's slot, or stick-on tie mounts with cable ties | any | 17: 3 drawn on the mast, 14 not drawn | not looked up |
| Threadlock (medium), heat paste, paint marker | any | 1 each | not looked up |
| Drive wheel, 192 x 72 mm (provisional) | [goBILDA 3616-0014-0192](https://gobilda.com/wasteland-wheel-192mm-diameter-72mm-width) | 2 | $39.99 |
| Hub for it, 8 mm REX, 32 mm holes (provisional) | [goBILDA 1313-1632-4008](https://www.gobilda.com/1313-series-hyper-hub-8mm-rex-bore/) | 2 | $12.99 |
| Angle, 1-1/4 x 1-1/4 x 1/8 in, 6061-T6 | any | 208 mm used; buy 300 mm | not looked up |
| HDPE sheet, **1/8** x 24 x 24 in, for the floor | any plastics shop | 1 | not looked up; the 1/4 in one was $34.49 |
| ASA, 1 kg | [Polymaker PolyLite](https://www.bhphotovideo.com/c/product/1721180-REG/polymaker_pf01001_polylite_asa_1_75mm_1000g.html) | 1 | $29.99, out of stock there |
| Brass inserts M2, short | [Prusa, 100](https://www.prusa3d.com/product/heat-set-inserts-m2-short-100-pcs) | 4 | $11.99; check they fit a 3.2 mm hole |
| Wedge-lock washers M5 | [Nord-Lock, 20](https://www.globalindustrial.com/p/wedge-locking-washer-carbon-steel-zinc-flake-coated-m5-10-pkg-of-20), type NL5: 9 mm across, 1.8 thick | 5 packs: 87 used, all drawn | $25.95 a pack |
| Wedge-lock washers M4 | Nord-Lock NL4 | 6 pairs | not read |
| Motor (decided, D-030) | [goBILDA 5204-8002-0071](https://www.gobilda.com/5204-series-yellow-jacket-planetary-gear-motor-71-2-1-ratio-80mm-length-8mm-rex-shaft-84-rpm-3-3-5v-encoder) | 2 | $56.99 each |

The parts with a price come to about $476 without the motors (since the ninth round about $467: the new anti-tip wheels, the casters and the bucket have no price on their pages): $239 for the mounts, tube and sheet, over the $55 wished for in the spec (R20), $146 for
wheels, hubs, blocks and spacers, and $82 for two brakes and their converter. Rail, brackets, casters, screws, relays, switches and a few sheets are not in it.

**Screws** (any metric supplier, steel, hex socket). Do not swap lengths: a long screw destroys a LiDAR.

<!-- cad:screws -->
| Screw | With each | Count | Where |
| --- | --- | --- | --- |
| M2 x 5 | - | 4 | curb sensors to their blocks 4 |
| M2.5 x 8 | washer M2.5, 0.5 mm thick | 4 | 2D LiDAR to its stool 4 |
| M3 x 16 button | M3 lock nut | 8 | brake resistors to the drive plates 8 |
| M3 x 8 flat head | - | 4 | 3D LiDAR to its plate 4 |
| M4 x 10 flat head | - | 14 | motor plate to the motor 8, brake to its plate 6 |
| M4 x 65 socket head | M4 lock nut | 8 | the four long screws of each drive side 8 |
| M4 x 16 flat head | M4 lock nut | 8 | outer bearing block to the outer plate 8 |
| M4 x 14 button | - | 8 | hub to wheel 8 |
| M4 x 20 socket head | wedge-lock washer M4, a pair | 6 | inner bearing block, from the motor's side 6 |
| M4 x 8 | washer M4, 0.8 mm thick | 2 | camera to its plate 2 |
| M5 x 10 button | wedge-lock washer M5, a pair | 49 | webs into the front cross rail 8, 3D LiDAR's two side plates 10, three foot plates to their cross rails 12, foot plates to the front post and the rear mast 12, E-stop plate to the mast 2, rear light's plate to the mast 2, switch panel 3 |
| M5 x 12 button | wedge-lock washer M5, a pair | 18 | anti-tip arms to the lower side rails 8, drive plates to the lower side rails 10 |
| M5 x 8 button | wide washer M5, 15 mm across | 18 | battery stops, up through the floor 8, floor to the rails 10 |
| M5 x 8 button | - | 12 | end angles of the square tube 4, camera plate to the post 4, 3D LiDAR's plate to its rail piece 4 |
| M5 x 16 button, class 8.8 or better | M5 lock nut + wedge-lock washer M5, a pair | 8 | anti-tip arm to its angle piece 4, angle piece to the web 4 |
| M5 x 10 button | wide washer M5, 15 mm across | 8 | casters, up into the rails 8 |
| M5 x 20 | washer M5, 1 mm thick, 10 mm across | 7 | 2D LiDAR's printed stool to the rails 3, curb-sensor blocks to the front cross rail 4 |
| M5 x 20 | wedge-lock washer M5, a pair | 6 | anti-tip arms into the ends of the bumper's rail 2, drive plates into the ends of the two tie rails 4 |
| M5 x 16 button, class 8.8 or better | wedge-lock washer M5, a pair | 4 | anti-tip arm's lug into its block 2, web into the lower side rail's tapped end 2 |
| M5 x 10 button | - | 4 | the two front brackets of the post 4 |
| M5 x 8 button | large washer M5, 20 mm across, 2 mm thick | 4 | the bucket's two angles to the top side rails 4 |
| M5 x 14 button | M5 lock nut + wide washer M5, 15 mm across | 4 | bucket's floor to its two angles 4 |
| M5 x 12 button | wide washer M5, 15 mm across | 4 | electronics tray, through its tabs and the floor into the lower side rails 4 |
| M5 x 45 | - | 2 | end angles of the square tube 2 |
| M5 x 35 | wedge-lock washer M5, a pair | 2 | up through the front top cross rail into the post 2 |
| M5 x 45 | M5 lock nut | 2 | headlights, down through the square tube 2 |
| M5 x 16 flat head | - | 1 | GPS plate into the mast's top end 1 |
| M5 x 25 button | wide washer M5, 15 mm across | 1 | rectifier D1, through tray and floor into the right 290 rail 1 |
| M3 x 12 screw, nylon standoff 6 mm and nut, set | not drawn | 4 | RoboClaw, through the tray's sleeves |
| M3 x 10 screw, 6 mm standoff and nut, set | not drawn | 8 | control board 4, brake board 4, from under the tray |
| M5 x 12 with nut | not drawn | 2 | minus bar, from under the tray |
| M2 x 10 screw, 4 mm spacer and nut, set | not drawn | 2 | the Jetson's converter, on the tray |
| M2 x 8 screw and 4 mm spacer, set | not drawn | 2 | the Pi's converter, into the floor's two M2 taps |
| M4 x 12 flat head and nut, from under the tray | not drawn | 2 | fuse block; mark its holes with the block in hand |
| M4 x 10, from below into the antenna | not drawn | 2 | GPS antenna to its plate, chosen with the antenna in hand |
| M4 screws, nuts and washers for the E-stop's box, chosen with the box in hand | not drawn | 4 | E-stop box to its plate |
| M4 x 35 screw and nut | not drawn | 4 | fan to the lid (draft) |
<!-- /cad:screws -->

Counted from the model: a screw that is in this table and "not drawn" has no solid in the drawing, so nothing checks that it fits. "With each" is what goes on every screw of that row.
Flat washers to buy besides: thin M5 washers: 21 (1 mm thick, 10 mm across; three at each of the seven M5 x 20 of the printed parts), and one more wide M5 washer for D1's screw.

**No screw may stand more than 5.5 mm in a slot, or less than 3.5,** or it touches the bottom before it clamps, or holds by too few threads. The slot is about 6 mm deep on paper; its real depth is test 2. The lengths above give 3.6 to 5.5 (`checks.py`, screw_depth, which fails outside these limits).

**How tight** (nothing here is tested by us):

| Joint | N.m | Where the number comes from |
| --- | --- | --- |
| M5 into slot nuts | up to 6.8; start at 5 and see if it slips | MISUMI's reference for HNTA5 nuts ([catalogue page](https://uk.misumi-ec.com/pdf/fa/2014/P2_0561-0562_F40_EN.pdf)). Buy class 10.9 screws |
| M5 into a tapped rail end or the tube, and all M5 x 8 | about 4 | less thread in soft aluminium: assumed |
| M5 on plastic (floor, tray, bucket, D1) | snug, about 1.5 | assumed; plastic creeps, so check again after a week |
| M3 flat heads into the 3D LiDAR, M2.5 into the 2D LiDAR, M2 | about 0.6, 0.4 and 0.2: two fingers on the key | assumed; the makers give none |
| M4 x 65 | about 3 | usual for M4 steel, class 8.8 |
| M4 x 20 into the brake plate | about 1.5, no threadlock: the wedge washers hold it | only 2.7 mm of thread in aluminium. By hand about 2.4 times what the brake's 2 N.m needs |
| M4 flat heads in the thin plates | about 2, with medium threadlock | assumed |
| M4 into the motor, M4 hub to wheel | about 2, with medium threadlock | assumed; goBILDA gives none |
| thin collar (M2 screw), hub clamp, brake's own set screws | firm by hand on the short end of the key | not published. The collar is the smallest screw that holds a wheel on: test 0 pulls on it |

Draw a paint line over every screw and look at the lines after the first kilometre.

**Sleeves,** cut from thin tube with a small saw and filed square: 7 of 7 mm outside, 5.2 inside, 12 long (printed parts); 4 of the same tube, 4 long (the tray's tabs); 4 of 5 / 3.2, 4 long (the tray under the RoboClaw); 4 of 4.5 / 2.7, 4 long (2D LiDAR). They carry the clamping force, so plastic does not creep and
let the screw go loose.

## One drive side

[Picture, cut in half](../drive_side.png). **Do not change the order.** No nut sits behind the brake any more: every screw can be tightened from outside. Have the brake on a 24 V bench supply (0.5 A) whenever the shaft has to turn.
All of this is worked out on paper. If a real part disagrees, stop and write it down.

**On the desk first, two small packets:**

- **Brake packet.** Screw the brake to the wheel's side of the brake plate, three M4 x 10 flat heads from behind, threadlock. Heads level or lower: the bearing block lies on them.
- **Outer packet.** Screw a bearing block to the outer plate with four M4 x 16 flat heads, nuts on the block. Its small raised ring faces the plate.

**Then:**

1. Push the motor's nose through the drive plate from the inside, the side the motor stays on.
2. From the outside, screw the motor plate to the motor with four M4 x 10 flat heads and threadlock. Tighten now: the bearing block covers them later. The heads must be level or lower.
3. Slide on the inner bearing block and, at the four outer corners, the 6 mm spacers.
4. Slide on the brake packet. From the **motor's side**, three M4 x 20 socket heads, each with an NL4 wedge washer, go through the drive plate, motor plate and block into the threads of the brake plate. Loose for now. The block's fourth hole, low at the rear, stays empty: a brake screw is in its way.
5. **Brake on, shaft turning:** turn the shaft while tightening these three screws, a little on each in turn. The bearings, not the screws, must decide where the motor sits.
6. Fix the brake's own hub to the shaft: its small set screws must stand on **flats** of the shaft, not on a rounded edge. Threadlock. *You must be able to reach them here; test 0a checks that.*
7. Printed cover over the brake, long opening down, wire out at the bottom.
8. Slide on the thin collar, loose, then the 0.5 mm shim. Put the 36 mm spacers at the corners, then the outer packet.
9. Four M4 x 65 from the wheel's side, lock nuts on the motor's side of the drive plate. Tighten a little at a time, again turning the shaft.
10. Through the opening at the bottom, with the long 1.5 mm key: push the collar outwards against the shim and the outer bearing, so it only just touches, and tighten it. **It stops the wheel from walking out.**
11. The 3.5 mm ring and the wheel hub come in step 3 of [`build.md`](../build.md). **They stop the wheel from walking in.**
12. Bolt the plate to the lower rail with five M5 x 12 and wedge washers (two behind the notch, three in front of it), then put in the two tie rails.

**The brake and this shaft.** The shaft is not round: goBILDA calls it REX, an 8 mm round with six flats, 7 mm across. The brake's hole is a plain 8 mm round one, 0.01 to 0.03 mm larger. So on paper it slides on, but it touches only
on six thin lines, and **only its set screws on the flats carry the turning force**. The maker's sheet also has the number 7.15 beside the hole. If that means the hole has a flat side, the shaft does not go in until one of its flats is filed about 0.35 mm deeper. Test 0a tells.

**Three things to write down in test 0a, before anything is cut:**

1. **The angle between the set screws.** The shaft's flats are 60 degrees apart. Two set screws 120 or 180 degrees apart can both stand on a flat. **Two that are 90 degrees apart cannot:** one stands on an edge, slips and works loose.
2. **Are the brake's three mounting holes threaded, or plain?** We drew M4 threads, 8 mm deep. If they are plain, the screws need nuts on the brake's far side, and that room is not drawn.
3. **Does it hold 50 reversals at 2 N.m?** By hand, set screws that only rub hold about 1.1 N.m (two M3) or 2.4 (two M4), so it may well fail.

**If the hub slips or the angle is wrong:** bolt a goBILDA **clamp hub with a REX bore** (1310 series Hyper Hub, 8 mm REX, about 23 g) to the brake's rotor. It grips all six flats. It needs length that this drive side does not have, so the drive side is then drawn again.
**Never drill a cross hole or a pin hole in the shaft.** It is also the axle, and it is already the weakest part here (test 0).

Taking a motor out later: wheel, hub, ring, four long screws, outer packet, collar, cover, the brake hub's set screws, the three M4 x 20, brake packet, block, four M4 x 10, then the motor comes out inwards.

## All files at once

`cd cad && cad run src/make_files.py` writes `whole_cart.step` for Onshape, every DXF and STL, and `parts.csv` counted from the model, into `cad/make/`. The STEP stays out of git.
To change something first: [`cad/CHANGE-IT.md`](../../../../cad/CHANGE-IT.md). To build it: [`build.md`](../build.md).
