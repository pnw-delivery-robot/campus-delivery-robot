## 2026-12-30 (no GitHub check hides a failure any more) · Claude, for Jih · fix/hidden-check-failure
Goal: a green mark has to mean that the check passed. One did not: `tests/teleop_mux_check.py` failed one of its 28 cases from 27 December (pull request 96) on, in 128 of 138 green runs of 30 December.
Found: the step was "check | tee file" in a shell without pipefail, so it had the exit code of tee. The second step like it (quitting the keyboard teleop) passed every time. 1,622 job logs of 30 December read: no other hidden failure. But
`cart_navigation/test/test_route_sender.py` (pull request 132) needs rclpy and skipped itself everywhere: it passes, 30 of 30, and now runs in the ros job.
The case itself was the test's fault. It changed "what is silent" and pressed the creep button in the same step; when hand_drive read the press first, a curb sensor was still silent for it, and it refused, as it should. 16 runs with a note at
each press: the 2 that failed are the 2 where the press came first. The cart got no command in any of them.
Did: every step runs with pipefail; the test waits 0.6 s before the press and has a 29th case, that the cart really creeps before the LiDAR comes back; `tests/ci_no_hidden_failure_test.py` keeps it so; the ros job also starts when only
a `tests/route_*` or `tests/walk_maps_ros_*` file changes; the wheel and sensor programs are loaded once too.
Evidence: 16 of 16 runs pass with real ROS 2 here. With a lost press, a creep that goes on when the LiDAR is back, or a creep command that is never sent, 3 of 3 runs fail each time. The new test fails on the old workflow.
Not changed: any program of the cart. Still true: `tools/ask_cart/test_read_only.py` never runs on GitHub (it needs ros_mcp).
