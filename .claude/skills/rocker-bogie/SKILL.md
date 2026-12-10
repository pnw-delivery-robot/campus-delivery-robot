---
name: rocker-bogie
description: Domain knowledge for the cart's six-wheel rocker-bogie suspension - geometry rules, the differential, joint stops, how it is modelled in Gazebo and what the Dec 2026 spike measured. Use before changing suspension geometry, stops, motors or the differential, or when the sim's body pitch or climbing looks wrong.
---
> **Retired by decision D-013 (2026-12-02).** The cart is now two driven wheels and two swivel casters; there is
> no rocker-bogie in `params/cart.yaml`, the simulator or the CAD. This skill is kept as the record of what the
> six-wheel design was and what its spikes measured (`docs/spikes/`). Do not apply it to the current cart.
> Its Gazebo parts (the differential plugin, `tests/drive_test.py`) are finalized at the tag `gazebo-final` and
> are history only; the simulator is Unity since D-022 and has no rocker-bogie.


# Rocker-bogie

Each side: a **rocker** pivots on the body and carries the front wheel and the bogie pivot; a
**bogie** carries the middle and rear wheels. A **differential** (bar or gears across the body)
forces right rocker angle = −left rocker angle, so the body pitches by the average of the two.
All six wheels are driven (decision D-001).

## Current numbers (params/cart.yaml v0.2, first guesses for Adrian)

- Wheels Ø150 mm at x = +250 / 0 / −250 mm, track 480 mm.
- Rocker pivot (0, 250) mm, bogie pivot (−125, 150) mm: equal static load on all six wheels when
  the centre of mass is at x = 0 (each pivot sits midway between the loads it carries).
- Stops: rocker ±10°, bogie ±15°. Set by `cad/checks.json`: past these, an inboard motor hits the
  tray (D-005). The sim used ~3° rocker and ~6° bogie on 35 mm lips.
- Motors: Pololu 37D 24 V 50:1, coaxial with each axle, inboard under the tray. Ground clearance
  56.5 mm (motor bottom).

## Geometry rules of thumb

- Equal load: rocker pivot at the midpoint between the front axle and the bogie pivot; bogie
  pivot midway between middle and rear axles. Moving the CoM forward or back breaks this.
- Obstacle height scales with wheel radius; with 12 W motors the limit here is torque, not
  geometry: about 30 mm lips at continuous torque, 35 mm at half stall (spike, sim only).
- Pivot height vs tipping: higher pivots raise the body and the CoM; check tip angles in
  `cad/checks.json`.
- Commercial sidewalk robots avoid full curbs and use curb cuts; plan routes that way.

## In Gazebo (why it is modelled this way)

The differential closes a kinematic loop, which SDF trees cannot express.

| Option | Result (spike 2026-12-01, docs/spikes/2026-12-01-rocker-differential.md) |
| --- | --- |
| `<mimic>` on DART (default engine) | refused: "does not support mimic constraints" |
| `<mimic>` on Bullet Featherstone | constraint holds but the cart stalls at 40 mm bumps |
| none | drives, but the body swings to ~28° pitch |
| **spring coupler** (chosen) | τ = −k(θL+θR) − c(ωL+ωR), k = 3000 N·m/rad, c = 20; error ≤ 0.7° |

The coupler is `cart_gazebo/plugins/rocker_differential.py`, selected by
`suspension.differential.type: coupler`. What it loses: forces inside a real differential bar,
backlash, friction. Revisit if gz-physics' DART gains mimic support.

## Before changing the suspension

1. Change `params/cart.yaml` (Adrian approves).
2. `cad run cad/src/checks.py`: the sweep must stay clean over the new stops.
3. `python tests/drive_test.py` at lips 0.015 to 0.035 with `--torque 0.56` and `1.13`; compare
   with the spike table.
4. Record the change as a decision in `log/DECISIONS.md`.

## References

- Harrington & Voorhees, "The challenges of designing the rocker-bogie suspension for the Mars
  Exploration Rover" (NASA NTRS 20040084284).
- JPL Open Source Rover docs: open-source-rover.readthedocs.io (mechanical, parts list).
