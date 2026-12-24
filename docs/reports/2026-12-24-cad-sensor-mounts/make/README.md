# Everything needed to make it

Draft files. **Cut the coupon first** (test 1 in [`../tests.md`](../tests.md)) and check its holes before cutting the rest. Prices were read on 2026-12-24
where a price is given; "not read" means check it on the page. Nothing has been ordered.

## Water jet (DXF, millimetres, true size, no allowance for the width of the jet)

| File | Cut | Material | Size |
| --- | --- | --- | --- |
| `cut_coupon.dxf` | 1 | 1/8 in 6061-T6 | 110 x 40 |
| `cut_l2_cheek.dxf` | 2 (turn one over) | same sheet | 68 x 141 |
| `cut_l2_plate.dxf` | 1, then countersink the four small holes by hand for M3 flat heads, on the back. Screw the LiDAR on before the plate goes on its rail | same sheet | 62 x 110 |
| `cut_camera_plate.dxf` | 1 | same sheet | 92 x 64 |
| `cut_foot_tee.dxf` | 1 | same sheet | 116 x 100 |
| `cut_floor.dxf` | 1 | 1/4 in HDPE | 572 x 400 |

All the aluminium fits on one 12 x 12 in sheet. File every edge smooth.

## 3D print (STL, ASA)

| File | Print | About |
| --- | --- | --- |
| `print_c1_stool.stl` | 1, top face down as in the file; needs support under the feet | 74 g |
| `print_tof_block.stl` | 2, one spare; as it stands, little support | 43 g each |

Weights are for solid plastic. Use at least 5 walls and 50 % infill, or solid: the strength check assumed solid.

## Saw

| Rail, MISUMI HFS5-2020 | Length, mm | Count |
| --- | --- | --- |
| lower side | 600 | 2 |
| top side | 450 | 2 |
| cross (4 low, 2 top) | 360 | 6 |
| upright | 160 | 4 |
| under the 2D LiDAR | 130 | 1 |
| | | |
| **Rail, MISUMI HFS5-2040 (20 x 40)** | | |
| sensor post, both bores at one end tapped M5 | 368 | 1 |
| behind the 3D LiDAR | 140 | 1 |

5.0 m of 20 x 20 and 0.5 m of 20 x 40. MISUMI cuts to length. Also: the square tube at 400 mm, and two 20 mm slices of 1-1/4 in angle.

## Buy

| Part | Maker and number | Need | Price read |
| --- | --- | --- | --- |
| Rail | [MISUMI HFS5-2020](https://us.misumi-ec.com/vona2/detail/110302683830/) | cut list above | not read |
| Rail for the post | [MISUMI HFS5-2040](https://vn.misumi-ec.com/vona2/detail/110302684350) | cut list above | not read |
| Corner bracket, with its 2 screws and nuts | MISUMI [HBLFSN5](https://my.misumi-ec.com/vona2/detail/110302062320/) as a set | 30 | not read |
| Corner bracket, tab on one side only (front of the post) | MISUMI [HBLFSNK5](https://vn.misumi-ec.com/vona2/detail/110302245360) | 2 | not read; maker gives no load on that page |
| Slot nut M5 | MISUMI [HNTA5-5](https://uk.misumi-ec.com/pdf/fa/2014/P2_0561-0562_F40_EN.pdf) | 51 + spares | not read |
| Aluminium sheet, 1/8 x 12 x 12 in, 6061-T6 | [Online Metals 1246](https://www.onlinemetals.com/en/buy/aluminum/0-125-aluminum-sheet-6061-t6/pid/1246) | 1 | $32.50 |
| Square tube, 1-1/4 x 1/8 in, 24 in, 6063-T52 | [Online Metals 1194](https://www.onlinemetals.com/en/buy/aluminum/1-25-x-0-125-aluminum-square-tube-6063-t52-extruded/pid/1194) | 1 | $28.11 |
| Angle, 1-1/4 x 1-1/4 x 1/8 in | any aluminium | 40 mm | not looked up |
| HDPE sheet, 1/4 x 24 x 24 in | [Professional Plastics at Zoro](https://www.zoro.com/professional-plastics-natural-hdpe-sheet-0250-thick-24-x-24-shdpena250-24x24/i/G100908906/) | 1 | $34.49 |
| ASA, 1 kg | [Polymaker PolyLite](https://www.bhphotovideo.com/c/product/1721180-REG/polymaker_pf01001_polylite_asa_1_75mm_1000g.html) | 1 | $29.99, out of stock there |
| Brass inserts M2, short | [Prusa, 100](https://www.prusa3d.com/product/heat-set-inserts-m2-short-100-pcs) | 4 | $11.99; check they fit a 3.2 mm hole |
| Wedge-lock washers M5 | [Nord-Lock, 20](https://www.globalindustrial.com/p/wedge-locking-washer-carbon-steel-zinc-flake-coated-m5-10-pkg-of-20) | 2 packs | $25.95 a pack |
| Motor (already decided, D-030), not in this draft | [goBILDA 5204-8002-0071](https://www.gobilda.com/5204-series-yellow-jacket-planetary-gear-motor-71-2-1-ratio-80mm-length-8mm-rex-shaft-84-rpm-3-3-5v-encoder) | 2 | $56.99 each |

The parts with a price come to about $189 without the motors, over the $55 wished for in the spec (R20), mostly because the floor, the tube and
the sheet are now in it.

**Screws** (any metric supplier, steel, hex socket). Do not swap lengths: a long screw destroys a LiDAR.

| Screw | Count | Where |
| --- | --- | --- |
| M5 x 8 button | 32 | plates and end angles to the rail |
| M5 x 12 button + wide washer | 10 | floor to the rail; tight in the two round holes, snug in the slots |
| M5 x 20 + 2 washers | 7 | printed feet to the rail |
| M5 x 35 | 2 | up through the top cross rail into the post |
| M5 x 45 | 2 | tube to the top side rails |
| M4 x 8 + washer | 2 | camera; its holes are 6.5 mm deep |
| M3 x 8 flat head | 4 | 3D LiDAR; its holes are 6 mm deep |
| **M2.5 x 8** + 0.5 mm washer | 4 | 2D LiDAR; goes in 3.5 mm, **4 is the limit** |
| M2 x 5 | 4 | curb sensors |

The tube needs two 5.5 mm through holes for the M5 x 45 and two M5 tapped holes for the front brackets; drill them in place, through the parts.

Also: 7 metal sleeves 7 mm outside, 5.2 inside, 12 long, and 4 of 4.5 / 2.7 / 4 long. They carry the clamping force, so plastic does not creep and
let the screw go loose. Maker not chosen; they can be cut from tube.

The whole assembly for Onshape is a STEP file, kept out of git. Make it with `cad run cad/src/sensor_mounts.py`, then `cad model export <id> x.step`.
