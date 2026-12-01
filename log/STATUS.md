# Status

_Rewritten to be true right now. Last update: 2026-12-01 by Claude (Opus), with Jih._

## Per deliverable

| Deliverable | State |
| --- | --- |
| params → Gazebo model | working (CAD meshes as visuals, boxes as collisions) |
| Rocker-bogie differential in sim | verified (spike 2026-12-01) |
| Sensors in sim | in progress: IMU, LiDAR, colour camera, 2 × TF-Luna work; LiDAR/ToF/OAK-D size from datasheets; depth, ultrasonics, IMU noise not yet |
| Worlds | in progress: test track only |
| ROS 2 launch + bridge | working |
| CAD (build123d) | working, concept v0: STEP, renders, sim meshes, automatic checks |
| Routing interface (Andre) | in progress: Nav2 Route Server interfaces verified, no campus graph |
| Perception | not started |
| Evaluation harness | not started |
| Repo / CI | in progress: local repo, GitHub org exists, CI workflow written, not pushed yet |
| Dev env | in progress: conda/RoboStack on Linux verified; Mac, Windows, container not verified |
| Team goals | in progress: goals as GitHub issues + Discord `#goals` channel webhook (bot removed, D-006) |
| Agent skills | working: 15 project skills + 18 vendored (`.claude/skills/VENDORED.md`) |

## Done (with proof)

- Cart generated from `params/cart.yaml`, 30.0 kg, fits the 680 × 560 × 550 mm envelope: `python tools/gen_model.py`
- Differential spike: body stays within 6°, climbs 30 mm at continuous torque, 35 mm at half stall:
  `docs/spikes/2026-12-01-rocker-differential.md`
- ROS 2 smoke test passes headless, including `/tof/left`, `/tof/right` (0.36–0.41 m on flat ground)
- CAD v0: `cad/checks.json` all pass (envelope 650 × 530 × 550, suspension clean to rocker ±10° / bogie ±15°,
  clearance 56.5 mm, tub 24.1 L); renders in `cad/renders/`; Gazebo uses the CAD meshes (`docs/img/`)
- Nav2 Route Server on Jazzy: `/route_server/DynamicEdgesScorer/adjust_edges`, `/compute_route`,
  `/compute_and_track_route` confirmed (routing-interface skill)
- foxglove_bridge runs on port 8765

## In progress

- Research goals for Adrian, Ian, Hunter, Electrical, route survey: `goals/research_goals.yaml` → GitHub issues
- GitHub: push, wiki, board, branch protection

## Missing / not started

- Datasheet pass for OAK-D Lite stereo/FOV, JSN-SR04T, BNO085 noise (`docs/sensors.md` lists the gaps)
- SULB → Calumet Hall world and route graph (blocked on the route survey), lighting presets, pedestrians
- Dev container; Mac/Windows verification

## Broken / known issues

- `/joint_states` publishes every physics step (~1000 Hz); the rate setting is ignored by gz-sim 8.10
- Camera reaches ~8.5 Hz of 15 Hz with software rendering on 2 CPU cores (smoke test passes it at ≥ 50 % with a WARN)
- Suspension stops limited to rocker ±10°, bogie ±15° by the inboard motors hitting the tray (D-005)
- `gz sim` and `parameter_bridge` exit with errors on shutdown (signal); harmless

## Blocked

- Real walkway world and route graph: route survey (RG-R1)
- Real geometry: CAD v0 is a concept; Adrian decides the real one (RG-A1, RG-A3)

## Next up

1. Push to GitHub, seed issues, wiki, board, branch protection, secret scanning
2. Jih: Discord `#goals` channel + GitHub webhook (instructions in the wiki, How We Work)
3. Adrian: review CAD v0 and the suspension-stop problem (D-005)
4. Datasheet pass for the remaining sensors, then OAK-D Lite stereo depth in sim
5. Dev container; verify the Mac and Windows setups
