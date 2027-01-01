# Can the cart steer round the edges between slabs?

30 December 2026, rewritten on 31 December after the trip exam's 40 trips. **Simulation only, not tested on hardware.** It is off: `slab_edges:=true` switches it on. Nothing that stops the cart was changed.

Raised and sunken slabs end more of the [trip exam's](../2026-12-30-trip-exam/README.md) trips than anything else. Jih, 30 December: "i dont want the robot getting stuck or tipped".

## The answer

**Where level walk lies beside the edge, yes. Where the edge crosses the whole walk, no program can help,** and trying to was a mistake.

| Fresh stretches of 26 m, each driven once with and once without | Without: arrive | With: arrive | Won, lost |
| --- | --- | --- | --- |
| 24 edges of 22 mm and more on half of the walk | 16 | **20** | 5, 1 |
| 14 steps up of 18 to 42 mm over the whole walk | 10 | 9 | 1, 2 |
| 12 stretches without such an edge | 8 | 9 (no false wall) | 1, 0 |
| 29 more edges on half of the walk, before the last repairs | 18 | 21 | 4, 1 |

At the 53 edges on half of the walk the cart got stuck at 13 without the program and at 3 with it. **On whole trips that is worth about 5 of 100 trips at most:** a made-up trip has 0.37 such edges. So 40 whole trips can't show it, and no exam was asked for.

**Advice: leave it off and stop working on it** until the route walk finds an edge over 20 mm with level walk beside it.

## What it does

1. **Finds the step.** The 3D lidar's points of the last 5 s are laid on each other with the wheels' help. Along many lines across the way it asks: does the ground on the far side lie higher or lower than on the near side?
   Averaging makes 2 cm visible under 1.2 cm of noise. It sees a step from about 1.5 cm, 3 to 4 m ahead.
2. **Decides.** An edge with 0.95 m of level walk beside it, seen by the lidar and on the walk map, becomes a wall for the planner, so the cart passes on the level side. From 16 mm up and 20 mm down. Every other edge is nothing, however
   high: the cart meets it as it does without this program.
3. **Gives way.** If Nav2 finds no way for 8 s, the walls go for 6 s, those of edges over 30 mm after 10 s. If that gives it a way, it drives over the edge, as it would have without the program. A short order in between doesn't start the
   count anew. No new wall appears less than 0.8 m before the bumper: the cart would have no run-up left if it goes over the edge after all.

The walls go to the planner's and the controller's maps and nowhere else. The collision monitor and the safety monitor never hear of them. If the program dies, Nav2 stops the cart after 2 s and the program starts again.

## What the cart climbs

From 1,500 random steps up in CAD's MuJoCo model of the redrawn cart, driven by the author of the trip exam. Edge over the whole walk, up to 40 degrees askew: how many stuck.

| Step up | At 0.55 m/s | At 0.3 m/s | From a stand |
| --- | --- | --- | --- |
| 10 to 20 mm | 0 of 83 | 0 of 44 | 1 of 70 |
| 20 to 22 mm | 0 of 14 | 1 of 8 | 7 of 19 |
| 22 to 25 mm | 0 of 31 | 6 of 18 | 4 of 20 |
| 25 to 30 mm | **0 of 51** | 10 of 16 | 22 of 32 |
| 30 to 35 mm | 12 of 46 | 19 of 21 | 30 of 38 |
| 35 to 40 mm | 29 of 47 | 28 of 28 | 37 of 39 |

**So the limit is a speed, not only a height:** 30 mm at full speed, 20 mm at 0.3 m/s or from a stand. Standing still before an edge, as the version before did, is the worst way to meet it. In the exam the casters come to an edge at 0.3 to 0.5 m/s,
because the drive wheels have just lost speed on it. In 40 trips three of the ten carts that stuck fast came at about 0.2 m/s.

## What was thrown away

| | What happened |
| --- | --- |
| **Standing before an edge that is too high for the cart,** and calling a person | On the exam's 60 and 40 whole trips it stood for good before edges that the cart gets over: first steps down of 25 to 32 mm, then, with that repaired, steps up of 21 to 33 mm. A trip that ends before an edge is as lost as one that ends on it. 17 of 40 trips arrived, 21 without the program |
| Limits for what the cart takes, up and down | Not needed when nothing is refused. The step down it can take is 50 mm: 1,400 of 1,400 simulated drives, none tipped; at 60 mm 37 of 200 hung |
| A check for sunken slabs that the cart rolls into and can't leave | The same: it only helped to refuse. It saw 62 of 65. Commit `afea50b` has it |
| Meeting an edge squarely through a "gate" | An attacker's drives stopped at it in 17 of 18, and it gained nothing in 15 |

## Finding edges

| | Result |
| --- | --- |
| 136 made-up drives with the exam's sensors | 132 right. One 30 mm edge was a wall by the rule of that day; three times an edge was invented just behind one of 40 to 48 mm |
| Drives without any edge, past ramps, bins and bicycles | no wall in 48 |
| The 6 places where the first exam lost trips at an edge on part of the walk (30 December, first version) | past it in 24 of 24 drives, today's code in 1 of 18 |

**Who tried to break it, 30 December:** two agents who had not written it. What they found and what still holds: somebody who stands on the level side for 9 s made the cart drive over the edge in 9 of 10, then 1 of 10 (not driven again since); a board that is taken
away left its wall, now gone in 2 of 2; a stone 6 cm high closed a walk with a metre free beside it in 11 of 16, now 0 of 16.

**31 December:** a third agent attacked the new rule by reading and small scripts. The worst find: any short order of Nav2 began the count anew, so a wall could stay for minutes; two of the drives show 41 s. Also a high edge's wall
that lasted longer than `route_feed` waits near the end of a route, walls that came up 0.2 m before the bumper, room beside an edge that was believed after it was gone, and a wall that came back when the cart turned. All five are repaired.

## What is still wrong

- **An edge that isn't there** cost one of the 24: at a sharp bend it found steps of 17 to 25 mm down that no slab makes, went round them and met the real edge askew.
- **An edge over the whole walk can look like half of one** for a moment. In one of the 14 the cart slowed down for it, came to the 32 mm step at 0.26 m/s and stuck; without the program it came at 0.41 m/s and got over.
- **A second step close by hides the level side.** One of the 24 was never marked, with a step of 12 mm 1.1 m before it. The cart got stuck there, with and without the program.
- **Edges over the whole walk** are most of what stops the cart: 0.74 steps up of 18 to 42 mm on each made-up trip, against 0.37 edges of 22 mm and more on half of the walk. They need a smoother route, a person, or a cart with bigger wheels.
- **Tall steps read 3 to 5 mm low** while the cart drives.
- **Uneven paving:** waves of 6 mm (rms) gave a false wall in 3 of 14 drives. With level walk beside it the cart goes round nothing, else it waits 8 s.
- **Two different steps side by side,** say 60 mm up on the right and 35 mm down on the left: only the surer one is told.
- It takes 22 ms for each turn of the lidar here, 0.12 to 0.35 s on a Raspberry Pi 5 by estimate. **Never measured on a Pi.**

## What the simulation flatters

The slabs are perfectly flat, the lidar's noise has no bias, and the pavement has no real roughness. How high real edges stand on the route nobody has measured; the exam's heights are guesses. **The route walk answers that for less than any
of this:** if no edge over 20 mm stands on it, this program is not needed. **The Unitree L2 was never tried on a real 2 cm step.** That test comes before this is switched on: put the lidar on a table 0.8 m up, a 2 cm board on the floor 3 m
ahead, and look at `/nav/edges_seen`.
