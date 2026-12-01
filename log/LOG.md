# Log (newest first, never edited after the fact)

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
