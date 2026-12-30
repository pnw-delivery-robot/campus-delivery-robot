# Why does the cart give up beside a parked object that leaves enough room?

30 December 2026. **Simulation only, not tested on hardware.** One number in Nav2's settings changes. What stops the cart does not.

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
- Nobody but the author has checked this change, and the fair test is on fresh exam seeds from 7200 on.

## Do it again

`bash exam/quick.sh RUN --out OUT --repo CHECKOUT --jobs 2 --trips 7119 7126 7181`, with the exam's recorded trips as RUN.
