# Does the position fix hold on the redrawn cart?

| | |
| --- | --- |
| State | planned |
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
- **The guard** when it is merged, by the same rule.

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

Not run yet.
