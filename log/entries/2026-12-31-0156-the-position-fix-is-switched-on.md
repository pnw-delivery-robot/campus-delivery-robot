## 2026-12-31 (the position fix is switched on) · Claude, for Jih · fix/position-fix-on
Goal: Jih, 31 Dec (30 Dec in Costa Rica): "Switch 128 on". That is the change of pull request 128, which keeps the cart's place when parked cars change and GPS lies.
Did: `cars_out` and `witnesses` are true and `unsure_for` is 90 s wherever the programs start; one place holds all three, `cart_navigation/settings.py`. Nothing else about driving changed. The quick trips
(`tools/position_trips/`) now drive what the cart starts with; `--off` is the old way. Two tests hold the defaults.
Why now, SIMULATION ONLY: in the exam author's 60 new trips 26 were lost over the position with `main` and none with these switches and the slab edge change (pull request 127, which stays off). 34 arrived, 20 before.
Evidence: `docs/ideas/2026-12-30-position-parked-cars.md`, part 3; `python -m pytest cart_navigation/test`; `python tests/route_start_check.py`, 16 of 16. The Raspberry Pi 5 load test (a cloud computer, no Pi) passes
with the switches on: worst answer to a cloud 0.139 s of 0.20, all four cores 52 %. That day's computer was about 1.4 times slower than the one of 30 December, so it was slowed less; at the old setting every version misses three lines,
also the one that had passed (`docs/ideas/2026-12-30-pi5-load.md`).
Not done: nothing on hardware. Without the slab edge change only 24 pairs of trips stand behind the switches; the exam's next run, with the redrawn cart, checks that. 6 of 124 planted faults still end sure of a wrong place.
Next: that run. In January: where cars really stand beside the route, and how long GPS errors last.
