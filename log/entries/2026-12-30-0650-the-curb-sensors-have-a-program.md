## 2026-12-30 (the curb sensors have a program) · Claude, for Jih · feat/curb-sensors
Goal: Jih, 29 Dec: "Build them one at a time with replayable tests. Fix route_feed so it waits for Start".
Did: `cart_sensors`, program `tof`: `/tof/left` and `/tof/right`, a near and a far spot each, from the two VL53L1X. A dead, stuck, dirty or late sensor says "no ground" or nothing, and the cart stops. It sends nothing before somebody has measured a flat floor.
Found in the maker's papers: ST calls the chip an indoor or shade sensor, and somebody's three over grass in the sun gave a third of their readings. Then the cart stands. Try the two boards ($46) in the sun before the big order.
The smallest view that the placement study took reaches 0.45 m on dark grey, and the far spot is 0.67 m away: the program uses six times as much of the receiver.
Evidence, NOT TESTED ON HARDWARE, pretend sensors only: 106 tests; `tests/tof_node_check.py` 16 of 16 with the real `curb_detector` and `safety_monitor`: zero after 0.02 to 0.23 s. By sums the cart stands before a 10 to 15 cm edge up to 70 degrees off square; flatter than that a tyre goes over.
A second agent attacked it: four faults, mended. Open: `curb_detector` still sets its own zero at the start, on top of ours; started at a ramp it can miss a 10 cm edge close in.
Next: the two boards outdoors, pass at 99.5 % good pairs and 10 mm of tremble at 0.45 and 0.67 m (the page has the test), then the first hour in `cart_sensors/docs/curb-sensors.md`.
