# Does the position fix hold on the redrawn cart?

| | |
| --- | --- |
| State | done: the position fix, the guard (143) and the distance to parked things (131) hold their lines, the slab edge fix (127) does not |
| Who | Claude, for Jih, who asked on 29 December 2026 for "a separate agent that did not write the fix" on fresh seeds |
| Tool and version | our own [trip exam, version 3](../../exam/version3/PASS_LINE.md) |
| Where it ran | computer only: the trip exam. Never on the cart |

## Part 1: before the run

**We think this could work because** [the last run](2026-12-30-both-fixes-together.md) brought 34 of 60 trips home with the position fix and the slab edge fix together, against 20 with `main`, and by the logs the
position fix did it. It was never driven without the other in whole trips by the examiner, and the cart was the one before the redraw. So this run has the redrawn cart of `params/cart.yaml` (20.6 kg) and the position fix alone.

**What we compare it with:** `main` at `84afbca`, where the position fix is still off. Pull requests after it switch the fix on, so both sides stay at that commit and do not follow `main`. The other side is the
same commit with its position switches on: `cars_out`, `witnesses`, `unsure_for` 90 s. Nothing else differs. The slab edge fix is not in it.

**The runs:** 40 trips, seeds 8500 to 8539, which nobody has used, each driven once with each side: 80 drives. The number is fixed now. **Later changes are driven on the same 40 trips against the side
with the position fix,** 40 drives for each: the guard against driving onto things, the new distance to parked things (pull request 131) and the slab edge fix when it is repaired. So nobody who writes one of them
looks into these recordings before it is driven.

**Pass line.** The position fix may be on in the simulator if all three hold:

1. Not more dangerous trips than with `main`. Every trip that is dangerous only with the fix is read and told.
2. Not more trips than with `main` end sure of a place more than 1 m wrong.
3. More trips cured than newly lost, by so much that chance alone would do it less than 5 times in 100 (exact McNemar test).

For a later change line 3 is another one, because 40 trips cannot show a small gain: **at most two trips more newly lost than cured.** For the guard there is a fourth: **at most one stop for nothing more per trip on average**
(40 on the 40 trips) than without it, each told with what stood there. Both numbers are a choice, made before any of these changes was driven. Three of 18 trips that were driven twice in the last run ended differently the second
time, so a difference of one or two trips says nothing either way.

**Added on 31 December at 02:02 UTC, as the first of the 80 drives ended and before I had read a result:** the two numbers above, and corrections to the section on the two carts, after a second reader. Lines 1 to 3 for the position fix are as they were.

**We drop it if:** line 1 or 2 fails. If only line 3 fails, we cannot tell.

**What a pass would not prove:** anything about the real walk. Heights of edges, changed cars, shoves and GPS errors are guesses. **Nor does it compare the redrawn cart with the old one.** The two are so much alike that 40 trips could
not show it; the section on the two carts below has single tests instead. The exam itself takes the same rule for edges for both carts, which is fitted on the old one.

**Drives that the computer spoils** are thrown out whatever their end and driven again, first beside others under the same rules, then alone. A third drive runs beside two only while 46 % of the computer is idle.

Written on 31 December 2026, commit: the one that added this page.

**Added on 31 December at 05:45 UTC, before a drive with any later change:** which code is driven. Everything stays on `84afbca` with the position fix on, so that only the change itself differs from the 40 drives it is compared
with. `main` has moved since, the route's map too.

- **Pull request 127** at `afea50b`, `slab_edges` on, with its own limits for this cart: 20 mm up, 40 mm down. The exam's rule for edges is fitted on the old cart, which got over higher ones. So a stop at a step up of 20 to 28 mm is told
  by itself: it may cost trips here that it would not cost on the redrawn cart, or the other way round.
- **Pull request 131** at `a1e0f1c`: one setting, 0.10 m in place of 0.03 m round the cart's outline.
- **The guard, pull request 143,** at `1ff1504ff`, from its own branch before it is merged, so that Jih's word on it can rest on these drives. The two ultrasonic sensors at the back are not in it: they are not fitted
  (`near.fitted: false`), and the exam has none. It is driven after 127 and 131. (Changed on 31 December at 08:55 UTC, before its first drive; until then the line said "when it is merged".)

