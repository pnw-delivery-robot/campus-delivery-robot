# imperfect_second: every cart imperfect (independent check)

## 1. Verdict
With every cart drawn imperfect, the as-drawn cart fails 98 % of simulated runs and the fixed cart 40 % (25 % without storm gusts and wet leaves); the fixes are worth making, and steering priority alone does most of it. The fixed cart still creeps down a 1:12 ramp after an E-stop in about half the carts, swings round if one brake relay fails on a ramp, and a push of about 35 N at 0.7 m or an 18 m/s gust is enough for 10 % failures. All of this is simulation on assumed ranges: it ranks risks, it does not prove the real cart.

**Method.** `imp.py`: my own top-view model, 3,000 carts at once (numpy, implicit tyre/gearbox friction, quasi-static wheel loads). Same controller code driven through sim_second's Drake 3D model (`drake_mc.py`) for 80 of the same draws per design, plus 164 Drake lip cases. Run: start, 20 mm-class lip, 90 deg turn of 1 m radius, commanded stop, restart, power cut, 6 s watch. `imperfections.yaml` never appeared: **every cart-imperfection range is ASSUMED by me** (list in `imp.py: draw`); world ranges from `ranges.yaml`. Took well over the 50 minutes asked.

## 2. Results
Pass lines (stated by me): off path 0.5 m; commanded stop 0.30 m; E-stop 0.60 m; rolls away = over 1 m in 6 s or still above 0.1 m/s; outline inside a 1.2 m corridor; stuck = under 0.02 m/s for 3 s or run not finished in 19 s.

**Q1. Failure rates, same 3,000 draws, 95 % interval (planar)** — `q1_failure_rates.csv`, `fig1_failure_rates.png`

| Failure | As drawn | Fixed | Drake 3D, fixed (n=80; planar on the same 80) |
|---|---|---|---|
| Off path | 82.0 % [80.6-83.3] | 19.5 % [18.1-20.9] | 28.7 (27.5) |
| Commanded stop | 0.3 % [0.2-0.6] | 0.2 % [0.1-0.4] | 0 (0) |
| E-stop distance | 29.4 % [27.8-31.1] | 7.6 % [6.7-8.6] | 10.0 (12.5) |
| Rolls away | 32.0 % [30.4-33.7] | 3.4 % [2.8-4.1] | 3.8 (6.2) |
| Stuck or too slow | 30.8 % [29.2-32.5] | 21.0 % [19.6-22.5] | **45.0 (26.2)** |
| Tips | 3.3 % [2.7-4.0] | 2.9 % [2.4-3.6] | **7.5 (1.2)** |
| Leaves corridor | 92.3 % [91.3-93.2] | 28.2 % [26.7-29.9] | 40.0 (36.2) |
| Any | 97.8 % [97.2-98.3] | 39.5 % [37.7-41.2] | 62.5 (51.2) |

Fixed cart without wet leaves and gusts over 18 m/s (n=1,640): any 24.8 % [22.7-26.9]. Per-run agreement Drake/planar 79-100 % by class (`drake_vs_planar.csv`). **The planar model is optimistic on stuck and tipping**; trust the Drake column more there.
Why as drawn is so bad (500 draws): as drawn 83 % off path; + steering priority only 19 %; + 0.55 m/s only 33 %; + command timeout only 82 %. Service speed 0.77 is 94 % of top speed, so the outer wheel cannot speed up to turn.

**Q2. One imperfection alone, others nominal, mild world; level where 10 % fail** (80 runs per level, levels x1, 2, 4, 8 of my range top, interpolated: crude; baseline 3 %)

| Imperfection | 10 % fail at about | My range top | Failure |
|---|---|---|---|
| Nudge at 0.7 m | **34 N** | 60 N | tips |
| Gust | **18 m/s** | 25 | off path, stuck |
| Caster swivel friction | **below 1.0 N.m (about 0.2)** | 1.0 | too slow |
| Battery low/cold | **about 10 V open-circuit with 0.3 ohm** | 10.5 V | too slow |
| Centre of mass forward/up | 0.07 m forward and 0.09 m up | 0.03 / 0.04 | tips |
| Position noise (0.6 s late) | 0.3 m | 0.15 | corridor |
| Lip | 37 mm (planar; Drake sticks earlier) | 30 | stuck |
| One wheel's grip | a third of the other's | 0.7 | off path |
| One motor weaker | 50 % | 20 % | stuck |
| Dropped commands | about 65 % | 15 % | timeout stops it |
| Gearbox drag high | 2.8 N.m per motor | 0.8 | stuck |
| Cargo at front-left rim | 27 kg | 5 | creep |
| Gearbox drag low | reaches 10 % only at zero drag | 0.05 | E-stop creep |

Not reached at x8: backlash 24 deg, rolling resistance 0.22, tyre size 8 %, toe 8 deg, encoder noise/missed counts 24 %, gyro bias 4 deg/s, jitter 0.2 s, trail down to 3 mm. Delay: no failures to 0.28 s; over 0.33 s my model is invalid.

**Q3. Pairs worse together** (both at x2 of range top, 80 runs; `q3_pairs.csv`): low battery + high gearbox drag 100 % (alone 40 %, 0 %; expected 38 %); low battery + late position 89 % (expected 42 %); low battery + sticky casters 100 % (60 %); sticky casters + rim cargo 69 % (38 %); low battery + rim cargo 70 % (42 %). Low battery is the common partner.

**Q4. One caster alone at a 20 mm lip** (`q4_drake.csv`, `q4_planar.csv`)

