## 2027-01-01 (ways to break the cart) · Claude, for Jih · attack/driving-code-v1
**Simulation only. Nothing is fixed and no driving code is changed.** Goal: somebody who did not build it looks for ways to get the cart stuck, lost without knowing it, or dangerous, and leaves them as cases.
Did: four attackers on the quick rigs (the guard, the position, people and weather and sensors, the brake check), then the worst of it again with the cart's real programs: 170 drives on `a01af22`, with controls, and a few on `main` with 131.
Dangerous: held up for 3 or 5 s while the wheels turn and GPS is away, it drives on sure of itself and wrong, 9 of 9 (0 of 3 without). A 3D lidar that sends its last turn again and again: into a person lying there, 6 of 6 (0 of 3).
By hand close to an edge: a wheel over it in 4 of 10 with water in the gutter (0 of 10 dry).
Stuck or calls a person: 50 people per 100 m, a 30 cm puddle under a curb sensor, leaves of 5 cm, trodden snow of 4 cm.
The brake check: no false stop in 1,600 starts. But a dead brake it found is forgotten when the program restarts, and one late loop of the Pi before green ends in a fault that only a laptop clears.
Did not hold up with the whole cart: a low dog (0 of 18 touched), a 2D lidar blind to one side (0 of 14), being carried on with good GPS.
Not known: how often any of this happens on campus. Every rate is a guess, and so is how puddles, leaves and a broken lidar look to the sensors.
Record: `exam/attacks/README.md`, `exam/cases/attacker_v1.json`, `exam/attacks/near.py`. The frozen exam is untouched.
