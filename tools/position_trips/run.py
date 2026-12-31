"""Drives the position program over whole trips or against planted faults, and counts how they end. SIMULATION ONLY; README.md says what for.

    python tools/position_trips/run.py --seeds 0-39                           # the exam's kind of trips
    python tools/position_trips/run.py --attacks                              # 124 planted faults on pieces of 60 m
    python tools/position_trips/run.py --wide 9000-9047                       # every guess drawn over a wide range
As the program starts by default; --off is without cars_out and witnesses, and with a person called after 30 s, as before 31 December 2026. --repo tests another checkout."""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
from collections import Counter
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import cases
import drive
import numpy as np

HERE = Path(__file__).resolve().parents[2]


def several(text: str) -> range:
    """7-9 is 7, 8 and 9; 7 is 7"""
    ends = [int(n) for n in text.split("-")]
    return range(ends[0], ends[-1] + 1)


def _shifted(repo: Path, told: dict, seed: int):
    from cart_navigation.car_parks import CarParks
    outlines = json.loads((repo / "cart_navigation" / "config" / "car_parks.json").read_text(encoding="utf-8"))["outlines"]
    kept = np.random.default_rng([seed, 778]).random(len(outlines)) >= told["outlines_missing"]
    return CarParks([np.array(o) + told["outlines_shift"] for o, k in zip(outlines, kept) if k] or outlines[:1])


def one(job: tuple) -> dict:
    kind, what, args = job
    switches = drive.Switches(False, False, 30.0) if args.off else drive.Switches()
    told: dict = {}
    if kind == "seed":
        name, trip = f"seed {what}", cases.drawn(what)
        d = drive.Drive(trip, args.repo, args.exam, switches)
    elif kind == "wide":
        trip, told = cases.wide(what)
        name, d = f"wide {what}", drive.Drive(trip, args.repo, args.exam, switches, car_parks=_shifted(args.repo, told, what) if switches.cars_out else None)
        right = d.gps.fix

        def beside(*q):
            fix = right(*q)
            return None if fix is None else (fix[0] + told["gps_shift"], fix[1])
        d.gps.fix = beside
    else:
        number, (name, a, b, gps, faults) = what
        d = drive.Drive(cases.attacked(number, a, b, gps), args.repo, args.exam, switches, faults)
    r = d.run()
    return {"name": name, **vars(r), "drawn": told}


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--seeds", type=several)
    a.add_argument("--wide", type=several)
    a.add_argument("--attacks", action="store_true")
    a.add_argument("--only", default="", help="attacks whose name holds this")
    a.add_argument("--off", action="store_true", help="cars_out and witnesses off, unsure_for:=30")
    a.add_argument("--repo", type=Path, default=HERE)
    a.add_argument("--exam", type=Path, default=HERE / "exam", help="the trip exam's folder")
    a.add_argument("--jobs", type=int, default=os.cpu_count())
    a.add_argument("--out", type=Path, help="a .jsonl with every event of every trip")
    args = a.parse_args()
    drive.use(args.exam, args.repo)
    jobs = [("seed", s, args) for s in args.seeds or ()] + [("wide", s, args) for s in args.wide or ()]
    if args.attacks:
        jobs += [("attack", (i, q), args) for i, q in enumerate(cases.attacks()) if args.only in q[0]]
    results = []
    with mp.get_context("fork").Pool(args.jobs, maxtasksperchild=4) as pool:
        for r in pool.imap_unordered(one, jobs):
            results.append(r)
            print(f"{r['name']}: {r['end']} at {r['metres']} m after {r['seconds']} s, at worst {r['worst_off']} m off", flush=True)
    if args.out:
        args.out.write_text("".join(json.dumps(r) + "\n" for r in results), encoding="utf-8")
    print("\nSIMULATION ONLY. " + ", ".join(f"{n} {end}" for end, n in Counter(r["end"] for r in results).most_common()))


if __name__ == "__main__":
    main()