**Added at 09:05 UTC, when 13 of the 80 drives with 127 and 131 had ended:** trip 8505 was lost after 5 m with either change, over the position, 5 cm from where the cart was. The change cannot be the reason, because neither touches
the position program: it took the cart for pushed while GPS was not yet exact. With the same position program alone the trip had arrived. So every trip that ends differently with a change than without it, cured or lost, is driven
once more with both sides. The lines are judged on the first drives, as planned. The second ones are told beside them.

127 and 131 are driven in turns, 80 drives. Each is judged by itself. Trips made worse and dangerous ones are told one by one.

## The redrawn cart beside the old one, in single tests

Made before the run, SIMULATION ONLY. Neither says how a real cart behaves.

**Edges:** the same 1,500 random steps up in CAD's MuJoCo model hold the old cart 626 times and the redrawn one 590 times; of 1,500 steps down, 92 and 86. The redrawn one is turned off its line a little more often, 41 times
in all 3,000 against 28.

**Shoves:** the exam's own body model, all 736 shoves of the 3,000 trips 20000 to 22999, each given to both carts with the same food on board.

| | Shoves that tip it, of 736 |
| --- | --- |
| Old cart, 22.5 kg | 38 |
| Redrawn cart, 20.6 kg | 44 |
| Tip only the redrawn cart | 6 |
| Tip only the old cart | 0 |

- **How sure:** six to none is something chance alone would do 3 times in 100. The model gives the reason as well: the least push at 0.7 m from the side that tips a cart with 2.5 kg of food is 73 N in place of 80 when it
  lasts 3 s, and 88 N in place of 97 when it lasts 0.35 s. That holds for every load we tried (0, 2.5, 5 kg).
- **How hard:** no bump (up to 90 N, 0.3 s) and no touch (up to 60 N, 1 s) tips either cart. What tips them are people who lean on them for seconds and hard shoves. The six are leans of 70 to 116 N for 5 to 9 s and shoves of 164
  and 170 N for a quarter of a second.
- **How often:** the exam deals shoves seven times as often as we think they happen. At the assumed 36 in 1,000 real trips it is 1.9 tipped carts in 1,000 trips with the old cart and 2.2 with the redrawn one.
- **What makes the difference: the weight.** The old cart with only the redrawn one's weight tips at the same 44 shoves. Its balance point along the cart (38), the height of that point (39) and the wheels' places (37) change
  next to nothing.
- **What would bring it back:** 1.9 kg more (39), and 2.4 kg, all that the 23 kg limit leaves, gives 36. Taking the balance point 3 cm lower does not help (47): a push so high up is held by weight times half the width between the wheels.
- **The larger point:** the old cart tips too. Neither meets "no tipping" when a person leans on it hard for seconds.

## Part 2: after the run

### The position fix

**Simulation only. All three lines hold: passed.** All 40 trips have a result on both sides, no drive was spoiled.

| 40 trips each, redrawn cart | `main` at `84afbca` | With the position fix |
| --- | --- | --- |
| Arrived | 9 (22 of 100, 95 % range 12 to 38) | **21** (52 of 100, 38 to 67) |
| Dangerous (line 1: not more) | 0 (0 to 9) | 0 (0 to 9) |
| Ended sure of a place more than 1 m wrong (line 2: not more) | 2 (8506, 8512, both at an edge with wheels turning) | 0 |
| Cured, newly lost (line 3) | | 13 and 1; chance alone would do that 0.2 times in 100 |

| Lost by | `main` | With the position fix |
| --- | --- | --- |
| Its own position | 11 | **0** |
| A slab edge: stuck at it, or held by the curb sensors | 15 | **17** |
| A parked thing or people in the way | 4 | 1 |
| A ramp taken for a drop, 14 m from the start (8535) | 1 | 1 |

