# Ideas we tested

"I think this could work" is where an idea starts. This page says what happened next, also when the answer was no.
Why we do this: [the goal](../GOAL.md). To add one: copy [TEMPLATE.md](TEMPLATE.md) to `YYYY-MM-DD-short-name.md`, fill in part 1
before the run and part 2 after it, then add a row here.

**Every result below comes from a simulator or a calculation. None was tried on a real cart.**

## Tested

These tests are older than the template. Most had no pass line written down before the run, so read them as findings, not as exams.

| Idea | What happened | Kept? | Where |
| --- | --- | --- | --- |
| Drive many slightly broken carts instead of one perfect cart | 186 of 200 finished the test track. It showed that tall steps are the weak point | Kept as a method; it was run on an earlier cart | [report](../spikes/2026-12-01-domain-randomization/README.md) |
| A forward 3D LiDAR, because the flat one misses benches | Stopped for all 14 kinds of campus furniture, against 10 without it | Kept: approved, not bought (D-017) | [report](../reports/2026-12-04-front-3d-lidar/README.md) |
| Bigger wheels or more torque to get over lips | No help: a caster that meets a lip alone is what stops the cart | Dropped; the real lips get measured first | [report](../reports/2026-12-04-lip-margin/README.md) |
| Unity as the simulator instead of Gazebo | The campus, curbs, braking, grass and the route work in Unity. Two of the cart tests, slow lips and tipping, still disagree with what we expected | Kept (D-022) | [Unity cart tests](../unity/python-bridge.md#the-cart-in-play-mode-tests) |

These had their pass line written before the run:

| Idea | What happened | Kept? | Where |
| --- | --- | --- | --- |
| Ask Claude why the cart stopped, through ROS MCP | 24 of 24 known causes right, but a plain script got 24 too; 5 of 5 breakdowns nobody had listed, where the script got none. ROS MCP has no lock of its own | Kept, computer only; the script is the one for the cart | [page](2026-12-25-ros-mcp.md) |
| Inspect AI as the scorer for tests of an AI | Scores saved answers for free; asking Claude by itself needs a paid key | Kept for tests of AI | [page](2026-12-25-inspect-ai.md) |
| SUMO: people from a class timetable, with the cart among them | The cart got stuck on none of 60 trips. **But the day's shape failed:** our invented people bunch at class changes about four times more than published counts | Kept for where and when it is busy, not for how many people | [record](2026-12-26-sumo-class-change.md) |
| MiroFish's engine: made-up students read news and change their plans | Too slow on our computer, and the students copied each other | Dropped | [record](2026-12-26-mirofish-crowd.md) |
| AgentSociety: made-up people who also move over a map | Not run: it needs a paid language model, and a study found its trips far from real ones | Not now | [record](2026-12-26-agentsociety.md) |

## Tested on the current cart

In simulation only. The numbers are from 24 to 30 December.

| Idea | What happened | Kept? | Where |
| --- | --- | --- | --- |
| Two small wheels in front, so that a shove does not tip the cart | Dangerous trips about halved in the hard test | Kept in the drawing | [report](../reports/2026-12-25-anti-tip-s30/README.md) |
| Join the motor leads through a resistor to hold the cart on a ramp | Slowed it, but it still crept at 8 to 15 cm/s by our sums | Dropped, a spring brake on each wheel instead | [report](../reports/2026-12-24-whole-cart-check/README.md) |
| Lidar for finding the position | No gain in the hard test; not tried on the whole route | Not now | [report](../reports/2026-12-25-failure-rate/README.md) |
| Four driven wheels with a rocking axle | Gets over lips up to 45 mm, but is heavier, slower and about $370 more | Waits until the route's lips are measured | [report](../reports/2026-12-25-failure-rate/README.md) |
| Nav2 steers round things instead of only stopping | Short drives: 23 of 23 reach the goal by day, 16 of 16 in made-up snow, nothing touched. **Long routes failed:** 12 of 15, the line was 90 % | Merged on Jih's yes (27 December), simulation only; not on the cart before it has a position | [record](2026-12-26-nav2-steering.md) |
| The cart finds its place from the 3D lidar, a saved map, the wheels and GPS | Within 0.5 m in 45 of 47 replays, never lost without saying so in those, the whole route 2 of 2. **Long pieces failed:** 18 of 21, the line was 90 %. A second agent still fools it in 8 of 95 attacks | Merged on Jih's yes (27 December), simulation only | [record](2026-12-26-position.md) |
| The position fix and the slab edge fix, switched on together | 34 of 60 fresh trips arrive, 20 with `main`; none dangerous. By the logs the position fix does it; neither was driven alone. The edge fix stopped for good at 5 steps down that `main` drove over | The position fix stays; the edge fix is not ready and stays off | [record](2026-12-30-both-fixes-together.md) |
| The position fix alone, on the redrawn cart; then the guard (143), more distance to parked things (131) and slab edges (127), each on top | Simulation only, 40 fresh trips: 9 arrive with `main`, 21 with the position fix. On top of it 20 with 143, 21 with 131, 17 with 127. None dangerous | Position fix kept. 143 holds its line. 131 does too, with one trip lost that may be its own. 127 stays off | [record](2026-12-31-position-fix-on-the-redrawn-cart.md) |
| One Raspberry Pi 5 with 4 GB runs everything: Nav2, the position, routing and the stops | On a cloud computer slowed to a Pi's likely speed a whole trip passes every line, with 1.6 GB used. At the slow end of the estimate the stops are in time but the processor is over our line. **No Pi has run it yet** | The 4 GB board stays in the plan; the test runs on it the day it arrives | [record](2026-12-30-pi5-load.md) |
| Stop whenever commands or sensors go silent | 6 of 200 simulated curb runs drove off the edge before, none after. It stops for nothing 21 to 58 times per 100 m with people beside it | Kept | [cart_perception](../../cart_perception/README.md) |
| Fewer stops for nothing: watch a person's near side, discount lidar noise, ignore a single lost curb reading | From 21 to 7 per 100 m, but in 15 of 896 drives of an attacker it touched people whom today's code avoids, and it missed thin stakes | **Thrown away** (30 December), simulation only; the test stays | [report](../reports/2026-12-30-false-stops/README.md) |
| Find the edges between slabs with the 3D lidar and steer round them | On the trip exam's 40 trips it lost to `main`, 17 against 21: it stood for good before edges that the cart gets over. Now it only passes edges with level walk beside them: 20 of 24 fresh ones arrive, 16 without; at steps over the whole walk 9 of 14, 10 without. Worth about 5 of 100 trips at most | **Rests, switched off** (31 December), simulation only, until the route walk finds an edge over 20 mm with level walk beside it | [report](../reports/2026-12-30-slab-edges/README.md) |
| Meet such an edge squarely, through a gate in the planner's map | An attacker's drives stopped at it in 17 of 18, and it gained nothing in 15 others | **Thrown away** (30 December), simulation only | [report](../reports/2026-12-30-slab-edges/README.md#what-was-tried) |
| Let the controller keep 0.10 m from things instead of 0.03 | Past a parked sign and bin in 12 of 12 drives, before 4 of 12; nothing lost at 32 places that went well. 40 whole trips: 21 arrive with it and without it. The one trip that stood for good with nothing there was another fault, a slope that began under the wheels; mended on the same branch | Kept, merged on Jih's yes (31 December), simulation only | [report](../reports/2026-12-30-parked-objects/README.md) |
| The cart keeps its place when parked cars change and GPS lies: leave car parks out of the map, let the surroundings judge GPS, wait longer | Trips lost over the position: 11 of 24 before, 0 of 24 after, simulation only. The other losses, slab edges first, stay | Kept, switched on by Jih on 31 December | [record](2026-12-30-position-parked-cars.md) |

## On the list, no result yet

Jih asked on 25 December for the ones that suit our cart to be tried. Being listed here says nothing about whether they work.

| Tool | What we want to find out |
| --- | --- |
| EmbodiedSplat, which turns a phone scan into a simulated room | Is one scanned hallway good enough to drive in? |
| CityWalker, which learned to walk from city videos | Does its path match our planner's on the same clip? |
