---
name: component-placement
description: Decide and check where the cart's bought parts go - 2D and 3D LiDAR, cameras, ToF, IMU, GPS antenna, Jetson, motor controller, battery, e-stop - using real dimensions, fields of view, blind zones, self-occlusion, ramp-versus-curb geometry, heat, vibration, EMI and cable lengths. Use when someone asks "where should the lidar/camera go", "does this placement make sense", when a part in params/components.yaml changes, or before moving any sensor pose in params/cart.yaml.
---

# Component placement

Inputs: `params/components.yaml` (what is chosen, nothing is bought yet: size, mass, field of view, power, connector, source),
`params/cart.yaml` (where things are), the CAD meshes. Tools, run from `tools/`: `python placement_eval.py`
(checks one layout), `python placement_search.py` (tries every LiDAR height and deck arrangement and can
`--apply` the best), `python power_budget.py` (battery current and running time).
Two computers since D-015: sensors that must work for the cart to stop (LiDAR, curb sensors, IMU, GPS) plug
into the Raspberry Pi; a Jetson, if one is lent, plugs into the Pi's USB. There is no camera in the first build. Keep I2C runs to the Pi under 0.5 m.
Output: `docs/reports/<date>-placement/` and, when a pose wins, a change to `params/cart.yaml` only.

## Rule set 1: the part is what the receipt says

1. A part is modelled from its datasheet, with the link, in `params/components.yaml`. If the sim models a
   different part than the budget lists, that is a bug: fix the sim (`add-sensor` skill).
2. "Estimate" rows in the budget are not bought yet: mark `status: planned` and keep the envelope generous.
3. Quantities come from the budget, not from what would be nice (one 2D and one 3D LiDAR, two ToF, no camera).

## Rule set 2: each sensor has a job, and the job sets the pose

| Sensor | Job | Hard rules |
| --- | --- | --- |
| 2D LiDAR | map and localise (SLAM), see people's legs and walls | scan plane level within 1 deg when the cart stands on flat ground; as much unobstructed arc as possible, and the arc must be known (mask the rest in the driver); plane must clear the cart's own parts by its datasheet margin; low enough to hit shins and curbs it must not climb, high enough that the plane does not hit the ground ahead on a 1:12 ramp inside the stopping distance |
| 3D LiDAR (Unitree L2) | see what stands above and below the 2D LiDAR's plane, such as a bench seat or a low box; steer round things; find the cart's place on the saved map | looks forward and down; few of its rays lost on the cart's own parts; sees the ground from the cart's front on; top under the GNSS antenna's top. Compare mounts with `tools/lidar3d_mount.py` (geometry only) |
| Stereo/colour camera | recognise what the LiDAR found; depth close in | nothing of the cart in the frame; ground visible from at most 1 m ahead; a 1.8 m person fully in frame by 3 m; inside the stereo's minimum depth nothing is expected; behind a window = no IR reflections, lens flush to the window |
| ToF pair | curb and drop-off ahead of the front wheels | beam meets flat ground further ahead of the front wheel than the stopping distance at service speed plus one sample of latency; a legal 1:12 down ramp must read differently from a drop of 0.6 wheel radius (4.5 cm; one beam cannot do better than the ramp's own fall over the look-ahead), with 3 sigma over the sensor's noise (issue #16); a slope test from two zones needs the body pitch from the IMU; the cone, not the centre ray, must miss the cart and the wheels |
| IMU | body rates and tilt | on the rigid body near the centre of rotation, axes square to the cart, away from motor leads and the battery's main cable |
| GNSS antenna | position outdoors | highest point, sky view above 15 deg all round, on a ground plane, away from the Jetson's USB 3 |

## Rule set 3: the body

1. Heavy things low and central: battery on the base plate between the axles; the cart's centre of mass
   stays within the middle third of the wheelbase and track with the tub full (5 kg at the top).
2. Hot things breathe: the Jetson gets an inlet and an outlet and is not stacked on the battery.
3. Dirty power and clean signals apart: motor controller next to the battery with short thick leads;
   signal electronics on the other side; encoder and USB cables do not run in the same bundle as motor leads.
4. Everything a person must reach without tools is reachable with the lid open: e-stop outside, main
   switch, charge port, SSD, SIM, fuses.
5. Nothing mounted on the lid needs a cable longer than the hinge loop allows, and nothing on the lid is
   something localisation depends on (the lid moves).
6. Cable rules of thumb: USB 3 passive up to 3 m (shorter for the OAK), USB 2 up to 5 m, I2C under 0.5 m
   unbuffered, UART a few metres at 115200, encoder lines twisted and under 1 m where possible.

## Rule set 4: how a placement is judged

1. Write the candidates down first (pose, why it might be good). At least three per sensor.
2. Score every candidate with `tools/placement_eval.py`: self-occlusion by the CAD meshes, coverage of the
   ground and of a person-sized target, blind distance, the ramp/curb separation for ToF, cable length to
   its port. Geometry first: it is exact and takes seconds.
3. Only the winner (and the current pose, as the baseline) goes to the simulator. Those tests
   (`tests/curb_eval.py`, `tests/campus_perception_eval.py`, `bash tests/ros_smoke.sh`) are Gazebo's, finalized
   at `gazebo-final`; Unity has no LiDAR or ToF sensor yet, so there is no Unity test yet for a sensor pose.
   Say so in the report: the evidence is the geometry of step 2.
4. A pose that scores better on paper but fails a hard rule in rule set 2 loses.
5. Report the table, the picture and the losers. "Optimal" means best of the candidates tried against
   these rules, in simulation; say so.

## Rule set 5: what needs a person

- A choice only the team can make. A change of mass or frame no longer waits for a yes (D-031, CLAUDE.md section 2): make it, mark it
  provisional, say why.
- A pose that needs a new hole in a bought part, or a mount outside the envelope in `params/cart.yaml`.
- Buying a different or an extra sensor.
Record these in `log/BLOCKERS.md` and open a `needs-human` issue instead of deciding.
