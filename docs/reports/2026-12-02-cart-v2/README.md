# Cart v2 rebuilt in simulation and CAD (2026-12-02)

**Simulation only.** Nothing here was measured on a real cart, and no part is bought.
Decisions: D-013 (the bare-bones cart) and D-014 (details settled while building it, manual driving).
Design: `docs/design-v2.md`. Why this base and these motors: `docs/reports/2026-12-02-base-sizing/`.

## What was rebuilt

`params/cart.yaml` v0.3 (two driven 200 mm wheels in front, two 150 mm swivel casters behind, open frame,
bucket, rear mast; base_link under the drive axle), `tools/gen_model.py`, the CAD (`cad/src/frame.py`,
`caster.py`, `cart.py`, checks, exports, meshes, renders), `params/components.yaml` and
`tools/placement_eval.py`, and every test that assumed six wheels. The what-if cart (stall torque, low grip)
is gone: every result below is the cart of `params/cart.yaml` at its default torque limit, half of stall
(4.59 N·m per wheel), grip 0.9, unless a row says otherwise.

## Results

| Test | Result | File |
| --- | --- | --- |
| Turning (`tests/turn_test.py --grid`) | 100 % of the commanded yaw rate in all 8 cases: a turn on the spot and an arc, at 25 % and 50 % of stall, grip 0.5 and 0.9 | `turn_grid.jsonl` |
| Obstacle track, 30 mm lips, 0.6 m/s (`tests/drive_test.py --lip 0.03`) | one-sided lip, full-width step and 1:12 ramp all passed; pushed 0.09 m sideways; roll 3.6° on the one-sided lip | `drive_lip30.json` |
| Same track, 20 mm lips, torque at 25 % of stall | passed | `drive_lip20_quarter_stall.json` |
| Same track, 30 mm lips, **0.3 m/s** | **stopped at the one-sided lip**: the caster on that side cannot be pulled over it without a run-up | `drive_lip30_slow.json` |
| Braking and tipping (`tests/brake_tip_test.py`) | from 0.85 m/s at 2.5 m/s²: stops in 0.18 to 0.25 m, no caster lift, on the flat and down a 1:12 ramp, empty, with 5 kg, and with 5 kg at the bucket rim. What-if at stall torque: 4.9 m/s² reached downhill with the load at the rim, nose 0.2° down; the hand estimate for that case is 4.7 m/s² | `brake_tip.json` |
| Campus curbs and ramps (`tests/campus_curb_test.py`) | 6 of 6: four 15 cm curbs stop the cart, two curb ramps let it up | `curbs.json` |
| Curb sensing (`tests/campus_drop_test.py`, with perception) | 4 of 4: stopped with the front of the driven tyres 0.40 and 0.41 m before two curb edges; drove down two ramps at reduced speed | `drop_test.json` |
| SULB to Calumet Hall (`tests/campus_route_drive.py --speed 0.85 --clutter 80 --seed 3`, no perception) | reached: 358 m in 428 s (7.1 minutes), mean 0.84 m/s; mean distance from the route line 0.15 m, largest 1.08 m; largest body pitch 6.9° | `route_drive.json`, `route_trace.json` |
| Manual takeover (`tests/teleop_mux_check.py`, `tests/campus_manual_override_check.py`) | mux: 7 of 7 (autonomy, keyboard over it, gamepad over both, full-speed button, turn, no enable button, hand-back). Campus: route at 0.85 m/s, faked gamepad reverses the cart at 0.40 m/s, route resumes | `manual_override.json` |
| Placement (`tools/placement_eval.py`) | no layout problems; every cable run inside its limit; curb sensors look 0.64 m past the front of the driven tyres and the cart can stop from 1.58 m/s for what they see | `placement.json`, `placement_side_view.png` |
| CAD checks (`cad run src/checks.py`) | envelope 645 × 540 × 851 mm inside the limit; no caster touches anything through a full swivel; clearance 70 mm; bucket 30 L | `cad/checks.json` |
| ROS smoke test (`bash tests/ros_smoke.sh`) | all topics at their rates (camera 10.9 of 15 Hz with software rendering, as before) | run log only |
| Perception on the campus route, day, first 240 s (`tests/campus_perception_eval.py`) | 55 % of the route. People within 3 m tracked: 100 % (147 samples); 3 to 8 m: 99 %. No collisions, closest pass 0.54 m, 1 safety stop. **Worse than the six-wheel cart on two counts:** 134 false-track samples (track precision 0.87, was 0.97) and median position error 0.16 m (was 0.09; the target is 0.10) | `perception_day/metrics.json` |

