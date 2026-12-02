# Status

_Rewritten to be true right now. Last update: 2026-12-02 by Claude, with Jih._

## Per deliverable

| Deliverable | State |
| --- | --- |
| Cart design v2 (bare bones, D-013, D-014) | working in simulation and CAD: params v0.3, model, CAD, placement check and all tests rebuilt (`docs/reports/2026-12-02-cart-v2/`); owners' review open; nothing on hardware |
| params → Gazebo model | working: two driven wheels, two swivel casters, tip check in the generator (CAD meshes as visuals, boxes as collisions) |
| Manual driving | working in simulation: gamepad over keyboard over autonomy through one mux and the safety monitor; no real gamepad tried |
| Rocker-bogie differential in sim | verified (spike 2026-12-01); retired by D-013 |
| Sensors in sim | in progress: IMU, LiDAR (230° arc), colour camera, 2 × VL53L1X (two zones each) work; LiDAR/ToF/OAK-D size from datasheets; depth, IMU noise, GPS not yet |
| Worlds | in progress: test track; PNW Hammond campus from OSM + 2023 aerial photo + public lidar: car surfaces at road level, lawns and walkways 0.15 m higher, 104 generated curb ramps, 1,110 real trees, 12 walking people, day/dusk/night; plain facades, Calumet Hall traced ±5 m, ramps and curbs not surveyed |
| ROS 2 launch + bridge | working |
| CAD (build123d) | working, concept v2: open frame, bucket, mast, casters, parts on the deck; STEP, renders, sim meshes, automatic checks |
| Routing interface (Andre) | in progress: interfaces verified; campus route graph generated from OSM (279 nodes, 666 edges, SULB → Calumet Hall 364 m), unsurveyed |
| Perception | in progress: MVP runs in sim on the new cart (LiDAR tracks, ToF curbs, camera overlay, safety monitor); curbs stopped for and ramps passed (4/4); more false tracks and a larger position error than on the six-wheel cart; no camera detector, no depth, not on hardware |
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
- Decision D-013 and the v2 design with sources: `docs/design-v2.md`; buying list $2,849.26

- Cart v2 rebuilt, SIMULATION ONLY (`docs/reports/2026-12-02-cart-v2/`): turns at 100 % of the commanded rate;
  30 mm obstacle track passed at 0.6 m/s; no caster lift braking at 2.5 m/s² down a 1:12 ramp with 5 kg at
  the bucket rim; campus curbs 6/6; curb sensing 4/4 (stops 0.40 m before the edge); SULB → Calumet Hall
  reached at the params torque, 358 m in 428 s; manual takeover by (faked) gamepad and hand-back
- CAD v2: `cad/checks.json` all pass (645 × 540 × 851 mm, clearance 70 mm, bucket 30 L); renders in `cad/renders/`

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

- **Perception is worse on the new cart** (simulation, first 240 s of the route): 134 false-track samples
  (precision 0.87, was 0.97) and median position error 0.16 m (was 0.09, target 0.10); recall is unchanged
  and there were no collisions. Cause not established; likely the LiDAR plane tipping with the body on ramps.
- A 30 mm lip met at 0.3 m/s or from a standstill stops the cart (simulation); it passes at 0.6 m/s.
- Nothing looks behind the cart: 230° LiDAR arc, no rear camera, and the tail swings in a turn on the spot.
- RTK corrections have no internet link yet (phone hotspot, or our own base station: `docs/design-v2.md`).
- Older reports (perception MVP, campus levels, placement, domain randomization) were made with the
  six-wheel cart; only `docs/reports/2026-12-02-cart-v2/` describes the current one.

- Curb sensing (two-zone VL53L1X) and 2.5 m/s² safety braking exist only in simulation; drops under about
  6 cm are not flagged by design. See `docs/reports/2026-12-02-placement/`.

- `/joint_states` publishes every physics step (~1000 Hz); the rate setting is ignored by gz-sim 8.10
- Camera reaches ~8.5 Hz of 15 Hz with software rendering on 2 CPU cores (smoke test passes it at ≥ 50 % with a WARN)
- `gz sim` and `parameter_bridge` exit with errors on shutdown (signal); harmless

## Blocked

- Real walkway world and route graph: route survey (RG-R1)
- Real geometry: CAD v0 is a concept; Adrian decides the real one (RG-A1, RG-A3)

## Next up

0. Owners review D-013 and D-014 (Adrian: kinematics and mass; Ian, Hunter: motor, wheel, caster;
   Samudra, JacJac: 12 V battery); then order plan v2
1. Localisation in simulation: Nav2's GPS tutorial with `robot_localization` (the largest software gap)
1b. Perception: find why false tracks and position error grew on the new cart (try IMU-pitch ground rejection); then the full route, dusk and night
2. Walk the route with a ruler: every lip over 10 mm (issue #14)
3. Branch protection on main; org Project board
4. Jih: Discord `#goals` channel + GitHub webhook (instructions in the wiki, How We Work)
5. Datasheet pass for the remaining sensors, then OAK-D Lite stereo depth in sim
6. Dev container; verify the Mac and Windows setups
