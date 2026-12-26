# final_check: the final cart on fresh draws (simulation only)

**Verdict.** The final cart failed 20 % of 493 fresh imperfect trips, 9 % with casters shimmed and unfixed GPS ignored, 5.5 % with the operating rules on top. No run tipped, rolled away or failed to stop; every failure was the cart leaving its line or standing still. It still creeps down a ramp after an E-stop, and the wheel-speed check, if wired the way the README plans, would stop about half of all trips for no reason.

Simulation is not evidence about the real cart; rates describe my mix of conditions, not a campus day.

**Model.** Round 2's MuJoCo model (`final_check/imp.py`), updated from the live `params/cart.yaml`: body 17.10 kg, centre of mass [-0.165, 0, 0.305], rear reach -0.535, service 0.55 m/s, braking 2.2 m/s2, leads joined through 1.5 ohm. Every command passes the real `core.limit_command` (reverse 0.3, yaw limit) and is zero when older than 0.3 s; the real `core.WheelFault` watches each wheel. Fresh seeds. Time allowed 493, 400 and 242 draws, not 500 each.

## 1. Yaw limit (242 identical draws)
| Limit, rad/s | Failed | Off path / stuck | Trip time, median | Tail sideways speed, peak: median / worst 5 % of runs |
| --- | --- | --- | --- | --- |
| 0.4 | 18.2 % (13.8-23.5) | 30 / 14 | 30.1 s | 0.32 / 0.80 m/s |
| 0.6 | 17.8 % (13.5-23.1) | 30 / 13 | 29.7 s | 0.35 / 0.79 |
| 0.8 | 16.9 % (12.7-22.2) | 35 / 6 | 29.8 s | 0.36 / 0.89 |
| 1.0 | 18.2 % (13.8-23.5) | 37 / 6 + 1 self-stop | 29.7 s | 0.35 / 0.84 |

Paired against 0.4: rescued / newly failed 5/4, 6/3, 6/6. No difference in failures, 0.4 s in trip time. **Recommend 0.4.** Round 2's gain from 1.0 came from the old limiter, which clipped the turn and let the cart run wide; the new one slows the cart and keeps the curve, so a higher limit buys nothing. The commanded tail speed is 0.21 m/s at 0.4 and 0.54-0.60 at 1.0. Measured peaks above that come from bumps, gusts and pushes, which no limit removes.

## 2 and 3. Failure rates, split by danger
| Cart | Failed | Dangerous (tip, roll-away, no stop) | Nuisance | What |
| --- | --- | --- | --- | --- |
| Final | 20.3 % (17.0-24.1), 100 of 493 | 0 (0-0.8 %) | 20.3 % | 74 off path, 26 stuck |
| + casters within 0.5 mm, unfixed GPS ignored | 8.8 % (6.4-11.9), 35 of 400 | 0 (0-1.0 %) | 8.8 % | 21 off path, 14 stuck |
| + operating rules | 5.5 % (3.7-8.2), 22 of 400 | 0 (0-1.0 %) | 5.5 % | 11 off path, 10 stuck, 1 self-stop |

How modelled. Shim: the left caster's height error (caster + frame out of square) clipped to +-0.5 mm; out-of-round wheels and tilted pins stay. GPS: any position the receiver flags "not fixed" is dropped and the cart carries on by wheels and gyro at full speed; assumes the flag is honest and immediate. Rules: wind and gust capped at 12 m/s, no slippery patch (rain-wet concrete stays), resting voltage raised until 11.5 V at 8 A [assumed], pushes capped at 30 N [assumed].

Causes, final cart (failure rate with / without): unfixed GPS spell 58 % / 14 %; wet concrete 35 % / 17 %; gust 31 % / 16 %; lip of 10 mm or more 25 % / 17 %; caster 3 mm or more off 24 % / 17 %.

Danger. Largest tilt 8.7 degrees. Commanded stop: 0.17 m worst. E-stop: 0.12 m median, 0.77 m worst (line: 1.0 m). **Not counted as failure but unsafe: 13 of 58 downhill E-stops were still moving after 5 s (11 of 53 under the rules), up to 0.32 m/s.** The resistor slows the cart; it does not hold it. Off-path runs left the line at 0.52 m/s median, with nothing looking sideways: a nuisance on an open path, a danger beside a kerb or road.

## 4. Size sweep (66 of round 2's draws, same for all three)
![size](../fig_size_sweep.png)

As drawn 55 / 83 / 97 / 97 / 100 %; first fixed 6 / 21 / 53 / 71 / 97 %; final 3 / 15 / 47 / 67 / 97 % at sizes 0.5 / 1 / 1.5 / 2 / 3. Final and first fixed are not distinguishable (intervals overlap).

## 5. New problems
1. **Wheel-speed check against the monitor's command stops healthy carts.** `core.WheelFault` is not wired in (README TODO: nothing publishes wheel speeds), so today nothing notices a dead motor. Wired as the README says, 27 of 60 runs latched a stop (median 3.6 s into the trip) against 0 when compared with the driver's own target: steering priority slows the wheels more than 0.15 m/s below the command. Size depends on an assumed speed loop. Fix: compare with the target after steering priority, or widen the band, before wiring.
2. **"Stuck" is new: 26 of 493 (5 %), 1.5 % in round 2's fixed cart.** Likely cause, not traced: the limiter scales speed by limit / asked turn rate, so a cart far off heading crawls. At 0.8-1.0 these become off-path instead (14 to 6 stuck, 30 to 37 off path).
3. The 0.3 s rule paused 45 of 493 runs; all recovered.

Not checked: obstacles, sensors, reversing. Follower gains assumed. Files: `final_check/` (`imp.py`, `run.py`, `an.py`, `an.txt`, `data/`).
