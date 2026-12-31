# Rules for people and agents working in this repo

## 0. Unity is the simulator; Gazebo is finalized and removed (D-022, D-024, 10 Dec 2026)

The project's simulator of record is Unity 6 with ML-Agents: `unity/`, `unity_bridge/`, `docs/unity/`, built by
`python tools/unity_look/build_all.py` and put into Unity with the `unity-campus` skill. Every new simulation
result comes from Unity and is labelled "simulation only". The Gazebo simulator is finalized (D-022) and removed
from `main` (D-024): `cart_gazebo/`, the Gazebo launch and bridge, the world and model writers and the Gazebo tests
live only at the tag `gazebo-final` (`0449e7f`), also kept as the branch `gazebo-archived`. Do not bring them back
or fix them there.
A Gazebo result says nothing about Unity until it is reproduced there. Still in use, because Unity is built from
them: `params/cart.yaml` (rule 2), `worlds_src/`, `tools/gen_campus.py` and the `tools/campus_*.py` it uses, and
the CAD. `build_all.py`'s work folder (`build/campus/` by default) is the built campus the campus tools and
checks read (`--share` to give another). The ROS 2 code for the real cart (perception, curb detector, safety
monitor, command mux, teleop, Nav2) is not dropped; only the Gazebo simulator is. CI runs no Gazebo test any more
(D-023): the campus checks run on the Unity build (`unity-export`), and the `ros` job checks the real cart's
teleop and command mux.

## 1. Read the log first, update it last

Before doing anything: read `log/STATUS.md`, `log/BLOCKERS.md`, the newest ~10 files in `log/entries/` (fewer than ten? go on at
the top of `log/LOG.md`), and any relevant `log/DECISIONS.md` items. Do not redo work the log says is done. Do not reopen a recorded decision
without writing down why.

Before finishing: add a log entry (a new file `log/entries/YYYY-MM-DD-HHMM-what.md`), update `log/STATUS.md` and `log/state.yaml`, and add
any new blocker or decision, **in the same pull request as the work**. "Wrote the code" is `in progress`.
`working` or `verified` needs linked evidence: a test output, a plot, a screenshot.

Why: agents do not remember earlier sessions, and three people plus many agent runs touch this repo.

## 2. One source of truth

Geometry, masses, speeds, motor limits and sensor specs live in `params/cart.yaml`. Read them from there; a copy that is right today
is wrong after the next change (`tests/cart_speed_check.py` fails on a copied speed,
`tests/cart_size_check.py` on a page with another size, weight or drive wheel). Generated files (the Unity campus
GLBs, manifests and `cart.json` in `unity/com.pnw.campus-sim/Campus/`, the Unity scene `CampusBatch` builds, and
the built campus in `build/campus/`) are never edited by hand, in the Unity Editor or anywhere else: change the
params or the generator and rebuild. Changes to kinematics and mass do not wait for approval until further notice (D-031):
make them, mark them provisional, say why.

## 3. Secrets and personal data

- Never commit `.env` files, API keys, tokens, Discord webhook URLs, Wi-Fi or LTE credentials. Use `.env.example`
  with dummy values.
- Real values live in the team Discord's private resources channel. Check there.
- No PUIDs, personal emails or phone numbers. The grant proposals contain PUIDs and stay out of the repo.
- No camera footage or rosbags of real people. Real campus data later must have faces and plates blurred (IRB).
- A leaked secret is rotated first, cleaned up second.
- Agents never print secret values in logs, log entries or PR text.

## 4. Simulation is not evidence of real performance

Label every sim result "simulation only". The Unity campus has no glare, rain or snow (nor had Gazebo).

## 5. Stop when a human must decide

If a task needs a decision only the team can make (a part, a budget line, a design trade), stop and record it in
`log/BLOCKERS.md` and open a GitHub issue labelled `needs-human` instead of guessing.

Exception, until further notice (D-031): the first version of the CAD does not stop for an unchosen part or layout. Pick a
real product with a maker's drawing, or a layout with its sums, mark it provisional and carry on. Still stop before
buying or spending, and never pass a safety check that fails.

## 6. Working conventions

- The goal is in `docs/GOAL.md`. Trying a new tool or idea: copy `docs/ideas/TEMPLATE.md`, push part 1 with the pass line before
  the run, record the result even if it fails, and add a row to `docs/ideas/README.md`. When a pull request changes what works,
  update the tables in `README.md` and `docs/how-it-works.md` too.
