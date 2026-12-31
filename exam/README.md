# The trip exam

One repeatable test of the whole trip from the Student Union to Calumet Hall: Nav2, the position program, route_feed and the safety monitor from a checkout
of this repo, together, in real time, in a simulated campus with lips, shoves, GPS gaps and lies, people and parked objects. **Simulation only.**

```bash
bash exam/run.sh                                         # installs ROS 2 and Nav2 the first time, then 100 trips, the forced cases and the report
```

It takes hours: the programs keep real time, a trip that arrives takes 13 to 18 minutes, and a computer drives as many side by side as it has cores for (`--jobs`). A
run that was broken off goes on where it stopped. The result is `~/exam-runs/main/result.md`.

| You want to | Do this |
|---|---|
| know the rules | read `PASS_LINE.md` |
| know what was guessed | read `guesses.yaml` |
| test a fix | `EXAM_PROGRAM=pairs.py bash exam/version3/run.sh --before ../main --after ../my-fix --seeds 0-19 --out ~/exam-runs/my-fix`: the same trips with both, development seeds |
| confirm a fix | the same on seeds nobody used, from 8600 on. Not by whoever wrote it |
| see whether a cause is the cause | `--without lies` (or `lips`, `gaps`, `shoves`, `things`, `people`): the same trips without it |
| add a case | write it as `cases/FORMAT.md` says, then `--cases FILE` |
| put measured numbers in | `--survey FILE`, also in `cases/FORMAT.md` |
| judge one stretch of the route | `python exam/report.py FOLDER --stretch 60 290` |
| look into one trip | its folder: `result.json` (what happened, in order), `track.jsonl` (5 lines a second), `programs.log` |
| check that nobody changed the exam | `python exam/freeze.py` |

## What is in here

- `trip.py` draws a trip from a seed; `trips.py` the trips of a run
- `campus.py`, `people.py`, `gps.py`, `sensors.py`, `body.py`: the simulated world. `rays.py` and `rays.c` cast its rays
- `cart_node.py` speaks ROS for the simulated cart; `stack.py` and `stack.launch.py` build and start the programs under test
- `drive.py` drives one trip; `referee.py` watches it and never tells the programs anything
- `causes.py`, `report.py`: why trips were lost, and the count. `causes_after.py FOLDER`: a second ranking, by rules corrected after the first run
- `quick.sh`, `quick.py`: only the stretches where an earlier run lost its trips. A hint for whoever tries a fix, never the verdict
- `campus.npz` is a piece of the campus model on main (`make_campus.py`), `saved_map.npz` one simulated mapping drive (`make_map.py`)

## Changing the exam

A run belongs to one version. To change a rule, a guess or the world, raise `VERSION` in `freeze.py`, say in `PASS_LINE.md` what changed, take new exam
seeds and freeze again. Do not change it to make a fix look good, and do not compare results across versions.

**Version 3 is in [`version3/`](version3/PASS_LINE.md)** and mends one fault: version 2 drew a lifted slab otherwise than the wheels felt it. It holds only the files that differ and takes the rest from here,
so version 2 stays as it was frozen. New runs use it: `bash exam/version3/run.sh`, with everything that `exam/run.sh` takes. `EXAM_PROGRAM=pairs.py bash exam/version3/run.sh` drives the same trips with two
checkouts and compares them pair by pair.

**Version 4 is in [`version4/`](version4/PASS_LINE.md)** and differs from version 3 in one thing: each curb sensor looks where `params/cart.yaml` turns it. Take it for a cart whose curb sensors are turned: `bash exam/version4/run.sh`.

`python -m pytest exam/tests` checks the world, the referee and the count. The tests need the environment (`setup.sh`) but start no ROS programs. GitHub runs them on every change to
`exam/`, `params/` or the cart's packages, and drives no trip.

## Two runs of one trip are not the same run

The programs run on real clocks, so the same trip can end in two ways. That is why a fix is judged on many paired trips and never on one.
