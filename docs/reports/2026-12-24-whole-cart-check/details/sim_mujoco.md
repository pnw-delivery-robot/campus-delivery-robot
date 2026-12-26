# sim_mujoco: does the cart move, in a second simulator?

## 1. Verdict
As drawn, the cart drives, turns, climbs a 1:12 ramp, brakes and reverses in simulation, on dry or damp concrete with lips up to 20 mm, and nothing grounds out. It is not an all-weather cart: with about 0.2 grip or less (snow, ice, the slicker leaves) or side gusts from about 15 m/s it leaves its path, and it does not climb 30 mm lips slowly. The most serious point is the E-stop: with motor power cut it rolls away on any ramp near 1:20 or steeper, so it needs a real brake before it goes on a ramp.

## How it was built and checked
MuJoCo 4.2. Sizes, body mass and centre of mass from `params/cart.yaml`; spread of mass from 319 solids in `whole_cart.step`; motor line from the maker (9.18 N.m stall, 84 rpm), full stall allowed; PI wheel-speed loop, 1.0 m/s2 up, 2.5 down; casters with free swivel and 40 mm trail. The repo's simulator was not used.

| Check | Simulation | By hand |
| --- | --- | --- |
| Load on driven wheels, empty / 5 kg | 115.3 / 135.8 N | 115.3 / 135.8 |
| Top speed, empty / 5 kg | 0.827 / 0.823 m/s | 0.828 / 0.823 |
| Torque per wheel up 1:12, 5 kg | 1.420 N.m | 1.416 |
| Locked-wheel slide, grip 0.2 | 1.34 to 1.36 m/s2 | 1.36 |
| Slope where it rolls, power cut, 5 kg, crr 0.025 | 0.050 | 0.047 |
| Body mass from CAD volumes, my densities, no wiring | 15.8 kg | params: 15.97 |

Every fixed test ran at four settings: 1 and 0.5 ms steps, hard and soft tyres, round and cylinder wheels. Hard cylinders gave wrong drift on the flat (an artefact), so drift uses the other three.

## 2. Results
All 5 kg cargo, grip 0.75, unless said. "Sim" = my simulation.

| Question | Number | Pass line (mine) | Margin | Basis |
| --- | --- | --- | --- | --- |
| Same, one wheel 1 % bigger, no heading correction / with | 0.9-1.0 m / 0.10 m | 0.5 m | fails / 0.4 | sim |
| Turn on the spot, 0.6 rad/s | reached 0.58; peak 4.1-4.6 N.m, steady up to 2.7 | 9.18 stall, 2.29 continuous | over the continuous guess | sim |
| Turn 1 rad/s at 0.77 m/s | reaches 0.67-0.85 | 1.0 | fails: motors at full | sim |
| Rear swing, turning on the spot | 0.54 m from axle centre | footprint file says 0.505 | -0.03 m | CAD |
| Reverse, then forward (casters flip) | 15 mm sideways at most | 0.1 m | ok | sim |
| Up 1:12 asking 0.77 m/s | 0.73 m/s, 1.42 N.m | 2.29 | 38 % | sim |
| Start on 1:12 up | works at grip 0.25; at 0.2 mostly spins | 0.45 (wet, low) | 1.8x | sim |
| Side slope 1:12, 10 m, heading hold | 0.10-0.20 m drift | 0.5 | ok | sim |
| Wheel lifts, side slope, high off-centre cargo | between 1:4 and 1:2.5 | 1:12 | 3x | sim |
| Stop from 0.77 m/s, down 1:12 | 0.12 m; grip 0.2: 0.49 m | - | - | sim |
| Tips when braking down 1:12 | needs 4.75 m/s2 | 2.5 | 1.9x | hand |
| Slammed to full reverse, down 1:12 | casters lift, pitch 3.6 deg, comes back | 30 deg | ok | sim |
| Curb ramps, incl. 1:12 gutter into 1:8 | least gap 57 mm, under the caster fork | 0 | 57 mm | sim |
| Lip 13 and 20 mm, 0.3-0.77 m/s | crossed every time, grip 0.5 and 0.75 | crossed | ok | sim |
| Lip 30 mm, both wheels | at 0.3 m/s fails in 3 of 4 settings (always at grip 0.5); at 0.5 m/s crosses | crossed | fails | sim |

The lowest part is the caster fork (65 mm, as drawn), not the drive plate (72 mm). The plate cannot catch on an edge: it sits inside the wheel's radius.

![lips](fig_lips.png)

### 900 random runs
100 per surface, each repeated at a second contact setting (same pass/fail in 91 %). 10 m with slope, side slope, a lip up and down, wind, and a 3 s gust of 12-25 m/s in 30 % of runs; failure rules were set first (top of `partB.py`). Percent failed, with 95 % interval. These rates describe my chosen mix, not a campus day.

