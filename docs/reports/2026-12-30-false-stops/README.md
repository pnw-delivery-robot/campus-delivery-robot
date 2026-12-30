# Can the cart stop less often for nothing? Three rules tried, all three thrown away

30 December 2026. **Simulation only, not tested on hardware.** The stop programs are unchanged. What stays is a test that the next idea has to pass.

## The answer

Every rule that cut the stops for nothing also let the cart miss something real that it stops for today. Jih's line is "stop if smth is infront, no
matter what like, human / chair", so none of them goes in.

| Stops for nothing per 100 m, fresh drives | Today | First version, three rules | Repaired, two rules |
| --- | --- | --- | --- |
| People beside, the trip exam's sensor guesses | 21 to 22 | 7.4 | 19.8 |
| People beside, December's noisier guesses | 53 to 58 | 9.5 | 28.6 |
| Empty lawn | 5.5 to 5.7 | 0.2 | 3.1 |
| **What it touched or fell into, and today's code does not** | | **in an attacker's drives, people whom today's code avoids in 15 of 896, a stake in 3 of 40** | **a stake in 6 of 84, a wheel over a hole in 2 of 40** |

Each number is 40 drives of up to 25 m; people walk past, beside and towards the cart. The targets were 5 and 10. On the redrawn cart (pull request 101) today's
programs stop as often: 21 per 100 m.

## Where the stops come from

The page [current design](../../current-design.md) said "about 75 times per 100 m". That simulator was not kept, so it was written anew. That day's code with that day's
guesses gives 54 (35 to 78), and today's code 62 (40 to 88).

| Cause | Exam's guesses, of 217 stops | December's guesses, of 485 stops |
| --- | --- | --- |
| **Walking in:** a leg behind the other comes out, and the 2D lidar takes it for a step towards the cart | 156 | 137 |
| **Lost readings:** a curb sensor gets no answer twice in three readings, which is how a deep drop looks | 61 | 93 |
| **3D lidar noise:** the ground seems to rise by more than 8 cm | 0 | 205 |
| Late or missing data | 0 | 50 |

## Why each rule fell

The repaired version also failed the test itself: in 5 of 1,080 drives it let the cart roll on for 0.2 to 0.45 s when today's code said stop for something real. The line is 0. Those five were not traced
any further, because the attack had already settled it, and `missed.py` was not run to its end for the same reason.

- **Watch the side of the person that is nearest to the cart.** Somebody slow who walks in behind a nearer companion is hidden from it, and so is somebody
  who steps out and comes back within a second. One was touched at full speed.
- **Call low returns noise when the ground is noisy.** Gaps in the ground, like a hole, a grating or wheel tracks, look like noise, and a stake of 10 to 17 cm
  beside them was gone. A second version still did it when a third of the ground was gaps.
- **Ignore a single lost curb reading.** A hole that leaves or bars half cover looks like that.

One turn of the lidar cannot tell a leg from a step. Waiting for the next turn is reacting later, and that is what the line forbids.

## What it means for the trips

Stops for nothing cost time: the cart stands 12 % of the time with people beside it, 37 % with the noisier guesses. They ended 2 of the trip exam's 100 trips
(68 were lost), and neither of the two was one of the stops above. Both times the cart stood for two minutes before the first ramp down, a legal one of 1:12, because a small
edge made it look steeper than it is to the curb sensors:

- **Trip 7188:** an 8 mm edge lay 0.7 m ahead while the cart stood at the start and set its curb sensors to zero. So the zero was wrong by 2°, and the ramp read 0.122
  where 0.118 is the limit.
- **Trip 7192:** one wheel had just come over a 13 mm edge, and one sensor looked across it down the ramp: 0.143.

Of the 13 trips in which the cart got stuck in the first 44, 11 were at raised or sunken slabs and 2 had no room to pass. So edges are the thing to work on.

## What would cut them without missing anything

- **Start on flat ground with no edge within 1.5 m ahead.** That alone avoids trip 7188's stop. Not tried: refuse a zero as
  large as that one and ask for another start.
- **Measure the 3D lidar's noise on flat ground.** Under 3 cm it causes no stops: all 205 came from the 11 drives with more, the other 29 had none.
- **Measure how often the curb sensors get no answer** on the route's dry, wet and dark ground. The guess is 0.5 to 2 %.
- Not tried: call a lost curb reading chance only where the 3D lidar sees level ground at that very spot.

## The test

[`tests/false_stops`](../../../tests/false_stops/PASS_LINE.md) drives a made-up cart with the real stop programs past 54 kinds of real things, curbs, holes and people,
and along clear walks. The line and the test were frozen before the first change. Main against itself with other noise "misses" 9 of 196
people who move, so a [second test](../../../tests/false_stops/AFTER_THE_FREEZE.md) gives both versions the very same readings. Three agents who had not written the
rules broke them, in more than 1,000 drives and many thousand single lidar turns. Three of their cases are in the test now; not yet in it are the slow walker behind a
companion, the person who steps out and comes back, the grating and the half covered hole.

The bodies, the ground and every noise number are made up, and the attackers aimed at weak spots: their rates are not those of a campus walk.
