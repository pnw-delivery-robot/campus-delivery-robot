# Log (newest first, never edited after the fact)

## 2026-12-02 (campus ground levels and trees) · Claude with Jih · feat/perception-mvp · no issue
Goal: real trees, and roads versus walkways as real geometry with the right height differences, from data.
Did: fetched the public USGS lidar point cloud for the campus (12 tiles, 821,085 points, 2018) and committed
it; `tools/campus_lidar.py` derives car surfaces (asphalt has a weak laser echo; checked against the 2023
photo), 1,130 trees (position, height, crown) and height differences; `tools/campus_ground.py` builds two
ground levels (car surfaces at road level, lawns and walkways 0.15 m higher), 104 curb ramps at 1:12 with
warning strips where a walkway meets a car surface, the photo draped over both levels, curb faces, trees, and
one collision mesh; people, street furniture and the cart stand at the right height; `tests/campus_curb_test.py`
(in CI); `--start-at`, `--trace` on the route drive; D-010.
Measured (lidar): walkways are level with the lawn beside them (median -1 cm); where a car surface has a step
beside it the median is 14.5 cm, but only 36 % of edges have one. The model uses one 0.15 m curb everywhere.
Evidence (SIMULATION ONLY): `docs/reports/2026-12-02-campus-levels/` (curb test 6/6; SULB -> Calumet Hall
reached, 360 m, 407 s, three drive crossings), `docs/img/campus_levels_map.png`, `campus_curb_ramp.png`,
`campus_calumet.png`, `campus_trees.png`, `campus_aerial.png`.
Problems found: (1) ~3,500 collision boxes ran at 0.06x real time; one mesh runs at 1.5x. (2) With half the
curb faces wound backwards the cart drove through curbs and on underneath the lawn with no error. (3) With
perception on, the cart stalls at the top of a curb ramp: the ToF curb detector reads a legal 1:12 ramp as a
drop-off (new blocker; the perception numbers of the MVP report are from the flat world). (4) Sensors + people
now run at 0.21x real time (was 0.3x).
Not changed: the route graph (same 279 nodes, 666 edges, same ids). The curb detector and its threshold.
Didn't finish: night/dusk perception runs on the new world; surveyed ramps; benches and lamp posts from data;
lidar tiles for the far north and south of the photo; smooth diagonal curbs.

## 2026-12-02 (Calumet site) · Claude · feat/perception-mvp
Did: `site_patches` in `pnw_hammond_extra.yaml` (visual ground patches where the campus changed after the
2023 photo): lawn over the old parking lot at Calumet Hall, a 3 m apron and the courtyard walk.
Evidence: `docs/img/campus_calumet.png`. OSM street furniture still not fetched (Overpass 504, then the
OSM API was unreachable from the browser).

## 2026-12-02 (campus facades) · Claude · feat/perception-mvp
Did: generic window bands (visual only, one per floor on walls > 6 m) so buildings read as buildings in the
camera; re-rendered `docs/img/campus_*.png`. SULB -> Calumet Hall drive on the updated world: reached,
364 m, mean cross-track 0.11 m (what-if cart, SIMULATION ONLY,
`docs/spikes/2026-12-01-domain-randomization/campus_route_drive_v2.json`).
Tried: OSM trees, lamps, benches, entrances (Overpass busy, retrying).

