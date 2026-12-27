# imperfect_mujoco: the cart with something wrong in every run

## 1. Verdict
With every imperfection drawn at once at the size the reviewers expect, the cart as drawn failed 84 % of 1,500 simulated trips and the fixed cart from the brief failed 28 % of the same 1,500. The fixes work mainly because 0.55 m/s leaves the motors room to steer and the shorted motor leads stop the roll-away; what remains is the cart leaving its path, and it still creeps down a ramp after an E-stop. Three cheap changes (casters shimmed level, ignore GPS that is not fixed, a higher turn-rate limit) cut the fixed cart's failures from 29 % to 11 % on fresh draws.

Simulation is not evidence about the real cart. The rates describe my mix of conditions, not a campus day.

## How it was run
MuJoCo 4.2, round 1 model extended (`imperfect_mujoco/imp.py`). Each run: 10-15 m with a 30-90 degree bend, a lip of 0-20 mm, a 1:12 to 1:20 slope in half, 0-5 kg cargo, then a commanded stop; a quarter of runs cut power on the slope instead. Failure rules, set first: tipped past 30 degrees, over 0.5 m off the path, no progress for 8 s, over 0.6 m after the stop command or still moving, over 1.0 m in 5 s after an E-stop.

24 kinds of imperfection are present in every run, drawn from `imperfections.yaml` (v2) and `ranges.yaml`. The cart steers from its own estimate of position (motor-side encoders, gyro, late 5 Hz GPS) through a link that delays and drops messages. "Size" multiplies each imperfection's distance from perfect. 9,896 runs in all (`runs.csv`).

| Check | Simulation | By hand |
| --- | --- | --- |
| Wheel loads, 5 kg, drive / caster | 68.0 / 50.4 N | 67.9 / 50.0 |
| Stop from 0.77 and 0.55 m/s | 0.118 / 0.069 m | 0.119 / 0.069 |
| Coasting 5 s down 1:12 after power cut | 7.3 m | 7.4 m |
| Creep speed on 1:12, leads joined through 1.75 ohm | 0.089 m/s | 0.090 |
| 60 draws repeated at half the time step | same pass/fail in 60 of 60, both carts | - |
| Same with hard round wheels | fixed cart fails 21 of 60, not 12 | tyre softness is unknown |

## 2. Results (every imperfection at size 1 unless said)

| Question | Number | Pass line | Margin | Basis |
| --- | --- | --- | --- | --- |
| Trips failed, as drawn | 84 % (82-86), 1,260 of 1,500 | mine: under 5 % | fails | simulation |
| Trips failed, fixed cart, same draws | 28 % (26-30), 421 of 1,500 | under 5 % | fails | simulation |
| Paired: only drawn failed / only fixed failed | 843 / 4 | - | - | simulation |
| Fixed cart, no gust and GPS fixed | 18 % (16-21) | under 5 % | fails | simulation |
| Fixed cart, perfect / half size / 1.5x / 2x / 3x | 0 / 5 / 54 / 72 / 95 % (120 draws each) | - | survives about half the expected size | simulation |
| E-stop downhill, as drawn: rolled over 1 m in 5 s | 71 % (100 of 140); median 1.75 m | 1.0 m | fails | simulation |
| E-stop downhill, fixed | 2 % (3 of 167); median 0.20 m, 90 % under 0.46 m | 1.0 m | 2x | simulation |
| Fixed cart still moving 5 s after E-stop downhill | 27 % of runs | holds | does not hold | simulation, hand |
| Commanded stop distance, worst | 0.22 m drawn, 0.17 m fixed | 0.6 m | 2.7x | simulation |
| Sideways push that tips it (3 of 3,000 runs tipped) | 59-79 N held at 0.8-0.6 m height | - | - | hand |
| Fixed cart paused by the 0.3 s command rule | 154 of 1,500 runs; 131 then finished | - | works | simulation |

![size](fig1_failure_vs_size.png)
![what](fig3_what_goes_wrong.png)

**Which kinds matter (fixed cart).** One kind alone at 3x, 40 runs each: person nudging 35 % failed (mostly tipping, at 90-180 N), wind 30 %, GPS 28 %, uneven grip 23 %, unequal motors 8 %; fifteen kinds caused none. Fitted on 500 runs with every kind at its own random size: GPS x1.67 odds per size step (1.32-2.16), unequal motors x1.52, wind x1.40, grip x1.39, bumps x1.31; the rest not distinguishable from no effect. The fit is weak (held-out AUC 0.64): failures come from combinations. Backlash, friction, delay, dropped messages, battery, encoder noise, toe, wheel size and shifting cargo did not matter alone.

![rank](../fig2_which_matter.png)

