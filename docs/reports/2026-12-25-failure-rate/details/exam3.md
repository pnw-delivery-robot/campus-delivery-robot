# Exam 3: r6 as tuned, help limit 30 mm (test team; simulation only)

**Verdict.** 5 % is not met. On a prepared route r6 as tuned goes wrong on 4 of 280 trips in simulator 2, but in simulator 1 one trip in 6 does not arrive, the same as r5. All of what is left there happens in a GPS gap.

Frozen first: `exam3/FREEZE3.md`. Cart s30c as in exam 2; r6 with `slow` on, `trend` off, only the lip limit 30 mm. Seeds 910720-910999 ran once.

## Before the exam (trips 170000-170099)
Arriving, r5 then r6 as tuned, for unsurveyed, surveyed, prepared:
- Simulator 2 (of 100): 66, 75; 68, 81; 82, 100.
- Simulator 1 (of 40): 29, 29; 32, 26; 36, 35. Not better or equal. It stops at 9 surveyed lips over 30 mm that simulator 1 lets r5 cross, and loses 5 trips in GPS gaps (r5: 4).
- `slow` off by itself was worse (29 to 27; 35 to 32). No switch was changed, so 171000-171099 was not run.

## Whole trips, 375 m
280 trips in simulator 2, a random 90 in simulator 1. ok / help / failed + dangerous, per cent.

| Lips | Version | Simulator 2 | Simulator 1 | Corrected failed + dangerous | Corrected not arriving |
|---|---|---|---|---|---|
| Unsurveyed | r5 | 65.7 / 6.8 / 27.5 | 68.9 / 5.6 / 25.6 | 20.8 (12-30) | 28.7 (20-38) |
| | r6 as tuned | 76.4 / 1.1 / 22.5 | 73.3 / 8.9 / 17.8 | 15.8 (7-25) | 25.8 (16-35) |
| Surveyed positions | r5 | 75.0 / 7.1 / 17.9 | 77.8 / 6.7 / 15.6 | 12.3 (5-20) | 21.7 (14-30) |
| | r6 as tuned | 83.2 / 13.9 / 2.9 | 67.8 / 27.8 / 4.4 | 6.2 (2-11) | 25.7 (18-33) |
| **Prepared route** | r5 | 83.2 / 6.8 / 10.0 | 83.3 / 6.7 / 10.0 | 8.9 (2-16) | 17.9 (10-26) |
| | r6 as tuned | 98.6 / 0.7 / 0.7 | 83.3 / 7.8 / 8.9 | 9.6 (4-16) | 18.1 (10-26) |

Dangerous: one trip of 280 in simulator 2 in every row (tipped by a push), none in simulator 1.

**Prepared route = every lip over 20 mm wedged or avoided. That is work on the ground, not a gain of the cart.**

Not arriving, r5 to r6 as tuned (cured, new), simulator 2 then 1: unsurveyed 35, 5 and 8, 4; surveyed 36, 13 and 7, 16; prepared 43, 0 and 8, 8.

**Causes left, r6 as tuned.**
- Simulator 2, unsurveyed: stuck at a lip over 25 mm, 59 of 66. Surveyed: help at a lip over 30 mm, 37 of 47.
- Simulator 2, prepared (4 trips): help in a GPS gap 2, off path in a gap 1, tipped by a push 1.
- Simulator 1, prepared (15 of 90, all in a GPS gap): help 7, too slow 6, self-stop 1, stuck 1. Simulator 2 passes all 90.
- Simulator 1, surveyed (29): help at a lip over 30 mm 17, GPS gap 12.

## Hard 12 m test (280 paired runs)
Failed + dangerous, simulator 1 then 2: r5 15.7 % (12-20), 13.2 % (10-18); r6 as tuned 16.8 % (13-22), 14.6 % (11-19). Cured 1, new 4; cured 2, new 6 (p 0.38, 0.29).

## Is under 5 % met?
| Where | Failed + dangerous | Not arriving |
|---|---|---|
| Hard test, unsurveyed | No | No |
| Surveyed positions | Point estimates only: 2.9 % (1-6), 4.4 % (2-11) | No: 17 %, 32 % |
| Prepared route | **Simulator 2 only: 0.7 % (0-3).** Simulator 1: 8.9 % (5-17) | **Simulator 2 only: 1.4 % (1-4).** Simulator 1: 16.7 % (10-26) |

## Power cut, watched 60 s (each trip's cut stretch, run alone)
No cart rolls. Simulator 2, 280: r6 as tuned 279 ok, 1 tipped by a 79 N push; r5 the same and 1 off path. Simulator 1, 90: all ok (r5: 1 help). One prepared-route cut stretch was not run in simulator 1.

## Not as planned
- As drawn + controller_b: 17 of 280 trips run, not counted.
- The power-cut table was added to `an3.py` after the freeze (analysis only).

Lips, GPS gaps and the lip shape are unmeasured models. Tables: `exam3/tables3.txt`.
