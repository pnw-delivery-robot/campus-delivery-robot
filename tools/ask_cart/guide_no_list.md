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

# Answer

There is no list to choose from. Name the ONE part or setting that somebody has to repair so that the cart drives again, by its name on
the cart, and say which parts are fine although something points at them. In "causes" write one short sentence. If the evidence
does not settle it, say so.
