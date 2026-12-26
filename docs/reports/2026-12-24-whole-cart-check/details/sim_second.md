# sim_second: how the cart moves (blind second check)

## 1. Verdict
As drawn, the cart drives straight, turns on the spot, climbs a dry 1:12 ramp loaded and does not tip at its set limits: **in simulation only, on assumed drag, grip and caster numbers**. It is not safe on a ramp yet: pressing the E-stop cuts motor power, which removes the only brake, and the cart can then roll away. Expect it to stick if stopped against a 20-30 mm lip, sooner when wet, and to swerve hard if one encoder dies.

## 2. Method and validation
**Engine: Drake 1.60.** Chosen for its physical contact stiffness and stable friction. **Third opinion:** `hand.py`, statics plus my own planar equations of motion (scipy).

Built from `cart.yaml`, `components.yaml` and the CAD source: free-swivelling casters with 40 mm trail, 12 V motor line, torque cap 4.59 N.m. A ramp's foot is not tested.

| Validation | Drake | Hand |
|---|---|---|
| Load per drive wheel / caster, N | 59.1 / 34.2 | 59.1 / 34.3 |
| Top speed, m/s | 0.819 | 0.819 (planar 0.815) |
| Coasting down 1:12, m/s2 | 0.173 | 0.178 |
| Locked slide, grip 0.3 / 0.9, m/s2 | 1.46 / -9.34 | 1.48 / -8.83 |
| Tip angle, forward / side, deg | 32.4 / 40.1 | 30.4 / 41.5 |

Tyres are rows of spheres: Drake gave discs and cylinders wrong contact directions at lip edges (`t4.py`), so every lip looked impassable.

**Sensitivity:** time step 0.5/1/2 ms, stiffness x3 and /3, damping x4 and a second solver change the turning torque and roll-away distance by 2 % or less and no lip result tried (5 cases at 0.3 m/s). Motor rotor inertia (0 to x3) changes turning torque by -8/+15 %. Controller type changes stopping distance and the encoder fault a lot (below).

## 3. Results
Grip 0.9 and empty unless stated. "sim" = Drake.

| Question | Number | Pass line | Margin | Basis |
|---|---|---|---|---|
| Straight, 5 m | 0 mm off; 1:48 cross slope 9 mm; start with casters sideways or backwards at 0.77 m/s: 0.28-0.30 m | no line given | - | sim |
| One tyre 1 % bigger | 0.26 m and 6 deg off in 5 m (sim 0.13 m) | - | needs heading correction | hand |
| Turn on the spot, worst casters | 4.1 N.m per motor, 5.1 with 5 kg; steady 0.3 | 4.59 cap; 9.18 stall | +12 %; **-10 %** (still turns, slower) | sim |
| Tail when turning on the spot | radius 0.54 m, circle 1.08 m; tail goes **0.26 m** past the cart's side line | - | nothing looks behind | CAD |
| Reversing | casters flip in 0.17-0.58 m; yaw up to 6 deg; peak 3.5 N.m | 4.59 | 24 % | sim |
| Up 1:12 | 1.26 N.m empty, 1.53 with 5 kg; 0.72 m/s loaded | 2.29 continuous (rule of thumb) | 33 % | sim |
| Start on 1:12, casters sideways | 4.3 empty; reaches the cap with 5 kg but starts | 4.59 | 6 % / none | sim |
| Commanded stop from 0.77, flat or down 1:12 | 0.12 m (0.17 m with a slower controller) | 2.5 m/s2 limit | - | sim |
| Forward tip while braking, m/s2: empty / 5 kg centre / 5 kg at front rim | flat 5.6 / 5.4 / 4.2; down 1:12: 4.8 / 4.5 / **3.3** | 2.5 | front rim only **1.33x**; the repo asks 1.5x | hand |
| Sideways tip | 29 deg slope, worst load; 5.5 m/s2 in a turn | 4.8 deg; motors reach 0.6 | 6x; 9x | both |
| Push at 0.7 m height that tips it | 41 N (9 lb) forward, 56 N sideways | none set | a person leaning can do it | hand |

**Lips** (sharp square edge, 13/20/30 mm). Rolling at 0.3, 0.5 and 0.77 m/s:
- Drive wheels (both or one) and casters (both or one) pass every case empty.
- With 5 kg, both drive wheels **stick at 30 mm, 0.3 m/s** (planar model agrees).
- A 30 mm lip met at 20 deg, one side first, sticks at 0.3 m/s.
- At grip 0.5: every 30 mm drive-wheel case sticks at 0.3; the angled lip sticks from 20 mm at 0.3 and at 30 mm at 0.5.

**Stopped against the lip, then told to go: highest lip crossed, mm** (tried 13, 20, 25, 30)

| Grip | Both drive wheels | One drive wheel | Both casters | One caster |
|---|---|---|---|---|
| 0.9 empty / 5 kg | 25 / 25 | 30 / 25 | 25 / 20 | 20 / 13 |
| 0.7 | 13 / 13 | 25 / 25 | 20 / 13 | 20 / 13 |
| 0.5 | **none / none** | 13 / 13 | 13 / 13 | 13 / **none** |

By hand, both drive wheels starting against a lip need grip 0.58, 0.77 and 1.06 for 13, 20 and 30 mm, **whatever the motor**. Stuck on one side, the cart pivots 30-100 deg.

