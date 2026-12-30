---
name: cad-to-sim
description: Carry a change of params/cart.yaml or the CAD into the simulator. Since D-022 the simulator is Unity - the cart there is cart.json, written from params/cart.yaml by tools/unity_export.py and checked by build_all.py, the unity_bridge tests and the EditMode tests. The Gazebo model (SDF from tools/gen_model.py with the CAD meshes) is finalized at the tag gazebo-final and is history only. Use after any change to params, cad/src or tools/gen_model.py.
---

# CAD and params → simulation (Unity)

`params/cart.yaml` stays the one source of the cart's geometry, masses, motor limits and sensor specs (rule 2).
Pipeline today: `params/cart.yaml` → `tools/unity_export.py` writes `cart.json` (run by `build_all.py`) → Unity
builds the cart from it (`PNW > Add Cart To Scene`, `CampusBatch.AddCart` inside `BuildAll`). The Unity cart is
made of primitives sized by `cart.json`; the CAD meshes are not used there. Never shape the cart in the Unity
Editor.

## Steps

```bash
cad run cad/src/exports.py --no-renders          # only if CAD changed: STEP, meshes, and the design checks first
python tools/unity_look/build_all.py             # cart.json from the params; its check holds it to params/cart.yaml
python -m pytest unity_bridge/tests              # Python 3.10.12: mass and centre of mass equal tools/gen_model.py's
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.BuildAll
unity run unity/CampusSim -- -executeMethod Pnw.CampusSim.Editor.CampusBatch.Report
unity test unity/CampusSim --mode EditMode       # LawnDragLawTests read the standing loads from cart.json
```

## What must hold

| Check | Pass |
| --- | --- |
| `build_all.py` | every check passes, including "cart.json repeats params/cart.yaml" |
| `unity_bridge` tests | all pass |
| `CampusBatch.Report` | no errors; the cart is in the scene |
| EditMode tests | exit 0 |
| a screenshot or Play mode look | the cart upright, wheels on the ground (say so if not done) |

After a change to masses, wheel or caster positions or braking, run the PlayMode tests `CartDriveTests` (lips, a ramp, hard
stops) and `CartCampusTests`. Two of the first four fail, so `tests/drive_test.py` and `tests/brake_tip_test.py` at
`gazebo-final` stay the evidence for lips and for tipping (`CLAUDE.md` section 6). Not in Unity yet: sensor topics and
the anti-tip wheels. Changes to kinematics and mass do not wait for approval (D-031): mark them provisional, say why.

## Gazebo model (finalized, history)

At the tag `gazebo-final` the cart was an SDF model: `tools/gen_model.py --sensors` (masses and inertias from the
params, CAD meshes from `cart_description/meshes/` as visuals rolled +90° to Z-up, primitive collisions), checked
with `gz sdf -k`, `colcon build`, `python tests/drive_test.py --lip 0.03`, `bash tests/ros_smoke.sh` and
`python tools/snapshot.py`, on DART. Nobody keeps it passing. `tools/gen_model.py` is still read for the mass and
centre of mass by `unity_bridge/tests/test_cart_mass_matches_gen_model.py`.
