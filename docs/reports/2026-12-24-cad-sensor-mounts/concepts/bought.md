# Concept "bought": bought brackets, rail pieces and hand-cut flat bar

Rough block model (`bought.py`, `bought.png`) and hand sums. Nothing is built, tested or run through FEA. No printed parts.

**Main finding: the post's foot is a frame problem.** One 2020 cross rail twists far too easily (torsion constant about 700 mm4, read for item's similar profile): fixed only to that rail, the L2 sways at about **7 Hz** and moves 46 mm under 50 N. So this concept adds a **spine**, a 2040 rail on edge under both top cross rails. That changes the frame, which the spec puts out of scope: a person must agree.

| Sensor | Idea, and how the load reaches the frame |
| --- | --- |
| L2 | 3/16 in plate (4 x M3x10 countersunk) on a 2020 piece leaning 15 deg; two sawn side plates clamp it to the post, which ends at z 755 |
| Post foot | flat strap on the back, short plate on the front, 2 angles on the sides; then 4 angles tie the cross rail to the spine, and 2 more at its rear end |
| Camera | two 1-1/2 in angles on the post's sides, behind it; M4x30 screws through 20 mm spacers, 19.5+ mm of air behind the fins there |
| C1 | 3/16 in plate on four M5 studs: front two in the front cross rail, rear two through the deck |
| Curb | board on two M2 standoffs on a bought angle, turned about one M5 on a flat-bar upright; a second angle on the front rail |

## Parts read
- Angle: [80/20 20-4119](https://8020.net/20-4119.html), 20 x 20 x 3, 18 wide, one M5 per leg, 6063-T6, $5.15, 11 g, no tab in the slot. **12 used.** Which letter on its drawing is which size is our reading.
- Spine: [MISUMI HFS5-2040](https://vn.misumi-ec.com/vona2/detail/110302684350), 51,300 / 13,580 mm4, 0.88 kg/m. Rail yield 205 MPa, E 69,972 ([catalogue](https://stg0-my.misumi-ec.com/pdf/fa/2014/p2_513.pdf)). Torsion: [item 5 20x20](https://www.item24.com/en-nl/profil-5-20x20-natur-37003), 0.07 cm4, not MISUMI's own.
- Spacer [RAF M0609-4-AL](https://www.digikey.com.mx/en/products/detail/raf-electronic-hardware/M0609-4-AL/9835814), 20 long, 8 / 4.3 dia., $2.89. Standoff [Wuerth 971100244](https://www.digikey.com/en/products/detail/w%C3%BCrth-elektronik/971100244/9488622), M2, 10 long, $0.61.
- Angle stock [6063-T52](https://www.onlinemetals.com/en/buy/aluminum/1-x-1-5-x-0-125-aluminum-angle-6063-t52/pid/1022), 1-1/2 x 1 x 1/8 in, $10.59 a foot. Flat bar 6061-T6511, 1/8 and 3/16 in.
- Least yield ([Aluminum Association](https://www.aluminum.org/sites/default/files/2022-12/Table_11.1.pdf)): 6061-T6 241, 6063-T6 172, 6063-T52 110 MPa. Studs, screws, nuts, washers: makers unknown.

## Sums (worst load is 50 N; 5 g on the 0.56 kg head is 27 N)
| Where | Sum | Safety factor |
| --- | --- | --- |
| L2, foot angle on the spine | 50 x 425 = 21,250 N.mm; / 33 mm = 644 N on one leg, 18 x 3 (27 mm3); bending arm 3.5 to 7 mm: 83 to 167 MPa | **1.0 to 2.1** |
| Post, strapped | 50 x 415 x 10 / 13,560 = 15 MPa | 13 |
| Camera angle, 50 N at one end | 55 N, twist 1,520 N.mm: 44 MPa | 2.5 |
| Curb foot angle | 50 x 42 / 27 = 78 MPa | 2.2 |
| C1 stud | 359 N.mm / 6.38 + 26 N / 12.7 = 58 MPa (A2-70, 450 assumed) | 7.7; deck alloy unknown |

**L2 on the post** (0.61 kg at z 803, brackets included). Give per newton: fore-aft 0.0251 post + 0.0106 foot = 0.0357 mm; sideways 0.0362 + 0.0140 = 0.0502 mm. Natural frequency: **34 Hz fore-aft, 29 Hz sideways**; about 32 and 28 with the foot angles twice as soft. Real downward sag is about 0.003 mm, because the head nearly balances over the post. Its own weight applied sideways gives 0.22 and **0.30 mm**. Joints slipping are not in these sums.

## Mass, cost, making
- Aluminium 1.21 kg from the model (0.42 is the spine, 0.185 the post already planned); fasteners about 0.25 kg (guess).
- About 35 parts plus about 45 M5 screws and nuts. Cost about $145 (**guess**; read: angles $62, angle stock $11, spacers and standoffs $8).
- Made with a saw, drill, file and countersink. Side plates need four or five straight cuts each.
- C1 levels by its stud nuts: one turn is 0.8 mm, or 0.76 deg over 60 mm. L2 pitch: one slotted hole per side plate. Curb: turn the angle, tighten, paint-mark.
- Off for repair: L2, 4 M5 from the sides; camera, 4 M5 from the sides; C1, 4 M2.5x8 from below (3.2 mm deep); curb, 1 M5. All hex keys.

## Two worst weaknesses
1. The foot: many small bolted angles, a safety factor that may be only 1.0, and it needs an added frame rail. The spine also leaves 34 mm above the battery, so the battery must slide out sideways.
2. Many parts and joints: slow to fit, costly, and each curb sensor's angle rests on one screw's friction (about 3.5 N.m against 1 N.m at 5 N.m of tightening, friction 0.2 assumed).

## Spec rows it fails or might fail
- **Fails:** R20 wish (cost). R19 as written: 3.2 mm bar cannot carry a 2 mm edge radius; it needs edge trim or a smaller radius.
- **Fails sideways if R6 covers sideways:** 0.30 against 0.28 mm. The 0.10 wish is missed.
- **Might fail:** R7 is met, but R8 and R9 are not proven at the foot angle. R11: the post itself still covers 20 mm of the fins at 2.5 mm. R12: the USB plug may meet the front plate's screw heads. R3: a hand-drilled part within 1 deg.

## Not checked
L2 and camera plug positions and sizes; which way round the L2 sits (its pose gives no turn about its axis); camera thread strength; deck alloy; bolt slip; what the real cart shakes at; the angle's true hole position; MISUMI's torsion figure. A ribbed angle (MISUMI HBLFSN5, 1,176 N allowed by its maker) may cure the foot, but it has a tab for a 6 mm slot, against R14.
