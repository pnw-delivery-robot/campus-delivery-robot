# FREEZE4: fourth exam of the cart, controller r7, fixed 2026-12-25 08:57 UTC before any seed of 920000-920999 was run (simulation only)

Test team; we built none of the cart or the control. Nothing below changes once the exam starts; anything not done as planned is listed in exam4.md.

## Block 920000-920999: never used
Grep of every result file (jsonl, json, csv: fields tid, run, seed) and every md, txt, sh, log, py for 9200xx-9209xx: no hit. The harness was tried on 190000-190019 only (results deleted).

## Code review of r7 against r6 (before the exam; nothing was fixed)
`frozen/controller_r7.py` sha256 4db7e695... = r7's own freeze (FROZEN_r7.sha256). Simulators, trip.py, controller_b/c/r6, data: byte-identical to exam 3. run_exam.py differs only by the r7 choice and cart s30c.
1. **Truth: not read.** r7 imports math, cmath, numpy, controller_c, controller_r6 only. Its inputs are encoders, gyro, accelerometer, GPS message, currents, lip map, lidar position. The harness (W6, unchanged) holds the truth to make the lidar position; the walk-edge input is off in every arm here.
2. **Simulator-specific numbers: yes, as constants.** The blind bounds (s0 0.08, s1 0.035, s1e 0.045, a0, a1) are a high quantile of the TRUE error measured in simulator 1 on r7's 400 bench stretches; the re-lock gate (3 fixes within 0.08 m + 0.03 per metre) is shaped for simulator 1's creeping fix. No look at the truth while driving, but the numbers are worth what simulator 1's wheels and gyro are worth. A real cart needs them measured.
3. **Blind driving, by the code:** it stands only after 7.4 m blind (5.8 m when the gap began in the first 3 m), at full speed to 6.3 m (4.9 m). r6 stood after about 4.2 m. At the stand the bound is 0.34 m against the 0.5 m line; r7.md gives 0.31 m as the 95 % error at 6 m where the bound is 0.29 m, so about 1 blind drive in 20 is outside its bound.
   - The bound counts metres only: no term for time, bends, cross slope or wheel slip. r6's uncertainty counter and its "slip seen in the gap" rule are not consulted when `trust` is on.
   - "Done" on wheels and gyro alone is accepted up to 4.5 m blind even when slip was flagged (r6: never after slip, and 3.0 m).
   - The blind allowance starts at zero again after every re-lock, and the new re-lock moves the estimate by half the difference only.
   - What "safe distance" is on the real walk (edge, stairs) is not in any file; 0.5 m from the line is the only line there is.
These are reported, not changed. The exam measures the largest true distance off the path.

## Arms
- **drawn** = cart as drawn 24 Dec + controller_b (`--cart drawn --ctrl b`); **r5** = s30c + r5; **r7** = s30c + `--ctrl r7` (r6 as tuned, lip limit 30 mm, trust=1, rl2=1). No option is passed; no tuning.
- Lip cases as FREEZE3: unsurveyed `typical`; surveyed positions `typical+pol=survey`; **prepared route** (drawn and r5 `surveyed`, r7 `surveyed+pol=survey`): every lip over 20 mm wedged or avoided, a route condition and not a gain of the cart.

