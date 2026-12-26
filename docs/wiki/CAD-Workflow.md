# CAD workflow

The cart is Python (build123d) driven by `params/cart.yaml`. Details: `cad/README.md`.

1. Change params (shared numbers) or `cad/src/*.py` (shape only).
2. `cd cad && cad run src/checks.py`: envelope, caster sweep, drive axle fit, clearance, cargo volume, tip-over.
3. `cad run src/exports.py`: STEP (for Onshape), GLB meshes (`cart_description/meshes/`; the finalized Gazebo
   model used them, the Unity cart is built from primitives sized by `cart.json`), renders.
4. `python ../tools/compare_renders.py`: before/after images for the PR.
5. From the repo root, `python tools/unity_look/build_all.py`: the Unity cart (`cart.json`) still repeats the
   params. Rebuild in Unity with the `unity-campus` skill when you can.

Changes to geometry and mass are made without waiting for approval, marked provisional, with the reason (D-031). Onshape is the final mechanical release, not the source
(the `onshape-release` skill). Never commit third-party CAD.

The newest drawing is on `main` and is not ready to build: `docs/cart-explained.md` says why.
After any change to the cart, run `python tools/check_cart.py`, one table of every check.
