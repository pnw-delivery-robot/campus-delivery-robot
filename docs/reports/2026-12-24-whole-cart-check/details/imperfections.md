# Imperfections: how wrong can a "perfect" cart be, and how Disney deals with it

## 1. Verdict
What the user remembers is real: Disney's published robot papers train in a simulator with deliberately wrong parts, noise and random shoves. But they first **measured** their motors on a bench, and used the errors around those measurements. For this cart about three quarters of the ranges are still guesses, so imperfect simulation can show which flaw breaks the design, not how often the real cart will fail.

The list the simulation agents use is `imperfections.yaml` (v2, 71 rows: 51 pure assumptions, 20 sourced, derived or mixed).

## 2. Results
Hand formulas, typical imperfect loaded cart (`imperfections/sens.py`); each unknown is then moved alone from low to high.

| Question | Typical | Pass line (mine) | Margin | What moves it most | Basis |
| --- | --- | --- | --- | --- | --- |
| Share of 6 A torque used, turning on the spot on 1:12 | 31 % | under 50 % | 1.6x | slope 24-38 %; torque per amp 29-37 % | hand + maker + assumption |
| Braking at which casters lift, level | 5.6 m/s² | 3.3 (1.5 x 2.2) | 1.7x | balance point ±40 mm: 4.7-6.4 | hand; CAD masses |
| Stopping distance from 0.55 m/s | 0.20 m | none set | - | sensing delay: 0.14-0.34 m | hand; delay assumed |
| Heading error after 10 m, wheels only | 3.6° | must be corrected | - | wheel size gap 0-1 %: 0-12° | derived |
| Unpowered on 1:12, gearbox drag alone | short by 14 N: **rolls** | at least 0 | fails | slope; drag still short by 6 N at its high end | derived from no-load current; ignores tyre rolling drag (about 7 N), starting friction and the shorting relay |

Single changes only. Lips and combinations belong to the simulations.

**Best-supported imperfections**

| Item | Low / typical / high | Source |
| --- | --- | --- |
| Gearbox backlash | 0.5 / 1.5 / 4° | goBILDA's spec sheet gives **none** [1]; another small planetary: under 3° [2] |
| Speed between units | ±10 % | goBILDA none; another planetary motor prints it [3] |
| Gear efficiency | 0.60 / 0.75 / 0.85 | 0.77 derived from [1]; another maker: 73 % [4] |
| Caster tyre scrub, turning on the spot | 0.15 / 0.40 / 0.57 N·m each | wheelchair casters [5], scaled to 60 N |
| Yaw drift, no compass | 0.1 / 0.5 / 3 °/min | 0.5 nominal, BNO080 sheet [6]; the BNO085 is assumed equal |
| ROS 2 round trip | 1-3 ms average, 22-29 ms worst | loaded ordinary Linux [7]; the full command chain (10/35/120 ms) is assumed |
| RTK near buildings | 32 mm RMSE; 104 mm max with a cheap base | static antenna [8]. Moving in a dense city: 1.55 m mean, 15.9 m max, fixed 14 % of the time [9] |
| 2D LiDAR | ±30 mm; scan up to 1.5° off flat | maker [10] |
| Odometry, uncalibrated | 0.23-0.42 m after a 16 m square | [11], indoors |

## 3. What Disney really did
**"Design and Control of a Bipedal Robotic Character"** (15.4 kg robot) [12], read from the PDF:
- **Measured first.** Single motors on a test bench that reads torque, then fitted friction, torque limits, backlash and noise. Settings varied "within their experimentally observed range".
- **Randomised per run:** backlash 0.29-0.86° on the largest motor (0.11-0.29° on the others); joint zero error ±1.15°; motor inertia, up to 20 % off. Mass, friction and terrain were also varied, but **the paper prints no ranges** for them.
- **Noise** on what the controller sees, growing with motor speed.
- **Shoves:** 0-5 N lasting 0.25-10 s, and 90-150 N for 0.1 s every 12-15 s.
- **Latency:** I found no delay randomisation in the text.

**Olaf** (2025) [13]: sensor noise and random shoves again; plus a motor **temperature** model fitted to 20 minutes of recorded data, with an 80 °C limit. Ranges for the noise and shoves were not in the text I read. Other Disney papers not checked.

**Others**

| Source | What was varied | Lesson |
| --- | --- | --- |
| Tobin 2017 [14] | pictures only: textures, lights, camera, clutter | for vision; says nothing about motors |
| Peng 2018 [15] | link mass 0.25-4x, damping 0.2-20x, friction 0.1-5, control gains 0.5-2x, timing, noise | real success 89 %; **0 % with no randomisation**; 29 % without varied timing; 25 % without sensor noise |
| ANYmal, ETH 2019 [16] | balance point ±2 cm, mass ±15 % | expected ~20 % CAD mass error; a network trained on measured motor data replaced the ideal motor |
| Wheeled Lab [17] | friction 0.2-0.8, motor gains, shoves | the wide friction guess **failed**; dragging the car with a spring scale (under $5) gave 0.4, used as the new centre |
| NeuronsGym [18] | wheel friction, motor constant, control delay | wheeled robot: with both its robot-dynamics and LiDAR models, real success rose from 90 to 100 %; with the dynamics model alone it fell to 85 % |

No figures found from a commercial sidewalk robot.

## 4. What carries over to this cart
Disney's robot **learns** by practising on thousands of flawed copies. Our cart does not learn: people write its rules, so simulator flaws alone do not improve it.

