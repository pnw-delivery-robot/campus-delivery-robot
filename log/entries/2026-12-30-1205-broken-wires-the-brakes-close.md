## 2026-12-30 (broken wires: the brakes close, and no wheel runs away) · Claude, for Jih · feat/broken-wires
Goal: from the finished wiring drawing: motor command wires that break must also close the brakes, and a broken encoder wire must not make a wheel run at full speed.
Did: `cart_base/stop_loop.py`: the pulses that hold relay K8 in come from the loop that talks to the motor board, only after a round of good answers, and stop with any fault of a wheel, an encoder
or a brake coil. The pin OFF drops K8 in 0.02 s and is tested before every start. Only a person at the green button starts it again. `wheel_watch.py` also averages the current over 2 s: an encoder that
skips counts makes the motor turn faster than it says, and then it takes less current than its speed explains.
Two attacks by other agents: 8 and 7 points. Fixed: green opened the brakes for 2.6 s while the board reported a fault; a board that takes 2 ms or more per answer could not start; a dead encoder at a crawl;
an encoder that skips counts. A first rule for that one compared wheels and tilt sensor; it stopped carts that only slip, so the current rule took its place.
Evidence, a pretend cart written by us, never on hardware: `test/test_broken_wires.py` and `tests/broken_wires_check.py` (the real program in real time), 20 to 24 more runs a fault for the table in
`cart_base/README.md`. Pulses end after 0.26 s at worst for the command line, 0.42 s for one encoder wire at driving speed, some seconds at a crawl; it moves 0.43 m at most until it stands.
60 healthy carts, 90 s each: two stops for nothing with the new, lighter cart, one with the old, all in a hard shove.
The wiring report's fault simulator (`sims/wiring/faults.py`) knows the pin OFF now: a dead OFF pin is found at every start instead of once a month, all other rows are as before.
Built on pull request 124: without it a program that starts to listen holds up the pulses, and the cart stops for nothing. Run again with the new, lighter cart (25.56 kg loaded, 20.56 empty): no wire
break stops later or farther.
Not seen: a fifth of the counts lost, or a third below 0.3 m/s. Not connected: the roll watch and the brake test before a trip. Not known: whether K8 really lets go in 0.02 s, how often a real Pi is
late with a pulse, how late the board's current reading is.
