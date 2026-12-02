# Spike: rocker-bogie differential in Gazebo Harmonic

> **SUPERSEDED CART (2026-12-02).** This report was made with the six-wheel rocker-bogie cart, which decision
> D-013 replaced with two driven wheels and two casters. The method and the campus world still apply; the
> cart numbers do not. Current results: `docs/reports/2026-12-02-cart-v2/` and `docs/reports/2026-12-03-iteration/`.

**Date:** 2026-12-01 · **Result:** works, with a spring coupler on the default DART engine · **Simulation only**

## Question

The rocker-bogie's differential (the bar or gear across the body that makes the right rocker turn opposite the
left one) closes a kinematic loop. URDF and SDF trees cannot express it. Can Gazebo Harmonic simulate it well
enough for perception and drive work?

## What was tried

| Approach | Engine | Result |
| --- | --- | --- |
| `<mimic>` constraint, right = −1 × left | DART (default) | **Refused.** Log: "the chosen physics engine does not support mimic constraints, so no constraint will be created." The body then pitches freely, up to the 25° joint limits |
| `<mimic>` constraint | Bullet Featherstone | Constraint holds (0.0° error), but the cart **stalls at a 40 mm bump even at full stall torque**, and also without the mimic. Bullet's wheel contacts are the problem |
| No differential (control) | DART | Drives everything, but the body pitches up to 28° |
| **Spring coupler**: τ = −k(θL + θR) − c(ωL + ωR), applied to both rocker joints, k = 3000 N·m/rad, c = 20 N·m·s/rad | DART | **Chosen.** Differential error ≤ 0.7°. Body pitch stays within 6° over the obstacles and equals the ramp angle on the ramp |

The coupler lives in `cart_gazebo/plugins/rocker_differential.py` (a Gazebo Python system) and is selected with
`suspension.differential.type: coupler` in `params/cart.yaml`.

![Body pitch with and without the differential](2026-12-01-differential-pitch.png)

## What the cart can climb (sim)

Test track: a bump under the left wheels only, a full-width step up and down, a 1:12 ramp. 30 kg cart,
150 mm wheels, six driven wheels, DART, 1 ms step. Per-wheel torque cap varied.

| Wheel torque cap | What it represents | Largest lip passed | First lip that stalled |
| --- | --- | --- | --- |
| 0.56 N·m | Pololu's continuous-load guidance, 25 % of stall | 30 mm | not tested above 30 mm |
| 1.13 N·m | Half stall, the motor's peak-power point. Sim default | 35 mm | 37.5 mm |
| 2.26 N·m | Full stall. Not sustainable, will damage the gearbox | 45 mm | 50 mm |

The 1:12 ramp passed at every torque cap. Average speed with a 0.6 m/s command: 0.52–0.58 m/s.

**Planning number: about 30 mm lips.** The components doc's "about 40 mm" was too optimistic and has been corrected.

## What we lose with the coupler

- It is a stiff spring, not a rigid link: the differential can stretch by up to about 0.7° under load.
- Forces inside a real differential bar (useful for Adrian's sizing) are not modelled. The coupler torque is a
  rough proxy.
- Backlash and friction in the real differential are not modelled.

None of these affect perception work. Revisit if a future gz-physics/DART release supports mimic constraints
(a DART fix for mimic tracking landed upstream in late 2025, not in the conda build used here).

## Reproduce

```bash
python tests/drive_test.py --lip 0.035 --torque 1.13              # coupler (default)
python tests/drive_test.py --lip 0.035 --torque 1.13 --differential none
python tests/drive_test.py --lip 0.04  --torque 1.13 --engine bullet --differential mimic
```

Raw results: `runs/*.json` and two `*.csv` time series.

Versions: gz-sim 8.10.0, gz-physics 7.5.0, dartsim 6.19.5, ros_gz_bridge 1.0.24 (RoboStack, linux-64).
