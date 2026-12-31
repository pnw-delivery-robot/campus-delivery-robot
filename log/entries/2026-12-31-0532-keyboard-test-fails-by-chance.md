## 2026-12-31 (the keyboard test no longer fails by chance) · Claude, for Jih · fix/keyboard-test-shows-why
Goal: `test_ctrl_s_does_not_silence_it` failed once on GitHub (main 35e29a8, job 163762739706): nothing sent, exit code 1. Is it the test, or the program that drives the cart?
Found: the test. `tests/pretend_laptop.py` closed its terminal while its thread still ran. The next file that was opened got the same number, and the thread typed its last keys into it: now and then a piece of the next
test's pretend ROS, which then read `wx`. The keyboard program ended at the start with `NameError: name 'wx' is not defined`. It never drove. On the cart there is no pretend laptop and no pretend ROS.
Did: the pretend laptop ends its threads before it closes. The tests wait until the program says that it is ready, not 1.5 s, and show its exit code and error text when it ends badly. `tools/wasd_teleop.py` is unchanged.
Evidence: the late-keys tests repeated on GitHub's machines in a temporary job, since removed: before the fix 3 of 34 runs failed, all with this NameError, once in this very test (job 163797229744); with it 0 of 40.
A new test makes the thread slow on purpose: it fails without the fix, 3 of 3, and passes with it. Ruled out: Ctrl-S at any step of the start, and a slow computer (exit code 0 or a timeout, never 1).
Left: the first failure's own error text is lost, so that it had this cause is a conclusion from the same test failing in the same way. After the 40 runs only messages, time limits and the new test's helper changed.
Next: Jih reads and merges.
