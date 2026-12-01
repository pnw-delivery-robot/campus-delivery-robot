# Log (newest first, never edited after the fact)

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
