# Last-Mile Campus Delivery Robot

A bare-bones cart (two driven wheels, two casters, an open frame and a bucket: decision D-013) that carries food, school supplies and parcels between buildings at
Purdue University Northwest (Hammond), first route **SULB → Calumet Hall**, no street crossing.
MVP by May 2027: autonomous driving on one route, plus time-sensitive rerouting.

## Start here

1. [[Team and Roles]]: who owns what, which repo is yours
2. [[Getting Started]]: install the sim on Linux, macOS or Windows
3. [[How We Work]]: issues, branches, the project log, the Discord `#goals` channel
4. Your area: [[CAD Workflow]] · [[Simulation Workflow]] · [[Routing Interface]] · [[Research Goals]]

## Repositories

| Repo | What lives there |
| --- | --- |
| `campus-delivery-robot` | params (source of truth), build123d CAD, Gazebo sim, ROS 2 packages, project log |
| `rerouting` | Andre's adaptive time-sensitive rerouting (predictor, SUMO/TraCI) |
| `perception` | detector training and evaluation, datasets tooling, blur tools |
| `firmware` | motor controller and power-board firmware |
| `.github` | org profile, shared issue/PR templates |

The wiki source is `docs/wiki/` in `campus-delivery-robot`: edit there in a PR, so wiki changes are reviewed too.