## Runs, each once
1. **Hard 12 m test** (`hard4.sh`): seeds 920000-920399, drawn and r7, both simulators, paired.
2. **Forced cases** (red team's forced_cases.json, unchanged): r7, carts 920900-920919, both simulators.
3. **Whole trips 375 m** (`round.sh qexam.txt 205 exam`): trips 920000-920299. Simulator 2: all 300, drawn, r5, r7, three lip cases. Simulator 1: a random 120 (`--samp 7 120`, fixed here): r7 and drawn in all three cases, r5 on the prepared route only (last in the queue).
4. **Extra, GPS lies** on 5 % of stretches (`+lie=0.05`, exam 2's model): prepared route, r7 and r5, trips 920300-920399, simulator 2 all 100 (also without lies), simulator 1 a random 30 (`--samp 8 30`) with lies only.
5. **Extra, gap length**: r7, prepared route, trips 920400-920459, gaps of 5, 10 (as built), 20, 40 s, both simulators. New knob `+gap=S` in x4.py: simulator 2 P["float_dur"]; simulator 1 the constant 10 in its two gap tests, patched in memory only for these arms. Only stretches with a gap change. The time limit of a stretch is not changed.
- Order = queue order. If time is short, dropped in this order: r5 in simulator 1, gap lengths, GPS lies. A simulator-1 arm counts only if all its trips finish.
- tb.py = exam 3's with only the seed guard changed (one line). No rerun of a finished run.

## Analysis (an4.py, written before the exam)
- Classes ok / help / failed / dangerous; help is never ok; a trip ends at its first stretch that is not ok; NaN in a deciding measure = failed.
- 95 % ranges Wilson; pairs exact McNemar (cured, new); two-phase estimate = simulator 2 on 300 + mean paired difference on the 120, +-1.96 SE.
- Largest true distance off the path: the largest `off` over every stretch driven, per arm; given for all stretches and for GPS-gap stretches.
- **"Under 5 %"**, judged in each simulator by itself and twice: (a) failed + dangerous, (b) not arriving (help included). **Holds = the whole 95 % range is at or under 5 % in BOTH simulators** (at most 7 of 300 and 1 of 120). A point estimate under 5 % with a range that crosses it is said as "point estimate only".

## Checksums (sha256), before the first exam run
dd039c2d8eb5d7ba6aa50322ffda88697aecfdcd26ab9ebeb953f633d92955c3  x4.py
329f9cdbbffe1c68824339ec99c793186d5e6566e8f9f81317d3b1b897469a33  tb.py
b3c42ab2ff7e6525bed8076997db4097ea3bbdd2aea8f60eb104a0c840e4f252  mods6.py
b674c87200fb2015e13eec6330bbc0c80a62862d5c347ba7dd6dffc7caab45d8  round.sh
7abd6d9a18cd6ef52f60ed8a739f654ceb35ebf18219c7f62131a6a75720a0f1  hard4.sh
2d94c0bdb9e675a8b565bd1742b17be886baa0e06181714d3972fa446ac94147  qexam.txt
fa797a0443e35796fa126ac1ed2eda81fe5dc40ef740354f9f4bbea6629dc80d  an4.py
2653f14c71c0bf4405912ff1e32c072174fcdea89754687495eb4b1a0f32e3d2  forced_cases.json
5810bb657832b7c28453565335aa8efe938dfad8c4146b78396a1321a36897e4  frozen/cart_mods4.py
9a92a9a3ce5715611f8b5982389a79871c87c785941e7559a4b2f66be5ea44a8  frozen/cartsim.py
a2fceba4faf7d025069d0a80e791df499feba6834c54cd7c43a15bb56250fcf4  frozen/controller_b.py
650c9387ac78fbf3b611c4415d29fe3cddd8f4cb972afc425d95dc2903494617  frozen/controller_c.py
5f9f373b9f59621e385a581007358aca85626d53cdbc70710919f9e398d85ff2  frozen/controller_r6.py
4db7e69515713d8235f494b5f94a83c21636357fe20f4d0c2528c6d335cbc93e  frozen/controller_r7.py
0547bbdc3d747de5c708d03c72ed005e87f179757379e5d91c5f3ba7366c89fc  frozen/run_exam.py
8d25cba781260e7c1515edb74ff070a4bac5f7b6ea961125a1ba0d2b66dcb129  frozen/simA.py
af960d4da97fa099eb645dc95d895c6b793246ff469bc954f31e9916c9b60068  frozen/simB.py
a02ebb803f363899cb21f504c852cb928c13406141c0550382f69d7ab85671c8  frozen/trip.py
3a98da8dc88899d7b092574def717c2f4c9c08d266f6932c2b2b7f160ed720ec  frozen/wheelcheck.py
58294bd25e63143abd1d9917afcda0b8c55410aa4a1eaa38cc9ff33b717264e2  frozen/data/cart.yaml
31e577423994b34fca0f028b98e7388db694b77edbbb5de69753879f6a2edb6d  frozen/data/imperfections.yaml
d7b2ccb92ade6b64cc1049541d7c91bfffa6e8924c79ece1100748bdc70c2d85  frozen/data/lidar_position.yaml
d01d4cef4ed2427e4da6202942a5aaa7de80ab4577e019d249edb1a5f1b0df6b  frozen/data/ranges.yaml
8138927d99280b4ccc76a8a65e26423a8f3071973affd37d4e75327ce3bc28a9  frozen/data/ranges_lips_v3.yaml
32a74f7a233fea954df3d867dd440db53c76a15e5dd14065187eca36516bee33  frozen/data/ranges_slope_v3.yaml
02ed19be8fcfd96f4bc5cbe8b1c72d5a59f5719733f25e10b69b143c3818cca0  frozen/data/ranges_v3.yaml
a1d0efee69f3a1aca335f4edffd9e9b88dd1cce90d99920d080fc2d88a2b5888  frozen/monitor/core.py
064e77b604b4b2b38e6e52af43267c5ca3ddb51cc4efa5c527813da9f1467ae5  frozen/gains_b.json
0003532c05291b67e778583ed7befeaa044d78dffb4c3b072e0f5d510f622953  frozen/parts.json
