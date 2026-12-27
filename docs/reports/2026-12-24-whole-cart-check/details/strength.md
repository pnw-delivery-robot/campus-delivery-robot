# Strength: does the cart break?

## 1. Verdict

On a smooth path, with every screw tight, nothing looks close to breaking. The weak part is the motor's 8 mm shaft, which is also the axle: a sideways shove, a stone under the tyre's outer edge or a kerb can bend it if it is soft steel, and the maker does not say which steel it is. The cart also has no bumper, no stop that keeps the wheel in along its axle, and no tightening torques in its build steps.

## 2. Results

(A) = my assumption. Shaft pass line: twice the stress, under 205 MPa (annealed 304, the repo's cautious guess), so 103 MPa.
REX section modulus, worked out: 36.1 mm3 (a round 8 mm bar: 50.3).

| Question | Number | Pass line | Margin (load can grow by) | Basis |
| --- | --- | --- | --- | --- |
| Shaft, 111 N on tyre's outer part (30 mm off centre, A) | 119 MPa, reversed every turn | 103 | 1.7x | hand |
| Shaft, bump 333 N, flat | 81 MPa | 103 | 2.5x | hand, FEA |
| **Shaft, bump 333 N, 30 mm off centre (A)** | **358 MPa** | 103 | **0.57x** | hand; FEA at 36 mm agrees |
| **Shaft, skid 100 N at the ground + 111 N** | **293 MPa** | 103 | **0.70x** | hand, FEA |
| Shaft, one wheel into a kerb, 1,000 N (A) | 246 MPa | 103 | 0.83x | hand |
| Outer bearing: standing / skid / bump / bump at edge | 134 / 363 / 403 / 641 N | 385 N static (NSK MF148; goBILDA gives none) | 2.9 / 1.06 / 0.96 / 0.60x | hand, maker's data |
| Gearbox, push along the shaft, skid | 100 N | 150 N (another maker's, 36 mm) | 1.5x | maker's data |
| Long M4 screws, kerb 1,000 N on one wheel | model posts 293 MPa, about 335 in the screw core; needs about 5.2 kN preload | 640 MPa (class 8.8); 3.1 kN | strong enough, **joint opens** | FEA, hand |
| Rear mast's upper brackets, 100 N slap at the button | 142 N each; model peaks 112 to 161 MPa, not converged | 145 (A) | cannot say | hand, FEA |
| Pulling cart by mast, 200 N at 0.8 m | rail 115 MPa, brackets 336 N each, tip moves about 16 mm | 205 | 1.8x rail; bracket unknown | hand, FEA |
| Bucket rails, 5 kg from 0.25 m, soft bucket 20 to 100 N/mm (A) | 45 to 94 MPa; 186 to 387 N per end | 205 | 2.2x or more | hand |
| Front hit at 1 m/s, bare metal (200 to 2,000 N/mm, A) | 2.2 to 6.9 kN, 9 to 29 g | about 5 g is what was checked | **fails** | hand |
| ASA prints in heat | soften at 98 C | 70 C in a hot car (A) | 28 C | maker's data |

## 3. Findings, worst first

**1. The shaft is not strong enough if it is soft steel (stops the cart).** The repo found the skid. It missed that the tyre is 72 mm wide: a stone under its outer part moves the push from 9 to 39 mm outside the bearing, 4.4 times the bending. For a safety factor of 2 the shaft needs **about 590 MPa yield for the skid and 720 MPa for the off-centre bump**. Hardened alloy steel would do; annealed 304 would not.
The bending reverses every turn: 1,658 turns per km, a million in about 600 km. Rolling flat (27 MPa) is fine; often riding off centre asks for about 600 MPa tensile strength (A).
*Smallest fix:* ask goBILDA for the steel and side-load limit, and test the spare motor (section 4). If either is bad: a separate 12 mm axle with its own bearings.

**2. No bumper, and hits were not checked (stops the cart / breaks sensors).** A flat wall meets the front rail first, but the curb-sensor blocks sit 1 mm behind its face and the 2D LiDAR 12 mm. Something with its lower edge 205 to 270 mm up hits those directly. The frame passes over a kerb, so **the wheels take that hit**, and with them the shaft and long screws. At 0.82 m/s the loaded cart has 8 J; a tyre of 50 N/mm (A) gives about 900 N. A bare wall hit at 9 g or more would probably slip the upper frame's joints.
*Smallest fix:* 30 mm of firm foam on the front rail, below z = 205: about 400 N and 1.7 g at 1 m/s if it crushes evenly. Check the sensors' view. Near kerbs, limit the speed.

**3. The wheel has no stop along its axle (breaks later, unsafe if the clamp loosens).** Pillow blocks do not hold the shaft lengthwise. A sideways push goes into the motor's gearbox, and only the hub's clamp keeps the wheel on.
*Smallest fix:* two 8 mm REX shaft collars between the blocks, one against each (36 mm free there), touching only the bearings' inner rings.

**4. The outer bearing dents in bumps (breaks later).** 403 N in the flat bump, 641 N off centre, against 385 N static for the nearest catalogue bearing. Expect roughness, not collapse.
*Smallest fix:* feel for it after test 11; carry two spares.

**5. The front and rear posts' brackets are still unproven (breaks later).** The repo compares them with 1,176 N. MISUMI defines that load for a beam between two uprights with a bracket under each end, all screws in: not for a post levered over. I could not confirm that it covers HBLFSN5. Holding the mast brackets at bolt-sized pads instead of glued faces cut the mast's peak from 220 to 118 MPa, so that was an artefact; the brackets' stayed (161, then 159; 149 on another mesh). Pulling the cart by the mast more than doubles this.
*Smallest fix:* a 20 x 40 rear mast or two more brackets, "do not pull here" on it, and test 12 at 20 kg.

**6. No tightening torques, and screws will loosen (breaks later).** Every joint relies on clamping. MISUMI's reference is 6.8 N.m for M5 in HNTA5 nuts; into tapped rail ends or 8 mm-long screws use less, about 4 (A). HDPE creep loosens the floor's screws; the floor's own loads are tiny.
*Smallest fix:* a torque column; wedge-lock washers on drive plates, ties and posts; medium threadlock on the motor's M4 screws; paint lines; re-tighten after 1 km.

**7. A 150 mm kerb drop is not survivable by design (stops the cart).** 0.9 to 1.6 kN per wheel, 217 to 380 MPa even landing flat. The drive plates, 72 mm up, would probably strike the kerb.

**8. Small ones (nuisance).** I found M4 x 70 only with socket heads, not button; they fit. Casters are strong enough (150 lb each). Lift by the lower side rails, not the bucket, which is not chosen.

### Was the repo's FEA sensible?

I re-ran two studies and got its numbers. Sensible: plates touching at screws only, bearings that let the shaft tilt, ASA at 9 MPa (maker: 32 across layers). Not sensible:

- shaft drawn as a round 8 mm bar, 28 % less stress than the real section; its glued peak hides that;
- bump only at the tyre's centre; no kerb, wall or drop;
- shaft glued to its bearings, so no load reaches the gearbox (up to 260 N on its front bearing in a skid if the motor is held rigidly, by hand);
- no preload, slip or fatigue; brackets glued over whole faces.

My shaft models (two bearing widths, two meshes) give 244 to 245 MPa between bearing and hub; the hand sum there gives 244. Their joint peaks (647 to 1,134 MPa) are sharp-corner artefacts, not results.

## 4. Only a real test can settle

1. **Shaft and gearbox:** one drive side clamped to a bench, on the *spare* motor ($57). Pull the tyre's bottom sideways: 11 kg (the skid), then 22 kg. Pass: rim wobble grows under 0.2 mm, free current does not rise.
2. **Fatigue:** measure rim wobble every 10 km.
3. **Brackets:** tests 4 and 12, at 10 and 20 kg.
4. **Hub clamp:** pull the wheel outward, 30 kg.
5. **Tyre stiffness:** kitchen scale and ruler. It sets every bump number here.
6. **Loosening:** 500 m of the real path, loaded; check each screw.

## 5. Assumptions and sources

Assumed: all (A) marks; 24 kg loaded; 73 N per wheel in drops; screw friction factor 0.2. The 111 N, 333 N and 100 N loads are the repo's choices, not measurements.

Not checked: wheel and hub strength (no ratings found), the front post by FEA, vibration, rain. MISUMI's pages were read by a web reader.

- Motor (no shaft steel or side load given): https://www.gobilda.com/content/spec_sheets/5204-8002-0071_spec_sheet.pdf
- Pillow block (no load given): https://www.gobilda.com/8mm-rex-bore-face-thru-hole-pillow-block-32mm-x-32mm-mounting-pattern/
- Hub (no torque given): https://www.gobilda.com/1313-series-hyper-hub-8mm-rex-bore/
- Bearing MF148, 900 N dynamic, 385 N static: https://www.nsk.com/in-en/engineering/mf148mc3-apn.html
- Other 36 mm gearbox (230 N radial at 14 mm, 150 N axial; table partly garbled): https://inelso.ru/upload/specs/AM-36GP.pdf
- MISUMI brackets: https://my.misumi-ec.com/vona2/detail/110302062320/ and https://mx.misumi-ec.com/en/pdf/fa/2019/2019_US_2692.pdf ; definition of the load and rail strength: https://my.misumi-ec.com/pdf/fa/2014/p2_513_535.pdf
- MISUMI nuts, 6.8 N.m, no load given: https://uk.misumi-ec.com/pdf/fa/2014/P2_0561-0562_F40_EN.pdf
- Caster: https://www.zoro.com/zoro-select-plate-caster-swivel-rubber-7-516h-406p71/i/G6593890/
- ASA: https://polymaker.com/wp-content/uploads/lana-downloads/PolyLite_ASA_TDS_EN_V5.4.pdf

Scripts and results: `strength/`. `hand2.py` corrects the wheel-drop lines of `hand.py`.
