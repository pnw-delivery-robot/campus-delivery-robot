# Fewer stops for nothing, and nothing real missed: the pass line

Written on 30 December 2026 (UTC), before any stop program was changed, and frozen with the test (`frozen.sha256`). **Simulation only.** It
judges changes to `cart_perception/`. `docs/current-design.md` says that the cart stops for nothing about 75 times per 100 m with people beside it.

## The limit that never moves

Jih: "stop if smth is infront, no matter what like, human / chair". So a change may only tell real things from nothing. The lane (the cart's width
and 15 cm on each side), the stopping distance, the 0.8 m, the silence rules and the wait for Start stay as they are. A person close in front is
never counted as a false stop.

## 1. Nothing missed (`missed.py`)

Main at 7cbf41e and the changed version meet the same case with the same noise.

- **0 misses.** One case that main catches and the change does not, and the change is thrown away, however many false stops it saves. 0 also holds
  for the cases of whoever attacks it.
- For things that stand still and for edges, the change may stop later by at most 2 cm in the middle case and 10 cm in the worst.
- Touches while driving, over all cases, those included that main misses too: not more than main's.
- 51 kinds of things: 35 to build with, and 16 `HELD` ones that nobody runs on a changed version before the verdict.

## 2. The target (`false_stops.py`)

A stop is false when, now and in the half second before, nothing was in the lane within the stopping distance and 10 cm, nobody was about to come
within 15 cm of the cart in 2 s, and no edge lay within 1.2 m (`truth.py`, written apart from the stop programs).

| Walk | Main today, on the building seeds | Target |
| --- | --- | --- |
| people beside, the trip exam's guesses | 21.0 per 100 m (17.4 to 25.0) | **at most 5** |
| people beside, December's noisier guesses | 61.6 (39.9 to 88.2) | **at most 10** |
| empty lawn, walls, ramps, steps up to 13 mm | 5.0, 3.6, 9.8, 14.4 | at most 5 each, and none worse than main |
| falling snow | the cart hardly moves | none; reported |

Not reached is reported as not reached. The lane is not made smaller to reach it.

**Why two sets of guesses.** Nobody has measured the lidars or the curb sensors. December's set (3D lidar noise 1 to 4 cm, 0.5 to 2 % lost curb
readings) is what the 75 rested on; its simulator was not kept, so this one was written anew from its report. With the code of that day it gives 54
per 100 m (35 to 78). The exam's set (0.8 to 2 cm) is newer and milder.

## 3. The rest

- `cart_perception/test`: every test passes, none changed or removed.
- The changed programs take at most 10 ms more per cloud on this computer. That says nothing about the Raspberry Pi.
- Each rule changes behind a parameter that gives main's behaviour back.

## How it is judged

- Building seeds: 0 to 999, `BUILD` cases only. At most three tries per rule.
- Verdict: once, after the change is committed. `missed.py --cases all --seeds 5000:5020` and `false_stops.py --seeds 5000:5040`.
- Then two agents who did not write the change attack it with cases of their own, from seed 6000 on. What they find joins the test.

## Does the test itself bite?

A blinded main (no 3D things, a 2 mm lane for the 2D lidar, no curbs, nobody walks in) was put through it on seeds 0 to 3: it misses 142 of the
184 cases that main catches. The rest it still catches for a reason: a slit of the 2D lidar sees a wall or a bin, and ground that sends no light
back still counts as a drop. Main with only `h_min` at 12 cm misses 5 of 5 bricks.