- **Eight of the 13 cures are the fix's own:** trips where `main` lost its place. Three more of those (8501, 8502, 8531) got past the place and were lost at an edge further on. The other five cures (8509, 8514, 8515, 8538, 8539) are trips
  where `main` failed at an edge, at a parked thing or at people and the second drive did not. That is mostly chance, because the same trip does not always end the same. With the eight alone it is 8 to 1, which chance would do 4 times in
  100.
- **The one made worse, 8537:** two people stood in the way one metre before the goal. By the log it has nothing to do with the fix.
- **What is left is edges:** 17 of the 19 lost trips. Steps up of 25 to 48 mm hold 12 of them, one is a step of 19 mm, and four are steps down of 34 to 42 mm where the curb sensors stop the cart, as they should. All these heights are
  guesses. Nobody has measured one on the walk.
- One cause is corrected by reading the log: 8510 stood astride a step up of 31 mm, where the frozen rules say "stopped for nothing".

The interruption: the cloud computer was restarted during the last drive (8539 with the fix). It had no result yet and was driven again from the start.

### The later changes: the guard, parked things, slab edges

**Simulation only.** Each alone, against the position fix alone, on the same 40 trips. No trip is dangerous on any side, and none ends sure of a wrong place.

| | Arrived | Cured | Newly lost | Lines |
| --- | --- | --- | --- | --- |
| Position fix alone | 21 of 40 | | | |
| Pull request 143, the guard against driving onto things | 20 | 2 | 3 | **hold** |
| Pull request 131, more distance to parked things | 21 | 3 | 3 | **hold** |
| Pull request 127, round slab edges | 17 | 3 | 7 | **line 3 fails** (4 more newly lost than cured, 2 allowed) |

Pull request 143 was merged in the meantime, from a later commit (`87c7636`) than the one driven here (`1ff1504ff`).

**The guard (143).** The three newly lost trips are edges, not the guard: 8509 and 8515 stopped by the curb sensors before steps down of 34 mm, 8514 stuck at a step up of 27 mm.

- **Its own refusals:** in 9.2 km it refused to turn 10 times, 28 s in all and 5.4 s at most, each time for a thing it remembered and could no longer see. Seven were within half a minute
  at one spot beside a parked thing (8520 at 33 m), one more in 8520 and one in 8507 came with nothing near but the person who walks along, and one in 8507 near a walker. In 8533 it only slowed the cart. None ended a trip.
- **Its line:** the plan counts stops for nothing with it against without it. Over the same stretches of the same trips the cart stood 0.4 s or more 242 times with it and 249 without, 142 and 153 of these with no walker, high edge or
  parked thing near. So it adds none.
- **What it does not show:** it ran without the two ultrasonic sensors at the back, and no trip has the cart backing up, which is what the guard is most for. These trips show that it does little harm, not that it protects.

**Parked things (131).** Whole trips show neither harm nor gain. With the fix alone none of the 40 first drives had ended at a parked thing. Of its three newly lost trips 8514 is an edge and 8505 the false alarm below. **8532 may be its own:**
at 16.6 m Nav2 found "no valid path" 39 times in a row and the cart stood for good, with nothing near but a step of 14 mm. 131 widens the outline that Nav2 plans with. The second drive
stood there for 9 s and went on. I drove the first 26 m of this trip eight more times with 131 and eight without: all 16 got past, and the cart stood there 2 s or longer 5 times with 131 and once without. So it happens at most seldom, and 40 trips cannot say how
seldom.

**Slab edges (127).** It cured 8511 and 8512, steps of 32 and 48 mm on one half of the walk that it went round. (8537 is chance: people.)

- **Lost by itself:** 8514, 8530 and 8538, where it stood for good before steps up over the whole walk of 24, 24 and 23 mm, and 8539, before one of 33 mm just past the goal. In 8515 it stood at a corner before a step down of 34 mm on one
  half; the guard's first drive, without 127, stopped there too.
- **Its limit of 20 mm up is too low here.** Seven of its stops are at steps up of 21 to 25 mm: the three above, and 8500, 8517, 8520 and 8528, which were lost further on without it. Without it the cart drove over every one of the 26
  full-width steps of 20 to 25 mm that it met.
