# CAD: the cart as code

The cart's shape is Python ([build123d](https://build123d.readthedocs.io/en/latest/)) driven by the same
`params/cart.yaml` as the simulation. Change a number in params, re-run, and the STEP file, the renders,
the meshes and the design checks all follow. The simulator is Unity (D-022): its cart is built from primitives
sized by `cart.json`, which `tools/unity_export.py` writes from the same params. The meshes below were for the
Gazebo model, finalized at the tag `gazebo-final`. Adrian owns the mechanical design; this is the
starting point he edits or replaces (D-001, RG-A1).

![The cart, CAD v2](renders/cart_iso.png)

> **Concept v2 (decision D-013, 2026-12-02): the bare-bones cart.** An open 2020-extrusion frame on two driven
> wheels and two swivel casters, a bucket on top, a rear mast for the GPS antenna and the E-stop, and every
> bought part as a box at its real outer size. The mounts for sensors, motors, casters and electronics are a first
> version (24 Dec 2026, `docs/reports/2026-12-24-cad-sensor-mounts/`). Nothing here has been built or load-tested. The shelled six-wheel cart (v0) is in git history.

## Files

| File | What it builds |
| --- | --- |
| `src/lib/params.py` | loads `params/cart.yaml`, `mm()` converts metres to millimetres |
| `src/lib/style.py` | colours |
| `src/frame.py` | the body put together (`build_parts()`), and the bucket, antenna, E-stop, headlights and the parts on the deck |
| `src/hybrid_frame.py` | rails, corner brackets, mast, floor, electronics tray; weights and cut list |
| `src/sensor_mounts.py` | the four sensors on their real mounts, with checks of views and screw depths |
| `src/anti_tip.py` | the two anti-tip wheels ahead of the drive axle, their arms, the bar between them and the foam bumper on it; `hand_sum()` is the arm's strength sum (since 25 Dec 2026) |
| `src/drive_mount.py` | the plates, bearing blocks, brakes and screws that hold motors, drive wheels and casters; `drive_side_cut` shows one side cut in half |
| `src/cut_files.py` | one flat outline per water-jet plate, for DXF |
| `src/components.py` | the bought parts as real-size boxes from `params/components.yaml`: `internals` |
| `src/wheel.py` | the drive wheel, its hub and four screws |
| `src/caster.py` | swivel caster: `caster_fork`, `caster_wheel`, each in its sim link's frame |
| `src/cart.py` | assembly: `cart`, `cart_open` (no lid over the electronics; the one for Onshape), `cart_turning` (casters swung sideways) |
| `src/checks.py` | design checks → `checks.json`, exits 1 on failure |
| `src/exports.py` | STEP, sim meshes, renders |
| `src/make_files.py` | everything to make the cart in one go: STEP for Onshape, DXF, STL, `parts.csv` |
| `src/build_steps.py` | the pictures of the build guide |

**To change the cart, start with [`CHANGE-IT.md`](CHANGE-IT.md).** Units are millimetres. Axes: X forward, Y left, Z up, origin on the ground under the middle of the drive axle.

## Run it

```bash
uv tool install cad && cad telemetry off   # once per machine; also export DO_NOT_TRACK=1
cad server start
cd cad
cad run src/checks.py                      # ~1 min: envelope, caster sweep, clearance, bucket, tip-over
cad run src/exports.py                     # STEP + meshes + renders (add --no-renders to skip renders)
python ../tools/compare_renders.py         # side-by-side of changed renders vs main, in cad/tmp/compare
python ../tools/unity_look/build_all.py    # the Unity campus and cart.json rebuilt from params, every check
```

## Outputs

| Output | Where | In git? |
| --- | --- | --- |
| `cart.step` | `cad/STEP/` | no, CI artifact (import into Onshape: see the `onshape-release` skill) |
| one GLB per sim link | `cart_description/meshes/` | yes (the finalized Gazebo model used them) |
| six fixed views | `cad/renders/` | yes, reviewed on every PR |
| check results | `cad/checks.json` | yes |

## What the checks say today (2026-12-25)

| Check | Result |
| --- | --- |
| Envelope (mast, antenna and bumper included) | 760 × 554 × 868 mm (759.7 long), inside 760 × 560 × 875; the bucket rim is at 638 mm. The length limit was 680 until 25 Dec: the anti-tip wheels stand ahead of the frame (provisional, D-031) |
| Caster sweep | no caster touches the frame, a deck part or a driven wheel at any of 12 swivel angles |
| Fit (since 2026-12-24) | none of 536 parts is inside another; the same with corner brackets of 20 and of 30 mm legs |
| Screw depth | 104 M5 screws stand 4.0 to 5.9 mm in their slots (limit 6.0; the slot itself is not measured yet) |
| Taking apart | the draft lid, then the electronics tray, come out with the bucket and its two angles in place |
| Drive axle (since 2026-12-24, provisional) | two pillow blocks per wheel, 48 mm apart, with a brake between them (its 32 mm length is assumed) and 1.2 mm of air beside it (needs ≥ 0.5); the wheel is held both ways at the outer block, 3.5 mm from its hub (needs ≥ 3); 5 mm between tyre and frame (needs ≥ 5); 18.5 mm of shaft in the hub (needs ≥ 16); 109.8 mm between the two motors (needs ≥ 20) |
| Ground clearance | 46 mm under the anti-tip arms (needs ≥ 40); 66 mm under the rest; the anti-tip wheels themselves are 32 mm up |
| Anti-tip wheels (since 2026-12-25, provisional) | 50.8 × 20.6 mm, axle at x 216, y ±182, z 57.4; they touch at 8.6° nose-down; 14.2 mm left at the foot of a 1:12 ramp (needs ≥ 8); the foam is 15 mm ahead of the wheels, arms and bar (needs 15) and is what meets a 15 cm kerb; the 2D LiDAR's plane is 95 mm over the arms, the curb sensors' beams pass 15.4° clear of them, the camera 26.8°; the 3D LiDAR sees them, inside the footprint; 5.1 mm round the drive tyres, 6.4 round the anti-tip wheels, 15.9 round the casters at any angle; nothing in front of the switch panel. Arm by hand at 420 N on one wheel: 1.26 before a rail screw slips, 4.1 on the axle bolt; at the 800 N a hard shove can give 0.66 (it slips), then 1.6 on the slot's lip and 2.2 on the bolt; **the wheel is rated 356 N, too little for that** |
| Bucket | 30 L |
| Static tip-over, sideways | 40.6° (from params masses, not weighed; with badly placed cargo and casters turned in about 28°, `tools/gen_model.py`) |

Fit and cable lengths of the deck parts are checked by `tools/placement_eval.py`; forward tip under braking by
`tools/gen_model.py` (and in Gazebo by `tests/brake_tip_test.py`, at the tag `gazebo-final`).

## Rules

- Geometry numbers come from `params/cart.yaml`. A number that only exists in CAD (a fillet, a
  lens position) is fine; a number the sim also uses goes in params.
- Run `checks.py` before a PR. A failing check blocks the merge.
- The third-party reference model (`autonomous-delivery-robot-2` snapshot) is a style reference
  only. Never commit it or copy its geometry.
- Skills: `cad-orchestrator` (designing something new, step by step, with several agents), `cad-iterate` (how to
  change things), `onshape-release`, plus the vendored `cad`, `render`,
  `engineering-drawing`, `fea`, `print3d`. `cad-to-sim` carries changes into the Unity cart (`cart.json`).
