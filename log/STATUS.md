# Status

_Rewritten to be true right now. Last update: 2026-12-01 by Claude (Opus), with Jih._

## Per deliverable

| Deliverable | State |
| --- | --- |
| params → Gazebo model | working |
| Rocker-bogie differential in sim | verified (spike 2026-12-01) |
| Sensors in sim | in progress: IMU, LiDAR, colour camera work; specs are placeholders |
| Worlds | in progress: test track only |
| ROS 2 launch + bridge | working |
| CAD (build123d) | not started |
| Perception | not started |
| Evaluation harness | not started |
| Repo / CI | in progress: local repo, not on GitHub yet, no CI |
| Dev env | in progress: conda/RoboStack on Linux verified; Mac, Windows, container not verified |
| Team goals bot (Discord) | in progress: code written and tested offline, not deployed |

## Done (with proof)

- Cart generated from `params/cart.yaml`, 30.0 kg, fits the 680 × 560 × 550 mm envelope: `python tools/gen_model.py`
- Differential spike: body stays within 6°, climbs 30 mm at continuous torque, 35 mm at half stall:
  `docs/spikes/2026-12-01-rocker-differential.md`
- ROS 2 smoke test passes headless: all 5 sensor/odometry topics at rate, cart drives on `/cmd_vel`

## In progress

- Research goals for Adrian, Ian, Hunter, Electrical: `goals/research_goals.yaml`, loaded into the Discord bot

## Missing / not started

- Datasheet pass for every sensor (OAK-D Lite stereo/depth, TF-Luna, JSN-SR04T, BNO085 noise, RPLIDAR C1 noise)
- SULB → Calumet Hall world (blocked on the route survey), lighting presets, pedestrians
- build123d CAD + STEP for Adrian; GitHub org + repo; CI; dev container

## Broken / known issues

- `/joint_states` publishes every physics step (~1000 Hz); the rate setting is ignored by gz-sim 8.10
- Camera reaches ~11–12 Hz of the configured 15 Hz with software rendering on 2 CPU cores
- `gz sim` and `parameter_bridge` exit with errors on shutdown (signal); harmless

## Blocked

- Real walkway world: route survey (see `log/BLOCKERS.md`)
- Real geometry: no chassis CAD exists; params are first guesses for Adrian

## Next up

1. Seed the GitHub org + repo, push this, turn on secret scanning
2. Datasheet pass and add OAK-D Lite stereo depth, TF-Luna, ultrasonics
3. build123d v0 of the cart from the same params, STEP + renders for Adrian
4. Deploy the goals bot to the team Discord
5. Dev container + CI running `tests/drive_test.py` headless
