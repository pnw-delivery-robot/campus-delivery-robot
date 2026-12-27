# Exam 2: how often does the cart go wrong with controller r6? (test team; simulation only)

**Verdict.** 5 % is not met. In the hard test 13 to 14 % of runs fail or are dangerous, the same as r5. On whole trips the frozen r6 setting almost stops failing, but in simulator 1 it stops and asks for help on about 7 trips in 10. Simulator 2 does not show this.

Frozen first: `exam2/FREEZE2.md`. Cart s30cad, anti-tip axle at x 0.216; r6 with `slow` off, `trend=1`, limit 30 mm. Seeds 910000-910719 ran once; 910720-910999 are untouched.

## A. Hard 12 m test (400 paired runs)

Per cent (95 % range); simulator 1, then 2.

| Version | ok | dangerous | failed + dangerous |
|---|---|---|---|
| As drawn 24 Dec + controller_b | 74.0, 78.0 | 5.0, 5.0 | 20.8 (17-25), 16.5 (13-20) |
| s30cad + r5 | 85.2, 85.5 | 2.8, 5.0 | 13.5 (10-17), 13.0 (10-17) |
| **s30cad + r6 final** | 82.5, 85.5 | 2.2, 4.8 | **14.0 (11-18), 12.8 (10-16)** |

- As drawn to r6 final, failed + dangerous: 43 cured, 16 new (p 0.0006); 29 and 14 (p 0.03).
- r5 to r6 final: 5 cured, 7 new; 10 and 9.
- Left: stuck 23 and 16, off path 18 and 14, tipped 4 and 14, rolls away 5 and 5. Help: 3.5 and 1.8 %.

## B. Whole trips, 375 m

300 trips in simulator 2, a random 84 of them in simulator 1. ok / help / failed, per cent; dangerous 0 everywhere.

| Lips | Version | Simulator 2 | Simulator 1 | Corrected ok | Corrected failed + dangerous |
|---|---|---|---|---|---|
| Typical, unsurveyed | r5 | 67.0 / 5.3 / 27.7 | 79.8 / 4.8 / 15.5 | 80 (69-91) | 13 (4-23) |
| | r6 final | 73.3 / 2.3 / 24.3 | 26.2 / 64.3 / 9.5 | 27 (15-39) | 8 (0-16) |
| Typical + surveyed positions | r5, line only | 74.7 / 4.7 / 20.7 | 82.1 / 4.8 / 13.1 | 82 (73-91) | 12 (4-21) |
| | r6 final | 78.7 / 17.7 / 3.7 | 25.0 / 73.8 / 1.2 | 29 (18-39) | 0.1 (0-5) |
| **Prepared route** | r5 | 87.3 / 5.7 / 7.0 | 91.7 / 4.8 / 3.6 | 87 (80-94) | 5.8 (0-11) |
| | r6 final | 95.3 / 3.3 / 1.3 | 28.6 / 70.2 / 1.2 | 26 (16-36) | 1.3 (0-4) |

**Prepared route = every lip over 20 mm wedged or avoided. That is work on the ground, not a gain of the cart.**

- r5 to r6 final, failed + dangerous (cured, new): unsurveyed 17, 7 and 6, 1; surveyed 52, 1 and 11, 1; prepared 18, 1 and 3, 1.
- The simulators disagree on 44 to 58 of r6 final's 84 trips: its corrected line is simulator 1's verdict.

**Causes left, r6 final.**
- Simulator 1: help in a GPS gap, 51 to 59 of 84 trips.
- Simulator 2, surveyed: help at a lip over the limit 45, stuck at a lip 8, help in a GPS gap 8.

**Why simulator 1 asks for help** (after the exam, development trips, 45 gap stretches without a lip): r6 as tuned 2 help calls, `slow` off 4, `trend` on 6, both together 15; simulator 2 none. The frozen pair had never run together in simulator 1; our development check ran whole trips in simulator 2 only.

## Is 5 % met?
| Where | Failed + dangerous | Not arriving (help counts) |
|---|---|---|
| Hard test | No: 13-14 % | No |
| Unsurveyed route | No: 24 %, 9.5 % | No |
| Surveyed positions, r6 final | Point estimate only: 3.7 % (2-6), 1.2 % (0-6) | No: 21 %, 75 % |
| Prepared route, r6 final | **Yes: 1.3 % (1-3), 1.2 % (0-6)** | Simulator 2 only: 4.7 % (3-8); simulator 1: 71 % |

## Extra columns
- **C. Power cut, watched 60 s, standstill required.** One cut a trip: none of 300 (simulator 2) or 84 (simulator 1) rolls, either version; no trip is worse. It rests on a working brake and grades under 4 %.
- **E. GPS lying on 5 % of stretches** (simulator 2; 254 of 300 trips meet one). Trips ok: r5 19.7 %, r6 final 39.3 %; prepared route 26.7 and 53.7 % (48-59). Drifts survived: 130 of 250, then 184 of 265. The rate is downtown Austin's: an upper bound.
- **D. Red team's forced trips** (20 carts; failed + dangerous, simulator 1 / 2). r5 and r6 final agree within 1 everywhere; the anti-tip wheels make the difference.
  - 90 N lean from behind, downhill: as drawn 20 / 20, all tipped; r6 final 3 / 19, tipped 0 / 19.
  - 100 N side knock: tipped 3 / 8, then 1 / 2.
  - 75 N side lean 18 / 8; side gust 15 / 6; 25 mm crooked lip on a climb 15 / 17; 10.5 % climb 14 / 9; control 0 / 0.

## What the numbers stand on
- Lip counts, heights and GPS gaps are unmeasured models; the lip shape across the walk is r6's assumption.
- Every stretch starts, stops and restarts the position estimate. A help call ends the trip.

## Not as planned
- Simulator 2 ends a run 8 s after the time limit, so all 300 cut stretches first came back "unfinished". They were rerun longer (`x2c.py`) and swapped into the trip without a cut.
- Lying GPS was not run in simulator 1. r6 as tuned was not examined.

Files: `exam2/` (`FREEZE2.md`, `tables2.txt`, `x2.py`, `an2.py`, `diag.py`).
