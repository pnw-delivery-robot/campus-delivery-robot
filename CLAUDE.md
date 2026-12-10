# Rules for people and agents working in this repo

## 0. The Gazebo simulator is frozen (D-018, 9 Dec 2026)

Do not extend the Gazebo simulator: `cart_gazebo/`, the ROS 2 launch and bridge, the generated worlds, the
simulator tests. New simulator work is Unity 6 with ML-Agents (`unity/`, `unity_bridge/`, `docs/unity/`).
`worlds_src/`, `tools/gen_campus.py` and the `tools/campus_*.py` it uses, `params/cart.yaml`, the CAD and the
perception code are still in use: Unity is built from them, and rules 1 to 5, 7 and 8 apply as before. The
test rules in section 6 apply only to a change that touches the frozen files. A Unity result is "simulation
only" like a Gazebo one, and a Gazebo result says nothing about Unity until it is reproduced there.

## 1. Read the log first, update it last

Before doing anything: read `log/STATUS.md`, `log/BLOCKERS.md`, the newest ~10 entries in `log/LOG.md`, and any
relevant `log/DECISIONS.md` items. Do not redo work the log says is done. Do not reopen a recorded decision
without writing down why.

Before finishing: add a `log/LOG.md` entry (newest on top), update `log/STATUS.md` and `log/state.yaml`, and add
any new blocker or decision, **in the same pull request as the work**. "Wrote the code" is `in progress`.
`working` or `verified` needs linked evidence: a test output, a plot, a screenshot.

Why: agents do not remember earlier sessions, and three people plus many agent runs touch this repo.

## 2. One source of truth

Geometry, masses, motor limits and sensor specs live in `params/cart.yaml`. Generated files
(`*/models/cart/model.sdf`, worlds) are never edited by hand: change the params or the generator.
Adrian approves changes to kinematics and mass.

## 3. Secrets and personal data

- Never commit `.env` files, API keys, tokens, Discord webhook URLs, Wi-Fi or LTE credentials. Use `.env.example`
  with dummy values.
- Real values live in the team Discord's private resources channel. Check there.
- No PUIDs, personal emails or phone numbers. The grant proposals contain PUIDs and stay out of the repo.
- No camera footage or rosbags of real people. Real campus data later must have faces and plates blurred (IRB).
- A leaked secret is rotated first, cleaned up second.
- Agents never print secret values in logs, log entries or PR text.

## 4. Simulation is not evidence of real performance

Label every sim result "simulation only". Gazebo cannot reproduce glare, rain or snow.

## 5. Stop when a human must decide

If a task needs a decision only the team can make (a part, a budget line, a design trade), stop and record it in
`log/BLOCKERS.md` and open a GitHub issue labelled `needs-human` instead of guessing.

## 6. Working conventions

- Branches: `feat/...`, `fix/...`, `docs/...`, `spike/...`. Pull requests need one human review and passing tests.
- Run `bash tests/ros_smoke.sh` and `python tests/drive_test.py --lip 0.03` before claiming the sim works.
  Read the drive test's `passed_bump`, `passed_step` and `passed_ramp`, or add `--must-pass`: without it the test
  exits 0 even when the cart stops at a lip. A pass needs the cart on the track and up on the landing.
  CI requires 20 mm and reports 30 mm, which flips with half a kilogram.
- After any change to the cart's masses, wheel or caster positions, or braking, run
  `python tests/brake_tip_test.py`: the driven wheels are in front, so a hard stop can tip the cart forward.
- After any change to who may command the cart (`cart_bringup/config/`, `control.launch.py`, a teleop tool),
  run `python tests/teleop_mux_check.py`: gamepad over keyboard over autonomy, all through the safety monitor.
  After a change to `tools/wasd_teleop.py`, also `python tests/teleop_quit_check.py`: Ctrl-C and X must both
  end with a stop command (with `--raw` nothing else stops the cart).
- After any change to the campus ground (`tools/campus_ground.py`, `tools/campus_lidar.py`, `tools/campus_roads.py`,
  `worlds_src/`), run `python tests/campus_curb_test.py`: the raised ground is one collision mesh, and a bad mesh
  lets the cart drive under the lawn without any error. Along the route the car surfaces are outlines traced
  from the 15 cm aerial photo (`tools/campus_roads.py`; look at its `--look` pictures before committing its
  output). Street View says what a strip is, never where its edge is, and on the campus paths it is from 2011.
