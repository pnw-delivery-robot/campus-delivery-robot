# The trip exam: 100 whole trips from the Student Union to Calumet Hall

**Simulation only. Nothing here was measured on a cart, and no cart exists.** Asked for by Jih on 29 Dec: one repeatable exam for the whole trip, with the
pass line written and frozen before the run, and nothing fixed on the way.

**The code on main loses 68 of 100 trips (95 % range 58 to 76), and 4 of them are dangerous (1.6 to 9.8). The line was at most 4 lost and none dangerous.**
All four dangerous trips were shoves, which the exam deals out seven times as often as we think they happen. With shoves as rare as thought it would be about 0.5
dangerous trips per 100 (0.2 to 1.0), and 66 lost (54 to 75).

Tested: main at `ddb6b2e` (27 Dec), seeds 7100 to 7199, exam version 2. A trip passes only if it arrives with nobody helping; asking for help is a failure.
The rules: [`exam/PASS_LINE.md`](../../../exam/PASS_LINE.md). The full tables: [result.md](result.md) and [causes-after.md](causes-after.md).

## What costs the most trips

| Cause | Trips lost | What happened |
| --- | --- | --- |
| Edges between slabs | 23 | 12 times the casters jammed at an edge of 15 to 37 mm. 10 times the curb sensors reported a drop at a tall edge and the cart stood there for good: 4 before a step down of 33 to 48 mm, 6 astride a step up of 40 to 50 mm, drive wheels up and casters still below. Those casters would have met more than they climb. Once it lost its place at an edge |
| Lost its place: other cars were parked | 16 | Too much of what the lidar saw was not on the saved map, so it called a person. Twice it had taken the next parking space for its own. 15 of the 16 between 200 and 300 m, beside the car park |
| Lost its place: the GPS lied | 14 | The receiver said "2 cm" and was 0.5 to 5 m off |
| No way through | 5 | Three times it drove right up to a parked object and stood there with 0 to 2 cm to spare; once it gave up before a bicycle. All four left enough room. Once on an open walk at 290 m, cause unknown |
| Shoves | 4, all dangerous | Three tipped over; one was leaned on, rolled along and drove on without knowing where it was |
| Lost its place: GPS gap | 3 | After gaps of 5 to 40 s |
| Stopped for nothing | 2 | Both at the top of the first kerb ramp, 14 m from the start: the slope down was taken for a drop. At both the exam had drawn a slab by the ramp wrongly ([below](#added-afterwards-a-fault-in-how-the-exam-drew-slabs)) |
| Lost its place, GPS fine | 1 | The map pulled the position 0.8 m aside |

**Losing its place costs 34 trips where nothing else came first: more than the slab edges.** (Eight more ended that way after an edge or a shove; they are counted there.) In
27 of the 34 the cart called a person while its position was right to within 0.5 m: it had stopped trusting itself. In three it sat 2.6 to 3.1 m off, which is about one parking space.

No single fix is enough. Reckoned from where each trip ended:

| If this never happened | Trips still lost of 100 |
| --- | --- |
| Slab edges | about 55 (43 to 65) |
| Losing its place, all four kinds | about 40 (29 to 53) |
| Both | about 15 (7 to 23) |
| Both, and standing at parked objects | about 8 (2 to 14) |

This is a sum, not a run: it takes the causes as independent of each other.

## This rests on numbers that nobody has measured

- **Slab edges:** how many and how tall is taken from other towns. 10 of the 100 trips had an edge that this cart climbs at no speed. But 9 of the 18 trips
  with no step up over 13 mm were lost as well, so a walk without tall steps up does not save it by itself.
- **Parked cars:** the exam changes 20 to 100 % of the parking spaces since the map was made. Nobody has counted.
- **GPS lies:** one in every second trip. Nobody has seen how often the real receiver does this.
- **Shoves:** how hard and how often people push a cart like this one.

So the order of the causes can change when the walk is measured. How the cart behaves when it meets such
a thing was seen in the simulation; how often it meets one is the guess. The kerb ramps are on every trip, and 2 of 100 ended at the first one; their slope is the
campus model's, not measured either.

## The ranking was made twice

The rules that name a cause were frozen too, and they named some trips wrongly. Reading the 68 lost trips against their logs moved 20 of them to another cause.
The table above is the corrected ranking; `exam/causes_after.py` says what was corrected and why. The frozen one stands in [result.md](result.md):
GPS lied 14, stopped for nothing 12, changed view 10, slab edges 9, lost its place with GPS fine 9, GPS gap 5, no way through 5, shoves 4. **Which trips were
lost, and which were dangerous, is the same in both.** The corrected rules were written after the run, by whoever ran it, so they are
worth less than frozen ones. One height in the frozen table is wrong too: "12 mm" is the edge beside the one that jammed, which was 15.

## Added afterwards: a fault in how the exam drew slabs

*30 December, after the result above was final. The result was not changed.*

Whoever worked on the slab edges found that three of the 68 lost trips may say nothing about the cart (7131, 7137 and 7192). I checked. **The fault is real, but it explains at most
two of the three. Two more, 7188 and 7196, may have been touched by it.** The count stays 68 of 100, because a frozen result is not changed afterwards, and because most of these trips are lost with the
drawing mended as well. Without the three it would be 65 of 97, 67 per 100.

The exam drew each lifted slab as one straight board, for the lidars and the curb sensors only. The simulated wheels felt the ground plus every slab there. Over the top of a kerb
ramp the board stuck out by up to 11 cm, and where two slabs overlap the sensors saw one of them and the wheels climbed both. In 90 of the 100 trips the two differ somewhere by 8 mm or more, mostly
by 8 to 15 mm at the foot of a ramp. [Version 3 of the exam](../../../exam/version3/PASS_LINE.md) draws what the wheels feel. In it I drove the places again, with the same code as then:

| Trip | Then | With the drawing mended | So |
| --- | --- | --- | --- |
| 7137, 198 m | stopped by the curb sensors at two slabs over each other, 45 mm | stopped at the same place, 3 of 3 | not the exam's fault: the edge is real there |
| 7192, 14 m | stood at the top of the first ramp for good | gets past, 3 of 3, and jams 10 m further on at an edge of 28 mm, 3 of 3 | the exam's fault there, lost all the same |
| 7131, 290 m | gave up on an open walk at the top of a ramp | 1 of 2 stood there again, stopped for a drop that is none; 1 of 2 went on | can't tell |

Two more trips had such a place where they ended. 7188 (14 m, the top of the first ramp) stood there once more and went on once. 7196 (100 m) jammed once more at its edge of 29 mm and got over it
once, which is as close to the limit as it was before. 7124 and 7185 were lost again in 2 of 2. All this is pieces of 30 to 50 m, few repeats, simulation only; one drive each of 7137 and 7192 was
a whole trip, on a computer that was too busy for the exam's own rules.

## Cases that were set, not drawn

14 cases, two drives each, apart from the 100 ([table](result.md)). **Right in both drives, 9:** the whole trip with nothing on it, a GPS gap of 40 s, a slab edge of
20 mm, a light shove, a scooter across half the walk, three people who stand and talk, somebody who crosses 1.2 m ahead, a closed walk (it calls a person), a 3D lidar
that falls silent (it stops). **Wrong in both, 5:** the GPS jumps by 3 m, the GPS creeps away by 2 m, a slab edge of 30 mm met at an angle, a hard shove
from the side (tipped over, twice), somebody leaning on the cart.

## What was real and what was not

Real, unchanged, in real time: Nav2 with the cart's settings, the position program, route_feed, the ground, front, curb and lidar programs, the safety monitor
and the choice of who drives. Stand-ins: campus, people, the cart's body and motors, every sensor, the walk map, the saved 3D map, the route line, and the hand
that presses Start once before each trip. No camera and no Jetson. Not in it at all: rain, snow, slopes other than the kerb ramps, dogs, bicycles that ride,
and a computer as slow as the Raspberry Pi 5.

## What to doubt

- **One run.** The programs run on real clocks, so the same trip can end in two ways. How often was not measured on whole trips.
- **A lean** pushes with the same force for up to 9 s, also while the cart rolls away from it. A person would hardly do that. Two of the four dangerous trips are leans.
- **Wheels that spin at an edge:** how much of the wheel speed goes on while a caster is jammed is a guess, and it makes the position drift there.
- **The cart is the one of 27 Dec.** The redrawn one is not in it.
- No drive was spoiled by the computer, and none was in doubt.
- An earlier version of the exam was stopped after 9 trips, because simulated walkers got stuck against the cart. `PASS_LINE.md` tells it; new seeds were taken.
- Not compared with the "32 of 100" of [25 Dec](../2026-12-25-failure-rate/README.md): other code, other simulator, other hazards.

## Run it again

```bash
bash exam/run.sh                                          # the whole exam: about 6 and a half hours on 4 cores
python exam/causes_after.py ~/exam-runs/main              # the second ranking
bash exam/quick.sh RUN --out DIR --repo ../my-fix         # only the stretches where RUN's trips were lost: minutes, a hint and not a verdict
```

Checked on unchanged code, the quick loop's first form ended as the whole trip did in 6 of 7 pieces. The present one, which starts further before a GPS lie, did in 3 of 7,
on a harder set. So it is a rough guide, least of all to be trusted for GPS lies: drive each piece several times, with and without the fix, and count.
The recordings of all drives are in the project files (`robot-exam/run-main/`), not in this repo.
Whoever confirms a fix did not write it, and takes seeds that nobody has used: [exam/README.md](../../../exam/README.md) says from where on.
