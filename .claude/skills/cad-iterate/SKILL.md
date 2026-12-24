---
name: cad-iterate
description: Change the campus delivery cart's design (params/cart.yaml or the build123d sources in cad/src), rebuild it, run the automatic design checks, re-render the fixed views, compare against the previous renders and summarize what changed. Use for any cart geometry, styling, sensor-mount or suspension change.
---

# CAD iteration loop

The cart is described once in `params/cart.yaml` (metres). `cad/src/*.py` turns it into a styled
build123d model (millimetres, Z up, X forward, origin on the ground under the body centre).
The `cad` skill covers build123d and the `cad` tool in general; this skill is the project's loop for one change.
Designing something new (a mount, a subsystem), or with several agents: `cad-orchestrator`.

## Setup (once per machine)

```bash
uv tool install cad==0.11.21     # text-to-cad's CLI; downloads the CAD kernel on first run
cad telemetry off                # repo rule
cad server start
```

## Loop

1. **Decide where the change goes.**
   - Kinematics, sizes, masses, sensor poses → `params/cart.yaml` (Adrian approves kinematics/mass).
   - Look only (colours, fillets, light bars) → `cad/src/lib/style.py` or the constants at the
     top of `cad/src/body.py`. Styling never moves structure.
   - New part → its own `@model` function; place it in `cad/src/cart.py`.
2. **Rebuild and check:**
   ```bash
   cad run cad/src/checks.py        # writes cad/checks.json, exits 1 on a failed check (~2 min)
   cad run cad/src/exports.py       # STEP, sim meshes in cart_description/meshes, renders
   ```
3. **Compare renders** against the last commit:
   ```bash
   python tools/compare_renders.py  # writes cad/tmp/compare/*.png side-by-side + changed-pixel %
   ```
   Look at every compare image. A change you did not intend is a bug.
4. **Regenerate the sim model** if geometry or sensors changed: follow the `cad-to-sim` skill.
5. **Summarize** in the PR and in `log/LOG.md`: what changed, check results (copy the numbers from
   `cad/checks.json`), and the render compare images.

## Checks that exist (cad/src/checks.py)

| Check | Fails when |
| --- | --- |
| envelope | cart (antenna flag excluded) exceeds `envelope` in params |
| caster_sweep | a caster, swung to any angle, enters the frame, a deck part or a driven wheel |
| drive_axle | under 5 mm between the pillow block and the tyre, the motor shaft short of the wheel's middle, or the two motors touching |
| ground_clearance | lowest non-tyre point below 40 mm |
| reported only | cargo litres, tip-over angles, flag height |

Add a check rather than eyeballing: a new rule goes into `checks.py` with a failing case first.

## Pitfalls

- cad's camera presets are world axes: the cart's front is the `right` preset, its left side `back`.
- `cad run` replays unchanged bodies; a params edit rebuilds exactly the models that read it.
- Kernel objects belong inside model bodies, never at module level (see the `cad` skill).
- Do not commit `cad/STEP/`; it is a CI artifact and an Onshape release asset.

## How to verify

`cad/checks.json` has `"failed": []`, the six PNGs in `cad/renders/` changed only where intended,
and `git status` shows regenerated `cart_description/meshes/*.glb` when geometry changed.