## 2026-12-02 (campus replica) · Claude with Jih · feat/perception-mvp · no issue
Goal: make the Gazebo campus a closer copy of the real PNW Hammond campus, from public sources.
Did: Indiana GIO 2023 aerial photo (CC0) as the ground texture (0.5 m campus, 0.15 m route strip), 1 m lidar
DEM saved; Calumet Hall re-placed and re-shaped (U, 3 floors) from PNW's illustrated map scaled to the photo
(it had been ~30 m off); Gyte Science Building + annex traced from the photo (missing in OSM); floors and
colours for 7 buildings from published facts; courtyard walk and door point for Calumet Hall; street furniture
kept out of buildings; map drawn over the photo; `docs/campus-sources.md`; skill `campus-replica`.
Evidence: `docs/img/pnw_hammond_map.png`, `docs/img/campus_aerial.png`, `campus_calumet.png`, `campus_walkway.png`.
Problems found: DART heightmap collisions are wrong (boxes slide, heights off by metres), so the world stays
flat. The route graph changed (279 nodes, 666 edges; SULB -> Calumet Hall now 364 m): tell Andre.
The Concept3D API call was blocked as unauthorized; the map was read through its normal UI instead.
Didn't finish: facades, trees, entrances, curb cuts, slopes.

## 2026-12-02 (perception) · Claude with Jih · feat/perception-mvp · no issue
Goal: campus in Gazebo with ROS 2 running, and an MVP of the perception side.
Did: people in the campus world (`ped_N` models moved by `cart_gazebo/scripts/pedestrians.py`, ground truth
on /sim/pedestrians); `campus.launch.py`; what-if cart model (stall torque, grip 0.5, ToF 25 Hz) built next
to the params cart; `cart_perception` (lidar_obstacles, curb_detector, camera_fusion, safety_monitor,
core.py with unit tests); pure-pursuit `route_follower.py`; `tests/campus_perception_eval.py`,
`tests/curb_eval.py`; `tools/campus_snapshot.py` (written, not run yet).
Evidence: `docs/reports/2026-12-02-perception-mvp/` (SIMULATION ONLY).
Problems found: ToF curb warning is only 0.17-0.29 m ahead of the front tyre (30 deg pitch); the first
curb detector false-flagged on flat ground until it auto-zeroed at start-up; campus runs at ~0.3x real time
on 2 cores; position error 12.5 cm misses the 10 cm target.
Didn't finish: RF-DETR path, stereo depth, baselines, rosbag-based evaluation, campus pictures.
Next step: PNW source research to make the campus a closer replica.

## 2026-12-02 (CI) · Claude (Opus) · main · no issue
Goal: first CI run green.
Did: gitleaks Action needs a licence for org repos, switched to the gitleaks CLI 8.30.1; Gazebo's
sensors crashed on the runner (no OpenGL/EGL), so CI installs mesa EGL/GL drivers; the smoke test waits
45 s for Gazebo in CI (`SMOKE_WAIT`) and prints the simulator log on failure.
Evidence: GitHub Actions run 46778703229: params, secrets, cad, sim all passed.

