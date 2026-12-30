## 2026-12-30 (another program, or a weak wifi, could silence the safety monitor) · Claude, for Jih · fix/safety-monitor-not-held-up
Goal: found while steadying the Start test: can the cart's real safety monitor get stuck while it sends?
Found: yes, in two ways, with ROS's own settings. A program sends to each listener itself and waits for it. One: Fast DDS looks at the shared memory of a program that has just begun to listen
and sleeps 1/3 s at a time, for up to 1 s a newcomer (`SharedMemGlobal.hpp`, `healthy_check()`). Two, found by the agent that attacked the first fix: a laptop listens, the radio jams, and the
monitor stands still in the middle of sending until the radio is free. Also: programs started before and after wifi came lost each other when it went.
Did: every launch file of the cart keeps its messages inside the computer and out of shared memory (`cart_perception/messages.py`); the keyboard tool too. New: `tests/stop_chain_check.py`, the
real launch files in real time while programs come, listen, leave and crash, in CI.
What it costs: ROS on a laptop no longer hears the cart. Look through `ssh` or `foxglove_bridge` on the Pi. A Jetson will need a way of its own.
Evidence, SIMULATION ONLY, on a cloud computer, never a Raspberry Pi: counts and runs are in the pull request. A pretend radio jammed for 16 s: `/cmd_vel` silent from the fourth second on before,
never longer than 0.06 s now.
Before the real cart: this check and the load test (`tools/pi5_load`) on the Raspberry Pi itself, and a trip out of the wifi's reach with a laptop looking in.
