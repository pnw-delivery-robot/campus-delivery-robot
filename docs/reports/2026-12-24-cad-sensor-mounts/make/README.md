# Everything needed to make it

Draft files. [`parts.csv`](parts.csv) is the same list counted by the model. **Cut the coupon first** (test 1 in [`../tests.md`](../tests.md)) and check its holes before cutting the rest. Prices were read on 2026-12-24
where a price is given; "not read" means check it on the page. Nothing has been ordered.

## Water jet (DXF, millimetres, true size, no allowance for the width of the jet)

| File | Cut | Material | Size |
| --- | --- | --- | --- |
| `cut_coupon.dxf` | 2: one in 1/8 in, one in 1/4 in | 6061-T6 | 110 x 40 |
| `cut_l2_cheek.dxf` | 2 (turn one over) | same sheet | 68 x 141 |
| `cut_l2_plate.dxf` | 1, then countersink the four small holes by hand for M3 flat heads, on the back. Screw the LiDAR on before the plate goes on its rail | same sheet | 62 x 110 |
| `cut_camera_plate.dxf` | 1 | same sheet | 92 x 64 |
| `cut_estop_plate.dxf` | 1. Hold the button's box on it, mark its holes, drill them, and buy screws to fit | same sheet | 68 x 110 |
| `cut_gps_plate.dxf` | 1, then countersink both holes for M5 flat heads | same sheet. The antenna's magnet does not hold on aluminium: screw it on from below through its own two M4 holes. Hold it on the plate, mark, drill 4.5 mm | 100 round |
| `cut_foot_tee.dxf` | 3: front post, and top and bottom of the rear mast | same sheet | 116 x 100 |
| `cut_switch_panel.dxf` | 1. The slot is for the main switch, a breaker with a toggle: hold the real one on it, mark its two screws, drill. The three 8 mm holes are for the lamps | same sheet | 95 x 114 |
| `cut_floor.dxf` | 1 | **3/16 in** HDPE | 572 x 400 |
| `cut_tray.dxf` | 1. The fuse block has no holes in it yet: lay the real block down, mark, drill, and screw it from below with two M4 flat heads | 1/8 in HDPE | 238 x 340 |
| `cut_drive_plate.dxf` | 2 (turn one over). Recut on 25 Dec: the notch and the five rail holes moved | **1/4 in** 6061-T6 | 155 x 135 |
| `cut_antitip_arm.dxf` | 2 (turn one over). New on 25 Dec, provisional: the arm of an anti-tip wheel. The low hole is 8.1 mm, for a 5/16 in bolt | same sheet | 184 x 159 |
| `cut_motor_plate.dxf` | 2. The holes follow goBILDA's drawing. Countersink the four M4 holes nearest the middle, on the wheel's side | 1/8 in 6061-T6 | 70 x 54 |
| `cut_brake_plate.dxf` | 2, then **tap the three 3.3 mm holes M4**, and countersink the three for the brake on the motor's side. If the real brake's own holes are not threaded, stop first (test 0a) | same sheet | 70 x 60 |
| `cut_outer_plate.dxf` | 2, then countersink the four holes for the bearing block on the motor's side | same sheet | 70 x 54 |

Countersink = widen the hole's mouth into a cone, so a flat screw head sits level. Use a 90 degree bit and stop when the head is just level: these plates are only 3.2 mm thick.

The 1/8 in aluminium needs two 12 x 12 in sheets, both drive plates and their coupon one of 1/4 in, and the two anti-tip arms a second one (or one 12 x 24 in for all). **Do not cut `cut_drive_plate` or `cut_floor` before you have measured one real corner bracket** (test 2b), **nor any drive, motor, brake or outer plate before you have measured one real brake** (test 0a). File every edge smooth.

## 3D print (STL, ASA)

| File | Print | About |
| --- | --- | --- |
| `print_c1_stool.stl` | 1, top face down as in the file; needs support under the feet | 74 g |
| `print_brake_cover.stl` | 2. Goes round the brake against splashes; the long opening faces down. **A brake coil makes 11.5 W of heat inside it: test 0a says if ASA stands that** | 10 g each |
| `print_tof_block.stl` | 3: two for the cart, one to break in test 3; as it stands, little support | 43 g each |