| | Rolling 0.3 / 0.55 m/s | From rest |
|---|---|---|
| Hand sum | energy to lift 0.7-1.2 J, kinetic 1.1-1.3 J: passes | push 32 N empty, 53 N with 5 kg at rear; near wheel 2.9 / 4.6 N.m (6 A gives 5.99), grip needed 0.44 / 0.71: passes on dry |
| Planar | 96/96 pass | 48/48 pass (optimistic) |
| Drake 3D | 95/96 pass | empty, grip 0.9: 12/12 pass; empty, grip 0.6: 1/12; 5 kg at rear rim: **0/24**, cart swings 80-110 deg |

Trail 15-60 mm and swivel friction 0.02-1.0 N.m change **none** of these outcomes. **Settled as far as simulation can:** rolling, one caster does not stop the cart at 20 mm (the repo's claim is not reproduced); from rest it does when loaded at the rear or on a wet surface. Hand and Drake disagree from rest loaded: real test needed.

**Q5. Braking resistor** (500 random carts per point, from 0.55 m/s; `q5_resistor.csv`, `fig2_brake_resistor.png`)

| Ohm | Stop, flat, 95th | Travel in 6 s on 1:12, median / 95th | Casters unload: random / 5 kg front rim | Peak A / W |
|---|---|---|---|---|
| 0 (short) | 0.09 m | 0.14 / 0.30 m | 7 % / **41 %** | 6.6 / 0 |
| 0.5 | 0.09 | 0.18 / 0.39 | 0.2 % / 9 % | 4.8 / 12 |
| **1.0** | 0.09 | 0.23 / 0.50 | 0 / 0.4 % | 3.8 / 14 |
| 1.5 | 0.10 | 0.26 / 0.59 | 0 / 0 | 3.1 / 14 |
| 2.0 | 0.11 | 0.30 / 0.69 | 0 / 0 | 2.6 / 14 |
| 3.0 | 0.13 | 0.39 / 0.86 | 0 / 0 | 2.0 / 12 |
| none | 1.08 | 6.0 / 10.3 | 7 % | - |

**Choose 1.0 ohm** (1.0-1.5): the lowest value that never lifts the casters; each extra ohm adds about 0.2 m of creep per 6 s. Energy per stop under 5 J per side, about 14 W for 0.2 s; motor heating negligible. Pushed by hand at 1.5 m/s with the relay closed: about 7 A, 50-85 W (hand sum): use a 25 W or bigger part. On 1:12, 51 % of carts never stop (median 2 cm/s, 95th 6.5 cm/s); a short still leaves 33 %.
One relay failed open: flat, turns 3 deg median, 18 deg 95th; on 1:12, 24 deg median, **over 45 deg in 41 % of carts**, 0.66 m travel median, 1.4 m 95th.

**Q6. Wheel-fault detector** (500 healthy + 200 per fault; `q6_detector.csv`, `fig3_fault_detector.png`)

| Wheel speed error, held | Healthy carts stopped | Dead encoder caught (delay) | Dead motor caught (delay) |
|---|---|---|---|
| 1.0 rad/s, 0.2 s | 17 % | 99.5 % (0.19 s) | 99.5 % (0.6 s) |
| **2.0 rad/s, 0.2 s** | 2.6 % | 96 % (0.19 s) | 99.5 % (0.95 s) |
| 3.0 rad/s, 0.2 s | 1.0 % | 90.5 % | 98 % (1.6 s) |
| 4.0 rad/s, 0.5 s | 0.2 % | 37.5 % | 75 % |

No setting gives zero false stops with 90 % catch. A jammed caster swivel or seized caster wheel is **not caught** by wheel speed, gyro mismatch or current (3-10 %, same as false alarms).

## 3. Findings, worst first
1. **Unsafe: the relay is not a parking brake.** Evidence Q5. Fix: 1.0 ohm, plus a chock or brake for ramps.
2. **Unsafe: one relay stuck open swings the cart on a ramp** (41 % over 45 deg). Fix: one two-pole relay for both motors, or check both at start-up.
3. **Unsafe: dead encoder without a detector: 98 % off path, median 2.8 m.** Fix: 2.0 rad/s for 0.2 s; the threshold must stay below 30 % of commanded speed, because steering priority cuts the command after the fault.
4. **Unsafe: tips from a 34 N push or with the centre of mass 7 cm forward and 9 cm up.** Fix: weigh and balance the built cart; cargo low and rearward.
5. **Stops the cart: low battery** (10 V), worst with drag, sticky casters or cargo. Fix: stop driving below about 11.5 V under load (ASSUMED line).
6. **Stops the cart: one caster at a 20 mm lip from rest, loaded or wet** (Drake).
7. **Nuisance: caster swivel friction over about 0.2 N.m** slows turns after a stop. Fix: measure the bought caster.

## 4. Only a real test can settle
Gearbox drag when back-driven (pull test); caster swivel friction and trail; one caster against a 20 mm board from rest with 5 kg at the rear; creep on a 1:12 ramp with the chosen resistor; false-stop rate of the detector on real paving.

## 5. Assumptions and limits
All imperfection ranges ASSUMED (`imp.py`). Wind area 0.15 m2 front, 0.20 side ASSUMED. Motor constants from 12 V / 84 rpm / 9.2 A / 9.18 N.m (repo). Braking torque uses the back-EMF constant; gearbox loss when back-driven is unknown. Tip = 0.2 rad of quasi-static rotation (ASSUMED). Planar lips have no impact loss. Drake leaves out toe and mass error. Drake runs: 160 mission + 164 lip, fewer than asked. "Stuck" includes too slow. Mix of dry 60 %, wet 30 %, leaves 10 % and a gust in every run are my choices. Sources: `ranges.yaml` (URLs there), `params/cart.yaml`.
