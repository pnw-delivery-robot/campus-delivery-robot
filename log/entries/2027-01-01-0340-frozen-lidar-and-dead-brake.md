## 2027-01-01 (a frozen lidar and a forgotten brake) · Claude, for Jih · fix/frozen-lidar-and-dead-brake
**Simulation only. This changes stopping and driving code, so merging waits for Jih.** Two of the four fixes proposed after the attack on the driving code; Jih: "Write both as a draft". Lifting the cart and water in the gutter are untouched.
Frozen 3D lidar: a picture that the lidar has sent before, one of its last 20, no longer counts as a new one, whatever its time stamp says. The old rule for a silent lidar then stops the cart after 0.5 s. One message that came twice does no harm.
Dead brake: the last result of the brake test is kept in `~/.cart/brakes.json` and read at the start. Only a passed test clears it. No file, half a file or a card that takes nothing counts as a brake not proven good.
**What changes for people:** the first time on a new computer the brakes must pass one test before anybody drives, by hand too. Until now driving by hand needed none.
Measured: after a restart with a dead brake the cart can be driven by hand 0 of 10 times, was 10 of 10. False stops on 36 drives of 25 m: the same to the last digit, before and after. A healthy lidar on a cart that stands still: 0 repeats in 1,500 pictures, also with noise of 0.3 mm rounded to 1 mm.
Left open: a lidar whose slow axis stands still while it goes on sending fresh points (1 of 6 before). A card that stops taking anything, deleting included, between a good test and a bad one. Brakes that somebody changed since.
Found on the way: with "casters any way" two of three tests can't tell, so that first test wants the casters set straight.
Record: `cart_base/README.md`, `cart_perception/README.md`, `cart_base/test/test_brake_memory.py`, `cart_perception/test/test_silence.py`, `tests/brake_test_check.py`.
