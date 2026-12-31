## 2026-12-30 (the wheels tell where the cart went) · Claude, for Jih · feat/wheels
Goal: Jih, 29 Dec: "Build them one at a time with replayable tests. Fix route_feed so it waits for Start".
Did: `cart_base` is a ROS package with one program, `wheels`: `/odom` and its transform, distance from the wheel counts, heading from the tilt sensor's gyro. Any doubt means silence, and the safety monitor stops the cart. The motors stay off unless started with `drive:=true`. The heartbeat relay, brake watch and roll watch are NOT connected yet.
Port: `/dev/ttyAMA0` by default, because the cart drawing of 30 Dec, 05:31 UTC, has the motor board on the Pi's pins 8 and 10 through an isolator; USB only on the bench.
Evidence, NOT TESTED ON HARDWARE, a pretend motor board only: 204 tests; `tests/wheels_node_check.py` 13 of 13: with /imu, the board, the cable or the program gone at 0.3 m/s the safety monitor says zero after 0.24 to 0.34 s. A second agent attacked it: five faults, mended.
Known: with no tilt sensor from the start the safety monitor lets the cart drive without any `/odom`, because `require_odom` is false.
Next: Jih decides on `require_odom:=true`; then the bench list in `cart_base/README.md`.