| Surface | Simple heading hold | Better software* |
| --- | --- | --- |
| Dry concrete | 21 (14-30) | 6 (3-12) |
| Wet concrete | 13 (8-21) | 6 (3-12) |
| Dry and wet concrete, no gust (140 runs) | 10 (6-16) | 1 (0-4) |
| Dry and wet concrete, gust (60 runs) | 33 (23-46) | 18 (11-30) |
| Wet leaves | 56 (46-65) | 50 (40-60) |
| Packed snow | 75 (66-82) | 69 (59-77) |
| Ice | 95 (89-98) | 97 (92-99) |
| Dry grass / wet grass | 43 (34-53) / 55 (45-64) | 18 (12-27) / 44 (35-54) |
| Gravel | 40 (31-50) | 21 (14-30) |
| Dry, bad lips 25-50 mm | 45 (36-55); hard tyre 69 | 41 (32-51) |

*Steers back to the line; slows both wheels rather than lose the difference between them.

Strongest causes (logistic model, in-sample AUC 0.92): low grip, then uphill, gusts, lip height, speed. On concrete: lip height, gusts, uphill. Leaving the path was the usual failure. One run tipped (22 m/s tailwind, downhill, 20 mm lip), at one setting only.

![random](fig_random.png)

## 3. Findings, worst first
1. **E-stop lets go of the cart on a ramp. Unsafe.** Stopped on 1:12 with power cut it rolls 0.6 m in 2 s and 3.5-3.7 m in 5 s (1.4 m/s). From 0.77 m/s downhill: 7.7 m in 5 s, 2.3 m/s. It starts to roll at 1:25 to 1:15. `docs/design-v2.md` lists it, unsolved. Smallest fix: a contactor that shorts each motor's leads when power is cut (slows, does not hold), or a power-off brake (holds). Neither is modelled.
2. **Side wind spins it. Unsafe.** The casters give no sideways grip, so only the two front wheels resist. A 3 s side wind moves it 0.5 m or turns it 30 deg from 17-18 m/s driving on dry concrete, 15-16 on poor wet, 20-22 parked. Fix: a wind limit of about 12 m/s until tested. Area 0.24 m2 and drag 1.1 are assumed.
3. **Snow, ice, wet leaves: do not drive. Unsafe.** Half to nearly all runs fail, and software does not help.
4. **No spare motor speed for steering. Nuisance, fixed in software.** At 0.77 m/s on a low battery, uphill or over a lip, both motors are at full and the cart cannot correct. 14 no-gust concrete runs failed; with steering given priority 2 still do, with speed capped at 0.5 m/s 1 does. Fix: cap near 0.5-0.6 m/s and give steering priority.
5. **30 mm lips: stops the cart when slow.** From rest it fails from 25 mm at grip 0.75 and from 16 mm at 0.5. Fix: survey the lips; allow 20 mm; never stop with wheels against one.
6. **Bump loads can exceed the 333 N used in the strength check. Breaks later.** One wheel on a 30 mm lip at 0.77 m/s: 300-660 N; 20 mm at 0.5 m/s: 170-450 N. It depends almost wholly on tyre softness, which nobody has measured. Fix: cross lips slowly but not under 0.4 m/s; recheck shaft and plate at 660 N.
7. **One-sided lips turn it. Nuisance.** 13-20 mm at 0.77 m/s: 7-25 deg, 0.3-0.5 m sideways; at 0.5 m/s 2 deg.
8. **Footprint is 30 mm short at the back. Nuisance, could hit people.** The GPS plate reaches x = -0.535; the file says -0.505. Fix: `footprint.x_min`.
9. **Casters look underweight. Nuisance.** 0.70 kg each in the file; the drawn volumes in steel and rubber give about 1.5 kg (my estimate). The cart would be near 20.6 kg of its 22 limit. Weigh one.
10. **Grass and gravel: motors run hot. Breaks later.** About a third of runs average over 2.29 N.m, itself only a rule of thumb.

## 4. Only a real test settles
- Tyre grip and softness: drag the wheel with a luggage scale; press it on a bathroom scale.
- Roll-away: cut power on a ramp with a rope on the cart and nobody below.
- Lips of 13, 20, 30 mm at 0.3 and 0.5 m/s, loaded.
- Not modelled: caster shimmy, frame flex, shifting cargo, motor heating, how the RoboClaw really brakes and limits current.

## 5. Assumptions and sources
- Ranges: `ranges.yaml` (another reviewer's). Its sources: [tyre grip](https://hpwizard.com/tire-friction-coefficient.html) (car tyres), [rolling drag](https://pmc.ncbi.nlm.nih.gov/articles/PMC8049518), [ramps and lips](https://www.access-board.gov/prowag/technical.html), [wind](https://www.windfinder.com/windstatistics/gary_airport), [motor](https://www.gobilda.com/5204-series-yellow-jacket-planetary-gear-motor-71-2-1-ratio-80mm-length-8mm-rex-shaft-84-rpm-3-3-5v-encoder/). I did not reopen them. Grip on leaves and grass, and drag on grass and snow, are assumed there.
- Assumed by me: gear drag 0.25 N.m (from the no-load current), doubled at -25 C; rotor inertia 5e-6 kg.m2; swivel friction 0.02-0.15 N.m; wheel wear 0-3 mm; stiff caster in 10 % of runs, locked in 10 %; gust chance 30 %; front wind area 0.17 m2; tyre squash of 0 to 5 mm at rest is a guess, not data.
- Steering used the true heading, with no sensor error, so real tracking will be worse.

Files: `sim_mujoco/` (`cartsim.py` is the model, `runs.csv` the runs).
