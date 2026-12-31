## 2026-12-31 (a slope from under the wheels) · Claude, for Jih · fix/room-beside-things
Goal: with this branch the cart once stood for good on an exam trip (8532) with nothing in the way. Find out why, on the newest main.
Found: not made by this branch. With the drive wheels at the foot of a slope and the casters still on it, level ground 0.5 m ahead lies 5 cm over the plane of the wheels. `local_ground.py` marked it as a step and Nav2 found no way, 39 times
in a row. The place is about 7 cm long.
Did: `LocalGround._slopes()` tells a straight slope that begins under the wheels, over the whole width and 0.9 m far. That slope is ground; everything on it is looked at a second time, measured from it.
Evidence, simulation only: put on that place the cart stood for good in 10 of 20 drives with `main`, 11 of 20 with this branch as it was, 0 of 20 now. Whole approaches of 26 m: 10 of 10 arrive with each. 1,200 made-up places near slopes with real steps, drops
and things: 872 marked by `main`, 892 now, none lost; marks where nothing is: 63, now 53.
Seven earlier versions lost something real and were thrown away; three agents and a test found that. In 392 more places with low things of 3 to 7 cm none was lost. A rounded hump 12 cm high and over 2.2 m long is no longer marked when the cart stands with its wheels at its start. `main` marks it only from there, never from
further away, and drives onto it.
Open: one failed look for a way makes Nav2 wait 4 s though the old way is still good. That happens with and without this branch and is not touched here.
Next: Jih says yes or no; driving changes, so nothing is merged without it.
