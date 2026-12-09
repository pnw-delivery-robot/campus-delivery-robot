# Grass holds the cart back (9 Dec 2026)

**Simulation only.** Every number for grass here is an estimate chosen to make leaving the path cost something.
None is measured on PNW's lawns, and none says how the real cart drives on real grass.

Jih, 9 Dec: "the main idea is that the cart stay on path, if it deviates then yes, it should struggle."

## What changed

Until now a walk and the lawn beside it were one collision surface: same height, same everything.

1. **The lawn is its own surface.** `tools/campus_ground.py` writes `meshes/turf.obj` from the painter's surface
   map (PR #37): every 0.5 m cell that is lawn all over, away from curbs, ramps and buildings: 320,462 m2,
   21,830 triangles, 1.5 cm above the walks (estimate). Collision only: cameras and LiDARs see what they saw.
2. **Rolling resistance on it.** `cart_gazebo/plugins/terrain_drag.py`, a Gazebo system written in Python,
   pushes back on every wheel whose centre is over lawn: `(crr + crr_per_mps x speed) x the weight on that
   wheel`, against its motion, at the axle. It reads the same cells (`pnw_ground/turf.npz`). The weight per
   wheel is the standing share: 51 N on each driven wheel, 31 N on each caster, 165 N in all.
3. `ground.turf` in `worlds_src/pnw_hammond_extra.yaml` holds the three numbers: `above_walk_m: 0.015`,
   `crr: 0.2`, `crr_per_mps: 0.2`. `gen_campus.py --no-turf` builds the campus without any of it.

![where the lawn surface is](lawn_surface_main_walk.jpg)

## What the cart does now

`python tests/campus_grass_test.py --torque 2.26 --grip 0.5` (new, in CI), 0.6 m/s commanded, beside the main walk.
2.26 N.m a wheel is what the motors can sustain, the setting of the route drive.

| drive | before (`--no-turf`) | now | now, default cap 4.59 N.m |
| --- | --- | --- | --- |
| on the walk, 10 s | 5.91 m | 5.91 m | 5.90 m |
| on the lawn, 10 s | 5.90 m | **2.92 m** (49 %) | 5.89 m |
| off the walk onto the lawn, 10 s | 5.91 m | 3.57 m, it gets on | 5.88 m |
| from the lawn back onto the walk, 20 s | arrives | arrives | arrives |
| along the walk's edge, right wheels on the grass, 10 s | straight | **pulled 2.8 m into the lawn** | straight |

Files: `grass_test.json`, `grass_test_without_the_lawn_surface.json`, `grass_test_default_motor_cap.json`.

Two things to know before trusting the picture this gives:

- **With the simulator's default motor cap the cart does not slow on this lawn.** It works harder: about 53 N
  to pull at 0.6 m/s, 2.6 N.m a wheel, more than the 2.29 N.m the motors sustain. The cap is flat (4.59 N.m at
  any speed); the real gearmotor's torque falls with speed (9.18 N.m at stall, none at 0.88 m/s, so about
  2.9 N.m at 0.6 m/s and 0.8 N.m at 0.8 m/s). At driving speed the 2.26 column is the closer one. Whether the
  simulator's motors should follow that line is the team's call (issue #39, BLOCKERS).
- **One wheel on the grass pulls the cart off the walk** when the motors are at their limit: the wheel on the
  grass side cannot hold its speed, the other can. That is what the last row shows.

## The route drive had to follow its line

With grass in place `tests/campus_route_drive.py` failed: 6.8 m on lawn (`route_drive_with_the_old_follower.json`).
The test steered for the next waypoint. After the corner at the main walk's south end the next waypoint is
35 m away, so the cart rode 0.5 to 0.9 m beside its line all along a 1.6 m sidewalk, with its right wheels over
the edge. That never cost anything before; now the grass pulled it further out.

The test follows the route by pure pursuit now (the point 1.5 m ahead on the line), the way
`cart_gazebo/scripts/route_follower.py` always has. Path tracking only: the route, the graph and the costs are
untouched.

| route drive, 2.26 N.m | before | old follower, with grass | pure pursuit, with grass |
| --- | --- | --- | --- |
| reaches Calumet Hall | 420.1 s | 420.0 s | 414.8 s |
| on lawn | 0.3 m | 6.8 m (fails) | 0 m |
| furthest from the line | 1.08 m | 1.16 m | 0.32 m |
| on average from the line | 0.147 m | 0.162 m | 0.007 m |

("before" is the drive of 8 Dec, `docs/reports/2026-12-08-lawshe-west-walk/`.)

## How it got here: what does not work in this simulator

`experiments.json` has the numbers.

- Less grip on the lawn, tyre slip on the lawn, and tiles tilted by 2 to 2.5 cm changed nothing (5.85 to 5.91 m
  against 5.90 m). The wheels are speed-controlled; nothing asked more torque of them.
- Gazebo's default engine (DART) has no rolling friction for a surface, which is why the force comes from a plugin.
- **A ground surface's friction and slip settings do nothing in this build** (DART 6.19.5, gz-physics 7.5.0).
  Lawn mu from 0.05 to 0.5 gave the same drive to the centimetre; every ground surface at mu 0.02 changed nothing
  on the walk; the wheels' own mu does count (0.1 instead of 0.5 stalls the cart on the lawn). So the `mu 0.9`
  on the campus ground has never done anything either, and a wet or icy patch cannot be made by giving the
  ground less grip. The lawn therefore has no grip number.
- A constant rolling resistance is a cliff under a flat torque cap: no effect up to 0.2 of the weight, 37 % slower
  at 0.25, a stall at 0.3. With a part that grows with speed the cart settles where the drag equals what the
  motors give: 0.2 + 0.2 per m/s gives about half the distance at 0.6 m/s commanded and a bit over a third at
  0.9 m/s (2.26 N.m).

## Where the numbers come from

- Rolling resistance is a force of (a coefficient) x (the weight on the wheel), against the motion; coefficients
  measured on small wheels rise with rougher surfaces and with speed (Larsen, Roskilde University, PhD thesis on
  a small-wheel drum rig, https://thiele.ruc.dk/imfufatekster/pdf/518.pdf; Wikipedia, "Rolling resistance").
  Wheelchair users cross grass slower and with more force than concrete (Koontz et al., as cited in
  https://pmc.ncbi.nlm.nih.gov/articles/PMC3899823). None of these gives a number for our wheels on turf.
- `crr 0.2` and `crr_per_mps 0.2` are therefore **chosen**, on the soft side: so that the cart on sustained
  torque drops to about half speed. `above_walk_m 0.015` is an estimate.
- To replace them with measurements: pull the loaded cart with a luggage scale across a walk and across a lawn,
  at two steady speeds. Force / weight is the coefficient.

## Checks (simulation only)

Grass test passes (first table). Route drive passes (second table, `route_drive.json`). Curb test 6/6
(`curb_test.json`). Ground-look and walk-lines checks pass (`ground_look_check.json`, `walk_lines_check.json`;
the picture and the lines did not change). ROS smoke test passes. Covered-walkway test 4/4 (`covered_walkway_test.json`; during its first two cases a second, leftover perception stack from an aborted run was still running beside the test's own, stopped before the last two).

## Not done

- Grip on grass (wet grass is slippery): needs another way than the ground's friction, see above.
- Rough ground: the tilted tiles were dropped (ten times the triangles, no effect on speed).
- The perception stack still does not see the edge of a path; only the map keeps the cart on it.
- The strip beside the main walk's east edge that lies 10 cm lower in the 2018 lidar is still not modelled.
