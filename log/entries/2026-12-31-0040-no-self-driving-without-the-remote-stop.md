## 2026-12-31 (without the remote stop only a person drives) · Claude, for Jih · feat/no-self-driving-without-remote-stop
Goal: Jih, 30 December: only self-driving waits for the remote stop. A person drives first, with a bridge at its contact, and nothing in the code kept the cart from driving itself then.
Did: `wheels`, the last program before the motors, obeys `/cmd_vel` only while `hand_drive` says that the autopilot is locked out, unless started with `remote_stop:=true`. When somebody presses Start it asks for the lock again.
Locked again is not enough: `/cmd_vel` has to say zero first, because the safety monitor repeats the last command for 0.3 s.
Why there: only the real cart runs `wheels`. The simulators and the exam need no new setting, and `hand_drive`, the mux and the safety monitor stay as they are.
Evidence, pretend parts only: 48 new tests, 40 of them a random chain with late messages (the autopilot moves a standing cart by less than 1 cm); `tests/by_hand_only_check.py`, the real programs together: Start pressed 12 times, 0 m.
Five planted faults are each caught. `tests/wheels_node_check.py` ran nowhere on GitHub; both now run in the ros job.
Not solved: a program that sends past the mux; a person who says `remote_stop:=true` with the bridge in. A wire that tells the Pi of the bridge goes into `ByHand.may_drive_itself`.
