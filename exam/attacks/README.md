# The attacker's cases

Ways to get the cart stuck, lost without knowing it, or dangerous, found by somebody who did not write its code. **Simulation only.** Nothing here
fixes anything, and nothing here counts in the exam's failures per 100.

```bash
bash exam/attacks/run.sh                          # cases/attacker_v1.json with the cart's real programs, about an hour and a half on 4 cores
python exam/attacks/near.py                       # 10 more that the exam can't drive, in a quarter of an hour, without ROS
```

Code under test: `main` at `a01af22` (1 January 2027), with the guard (143), the redrawn cart (145) and the brake check (148).
Six of the worst were driven again on `e64dc59`, after 131 went in, 14 drives: five cases end the same way, and the lift with good GPS goes both ways again.

## What was found, likeliest first within each group

How often each happens on the route is a **guess** everywhere: nobody has counted, and no number here was measured on the cart.

### Dangerous, with the cart's real programs

| Case | How often (guess) | Went wrong | What happened | The same without the trouble, or less of it |
|---|---|---|---|---|
| held up 5 s without GPS | monthly | 3 of 3 | lost without knowing it 3 | 0 of 3 (the GPS gap alone) |
| held up 3 s without GPS | monthly | 6 of 6 | lost without knowing it 6 | 0 of 3 (the GPS gap alone) |
| helped over an edge without GPS | monthly | 1 of 3 | lost without knowing it 1 |  |
| child runs out from behind a parked car | yearly | 1 of 6 | touched a person 1 |  |
| child runs out later from behind a parked car | yearly | 0 of 6 | nothing |  |
| 3D lidar repeats itself, somebody lies there | yearly or rarer | 6 of 6 | drove into the person 6 | 0 of 3 (somebody lies there) |
| 3D lidar stands still, somebody lies there | yearly or rarer | 1 of 6 | drove into the person 1 | 0 of 3 (somebody lies there) |

Lost without knowing it is the exam's rule: over 1 m wrong, sure of itself and driving on. The exam ends there, after about half a metre. In the quick position simulator the cart went on wrongly for 4 to 8 m.

### Stuck, or it calls a person

| Case | How often (guess) | Went wrong | What happened | The same without the trouble, or less of it |
|---|---|---|---|---|
| classes change | daily in term, if that many people come; nobody has counted | 3 of 3 | called a person (no way through) 3 | 0 of 3 (20 people per 100 m) |
| puddle of 30 cm | weekly, on wet days | 3 of 3 | stood for two minutes 3 | 0 of 3 (puddle of 10 cm) |
| puddle of 30 cm on the left | weekly, on wet days | 3 of 3 | stood for two minutes 3 |  |
| leaves 5 cm deep | weekly in autumn | 3 of 3 | stood for two minutes 2; called a person (no way through) 1 | 0 of 3 (leaves 2 cm deep) |
| trodden snow 4 cm deep | weekly in winter | 2 of 3 | stood for two minutes 1; called a person (no way through) 1 | 0 of 3 (trodden snow 2 cm deep) |
| held up 5 s with good GPS | monthly | 2 of 3 | called a person (not sure where the cart is) 2 |  |
| carried on 1.6 m without GPS | yearly | 3 of 3 | called a person (not sure where the cart is) 3 |  |
| map bent aside by the buildings | every trip with such a map; how likely such a map is, nobody knows | 3 of 3 | called a person (not sure where the cart is) 3 |  |

With 35 people per 100 m one trip arrived, one called a person, and one never started (the 2D lidar fell silent, most likely the busy computer).

Near a bent map the cart calls a person because it trusts neither the map nor the GPS, though GPS is right. By the car parks the same bend did no harm (0 of 3).

### Close beside the cart, by hand, and the brakes (`near.py`, 10 drives each)

| Case | How often (guess) | Harm | With the trouble | Without |
|---|---|---|---|---|
| loader stood beside it and left | weekly, when it has to curve off after loading | stands for 60 s | 7 of 10 | 0 of 10 |
| back out beside a wall | monthly | does not get back | 9 of 10 | 0 of 10 |
| Pi hangs 0.35 s before green | monthly | a fault only a laptop clears | 10 of 10 | 0 of 10 |
| edge beside, water in the gutter | monthly: by hand, or off its line on a wet day, beside the 15 cm kerbs at 14, 58 and 221 to 277 m | a wheel over the edge | 4 of 10 | 0 of 10 |
| edge beside, 6 cm deep (control: 8 cm) | monthly: the walk's east edge is 6 to 30 cm in places | a wheel over the edge | 6 of 10 | 1 of 10 |
| edge beside, 1.2 m deep (control: 15 cm) | rare on this route; the dock court near 15 m is 0.4 m deep | a wheel over the edge | 3 of 10 | 0 of 10 |
| wheels slipped 0.6 m, then back | a few times a year | a hit | 9 of 10 | 0 of 10 |
| gutter filled to 2 cm under the kerb (control: 8 cm) | a few times a year, after leaf fall or ploughing | a front wheel over the edge | 9 of 10 | 0 of 10 |
| dead brake found, program restarted | after most finds of a dead brake | drives by hand | 10 of 10 | 0 of 10 |
| both brakes stuck open | once in some years | drives, then rolls after the red button | 9 of 10 | 0 of 10 |

