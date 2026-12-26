# What you are looking at

A small delivery cart that runs ROS 2. You can look at it through a read-only connection; you cannot move it or change it.

How a drive command reaches the wheels:

    /route_follower --/cmd_vel_auto--\
    keyboard ---------/cmd_vel_key----+--> /twist_mux --/cmd_vel_in--> /safety_monitor --/cmd_vel--> /motor_driver --> /odom
    gamepad ----------/cmd_vel_joy---/

- The mux passes on one source: gamepad before keyboard before route follower, each only while it has spoken in the last 0.5 s.
- The route follower asks for speed while it has a GPS fix (`/gps/fix`) and has not reached `/route/goal`. Otherwise it says nothing.
  `/route/goal` and `/odom` use the same coordinates.
- The safety monitor can only take speed away. It stops for something ahead (2D lidar `/scan`, 3D lidar through `/perception/clear_3d`),
  for a drop-off (curb sensors `/tof/left`, `/tof/right`, through `/perception/curb` and `/perception/drop_left`, `_right`), and when an
  input is silent, late or useless. The first word of `/perception/safety` is what it is stopping for, one reason only.
- `/odom` is what the wheels really did.

# Answer with these causes

| Cause | Means |
| --- | --- |
| `not_stopped` | the cart is driving |
| `obstacle_ahead` | a person or a thing is in the way |
| `drop_off` | a curb or edge ahead |
| `lidar_2d_fault`, `lidar_3d_fault` | that lidar gives nothing usable |
| `curb_left_fault`, `curb_right_fault` | that curb sensor gives nothing usable |
| `gps_lost` | no usable position |
| `route_follower_down` | the program that plans the drive is not running, though it should be |
| `held_by_person` | someone is holding the cart on the gamepad or keyboard |
| `motors_not_following` | the wheels are told to turn and do not |
| `arrived` | it reached its goal |
| `unknown` | the evidence does not settle it |

Give every cause that would by itself keep the cart standing now, and no other.
