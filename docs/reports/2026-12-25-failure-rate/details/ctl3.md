# ctl3: controller_c (computer science + mechatronics, round 3). Simulation only.

**Verdict.** Goal NOT met. controller_c (controller_b plus four switches) finishes trips that used to ask for help, but plain failures do not fall: on 300 held-back trips per simulator, failed is 19.0 % (simulator 1) and 9.3 % (simulator 2), dangerous 6.7 % and 7.7 %. What is left is physical: hard pushes, lips uphill, gusts, grip.

## 1. Final check (seeds 80000-80299, paired, shimmed, unfixed GPS ignored, no lidar)
Per cent: ok / asked for help / failed / dangerous.

| Cart | Controller | Simulator 1 | Simulator 2 |
|---|---|---|---|
| as drawn, 300 | b | 71.7 / 4.3 / 16.0 / 8.0 | 76.7 / 7.7 / 8.7 / 7.0 |
| as drawn, 300 | **c** | 73.7 / 0.7 / 19.0 / 6.7 | 82.0 / 1.0 / 9.3 / 7.7 |
| paired b to c | | rescued 14, lost 8 | rescued 21, lost 5 |
| mechanical "rec" (Q5 anti-tip wheels), 150 / 300 | b | 72.7 / 4.0 / 20.0 / 3.3 | 79.0 / 6.0 / 9.3 / 5.7 |
| mechanical "rec" | c | 74.0 / 1.3 / 22.7 / 2.0 | 82.3 / 1.0 / 10.7 / 6.0 |

Size 2 (simulator 1 only, 60 trips): b 15.0 / 6.7 / 56.7 / 21.7, c 15.0 / 6.7 / 60.0 / 18.3. "rec" in simulator 2 uses mechanical's fitted lip law. Cart change with controller_c, paired: dangerous 10 to 3 of 150 and 23 to 18 of 300; failed 31 to 34 and 28 to 32.

**Remaining causes, controller_c, cart as drawn (of 300).** Simulator 1: off path 25, stuck 20 (17 at the lip, mostly on a 7-10 % up-ramp), tipped 19, too slow 6, wheel-speed check 4, other 3, help 2. Simulator 2: tipped 21, off path 12, stuck 11, too slow 5, rolls away 2, help 3.

**controller_b's published 4.4 % / 4.7 % dangerous was a mild seed block:** seeds 50000-50319 hold 16 pushes over 70 N.m, 70000-70319 hold 36, 80000-80319 hold 28.

## 2. Each idea, paired (tuning seeds 70000+; simulator 1: 160 trips, simulator 2: 320)
Failed / dangerous / help, before-after. Rows 1-4 against controller_b's logic, 5-10 against the final version.

| Idea | Simulator 1 | Simulator 2 | Kept |
|---|---|---|---|
| 1 est: rejected fixed GPS taken after 3 fixes (b: 8), wider gate when IMU and wheels disagree | 27-29 / 15-17 / 2-5 (first form; fixed after) | 32-26 / 33-31 / 13-15 | yes |
| 2 recov: heading away, slow so the turn back fits in 0.40 m (with 1) | not alone | 32-28 / 33-31 / 13-5 | yes |
| 3 soft start 0.25 m/s for 0.3 m, ramp 0.5 m/s2 | 27-27 / 15-15 / 2-6 | 32-29 / 33-33 / 13-15 | yes |
| 4 back off 0.3 m, run at 0.60 | 27-30 / 15-15 / 2-2 | 32-32 / 33-32 / 13-17 | no |
| **final: 1+2+3 + turn on the spot over 0.35 rad** | **27-29 / 15-14 / 2-1** | **32-22 / 33-32 / 13-4** | |
| 5 back off 0.2 m, spin seen by GPS | 29-31 / 14-14 / 1-1 | 22-25 / 32-32 / 4-2 | no |
| 6 same, then ask for help | 29-23 / 14-14 / 1-9 | 22-24 / 32-32 / 4-3 | no: help 5.6 % |
| 7 ground lidar, run at the lip at 0.60 | 29-29 / 14-13 / 1-2 | 22-20 / 32-34 / 4-5 | no |
| 8 brake on a shove; 9 drive with it | failed 29-53; 29-60, dangerous 14-13 | failed 22-31; 22-44, dangerous 32-32; 32-34 | no |
| 10 take every fixed GPS; hold when sliding; stronger pull | 29-30 (pull) | failed 22-28; 22-30; 22-26 | no |

Of 14 simulator 1 trips lost at the lip: lip made square by hand 4 pass; lidar run-up 3; back-off 2; casters turned square 1.

## 3. What the traces say
- **Lip (70101, 25 mm, 9.5 % up):** the cart stands with tyres spinning at 0.45 and 0.28 m/s ("wheels stopped" never fires), already turned square by the lip. Hand sum: casters need about 112 N plus 22 N for the grade; the tyres hold about 76 N. The drive wheels' own climb cuts 0.58 to 0.14-0.46 m/s before the casters arrive. Mechanical.
- **Too slow (70283, 9.2 % up, grip 0.57, casters start reversed):** asked +0.4 rad/s, the cart swings to -0.77 rad and stands 5 s: starting needs 44 N of 62 N of grip, the lighter wheel slips, then the speed law stops the inner wheel.
- **Yaw limit, hand sum:** 0.55 x 0.4 = 0.22 m/s2 sideways against about 6.5 m/s2 to tip: not why trips are slow; no change proposed.
- **Pushes:** tips do not move with any response (rows 8-9). Hand sum: rolling with a 100 N, 0.5 s push needs 2.4 m/s; 0.5 m/s absorbs 10 N.s against the yaml's 15-60 N.s.

## 4. Check for simulator tricks
14 rescued trips re-run with traces: commands never above 0.54 m/s or 0.40 rad/s, no reversing, at most 0.40 m from the line, inside the time limit once the 4 or 6 s watch is taken off. 9 end at the power cut (controller_b's trips have it too). Goal trips stop 0.14-0.24 m short (0.5 allowed), controller_b's own "done" rule.

## 5. Limits
- No CMA or gain search: switches only; controller_b's 20 gains unchanged.
- Lidar position correction not used. Ground lidar errors ASSUMED (steps 15 mm up, 85 % seen, 0.03 m + 2 %, 4 deg, 3 mm).
- Stop when tilted, pause in gusts: not run.
- Seeds 80000-80299 reused for the mechanical cart and size 2. 900000+ untouched.

Files: `ctl3/controller_c.py`, `run3.py`, `runM3.py`, `lipx.py`, `trB.py`, `d/`.
