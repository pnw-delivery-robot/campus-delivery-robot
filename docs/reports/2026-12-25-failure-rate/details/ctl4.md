# ctl4: computer science, round 4 (controller_c, version 4). Simulation only.

**Verdict.** Goal NOT met by control. On 400 fresh paired trips per simulator (seeds 118000-118399, cart Q5) failed + dangerous goes 20.2 to 19.5 % (simulator 1) and 11.2 to 10.2 % (simulator 2): not distinguishable from chance. Off path is not an estimation problem: with the TRUE position and heading it stays.

## 1. Final check, paired, seeds used once per version
Per cent ok / asked for help / failed / dangerous.

| Version | Simulator 1 | Simulator 2 |
|---|---|---|
| v0 = ctl3's controller_c | 79.5 / 0.2 / 18.5 / 1.8 | 88.2 / 0.5 / 9.0 / 2.2 |
| v1 = v0 + return to the line + help at 0.42 m | 79.2 / 1.2 / 18.0 / 1.5 | 88.2 / 1.2 / 8.0 / 2.5 |
| v2 = v1 + lip map | 79.8 / 0.8 / 18.0 / 1.5 | 89.0 / 0.8 / 7.5 / 2.8 |
| **v3 = v2 + lidar position (final)** | **79.8 / 0.8 / 18.0 / 1.5** | **89.0 / 0.8 / 7.5 / 2.8** |
| v3 failed + dangerous, 95 % range | 19.5 (16-24) | 10.2 (7-14) |

McNemar (cured, newly failed, p). v0 to v3: 8, 5, 0.58 and 8, 4, 0.39. Return rule 6, 3 and 5, 2; lip map 7, 7 and 4, 3; lidar 1, 1 and 0, 0. By cause, v0 to v3: off path in simulator 1 cured 6, new 0 (p 0.03); stuck in simulator 2 cured 8, new 1 (p 0.04).

**Mechanical's round-4 cart** (me4 "rec4" = S30, READY final), 200 and 400 trips: v0 83.5 / 0.0 / 15.5 / 1.0 and 88.2 / 0.8 / 8.0 / 3.0; v3 85.5 / 1.0 / 13.0 / 0.5 and 90.8 / 1.2 / 5.0 / 3.0. McNemar: 9, 3 (p 0.15) and 12, 0 (p under 0.01).

**Remaining, v3 on Q5, of 400.** Simulator 1: stuck 27, off path 20, too slow 14, wheel-speed check 10, tipped 6, stopped short 1, help 3. Simulator 2: stuck 11, too slow 10, tipped 10, off path 9, rolls away 1, help 3.

## 2. Off path: estimation or physics?
Tuning seeds, v0, same trips with the true pose fed in (test only):

| | Simulator 1, 220 | Simulator 2, 600 |
|---|---|---|
| off path, own estimate | 17 | 22 |
| off path, TRUE position and heading | 16 | 16 |

All 39 baseline off-path trips labelled (`mech.py`): 14 start in a push, 21 in a gust, 4 in neither. 34 spin faster than 1 rad/s (the monitor allows 0.4); 33 go from 0.25 to 0.5 m in under 1.5 s.
Mechanism, 10 traces (`trace.py`, 6 + 4): a 70-130 N push or 17-24 m/s gust acts behind the drive axle; the drive tyres carry half the weight and slide; the cart swings 55-125 degrees in half a second and the reference point goes 0.3-0.5 m with it. Two of six (110004, 110053) stopped at 0.41-0.47 m, then crept over the line while turning on the spot: control's, cured by the return rule.

## 3. Lidar position
The harness draws the yaml as written: place on the route, 10 m holds, outliers, gaps, delay. The controller tracks the held error as a bias, chi-square gate (9) against wheels + gyro; a bias over 0.40 m counts as a lie; never lidar alone. No change: it moved the position in 37 of 600 trips (GPS not fixed), 2.8 fixes per trip rejected. **No EKF built:** the true pose is any estimator's ceiling and gives nothing.

## 4. Gain search, both simulators together, common random numbers
Cost = failed + 3 dangerous + 0.5 help, per cent, mean of simulator 1 (150 trips) and 2 (600). Baseline 21.7. 11 candidates (6 random over 13 gains and 11 settings, 5 chosen). No gain change won (21.3 to 25.6). Best with help under 5 %: v2, 20.75.

## 5. Policies (tuning seeds, failed before-after)
- **Return to the line** (roll towards it while turning, also backwards, 0.2 m/s): 58-56 of 600. Kept.
- **Slow to 0.3 m/s after a slide:** 58-85, false alarms. Dropped.
- **Lips at 0.60 m/s from a recorded map** (route driven once by hand, lips marked, position error as the yaml; direction 3 degrees assumed): stuck 29-24 of 600 in simulator 2; 39-39 of 220 in simulator 1. Kept.
- **Also square up to 15 degrees:** stuck 29-21, 15 trips lost elsewhere. Dropped.
- **No map, speed up when the wheels lose speed:** 58-57, 39-40. Dropped.

## Limits
Reversing towards the line is blind. Check seeds served four versions and two carts. 900000+ untouched.

Files: `ctl4/` (`controller_c.py`, `run4.py`, `search.py`, `trace.py`, `mech.py`, `mcn.py`, `d/`).
