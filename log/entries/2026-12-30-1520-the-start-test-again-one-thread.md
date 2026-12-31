## 2026-12-30 (the Start test failed once more: its own pretend cart held up its pretend sensors) · Claude, for Jih · fix/start-check-one-thread
Goal: `tests/route_start_check.py` failed on main after pull requests 123 and 128, each time one case five times out of five. 123 had fixed one cause (shared memory), not this one.
Found: the pretend safety monitor was a thread of the same Python program as the pretend cart and the pretend Nav2, which ROS drove with six more threads. Python lets one thread run at a time, and the
six took that turn again and again. The pretend monitor then waited 0.3 to 0.45 s here and up to 1.9 s on GitHub, and from 0.5 s on the cart rightly locks itself. It is worst on an idle computer
with several processors, so driving a failed case again alone made it worse; held to one processor it does not happen. The checks on a busy computer, on which 123 rested, could not see it.
Read from 36 runs on GitHub: it hit main after 123 and after 128, and 124's own branch once. So it is none of theirs. No program of the cart has a second thread.
Did: the pretend Nav2 drives in steps of a timer, and one thread does all of ROS. What the cases ask, the half second and the limits are unchanged.
Evidence, SIMULATION ONLY: the case that failed, alone on an idle computer: 0.29 to 0.45 s before, 0.05 to 0.06 s after. The whole check: 16 of 16 with 0.05 s at most, twice more with twice the work the
computer can do, 0.10 s at most. With the Start wait taken out of `route_feed.py`, 13 of the 16 cases fail, as they must.
