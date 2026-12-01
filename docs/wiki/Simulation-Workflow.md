# Simulation workflow

> Simulation is for development, never for performance claims. Label results "simulation only".

| Command | What it does |
| --- | --- |
| `ros2 launch cart_bringup sim.launch.py` | cart on the test track, headless (`gui:=true` for the window) |
| `bash tests/ros_smoke.sh` | launch + check every topic + a 5 s drive |
| `python tests/drive_test.py --lip 0.03` | bump, step, ramp test without ROS, prints JSON |
| `python tools/snapshot.py` | pictures of the cart into `docs/img/` |

Topics: `/cmd_vel` in; `/odom`, `/tf`, `/imu`, `/scan`, `/camera/image`, `/tof/left`, `/tof/right`,
`/joint_states`, `/ground_truth` out.

Adding a sensor: datasheet first (`docs/sensors.md`), then the `add-sensor` skill.
Adding a world: the `add-world` skill.