## 3. Findings, worst first
1. **As drawn, it cannot steer at its service speed. Stops the cart.** At 0.77 m/s the motors were at their limit over 30 % of the trip in 94 % of runs, so any pull to one side went uncorrected; 76 % of trips left the path. Even the perfect cart failed 27 % (all E-stop roll-aways). Fix: the brief's 0.55 m/s and steering priority; confirmed here.
2. **The fixed cart slows on a ramp but does not hold. Unsafe.** After an E-stop downhill it travelled 0.20 m (median) but was still creeping in 27 % of runs; by hand 0.09 m/s on 1:12 forever. Fix: a brake that holds, or wheel chocks as the rule on ramps.
3. **Caster height decides whether a drive wheel grips. Stops the cart.** The frame is stiff and nothing is sprung, so the cart sits on three wheels. Fixed cart, no gust, GPS fixed: 28 % failed (112 of 406) when one caster sat 3 mm or more off, 8 % (24 of 301) under 1.5 mm. In 40 failed runs replayed, level casters rescued 15, casters starting in line 10. Fix: washers under the caster plates until the cart does not rock on a flat floor.
4. **GPS that loses its fix walks the cart off the path. Unsafe.** 59 % failed in runs with a 10 s unfixed spell against 22 % without. Fix: ignore positions flagged not fixed and carry on by wheels and gyro, slowly.
5. **Gusts and pushes. Unsafe.** 37 % failed with a 12-25 m/s gust against 24 % without. A held sideways push of 59-79 N high on the mast tips it (hand).
6. **Two of the brief's fixes can fight. Nuisance.** When I applied steering priority to motor duty only, the wheel-speed alarm saw the slowed wheels as a fault: 3-4 of 10 trial runs stopped themselves, 0 of 24 once priority lowered the speed target. Alarm level 0.2 m/s is my assumption.
7. **Speed-loop rate against backlash. Breaks later.** With the loop at 100 Hz the same gain buzzed across 1.5-2.3 degrees of backlash and held the motors at full; at 333 Hz it did not. Rotor inertia and gains are assumed, so tune on the real gearbox.

**Cheapest change, tested on 237 fresh draws (fixed cart 29 %, 23-35):**

| Change | Failed | Rescued / newly failed |
| --- | --- | --- |
| Casters shimmed to about a quarter of the height error | 19 % (15-24) | 27 / 4 |
| Turn-rate limit 0.6 to 1.0 rad/s | 22 % (18-28) | 15 / 0 |
| Ignore GPS not fixed | 24 % (19-30) | 11 / 1 |
| All three | 11 % (8-16) | 43 / 2 |
| Rear casters on a centre pivot, +-4 degrees | 25 % (20-31) | 21 / 13: not worth it as modelled |

The changes were picked from the main runs and a 40-run probe, then tested on unused draws. Seven variants were compared, so the best looks a little better than it is.

## 4. Only a real test settles
- Rock test: cart on a flat floor, press each corner; shim until no wheel lifts. Then weigh each drive wheel on a bathroom scale.
- Tyre softness and grip (hard tyres nearly doubled failures here).
- E-stop on a 1:12 ramp with a rope: how far, and does it creep.
- What the receiver reports when the fix is lost beside buildings.
- Push the mast sideways with a luggage scale until a wheel lifts.

## 5. Assumptions, sources, what is left out
- Ranges: `imperfections.yaml` v2 and `ranges.yaml`, both other reviewers' and mostly assumed; their URLs were not reopened (motor: https://www.gobilda.com/content/spec_sheets/5204-8002-0071_spec_sheet.pdf; RTK: https://pmc.ncbi.nlm.nih.gov/articles/PMC8001986; lips and ramps: https://www.access-board.gov/prowag/technical.html).
- Nudge: the task's 30-60 N for 0.3 s, not the file's 20-150 N for up to 1 s.
- Assumed by me: path follower and speed-loop gains, alarm level, GPS 0.05-0.4 s late, comms gap in 15 % of runs, gust in 30 %, nudge in 50 %, unfixed spell of 10 s, loose-wheel play 0-2 degrees, wind areas 0.17 and 0.24 m2, a uniform slope instead of a shaped kerb ramp.
- Frame flex is a twist joint between the drive axle and the caster pair; above 12,000 N.m/rad it is rigid, which is most of the file's range.
- Left out: tyre squash and side-slip, extra starting friction, motor heating, brown-out, mast vibration, frame bending, metre-size GPS errors beside buildings, lidar and camera, obstacles, and the mast, collar, strap and lid fixes.
- Motor torque rms passed the 2.29 N.m guess in 24 % of fixed-cart runs, but my speed loop's encoder noise inflates it, so it is not ranked.

Files: `imperfect_mujoco/` (`imp.py` model, `run.py` runner, `runs.csv`, `rank.txt`, `checks.txt`, `analyse_main.txt`, three figures).
