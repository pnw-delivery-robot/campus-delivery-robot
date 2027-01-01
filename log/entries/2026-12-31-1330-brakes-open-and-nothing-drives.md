## 2026-12-31 (brakes open and nothing drives) · Claude, for Jih · fix/watch-brakes-before-drive
Goal: an attack on the wiring found one kind of single fault that the drawing can't hold. With relay K5 or K7 dead, or fuse F2 blown, green opens both brakes and the motors do nothing, so the cart rolls down a ramp.
Did: `cart_base/heartbeat.py` ends the pulses when a brake coil has current for 0.5 s and the RoboClaw still says "stopped", and when the motors' supply lies more than 1.5 V under the battery, or under 10 V, for 0.2 s after
green. The screen keeps the reason until a green works. For that the driver also reads the RoboClaw's own supply (its command 25). The start test leaves the pulse pin low while it tests the pulses alone: with both pump capacitors
shorted a Pi that dies with that pin low would keep the brakes open, and the test passed it before. The screen shows how long K8 took to let go.
Evidence, simulation only: the new tests failed on the old program. Loaded, down 1:12, 40 trials each with other relays, delays and batteries: 0.13 m at most with K5 dead, 0.08 m with F2 blown. Before, with K5 dead, it did not stop in the 30 s of any
of 20 trials; how fast it rolls depends on whether a stopped RoboClaw brakes its motors, which nobody has seen. 200 good starts with slow relays, late ticks, one lost answer each and 11.4 to 14.6 V: none refused.
Two other agents attacked it, one after the other. Mended with tests: on a full battery the pre-charge is over 10 V, so F2 was missed; holding S5 to push by hand, and then pushing a second time, ended in a fault that asked for a
reset. After three pushes within one test it still does. A RoboClaw that hides its own supply voltage now does not start.
Guesses: the 0.5 s, the 0.2 s, the 1.5 V, every relay time. Not tested on hardware. The checks with the real ROS programs (`tests/`) were not run here.
Open, not built: K12 dead leaves both motors loose; only the driver's rolling wheel rule sees it, after about 0.3 m. Pressing S5 during the start test. Battery limits by one reading, not three in a row. 24 V over 26.4 V. No start on a battery
too weak for the relays. The curb sensors' zero taken with the cart on blocks. A comparison with K8's time on the first good day.
Next: Jih reads and merges; then bench stage 7 with K5, K7 and F2 pulled one at a time, wheels in the air.
