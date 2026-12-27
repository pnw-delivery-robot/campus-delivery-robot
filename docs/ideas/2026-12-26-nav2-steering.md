# Nav2 steers the cart round things instead of only stopping

| | |
| --- | --- |
| State | short drives pass, long routes fail; merged on Jih's yes on 27 December 2026, simulation only |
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

## Part 2: after the run

**Simulation only.** 72 drives (seeds 3000 to 3006), each run once, with the code of commit 6477c52 and the safety monitor of pull request 74 at
64ae0b7.

| Pass line | Result |
| --- | --- |
| 1. A way of 1.0 m or more | **passed.** By day 23 of 23 reach the goal, in snow 16 of 16. Longest stand 9 s |
| 2. No way | **passed.** 10 of 10 call a person, the slowest after 13.5 s |
| 3. Never touch, never over an edge, never drive on | 0 in the 54 short drives. **1 contact in the 18 long ones**, by a mistake in the test (below), so not a clean pass |
| 4. A long route in pieces | **failed.** 12 of 15 (80 %, the line is 90 %) |
| 5. A sensor or a program dies | **failed, as said before.** 0.95 to 1.53 s, 0 of 5 within 0.6 s |

Two starts that must not happen (no map, looking the wrong way) did not, and a child who stepped out close in front was not touched.

Half of the snow drives had flakes on 0.8 % of the beams and half on 2.5 %. A car's lidar counted 0.04 to 2.5 % within
a few metres, from light to extreme snow ([CADC](https://arxiv.org/abs/2001.10117)). Nobody knows the share for the L2.

**What went wrong**

- *The 35 m route, once.* The simulated position had drifted 1.2 m sideways, so the planner saw no way and a person was called. The cart needs a real
  position before it drives a route.
- *The hairpin, twice.* Once the 2D lidar's messages never reached the safety monitor; the cart did not start and called a person. Once the cart
  got stuck in the turn. In that drive our test had also put the walking person inside the cart at the start, which is the one contact.
- *The hairpin again, with the person placed right* (5 drives afterwards, no pass line): 2 of 5 reach the end, 3 stop in the turn and call a person.
  **The cart cannot be trusted with a route that doubles back within 1.6 m.** The route to Calumet Hall has no such turn.
- *Slow starts.* In 15 of the 72 one of Nav2's costmaps was silent after the start. `route_feed` then resets Nav2 once and the trip starts after
  about 19 s instead of 5 s. We thought it was the shared-memory transport of the ROS 2 messages. It is not: without it 10 of 40 starts were still slow. Cause unknown.
- *What a second agent found before these drives:* the feeder crashed on a new route, a cart that had called a person could still be driven by
  Nav2, and it started a trip with the cart looking the wrong way. All three were fixed first. It also showed that the snow filter can hide thin, dark or small things.

**Found afterwards, and fixed** (26 December, while testing a position for the cart; no new run of the pass lines for this branch alone):

- *The slow starts.* Nav2 sent the wide costmap whole only once. A program that missed that message waited for ever. Now it is sent whole every time.
- *The turn it got stuck in.* The planner drew turns as tight as the controller will drive them, 0.60 m. It now plans 0.80 m.
- *A campus-sized map.* The start check read the whole walk map at every step, 40 million cells, and the trip never began. It now reads the part round the cart.

With these, a position program and a change in how goals are chosen, neither of them here yet, the same long routes reach the end in 18 of 18 drives.

**Kept or dropped:** kept as simulation only (Jih, 27 December). The short drives are good enough to go on with; line 4 waits for a position. Still open for Jih: whether the
safety monitor may read the cloud without the flakes ([the question](../../cart_navigation/README.md)).

**Do it again:** the tests of the logic: `cd cart_navigation && python -m pytest -q test`. The simulator of these drives is not in this repo. It is in the
project's shared files under `robot-vision-harness/round3`, with the raw results of all 72 drives (`runs/`) and `final/run.sh`.

**Next:** a position for the cart, then line 4 again on new random numbers.
