---
name: sim-run
description: Launch the campus delivery cart simulation headless (or with GUI), drive it with a scripted or teleop command, record a rosbag (MCAP), take pictures, and view it in Foxglove or RViz. Use whenever someone needs the sim running, a recording, or evidence from a drive.
---

# Running the simulation

Environment: the `cart-sim` conda env (environment.yml) or the dev container; workspace built
with `colcon build` and sourced (`source install/setup.bash`).

## Launch

```bash
ros2 launch cart_bringup sim.launch.py                 # headless: works on every machine and in CI
ros2 launch cart_bringup sim.launch.py gui:=true       # Gazebo window: Linux with a GPU, or WSLg
ros2 launch cart_bringup sim.launch.py world:=/abs/path/world.sdf
```

Campus (PNW Hammond from OpenStreetMap, 12 people walking, street furniture, perception running):

```bash
ros2 launch cart_bringup campus.launch.py                        # the cart drives SULB -> Calumet Hall
ros2 launch cart_bringup campus.launch.py gamepad:=true          # a gamepad takes over while LB / L1 is held
python tools/wasd_teleop.py                                       # keyboard takes over while a key is held
ros2 launch cart_bringup campus.launch.py lighting:=night foxglove:=true
ros2 launch cart_bringup campus.launch.py follow_route:=false     # you drive: publish /cmd_vel_in
ros2 launch cart_bringup campus.launch.py pose:=truth             # follow the route on Gazebo's true position (the old way)
ros2 launch cart_bringup campus.launch.py gps:=plain              # GPS without RTK corrections (also: float, none)
```

In the campus launch, planners publish **`/cmd_vel_in`**; the perception safety monitor turns it into
`/cmd_vel`. Runs at ~0.3x real time on 2 CPU cores with software rendering.

Topics (ROS 2): `/cmd_vel` in; `/odom`, `/tf`, `/joint_states`, `/imu`, `/scan` (240° LiDAR),
`/camera/image`, `/tof/left`, `/tof/right`, `/ground_truth` (perfect pose, for evaluation only),
`/clock`.

## Drive

```bash
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.5}}"     # straight
ros2 topic pub -r 10 /cmd_vel geometry_msgs/msg/Twist "{angular: {z: 0.5}}"    # turn in place
```

Scripted, repeatable runs: `python tests/drive_test.py` (Gazebo-only, JSON result) or
`python tests/ros_drive_check.py` (ROS side) with the sim launched.

## Record

```bash
mkdir -p rosbags
ros2 bag record -s mcap -o rosbags/$(date +%Y%m%d-%H%M)-<what> \
  /clock /tf /odom /ground_truth /joint_states /imu /scan /camera/image /tof/left /tof/right
```

`rosbags/` is git-ignored. Sim bags hold no people, but keep the habit: recordings of real people
never go in git (IRB).

## See it

- Pictures without a GUI: `python tools/snapshot.py --out docs/img`.
- Foxglove (all OSes, browser): run `foxglove_bridge` next to the sim and open Foxglove in a browser
  at `ws://localhost:8765`. Install it in the env with `ros-jazzy-foxglove-bridge` if missing.
- RViz: `rviz2`, fixed frame `odom`.

## Known behaviour

- Real-time factor ~0.65 with software rendering on 2 CPU cores; the camera reaches ~8 of 15 Hz.
  GPU machines run at real time.
- `gz sim` and `parameter_bridge` print errors on shutdown (signals). Harmless.

## How to verify

`bash tests/ros_smoke.sh` ends with `drove … m` and no FAIL lines.

## Driving by hand

`python tools/wasd_teleop.py` in a second terminal: W A S D, Space to stop, X to quit. It publishes to
`/cmd_vel_in` (the safety monitor still stops for people and curbs); `--raw` goes straight to `/cmd_vel`.
Launch with `follow_route:=false` so the route follower does not fight you, and `gui:=true` to watch.

