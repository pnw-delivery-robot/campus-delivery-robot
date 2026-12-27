# Build review: can it be put together as written?

**Verdict.** The geometry mostly goes together, but not by following the instructions: the drive side cannot be assembled in the written order, the battery straps miss the battery, and the electronics lid is trapped under the bucket rails. The parts list is short of screws, drilling and tapping steps, and nearly all wiring. The drawn corner bracket is probably smaller than the real one, so check one before cutting the drive plates and floor. CAD only.

## Results

| Question | Number | Pass line | Result | Basis |
|---|---|---|---|---|
| Motor with its thin plate through the drive plate | plate 44 x 44, hole 36.6 | plate < hole | **fails** | CAD |
| Motor pulled inward to replace it | needs 79.5, has 109.8 | > 0 | ok, 30 mm | CAD sweep |
| Battery strap slots over the battery | slots x -229..-201 and 1..29; battery -160..0 | overlap | **fails, misses both ends** | CAD |
| Tray straight out sideways | hits bracket `br_up_0` by 18 mm | clear | **fails**; clear if first moved 18-30 mm forward | CAD sweep |
| Lid off with parts in place | must rise 55 mm; stops at 55.5 | about 10 mm spare (assumed) | **fails** (0.5) | CAD sweep |
| Battery out sideways | upright blocks 20 mm; clear if turned 90 deg | clear | ok, turned | CAD sweep |
| Wheel on/off; hub clamp key, wheel off | clear | clear | ok | CAD sweep |
| Key on every drawn screw when fitted | clear with a 25 mm key arm | clear | ok, except headlights (lamp sits over the screw). Flat heads not swept | CAD sweep |
| Screw past the rail face | M5x20 6.0; bucket 5.8; plate 5.65; caster 5.6; floor 4.4 | 5.5 (MISUMI's own M5x10 in a 4.5 bracket) | **0 to -0.5** | hand; slot depth not found |
| M4x70 stack | 61.5 grip, 8.5 left | 5 for a lock nut | ok | hand |
| Motor lead | 470 mm; path about 390-550 | > 100 spare (assumed) | **too short or tight** | maker; path estimated |
| DXF against CAD/README | 10 files, sizes and hole counts agree | same | ok | script |

## Findings, worst first

**1. Drive-side order is impossible (stops the build).** `make/README.md`, "One drive side", steps 1-2 screw the 44 mm plate on, then push it through a 36.6 mm hole. **Fix:** motor nose through the drive plate first; then the thin plate from outside with four M4x10; then spacers and blocks. The M4x10 heads are covered once the inner block is on, so tighten them before it.

**2. Nothing holds the battery (unsafe).** Both strap slot pairs lie beyond the battery's ends, the rear pair is also half under the tray, and a front strap would cross the IMU. **Fix:** in `hybrid_frame.floor()` move slot centres to about x = -120 and -60 (clear of the cross rails), y = +-57 to 62; add end stops.

**3. Lid traps the fuse, contactor and converters (unsafe: no quick fuse access).** The contactor is 55 mm tall, and `bucket_rail_0` sits 55.5 mm above the lid. **Fix:** lid 75 mm high, or a removable side; better, put the fuse and main disconnect outside it, reachable from the rear.

**4. Corner bracket is probably bigger than drawn (may stop the build).** A solid 20 x 20 x 18 wedge in die-cast aluminium weighs 9.7 g; MISUMI lists 15 g. Its drawing also carries an unlabelled 30. With legs of 25, 28 or 30 mm, 8 brackets clash: two with the drive plates, six with the floor cut-outs. **Fix:** get MISUMI's CAD or one bracket before cutting; then lengthen the drive plate's top notch (now ends x = -62) and the floor cut-outs.

**5. Wrong nut type is easy to order (stops the build).** The list says "as a set". MISUMI's -SET contains HNTT5-5 nuts, which go in from a rail's end; many slots are closed by then. **Fix:** order **-SEP** (HNTP5-5, fits afterwards), 42 + 2.

**6. Drilling and tapping not described (stops the build).**
- Both 450 top rails: tap the front end M5 (the tube's M5x45 screws go in 13 mm). Not in the saw list.
- Front top cross rail: two 5.5 mm holes straight through at y = +-10, for the M5x35.
- Square tube: **four** through holes, not two (y = +-190 front to back, y = +-150 vertical), plus two M5 taps.
- Two angle slices: two 5.5 mm holes each.
- E-stop box: four holes and their screws.

Tools missing: **8 mm wrench** (M5 lock nuts), 4.2 mm drill, countersink, saw, crimper, wire stripper.

**7. Hardware count.**

| Item | Now | Fix |
|---|---|---|
| Screws for the 2 front brackets | 0 | 4 x M5x10 (order as -SEP) |
| Slot nuts | 81 | tube ends need none (they are tapped): 79 + spares |
| Nuts to preload | 25 named in step 1 | add 10 for the floor and 4 for the tray, before step 4 |
| Wedge-lock washers | 40 bought, no place named, not in `parts.csv` | name the joints; about 1.8 mm thick (assumed), so M5x8 becomes M5x10 there |
| M5x20 (7) | 6.0 mm into the slot; a generic 2020 slot is 6.0 | one more 1 mm washer |
| Drive plate M5x12 (10) | 5.65, no washer | 1 mm washer |
| Bucket M5x10 | 5.8 with an assumed 3 mm floor | choose after the bucket |
| GPS ground plate, its screw | drawn, not listed | add |

**8. Wiring is not designed (stops the cart).** `parts.csv` has no wire, fuse, connector, cable, switch, diode or charge port. The order plan has lump sums for most.
- Motor: 470 mm lead, 3.5 mm bullets, 4-pin JST XH encoder. Add about 300 mm extensions for both.
- Camera: the USB-C port is about 16 mm right of centre, directly over a front bracket. 30 mm of plug is clear, 35 is not. Buy a right-angle USB 3 cable.
- E-stop: about 0.6 m from the button to the contactor; no ties or gland listed. The box takes M20/Pg 13.
- No place drawn for the GPS board, USB-Ethernet adapter, C1 USB board or kill relay.
- No strain relief at the 22 mm floor holes: add grommets and tie points.

**9. Tray (nuisance).** Correct step 8: remove four screws, move it 20 mm forward, lift over the floor screw heads, then out.

**10. Shaft has four bearings (breaks later).** Two blocks plus the motor's two, 8 mm apart (maker's CAD). By hand, 0.1 mm of offset at the motor puts about 430 N on its front bearing (7 mm round steel shaft, rigid bearings: assumed). One set of nuts clamps both blocks and motor, so they cannot be aligned separately. Real block holes are 4.0, not 4.3 as drawn. **Fix:** keep the turn-while-tightening step and test 10; best, let the thin plate float.

**11. Hub instruction is ambiguous (nuisance).** The shaft end is 1.5 mm inside the hub's *flange face* but 3.5 mm inside its raised boss. Measured from the boss, the tyre gap drops from 5 to 3 mm. Say "3.5 below the boss".

## What matches the maker

Motor face, screws and shaft; hub length, flange and M4 threads; wheel web (8 to 16 mm deep, 138 cavity); block 40 x 40 x 6. Caster plate and holes match; mounting height is 185.7 against 185 drawn. Swivel offset is **not published** on the page: the 40 mm is assumed.

## Charging, fuse, motor swap

- Charging: the battery has a separate barrel plug for charging and can probably be reached from the side; no fixed port or lead length is given. Cut the main disconnect first.
- Motor swap: wheel, hub, four long screws with both blocks, four M4x10, then motor inward. The frame stays together.

## Only a real test settles

Slot depth and nut fit (test 2, before ordering screws); one real bracket; water-jet taper in **1/4 in** plate (the coupon is only 1/8 in, but the 5.3 and 36.6 holes are in 1/4 in); bearing drag; cable reach.

## Not checked

HFS5 slot depth from MISUMI, bracket drawing, E-stop hole pattern, room for the Jetson's plugs (drawn as a box), HNTA5-5 thread length, headlights and bucket (not chosen). There are no dimensioned drawings, only DXF: taps and countersinks are nowhere on a cut file.

## Sources

- Bracket: https://mx.misumi-ec.com/en/pdf/fa/2019/2019_US_2692.pdf ; sets: https://my.misumi-ec.com/vona2/detail/110300437260/
- Caster: https://www.zoro.com/zoro-select-plate-caster-swivel-rubber-7-516h-406p71/i/G6593890/
- Generic 2020 slot: https://raw.githubusercontent.com/nophead/NopSCADlib/master/vitamins/extrusions.scad
- E-stop: https://www.mouser.com/datasheet/2/357/Harmony_XALK_XALK178-1780472.pdf
- Battery: https://www.bioennopower.com/products/12v-20ah-lfp-battery-pvc-blf-1220a
- goBILDA STEP files and pages, Luxonis datasheet fig. 2: copies already on this machine

Scripts: `build/`.
