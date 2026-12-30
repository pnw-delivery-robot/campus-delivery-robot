## 2026-12-30 (the Start test no longer fails by chance) · Claude, for Jih · fix/start-check-steady
Goal: `tests/route_start_check.py` failed again and again on GitHub tonight, on main too, and held up every pull request.
Found: not a slow computer. Fast DDS, which carries the messages, looks at the shared memory of every program that has just begun to listen, sleeps 1/3 s at a time for up to 1 s, and holds the
sender meanwhile (`SharedMemGlobal.hpp`, `healthy_check()`; seen in the stacks of the stuck program). The pretend safety monitor then fell silent, and the programs rightly locked the cart.
Did: this check passes its messages over the network code of the same computer. One case starts a launch file again and gave it 4 s, which a busy computer needs for that alone: it has 20 s there now.
Only the check changed: the half second of silence that locks the cart, what Start does and what counts as a failure stay as they are.
Evidence, SIMULATION ONLY: 11 whole checks in a row on a computer with twice the work it can do, 176 cases, none failed; before, it failed on the idle ones of GitHub.
With the Start wait taken out of `route_feed.py`, 12 of the 16 cases fail, as they must.
Not solved here: the cart's own safety monitor is held up the same way. That is a stop fault with a check and a pull request of its own.
