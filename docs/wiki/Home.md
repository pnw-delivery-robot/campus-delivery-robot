# Last-Mile Campus Delivery Robot

A bare-bones cart (two driven wheels, two casters, an open frame and a cargo box: decision D-013) that carries food, school supplies and parcels between buildings at
Purdue University Northwest (Hammond), first route **SULB → Calumet Hall**, no street crossing.
MVP by May 2027: autonomous driving on one route, plus time-sensitive rerouting.

**The goal:** a working robot that tries new technology in the open, documented well enough that anyone can see how it works.

| You want to know | Read |
| --- | --- |
| why we do this | [the goal](https://github.com/pnw-delivery-robot/campus-delivery-robot/blob/main/docs/GOAL.md) |
| how one delivery works, and what is proven | [how the robot works](https://github.com/pnw-delivery-robot/campus-delivery-robot/blob/main/docs/how-it-works.md) |
| the cart itself, part by part | [the cart, explained](https://github.com/pnw-delivery-robot/campus-delivery-robot/blob/main/docs/cart-explained.md) |
| which tests count, and which become real tests | [how we test](https://github.com/pnw-delivery-robot/campus-delivery-robot/blob/main/docs/how-we-test.md) |
| what is missing and who does it | [what comes next](https://github.com/pnw-delivery-robot/campus-delivery-robot/blob/main/docs/roadmap.md) |
| what we tried | [the ideas we tested](https://github.com/pnw-delivery-robot/campus-delivery-robot/blob/main/docs/ideas/README.md) |

## Start here

1. [[Team and Roles]]: who owns what, which repo is yours
2. [[Getting Started]]: the Unity simulator, and the ROS 2 environment for the real cart's code
3. [[How We Work]]: issues, branches, the project log, the Discord `#goals` channel
4. Your area: [[CAD Workflow]] · [[Simulation Workflow]] · [[Routing Interface]] · [[Research Goals]]

## Repositories

| Repo | What lives there |
| --- | --- |
| `campus-delivery-robot` | params (source of truth), build123d CAD, the Unity simulator (Gazebo finalized at the tag `gazebo-final`), ROS 2 packages for the real cart, project log |
| `rerouting` | Andre's adaptive time-sensitive rerouting (predictor, SUMO/TraCI) |
| `perception` | detector training and evaluation, datasets tooling, blur tools |
| `firmware` | motor controller settings, bench tests, emergency stop and power (a plan so far) |
| `modeling-for-drivetrain` | what the drive motors must deliver, worked out in MATLAB |
| `.github` | org profile, shared issue/PR templates |

The wiki source is `docs/wiki/` in `campus-delivery-robot`: edit there in a PR, so wiki changes are reviewed too.
After the merge a GitHub job copies the pages here. If a page was edited on the wiki itself, the job stops and shows the edit.
