## 2026-12-30 (the GPS receiver has a program) · Claude, for Jih · feat/gps-campus-metres
Goal: Jih, 29 Dec: "Build them one at a time with replayable tests. Fix route_feed so it waits for Start".
Did: `cart_sensors`, program `gps`: the LG290P's place in campus metres on `/gps`, raw on `/gps/fix`, with the receiver's own doubt and ours. It moves plain satellite positions by the 1.33 m between the two datums. Until somebody has checked it at known corners on campus it never claims centimetres, and `cart_position` then does not use it.
Found: the campus map's metres are 0.44 % short north to south (1.35 m between the two doors), because of the formula it was drawn with. The program keeps the map's formula. Indiana's correction network is NAD83(2011), as the photo is.
Evidence, NOT TESTED ON HARDWARE, a made-up receiver only: 85 tests, `tests/gps_node_check.py` 17 of 17. With `cart_position`, no lidar, 80 s: 28 mm off at most when checked. A second agent attacked it: five faults, mended; the open ones are on the page.
Next: corrections (an agreement with InCORS, a phone's internet, a ready-made client), then the campus check in `cart_sensors/docs/gps.md`.
