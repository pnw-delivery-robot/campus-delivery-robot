## 2026-12-31 (the brakes are tested before a trip) · Claude, for Jih · feat/brake-test
Goal: nothing noticed a brake that does not hold. The relay for a test was in the drawing, a draft of the test too, connected to nothing; and that draft had to roll the cart 0.4 m.
Did: `cart_base/brake_test.py`, run by `wheels`. The first press of Start tests both brakes standing, each by itself, and leaves the autopilot locked; the next one drives. Each wheel is pushed with its brake
open, clamped by relay K10 with 1.36 A more, and open again. A brake that gives way is named and nothing drives. A test that can't tell never counts as held. The draft `StartTest` is gone.
Evidence, simulation only: 0 of 1,800 pretend carts with a bad brake pass (0 to 1.0 N.m; the ramp needs 1.0), 99 of 100 good ones with their casters nearly straight, 37 of 100 with casters any way, the rest are asked to be set
straight. The cart moves up to 8 cm. `tests/brake_test_check.py`: 7 of 7 with the real programs, new on GitHub. A second agent attacked it: seven kinds of faults, mended with tests; a brake of 0.84 N.m passed before.
Guesses: motors, casters, readings, the 1.36 A, the 10 minutes a test counts. Not tested on hardware: no brake, no relay, no board.
It needs `remote_stop:=true` (135): without it Start is refused as before and tests nothing.
Open: the roll watch after a stop; a brake that holds only one way; whether Jih wants a dead brake to block driving by hand as well, as now.
Next: Jih reads and merges; then the bench list in `cart_base/README.md`.
