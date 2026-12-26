#!/usr/bin/env python3
"""The made-up crowd keeps its own rules (no simulator, no campus build; about 10 s): python tests/campus_crowds_check.py"""
import datetime
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from campus_crowds.check import BAND, MIN_COUNT, SLOWER, SPEED, STUCK_TRIPS, judge  # noqa: E402 - found through the path above
from campus_crowds.day import LOTS, PARAMS, clock, day_type, make_day  # noqa: E402 - found through the path above

p = yaml.safe_load(PARAMS.read_text())
failed = []


def ok(what, good):
    if not good:
        failed.append(what)
    print(("ok    " if good else "FAIL  ") + what)


def walks(kind, seed=1, **w):
    return make_day(kind, seed, what_if=w or None, middle=True)[0]


for date, kind in {"2026-12-26": "closed", "2027-01-05": "break", "2027-01-11": "MW", "2027-01-12": "TT", "2027-01-15": "F",
                   "2027-01-18": "closed", "2027-03-16": "break", "2027-05-04": "finals", "2027-02-06": "Sa"}.items():
    ok(f"{date} is {kind}", day_type(datetime.date.fromisoformat(date), p) == kind)
a, b = walks("MW"), walks("MW")
ok("the same seed gives the same day", a == b)
ok("another seed gives another day", a != walks("MW", 2))
n = {k: len(walks(k)) for k in ("MW", "TT", "F", "Sa", "Su", "break", "closed")}
ok(f"weekdays are busiest, a closed campus is empty {n}", min(n["MW"], n["TT"]) > n["F"] > n["Sa"] and n["break"] < n["F"] and n["closed"] == 0)


def come(**w):
    return sum(t.origin == LOTS for t in walks("MW", **w))


def noon(**w):
    return sum(t.target == p["places"]["union"] and clock("11:00") <= t.depart <= clock("13:30") for t in walks("MW", **w))


ok("snow and online classes bring fewer cars", come(come=0.1) < come(come=0.6) < come())
ok("free lunch fills the Student Union", noon(lunch=1.6) > 1.2 * noon())
ok("nobody walks to where they are", all(t.origin != t.target for t in a))
ok("every guess has a low, a middle and a high in order", all(
    g[0] <= g[1] <= g[2] for g in (x["guess"] for x in [*p["people"].values(), *p["student_day"].values(), p["lunch"], p["walking"]["speed_mean"]]
                                   if isinstance(x, dict) and "guess" in x)))
ok("the pass lines are the ones written before the first run",
   (BAND, MIN_COUNT, SPEED, SLOWER, STUCK_TRIPS) == (0.23, 20, (1.2, 1.5), 1.25, 3 / 60))
trip = {"arrived": True, "seconds": 400, "stops": 0, "longest_stand_s": 0}
fine = {"shape": [(50, 2049)], "busiest_hour": 11, "free_speed": 1.3, "alone_s": 400, "cart": trip}
lost = {**fine, "cart": {**trip, "arrived": False}}
ok("a crowd that fits passes, a cart that never arrives fails", judge([fine] * 20)["3 the cart"]["pass"]
   and judge([fine] * 20)["1 shape of a day"]["pass"] and not judge([fine] * 18 + [lost] * 2)["3 the cart"]["pass"])
sys.exit(1 if failed else 0)
