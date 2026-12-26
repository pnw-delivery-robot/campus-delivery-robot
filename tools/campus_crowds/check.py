"""The pass lines of docs/ideas/2026-12-26-sumo-class-change.md, held against many random days. Never loosen one here."""
from __future__ import annotations

import datetime
import json
import math
import shutil
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from campus_crowds import cart, walk
from campus_crowds.day import PARAMS, clock, make_day

# Transportation Research Record 1405 (1993), paper 7: V4 = 10 ^ (0.74408 log10(I5) + 2.047302), error band 23 %
SLOPE, INTERCEPT, BAND, MIN_COUNT = 0.74408, 2.047302, 0.23, 20
PEAK_HOURS = (10, 11, 12)               # the busiest hour starts at 10:00, 11:00 or 12:00
SPEED = (1.2, 1.5)
STUCK_TRIPS, SLOWER = 3 / 60, 1.25


def simulate(walks, net, out: Path, kind, seed, what_if=None, middle=False, params=PARAMS):
    out.mkdir(parents=True, exist_ok=True)
    trips, drawn = make_day(kind, seed, params, what_if, middle)
    routes, lost = walk.assign(trips, walks, seed)
    walk.write_people(routes, out / "people.xml")
    walk.run_sumo(net, out / "people.xml", out, seed=seed + 1)
    entries, walked = walk.read_back(out, walks, routes)
    return routes, entries, walked, drawn, lost


def busiest_start(kind, routes, params=PARAMS):
    """The class start with most people setting out in the 15 minutes before it."""
    import yaml
    go = np.array([r[0] for r in routes])
    starts = [clock(b["start"]) for b in yaml.safe_load(Path(params).read_text())["timetable"][kind]]
    return max(starts, key=lambda s: ((go >= s - 900) & (go < s)).sum())


def trips(walks, net, out: Path, routes, start, seed):
    """The cart's trip in that class change, alone and among the people."""
    ids = cart.route(walks)
    leave = start - float(np.random.default_rng([seed, 2]).uniform(0, 600))
    walk.write_people(routes, out / "people.xml", leave - 1500, leave + 2400)
    (out / "nobody.xml").write_text("<routes/>")
    alone = cart.drive(net, out / "nobody.xml", ids, leave)[0]
    if not alone["arrived"]:
        raise RuntimeError(f"day {seed}: the cart did not arrive on an empty campus")
    return leave, alone["seconds"], cart.drive(net, out / "people.xml", ids, leave, seed=seed + 1)[0]


def one_day(job):
    walks, net, out, seed, what_if = job
    kind = "MW" if seed % 2 else "TT"
    out = Path(out) / f"day{seed}"
    routes, entries, walked, drawn, _ = simulate(walks, net, out, kind, seed, what_if)
    start = busiest_start(kind, routes)
    n = len(walks.edges)
    at = lambda a, b: np.bincount(entries[(entries[:, 1] >= a) & (entries[:, 1] < b), 0].astype(int), minlength=n)  # noqa: E731
    five, four = at(start - 600, start - 300), at(start - 7200, start + 7200)
    shape = [(int(five[i]), int(four[i])) for i in range(n) if five[i] >= MIN_COUNT]
    hours = np.bincount((entries[:, 1] // 3600).astype(int), minlength=24)
    v = walked[:, 1] / walked[:, 2]
    free = v[v > 0.95 * walked[:, 3]]
    leave, alone, trip = trips(walks, net, out, routes, start, seed)
    shutil.rmtree(out)
    return {"seed": seed, "kind": kind, "class_start": start, "walks": len(routes), "drawn": drawn, "shape": shape,
            "busiest_hour": int(hours.argmax()), "free_speed": float(free.mean()), "all_speed": float(v.mean()),
            "finished": len(walked) / len(routes), "leave": leave, "alone_s": alone, "cart": trip}


def one_trip(job):
    """Only the cart's half hour of a day: enough for the stress test, and many times faster."""
    walks, net, out, seed, what_if = job
    kind = "MW" if seed % 2 else "TT"
    out = Path(out) / f"day{seed}"
    out.mkdir(parents=True, exist_ok=True)
    routes, _ = walk.assign(make_day(kind, seed, what_if=what_if)[0], walks, seed)
    leave, alone, trip = trips(walks, net, out, routes, busiest_start(kind, routes), seed)
    shutil.rmtree(out)
    return {"seed": seed, "kind": kind, "walks": len(routes), "leave": leave, "alone_s": alone, "cart": trip}


def judge(days):
    pairs = [p for d in days for p in d["shape"]]
    ratio = [four / 10 ** (SLOPE * math.log10(five) + INTERCEPT) for five, four in pairs]
    inside = float(np.mean([abs(r - 1) <= BAND for r in ratio])) if ratio else 0.0
    peak = all(d["busiest_hour"] in PEAK_HOURS for d in days)
    speed = float(np.mean([d["free_speed"] for d in days]))
    return {"days": len(days),
            "1 shape of a day": {"walks compared": len(ratio), "inside the band": round(inside, 3),
                                 "middle ratio to the formula": round(float(np.median(ratio)), 2) if ratio else None,
                                 "busiest hours": sorted({d["busiest_hour"] for d in days}),
                                 "days with the peak in 10 to 12": sum(d["busiest_hour"] in PEAK_HOURS for d in days),
                                 "pass": inside >= 0.5 and peak},
            "2 walking speed": {"free m/s": round(speed, 3), "pass": SPEED[0] <= speed <= SPEED[1]},
            "3 the cart": judge_cart(days)}


def judge_cart(days):
    stuck = [d for d in days if d["cart"]["longest_stand_s"] >= cart.STUCK or not d["cart"]["arrived"]]
    slower = float(np.median([d["cart"]["seconds"] / d["alone_s"] for d in days]))
    return {"stuck trips": len(stuck), "of": len(days), "middle trip slower by": round(slower - 1, 3),
            "worst trip slower by": round(max(d["cart"]["seconds"] / d["alone_s"] for d in days) - 1, 3),
            "longest stand s": max(d["cart"]["longest_stand_s"] for d in days),
            "middle number of stops": float(np.median([d["cart"]["stops"] for d in days])),
            "pass": len(stuck) <= STUCK_TRIPS * len(days) and slower <= SLOWER}


def run(walks, net, out: Path, seeds, workers=3, what_if=None, trips_only=False):
    with ProcessPoolExecutor(workers) as pool:
        days = list(pool.map(one_trip if trips_only else one_day, [(walks, net, str(out), s, what_if) for s in seeds]))
    verdict = {"days": len(days), "3 the cart": judge_cart(days)} if trips_only else judge(days)
    verdict["when"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    (out / "check.json").write_text(json.dumps({"verdict": verdict, "days": days}, indent=1) + "\n")
    return verdict, days
