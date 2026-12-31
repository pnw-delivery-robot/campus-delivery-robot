# Should the curb sensors look 18 degrees outward? Not with two sensors alone

31 December 2026. **Simulation only, not tested on hardware.** Pull request 145 turns both curb sensors 18 degrees outward. The simulations did not know about it and still looked straight ahead. Now they do, and this page compares the two.

## The answer

| | Straight ahead, as today | 18 degrees outward, pull request 145 |
| --- | --- | --- |
| **Stops for nothing on the route,** 120 trips that drove by themselves, 28.4 km | 493 | 491 |
| the same 60 of these trips, without lost sensor answers, 15.8 km | 1 | 1 |
| **By hand,** 80 made-up drives, 25.9 km, without lost sensor answers | 202 | 208 |
| **Kerb down, met 0 to 75 degrees off square** | 0 of 96 went over | 0 of 96 |
| Kerb down, 80 and 85 degrees off square, so almost along the way | 1 and **16** of 16 went over | **0 and 0** of 16 |
| Kerb up, 0 to 85 degrees off square | 0 of 80 met it | 0 of 80 |
| Wall, posts or a kerb up beside the way, 3 to 30 cm from a tyre | the lidars stop it up to 15 cm | the same, drive by drive |
| **Hole 30 to 50 cm wide in the casters' track,** first drives | 0 of 72 went in | **11 of 72** |
| the same, fresh drives | 1 of 180 | **32 of 180** |
| 13 other kinds of edges and holes, 156 drives | caught 149 | caught 151, none newly missed |

**No new stop for nothing.** There is no place on the route where the turn is to blame. The 208 and 202 are noise: 26 stops only with the turn, 21 only without, spread over the whole route.

**But it misses holes that today's cart sees.** Our line is that a change which misses one real thing caught today does not go in. So the turn should not be merged like this. The rest of pull request 145 was not tested here.

## Why

Turned outward, the two views leave the middle of the cart unseen, about 20 cm to each side, and there the casters roll, 15 cm from the middle. The CAD thread had found the same with a copy of its own: 12 of 96 holes, 2 before.

## How far outward?

**8 degrees is the smallest turn that catches the kerb met at 85 degrees off square, if the sensor sits exactly as drawn.** In 180 fresh drives past holes it then missed 2 that the straight view caught, and caught 1 that the
straight view missed. Sitting 3 degrees less outward, 8 degrees lets the tyre over a kerb met at 84 again. With `angles.py`, where only the curb sensors look:

| Outward | Kerbs met 45, 70, 80, 84, 87, 88 degrees off square: went over, of 12 each | Holes: went in, of 180 |
| --- | --- | --- |
| 0 | 0, 0, 12, 12, 12, 12 | 0 |
| 6 | 0, 0, 0, 12, 12, 12 | 0 |
| 8 | 0, 0, 0, 0, 12, 12 | 1 |
| 10 | 0, 0, 0, 0, 0, 9 | 5 |
| 12 | none | 5 |
| 18 | none | 29 |
| **18, and a third sensor in the middle that looks straight ahead** | **none** | **1** |

So no turn of two sensors catches both, and a third one does. It is the same board (22.95 USD, read 30 December). It would need a place, a reset wire and a third side in `curb_detector`, and none of that is drawn or written.

## What else the turn does

- **It stops for lower ground up to about 5 cm beside a tyre,** also for a lawn that lies only 4 cm lower than the walk: 62 of 64 drives, half of them with a 15 cm drop and half with such a lawn. With 8 degrees it stopped at none of 32. From 8 cm on it drove past. Straight ahead it drove past all of them, but for the one drive in eight in which a lost answer stopped it.
- **On the route this hardly matters in the model:** the nearest edge down lies 1.7 m from the route's line, at the ramps at metre 15 and 58. The cart meets it only 1.1 m or more off its line. In the model the lawn is level with the walk;
  nobody has measured the real one.
- **Switched on right beside a drop,** up to 6 cm from it, it does not start. Beside a wall, a kerb up or a low edge it starts as before.

## How it was done

- `tests/false_stops/route.py`: the line that a trip really drove (seeds 8300 to 8359, twice), or one steered by hand (25 cm to and fro, assumed), over the exam's campus with its lips, past the real `curb_detector`. The cart follows the
  line whatever the program says. Looking over the whole 15 degrees of each zone and not along one ray gave no other answer: 46 against 44 stops on 20 drives by hand.
- `tests/false_stops/outward.py`: the whole stop chain with both lidars on made-up walks, 8 to 20 drives for each place. `angles.py` here is quicker and leaves out the lidars, so more holes are missed.
- The trip exam has a [version 4](../../../exam/version4/PASS_LINE.md) that turns the sensors as `params/cart.yaml` says. No whole trip was driven with it yet. Versions 2 and 3 are untouched.

**What this cannot say:** how the sensors read real holes, grates, sun or wet ground, how often a hole of that size lies in a walk, or how somebody really steers.