Weights are for solid plastic. Use at least 5 walls and 50 % infill, or solid: the strength check assumed solid.

## Saw

| Rail, MISUMI HFS5-2020 | Length, mm | Count |
| --- | --- | --- |
| lower side | 600 | 2 |
| top side, **front end tapped M5** | 450 | 2 |
| cross (4 low, 2 top) | 360 | 6 |
| between the anti-tip arms, carries the bumper, **both ends tapped M5** | 400 | 1 |
| between the drive plates, **both ends tapped M5** | 347.3 | 2 |
| beside the casters | 290 | 2 |
| upright | 160 | 4 |
| under the 2D LiDAR | 130 | 1 |
| battery stops, offcuts will do | 40 | 4 |
| | | |
| **Rail, MISUMI HFS5-2040 (20 x 40)** | | |
| rear mast, **both bores at the top tapped M5** | 640 | 1 |
| sensor post, **both bores at the bottom tapped M5** | 368 | 1 |
| behind the 3D LiDAR | 140 | 1 |

6.9 m of 20 x 20 and 1.2 m of 20 x 40, saw cuts not counted. MISUMI cuts to length. Also: the square tube at 400 mm, two 20 mm slices of 1-1/4 in angle, and **the bucket's two angles**: 3/4 x 3/4 x 1/8 in, 398 mm long. On each, cut the upright leg away for 19.5 mm at both ends, so the flat leg lies on the rails and the upright one hangs between them.

## Drill and tap

Tap = cut a thread. For M5: drill 4.2 mm, then the M5 tap with oil, one turn in, half a turn back. Taps at least 15 mm deep in rail ends.

| Part | What |
| --- | --- |
| 2 top side rails (450) | tap the front end M5. The tube's long screws go in here |
| 2 rails between the drive plates (347.3) | tap both ends M5 |
| rail between the anti-tip arms (400) | tap both ends M5 |
| rear mast (640) and sensor post (368) | tap both holes at one end M5 |
| front top cross rail (360) | two 5.5 mm holes straight through, top to bottom, 10 mm left and right of its middle |
| square tube | two 5.5 mm holes front to back, 190 mm left and right of its middle; two 5.5 mm holes top to bottom, 150 mm left and right, for the lights; two M5 taps in its top wall for the two front brackets, 10 mm left and right: hold the brackets there and mark |
| 2 angle slices | two 5.5 mm holes each: hold them in place and mark |
| the bucket's two angles | four 5.5 mm holes each in the flat leg, in the middle of its free part: 189 and 100 mm left and right of the angle's middle |
| 2 brake plates | three M4 taps, straight, right through (the jet has cut 3.3 mm) |
| floor | the eight small marks: drill 2.1 mm, tap M2.5, for the stand-offs of the Pi and the IMU. Check the IMU's four on the real board first |
| 3D LiDAR plate, GPS plate, and the small plates of the drive sides | countersink as in the table above |
| bucket | four 5.5 mm holes in its floor, over the inner holes of the two angles |