- After any change to the lawn as a surface (`ground.turf`, the turf code in `tools/campus_ground.py`,
  `cart_gazebo/plugins/terrain_drag.py`), run `python tests/campus_grass_test.py --torque 2.26 --grip 0.5`
  (about 4 minutes), then the curb test and the route drive: the cart must get clearly less far on grass, still
  move, and get back onto the walk. A ground surface's friction does nothing in this simulator build, only the
  wheels' own counts; grass is rolling resistance from that plugin. Its numbers are estimates, never evidence
  about the real cart on real grass.
- After any change to how the campus ground looks (`tools/campus_paint.py`, walkway lines, site patches), rebuild
  and run `python tests/campus_ground_look_check.py` (no simulator): road level must be dark, the route light,
  lawns green, the diagonal drive's curbs straight. The picture is painted from the same edge as the heights, so
  it cannot show that the edge is wrong.
- After any change to walkway lines (`path_corrections`, `extra_paths`, the OpenStreetMap extract), run
  `python tools/gen_campus.py` (it rewrites the committed route graph and map: commit both), rebuild and run
  `python tests/campus_walk_lines_check.py` (no simulator): every line the 15 cm photo can measure must lie on
  the middle of its walk, and the committed graph must be the built one. `python tools/campus_walk_fit.py
  --yaml --look <dir>` says where a line should be; look at its pictures before writing a correction. Then the
  curb test and the route drive: a moved line moves its curb ramps and the route. The route drive fails when
  more than 2 m of it is on lawn (`metres_driven_on`); `python tools/campus_surface.py lines` lists lines over
  lawn or through a solid building. Links well inside a building or in through one wall and out through
  another are marked `indoor` by the generator (`indoor_links` in `worlds_src/pnw_hammond_extra.yaml` lists the
  ones it cannot tell, with sources) and no route is planned over them: the cart never goes indoors
  (`python tools/campus_surface.py indoor`).
- After any change to building details (`worlds_src/pnw_hammond_building_details.yaml`,
  `tools/campus_buildings.py`), run `python tests/campus_buildings_check.py` (no simulator), then
  `python tests/campus_covered_walkway_test.py` (about 30 minutes): the cart must drive under a roof and beside
  columns without stopping, and stop for a table in its lane. Every entry in that file names its source;
  Street View gives counts and kinds, never lengths (`street-view-survey` skill).
- After any change to how buildings and trees look (`tools/campus_looks.py`, `worlds_src/assets/`,
  `tools/blender/`, a `facade:` entry), run `python tests/campus_looks_check.py` (no simulator), rebuild, look at
  pictures, then `python tests/campus_covered_walkway_test.py`: the LiDARs see visual meshes, so a panel that
  stands off its wall moves what they measure. The looks never change a collision, a height or a trunk. Google's
  3D tiles and photos are never a texture or geometry (`docs/campus-sources.md`); Blender scripts make ours.
- After any change to the ToF pose, the curb detector or the safety monitor, run
  `python tests/campus_drop_test.py` (about 9 minutes): the cart must stop before a curb and drive down a ramp.
  Add `--ai false`: stopping must work without the camera node, the Jetson's half (D-015).
- After any change to the LiDAR pose, the cart's outline or the safety monitor, run
  `python tests/furniture_detection_test.py` (about 20 minutes): a LiDAR low enough to see its own brackets
  stops the cart for good. Run it once more with `--lidar3d false`: without the 3D LiDAR the cart
  drives under a bench seat, and that row must keep showing it until the part is real.
- After moving a bought part or changing its mass, run `python tools/placement_search.py` and
  `python tools/power_budget.py` from `tools/`, then the drive and brake tests. Lips are limited by one caster
  meeting the lip alone, not by the driven wheels (`docs/reports/2026-12-04-lip-margin/`): do not try to fix
  them with wheel size, torque or gearing.
- The forward 3D LiDAR (`sensors.lidar3d`, Unitree L2) is approved (D-017) but not bought or bench-checked: its
  simulator results are not evidence about the real unit. It can add a stop and
  never remove one; `perception.launch.py lidar3d:=false` and `gen_model.py --no-lidar3d` give the cart without it.
- Research goals and tasks are GitHub issues (`goals/research_goals.yaml` seeds them). The team Discord's
  `#goals` channel shows issue and PR activity through a GitHub webhook; there is no bot.
- The default physics engine is DART. The cart is two driven wheels and two swivel casters (D-013); the
  six-wheel rocker-bogie and its differential are in git history and `docs/spikes/`.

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
`sim-run` over the generic `gazebo` skill). Don't add hooks from third-party skill packs.
