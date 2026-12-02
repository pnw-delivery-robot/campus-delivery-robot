# Status

_Rewritten to be true right now. Last update: 2026-12-02 by Claude, with Jih._

## Per deliverable

| Deliverable | State |
| --- | --- |
| params → Gazebo model | working (CAD meshes as visuals, boxes as collisions) |
| Rocker-bogie differential in sim | verified (spike 2026-12-01) |
| Sensors in sim | in progress (ToF modelled as TF-Luna, budget buys VL53L1X): IMU, LiDAR, colour camera, 2 × TF-Luna work; LiDAR/ToF/OAK-D size from datasheets; depth, ultrasonics, IMU noise not yet |
| Worlds | in progress: test track; PNW Hammond campus from OSM + 2023 aerial photo + public lidar: car surfaces at road level, lawns and walkways 0.15 m higher, 104 generated curb ramps, 1,110 real trees, 12 walking people, day/dusk/night; plain facades, Calumet Hall traced ±5 m, ramps and curbs not surveyed |
| ROS 2 launch + bridge | working |
| CAD (build123d) | working, concept v0: STEP, renders, sim meshes, automatic checks |
| Routing interface (Andre) | in progress: interfaces verified; campus route graph generated from OSM (279 nodes, 666 edges, SULB → Calumet Hall 364 m), unsurveyed |
| Perception | in progress: MVP runs in sim (LiDAR tracks, ToF curbs, camera overlay, safety monitor); stalls at curb ramps on the new two-level campus (ToF reads a 1:12 ramp as a drop); no camera detector, no depth, not on hardware |
| Evaluation harness | in progress: live-sim scoring vs ground truth (people, curbs); no rosbag input, no baselines |
| Repo / CI | in progress: 5 public repos pushed (pnw-delivery-robot), wiki 9 pages, 14 research-goal issues seeded; CI green on GitHub (params, gitleaks, CAD checks, ROS smoke + drive test; run 46778703229); branch protection not set |
| Dev env | in progress: conda/RoboStack on Linux verified; Mac, Windows, container not verified |
| Team goals | in progress: goals as GitHub issues + Discord `#goals` channel webhook (bot removed, D-006) |
| Agent skills | working: 18 project skills + 19 vendored (`.claude/skills/VENDORED.md`) |
| Robustness (domain randomization) | working: 200-run batch on the test track, turning test (spike 2026-12-01) |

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

- Domain randomization, 200 flawed carts: 93 % finish the test track; full-width steps ≥ 30 mm are the weak
  point (77 %): `docs/spikes/2026-12-01-domain-randomization/`
- Campus world + route graph from OSM; SULB → Calumet Hall is 276 m of walkway, no street crossing:
  `docs/img/pnw_hammond_map.png`

- Perception MVP, SIMULATION ONLY: 97 % of people within 3 m tracked, 0 false tracks, 0 collisions on the
  campus route; position error 12.5 cm (target 10); ToF warns only 0.17–0.29 m ahead:
  `docs/reports/2026-12-02-perception-mvp/`

- Campus ground levels, SIMULATION ONLY: curbs stop the cart from four directions and ramps let it up
  (6/6), SULB → Calumet Hall reached with three drive crossings (360 m, 407 s):
  `docs/reports/2026-12-02-campus-levels/`

- Bought parts listed with sizes (`params/components.yaml`) and placed in the CAD (`cart_inside`); placement
  checked on paper: tray layout fits, LiDAR and camera poses pass, ToF pose and sensor model do not match
  what is being bought: `docs/reports/2026-12-02-placement/`
- Campus checked in Street View (2011 inside, 2024 on the streets): `worlds_src/pnw_hammond_street_survey.yaml`

## In progress

- Research goals for Adrian, Ian, Hunter, Electrical, route survey: `goals/research_goals.yaml` → GitHub issues
- GitHub: branch protection and the org Project board (repos, wiki, issues and CI are done)

## Missing / not started

- Datasheet pass for OAK-D Lite stereo/FOV, JSN-SR04T, BNO085 noise (`docs/sensors.md` lists the gaps)
- Surveyed SULB → Calumet Hall data (doors, lips, ramps, curb cuts), pedestrians, Nav2 + SLAM bringup
- Perception: camera detector (RF-DETR) untested, no stereo depth, no real data
- Dev container; Mac/Windows verification

## Broken / known issues

- **The cart cannot skid-steer at rated motor torque** (simulation): no turning at 0.56 or 1.13 N·m per
  wheel, partial at stall. Needs a steering decision (RG-D7). Until then the campus drive test runs at
  stall torque as a what-if.

- **With perception on, the cart stalls at the first straight-on curb ramp downhill** (simulation, 47 m into
  the campus route): the ToF curb detector reads a legal 1:12 ramp as a drop-off (7 cm more range, threshold
  4.5 cm) and the safety monitor has no way out. Decision needed: `docs/reports/2026-12-02-campus-levels/`.
  The 97 % / 0-false-track numbers of the perception MVP report are from the old flat world.

- `/joint_states` publishes every physics step (~1000 Hz); the rate setting is ignored by gz-sim 8.10
- Camera reaches ~8.5 Hz of 15 Hz with software rendering on 2 CPU cores (smoke test passes it at ≥ 50 % with a WARN)
- Suspension stops limited to rocker ±10°, bogie ±15° by the inboard motors hitting the tray (D-005)
- `gz sim` and `parameter_bridge` exit with errors on shutdown (signal); harmless

## Blocked

- Real walkway world and route graph: route survey (RG-R1)
- Real geometry: CAD v0 is a concept; Adrian decides the real one (RG-A1, RG-A3)

## Next up

1. Branch protection on main; org Project board
2. Steering decision (RG-D7): corner steering vs stronger motors vs geometry
3. Jih: Discord `#goals` channel + GitHub webhook (instructions in the wiki, How We Work)
4. Adrian: review CAD v0 and the suspension-stop problem (D-005)
5. Datasheet pass for the remaining sensors, then OAK-D Lite stereo depth in sim
6. Dev container; verify the Mac and Windows setups
