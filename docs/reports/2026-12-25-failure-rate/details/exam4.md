# Exam 4: controller r7 (test team; simulation only)

**Verdict.** r7 beats r5 and the cart as drawn, but under 5 % holds in both simulators nowhere. Prepared route: simulator 2 loses 8 of 300 trips; simulator 1 loses 17 of 120, 13 asking for help in a GPS gap. r7's "59 of 60 arrive" is not repeated: 103 of 120.

Frozen first: `exam4/FREEZE4.md`. Seeds 920000-920999, unused before (grep), ran once. No tuning.

## Code review, r7 against r6 (reported, not fixed)
- **Truth: not read.** Simulators and failure lines are as in exam 3.
- **Simulator-specific constants.** The blind bounds are fitted to the true error in simulator 1; the re-lock gate to its creeping fix.
- **Blind driving.** It stands only after 7.4 m blind (r6: 4.2 m), full speed to 6.3 m. The bound counts metres only: no time, bend or slip term; r6's "never done blind after slip" rule is off; the allowance restarts at every re-lock.

## Whole trips, 375 m: ok/help/failed, per cent (none dangerous)
300 trips in simulator 2, a random 120 in simulator 1. r5, simulator 2 only: 63.7/6.3/30.0, 76.3/5.3/18.3, 87.0/5.7/7.3.

| Lips | Version | Simulator 2 | Simulator 1 | Corrected failed | Corrected not arriving |
|---|---|---|---|---|---|
| Unsurveyed | as drawn | 67.3/1.0/31.7 | 56.7/12.5/30.8 | 28 (19-37) | 40 (31-50) |
| | r7 | 73.7/0.7/25.7 | 68.3/10.0/21.7 | 22 (14-29) | 32 (24-40) |
| Surveyed positions | as drawn | 80.7/0.3/19.0 | 65.8/14.2/20.0 | 18 (10-26) | 32 (23-41) |
| | r7 | 83.0/14.7/2.3 | 72.5/24.2/3.3 | 4.8 (1-8) | 29 (21-36) |
| **Prepared route** | as drawn | 94.7/0.3/5.0 | 73.3/13.3/13.3 | 14 (8-21) | 27 (19-35) |
| | r7 | 97.3/0.3/2.3 | 85.8/10.8/3.3 | 4.0 (0-8) | 15 (9-22) |

**Prepared route = every lip over 20 mm wedged or avoided: a route condition, not a gain of the cart.**

- Prepared, not arriving, cured and new. As drawn to r7: 12, 4 (simulator 2); 28, 13 (simulator 1). r5 to r7, simulator 2: 35, 4.
- **Causes left, r7, prepared.** Simulator 2 (8): off path in a GPS gap 4, off path 2, help in a gap 1, stopped short 1. Simulator 1 (17): help in a gap 13, four single failures.

**Largest true distance off the path, r7.** A run ends as failed at 0.5 m. Prepared route: 4 stretches crossed it in simulator 2, 1 in simulator 1 (as drawn: 12, 8). Largest in a gap stretch that passed: 0.47 m and 0.38 m.

## Hard 12 m test (400 paired)
Failed + dangerous, simulator 1 then 2: as drawn 22.2 % (18-27), 17.8 % (14-22); r7 15.8 % (13-20), 11.2 % (9-15). Cured 38, new 12; cured 34, new 8.

## Red team's forced cases, r7: bad of 20 (dangerous), simulator 1 then 2
Lean from behind 7 (2), 18 (18). Lean from the side 16, 6. Side gust 14, 2. Power cut in a gust 5 (5), 3 (3). Crooked 25 mm lip on a climb 15, 18. Steep climb 12, 11. Control 0, 0. Much as r5.

## Extra columns (prepared route)
- **GPS lies on 5 % of stretches.** Arriving, r5 then r7: 16, 37 of 100 (simulator 2); 5, 7 of 30 (simulator 1). Failed stays 39 and 40 of 100; 23 r7 trips left the path.
- **Gap length, r7, 60 trips.** Arriving, simulator 2 then 1: 5 s 60, 60; 10 s 60, 58; 20 s 10, 4; 40 s 4, 3. The rest ask for help; at most 1 fails. **Every other number assumes 10 s gaps.**

## Is under 5 % met?
| Where | Failed + dangerous | Not arriving |
|---|---|---|
| Hard test; unsurveyed | No | No |
| Surveyed positions | Simulator 2 only: 2.3 % (1-5). Simulator 1: 3.3 % (1-8) | No: 17 %, 28 % |
| Prepared route | Simulator 2 only: 2.3 % (1-5). Simulator 1: 3.3 % (1-8) | No: 2.7 % (1.4-5.2), 14.2 % (9-22) |

**Not as planned.** r5 in simulator 1 dropped for time (9 of 120 trips, not counted).

Lips, GPS gaps and lies are unmeasured models. Tables: `exam4/tables4.txt`.
