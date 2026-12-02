# Spike: domain randomization on the test track, and can the cart turn? (2026-12-01)

> **SUPERSEDED CART (2026-12-02).** This report was made with the six-wheel rocker-bogie cart, which decision
> D-013 replaced with two driven wheels and two casters. The method and the campus world still apply; the
> cart numbers do not. Current results: `docs/reports/2026-12-02-cart-v2/` and `docs/reports/2026-12-03-iteration/`.

**Simulation only.** DART contact model, Coulomb friction, rigid tyres, flat concrete. Use these results
to see which flaws matter, not as performance numbers for the real cart.

## 1. 200 flawed carts on the test track

`python tools/dr_batch.py --runs 200 --jobs 2 --seed 1` (≈ 10 s per run headless; 2 cores, 13 min).
Each run draws: payload 0–5 kg anywhere in the tub, tyre grip 0.35–1.0, motor torque 0.56–1.13 N·m
(continuous rating to half stall) with ±15 % per motor, a 30 % chance that one motor is weak or dead
(0–50 %), lip height 15–35 mm, commanded speed 0.4–1.0 m/s.

| Result | Value |
| --- | --- |
| Finished the course (bump, step, 1:12 ramp) | **93 %** (186 / 200) |
| Passed the one-sided bump | 99.5 % |
| Passed the full-width step | 93.5 % |
| Finished, lip 15–30 mm | 96–100 % per 5 mm bin |
| Finished, lip 30–35 mm | **77 %** |
| Finished, motor torque 0.56–0.75 N·m | 87 % |
| Finished, payload 0–2.5 vs 2.5–5 kg | 95 % vs 91 % |

What fails: 12 of the 14 stops are the front wheels stuck at the face of the **full-width step**: 11 of
them at lips of 29–35 mm, the twelfth at 27 mm with a dead middle motor on low grip. Ten of the twelve had
motor torque below 0.85 N·m; the other two had a dead front motor. Grip barely mattered in this range.
The last two: one stall on the ramp (run 44, unexplained, worth a look) and one at the 33 mm bump.
![summary](summary.png)

Data: `results.jsonl` (every run's draw and result), `summary.json`; turning: `turn_grid.jsonl`.

## 2. The cart cannot skid-steer at rated torque

Found while driving the campus route: the cart would not turn. `tests/turn_test.py --grid`, flat ground,
2 s of settling then 8 s of commands:

| Torque per wheel | Grip | Turn in place (w = 0.8) | Arc (v = 0.6, w = 0.4) |
| --- | --- | --- | --- |
| 0.56 N·m (continuous) | 0.5 / 0.9 | 0 rad/s | straight line, no turn |
| 1.13 N·m (half stall) | 0.5 / 0.9 | 0 rad/s | straight line, no turn |
| 2.26 N·m (stall) | 0.5 | 0.54 rad/s (68 %) | 68 % of the commanded yaw rate |
| 2.26 N·m (stall) | 0.9 | 0.22 rad/s (28 %) | 37 % |

A hand check agrees. To turn, the four corner tyres must scrub sideways: about
4 × μ·N × 0.25 m = 24 N·m (μ = 0.5) to 44 N·m (μ = 0.9) of resisting moment, with N ≈ 49 N per wheel.
Six motors at 1.13 N·m through 75 mm wheels give 6 × 15 N × 0.24 m ≈ 22 N·m. The wheelbase (0.50 m)
is longer than the track (0.48 m), which makes skid steering hard.

Real tyres scrub more easily than this rigid model, so the real cart may turn a little, but the margin is
not there. **This needs a design decision** (new research goal RG-D7): corner steering on the four outer
wheels (what NASA's rovers and the JPL Open Source Rover do), stronger or higher-ratio motors, a shorter
wheelbase or wider track, or middle wheels set slightly lower so the corners unload when turning.
A cheap real test settles it: one assembled side, a luggage scale, and the motor on a bench supply.

## 3. SULB → Calumet Hall on the campus world

`python tests/campus_route_drive.py --clutter 80 --seed 3 --torque 2.26 --grip 0.5`: OpenStreetMap
campus, 80 random benches/bins/poles/trees beside the walkways, pure pursuit on ground-truth pose
(no Nav2 yet). **What-if run at stall torque**, because at rated torque the cart can't turn (part 2).

| Result | Value |
| --- | --- |
| Reached Calumet Hall | yes |
| Route length / driven | 275.7 m / 273.7 m |
| Sim time, average speed | 310 s, 0.89 m/s |
| Cross-track error, mean / max | 0.10 m / 0.66 m |

So the world, the route graph and the cart work together; the drivetrain is what has to change.
Data: `campus_route_drive.json`. Map: `docs/img/pnw_hammond_map.png`.
