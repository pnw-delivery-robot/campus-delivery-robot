# Concept "sheet": laser-cut, bent aluminium

Rough block model (`sheet.py`, picture `sheet.png`). Nothing is built or tested. All strengths are hand sums.
Stock: 5052-H32, 3.175 mm (camera 2.54 mm). SendCutSend gives [yield about 28,000 psi](https://sendcutsend.com/materials/5052-aluminum/) (193 MPa), and
for 3.175 mm [bend radius 3.175 mm, flange at least 12.1 mm](https://sendcutsend.com/bending-calculator/); [bends are +/-1 deg](https://sendcutsend.com/guidelines/bending/).

**The parts (7)**
- **3D LiDAR:** strap on the back of the post, two bends, then a leaning plate behind the base.
- **Camera:** flat plate above the fins, on the post's front. It fills the 2.5 mm gap, so the camera sits 0.04 mm forward.
- **2D LiDAR:** Z-shaped stand on the deck, open underneath. **Curb sensors (2, mirrored):** foot over the front rail, one bend, leaning tongue.
- **Post foot (2):** flat tee behind post and cross rail, against sideways loads; one-bend "knee" from the post's left side to the deck, against fore-aft loads.

**Why the knee is needed.** On the cross rail alone the post twists the rail. With a Bosch 20x20 rail's twist stiffness
([0.08 cm4](https://boxic24.com/english/datasheet/pdf/index/id/14715/); MISUMI's not found), the 3D LiDAR moves about 3.2 mm at 1 g: about 9 Hz. **This applies to every concept.**

**Load sums** (M = force x arm, stress = 6M / (width x thickness^2), 193 MPa yield; 50 N is worse than 5 g everywhere)

| Where | Input | Stress | Safety factor |
| --- | --- | --- | --- |
| 3D LiDAR strap at its top screw | 50 N x 118 mm; 40 mm effective width (assumed) | 88 MPa | **2.2** (5 g: over 10) |
| Camera plate, bending and twist | 50 N x 35 mm and 46 mm; 32 x 2.54 | 77 MPa | 2.5 |
| 2D LiDAR stand, bottom bend | 50 N x 100 mm; 56 wide | 53 MPa | 3.6 |
| Curb tongue | 50 N x 47 mm; 18 wide | 78 MPa | 2.5 |
| Post foot | 50 N x 463 mm = 23 N.m; knee 37 deep, tee 36 wide | 31 / 34 MPa | 6.1 / 5.7 |
| Foot screws slipping | 23 N.m over 36 mm = 594 N each; 1,360 N grip (friction 0.2, 6.8 N.m, assumed) | | 2.3 |

**Sag of the 3D LiDAR**, its weight applied fore-aft (the case behind R6's 30 Hz): post 0.107 + post's own weight 0.018 + knee 0.045 + rail bending 0.049
+ bracket 0.037 = **0.26 mm, about 31 Hz**; sideways about 0.17 mm, 38 Hz. Joints, deck and rail ends are taken as rigid, so the real figure is worse.

**Mass:** 0.331 kg of sheet from the model (0.117 of it the foot), plus about 0.1 kg of screws (guess). **Cost:** guess $100 to 150; no price was read.

**Make, fit, level, remove.** Cut, bend, deburr. 33 screws: 19 M5 (5 of them into rivet nuts in the deck), 4 M3x10, 4 M2.5x6, 2 M4, 4 M2.
The 2D LiDAR is levelled with thin shims under its three foot screws (0.1 mm over 30 mm is 0.2 deg). Each sensor comes off alone with hex keys;
the tee's screws need the bucket off. Cable ties go through paired holes; no printed clip is needed.

**Two worst weaknesses**
1. **Angles.** Two bends at +/-1 deg can add to 2 deg; the spec allows 1 deg (0.5 deg for the 2D LiDAR bracket). Shimming is needed.
2. **Stiffness has almost no margin** (0.26 of 0.28 mm) before any joint gives, and it depends on a knee bolted through an unchosen deck plate.

**Spec rows it fails or might fail**
- **R16 fails on purpose:** not printable. A person would have to accept this. **R19 fails:** a 3.2 mm edge cannot have a 2 mm radius, only deburring or trim.
- **R20 (wish) probably missed. R6's 0.10 mm wish missed. R17** counts printed parts only (0 kg); the sheet weighs more than its 0.30 kg.
- **Not proven:** R2, R3, R4 (bend tolerance); R6 (margin); R8 (the bare curb board on two M2 screws); R15 (no wedge-lock washer found for M2 and M2.5).

**Traps:** an M2.5x8 screw goes 4.8 mm into the 2D LiDAR and damages it; an M3x10 without its 1.8 mm washer goes 6.8 mm into the 3D LiDAR's 6 mm holes. The curb boards need insulating washers.

**Not checked:** FEA; fatigue; joint slip by test; whether the camera's screw pads sit level with its fins (a boss just below them leaves a thin lug edge);
its USB position (scaled off Luxonis fig. 2, about 16 mm right of centre); the bucket's real bulge (2.2 mm to the tee's screws); the shop's own upload check; sharp notch corners.
