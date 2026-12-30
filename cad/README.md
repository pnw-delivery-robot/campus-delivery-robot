# CAD: the cart as code

The cart's shape is Python ([build123d](https://build123d.readthedocs.io/en/latest/)) driven by the same
`params/cart.yaml` as the simulation. Change a number in params, re-run, and the STEP file, the renders,
the meshes and the design checks all follow. The simulator is Unity (D-022): its cart is built from primitives
sized by `cart.json`, which `tools/unity_export.py` writes from the same params. The meshes below were for the
Gazebo model, finalized at the tag `gazebo-final`. Jih decides on the cart's shape and weight for now; this is the
first version, for the team to change. **This is the newest drawing, and it is not ready to build:
[the cart, explained](../docs/cart-explained.md).**

![The cart, CAD v2](renders/cart_iso.png)

> **Concept v2 (decision D-013, 2026-12-02): the bare-bones cart.** An open 2020-extrusion frame on two driven
> wheels and two swivel casters, a bucket on top, a rear mast for the GPS antenna and the E-stop, and every
> bought part as a box at its real outer size. The mounts for sensors, motors, casters and electronics are a first
> version (24 Dec 2026, `docs/reports/2026-12-24-cad-sensor-mounts/`). Nothing here has been built or load-tested.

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
| `src/cut_files.py` | one flat outline per sawn plate, for DXF |
| `src/components.py` | the bought parts as real-size boxes from `params/components.yaml`: `internals` |
| `src/wheel.py` | the drive wheel, its hub and four screws |
| `src/caster.py` | swivel caster: `caster_fork`, `caster_wheel`, each in its sim link's frame |
| `src/cart.py` | assembly: `cart`, `cart_open` (no lid over the electronics; the one for Onshape), `cart_turning` (casters swung sideways) |
| `src/checks.py` | design checks → `checks.json`, exits 1 on failure |
| `src/exports.py` | STEP, sim meshes, renders |
| `src/make_files.py` | everything to make the cart in one go: STEP for Onshape, DXF, STL, `parts.csv` |
| `src/build_steps.py` | the pictures of the build guide, and the build order (`STEPS`, `ORDER`, `PACKETS`) |
| `src/check_all.py` | **every CAD check in one command**, exits 1 on a fault → `checks_all.json`: `checks.py`, cut files read back (cut-outs counted, least material between them), a driver's way to every screw in build order, parts list against the model, sheets, lifting by the bucket, the Pi's antenna, the guide's numbers |
| `src/docs.py` | the tables and numbers of the build guide, counted from the model (`--write` rewrites the tables) |
| `src/sheets.py` | lays the cut pieces on the sheets to buy, 3 mm apart |
| `src/heights_sheet.py` | the side view with heights in the build guide |

**To change the cart, start with [`CHANGE-IT.md`](CHANGE-IT.md).** Units are millimetres. Axes: X forward, Y left, Z up, origin on the ground under the middle of the drive axle.

## Run it

