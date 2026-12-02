# CAD workflow

The cart is Python (build123d) driven by `params/cart.yaml`. Details: `cad/README.md`.

1. Change params (shared numbers) or `cad/src/*.py` (shape only).
2. `cd cad && cad run src/checks.py`: envelope, suspension sweep, clearance, cargo volume, tip-over.
3. `cad run src/exports.py`: STEP (for Onshape), GLB meshes (for Gazebo), renders.
4. `python ../tools/compare_renders.py`: before/after images for the PR.
5. `python ../tools/gen_model.py` and `bash tests/ros_smoke.sh`: the sim still works.

Adrian approves geometry and mass changes. Onshape is the final mechanical release, not the source
(the `onshape-release` skill). Never commit third-party CAD.

D-013 replaced the six-wheel suspension with two driven wheels and two casters; D-005's suspension stops no longer apply.
