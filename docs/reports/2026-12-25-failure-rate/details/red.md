# Red team: how the failure test can mislead (simulation and hand sums only)

**Verdict.** The controller does not peek and no trip was dropped. But the test cannot see a dead brake, leaves out whole kinds of trouble, and the new wheel check is slower than the old one on a reversed encoder. Worst believable: a lean, a shove, a tall crooked lip. Cart S30, r5, seeds 130000-133199, 8-130 trips a test.

## 1. Leaks and blind spots
| Finding | Status |
|---|---|
| **"Rolls away" misses a dead brake.** Brake 0, cut on 8.3 % down: 28 of 28 pass (20 simulator 2, 8 simulator 1); the resistors slow the roll and the watch ends at 6 s. Watched 30 s: 1 of 8 fails | proven |
| **GPS never lies.** The yaml's near-building error (1-16 m) is never drawn. "Fixed" but 1 m wrong for 10 s: ok 84 to 3 of 100, help 3 to 89, off path 5, not stopped 3. The third rejected fix is believed | proven |
| Never drawn: long RTK outage, power dip, starting friction, leaves or snow under both wheels. Simulator 2 has no bumps or wheel check, and its lip only goes up | proven (code) |
| Brake is always exactly 2.0 N.m after 0.5 s; electrical says up to 1.7 s. Tried 1.7 s, 0.8 N.m, one brake dead: all 120 hold, worst 0.42 m | proven, harmless |
| Half the trips end at a power cut and count as ok. Without cuts: failed 12.3 to 14.6 % (3 of 130 changed) | proven, small |
| NaN after a cut or stop counts as **ok**. None in 2,400 stored trips | proven, dormant |
| Lip map and lidar carry errors, not truth; both off: 4 new bad, 1 cured of 100 | proven, small |

**Anti-tip wheels, simulator 2.** Front support is drawn 0.277 m wide each side, really 0.17. Corrected (with a softer hit), a diagonal 90 N lean tips 20 of 20, not 18. Straight from behind it is harsher than simulator 1: 16 tips against 1. **Open: real tip test.**

**Worse than reality:** a push in half the trips (sourced guess about 4 %), a lip in every trip.

## 2. Worst believable trips (`red/forced_cases.json`, 20 carts each)
Bad = failed + dangerous (dangerous).
| Trip | Sim 1 | Sim 2 | How likely |
|---|---|---|---|
| 90 N lean from behind, 1 s, 4.5 % down | 1 (0) | 15 (15) | 1 in 1,000-3,000, guess |
| 100 N knock from the side, 0.35 s | 2 (0) | 3 (2) | 1 in 1,000, guess |
| 75 N lean from the side, 1 s | 18 (0) | 10 (1) | 1 in 1,000, guess |
| 25 mm lip, 25 deg crooked, 5 % climb | 18 (0) | 20 (0) | every trip if on the route; unsurveyed |
| 16 mm lip, 30 deg, 5 % climb, weak motors, low battery | 10 (0) | 5 (0) | cold days, if it exists |
| 10.5 % climb, 5 kg, weak motors | 17 (0) | 15 (0) | near never here |
| 21 m/s side gust, 3 s | 17 (0) | 6 (0) | 3 in 1,000 at a bad corner, else under 1 in 10,000 |
| Power cut, 4.5 % down, 23 m/s gust | 5 (5) | 1 (1) | rarer still |
| Control: 13 mm lip, 40 N bump | 0 | 1 (0) | common |

Smallest found (simulator 2): an ordinary cart tips from 96 N for 0.35 s at 0.71 m, sideways.

## 3. Missing, by harm x chance (my judgement)
1. Person, child or dog steps in front, also in the dark: bench stop test with a dummy; attendant.
2. Child sits or hangs on it: rule, plus a tip test.
3. Wheel off the walk edge, stairs (0.49 m off the line counts as fine): simulate the edge; no route beside stairs.
4. Loose hub, invisible to the motor-side encoder: bench test, daily tug.
5. Wet leaves, snow, ice: rule, do not run.
6. Cable pulled: bench test every plug.

## 4. Wheel check (r5 proposal)
| Fault | Within 0.30 s | Worst |
|---|---|---|
| Shorted transistor | 35 of 40 | 0.85 s |
| Reversed encoder | **20 of 30; old rule 30** | **2.2 s; old 0.29** |
| Dead encoder | 22 of 30 | 1.8 s |

- None missed for good. Likely cause of the slow catch: the 2 s "too fast" wait.
- **It only asks for zero speed.** With a reversed encoder 24 of 30 then ended "not stopped" or off path (old rule also 24). It must open motor power.
- Current stuck at 0: false stop in 36 of 40, safe. Stuck at its last value: not run.
- It samples 333 times a second, not the 100 its note says. At 20 Hz, 2 samples: 26 of 29, 1 false alarm in 40.

## 5. For the test team
Watch cuts 60 s and require standstill; NaN = failed; draw brake torque, delay and a lying GPS; run `run_forced.py A|B 20` every round.
