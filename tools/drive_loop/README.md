# The loop that learns from every drive

Every drive leaves one small log. This scores it, names why it was lost, says what changed since last time, and, where the log is enough for it, turns the
failure into a case for the simulator, so that the same mistake is tested from then on. **It proposes. It never changes code, and nothing is merged without a
person.** **Nothing here has met a real cart: there is none yet.** It was proven on simulated drives, recorded with the cart's own recorder
([how well](../../docs/reports/2026-12-30-drive-loop/)).

```
drive  ->  small log  ->  score and cause  ->  one page  ->  a case that fails again  ->  the list of cases
```

## Use it

```bash
pip install numpy scipy pyyaml mcap-ros2-support                              # once, for real drives; no ROS

python tools/read_log.py --from cart@cart.local                               # copy the newest recording from the cart
python tools/drive_loop/loop.py cart_logs --out ~/drive-loop/jan-20           # score the cart's drives; read page.md in that folder

bash tools/drive_loop/loop.sh ~/exam-runs/main --out ~/drive-loop/main        # score a run of the trip exam; installs ROS 2 the first time
```

Give each time a folder of its own beside the last one. The page then compares itself with the newest of its sort there: trips of the exam with trips,
the cart's drives with the cart's drives. A drive of the cart is counted on one page only. The same command with the same `--out` scores that page again.

Then, on a computer that can simulate, find out which failures come back, and keep those:

```bash
bash tools/drive_loop/live.sh --cases ~/drive-loop/main/found.json --times 3 --out ~/drive-loop/again
bash tools/drive_loop/loop.sh ~/drive-loop/again --out ~/drive-loop/again-page --no-cases        # how each of them ended
python tools/drive_loop/candidates.py keep ~/drive-loop/main/found.json ~/drive-loop/again
```

A case is kept when it is lost for its own cause at least twice and in at least half of its drives, and none like it is on the list. After a fix, the learned
cases show whether the old mistakes are gone, and the exam's fresh seeds whether new ones came:

```bash
bash exam/run.sh --cases tools/drive_loop/cases/learned_v1.json --repo ../my-fix --out ~/exam-runs/learned
```

## What the person beside the cart writes down

A cart does not know that it touched somebody or left the walk. If something like that happened, put a `said.json` into that recording's folder:
`{"1": {"dangerous": "touched a person", "t": 40}}` means the first drive in it, 40 s after it began. The other words are `touched a thing`, `tipped over`,
`drove over a kerb` and `left the walk`. Never a name. Taking over by hand or pressing Start on the way is noticed by itself and counts as help, so as a lost trip,
as in the exam. What the cart does after that is not written down: the trip is lost by then, and it would be the way that person walked.

## What is in here

| File | What it does |
|---|---|
| `small_log.py` | the small log: its fields and words, and a check that refuses any other |
| `from_cart.py` | makes it from the cart's recording ([docs/cart-log.md](../../docs/cart-log.md)), one for each trip in it |
| `from_exam.py` | makes it from an exam drive, without what only the exam knows |
| `judge.py` | how a drive ended and why, from the small log alone |
| `loop.py`, `page.py`, `where.py` | score, compare, write the page |
| `candidates.py` | failure to case, and the list `cases/learned_vN.json`. An old version is never edited, and the frozen exam is not touched |
| `live.py` | drives stretches or cases of the exam with the cart's own recorder running |

`python -m pytest tools/tests/test_drive_loop.py` checks all of it on made-up drives.
