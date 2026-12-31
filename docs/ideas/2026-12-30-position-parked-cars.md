# The cart keeps its place when parked cars change and GPS lies

| | |
| --- | --- |
| State | kept, both lines hold; on by default since 31 December 2026 on Jih's word; simulation only |
| Who | Claude, for Jih ("i dont want the robot getting stuck or tipped. say 5-10 for every 100 trips", 30 December 2026) |
| Tool and version | our own position program, changed; no new package |
| Where it ran | computer only: a quick simulator without ROS for trying things out, and the [trip exam](../../exam/README.md) version 2 for the result. Never on the cart |

## Part 1: before the run

**We think this could work because** the trip exam showed the cause. Of the first 33 lost trips 17 were lost over the cart's position, and we read them one by one. In about half of those the cart stood in
the right place and doubted it, or leapt one parking stall over, because other cars were parked there than on the day of the map. In most others GPS was metres off while it claimed 2 cm.

Three changes, each behind a switch that is off by default:

1. `cars_out`: what stands low in a car park is no landmark, on the map or in what the lidar sees. The car parks are the ones drawn in OpenStreetMap. The idea is common in published work: compare only
   what stays ([a year of maps](https://arxiv.org/abs/2305.16702), [23 days in one car park](https://arxiv.org/abs/2003.07726)).
2. `witnesses`: when GPS and the wheels part, a third witness decides. That is the saved map, or what stands round the cart now: today's parked cars say nothing about where the cart is on the campus, but they
   stand still while it drives past, so they show whether the wheels are right. A jump in GPS is judged once, by where the cart was up to 45 s ago.
3. `unsure_for`: the cart stands and waits up to 90 s for a sure position before it calls a person, not 30 s. Many GPS errors are over by then.

**What we compare it with:** the same trips with the three switches off, which is the program on `main`.

**Pass line**, on 24 fresh trips of the frozen exam (seeds 7210 to 7233, which nobody has used), each driven once with the switches off and once with them on, by an agent that did not write the change:

1. At most 1 of 24 trips is lost over the cart's position.
2. Not more trips than before end with the cart sure of a place more than 1 m wrong. **This is the one that has to hold.**

**We drop it if:** line 2 fails, or not clearly fewer trips are lost over the position.

**What a pass would not prove:** anything about the real L2, a real receiver or the campus. The exam parks cars only inside the car parks' outlines, which makes change 1 look better than it may be. Nobody has
measured how often GPS lies on our route, or for how long; the exam's lies are guesses, and half of them creep away slowly, for which we found no measured example.

Written on 30 December 2026, commit: the one that added this page.

Added before any result was opened (30 December, 08:25 UTC), because the examiner found two loose phrases: "lost over the position" means that the last thing that went wrong was the position, by the exam's
own `causes_after.py`, or, where that script has no word for it, by reading the trip's log; "clearly fewer" means that at least 4 more of the 24 pairs are saved from it than are newly lost to it.

**The run was started twice** (30 December, 09:11 UTC). The first one, on seeds 7200 to 7223, was stopped after 7 of 48 trips, 3 with the switches on. In one of those (7202) a caster jammed at a slab
edge, the wheels slipped 0.4 m, and the cart stayed unsure for good. In the exam a jammed cart never comes free, so that trip was lost either way, but on a real walk it would come free and still
stand there. We changed that, and the seeds moved to 7210 to 7233. Of the 7 trips, 2 of 4 arrived before the change and 2 of 3 with it; they count for nothing here.

## Part 2: what happened

**Simulation only. Both lines hold**, by the count of an agent that did not write the change. All 48 trips ran on one cloud computer, 30 December, `main` at `7968ea6` against this branch at `9ff0f43`
with the three switches on; every pair got the same campus, people, cars, GPS faults and shoves.

| 24 trips each | Switches off | Switches on |
| --- | --- | --- |
| Lost over the position (line 1: at most 1) | 11 | **0** (95 % range 0 to 14 %) |
| Ended sure of a place more than 1 m wrong (line 2: not more) | 0 | **0** |
| Dangerous | 0 | 0 |
| Arrived | 3 | 14 |

No pair was newly lost. How far to trust it:

- **The gain in arrivals is partly luck.** Seven of the eleven additional arrivals come from the position. The other four were lost before to a slab edge or a chair that the same trip got past this time. And
  3 of 24 is a poor draw for `main`, which brought 32 of 100 home in the exam. Do not quote "from 12 to 58 %".
- **Line 2 shows no gain here**, because neither side had such a trip. The planted faults below do.
- **Waiting carries much of it.** In 5 of the 24 trips the cart stood unsure for 32 to 53 s and went on when GPS was right again. With 30 s those five would have called a person.
- **The exam is kind to change 1:** it parks cars by the very outlines that `cars_out` uses.

**What stops the 10 trips that are still lost:** slab edges 6, a bin with 1.0 m of room beside it 2, a shove 1, the time limit 1 (it stood 33 s over a GPS lie, 103 s because somebody was too close for a
turn). Work on those is separate from this. A cart that is stuck at an edge also loses its place in the end (2 of the 6).

**Is it the software or the exam?** Of the 34 trips the exam lost over the position, 27 had the cart within 0.5 m of the truth: it was the software that doubted. The exam is harsher than what we found published
in one point. Its GPS lies fill about 1.7 % of the time and half of them creep away by metres while the receiver still says 2 cm. Published drives in cities report wrong fixes 0.2 to 0.6 % of the time
([TEX-CUP](https://arxiv.org/abs/2201.11776)) and 2.4 % ([Humphreys](https://arxiv.org/abs/1906.09539)), mostly jumps of seconds; for the slow creep we found no measured example. The exam was not changed.

**Over wide ranges.** 48 quick trips with every guess drawn anew, far past what we think is likely (`tools/position_trips/`, which leaves out tall lips and shoves): 40 arrive, 8 call a person while they are within
0.8 m of the right place, none is sure of a wrong one. What the 8 have most in common is that the car parks on our list did not match the ones where cars stood: outlines were missing from it (p = 0.001) or up to
3 m off. After that come the scatter of the GPS fixes and the size of its errors, both too weak in 48 trips to be sure of. How many cars had changed did not matter any more. So the list for January starts with
where cars really stand.

**How long may GPS be wrong?** The same 8 quick trips, each with one GPS error of 1 to 5 m made longer and longer. None ended sure of a wrong place.

| The error lasts | 30 s | 60 s | 90 s | 2 minutes | 3 minutes |
| --- | --- | --- | --- | --- | --- |
| Arrive, of 8 | 8 | 7 | 8 | 4 | 3 |

The others call a person. The exam's errors last 36 s in the middle and hardly ever more than 90 s, so this is the second thing to measure.

**What still fools it.** 124 planted faults on pieces of 60 m, the same ones with the switches off and on: 33 arrive before and 72 after, 72 call a person before and 46 after, and **19 end sure of a wrong place before, 6 after**. Those six: pushed 1.4 m aside within
seconds while GPS is gone (4) or wrong (1), and wheels that spin for 4 s while GPS is wrong (1). Somebody has to keep walking beside the cart.

**What it costs the computer:** about 12 % more work for each lidar cloud (8.3 instead of 7.4 ms on the cloud computer). Not measured on a Pi.

**Thrown away:** five smaller rules were taken out again because 16 of 16 test trips ended the same without them.

**Verdict:** kept, behind switches that stayed off until Jih said otherwise, on 31 December (part 3). What to measure first is in [BLOCKERS](../../log/BLOCKERS.md).

## Part 3: switched on

**Jih, 31 December 2026: "Switch 128 on".** `cars_out` and `witnesses` are now true and `unsure_for` is 90 s wherever the programs start. Nothing else about driving changed.

**What it rests on. Simulation only, with the cart as it was drawn before 30 December.** Another agent, who wrote the exam and neither fix, drove 60 new trips (seeds 8300 to 8359) twice: with `main`, and with these three switches and
the slab edge change of pull request 127.

| 60 trips each | `main` | With both changes |
| --- | --- | --- |
| Lost over the position | 26 | **0** |
| Ended sure of a place more than 1 m wrong | 2 | 0 |
| Dangerous | 0 | 0 |
| Arrived | 20 | 34 |

18 trips were cured and 4 newly lost. The slab edge change stays off: it stopped for good at steps down that `main` drives over.

**Still open:**

- **The three switches without the slab edge change have only the 24 pairs of part 2 behind them.** The exam's next run, with the redrawn cart, checks exactly that.
- **6 of 124 planted faults still end sure of a wrong place** (19 with the switches off): somebody pushes the cart 1.4 m aside, or its wheels spin for seconds, just while GPS is gone or wrong.
- Whether cars stand where `config/car_parks.json` says, and how long GPS errors last. Nobody has measured either.
- The Raspberry Pi 5 itself. The load test on a cloud computer passes with the switches on, and they cost nothing that shows ([numbers](2026-12-30-pi5-load.md#again-with-the-position-fix-on)). No Pi has run it.

**To go back:** `cars_out:=false witnesses:=false` for `position.launch.py` and `unsure_for:=30.0` for `navigation.launch.py`. The cart then does exactly what it did before.
