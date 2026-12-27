# referee: one trip, one rule set, both simulators (simulation only)

**Verdict.** The gap (5.5 % failed, 0 dangerous against 22 %, 14 %) was mostly not physics: different trips, pushes and failure rules, plus a tyre-grip bug in simulator 2. On the SAME 320 carts with one specification (`referee/trip.py`), simulator 1 fails 24.7 % with 5.6 % dangerous, simulator 2 (fixed) 13.8 % and 4.4 %, Drake 25.6 % and 5.8 % on 86. Under 5 % is met in none; the dangerous part is all hard pushes, and both models tip at the same push.

## 1. What differed
| | Simulator 1 (MuJoCo) | Simulator 2 (top view) | `trip.py`, why |
|---|---|---|---|
| Path | radius 1.0-2.5 m, 10-15 m | radius 1.0 m, 7.7 m | sim 1's |
| Push, half the trips | 30-60 N, 0.3 s | 20-60-150 N, 0.1-1.0 s | yaml (150 N) |
| Gust, 30 % | 0.17 / 0.24 m2: 103 N at 25 m/s | 0.25 / 0.35 m2: 144 N | 0.17 / 0.24: the drawn outline sums to 0.23 |
| Lip | none in 30 %, else 3-20 mm | 6-13-30 mm, always | yaml 6-13-30 |
| Off path | 0.5 m | 0.5 m, and any corner 0.6 m | 0.5 m (brief) |
| Stuck, time | no progress 8 s; about 80 s | stopped 3 s; 19 s (perfect cart: 15.2) | 8 s; 1.5 x the trip at allowed speed (30-43 s) |
| Tipped | leans 30 deg | lean sum at 11.5 deg | 30 deg: by hand it falls on from 31 |
| Stops | 0.60 m; cut 1.0 m | 0.30 m; cut 0.60 m | 0.30 m; cut 1.0 m in 6 s |

Simulator 2's own 400 trips, one change at a time (failed / dangerous): as run 22.0 / 14.2; grip bug fixed 25.2 / 12.5; no corner rule 20.8 / 12.5; time limit 22.8 s 12.2 / 12.5; wind area 8.2 / 10.2; pushes 30-60 N **7.8 / 0.8**. Simulator 1 on its own specification: 4.4 %, 0 dangerous (315 trips).

## 2. Same carts, same trips (shimmed, unfixed GPS ignored)
Per cent: ok / asked for help / failed (95 % range) / dangerous. Controller_a unless said.
| Push and gust | Simulator 1 | Simulator 2, fixed | Drake |
|---|---|---|---|
| **yaml values** | 68.1 / 1.6 / **24.7** (20-30) / **5.6** (4-9) | 79.4 / 2.5 / **13.8** (10-18) / **4.4** (3-7) | 62.8 / 5.8 / 25.6 (18-36) / 5.8 (3-13), 86 trips |
| pushes 30-60 N | 78.3 / 0.6 / 20.0 / 1.1 (180 trips) | 85.0 / 2.2 / 12.5 / 0.3 | |
| **sourced frequencies** (`ranges_v3.yaml`, per trip) | 80.0 / 1.4 / 18.2 (14-24) / 0.5 (220 trips) | 89.7 / 1.6 / 8.4 (6-12) / 0.3 | |
| controller_b, yaml | 75.9 / 3.8 / 15.9 (12-20) / 4.4 | 82.2 / 5.3 / 7.8 (5-11) / 4.7 | |

Pushes off: dangerous 0.3 and 0. Gusts off changes little. Gust area 0.25 / 0.35 instead (simulator 2): 19.1 failed, 5.6 dangerous.

**Agreement, 320 trips:** same class in 246 (77 %); both not ok 52, only simulator 1 50, only simulator 2 14.
By class (simulator 1, simulator 2, both): tipped 16, 13, 12; off path 16, 15, 8; too slow 24, 21, 7; stuck 36, 8, 3.

Tips by push force x height: under 30 N.m none in either; 30-50 4 % and 3 %; 50-70 18 % and 18 %; over 70 38 % and 31 %. By hand the weight holds 32-36 N.m.

## 3. Who was wrong (hand sums), fixed in my copies
1. **Simulator 2, tyre grip.** Once a drive tyre slid, sideways grip stayed at 10 %. An 88 N gust against 118 N of grip blew a cart to 9.7 m/s; 52 of its 400 carts passed 1 m/s. Fixed: a sliding tyre's grip opposes the slip.
2. **Simulator 2, lips.** 16 of the 20 clearest disagreements: simulator 1 stuck at the lip, simulator 2 over it. By hand a caster on a skewed lip carries both casters' load and needs 101-251 % of one drive wheel's grip. Clean cart: simulator 1 stops at 20-25 mm skewed; simulator 2 passed everything. With three-wheel support and a dead blow added it stops at 30 mm square but **still passes skewed lips: not fixed.** Drake sides with simulator 1 (11 stuck, 9 at the lip).
3. **Simulator 2, tipping:** the lean's own lever added. **Simulator 1, wind:** area followed the map, not the cart; fixed.
4. Open: 2 off-path trips in simulator 1 that no hand sum explains.

## 4. What still fails, and cures tested (paired)
| Cause | Sim 1 | Sim 2 | Cure tested | Result |
|---|---|---|---|---|
| Stuck, 27 at the lip | 11.3 % | 2.5 % | rocking caster beam | failed 56 to 38 of 220 (simulator 1 only) |
| Too slow | 7.5 % | 6.6 % | yaw limit 0.6 | none: 25 to 25 of 110; 44 to 45 of 320 |
| Tipped by a push | 5.0 % | 4.1 % | drive axle 30 mm forward | dangerous 13 to 7 and 14 to 11, but failed 56 to 67 and 44 to 76: **worse overall** |
| | | | soft stop at 8 deg lean | none: dangerous 9 to 10 of 110 |

Controller_b beats controller_a in both (failed 79 to 51 and 44 to 25 of 320), mostly by not being slow. Pausing in gusts and brake on tilt: not tested.

## 5. steer_b's 12 trips that kept moving after the cut
All 12 had asked for help and were already sliding at 2-10 m/s when power was cut; the motors cannot do that (0.84 m/s): fault 1. With the fix 10 remain, with the drawn wind area 1. Not a brake fault.

## Limits
The lip verdict needs a real board test (20 mm, 25 deg off square, 0.5 m/s). A lip in every trip and the push share are assumed. Trial runs are small. Off path (5 % in both): no cure tested. Seeds 50000-50405; steer_b's 40001 re-run to trace; 900000+ untouched.

Files: `referee/` (`trip.py`, `simA.py`, `simB.py`, `drakeB.py`, `hand.py`, `d/`).
