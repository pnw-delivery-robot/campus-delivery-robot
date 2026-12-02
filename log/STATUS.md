# Status

_Rewritten to be true right now. Last update: 2026-12-02 by Claude, with Jih._

## Per deliverable

| Deliverable | State |
| --- | --- |
| Cart design v2 (bare bones, D-013) | in progress: decided on paper with proof (`docs/design-v2.md`, base-sizing report); params, model, CAD and tests not rebuilt |
| params → Gazebo model | working for the six-wheel cart, which D-013 replaces (CAD meshes as visuals, boxes as collisions) |
| Rocker-bogie differential in sim | verified (spike 2026-12-01); retired by D-013 |
| Sensors in sim | in progress: IMU, LiDAR, colour camera, 2 × VL53L1X (two zones each) work; LiDAR/ToF/OAK-D size from datasheets; depth, ultrasonics, IMU noise not yet |
| Worlds | in progress: test track; PNW Hammond campus from OSM + 2023 aerial photo + public lidar: car surfaces at road level, lawns and walkways 0.15 m higher, 104 generated curb ramps, 1,110 real trees, 12 walking people, day/dusk/night; plain facades, Calumet Hall traced ±5 m, ramps and curbs not surveyed |
| ROS 2 launch + bridge | working |
| CAD (build123d) | working, concept v0 of the six-wheel cart: STEP, renders, sim meshes, automatic checks; v2 not drawn |
| Routing interface (Andre) | in progress: interfaces verified; campus route graph generated from OSM (279 nodes, 666 edges, SULB → Calumet Hall 364 m), unsurveyed |
| Perception | in progress: MVP runs in sim (LiDAR tracks, ToF curbs, camera overlay, safety monitor); curb ramps passed and curbs stopped for with the two-zone VL53L1X detector; no camera detector, no depth, not on hardware |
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
  checked on paper: tray layout fits, LiDAR and camera poses pass; ToF is now the VL53L1X at its new pose:
  `docs/reports/2026-12-02-placement/`
- Decisions D-011: VL53L1X, 7 motors, 20 Ah battery, spending order under $4,000: `docs/budget-plan-2026-12.md`
- Campus checked in Street View (2011 inside, 2024 on the streets): `worlds_src/pnw_hammond_street_survey.yaml`

- Roadmap with gates and a to-do list per team: `docs/roadmap.md` (live copy: the Roadmap issue)

- Campus accuracy checked against lidar (10 of 17 buildings; heights now measured): `docs/campus-accuracy.md`
- Architecture, layer by layer, with what is missing: `docs/architecture.md`

- Base and motors for the bare-bones cart, SIMULATION ONLY plus hand numbers: skid steer does not turn with
  the small motors; two driven wheels and casters do; two 37D motors are too small; goBILDA 5203 71.2:1
  carries the ramp at 14 % of stall: `docs/reports/2026-12-02-base-sizing/` (128 runs)
- Decision D-013 and the v2 design with sources: `docs/design-v2.md`; buying list $2,842.26

## In progress

- Research goals for Adrian, Ian, Hunter, Electrical, route survey: `goals/research_goals.yaml` → GitHub issues
- GitHub: branch protection and the org Project board (repos, wiki, issues and CI are done)

## Missing / not started

- **Localisation and navigation**: no SLAM, no odometry fusion, no Nav2. Simulated drives use Gazebo's true position

- Datasheet pass for OAK-D Lite stereo/FOV, JSN-SR04T, BNO085 noise (`docs/sensors.md` lists the gaps)
- Surveyed SULB → Calumet Hall data (doors, lips, ramps, curb cuts), pedestrians, Nav2 + SLAM bringup
- Perception: camera detector (RF-DETR) untested, no stereo depth, no real data
- Dev container; Mac/Windows verification

## Broken / known issues

- **The model, CAD and tests are one design behind**: they describe the six-wheel cart that D-013 replaces.
  That cart cannot skid-steer at rated torque (simulation), which is why it was replaced; the campus drive
  test still runs it at stall torque as a what-if.
- v2 on paper: a 30 mm lip from a standstill needs near-stall torque; forward tip under hard braking
  downhill is a hand estimate; RTK corrections have no internet link yet.

- Curb sensing (two-zone VL53L1X) and 2.5 m/s² safety braking exist only in simulation; drops under about
  6 cm are not flagged by design. See `docs/reports/2026-12-02-placement/`.

- `/joint_states` publishes every physics step (~1000 Hz); the rate setting is ignored by gz-sim 8.10
- Camera reaches ~8.5 Hz of 15 Hz with software rendering on 2 CPU cores (smoke test passes it at ≥ 50 % with a WARN)
- `gz sim` and `parameter_bridge` exit with errors on shutdown (signal); harmless

## Blocked

- Real walkway world and route graph: route survey (RG-R1)
- Real geometry: CAD v0 is a concept; Adrian decides the real one (RG-A1, RG-A3)

## Next up

0. Rebuild `params/cart.yaml`, the Gazebo model, the CAD and the tests for the v2 cart (D-013); braking and
   tip test first; re-run the curb and drop tests
1. Owners confirm D-013: motor and wheel, 12 V battery, GPS first; then order plan v2
2. Walk the route with a ruler: every lip over 10 mm (issue #14)
3. Branch protection on main; org Project board
4. Jih: Discord `#goals` channel + GitHub webhook (instructions in the wiki, How We Work)
5. Datasheet pass for the remaining sensors, then OAK-D Lite stereo depth in sim
6. Dev container; verify the Mac and Windows setups