- **Carries over:** many flawed copies as an *exam* for the drawing and the fixed controller; shoves, noise and late messages in every run; measuring real parts, then replacing guesses.
- **Does not carry over:** "trained on randomness, so it will work outside". A wide guess can also hide a wrong model, as Wheeled Lab found.
- **Loop:** guess, run flawed carts, find the flaw that hurts, measure it on a real part, narrow the range, repeat.
- **How many runs:** 300 with no failure only means under about 1 % failure *inside the assumed ranges*. Add worst-corner runs; random draws rarely hit several bad things together.

## 5. The repo's older work
`docs/spikes/2026-12-01-domain-randomization/`: 200 flawed carts, 93 % finished, on the discarded six-wheel cart. The tool, `tools/dr_batch.py`, was removed from main with Gazebo; the tag `gazebo-final` holds a version updated for this cart.
- **Reuse:** the seeded draw, saving every draw with its result, success tables per range, one weak or dead motor in 30 % of runs.
- **Do not reuse:** the 93 %, the Gazebo runner, or its torque range (2.29-4.59 N·m; the new 6 A limit is about 5.9 N·m).
- **Missing from it:** delay, lost messages, backlash, sensor error, bad alignment, shoves, voltage sag. STATUS says Unity has no equivalent yet.

## 6. Findings, worst first
1. **The cart may roll with power off on a ramp (unsafe).** Gearbox drag alone does not hold 1:12. The shorting relay slows a roll but cannot hold still. *Fix:* chock or brake; test it.
2. **Encoders sit on the motor side (breaks later / unsafe).** They cannot see a loose hub, backlash or a slipping tyre, so the planned "command against wheel speed" check misses those. *Fix:* also compare with the IMU and LiDAR or GPS.
3. **Sensing delay dominates stopping distance (unsafe).** *Fix:* measure it, and add the worst value to the stop zone.
4. **GPS is unreliable beside walls (stops the cart).** *Fix:* run or stop safely through 30-180 s (assumed) without it.
5. **Caster tyre scrub is missing if the simulator has no twisting friction (wrong results).** *Fix:* the rows were added in v2; check that runs include them.

## 7. The five measurements worth most
Pass numbers are mine, from the hand model. Wheels off the ground, or a clear floor, and one person on the E-stop.

| # | Measure | How | Tools | Pass |
| --- | --- | --- | --- | --- |
| 1 | **Motor torque per amp**, both motors | Clamp the motor. Bolt a 0.20 m arm to the hub, its end pressing on a scale. Set the driver to 2, 4, 6 A, 2 s each. Torque = kg x 9.81 x 0.20. Fingers clear | kitchen or luggage scale, arm, clamp, RoboClaw | at 6 A at least 5.0 N·m (2.55 kg); left and right within 10 % |
| 2 | **Weight and balance point** | A scale under each wheel, cart level. Balance point behind the axle = rear load / total x wheelbase (casters trailing) | 4 bathroom scales (or 1 and 3 equal blocks) | empty 22 kg at most; 0.13-0.20 m behind the axle; sideways within 15 mm |
| 3 | **Drag and grip**, by pulling | Level path, loaded, power off, relay open: pull slowly, read the scale. Repeat with casters sideways. Then tie the drive wheels so they cannot turn and pull until they slide; do it dry and wet | luggage scale, rope, water | rolling 25 N at most (2.5 kg); grip = pull / weight on front wheels, at least 0.45 wet (slightly flattering: includes caster drag) |
| 4 | **Delay**, 20 repeats | Film at 240 frames/s: a light that switches on with the command, and the wheel. Then drop a box into the LiDAR's view and count frames until the wheel slows | phone, LED, box | command to wheel 0.12 s worst; box to braking 0.45 s worst; full stop within 0.35 m from 0.55 m/s |
| 5 | **Straightness and square** | Drive 10 m by encoders alone and measure the sideways miss. Then a 4 x 4 m square, 5 times each way, and measure the return gap. Correct wheel size and track in software; repeat | tape, chalk, string | after correction: 0.10 m sideways in 10 m; 0.10 m return gap |

Put each lowest / middle / highest into the YAML, marked "measured". Also measure the **ramp slope**: it moved the torque result more than any part.

## 8. Limits and sources
Only a real test can settle caster shimmy: I found no published onset speed for this kind of caster. Not found: goBILDA tolerance or backlash, caster pivot friction. Assumed: everything marked so in the YAML, 1.4 kg casters, cargo at 0.46 m height. Read as PDF text: 1, 7, 9, 12-18. Read through a page summariser: 2-6, 8, 10, 11.

1 https://www.gobilda.com/content/spec_sheets/5204-8002-0071_spec_sheet.pdf
2 https://docs.rs-online.com/a186/A700000012121131.pdf
3 https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/6546/MOT-I-81641-516_Datasheet.pdf
4 https://foneaccmotiontedmeng.blogspot.com/2018/11/notice-data-in-this-typical.html
5 https://sam.ensam.eu/bitstream/10985/18542/3/IBHGC_DRAT_2019_FALLOT.pdf
6 https://cdn.sparkfun.com/assets/b/e/e/7/4/BNO080.pdf
7 https://arxiv.org/pdf/1809.02595.pdf
8 https://pmc.ncbi.nlm.nih.gov/articles/PMC8001986
9 https://arxiv.org/pdf/2212.05477
10 https://cdn.shopify.com/s/files/1/0058/3145/8904/files/SLAMTEC_rplidar_datasheet_C1_v1.1_en.pdf
11 https://cs.au.dk/~ocaprani/legolab/DigitalControl.dir/NXT/Lesson10.dir/paper58.pdf
12 https://arxiv.org/pdf/2501.05204
13 https://arxiv.org/pdf/2512.16705v2
14 https://arxiv.org/pdf/1703.06907
15 https://arxiv.org/pdf/1710.06537
16 https://arxiv.org/pdf/1901.08652
17 https://arxiv.org/pdf/2502.07380v2
18 https://arxiv.org/pdf/2302.03385