```bash
uv tool install cad && cad telemetry off   # once per machine; also export DO_NOT_TRACK=1
cad server start
cd cad
cad run src/check_all.py                   # ~2 min: every CAD check, checks.py included (alone: cad run src/checks.py, ~1 min)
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

## What the checks say today (2026-12-30)

| Check | Result |
| --- | --- |
| Envelope (mast, antenna and bumper included) | 757 × 554 × 868 mm (756.5 long), inside 760 × 560 × 875; the bucket rim is at 607 mm. The length limit was 680 until 25 Dec: the anti-tip wheels stand ahead of the frame (provisional, D-031) |
| Caster sweep | no caster touches the frame, a deck part or a driven wheel at any of 12 swivel angles |
| Fit (since 2026-12-24) | none of 556 parts is inside another, every drawn screw and washer included; the same with corner brackets of 20 and of 30 mm legs |
| Screw depth | 93 M5 screws stand 3.8 to 5.0 mm in their slots (limits 3.5 and 5.5; the slot itself is not measured yet) |
| Taking apart | the battery; the draft lid, then the electronics tray, come out with the bucket and its two angles in place |
| Adjusts (since 2026-12-30) | battery stops, 3D LiDAR, E-stop, curb sensors and box, moved as far as the build guide says: nothing touches. The 20 Ah battery fits too |
| Drive axle (since 2026-12-24, provisional) | two pillow blocks per wheel, 48 mm apart, with a brake between them (32 mm on its maker's drawing, not measured) and 1.2 mm of air beside it (needs ≥ 0.5); the wheel is held both ways at the outer block, 3.5 mm from its hub (needs ≥ 3); 5 mm between tyre and frame (needs ≥ 5); 18.5 mm of shaft in the hub (needs ≥ 16); 109.8 mm between the two motors (needs ≥ 20) |
| Ground clearance | 45 mm under the anti-tip arms (needs ≥ 40); 66 mm under the rest; the anti-tip wheels themselves are 32 mm up |
| Anti-tip wheels (since 2026-12-25, provisional; stronger since the ninth round) | 51 × 22 mm acetal discs of our own, axle at x 216, y ±181.4, z 57; they touch at 8.5° nose-down; 13.8 mm left at the foot of a 1:12 ramp (needs ≥ 8); the foam is 15 mm ahead of the wheels, arms and bar (needs 15) and is what meets a 15 cm kerb; the 2D LiDAR's plane is 71 mm over the arms, the curb sensors' beams pass 15.4° clear of them, the camera's kept place 29.3°; the 3D LiDAR sees them, inside the footprint; 5.1 mm round the drive tyres, 5.6 round the anti-tip wheels, 16.0 round the casters at any angle; nothing in front of the switch panel. **One arm alone at 800 N up and 480 N sideways, by hand: every factor must be ≥ 1.5 (least 1.69, the web's four slot screws before one slips, the only joint by friction, 3.67 on the slot's lip after; 1.98 the M8 axle screw); the wheel's static strength must be ≥ 1.4 × 800 N (1,760 N by our sum, no maker's rating: 2.20).** Rolling it stands about 100 N, far under the peak. The linear FEA is in `docs/reports/2026-12-25-cad-round-9/` |
| Bucket | 26.4 L outside; about 12.4 L for food, behind the foam block |
| Cut files, build order, lists, sheets, lifting, the guide's numbers (since 2026-12-26) | `check_all.py`: 13 DXFs read back, every cut-out counted, least material 2.1 mm in metal and 3.3 in plastic; a driver reaches 176 of 184 screw heads in build order, the other eight have no head drawn; 230 list lines against 556 drawn parts; ten bars give every rail; the sheets to buy hold every piece with 3 mm gaps; lifted by the bucket at 2 g the least factor is 16 |
| Weight | 20.56 kg on paper with rubber casters, limit 23.0 (D-032); nothing weighed. What this weight does to brakes, motors and tipping: `docs/reports/2026-12-30-cad-buy-once/` |
| Static tip-over, sideways | 42.2° (from params masses, not weighed; with badly placed cargo and casters turned in about 28°, `tools/gen_model.py`) |

Fit and cable lengths of the deck parts are checked by `tools/placement_eval.py`; forward tip under braking by
`tools/gen_model.py` (and in Gazebo by `tests/brake_tip_test.py`, at the tag `gazebo-final`).

## Rules

- Geometry numbers come from `params/cart.yaml`. A number that only exists in CAD (a fillet, a
  lens position) is fine; a number the sim also uses goes in params.
- Run `python tools/check_cart.py` before a PR: `check_all.py` (with `checks.py`), wiring, lists, weight, power and program tests in one table. A failing check blocks the merge.
- The third-party reference model (`autonomous-delivery-robot-2` snapshot) is a style reference
  only. Never commit it or copy its geometry.
- Skills: `cad-orchestrator` (designing something new, step by step, with several agents), `cad-iterate` (how to
  change things), `onshape-release`, plus the vendored `cad`, `render`,
  `engineering-drawing`, `fea`, `print3d`. `cad-to-sim` carries changes into the Unity cart (`cart.json`).
