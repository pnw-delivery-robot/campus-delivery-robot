# Why does the cart stand still with nothing near?

1 January 2027. **Simulation only, not tested on hardware.** A draft: nothing is merged without Jih's yes, because it changes how the cart drives.

The [trip exam](../2026-12-30-trip-exam/README.md) drove 40 whole trips with the newest `main` (route of 325 m, campus map from before round 11): 18 arrive, 22 do not, none dangerous.
On the way the cart stood about 8 times a trip for 2 s or more with nothing near.

## The answer

**Nearly every lost trip ends at a real step in the ground, not at a fault of this kind.**

| Why the 22 trips were lost | Trips |
| --- | --- |
| Hangs with its wheels on a real step up of 19 to 48 mm across the walk | 12 |
| Stops for good at a real step down of 34 to 48 mm | 5 |
| Stops for good on or after steps of 31 to 41 mm, curb sensors | 2 |
| Level ground past the top of a ramp taken for a drop, by the 3D lidar (**fault 1**) | 1 |
| The same by the curb sensors, which look down a ramp: not touched, that is the safety stop | 1 |
| Gives up beside a parked scooter | 1 |
| One failed look for a way (**fault 2**) | 0, but 48 s of standing a trip |

Those steps are the exam's guess of the slabs. Nobody has measured them yet.

**Fault 1, a ramp's top looks like a drop.** With the casters still on the ramp the cart leans back, and level ground falls away from the plane of its wheels. Where the lidar leaves gaps, 4 m ahead and more, `local_ground.py` forgot that lean and marked
the ground as a drop, in a band across the whole walk and beyond. Since 31 December it knows a slope that begins under the wheels, but here the ramp ends under the cart's nose, so there is none. Now it also looks at the ground before the cart, 0.3 to 3.3 m ahead: what lies on
that same plane is no drop.

**Fault 2, one failed look and the cart stands.** The planner looks for a new way once a second. When one look failed, Nav2 threw away the last way too, stopped and waited 4 s, though that way was still good: 300 of 333 such stands, 247 of them after a single failure.
Now the cart goes on along its last way for about 2 m at most, if that way still ends at the goal and nothing stands on the next 4 m of it. What stops the cart (controller, collision monitor, safety monitor, curb sensors) is the same as before.

## Before and after

| Drives in the trip exam's simulator | `main` | Now |
| --- | --- | --- |
| Trip 8507 from 20 m before the ramp's top, other noise each time: stood at the top for | 41, 42, 50, 64 and 104 s | 0, 2, 4, 5, 9 and **74 s** |
| The same drives: arrived | 5 of 5 | 6 of 6 |
| 22 new stretches of 42 m, spread over the route: arrived | 21 | 21, the same ones |
| The same: stands of 2 s or more in which Nav2 asked for nothing | 46, together 246 s | 29, together 118 s |
| The same: all stands of 2 s or more | 60, together 442 s | 49, together 325 s |
| The same: time on the way | 2,918 s | 2,712 s |
| The same: the nearest the cart's own outline came to a person | -1 cm in one stretch, 12 cm in the next nearest | the same |

Two more stretches are left out: in one a curb sensor was dead from the start, in the other the exam's cart did not start with `main`. Nobody has driven whole trips with this yet.

| Edges the 3D lidar marks, made-up places | `main` | Now |
| --- | --- | --- |
| 1,200 places near slopes with steps, drops, boxes and legs: seen | 894 | 894, none lost |
| 1,687 more with random slopes, things, kerbs, holes and a shadow: seen | 354 | 354, none lost |
| 240 approaches step by step, 135 humps, 196 low things of 3 to 7 cm: seen | 343 | 343, none lost |
| Four places where the cart stood at trip 8507's ramp top: false marks a turn, 2.5 m to each side | 27 | 0.6 |
| Past a 1:12 ramp, its end 0 to 0.7 m before the axle, lidar tilted or not: false marks a turn | 0 to 22 | 0, rarely 1 or 2 |
| Level ground before a slope up: false marks a turn | 0 to 18 | the same |

**How much does fault 1 matter on gentler ramps than the map's?** Less, but it stays. It needs a lean of about 5 % as the lidar sees it. A real ramp of 5 % alone gives 0 to 3 false marks a turn behind two boxes and none without them;
with a lidar that hangs 1.3 degrees low, which the exam allows for, 7 to 14.

## Who checked it

Three other agents attacked the changes, one after the other, each after the repairs of the one before. What they found is repaired and tested:

- After a change of destination the cart could follow the old way to its end, and Nav2 then said "arrived" at the new one. Now the last way must end at the goal, within 10 cm.
- "At most 3.5 s" was up to 6 s. It is about 2 s after the first failed look and 4.6 s after the last good one.
- A drop of 4 cm on a slope, and a step up on one side with a step down on the other, passed for a plane. Now every height is compared with its neighbours, ahead and sideways.
- A drop of 3.5 cm, 1 m beside the way and 5 m ahead, was marked in 0 to 4 of 9 turns instead of 8 or 9. Now it is in 4 to 8. Nearer than 4 m neither version marks it.

Seven versions of the ground rule were thrown away. The first five looked from the wheels only and lost a mark behind a low box, behind a hole and along curbs; the fifth, driven to the ramp's top, also changed nothing there, which the made-up places had not shown.
The sixth and seventh lowered heights too and lost boxes of 3 to 5 cm. This one takes away edges only, never a point. It went through every made-up place and drive above, but no agent has attacked it since that last repair.

## What is still wrong

- The steps. This change saves none of the 19 trips that end there.
- At the ramp's top 1 drive of 6 still stood 69 s in one go: a metre before the top the ground ahead is half ramp and half level, so there is no one plane. It went on by itself.
- Half of the silent stands stay. The cart still stands 4 s if the planner fails about three times in a row, if something is marked on the next 4 m of the last way, or if the destination just moved ahead and the first look for it fails.
- Why one look in 30 fails on an open walk ("exceeded maximum iterations") is not solved, only its price.
- With `main` and with this change alike, Nav2 says "arrived" at a new destination that comes less than about 1 m before the old one is reached.
- If the cart follows its last way and a person steps on it, the tree notices at its next look, about a second later. Until then the controller and the two monitors stop it, as on any way.

## What happens if it's wrong

Nav2 and its collision monitor do not see a low drop on a slope until the cart is nearer: then the curb sensors are left to stop it. Or it drives about 2 m along a way that is no longer free: then the controller, the collision monitor and the safety monitor stop it, as on any way.
The safety monitor, the flat lidar and the curb sensors use neither change.