- Branches: `feat/...`, `fix/...`, `docs/...`, `spike/...`. Pull requests need one human review and passing tests.
- Before claiming the simulator works: `python tools/unity_look/build_all.py` (generator, truth and look layers,
  every layer check), `python -m pytest unity_bridge/tests` (Python 3.10.12, no Unity), and on a machine with
  Unity the `unity-campus` skill: `CampusBatch.BuildAll`, `CampusBatch.Report` with no errors,
  `unity test unity/CampusSim --mode EditMode`, and a look at `CampusBatch.Screenshot`'s pictures. Driving over a
  bump, a lip or a ramp: the PlayMode test `CartDriveTests` (`unity test unity/CampusSim --mode PlayMode`) crosses
  20 mm at 0.6 m/s, but its `Lip_SlowCasterStall_ReproducesGazebo` fails (since 18 Dec on the physical running
  gear, `CartRunningGear.cs`: motors on the torque line, tyre friction, swivel casters): 7 of 13 cells agree; a
  slow caster meeting a lip alone swivels and climbs where Gazebo's stalled, so Unity says nothing about lips yet;
  the Gazebo drive test (`tests/drive_test.py`) at the tag `gazebo-final` stays the evidence (CI required 20 mm;
  30 mm at 0.6 m/s flips with half a kilogram).
- After any change to the cart's masses, wheel or caster positions, or braking, run `build_all.py` (`cart.json`
  must repeat `params/cart.yaml`) and the `unity_bridge` tests. A hard stop can tip the cart forward (driven
  wheels in front): `CartDriveTests.BrakeTip_FromTopSpeed_StopsWithoutLiftingCasters` (PlayMode) passes (2.5 m/s2
  from 0.85 m/s, the limit until 26 Dec, flat and down 1:12, stops in 0.16 m, no lift), but `BrakeTip_TipsBeyondHandLimit` fails: since
  18 Dec the brake acts at the tyres and the nose dips (1.4 degrees), yet asked 10.8 m/s2 the cart reaches 7.2,
  briefly, and the casters stay down, so `tests/brake_tip_test.py` at the tag `gazebo-final` stays the evidence.
- After any change to who may command the real cart (`cart_bringup/config/`, `control.launch.py`, a teleop tool),
  run `python tests/teleop_mux_check.py` (ROS 2, no simulator): gamepad over keyboard over autonomy, all through
  the safety monitor. After a change to `tools/wasd_teleop.py`, also `python tests/teleop_quit_check.py` and `cd tools && python -m pytest -q tests/test_late_keys.py`: Ctrl-C
  and X must both end with a stop command (with `--raw` nothing else stops the cart).
- After any change to the campus ground (`tools/campus_ground.py`, `tools/campus_lidar.py`, `tools/campus_roads.py`,
  `worlds_src/`), run `build_all.py`: its truth check holds Unity's curbs, raised ground and collision mesh to the
  generator's levels, and its ground check puts every walk, lawn and curb at those heights. The cart meeting a
  curb: `CartCampusTests.Curb_StopsTheCartAndRampsLetItUp` (PlayMode) passes since 18 Dec (6 of 6: the cart
  stops level at all four 0.15 m curbs and climbs both curb ramps), as `tests/campus_curb_test.py` at the tag
  `gazebo-final` did. Along the route
  the car surfaces are outlines traced from the 15 cm aerial photo (`tools/campus_roads.py`; look at its `--look`
  pictures before committing its output). Street View says what a strip is, never where its edge is, and on the
  campus paths it is from 2011.
- After any change to the lawn as a surface (`ground.turf`, the turf code in `tools/campus_ground.py`,
  `unity/com.pnw.campus-sim/Runtime/Life/LawnDrag.cs`), run `build_all.py` and the EditMode tests
  (`LawnDragLawTests`, `docs/unity/life.md`). Grass is rolling resistance on every wheel on the lawn; its numbers
  are chosen, never evidence about the real cart on real grass. The cart slowing on grass and getting back onto
  the walk: `CartCampusTests.Grass_HoldsTheCartBackAndItGetsBackOntoTheWalk` (PlayMode), the criteria of
  `tests/campus_grass_test.py` at the tag `gazebo-final`.
