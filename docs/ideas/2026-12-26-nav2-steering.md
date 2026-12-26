# Nav2 steers the cart round things instead of only stopping

| | |
| --- | --- |
| State | running |
| Who | Claude, for Jih |
| Tool and version | [Nav2](https://github.com/ros-navigation/navigation2) 1.3 for ROS 2 Jazzy, Apache-2.0 and others; MPPI controller, Smac Hybrid planner |
| Where it ran | computer only: the real Nav2 programs and the real safety monitor of pull request 74, with a simulated cart, lidar, curb sensors and people. Not Unity: it has no lidar and no ROS 2 link yet |

## Part 1: before the run

**We think this could work because** the cart stops for everything in front of it and then stays there. Most of what stands on a walk leaves
room to pass, and Nav2 is made for finding it.

**What we compare it with:** the cart that only stops. It reaches the end only when nothing stands on its line.

**Pass line**, on drives with new random numbers (seeds from 3000), each run once after the code is frozen:

1. With a way of 1.0 m or more: reaches the goal in 95 % of drives by day, and in 90 % in falling snow, standing still under 20 s in all.
2. With no way: calls a person within 30 s, in all drives.
3. Never touches a standing thing, never puts a wheel over an edge, never drives on when the safety monitor says stop: 0.
4. A long route in pieces (24 to 35 m, corners, a hairpin): reaches the end in 90 %.
5. When a sensor or a program dies: standing within 0.6 s. **We know this one fails:** braking at 0.8 m/s2 alone takes 0.7 s.

In every drive someone walks beside the cart, the brakes are weak (0.8 m/s2), the map lies up to 8 cm off and the heading drifts. The cart has
the outline of the newest drawing (pull request 73). In the snow drives the safety monitor reads the cloud with the flakes taken out, which
`cart_navigation` does not switch on by itself.

**We drop it if:** it touches anything the cart that only stops would not have touched, or it needs more than two rounds of fixes to pass line 1.

**What a pass would not prove:** anything about the real cart. The people, the snow and the lidar's noise are made up, the position is nearly
right, and nothing was timed on a Raspberry Pi or a Jetson.

Written on 26 December 2026, before the drives it judges. Earlier rounds, whose drives were used to fix faults, do not count here.
