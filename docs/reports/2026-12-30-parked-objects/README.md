# Why does the cart give up beside a parked object that leaves enough room?

30 December 2026, second part added on 31 December. **Simulation only, not tested on hardware.** One number in Nav2's settings changes, and how the 3D lidar's points become heights at the foot and top of a ramp.

In the [trip exam](../2026-12-30-trip-exam/README.md) 5 of 100 trips ended with "no way through" though there was room.

## The answer

**The cart turned back in too early.** The planner leaves 0.15 m beside the cart, as the safety monitor wants. The controller, which does the steering, only kept 0.03 m,
so it cut the corner behind the object. Then the safety monitor stopped the cart, rightly, and as it never reverses it stood there for good. The controller now keeps 0.10 m.

| | Before, 0.03 m | Now, 0.10 m |
| --- | --- | --- |
| Past the sign (trip 7126) and the bin (trip 7181), 6 drives each | 4 of 12 | **12 of 12** |
| Past the bicycle just behind a bend (trip 7119) | 1 of 6 | 1 of 6 |
| 12 new places, gaps of 0.86 to 1.30 m, practice seeds | 9 of 12 | 11 of 12 |
| Starting with a bin 5 to 12 cm beside the cart, 6 places | 1 of 6 | 1 of 6 |
| 32 places where the exam's trip had gone well | 26 of 32 arrived | 26 of 32 arrived |

The drives are pieces of about 30 m, not whole trips. The six that fail in the last row are the same six both ways: they begin in the middle of a trip and lose their place.

## 31 December: the cart that stood for good with nothing there

The trip exam drove 40 whole trips with this change: 21 arrive, 21 without it, 3 cured and 3 newly lost, none dangerous. One of the lost ones, trip 8532, stood for good 17 m after the start, though nothing was in the way.

**The cause is older than this change: level ground looked like a step.** There the walk comes down a slope of 7 %. When the drive wheels stand at its foot and the casters still on it, the cart leans forward, and the level ground 0.5 m ahead lies
5 cm over the plane of its wheels. `local_ground.py` took that for a step, Nav2 for a wall right before the bumper. There was no way out of it: 39 times in a row "no valid path found". It takes a stop within about 7 cm of one place. `main` is caught there too.

**The repair:** if the first 0.9 m before the cart lie on one straight slope from under its wheels, over its whole width, that slope is ground and no step. The program then looks a second time, measured from the slope, and passes on what either look finds.

| | `main` | With 0.10 m | With 0.10 m and the repair |
| --- | --- | --- | --- |
| Put on that place, turned and shifted a little, stood there for good | 10 of 20 | 11 of 20 | **0 of 20** |
| Driven there from the start, 26 m, arrived | 10 of 10 | 10 of 10 | 10 of 10 |
| Short stands in those ten drives, 1.5 to 10 s | 24 | 19 | 20 |
| 1,200 made-up places near slopes, with steps, drops, boxes and legs: marked | 872 | the same | 892, none of them lost |
| The same places: marks where nothing is | 63 | the same | 53 |

The exam's record saw more short stands there with this change than without. In these thirty drives that did not come back.

**The short stands are something else** and stay, with and without this change: when one look for a new way fails, Nav2 drops the old way too and waits 4 s, though the old way is still good.

**One thing is marked less than before:** a rounded hump 12 cm high and more than 2.2 m long, when the cart stands with its wheels right at its start. `main` marks it only from there, never from further away, and drives onto it.

**Seven repairs were thrown away,** because each lost something real that `main` marks. The first followed the slope cell by cell and lost 22 of 890 steps and things. An agent who had not written it showed that others left real steps on such a slope unmarked
while the cart stood. A second agent found rounded humps under the bumper marked too late. Both cases are tests now, and one of those tests caught the sixth. A third agent found that the seventh saw a 4 cm box on such a slope with a third of its points; that is a test too.

## The five trips

| Trip | What it was |
| --- | --- |
| 7126, 7181 | Cut the corner behind the object. Solved by this change |
| 7119 | A bicycle right behind a sharp bend. The next goal has to lie before the bend, so the cart is sent to a spot close in front of the bicycle and cannot get round it from there. **Not solved** |
| 7185 | No parked object at all: a step of 58 mm across the walk. Calling a person is right |
| 7131 | A fault of the exam: it draws a lifted slab as a straight board that hangs over the top of a kerb ramp, and the lidar sees its end as a drop |

## Thrown away

- **Make the planner prefer the wide side** (costs that reach further from things): 1 of 6 drives arrived, no better.
- **Send the cart to no spot with something 1.5 m behind it,** against the bicycle: it failed there in 2 of 2.

## What is still wrong

- A gap of 0.86 m, one centimetre more than the cart needs, beat it once in two tries, before and now.
- 0.10 m is chosen, not measured. More than 0.15 m would close gaps that the planner takes; a test holds it between.
- On 40 whole trips the 0.10 m alone showed no gain: 21 arrive with it and without it. It helps only beside parked things.
- The slope repair has not driven the whole exam. It changes what Nav2's maps and its collision monitor hear. The safety monitor, the curb sensors and the flat lidar do not use it.

## Do it again

`bash exam/quick.sh RUN --out OUT --repo CHECKOUT --jobs 2 --trips 7119 7126 7181`, with the exam's recorded trips as RUN.
