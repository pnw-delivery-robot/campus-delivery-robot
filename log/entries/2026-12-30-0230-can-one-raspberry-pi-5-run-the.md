## 2026-12-30 (can one Raspberry Pi 5 run the whole cart) · Claude, for Jih · feat/pi5-load-test
Goal: Jih, 29 Dec: "write a load test for the Raspberry Pi 5 running Nav2, position and routing together: CPU, memory, temperature and worst-case delay, with a pass
line set first", and on 30 Dec "Check the Pi first". The parts are bought from 10 January.
Did: `tools/pi5_load/`: one command that plays a whole trip to every program of the cart, plants obstacles, and holds the run against a pass line committed before the first run.
A second agent tried to break it and found ten things; the ones in the test are repaired.
Evidence, A CLOUD COMPUTER WITH MADE-UP SENSORS, NOT TESTED ON HARDWARE: at a Pi's likely speed (every core 2.1 times slower) a whole trip of 325 m passes every line: worst lidar reading to answer 0.133 s of 0.20, 1.64 GB of 3.0, cores 52 % of 70.
At the slow end of the estimate (3.1 times) the stops are in time, 0.166 s, but the cores are at 78 %: not passed. Slower than that single answers come too late, up to 0.31 s at 3.6 times. Giving the stop programs
priority and leaving out `lidar_obstacles` brought them under 0.19 s in three of three one-minute pairs, but one answer of a whole trip still took 0.256 s. Driven live, both slowed trips called a person at 253 m, unsure of the position; at full speed two of three arrived. 15 tests pass.
Found: a raw saved 3D map is far too big for a Pi of any size (about 270 bytes a point while it loads), it must be thinned on a laptop first. `lidar_obstacles` does work
nobody uses while there is no Jetson. No launch file gives the stop programs priority. nav2_route refuses the committed route graph for its empty fields (known since 26 Dec).
Not touched: the cart's own programs and launch files, and `exam/`.
Next: run the one command on the real Pi 5 the day it arrives, before anything is bolted down.