## What changed because of a measurement

- **Casters 150 mm, not 125.** With 125 mm casters the cart stops at the 30 mm one-sided lip even at half of
  stall; with 150 mm it finishes the track. 200 mm casters did no better than 150.
- **The motor ratio question.** With 150 mm casters the 50.9:1 motor also finishes the 30 mm track at half of
  stall, at 0.6 and at 1.0 m/s, and the 20 mm track at a quarter of stall. So on this track the faster motor
  gives up nothing at speed; what it gives up is margin from a standstill
  (`docs/reports/2026-12-02-base-sizing/`).
- **Hard braking does not tip it.** The hand numbers say the cart tips forward at 4.7 to 6.5 m/s² depending
  on load and slope; the motors at their default limit cannot brake harder than about 3 m/s² downhill.

## Perception got worse, and why is not established

> **Update, same day (`docs/reports/2026-12-03-iteration/`):** the false tracks are explained: every one of
> them falls on a curb ramp, where the tilted scan plane meets the ground. Two more things in this report no
> longer hold: the runs below used an installed model with box shapes instead of the CAD meshes (a missing
> build dependency), and with the real meshes the LiDAR at 0.26 m sees the cart's own curb-sensor brackets;
> it is at 0.30 m now. And with the lighter battery chosen later, the 30 mm obstacle track is no longer
> passed at 0.6 m/s. The position error is still unexplained.

The same perception code tracks people as well as before but reports more things that are not there, and
places people less exactly. Not investigated yet. The likely cause, unverified: this cart has no suspension, so
the whole body, and the LiDAR's scan plane with it, tips with every ramp. Nose-down on a 1:12 ramp the plane
meets the ground about 3 m ahead, and the tracker has no way to know that is ground. The six-wheel cart
showed the same thing in a smaller way (32 false-track samples "on ramps, unexplained"). A fix to try in
`cart_perception`: use the IMU's pitch to drop LiDAR points that lie where the ground should be.
Two cautions about the comparison: this run covers the first 240 s of the route and the earlier one the whole
route; and this run still scored visibility with the old LiDAR position (corrected in the test afterwards,
not re-run).

## What this does not show

- A 30 mm lip met slowly or from a standstill stops the cart. The real lips on the route are unmeasured (#14).
- Rigid tyres and rigid casters: no tyre squash, no caster flutter, no gravel, grass edges, snow or ice.
- Nothing looks behind the cart; the tail sweeps through the LiDAR's blind arc in a turn on the spot.
- The gamepad was faked; button numbers and radio range of a real pad are unknown.
- Motor heating, gearbox limits, battery sag, the RoboClaw's real braking: not modelled.
- GPS and localisation are still not in the simulation: every drive uses Gazebo's true position.

## Reproduce

```
python tools/gen_model.py --sensors                      # model + parameter checks (mass, size, tip limit)
python tests/turn_test.py --grid
python tests/drive_test.py --lip 0.03
python tests/brake_tip_test.py
python tests/campus_curb_test.py
python tests/campus_drop_test.py                         # about 7 minutes
python tests/campus_route_drive.py --speed 0.85 --clutter 80 --seed 3
python tests/teleop_mux_check.py
python tests/campus_manual_override_check.py             # about 4 minutes
python tools/placement_eval.py
cd cad && cad run src/checks.py && cad run src/exports.py
```
