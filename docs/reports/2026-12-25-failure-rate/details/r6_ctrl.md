# r6: can software cure lips and GPS gaps? (control + perception; simulation only)

**Verdict.** GPS gaps: yes. Lips: no, software only turns "stuck" into an honest stop. Development trips, cart s30cad; per cent ok / help / failed (dangerous 0):

| Whole trips | Simulator 2, 300 | Simulator 1, random 60 |
|---|---|---|
| r5 | 68.0 / 4.0 / 28.0 | 65.0 / 3.3 / 31.7 |
| r6, GPS changes only | 75.0 / 0.3 / 24.7 | not run |
| **r6 + surveyed lips** | **76.3 / 22.0 / 1.7** | **61.7 / 35.0 / 3.3** |

- McNemar against r5, trips not ok (cured, new, p): GPS only 23, 2, under 0.0001; with survey 42, 17, 0.0015 (simulator 2) and 6, 8, 0.79 (simulator 1).
- Failed only: 80 cured, 1 new; 18 and 1.
- **The simulators disagree on arrivals.** On the same 60 trips r6 arrives 41 and 37 times, r5 31 and 39: simulator 1 lets r5 over lips where simulator 2 stops it.

## 1. GPS gaps
**What fails (15 r5 traces, `tr6.py`).** r5's heading correction is cancelled by the mast standing 0.48 m behind the axle, so the starting heading error (0.2 to 3.6 degrees) never shrinks. Blind for 16.5 s (10 s gap, then a 6 s wait), 8 m, the cart drifts 0.25 to 0.5 m while its estimate says zero. Then the third rejected fix is believed: over 0.42 m it asks for help; over 0.5 m it was already off path.

**All 1,547 gap stretches of the 300 trips** (lips under 25 mm): 39 not ok (2.5 %) to 3 (0.19 %); cured 36, new 0.

Switches, 400 gap stretches, not ok and seconds a stretch:
- r5: 14, 28.3.
- Heading and wheel scale fitted to the GPS track at the antenna: 2, 28.3. **This does the curing.**
- Standing to wait for a settled fix, no fit: 3, 29.9.
- All switches: 1, 30.9. Slowing only costs (2 simulator-1 trips "too slow"): turn `slow` off.
- Walk edge added (errors assumed; CurbScan gives only "over 90 % detected within 14 m", for kerbs): 1.
- **Waiting 60 s is not testable:** 8 s standing is "stuck" in the frozen rules, so r6 asks after 6.8 s. Gaps here are always 10 s; longer ones end in help.

## 2. Lips
Policy: line through the lowest place inside the margins, crossed square; over 27 mm: stop, ask.

**Shape across the walk is ASSUMED; no survey found.** Width 1.5 to 2.4 m, cart 0.56 m + 0.30 m margins; 30 % one-sided (frozen draw), the rest fall 0-50-100 % over the half width.
- A place under 25 mm exists for **45 %** of lips over 27 mm: 9 % on walks under 1.8 m, 64 % over 2.1 m.
- Lips over 30 mm (128): r5 not ok 94; r6 ok 53, help 75. Under 25 mm (1,263) both pass: 7 and 1 not ok.
- **Arriving against the share of over-limit lips with a passable place:** none 57.3 %, a quarter 63.6, half 71.6, three quarters 81.7, all 95.7. The rest ask for help.
- **27 mm was set blind and is too low:** r5 fails 2 of 70 lips of 27 to 30 mm. Limit 30, chosen afterwards: 84.3 / 13.7 / 2.0.
- Lidar alone (assumed: seen 50 to 90 %, height error 5 mm): 61.0 / 35.3 / 3.7, below r5 from false "too high".

## 3. Extra column: "fixed" GPS that lies
In no number above: jump 0.5 to 2 m or drift 0.02 to 0.10 m/s, 5 to 20 s. Rate: 2.4 % of epochs wrongly fixed in downtown Austin (Humphreys et al. 2020), about 5 % of stretches; a campus should be lower.
- Trips ok, simulator 2, r5 to r6: 18.0 to 33.3 % at 5 % of stretches; 59.8 to 69.5 at 0.5 %.
- Jumps (268 stretches): ok 35 to 192.
- **Drifts (304): 137 to 139, not cured;** r6 re-locks onto a creeping fix. Proposed `trend=1` (off above): 208, at 3 extra helps in 400 honest gaps.
- False alarms on honest stretches: 5.6 %, one not ok.

## 4. Hard 12 m test (seeds 140000-140399)
Failed + dangerous 12.3 to 12.0 % (7 cured, 6 new) and 11.5 to 12.2 % (2, 5; p 0.45). Dangerous unchanged.

## 5. What could be wrong
- Every stretch restarts the estimate; a real trip keeps it.
- The lip gain rests on an assumed shape and on which simulator's lip law is right.
- Tuned on trips 141000-141299, checked on 140400-140699; limit 30 and `trend` came after.

**Drop-in:** `r6_ctrl/frozen/run_exam.py --ctrl r6` (`controller_r6.py`, each change a switch); `tb.py --arm typical+pol=survey`; tables in `r6_ctrl/tables.txt`.
