# CAD: the cart as code

The cart's shape is Python ([build123d](https://build123d.readthedocs.io/en/latest/)) driven by the same
`params/cart.yaml` as the simulation. Change a number in params, re-run, and the STEP file, the renders,
the sim meshes and the design checks all follow. Adrian owns the mechanical design; this is the
starting point he edits or replaces (D-001, RG-A1).

![The cart, CAD v0](renders/cart_iso.png)

> **D-012 (2026-12-02): the cart will be an open frame with the parts on it; this shell is built only if there
> is time.** `cart_inside` (shell off) is the closer picture. A frame-first model is the next CAD step.
>
> v0 is a concept: proportions from params, styling from a reference look (white shell, black visor,
> red "eyes", lime accents). Wall thicknesses, fasteners, the battery bay and the electronics tray are
> **not designed yet**. Nothing here has been printed or load-tested.

## Files

| File | What it builds |
| --- | --- |
| `src/lib/params.py` | loads `params/cart.yaml`, `mm()` converts metres to millimetres |
| `src/lib/style.py` | colours |
| `src/body.py` | tray, upper shell, visor, cargo tub, lid, sensors, lights, e-stop, flag; `build_body(lid_open_deg)` |
| `src/arms.py` | rockers and bogies with the inboard motors, each in its own link frame (origin at its pivot) |
| `src/wheel.py` | 150 mm wheel with tyre and hub |
| `src/cart.py` | assembly: `cart`, `cart_lid_open`, `cart_on_a_bump` |
| `src/components.py` | the bought parts as real-size boxes from `params/components.yaml`: `internals`, `cart_inside` (shell off) |
| `src/checks.py` | design checks → `checks.json`, exits 1 on failure |
| `src/exports.py` | STEP, sim meshes, renders |

Units are millimetres. Axes: X forward, Y left, Z up, origin on the ground under the middle axle.

## Run it

```bash
uv tool install cad && cad telemetry off   # once per machine; also export DO_NOT_TRACK=1
cad server start
cd cad
cad run src/checks.py                      # ~2 min: envelope, suspension sweep, clearance, cargo, tip-over
cad run src/exports.py                     # STEP + meshes + renders (add --no-renders to skip renders)
python ../tools/compare_renders.py         # side-by-side of changed renders vs main, in cad/tmp/compare
python ../tools/gen_model.py               # rebuild the Gazebo model with the new meshes
```

## Outputs

| Output | Where | In git? |
| --- | --- | --- |
| `cart.step`, `cart_lid_open.step` | `cad/STEP/` | no, CI artifact (import into Onshape: see the `onshape-release` skill) |
| one GLB per sim link | `cart_description/meshes/` | yes, so the sim runs without the CAD tools |
| six fixed views | `cad/renders/` | yes, reviewed on every PR |
| check results | `cad/checks.json` | yes |

## What the checks say today (2026-12-01)

| Check | Result |
| --- | --- |
| Envelope (flag excluded) | 650 × 530 × 550 mm, inside 680 × 560 × 550 |
| Suspension sweep | clean up to rocker ±10°, bogie ±15° (13 poses) |
| Ground clearance | 56.5 mm (needs ≥ 40) |
| Cargo tub | 24.1 L, 31.3 L with the lid dome |
| Static tip-over | 41.6° sideways, 42.8° fore/aft (from params masses, not weighed) |

**The suspension stops are small** because the inboard motors on the front and rear wheels reach the
tray at larger angles (D-005). A real rocker-bogie wants ±20–25°. Options for Adrian: notch or raise
the tray, move the motors outboard or into the hub, or lengthen the arms.

## Rules

- Geometry numbers come from `params/cart.yaml`. A number that only exists in CAD (a fillet, a
  lens position) is fine; a number the sim also uses goes in params.
- Run `checks.py` before a PR. A failing check blocks the merge.
- The third-party reference model (`autonomous-delivery-robot-2` snapshot) is a style reference
  only. Never commit it or copy its geometry.
- Skills: `cad-iterate` (how to change things), `cad-to-sim`, `rocker-bogie`, `onshape-release`,
  plus the vendored `cad`, `render`, `engineering-drawing`, `fea`, `print3d`.
