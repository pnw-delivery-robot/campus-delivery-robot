---
name: sim-robustness
description: Domain randomization and robustness testing for the delivery cart in simulation - run hundreds of flawed carts (payload, grip, weak or dead motors, lip height, speed) in parallel, the skid-steer turning test, and the campus route drive; read which flaws break the cart. Every tool here is Gazebo's, finalized at the tag gazebo-final; the simulator is Unity since D-022 and has no robustness batch yet. Use before changing motors, wheels, suspension or mass, and when asked "how robust is it".
---

> **Gazebo, finalized (D-022).** Everything below ran in the Gazebo simulator, which is finalized at the tag
> `gazebo-final` and kept as history: nobody keeps these tools passing, and their results say nothing about
> Unity until reproduced there. Unity has no robustness batch yet. ML-Agents environment parameters
> (`docs/unity/python-bridge.md`) are where per-run randomization would go in Unity; nothing uses them for that
> yet. A Unity batch is new work with its own log entry and report.

# Robustness in simulation (domain randomization)

The idea (used by Disney Research, NVIDIA and others for learned controllers): don't test one perfect
cart, test thousands of slightly broken ones. Our cart uses classical control (diff drive, Nav2), so
we use randomization to **find which flaws break the design**, not to train a policy.

| Tool | What it does |
| --- | --- |
| `python tools/dr_batch.py --runs 200 --jobs N --seed S` | random payload, grip, motor strength (one weak/dead motor 30 % of the time), lip, speed on the test track; writes `runs/dr_<seed>/` summary + plot |
| `python tests/turn_test.py --grid` | can the cart skid-steer? yaw rate vs torque and grip |
| `python tests/campus_route_drive.py [--clutter 80 --seed 3 --lighting dusk]` | SULB → Calumet Hall on the OSM campus world |

Ranges live in `RANGES` in `tools/dr_batch.py`. Randomization reaches the model through a
`randomization:` block in a temporary copy of the params (`payload`, `wheel_friction`,
`wheel_torque_scale`), read by `tools/gen_model.py`. `params/cart.yaml` never has that block.

## Scale

- Gazebo is CPU-bound: about one run per core at a time (~10 s each on the test track). 2 cores: 200
  runs in 13 min. A 32-core lab machine: thousands per hour. Each run uses its own `GZ_PARTITION`.
- GPU-parallel training (thousands of robots on one GPU, Isaac Lab) is only worth it if we train a
  learned controller (for example curb climbing or traction control). Not planned; it would be a new
  research goal with Dr. Ni's GPUs.

## Rules

- Results are **simulation only**: rigid tyres, Coulomb friction, flat concrete, no weather.
- Report what fails and why (which factor), with the seed so it can be rerun.
- Save notable batches as a spike in `docs/spikes/` (summary.json, plot, results.jsonl) and log them.
- Known result (2026-12-01): cannot skid-steer at rated torque (RG-D7); full-width steps ≥ 30 mm fail
  23 % of the time.