## 2026-12-02 (later) · Claude (Opus) with Jih · main · no issue
Goal: get everything onto GitHub.
Did: installed the Claude GitHub App on pnw-delivery-robot (Jih approved in chat); pushed
campus-delivery-robot, rerouting, perception, firmware; filled .github through the web UI (the session
can't attach repos whose names start with a dot); ran "Seed research-goal issues" → issues #1–#14 with
labels and due-date milestones; wiki pages were created earlier through the web UI.
Evidence: `git ls-remote` shows main on all 5 repos; Actions run #1 of the seed workflow succeeded.
Didn't finish: branch protection, org Project board, CI's first result.

## 2026-12-02 · Claude (Opus) with Jih · no branch yet · no issue yet
Goal: create the GitHub repos, a replica of the PNW campus, Disney-style domain randomization, and
answer "is the wheel design good?".
Did: created 5 public repos in the pnw-delivery-robot org (core, rerouting, perception, firmware, .github)
with starter content (push pending: Claude GitHub App not installed); OSM extract of the Hammond campus
(`worlds_src/`), `tools/gen_campus.py` (world with buildings, walkways, roads, curbs, random clutter,
lighting presets; Nav2 route graph; map), Calumet Hall added by hand (not in OSM, position guessed);
`tools/dr_batch.py` + per-wheel friction/torque and payload in `gen_model.py`; `tests/turn_test.py`;
`tests/campus_route_drive.py`; skill `sim-robustness`; add-world skill updated; goal RG-D7; D-008, D-009.
Evidence: `docs/spikes/2026-12-01-domain-randomization/` (200 runs, 93 % finish; turning table),
`docs/img/pnw_hammond_map.png` (SULB → Calumet Hall 276 m, 0 street crossings).
Problems found: the cart cannot turn at rated torque (skid-steer scrub > motor yaw moment); hundreds of
separate static links made Gazebo crawl (merged into one link per layer); the SULB route node touches
the building, so the cart spawns 3 m along the route.
Didn't finish: pushing; campus drive at rated torque (impossible until RG-D7); pedestrians; Nav2 bringup.
Next step: install the GitHub App and push; steering decision.

## 2026-12-01 (later) · Claude (Opus) with Jih · no branch yet · no issue yet
Goal: CAD that looks like the reference renders, CAD → sim pipeline, more skills and references,
replace the goals bot with GitHub issues + a Discord channel, prepare the GitHub org.
Did: build123d CAD v0 (`cad/src/`: body, arms with motors, wheels, assembly, checks, exports);
STEP + 6 renders + 7 GLB sim meshes; gen_model.py uses the meshes as visuals; TF-Luna ToF sensors in
sim and bridge; params v0.2.0 (suspension stops, body volumes, sensor poses and sizes from datasheets);
docs/sensors.md and docs/references.md with sources; tools/compare_renders.py; Nav2 Route Server,
ros2 CLI extensions and foxglove_bridge added to environment.yml and checked; 15 project skills and
18 vendored skills (VENDORED.md); removed discord-bot/; CLAUDE.md sections 7–8; README rewritten.
Evidence: `cad/checks.json` (all pass), `cad/renders/*.png`, `docs/img/cart_three_quarter.png`,
`bash tests/ros_smoke.sh` → all OK (camera WARN 8.5 Hz), `python tests/drive_test.py --lip 0.03` → bump,
step, ramp pass, differential error 0.56°.
Changed files: params/cart.yaml, tools/gen_model.py, tools/snapshot.py, tests/ros_drive_check.py,
cart_gazebo/config/bridge.yaml, environment.yml, cad/, cart_description/meshes/, .claude/, docs/, README.md,
CLAUDE.md, .gitignore, log/; deleted discord-bot/.
Problems found: inboard motors hit the tray past rocker 10° / bogie 15° (D-005). GLB from `cad` is Y-up in
metres via a root transform, so the SDF mesh visual needs roll +90°. The `cad` CLI sends telemetry unless
turned off. The reference SolidWorks snapshot is an assembly with no part files: style reference only.
Didn't finish: GitHub push, wiki, board; stereo depth; ultrasonics; real world.
Next step: push to GitHub and seed the issues; Adrian reviews the CAD and the stop limits.

## 2026-12-01 · Claude (Opus) with Jih · no branch yet · no issue yet
Goal: stand up the Gazebo + ROS 2 sim and answer whether the rocker-bogie differential can be simulated.
Did: params/cart.yaml (first-guess geometry), SDF generator with param checks, test-track world, headless
drive test, ROS 2 packages (cart_description, cart_gazebo, cart_bringup), bridge, smoke test, snapshot tool.
Evidence: docs/spikes/2026-12-01-rocker-differential.md (+ plot, runs/), docs/img/cart_three_quarter.png,
`bash tests/ros_smoke.sh` → all OK.
Changed files: everything (first commit).
Problems found: DART refuses `<mimic>`; Bullet stalls at 40 mm bumps. Used a Python spring coupler instead.
Installing `compilers` upgraded libabseil and broke parameter_bridge; pinned libabseil=20260526.
Lip limit is ~30 mm at continuous torque, not ~40 mm as the components doc said.
Didn't finish: sensor datasheet pass, real world, CAD, CI, container, Mac/Windows verification.
Next step: GitHub org + repo, then sensors.