- After any change to how the campus ground looks (`tools/campus_paint.py`, walkway lines, site patches), run
  `build_all.py` (Unity's walks follow its surface maps), then `python tests/campus_ground_look_check.py` (no
  simulator; it reads `build/campus/`): road level must be dark, the route light, lawns green, the diagonal
  drive's curbs straight.
  The picture is painted from the same edge as the heights, so it cannot show that the edge is wrong.
- After any change to walkway lines (`path_corrections`, `extra_paths`, the OpenStreetMap extract), run
  `python tools/gen_campus.py` (it rewrites the committed route graph and map: commit both), run
  `build_all.py` and then `python tests/campus_walk_lines_check.py` (no simulator; it reads `build/campus/`): every line the 15 cm photo can measure must lie on
  the middle of its walk, and the committed graph must be the built one. `python tools/campus_walk_fit.py
  --yaml --look <dir>` says where a line should be; look at its pictures before writing a correction. A
  moved line moves its curb ramps and the route. `python tools/campus_surface.py lines` lists
  lines over lawn or through a solid building. The cart driving the route:
  `CartCampusTests.Route_SulbToCalumet_StaysOnThePaths` (PlayMode, pure pursuit, at most 2 m on lawn, as
  `tests/campus_route_drive.py` at the tag `gazebo-final`, which failed there with over 2 m on lawn). Links
  well inside a building or in through one wall and out through another are marked `indoor` by the generator
  (`indoor_links` in `worlds_src/pnw_hammond_extra.yaml` lists the ones it cannot tell, with sources) and no route
  is planned over them: the cart never goes indoors (`python tools/campus_surface.py indoor`).
- After any change to the route graph, the walks, kerbs or things on the campus: `python tools/walk_map.py` (it reads the built campus) and commit
  `cart_navigation/maps/pnw_hammond_walk.npz`, the map the real cart drives on. `python tests/walk_maps_check.py` fails when it is stale or the route
  does not fit; never widen the map to make it fit, list the place. Then compare it with the built campus by hand (`--truth`, `--from`): GitHub does not.
