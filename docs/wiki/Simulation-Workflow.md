# Simulation workflow

> Simulation is for development, never for performance claims. Label results "simulation only".

| Command | What it does |
| --- | --- |
| `ros2 launch cart_bringup sim.launch.py` | cart on the test track, headless (`gui:=true` for the window) |
| `bash tests/ros_smoke.sh` | launch + check every topic + a 5 s drive |
| `python tests/drive_test.py --lip 0.03` | bump, step, ramp test without ROS, prints JSON |
| `python tools/snapshot.py` | pictures of the cart into `docs/img/` |
| `ros2 launch cart_bringup sim.launch.py world:=…/worlds/pnw_hammond.sdf` | the PNW Hammond campus (from OpenStreetMap) |
| `python tests/campus_route_drive.py --clutter 80 --seed 3` | drive SULB → Calumet Hall on the campus world |
| `python tools/dr_batch.py --runs 200 --jobs 4` | domain randomization: many flawed carts, which flaws break it |
| `python tests/turn_test.py --grid` | skid-steer turning vs torque and grip |

Topics: `/cmd_vel` in; `/odom`, `/tf`, `/imu`, `/scan`, `/camera/image`, `/tof/left`, `/tof/right`,
`/joint_states`, `/ground_truth` out.

Known problem: at rated motor torque the cart cannot turn (RG-D7); the campus drive above needs
`--torque 2.26 --grip 0.5` as a what-if until the steering decision.

![Campus map](https://raw.githubusercontent.com/pnw-delivery-robot/campus-delivery-robot/main/docs/img/pnw_hammond_map.png)

Adding a sensor: datasheet first (`docs/sensors.md`), then the `add-sensor` skill.
Adding a world: the `add-world` skill.
