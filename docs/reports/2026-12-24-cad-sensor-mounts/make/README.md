# Everything needed to make it

Draft files for the cart of 31 Dec 2026 (3,500 USD in all, `docs/parts-list.csv`). [`parts.csv`](parts.csv) is counted by the model. Nothing has been ordered, cut or measured. **Everything here is made at the university:** the two aluminium sheets on its waterjet, free (Jih, 30 Dec), the rest with a band saw, a drill press and hand tools. If the waterjet falls through, [the band saw makes the plates too](#plates-band-saw-and-drill-press-the-fallback). Nothing goes to a cutting service.

## Plates: on the waterjet

Files, true size, in **millimetres**:

| Sheet | Give the operator | Which plate is which | All its cuts together measure |
| --- | --- | --- | --- |
| 1/8 x 12 x 24 in 6061-T6 | [`waterjet_1_8_sheet.dxf`](waterjet_1_8_sheet.dxf) | [picture](waterjet_1_8_sheet.svg) | 271.0 x 564.7 mm |
| 1/4 x 12 x 24 in 6061-T6 | [`waterjet_1_4_sheet.dxf`](waterjet_1_4_sheet.dxf) | [picture](waterjet_1_4_sheet.svg) | 273.0 x 535.5 mm |

An operator who prefers to lay the plates out: each one alone is in [`waterjet_single_plates/`](waterjet_single_plates). Two of each, one of `l2_plate`, `gps_plate` and `estop_plate`.

**Two days on the machine, not one.** Test 0 bends the shaft of one finished drive side, and the second side must not exist yet if it fails.

| Day | Cut | Before it |
| --- | --- | --- |
| 1 | only the red pieces, layer CUT_FIRST: a test piece, a spare brake plate, and one drive side (drive, motor, brake and outer plate) | tests 0a (both brakes, on a scrap plate), 2 (rail), 2b (corner bracket) and 9 (printed motor plate) passed; one motor's shaft and one bearing block measured |
| 2 | everything else | test 0 (the motor's shaft) passed with the drive side of day 1 |

**Tell the operator:**

1. The files are in **mm**. Some programs read them as inches: check the size in the table above.
2. The lines are the plates' own edges. The program must move the jet outwards by half its width; that is not in the files. Between two plates there are 3 mm, about four widths of a usual jet (0.76 mm). **No start hole in those strips:** start where there is waste.
3. Clamps have 15 mm all round. That is little (another university's shop asks for 19): if it is not enough, the sheet has to be screwed or weighted down.
4. Round cut-outs first, outlines last. **No tabs are drawn.** A loose disc of 36.5 mm can tip up into the nozzle: tab it, or stop and take it out. File the tab's stub away afterwards, or the motor does not pass.
5. The smallest hole is 2.5 mm, in the 1/8 in sheet.
6. Slow, fine cutting for the 1/4 in sheet. A jet leaves the edge a little slanted.
7. The sheet comes back for a second day: which corner is zero? Up to 1 mm beside it does no harm, the strips allow that.

**Bring:** both sheets, the files on a USB stick, [`plates.html`](plates.html) printed, a marker, a caliper, safety glasses; day 1 also the real motor, a brake, a bearing block and a bracket; day 2 the 3D LiDAR, the antenna and the stop button's box, if they are there.

**On day 1, the test piece and the spare brake plate before the drive side.** Test piece: 110 x 50 mm, holes as in the picture, measured on both faces; the motor's 36.0 mm gearbox must slip through the 36.5 mm hole. Brake plate: lay the block and then the brake on it. **In every hole of theirs you must see a whole small hole with an even ring round it.** An uneven ring means the bought part is not as drawn: stop, that plate must change first. More than 0.2 mm off in size: let the operator set the jet's width anew. There is no money for a second sheet.

**Before a plate leaves the table:** its name and LEFT or RIGHT on it ([plates.html](plates.html) says which face). At home rinse and dry them and brush every hole: **the jet's sand ruins bearings and brakes.**

**By hand afterwards.** A jet cuts no threads and no countersinks, and it knows our drawing, not the real brake. So these holes are cut small:

<!-- cad:waterjet -->
| Plate | Holes, each plate | The jet cuts | Finished size | Finish with |
| --- | --- | --- | --- | --- |
| brake plate | 6 | 2.5 mm | 3.3 mm | mark through the real block (4.0 mm) and the real brake (4.2 mm), then drill 3.3 mm and tap M4 |
| outer plate | 4 | 3.8 mm | 4.5 mm | the four inner ones: mark through the real block (4.0 mm), take it off, drill 4.5 mm, countersink |
<!-- /cad:waterjet -->

- **Marking:** lay the real part on so that all its rings are even, block first, brake after it, and clamp it. Turn a drill of **the part's own hole size** by hand until it has just broken the small hole's edge, about 0.3 mm deep. Deeper spoils the thread. **Never a larger drill through a block or a brake:** it would ream them out. Take the part off, then drill to size. Clamp every plate you drill: a drill that catches spins it like a blade.
- **Hole saw, later:** the 36.5 mm hole in the stop button's shelf and in the GPS plate only saves weight. It is not in the files: cut it once the box and the antenna have marked their screws, clear of them.
- **Every other hole in the 1/4 in plates:** run a drill of its own size through once (3.4, 4.5, 5.3, 6.4, 8.2 mm). The jet leaves them a little narrower on one face.
- **Countersinks:** as in the table of the next section.
- **Brake resistors:** each has four small holes in the plate, use the two that meet its ears.
- **Not needed any more:** the notch's corner holes, sawing on the dashed line, and drilling the plates as a stack. The bearings line up when a drive side is put together, by turning the shaft while the screws are tightened ([one drive side](#one-drive-side)).
- Practise the M4 threads on the spare brake plate.

**Not known yet:** which machine it is, who runs it, on which days, and how long its queue is in January. The university's page names an OMAX GlobalMAX 1530; its maker states 0.08 mm of positional error and a table of 3.1 x 1.65 m. The plastic floor and tray never go on it: water fills their channels.

## Plates: band saw and drill press (the fallback)

Two sheets of aluminium give every metal plate. **Print [`plates.html`](plates.html) at 100 %** (open it in a browser, letter paper, margins as they are, scale 100): one page for each metal plate, with its centre crosses, hole sizes and LEFT or RIGHT; the floor and the tray come as pages to join at their blue lines. Check the 100 mm bar on every page with a ruler. How the pieces lie on the sheets: [1/8 in](layout_1_8_sheet.svg), [1/4 in](layout_1_4_sheet.svg). Then, glue them on, centre-punch every cross, drill, then saw. A flat plate has no left or right until it is countersunk: turn it over as the table says.

- **Order:** punch, drill all small holes, then the large ones, saw last, file the edges smooth. **Not so the six plates with a dashed line round them** (motor, brake, outer): saw those on the dashed line first, then drill them as a stack, see below. Clamp every piece: a drill that catches spins it like a blade.
- **Inside corners** of a notch: drill 8 mm there first (they are drawn with that radius), then saw to the hole. Outside corners: file them blunt, no exact shape needed.
- **What it must hold:** holes within 0.2 mm of their place, edges within 0.5 mm: the holes are 0.3 to 0.5 mm larger than the screws, so 0.15 to 0.25 to each side. **Where a plate meets a BOUGHT part there is less room: use the real part as the drill guide,** see the stack below. **One thing more needs care, the two bearings of a drive side in one line,** so those plates are drilled as a stack, see below.

| File | Cut | Sheet | Special |
| --- | --- | --- | --- |
| `cut_drive_plate.dxf` | 2, one turned over | 1/4 in | All four small holes of each brake resistor may be drilled; use the two that meet the real part's ears. 36.5 mm hole: 1-7/16 in hole saw, slow, with oil (or 1-3/8 in and a half-round file). The motor's 36.0 mm gearbox must slip through; it does not guide it |
| `cut_motor_plate.dxf` | 2 | 1/8 in | stack. Countersink the four holes nearest the middle, on the wheel's side |
| `cut_brake_plate.dxf` | 2 | 1/8 in | stack. **Tap the six 3.3 mm holes M4,** straight, right through |
| `cut_outer_plate.dxf` | 2 | 1/8 in | stack. 1 in hole saw for the large hole, then two saw cuts for the slot below it. Countersink the four inner holes, on the motor's side |
| `cut_antitip_arm.dxf` | 2, one turned over | 1/4 in | the 8.2 mm hole is for the wheel's M8 screw. The 36.5 mm hole near the front only saves weight: one, where it is drawn; nearer the wheel the arm would be twice as weak |
| `cut_antitip_web.dxf` | 2, one turned over | 1/8 in | one 36.5 mm hole, only to save weight |
| `cut_l2_cheek.dxf` | 2, one turned over | 1/8 in | clamp the two together and drill both at once: they set the 3D LiDAR's tilt. One 36.5 mm hole in each, only to save weight |
| `cut_l2_plate.dxf` | 1 | 1/8 in | countersink the four small holes for M3, on the back. Screw the LiDAR on before the plate goes on its rails. The 36.5 mm hole in its middle only saves weight |
| `cut_estop_plate.dxf` | 1 | 1/8 in | **countersink its one hole for M6, on top;** the page says which face and which end goes to the rear. Hold the button's box on it, mark its holes, drill them, and take screws that fit. Its 36.5 mm hole only saves weight: drill it after the box's own holes, clear of them |
| `cut_gps_plate.dxf` | 1 | 1/8 in | countersink its one hole, 20 mm from an edge, for M6, on top. The four 25 mm holes and the 36.5 mm one only save weight; **drill the 36.5 mm one last, with the antenna in hand,** its screws may need that metal. The antenna's magnet does not hold on aluminium. Its size and holes are published nowhere: mark them with the antenna in hand |
| `flat_electronics_cover.dxf` (the lid), `flat_cover_*.dxf` | 1 each | same | the lid and five splash covers, unfolded: cut the solid lines, fold on the dashed ones (run a blunt edge along the fold first), tape the corners. **The lid last,** with the tray |
| `cut_floor.dxf` | 1 | 4 mm corrugated polypropylene | print at 100 %, cut with a knife, flutes along the cart. The holes: a sharp drill turned by hand, or a hollow punch. **The orange holes, for the small boards, come last,** when the boards lie on it |
| `cut_tray.dxf` | 1 | same | flutes across the cart. **Last, when the real circuit boards lie on the print.** Check their holes and the RoboClaw's on the real parts first. The fuse block's are not drawn: lay the block down, mark, drill |

**Left and right.** The layouts say LEFT or RIGHT on every plate with a side to countersink or tap. Webs, cheeks and arms are the same until you mount them. Lay each pair on the table as a mirror image before you countersink: two left plates is the easiest mistake here.

**Can every plate be made this way? Yes.** The hardest are the two brake plates (six M4 threads each in 3.2 mm of metal: about four turns each, a crooked tap spoils the plate, so practise on the scrap) and the two large holes in the drive plates.

**The stack, once for each side.** It puts the two bearings in line better than three separate plates would be:

1. Saw the motor plate, brake plate and outer plate on their dashed lines, 2 mm too large all round. Clamp them on the drive plate, layout on top.
2. Drill the four corner holes (56 x 40) through all four at 3.3 mm. Put two M3 screws through two opposite holes: they hold the stack from now on.
   *Easier:* drill the drive plate's four corner holes first, at 3.3 mm, from its own print. It is the thickest plate, so its holes guide the drill through the other three. Two M3 x 25 screws hold the stack.
3. Drill the inner square (32 x 32) at 3.3 mm: the three holes that all plates share go through everything. The fourth is in the outer plate alone: drill it later, from that plate's own print.
4. Mark the stack's front edge with a paint line, take it apart, open each plate's holes to the sizes in its own file, and saw to size.

**Bearing blocks and brake: the real part is the guide.** Their holes leave 0 to 0.1 mm to each side, less than a drill press holds. Before you open the holes to size: put the motor's shaft (or an 8 mm rod) through the plate and the real bearing block, clamp the block on, square to the plate, and spot its holes through it with a 4.0 mm drill; then 3.3 mm and tap in the brake plate, 4.5 mm in the others. The same with the real brake and a 4.2 mm drill for its three threads, and with the outer block on the outer plate before you countersink it.

Countersink = widen the hole's mouth into a cone, so a flat screw head sits level. Use a 90 degree bit and stop when the head is just level: these plates are only 3.2 mm thick.

**Sheets to buy,** laid out by the computer with 3 mm between the pieces and to the sheet's edge, 7 mm between the six stacked plates (`cad run src/sheets.py`; the check fails when a piece no longer fits):

<!-- cad:sheets -->
| Material | Sheet to buy | Count | Pieces on it | Area used |
| --- | --- | --- | --- | --- |
| 1/8 in 6061-T6 | 1/8 x 12 x 24 in | 1 | 13 | 60 % |
| 1/4 in 6061-T6 | 1/4 x 12 x 24 in | 1 | 4 | 60 % |
| 4 mm corrugated polypropylene, cut with a knife from the outline printed 1:1 | 4 mm corrugated, 36 x 24 in | 2 | 9 | 63 % |
<!-- /cad:sheets -->

**Do not cut `cut_drive_plate` or `cut_floor` before you have measured one real corner bracket** (test 2b), **nor any drive, motor, brake or outer plate before you have measured one real brake** (test 0a).

## 3D print (STL, ASA)

| File | Print | About |
| --- | --- | --- |
| `print_c1_stool.stl` | 1, top face down as in the file; needs support under the foot | 74 g |
| `print_switch_panel.stl` | 1, flat. **Not before both real buttons and the main switch have been measured:** change the holes in the drawing first if they differ | 35 g |
| `print_brake_cover.stl` | 2. Goes round the brake against splashes; the long opening faces down. **A brake coil makes 11.5 W of heat inside it: test 0a says if ASA stands that** | 10 g each |
| `print_tof_block.stl` | 3: two for the cart, one to break in test 3; as it stands, hollow and open below, little support | 30 g each |
| `print_near_holder.stl` | 1 file, both holders on it, flat side down as in the file, no support | 8 g each |

Weights are for solid plastic. Use at least 5 walls and 50 % infill, or solid: the strength check assumed solid. A printer bed of 180 x 180 mm is enough for all of them.

## Saw

<!-- cad:saw -->
| Rail 20 x 20, sawn from ten 1 m bars | Length, mm | Count |
| --- | --- | --- |
| rear mast, **top end tapped M6** | 640 | 1 |
| lower side, **front end tapped M6** | 600 | 2 |
| front post, two side by side | 568 | 2 |
| top side | 450 | 2 |
| between the anti-tip arms, carries the bumper, **both ends tapped M6** | 400 | 1 |
| cross (4 low, 2 top) | 360 | 6 |
| between the drive plates, **both ends tapped M6** | 347.3 | 2 |
| beside the casters | 290 | 2 |
| upright | 160 | 4 |
| behind the 3D LiDAR | 140 | 2 |
| under the stop button, beside the rear mast, **one end tapped M6** | 80 | 1 |
| battery stops, offcuts will do | 36 | 4 |
| under the anti-tip arms' lugs, **one end tapped M6** | 20 | 2 |
<!-- /cad:saw -->

One pack of ten 1 m bars gives all of it. **Lay it out like this,** or it does not fit (3 mm lost at each cut). Bar 10 is the spare, one long piece can go wrong: saw the 568, 600 and 640 pieces first:

<!-- cad:bars -->
| Bar of 1,000 mm | Saw these | Left over, mm |
| --- | --- | --- |
| 1 | 640 + 347.3 | 7 |
| 2 | 600 + 360 | 34 |
| 3 | 600 + 360 | 34 |
| 4 | 568 + 400 + 20 | 3 |
| 5 | 568 + 360 + 36 + 20 | 4 |
| 6 | 450 + 450 + 80 | 11 |
| 7 | 360 + 360 + 160 + 36 | 72 |
| 8 | 360 + 347.3 + 160 | 124 |
| 9 | 290 + 290 + 160 + 160 + 36 + 36 | 10 |
| 10 | 140 + 140 | 714 |
<!-- /cad:bars -->

Band saw with a fine blade, the bar square against a stop, then file the end. The rails that must be equal (the two 600, the six 360, the two 347.3, the four 160): file them against each other. **6063-T5 is softer than the rail the first drawings had:** never more than 4 N.m on a slot screw.

Also to saw:

- one strip 96 x 18 mm from what is left of the 3/4 x 1/16 in angle, two 5.5 mm holes 76 mm apart, 9 mm from its long edges: it lies under the 2D LiDAR's stool;
- 168 mm of 1-1/4 x 1-1/4 x 1/8 in angle: two 84 mm pieces, four 5.5 mm holes each, for the anti-tip arms. All 18 mm from the outer corner; from the piece's lower end, one leg (to the web) at 28 and 72 mm, the other (to the arm) at 12 and 52 mm. The second piece is the mirror image;
- **the bucket's two angles**: 3/4 x 3/4 x 1/16 in, 398 mm long each. On each, cut the upright leg away for 19.5 mm at both ends, so the flat leg lies on the rails and the upright one hangs between them;
- **the two anti-tip wheels**: two discs 22 mm wide from the 2 in acetal rod. Find the middle with a centre square, drill 8 mm **on the drill press, the disc flat on its table**; a crooked hole makes the wheel wobble;
- **two rings from the corrugated sheet's offcuts,** 136 mm across, 60 mm hole: they close the drive wheels' openings from inside;
- sleeves from the thin tube, see the end of the screw list.

## Drill and tap

Tap = cut a thread. For M6 in a rail's end: the bore is 5 mm as sold and M6 wants exactly that, so no drill; oil, one turn in, half a turn back, at least 15 mm deep. **Do all of this before step 1 of the build guide,** and brush the chips out: no chips near the electronics.

| Part | What |
| --- | --- |
| 2 lower side rails (600) | tap one end M6: that end is the front. A screw through each anti-tip web goes in here |
| 2 offcuts of 20 mm | tap one end M6, right through. They sit under the anti-tip arms' rear lugs |
| 2 rails between the drive plates (347.3) | tap both ends M6 |
| rail between the anti-tip arms (400) | tap both ends M6 |
| rear mast (640) | tap its bore at the top end M6. **Two 5.5 mm holes straight through,** front to back, 10 and 190 mm from its lower end |
| offcut under the stop button (80) | tap one end M6. Two 5.5 mm holes straight through, 18 and 67 mm from that end |
| the 2 front post rails (568) | two 5.5 mm holes straight through, front to back, 10 and 190 mm from the lower end. Clamp both rails side by side and drill them together |
| 2 anti-tip angle pieces, the bucket's two angles | 5.5 mm holes; in the bucket's angles four each in the flat leg, 190 and 100 mm left and right of the middle |
| 2 brake plates | six M4 taps each |
| 3D LiDAR plate, GPS plate, stop button's shelf, motor and outer plates | countersink as in the table above |
| the mast's top end and the 80 mm offcut's tapped end | break the edge of the bore 1 mm deep with the countersink: a flat head sunk a little too deep would sit on the rail and leave the plate loose |
| box | four 5.5 mm holes in its floor, over the inner holes of the two angles; four in its side walls, 9 mm behind the foam block, 60 and 160 mm above the box's floor |

**Tools, lent by the lab:** band saw, drill press, vice and clamps; drills 1.6, 2.4, 2.8, 3.3, 3.4, 4.0, 4.2, 4.5, 5.0, 5.3, 5.5, 6.4, 7, 8 and 8.2 mm, hole saws 1 and 1-7/16 in, a step drill to 22 mm, 90 degree countersink; taps M4 and M6; files, a needle file for the brake's hub; caliper, square, centre punch; hex keys 1.5 (a **long** one, for the thin collar), 2, 2.5, 3 and 4 mm; 5.5, 7 and 8 mm wrenches, **two 13 mm wrenches** (the anti-tip wheels' M8);
torque wrench for 1.5 to 5 N.m, crimpers, soldering iron, a sharp knife and a steel rule, safety glasses.

## Buy

**[`docs/parts-list.csv`](../../../parts-list.csv) is the shopping list: every line has a price and says where the price comes from** (where no shop is named yet, it says so: look it up before ordering). `python tools/budget_check.py` adds it up, fails above 3,500 USD, and fails when the drawing needs something no line buys. Do not buy from older tables in the reports.

**Screws** (steel, hex socket). Do not swap lengths: a long screw destroys a LiDAR, and in a slot it presses on the bottom and holds nothing.

<!-- cad:screws -->
| Screw | With each | Count | Where |
| --- | --- | --- | --- |
| M2 x 5, cuts its own thread in the print | - | 4 | curb sensors to their blocks 4 |
| M2.5 x 8 | washer M2.5, 0.5 mm thick | 4 | 2D LiDAR to its stool 4 |
| M2.5 x 8 | - | 4 | near sensors to their holders 4 |
| M3 x 16 button | M3 lock nut | 8 | brake resistors to the drive plates 8 |
| M3 x 8 flat head | - | 4 | 3D LiDAR to its plate 4 |
| M4 x 65 socket head | M4 lock nut | 8 | the four long screws of each drive side 8 |
| M4 x 16 flat head | M4 lock nut | 8 | outer bearing block to the outer plate 8 |
| M4 x 10 flat head | - | 8 | motor plate to the motor 8 |
| M4 x 16 button | - | 8 | hub to wheel 8 |
| M4 x 20 socket head | wedge-lock washer M4, a pair | 6 | inner bearing block, from the motor's side 6 |
| M4 x 8 socket head, comes with the brake | - | 6 | brake to its plate 6 |
| M5 x 10 button | wide washer M5, 15 mm across | 21 | near sensors' holders under the rear top cross rail 2, switch panel 3, battery stops, up through the floor 8, floor to the rails 8 |
| M5 x 8 button | - | 20 | webs into the front cross rail 8, 3D LiDAR's plate to its two rail pieces 4, 3D LiDAR's two side plates 8 |
| M5 x 12 button | wedge-lock washer M5, a pair | 18 | anti-tip arms to the lower side rails 8, drive plates to the lower side rails 10 |
| M5 x 16 button, class 8.8 or better | M5 lock nut | 8 | anti-tip arm to its angle piece 4, angle piece to the web 4 |
| M5 x 25 button | wide washer M5, 15 mm across | 8 | front post, straight through each rail into the two cross rails behind it 4, rear mast, straight through into the two rear cross rails 2, stop button's rail piece to the mast 2 |
| M5 x 10 button | steel washer M5, 20 mm across, 1.3 mm thick | 8 | casters, up into the rails 8 |
| M5 x 20 | washer M5, 1 mm thick, 10 mm across | 6 | 2D LiDAR's printed stool to the rails 2, curb-sensor blocks to the front cross rail 4 |
| M5 x 12 button | M5 lock nut + wide washer M5, 15 mm across | 4 | stops behind the foam block, through the box's side walls 4 |
| M5 x 8 button | large washer M5, 20 mm across, 1.3 mm thick | 4 | the bucket's two angles to the top side rails 4 |
| M5 x 16 button, class 8.8 or better | M5 lock nut + wide washer M5, 15 mm across | 4 | bucket's floor to its two angles 4 |
| M5 x 14 button | wide washer M5, 15 mm across | 4 | electronics tray, through its tabs and the floor into the lower side rails 4 |
| M6 x 16 button, class 8.8 or better | - | 6 | anti-tip arm's lug into its block 2, web into the lower side rail's tapped end 2, anti-tip arms into the ends of the bumper's rail 2 |
| M6 x 20 button, class 8.8 or better | - | 4 | drive plates into the ends of the two tie rails 4 |
| M6 x 16 flat head | - | 2 | GPS plate into the mast's top end 1, stop button's shelf into its rail piece 1 |
| M5 x 8, 10 and 12 steel screws with split washers, for relay K1's two contacts | not drawn | 6 | K1 comes without them. Its threads are 5.6 mm deep: pick the length with the real rings stacked, 3 to 4 N.m |
| M3 x 16 screw, plain nylon spacer 6 mm and nut, set | not drawn | 12 | RoboClaw 4 through the tray's sleeves, control board 4 from under the tray, radio board 4 from under the floor |
| M3 x 20 screw, plain nylon spacer 10 mm and nut, set | not drawn | 4 | brake board, from under the tray |
| M3 x 25 screw and nut | not drawn | 2 | hold the four plates of a drive side together while they are drilled |
| M2 x 12 screw, 4 mm spacer and nut, set | not drawn | 4 | the Pi's converter 2, the Jetson's converter 2, through the floor |
| M4 x 12 flat head and nut, from under the tray | not drawn | 2 | fuse block; mark its holes with the block in hand |
| M4 x 10, from below into the antenna | not drawn | 2 | GPS antenna to its plate, chosen with the antenna in hand |
| M4 screws, nuts and washers for the E-stop's box, chosen with the box in hand | not drawn | 4 | E-stop box to its plate |
| M4 x 35 screw and nut | not drawn | 4 | fan and its finger guard to the lid |
| M5 x 12 button, spare: for a caster with 1 or 2 mm of shims | not drawn | 8 | any |
| M5 x 14 button, spare: for a caster with 3 mm of shims | not drawn | 4 | any |
<!-- /cad:screws -->

18 wedge-lock washers M5 used, all drawn: one pack of 20, two spare. They sit where a loose screw would let the cart drive on: drive plates and anti-tip arms. 99 slot nuts, spares included; the 14 spare brackets bring 28 of them. 16 thin M5 washers.
Everywhere else in metal: one drop of medium threadlock and a paint line. **Never on plastic:** it makes polycarbonate and ABS crack.
Sleeves, from one length of 7 / 5.2 mm tube: 12 long for the printed parts, 8 long through tray and floor, 4 long in the floor. File them to length against each other.

Counted from the model: a screw that is in this table and "not drawn" has no solid in the drawing, so nothing checks that it fits. "With each" is what goes on every screw of that row.

**No screw may stand more than 5.5 mm in a slot, or less than 3.5,** or it touches the bottom before it clamps, or holds by too few threads. The slot is taken as 6 mm deep; **the maker of this rail publishes nothing, so measure it first** (test 2). The lengths above give 3.8 to 5.3 (`checks.py`, screw_depth, which fails outside these limits).

**How tight** (nothing here is tested by us):

| Joint | N.m | Where the number comes from |
| --- | --- | --- |
| M5 into slot nuts | 4, not more | the rail is 6063-T5 of an unnamed maker, softer than the MISUMI one whose reference is 6.8: assumed |
| M5 x 25 through the front post and the mast | 4 | the same; the rail in between is hollow, so a wide washer goes under each head |
| M6 into a tapped rail end | about 5, with medium threadlock | 15 mm of thread in soft aluminium: assumed |
| M5 on plastic (floor, tray, box) | snug, about 1.5 | assumed; plastic creeps, so check again after a week |
| M3 flat heads into the 3D LiDAR, M2.5 into the 2D LiDAR, M2 | about 0.6, 0.4 and 0.2: two fingers on the key | assumed; the makers give none |
| M4 x 65 | about 3 | usual for M4 steel, class 8.8 |
| M4 x 20 into the brake plate | about 1.5, no threadlock: the wedge washers hold it | only 2.7 mm of thread in aluminium. By hand about 2.4 times what the brake's 2 N.m needs |
| the brake's own M4 x 8 into the brake plate | about 1.5, with medium threadlock | the same thread |
| M4 flat heads in the thin plates | about 2, with medium threadlock | assumed |
| M4 into the motor, M4 hub to wheel | about 2, with medium threadlock | assumed; goBILDA gives none |
| thin collar (M2 screw), hub clamp, brake's own set screws | firm by hand on the short end of the key | not published. The collar is the smallest screw that holds a wheel on: test 0 pulls on it |

Draw a paint line over every screw and look at the lines after the first kilometre, then every week.

## One drive side

[Picture, cut in half](../drive_side.png). **Do not change the order.** No nut sits behind the brake: every screw can be tightened from outside. Have the brake on a 24 V bench supply (0.5 A) whenever the shaft has to turn.
All of this is worked out on paper. If a real part disagrees, stop and write it down.

**First, the brake's hub.** The maker's drawing shows a D-shaped hole: 8 mm round, with a flat 3.1 to 3.3 mm from the middle. The motor's shaft, goBILDA's REX, is 7 mm across its six flats, so its flat stands 3.5 mm from the middle: **as sold it does not go on.** File the flat inside the hub 0.4 mm deeper, to about 3.55 mm from the middle, little by little, trying the shaft. **Do not drill the hole round:** the flat is what carries the brake's force. Leave the shaft alone.
Its two set screws (M3 x 3) are 60 degrees apart, so both land on flats.

**On the desk, two small packets:**

- **Brake packet.** The brake without its hub, its thin 3 mm plate flat on the wheel's side of the brake plate. Its own three M4 x 8 go in from the coil's side, through the three 4.2 mm holes, into the plate's threads. They are 0.8 mm longer than the plate is thick: **file the one at the lower rear 1 mm shorter,** or it presses on the bearing block. Threadlock.
- **Outer packet.** Screw a bearing block to the outer plate with four M4 x 16 flat heads, nuts on the block. Its small raised ring faces the plate.

**Then:**

1. Push the motor's nose through the drive plate from the inside, the side the motor stays on.
2. From the outside, screw the motor plate to the motor with four M4 x 10 flat heads and threadlock. Tighten now: the bearing block covers them later. The heads must be level or lower.
3. Slide on the inner bearing block and, at the four outer corners, the 6 mm spacers.
4. **Slide the brake's hub on and tighten its two set screws now,** threadlock, each on a flat: under the brake nobody reaches them any more. Its inner end stands 3.2 mm off the bearing block: hold a scrap of the 1/8 in sheet between them.
5. Slide the brake packet over the hub. From the **motor's side**, three M4 x 20 socket heads, each with an NL4 wedge washer, go through the drive plate, motor plate and block into the threads of the brake plate. Loose for now. The block's fourth hole, low at the rear, stays empty: a brake screw is in its way.
6. **Brake on, shaft turning:** turn the shaft while tightening these three screws, a little on each in turn. The bearings, not the screws, must decide where the motor sits.
7. Printed cover over the brake, long opening down, wire out at the bottom.
8. Slide on the thin collar, loose, then the 0.5 mm shim. Put the 36 mm spacers at the corners, then the outer packet.
9. Four M4 x 65 from the wheel's side, lock nuts on the motor's side of the drive plate. Tighten a little at a time, again turning the shaft.
10. Through the opening at the bottom, with the long 1.5 mm key: push the collar outwards against the shim and the outer bearing, so it only just touches, and tighten it. **It stops the wheel from walking out.**
11. The 3.5 mm ring and the wheel hub come in step 3 of [`build.md`](../build.md). **They stop the wheel from walking in.**
12. Bolt the plate to the lower rail with five M5 x 12 and wedge washers (two behind the notch, three in front of it), then put in the two tie rails.

**If the hub slips on the shaft in test 0a:** stop, that drive side must be drawn again. By hand, set screws alone hold about 1.1 N.m; the filed flat has to carry the rest.
**Never drill a cross hole or a pin hole in the shaft.** It is also the axle, and it is already the weakest part here (test 0).

Taking a motor out later: wheel, hub, ring, four long screws, outer packet, collar, cover, the three M4 x 20, brake packet, the brake hub's set screws, block, four M4 x 10, then the motor comes out inwards.

## Battery out

Bucket on, electronics lid on. Pull its plug apart, open both straps, lift it 66 mm straight up between the box's two angles, back 46 mm, then out to the left over the Jetson's cover. The computer moves it along this way and it touches nothing (`cad run src/checks.py`, taking_apart). The lid comes off the same side, its two straps open and the fan's two wires unplugged: up 72 mm, forward 30, out to the left. The tray: up 32 mm, out to the left.

## What can be moved, so that a wrong guess does not cost a new part

The first five lines are tried out by the computer (`cad run src/checks.py`, adjusts): moved that far, nothing touches.

| We do not know yet | What moves | How far |
| --- | --- | --- |
| the battery's real size, or a 20 Ah one later | the two rear battery stops, in long holes | 23 mm back |
| the 3D LiDAR's height | its side plates slide up and down the post on slot nuts | 30 mm down, 10 up |
| the E-stop's height | its rail offcut slides on the mast | 40 mm down, 60 up |
| the curb sensors' width | their printed blocks slide along the front cross rail | 10 mm inwards |
| the box, if another one is bought | its two angles slide along the top side rails | 15 mm forward, 3 back (the stop button is behind it) |
| the brake's real length | a bolt-on brake plate; 38 mm spacers instead of 36 | up to 32.7 mm as drawn, about 34.7 with the longer spacers |
| the corner bracket's legs | nothing: the notches leave room for legs of 20 to 30 mm | measure before cutting |
| the slot nuts and the slot's depth | screw lengths, one size up or down | 2 mm |
| the 2D LiDAR's height | a second strip under its printed stool, and its two top washers left out | 2 mm |
| the anti-tip wheels' height over the ground | the arm's holes are fixed on purpose: a wheel that can slip up catches nothing. Change it with washers at the axle or a new arm | 0 |
| the electronics on the floor and tray | tape and straps, no holes in the plates; the circuit boards' holes are punched last | anywhere in the tray |

## All files at once

`cd cad && cad run src/make_files.py` writes `whole_cart.step` for Onshape, every DXF and STL, both cut layouts, and `parts.csv` counted from the model, into `cad/make/`. The STEP stays out of git.
To change something first: [`cad/CHANGE-IT.md`](../../../../cad/CHANGE-IT.md). To build it: [`build.md`](../build.md).
