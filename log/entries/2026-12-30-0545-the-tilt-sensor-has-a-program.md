## 2026-12-30 (the tilt sensor has a program) · Claude, for Jih · feat/tilt-sensor
Goal: Jih, 29 Dec: "Build them one at a time with replayable tests. Fix route_feed so it waits for Start".
Did: `cart_sensors`, program `imu`: `/imu` from the BNO085, over I2C as the wiring is drawn or over one serial wire. Any doubt means silence. Our own reader: the ready-made ones stamp on arrival, give the last value again or do not tell of a restart.
Found: the maker says the chip holds the I2C wire while it has nothing to say, which also holds up the two curb sensors. We recommend the serial wire (one wire moves to the Pi's pin 21; not pin 10, which carries the motor commands since that day's drawing). Which way yaw counts there is written nowhere, so over that wire it stays silent until somebody has looked.
Evidence, NOT TESTED ON HARDWARE, pretend chips only: 61 tests, `tests/imu_node_check.py` 22 of 22; 100 messages a second, 3 % of a core here. A second agent attacked it: two faults, mended; the open ones are on the page.
Next: the serial wire (24 simulated trips: as good as I2C), then the first hour with the real board (`cart_sensors/docs/tilt-sensor.md`).
