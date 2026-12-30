"""The quick loop for whoever tries a fix: drives only the stretch where a trip of an earlier run was lost, in about two minutes in place of fifteen.
SIMULATION ONLY, and never the verdict: that is the whole exam, on seeds nobody used.

    bash exam/quick.sh RUN --out DIR                                # every lost trip of that run, on the code of this checkout
    bash exam/quick.sh RUN --out DIR --repo ../fix --trips 7100 7113   # these trips, on another checkout
    bash exam/quick.sh RUN --out DIR --arrived                      # pieces of the trips that arrived: does a fix break them?

RUN is a folder with a `trip-SEED/` for each trip, holding given.json, result.json and track.jsonl (or track.jsonl.gz). A piece starts 20 m before the cart
got stuck or lost, or 25 m before the GPS lie or gap that set it off, and ends 15 m after. The people have walked on for as long as the whole trip took to get there,
and the cart stands where it stood. What a piece cannot have: the position program starts fresh and sure, and Nav2 has not seen the way so far.
"""
from __future__ import annotations

import argparse
import gzip
import json
from pathlib import Path

import numpy as np
import report
import run_exam
import trip as t
from campus import Campus
from causes import T, unsure_since
from people import LOOP

BEFORE, AFTER, LEAD = 20.0, 15.0, 25.0                 # m: before the place, beyond it, and before the GPS trouble that set it off, because position.py
                                                       # compares the GPS with the last 30 s of driving
AT_ONCE = 60.0                                         # s: a gap or lie that began this long before the end can have to do with it
S, X, Y, HEADING = 1, 2, 3, 4                          # columns of track.jsonl


def whole(folder: Path) -> dict:
    """An earlier drive of a whole trip"""
    packed = folder / "track.jsonl.gz"
    track = [json.loads(q) for q in gzip.decompress(packed.read_bytes()).decode().splitlines()] if packed.exists() else report.lines(folder / "track.jsonl")
    return {"trip": json.loads((folder / "given.json").read_text(encoding="utf-8")), "result": json.loads((folder / "result.json").read_text(encoding="utf-8")),
            "track": track}


def bounds(d: dict) -> tuple[float, float]:
    """Metres along the route between which the piece is driven"""
    r, plan = d["result"], d["trip"]
    if r["end"]["kind"] == "pass":                     # somewhere on the way, the same place every time
        middle = float(np.random.default_rng(plan["seed"]).uniform(plan["from_m"] + BEFORE, plan["to_m"] - AFTER))
        return middle - BEFORE, middle + AFTER
    began = min(unsure_since(r["events"], r["t"]), r["t"])
    at = next((q[S] for q in d["track"] if q[T] >= began), r["s"])
    off = [e[1] for e in r["events"] if e[2] == "gps" and e[3]["says"] in ("lie", "gap") and began - AT_ONCE < e[0] <= began]
    return max(plan["from_m"], min([at - BEFORE] + [m - LEAD for m in off])), min(plan["to_m"], r["s"] + AFTER)


def piece(d: dict) -> dict:
    """The trip from a little before the place on, as it stood then"""
    start, end = bounds(d)
    plan, line = d["trip"], Campus(d["trip"]).line
    now = next((q for q in d["track"] if q[S] >= start), d["track"][0])
    x, y, h = line.at(start)
    ground = line.length + LOOP
    walkers = [{**q, "s": round((q["s"] + q["way"] * q["speed"] * now[T] + LOOP / 2) % ground - LOOP / 2, 2)} for q in plan["people"]["walkers"]]
    turned = (np.degrees(now[HEADING] - h) + 180) % 360 - 180
    there = {} if start <= plan["from_m"] else {"start": {"x_m": round(now[X] - x, 2), "y_m": round(now[Y] - y, 2), "turned_deg": round(float(turned), 1)}}
    return t.changed(t.piece(plan, start, end), {**there, "people": {"walkers": walkers}})


def short(end: dict | None) -> str:
    return "no verdict" if not end else end["what"] + (f", {end['why']}" if end.get("why") else "")


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("run", type=Path)
    a.add_argument("--out", type=Path, required=True)
    a.add_argument("--repo", type=Path, default=run_exam.HERE.parent, help="the checkout to test")
    a.add_argument("--trips", type=int, nargs="*", help="seeds; all of the run if not given")
    a.add_argument("--arrived", action="store_true", help="the trips that arrived in place of the lost ones")
    a.add_argument("--jobs", type=int, default=3)
    args = a.parse_args()
    found = {f.parent.name: whole(f.parent) for f in sorted(args.run.glob("trip-*/result.json")) if not f.parent.name.endswith(".again")}
    wanted = {n: d for n, d in found.items() if (not args.trips or d["trip"]["seed"] in args.trips) and d["result"]["end"] and not d["result"]["harness_fault"]
              and (args.trips or (d["result"]["end"]["kind"] == "pass") == args.arrived)}
    pieces = {name: piece(d) for name, d in wanted.items()}
    run_exam.run(pieces, args.repo.resolve(), args.out, args.jobs)
    good = {d["name"].removesuffix(".again"): d for d in report.verdicts(report.load(args.out, list(pieces)))[0]}
    rows, same = [], 0
    for name, d in wanted.items():
        end = good[name]["result"]["end"] if name in good else None
        alike = bool(end) and (end["kind"] == "pass") == (d["result"]["end"]["kind"] == "pass")
        same += alike
        rows.append(f"| {name} | {pieces[name]['from_m']:.0f} to {pieces[name]['to_m']:.0f} m | {short(d['result']['end'])} | {short(end)} | {'yes' if alike else 'NO'} |")
    text = ["Simulation only. Pieces of trips: a hint, not the exam's verdict.", "", "| Trip | Piece | The whole trip then | The piece now | Same |", "|---|---|---|---|---|", *rows,
            "", f"{same} of {len(rows)} pieces ended as the whole trip did (arrived or not)."]
    (args.out / "quick.md").write_text("\n".join(text) + "\n", encoding="utf-8")
    print("\n".join(text))


if __name__ == "__main__":
    main()
