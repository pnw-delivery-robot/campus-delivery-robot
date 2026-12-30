# The cart keeps its place when parked cars change and GPS lies

| | |
| --- | --- |
| State | running |
| Who | Claude, for Jih ("i dont want the robot getting stuck or tipped. say 5-10 for every 100 trips", 30 December 2026) |
| Tool and version | our own position program, changed; no new package |
| Where it ran | computer only: a quick simulator without ROS for trying things out, and the [trip exam](https://github.com/pnw-delivery-robot/campus-delivery-robot/tree/feat/whole-trip-exam/exam) version 2 for the result. Never on the cart |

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

**The run was started twice** (30 December, 09:25 UTC). The first one, on seeds 7200 to 7223, was stopped after 7 of 48 trips, 3 with the switches on. In one of those (7202) a caster jammed at a slab
edge, the wheels slipped 0.4 m, and the cart stayed unsure for good. In the exam a jammed cart never comes free, so that trip was lost either way, but on a real walk it would come free and still
stand there. We changed that, and the seeds moved to 7210 to 7233. Of the 7 trips, 2 of 4 arrived before the change and 2 of 3 with it; they count for nothing here.
