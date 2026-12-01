---
name: cad-to-sim
description: Regenerate the cart's Gazebo model (SDF, meshes, inertias, sensors) from params/cart.yaml and the CAD exports, then prove it spawns, drives, articulates over lips and publishes every sensor topic. Use after any change to params, cad/src or tools/gen_model.py.
---

# CAD → simulation

Pipeline: `params/cart.yaml` → `cad run cad/src/exports.py` (meshes) → `tools/gen_model.py` (SDF)
→ `colcon build` (installs model + world) → tests.

## Steps

```bash
cad run cad/src/exports.py --no-renders          # only if CAD changed: writes cart_description/meshes/*.glb
python tools/gen_model.py --sensors               # prints mass/size summary and runs param checks
gz sdf -k cart_description/models/cart/model.sdf  # must print "Valid." (gz_frame_id warnings are expected)
export COLCON_LOG_PATH=build/colcon_log           # colcon's default log/ is the project log
colcon build && source install/setup.bash
python tests/drive_test.py --lip 0.03 --torque 0.56     # Gazebo-only: bump, step, 1:12 ramp
bash tests/ros_smoke.sh                                  # ROS 2: every topic at rate + 5 s drive
python tools/snapshot.py --out docs/img                  # pictures from a viewing camera and the onboard camera
```

## What must hold

| Test | Pass |
| --- | --- |
| gen_model param checks | `param checks: ok` (envelope, mass ≤ budget, arms clear body and wheels, tub fits) |
| drive_test | `passed_bump`, `passed_step`, `passed_ramp` all true; `mimic_error_max_deg` < 1 |
| ros_smoke | no FAIL lines; WARN on camera rate is expected with software rendering |
| snapshot | the cart looks like `cad/renders/cart_iso.png`, upright, wheels on the ground |

## Conventions

- Visual meshes come from CAD; collisions stay primitive boxes and cylinders (fast, stable physics).
- cad's GLBs are metres and Y-up; `gen_model.py` rolls mesh visuals +90° to make them Z-up in
  Gazebo. If a mesh lies on its side, that roll is missing.
- Masses and inertias come from `params/cart.yaml`, not from CAD solids (the CAD shell is solid,
  not hollow, so its mass is meaningless).
- The differential is the spring coupler in `cart_gazebo/plugins/rocker_differential.py`
  (see the rocker-bogie skill). Default physics engine: DART.
- Never edit generated files (`model.sdf`, worlds). Change the generator or the params.

## How to verify

All four rows above pass, and `log/LOG.md` gets the drive_test JSON line and the snapshot path.