- After any change to streets, car parks, their paint, doors or paving (`tools/campus_streets.py`,
  `tools/campus_markings.py`, `worlds_src/pnw_hammond_markings.yaml`, `worlds_src/pnw_hammond_extra.yaml`), run `build_all.py`, then
  `tests/campus_streets_check.py`, `tests/campus_markings_check.py` and `tests/campus_paths_check.py` (no simulator; can the cart roll on
  pavement from door to door), and `tests/campus_rules_check.py` (Indiana's rules for walks, ramps, crossings and stop lines: it
  lists what the campus does not meet; never move a real kerb to meet a rule). The path check's rules are frozen at v1.0: never loosen one to lower the count; a real step stays a step.
  After moving an outline also `tests/campus_kerb_evidence_check.py` (every kerb needs the photo, the lidar or a straight run between shown
  stretches): its limit on guessed kerb only ever goes down. And
  `tests/campus_kerb_jogs_check.py`: no straight kerb steps sideways but where the photo shows it (name what it shows). Lighten the shadows (local contrast) before calling a kerb invisible.
  After touching a curb ramp, a walk's end or a crossing also `tests/campus_ramps_check.py` (each ramp in its kerb, whole, apart from the
  others, facing its crossing), and after touching any of these or a walkway line `tests/campus_graph_check.py` (the route graph in one piece,
  no end in a street, the cart's width clear along every link, no ledge where a link passes a ramp) and `tests/campus_ways_check.py`
  (every painted crossing, blue access aisle and ramp leads a wheelchair on to a walk). Links are led up the ramps by `tools/campus_ramp_links.py`; the walkway lines stay the walks' middles. `graph_paths` in `worlds_src/pnw_hammond_extra.yaml` are walks for the graph only.
- After any change to building details (`worlds_src/pnw_hammond_building_details.yaml`,
  `tools/campus_buildings.py`), run `python tests/campus_buildings_check.py` (no simulator), then `build_all.py`
  (outlines, heights, hollow shells, doors). The cart under a roof, beside columns and stopping for a table: no
  Unity test yet; `tests/campus_covered_walkway_test.py` at the tag `gazebo-final` was the last evidence. Every entry in
  that file names its source; Street View gives counts and kinds, never lengths (`street-view-survey` skill).
- After any change to how buildings, trees and props look (`tools/campus_looks.py`, `worlds_src/assets/`,
  `tools/blender/`, a `facade:` entry, `tools/unity_look/`), run `python tests/campus_looks_check.py` (no
  simulator), `build_all.py`, rebuild in Unity and look at `CampusBatch.Screenshot`'s pictures. The looks never
  change a collider, a height or a trunk; Unity's LiDARs are to cast against colliders (D-019), where Gazebo's saw
  visual meshes. Google's 3D tiles and photos are never a texture or geometry (`docs/campus-sources.md`); Blender
  scripts and `tools/unity_look/` make ours.
- After any change to the ToF pose, the curb detector or the safety monitor (ROS 2 code of the real cart), run
  `python -m pytest cart_perception/test`. Stopping before a curb and driving down a ramp, also without the
  camera node (the Jetson's half, D-015): no Unity test yet; `tests/campus_drop_test.py` at the tag `gazebo-final` was
  the last evidence.
- After any change to the LiDAR pose, the cart's outline or the safety monitor, run the same tests. Stopping for
  campus furniture: no Unity test yet (no LiDAR in Unity); `tests/furniture_detection_test.py` at the tag `gazebo-final`
  was the last evidence: a LiDAR that sees its own brackets stops the cart for good, and without the 3D LiDAR
  the cart drove under a bench seat.
- **After any change to the cart (CAD, wiring, params, parts, `cart_base/`): `python tools/check_cart.py`**, one table of every
  check of the drawing, lists and sums, about 5 minutes; `--quick` needs no `cad` CLI and runs in CI. A full pass is not proof about the real cart.
- After moving a bought part or changing its mass, run `python tools/placement_search.py` and
  `python tools/power_budget.py` from `tools/`, then `build_all.py` and the `unity_bridge` tests. Lips are limited
  by one caster meeting the lip alone, not by the driven wheels (`docs/reports/2026-12-04-lip-margin/`): do not
  try to fix them with wheel size, torque or gearing.
- The forward 3D LiDAR (`sensors.lidar3d`, Unitree L2) is approved (D-017) but not bought or bench-checked: its
  simulator results are not evidence about the real unit. It can add a stop and never remove one;
  `perception.launch.py lidar3d:=false` gives the cart's software without it.
- Research goals and tasks are GitHub issues (`goals/research_goals.yaml` seeds them). The team Discord's
  `#goals` channel shows issue and PR activity through a GitHub webhook; there is no bot.
- The cart is two driven wheels and two swivel casters (D-013). `docs/cart-explained.md` describes the newest drawing and
  perception, not ready to build: update it when the cart changes. A fact has one home among `docs/how-it-works.md`, `docs/cart-explained.md`,
  `docs/how-we-test.md` and `docs/roadmap.md`; other pages link to it. Unity's cart is a first model (`docs/unity/python-bridge.md`), not compared with the real one.

## 7. CAD

- The cart is code: `cad/src/*.py` (build123d), run with the `cad` CLI. Read `cad/README.md` and the
  `cad-iterate` skill before changing it, and run `cad run src/checks.py` before a PR.
- The `cad` CLI sends telemetry by default: run `cad telemetry off` once and keep `DO_NOT_TRACK=1`.
- Never commit third-party CAD (downloaded STEP/SLDPRT/SLDASM, GrabCAD models, the reference snapshot).
  Use them to look at, not to copy from.
- STEP files are build outputs (git-ignored); the GLB meshes in `cart_description/meshes/` are committed.

## 8. Skills

`.claude/skills/` holds project skills and vendored ones; `.claude/skills/VENDORED.md` lists what each is
for, where it came from and its licence. Prefer the project skill when both cover a task (for example
`unity-campus` over the generic `scenario-unity-*` skills). The Gazebo-era skills
left with D-024 (tag `gazebo-final`). Don't add hooks from third-party skill packs.

## 9. Before and after writing code

- Before adding a function: `python tools/quality/functions.py "what it should do"` searches every function here, Python and C#.
  Use what exists; if you add one anyway, say in the pull request what you found and why it did not fit.
- Before a pull request: `python tools/quality/check.py` (after `pip install -r tools/quality/requirements.txt`). It compares
  with `main` and fails on new findings only: lint, types, dead code, copies, size. CI runs the same.
- Then have the `code-reviewer` agent (`.claude/agents/code-reviewer.md`) read the change: it looks for what the checks cannot see.
- Fix the finding, not the check. Never raise a limit or drop a rule in the pull request that breaks it.
  What each finding means: `tools/quality/README.md`.