**Grip.** 0.9, 0.5 and 0.3 all drive, turn, climb and stop. At 0.1 the cart slides back down 1:12 (1.2 m in 5 s) and cannot stop going down (2.0 m in 4 s, still moving at 0.5 m/s). By hand it needs about 0.21 to climb and 0.13 to hold.

**Motor power cut**

| Case, empty | First 2 s | 5 s |
|---|---|---|
| Flat, from 0.77 | 0.69 m, stopped | - |
| Down 1:12 from 0.77 | **1.9 m, now 1.1 m/s** | **6.0 m, 1.6 m/s** |
| Down 1:12 from rest | 0.38 m, 0.37 m/s | 2.3 m |
| Nose up, from rest | 0.16 m back, then stops | with half the drag: 1.7 m |
| Same as row 2, motors **shorted** | 0.13 m, then creeps 2 cm/s | 0.19 m |

The planar model gives 1.89 m for row 2. The slope pulls 15.5 N and my assumed drag is 10.8 N; twice that drag holds the cart. With 5 kg it can also swing round (52 deg in 5 s).

**Single failures, flat, empty.** The controller holds wheel speed only; nothing corrects heading.

| Failure | 0.3 m/s: first 2 s | 0.77 m/s: first 2 s | After a stop command |
|---|---|---|---|
| None | 0.59 m | 1.52 m | 0.03 / 0.14 m |
| Left motor dead (open wire) | 0.57 m, 4 deg left | 1.45 m, 16 deg left | stops, 0.15 m |
| Left motor dead (shorted) | 0.37 m, 51 deg left | **0.75 m, 171 deg left** | stops, 0.06 m |
| **Left encoder dead** | **1.04 m, 109 deg right, speeds up to 0.55 m/s** | 1.56 m, 8 deg right | turns 40 deg more in 4 s; **with a controller without feed-forward: 166-314 deg, not stopped** |
| Left caster wheel seized | 0.58 m, 2 deg | 1.38 m, 19 deg | stops, 0.13 m |
| Left caster swivel seized straight, told to turn 1 rad/s | turns 92 deg | **turns 12 deg instead of about 115** | stops, 0.14 m |
| Left hub slips on its shaft | 0.58 m, 2 deg | 1.50 m, 6 deg | stops 0.19 m; down 1:12, swings 88 deg |
| Left wheel comes off | 0.52 m, 13 deg, leans 9 deg | 1.16 m, 38 deg left | drags on its plate; rough estimate |

## 4. Findings, worst first
1. **Unsafe: the E-stop releases the only brake.** `design-v2.md` wires the button to cut the RoboClaw's supply; `BLOCKERS.md` lists the risk as open. Smallest fix: a relay that connects each motor's two wires together through a resistor (about 1.3 ohm, to be sized) when power drops. It still creeps: add a chock for ramps.
2. **Unsafe: a dead encoder makes that wheel run at full power**, and a stop command may not stop it. Fix: compare both encoders with the IMU's turn rate and cut both motors within about 0.2 s; bench-test it.
3. **Stops the cart: lips of 20-30 mm from a standstill, and 13 mm at grip 0.5.** More motor torque does not fix the drive-wheel cases; grip is the limit. Fix: avoid lips over 13 mm on the route, or use small wedge ramps. The repo says one caster alone stops the cart at 20 mm below 0.5 m/s; I only see that from a standstill, so this is **not settled**.
4. **Unsafe near people: the tail swings 0.26 m outside the cart's line** and no sensor looks behind. The STEP file's rearmost point is x = -0.535 m (part not identified; I assumed it is within 50 mm of the centre line), but `footprint.x_min` says -0.505. Fix: correct it; allow turning on the spot only with 0.6 m clear all round.
5. **Unsafe: cargo at the front rim.** Down a 1:12 ramp the tip limit is 3.3 m/s2, 1.33 times the braking limit. A harder stop lifted the casters 43 mm in Drake; it did not go over. Fix: keep cargo to the rear half, or brake at 2.2.
6. **Nuisance: `body.com` x is -0.159 in `cart.yaml`, but the repo's own `body_mass()` gives -0.151** (used here). Fix: regenerate.

## 5. Only a real test can settle
- Pull the unpowered cart with a luggage scale: under 15.5 N empty (19.6 N with 5 kg) means it **will** roll on 1:12.
- Unplug an encoder with the wheels off the ground, then command a stop.
- One caster against real 13, 20 and 25 mm boards, from rest and rolling, dry and wet.

## 6. Assumptions and sources
**Assumed by me:** rotor inertia 5e-6 kg.m2; rolling resistance 0.025 drive, 0.04 caster; gearbox drag 0.25 N.m (from the no-load current); swivel friction 0.05 N.m; tyre stiffness 60 and 120 kN/m; controller gains; open-frame inertias. The repo's grip and trail are guesses too.
**Not checked:** the caster's real trail (its page does not list it), what the RoboClaw does when its supply or an encoder is lost (not in the part of the manual read), frame flex, grass, gravel, rounded lips.
**Sources:** motor figures from the repo (goBILDA's page not re-read); caster https://www.zoro.com/zoro-select-plate-caster-swivel-rubber-7-516h-406p71/i/G6593890/ ; RoboClaw manual (E-stop input brakes the motors) https://www.generationrobots.com/media/roboclaw_user_manual.pdf

Files in `sim_second/`: `cartsim.py` (model), `study.py` (cases), `t1.py` (validation), `hand.py`, logs. Power-cut runs: `no_feedforward/` (no controller acts in them).