- **By CAD's MuJoCo model it is less clear.** Of the full-width steps of 20 to 25, 25 to 30 and 30 to 35 mm the redrawn cart, moving, sticks at 7 of 71, 10 of 67 and 31 of 67, and from a standstill at 11 of 39, 22 of 32 and 30 of 38. So
  where there is no way round, driving at it without stopping is better up to about 30 mm. Once the cart has stopped there, only up to about 25.

**A false alarm in the position fix.** 8505 (with 127 and with 131) and 8518 (with 127) were lost after 5 m: the position program said "the cart moved, and not by its wheels", stood 90 s and called a person, while it knew its place to 5 cm.
The same alarm came in other drives too, with the fix alone twice (8507 at 36 m in a GPS gap, 8511 at 8 m in its second drive), and passed after 5 to 31 s. I drove the first 14 m of 8505 and 8518 again: it ended 0 of 8 with the fix
alone, 1 of 8 with 127 and 0 of 8 with 131. So it belongs to the fix, not to 127 or 131, and seldom costs a trip: none of the 54 drives with the fix alone, 3 of 80 first drives with 127 or 131. It wants mending. The second drives that ended "not
sure where the cart is" (8511, 8512, 8514) are another thing: there the cart hung at an edge of 27 to 48 mm with its wheels turning, and the program was right.

### The second drives

The same trip does not always end the same, so every trip that ended differently was driven once more with both sides.

| | Cured both times | Lost both times, without it neither time | The rest |
| --- | --- | --- | --- |
| The guard (143) | 8537 | none | 8509 and 8515 arrived; 8512 and 8514 were lost on both sides |
| Parked things (131) | 8537 | none | 8505 and 8532 arrived; 8514, 8517 and 8528 were lost on both sides |
| Slab edges (127) | 8511, 8512, 8537 | 8515, 8530, 8538 | 8505 and 8518 arrived; 8514 and 8539 were lost again at the same edges, but this time also without it: 8514 stuck at an edge further on, 8539 at a bin |

- **The guard and 131:** no trip was lost twice only with them. 8514 was lost again at the same 27 mm edge with both, but this time also without them.
- **127:** three of its losses came back.
- **Parked things:** the fix alone was lost at one in three of its fourteen second drives (8517 and 8539 at a bin, 8537 at a sign). On 8517 the cart with 131 got past the bin both times. That is one trip, and proves nothing.

**Spoiled drives,** where the computer was too slow, were thrown out and driven again as planned: five first ones (guard 8515, 8516, 8517; 131 8509; 127 8508) and five second ones (fix alone 8505; 131 8505, 8514; 127 8505, 8512). Two had gone
another way than the drive that counts: the guard's 8515 had got past the corner where the counted one stopped, and 131's second 8514 had arrived.

### Which edges cost the trips

The three runs without 127 (120 drives, 58 lost). 51 were lost at an edge, 44 of these at 30 mm or more. The same 40 trips are in it three times, so these are not 120 separate cases.

| Height of the edge | Up, whole walk: lost, of those met | Down, whole walk | Up, one half | Down, one half |
| --- | --- | --- | --- | --- |
| 15 to 20 mm | 3 of 51 | 0 of 46 | 0 of 16 | 0 of 12 |
| 20 to 25 mm | 0 of 26 | 0 of 17 | 0 of 3 | 0 of 6 |
| 25 to 30 mm | 4 of 14 | 0 of 20 | 0 of 5 | 0 of 4 |
| 30 to 35 mm | **15 of 16** | 4 of 9 | 3 of 3 | 3 of 6 |
| 35 to 40 mm | 6 of 6 | 5 of 5 | none met | none met |
| over 40 mm | none met | 3 of 3 | 5 of 6 | 0 of 6 |

**So on the walk look for edges over 25 mm: steps up across the whole walk above all, then steps down over 30 mm.** Below that only one place cost a trip, a step up of 19 mm (8524, in all three runs). How often they stand there is a
guess, and the exam's rule for climbing is fitted on the cart before the redraw.