**Tools:** saw with a metal blade, drill, 2.1, 3.3, 4.2, 4.5 and 5.5 mm drill bits, 90 degree countersink, M5, M4 and M2.5 taps and handle, file, caliper, square, hex keys 1.5 (a **long** one, for the thin collar), 2, 2.5, 3 and 4 mm, **7 mm and 8 mm wrenches** (lock nuts M4 and M5), **two 1/2 in wrenches** (the anti-tip wheels' bolts and nuts),
torque wrench for 1.5 to 7 N.m, soldering iron, medium threadlock, paint marker, safety glasses. For the wires: crimper and stripper.

## Buy

| Part | Maker and number | Need | Price read |
| --- | --- | --- | --- |
| Rail | [MISUMI HFS5-2020](https://us.misumi-ec.com/vona2/detail/110302683830/) | cut list above | not read |
| Rail for the post | [MISUMI HFS5-2040](https://vn.misumi-ec.com/vona2/detail/110302684350) | cut list above | not read |
| Corner bracket, with its 2 screws and nuts | MISUMI [HBLFSN5](https://my.misumi-ec.com/vona2/detail/110300437260/)**-SEP**. Not -SET: its nuts only go in from a rail's end | 34 + 2 spare. **Buy one first** | not read |
| Corner bracket, tab on one side only (front of the post) | MISUMI [HBLFSNK5](https://vn.misumi-ec.com/vona2/detail/110302245360) | 2 | not read; maker gives no load on that page |
| Slot nut M5 | MISUMI [HNTA5-5](https://uk.misumi-ec.com/pdf/fa/2014/P2_0561-0562_F40_EN.pdf) | 118 + 10 spare | not read |
| Aluminium sheet, 1/8 x 12 x 12 in, 6061-T6 | [Online Metals 1246](https://www.onlinemetals.com/en/buy/aluminum/0-125-aluminum-sheet-6061-t6/pid/1246) | 2 | $32.50 |
| Angle 3/4 x 3/4 x 1/8 in, 6061-T6, under the bucket | [Online Metals 970](https://www.onlinemetals.com/en/buy/aluminum/pid/970) | 0.8 m | not read |
| Square tube, 1-1/4 x 1/8 in, 24 in, 6063-T52 | [Online Metals 1194](https://www.onlinemetals.com/en/buy/aluminum/1-25-x-0-125-aluminum-square-tube-6063-t52-extruded/pid/1194) | 1 | $28.11 |
| Aluminium sheet, 1/4 x 12 x 12 in, 6061-T6 | any metal shop | 1 | not looked up |
| HDPE sheet, 1/8 x 12 x 24 in | any plastics shop | 1 | not looked up |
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
| K4 and K8, car relay 12 V, one closing contact, with socket. K8 lets go when the Raspberry Pi hangs | TE V23074-H1005-A502 | 2 | about $5 without socket |
| Small board for K8: 2 transistors, 3 capacitors, 4 diodes, 3 resistors | values in `parts.csv` | 1 set | not looked up |
| Current sensor for each brake coil | Adafruit [4226](https://www.adafruit.com/product/4226) (INA260) | 2 | $9.95 |
| 12 V converter for the 3D LiDAR alone | Pololu [S18V20F12](https://www.pololu.com/product/2577/specs) | 1 | $29.95 |
| K5, small relay 12 V | Omron G5V-2-DC12 | 1 | not read |
| K7, small relay **9 V**: tells the stop chain that the brakes have their 24 V. With zener Z1, 15 V 3 W | Omron G5V-2-DC9, 1N5929B | 1 each | not read |
| C1, 22 mF 35 V; R5, 22 ohm 5 W flameproof; D7, Schottky 3 A 40 V; a small board for them and K7 | any; D7 is 1N5822 | 1 each | not read |
| K6, low-battery relay | Broyce LBVR/A 12-24VDC | 1 | not read |
| Resistor 1.5 ohm, 50 W | Arcol HS50 1R5 | 2 | not read |
| Fuse block, 8 ways, with cover | Blue Sea [5046](https://www.bluesea.com/products/5046) | 1 | not read |
| In-line fuse holders: F1, F9, F10, **F11 for the brakes** | Blue Sea 5064 for F1, any for the rest | 4 | not read |
| Main switch, a 30 A breaker with a black toggle | Blue Sea [7220](https://www.bluesea.com/products/7220) | 1 | not read |
| Restart button, green | Schneider XB5AA31 | 1 | not read |
| Lamps for 8 mm holes: amber 24 V (brakes off), red 12 V (motor power on), white 12 V (press green now) | **not chosen** | 1 each | |
| All other diodes, resistors, fuses and wire | [`parts.csv`](parts.csv), every line marked **Electrical decides** | | |
| Brake release button, springs back, guarded | **not chosen**, for Electrical | 1 | |
| Nylon stand-offs M2.5: four of 10 mm, four of 5 mm, **thread at most 4 mm long** (cut it) | any | 8 | not looked up |
| Swivel caster, 6 in, plate 2-1/2 x 3-5/8 in | [Zoro 406P71](https://www.zoro.com/zoro-select-plate-caster-swivel-rubber-7-516h-406p71/i/G6593890/) | 2 | $20.29 |
| E-stop button in a yellow box, twist to release (provisional; a safety part, so Electrical decides). Needs **two** opening contacts: XALK178F | [Schneider XALK178](https://se.com/id/en/product/XALK178) | 1 | not read; a two-contact version was $131.99 at Zoro, so compare |
| Headlights, 12 V, about 3 W, with their own U bracket | **not chosen**: those with a drawing are 12 W and 80 mm across | 2 | |
| Hook-and-loop straps | any | 2 of 20 x 500 mm for the battery, 11 of 10 x 300 mm | not looked up |
| Bumper: firm closed-cell foam, 15 thick, 20 high, 413 long, sticky back. Goes on the rail between the anti-tip arms | any | 1 | not looked up |
| **Anti-tip wheel** (provisional, 25 Dec): 2 x 13/16 in soft rubber on a plastic hub, plain 5/16 in bore, hub 0.92 in long. **Rated 80 lb (356 N) rolling; the arm is drawn for 420 N, so its maker's word on a short hard knock is wanted before buying** | [Alco AL-87501](https://www.alcosales.com/products/87501.asp) | 2 | $4.74 (read 25 Dec) |
| Its axle: hex bolt 5/16-18 x 2 in, grade 5, with a thin (jam) nut, a nylon lock nut and three flat washers 11/16 in across | any | 2 sets | not looked up |
| Rubber grommet for a 22 mm hole | any | 2 | not looked up |
| Lid for the electronics and a 60 x 60 x 25 mm fan, 12 V, with a filter | **draft**: 236 x 338 x 75 mm, folded from one 500 x 600 mm sheet of 4 mm corrugated polypropylene (sign board); Electrical decides | 1 | |
| Drive wheel, 192 x 72 mm (provisional) | [goBILDA 3616-0014-0192](https://gobilda.com/wasteland-wheel-192mm-diameter-72mm-width) | 2 | $39.99 |
| Hub for it, 8 mm REX, 32 mm holes (provisional) | [goBILDA 1313-1632-4008](https://www.gobilda.com/1313-series-hyper-hub-8mm-rex-bore/) | 2 | $12.99 |
| Angle, 1-1/4 x 1-1/4 x 1/8 in | any aluminium | 40 mm | not looked up |
| HDPE sheet, **3/16** x 24 x 24 in, for the floor | any plastics shop | 1 | not looked up; the 1/4 in one was $34.49 |
| ASA, 1 kg | [Polymaker PolyLite](https://www.bhphotovideo.com/c/product/1721180-REG/polymaker_pf01001_polylite_asa_1_75mm_1000g.html) | 1 | $29.99, out of stock there |
| Brass inserts M2, short | [Prusa, 100](https://www.prusa3d.com/product/heat-set-inserts-m2-short-100-pcs) | 4 | $11.99; check they fit a 3.2 mm hole |
| Wedge-lock washers M5 | [Nord-Lock, 20](https://www.globalindustrial.com/p/wedge-locking-washer-carbon-steel-zinc-flake-coated-m5-10-pkg-of-20), type NL5: 9 mm across, 1.8 thick | 4 packs (71 used) | $25.95 a pack |
| Wedge-lock washers M4 | Nord-Lock NL4 | 6 pairs | not read |
| Motor (decided, D-030) | [goBILDA 5204-8002-0071](https://www.gobilda.com/5204-series-yellow-jacket-planetary-gear-motor-71-2-1-ratio-80mm-length-8mm-rex-shaft-84-rpm-3-3-5v-encoder) | 2 | $56.99 each |

The parts with a price come to about $476 without the motors ($9 of it the two anti-tip wheels, since 25 Dec): $239 for the mounts, tube and sheet, over the $55 wished for in the spec (R20), $146 for
wheels, hubs, blocks and spacers, and $82 for two brakes and their converter. Rail, brackets, casters, screws, relays, switches and a few sheets are not in it.

**Screws** (any metric supplier, steel, hex socket). Do not swap lengths: a long screw destroys a LiDAR.

| Screw | Count | Where |
| --- | --- | --- |
| M5 x 8 button | 16 | camera plate 4, 3D LiDAR plate 4, end angles 4, the bucket's angles 4 |
| M5 x 10 button + **wedge washer** | 45 | three foot plates 30, 3D LiDAR side plates 10, E-stop plate 2, switch panel 3 |
| M5 x 10 button | 4 | the two front brackets: 2 into the tube's taps, 2 into the post |
| M5 x 14 button + wide washer + lock nut | 4 | bucket's floor to the two angles, nuts underneath. Right for a floor 3 mm thick; choose again with the real bucket |
| M5 x 10 button + wide washer | 10 | floor to the rail; tight in the two round holes, snug in the slots |
| M5 x 10 button + wide washer | 8 | battery stops, from below through the floor |
| M5 x 12 button + **two** wide washers | 8 | casters |
| M5 x 14 button + **wedge washer** | 18 | drive plates to the lower rails 10, anti-tip arms to the same rails 8 |
| M5 x 20 button + **wedge washer** | 6 | through the drive plates into the ends of the tie rails 4, through the anti-tip arms into the ends of the bumper's rail 2 |
| M5 x 14 button + wide washer | 4 | tray, through the floor, into the caster rails |
| M5 x 16 flat head | 2 | GPS plate into the top of the rear mast |
| M4 x 65 socket head + lock nut | 8 | the four long ones of each drive side: outer plate, spacers, brake plate, spacers, motor plate, drive plate |
| M4 x 20 **socket head** + **wedge washer NL4** | 6 | inner bearing block, three a side, from the motor's side: drive plate, motor plate, block, into the threads of the brake plate. Not longer: 0.5 mm further it touches the brake |
| M4 x 16 flat head + lock nut | 8 | outer bearing block to the outer plate |
| M4 x 14 button | 8 | hub to wheel |
| M4 x 12 flat head + nut | 2 | fuse block, from under the tray |
| M4 x 10 flat head | 14 | motor plate to the motor 8, whose threads are 10 mm deep; brake to its plate 6 |
| M3 x 16 button + lock nut | 8 | resistors to the drive plates |
| M2.5 x 5 | 8 | Pi and IMU on their stand-offs |
| M3 x 6 nylon standoffs + 8 screws | 4 | RoboClaw |
| M5 x 20 + washers 1 mm thick | 7 | printed feet to the rail: two washers on each LiDAR foot (and one under it), three on each curb block bolt |
| M5 x 35 + **wedge washer** | 2 | up through the top cross rail into the post |
| M5 x 45 | 4 | tube to the top side rails; headlights down through the tube, with two M5 lock nuts |
| M4 x 8 + washer | 2 | camera; its holes are 6.5 mm deep |
| M3 x 8 flat head | 4 | 3D LiDAR; its holes are 6 mm deep |
| **M2.5 x 8** + 0.5 mm washer | 4 | 2D LiDAR; goes in 3.5 mm, **4 is the limit** |
| M2 x 5 | 4 | curb sensors |

**No screw may stand more than 6.0 mm in a slot,** or it touches the bottom before it clamps. The lengths above give 4.4 to 5.9 (`checks.py`, screw_depth); the slot's real depth is test 2.

**How tight** (nothing here is tested by us):

| Joint | N.m | Where the number comes from |
| --- | --- | --- |
| M5 into slot nuts | up to 6.8; start at 5 and see if it slips | MISUMI's reference for HNTA5 nuts ([catalogue page](https://uk.misumi-ec.com/pdf/fa/2014/P2_0561-0562_F40_EN.pdf)). Buy class 10.9 screws |
| M5 into a tapped rail end or the tube, and all M5 x 8 | about 4 | less thread in soft aluminium: assumed |
| M5 on plastic (floor, tray, bucket) | snug, about 1.5 | assumed; plastic creeps, so check again after a week |
| M4 x 65 | about 3 | usual for M4 steel, class 8.8 |
| M4 x 20 into the brake plate | about 1.5, no threadlock: the wedge washers hold it | only 2.7 mm of thread in aluminium. By hand about 2.4 times what the brake's 2 N.m needs |
| M4 flat heads in the thin plates | about 2, with medium threadlock | assumed |
| M4 into the motor, M4 hub to wheel | about 2, with medium threadlock | assumed; goBILDA gives none |
| thin collar (M2 screw), hub clamp, brake's own set screws | firm by hand on the short end of the key | not published. The collar is the smallest screw that holds a wheel on: test 0 pulls on it |

Draw a paint line over every screw and look at the lines after the first kilometre.

Also: 7 metal sleeves 7 mm outside, 5.2 inside, 12 long, and 4 of 4.5 / 2.7 / 4 long. They carry the clamping force, so plastic does not creep and
let the screw go loose. Maker not chosen; they can be cut from tube.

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
12. Bolt the plate to the lower rail with five M5 x 14 (two behind the notch, three in front of it), then put in the two tie rails.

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