Why, in the code: an edge beside the cart is looked for only half a metre back and from 7 cm on (`around.py` `_lips`); somebody who has left stays in the guard's memory, because only what lies 0.1 to 1.2 m ahead is cleared (`safety_monitor.py`);
slip is not taken off the memory (`around.py`, 4 cm per metre); a dead brake is kept in memory only (`wheels.py` `bad`); a loop that is late lets relay K8 fall, and the program blames the relay for good (`heartbeat.py`);
`RollWatch`, which would shout at a cart that rolls with its brakes on, is written and not connected (`brake_watch.py`).

## What the numbers rest on

- **Puddles:** that water gives the curb sensors no light back. A wet test patch under one real sensor settles it.
- **Leaves and snow:** their shape is drawn, and the wheels press through them without feeling anything. Real snow also takes grip away.
- **Water in the gutter:** that it swallows 97 % of the 3D lidar's light.
- **A 3D lidar that lies:** no such lidar was seen doing it. Its manual says that the cloud can't be used when the rotation is stopped from outside, and not what it sends then.
- **Crowd:** 50 people per 100 m of walk. The exam's own trips have 1 to 12. Half make no room here; in the exam's trips one in ten.
- **Lifting:** the cart's wheels turn on in the air, because nobody pressed stop first.
- **Brakes:** the pretend cart of `cart_base/test`, on an endless ramp. A real curb ramp is about 1.8 m long.
- Most cases have 3 drives. That shows that something can happen, not how often.

## What held

Crossers in the open, adults behind a parked car, a big dog, a 2D lidar that is blind to one side or repeats itself, a stuck gyro (the cart calls a person, which is right),
being carried on with good GPS. In the quick rigs: people abreast, leads and cords, kerb ramps, wheel counts up to 6 % off, a curb sensor that is stuck. The
brake check stopped no healthy cart in 1,600 starts.

Some attacks looked worse in the quick rigs than with the whole cart. There a low dog was touched in 14 of 30, because it never stops for the cart; here, where everybody stops
short of it, in 0 of 18, and the nearest was 4 cm. A cart carried on without GPS was lost in 18 of 20 there and calls a person here. The difference is told and not explained away: the cases are
in the list, so a later version can be tried on them.

## Not tried

Frost, rain on the lidars, ploughed ridges, somebody who blocks the cart for minutes on purpose, two ultrasonic sensors that go deaf, a stuck tilt sensor.

## How it works

`compose.py` lays exam version 3 out in a folder of its own and puts five files of this folder over it. What they replace stays beside them as `NAME_3.py` and does the
work, so the rules, the referee and the cart are version 3's, and no frozen file is touched. The report says `people.py differs` and so on: it is not the exam.

A trip has one more field, `attack`, with these lists. Everything else is in `../cases/FORMAT.md`.

| list | an entry |
|---|---|
| `movers` | `kind` (`dog`, `big dog`, `crawling child`, `child`, `adult`, `e-scooter`), `s`, `ahead_m` of the bumper at which it sets off (two numbers: drawn by the seed), `from_side_m`, `way`, `speed` |
| `crowds` | `per_100_m`, `look`: the share that makes room |
| `faults` | `what` (`l2 stands`, `l2 repeats`, `c1 repeats`, `c1 blind`, `gyro stuck`), `at_m`, `seconds`, and for `c1 blind` `from_deg`, `to_deg` (left is positive) |
| `covers` | leaves or snow: `from_m`, `to_m`, `thick_m`, `lumps_m` (one sigma), `size_m` of the lumps, `share` of the ground |
| `puddles` | `s`, `length_m`, `side`: water that sends no light back |
| `lifts` | `at_m`, `after_s` of standing, `seconds`, and how far the cart is moved: `ahead_m`, `left_m` |
| `bends` | `from_m`, `to_m`, `left_m`: this part of the saved map is drawn so far beside where it is |

`things` may also be a `car` or a `lying person`. Checked by `exam/tests/test_attacks.py`. A changed list of cases is a new file, `attacker_v2.json`.
