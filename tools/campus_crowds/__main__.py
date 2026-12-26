"""Simulated people on PNW's Hammond campus. SIMULATION ONLY: nobody has counted the real ones.

    python tools/campus_crowds check  --campus DIR --out DIR [--seeds 101-160] [--people 2]
    python tools/campus_crowds day    --campus DIR --out DIR [--date 2027-01-20] [--what-if "snow warning"] [--days 6]
    python tools/campus_crowds week   --campus DIR --out DIR [--date 2027-01-20] [--change 2027-01-20="snow warning"]

--campus is the Campus folder tools/unity_look/build_all.py writes (campus_life.json, campus_manifest.json).
`check` holds the crowd against the pass lines; `day` writes people per walk and quarter hour for one date (counts.csv, by the
route graph's own edge ids) and a short summary; `week` does that for every day of the
date's week and writes one table (week.md). Needs: pip install eclipse-sumo==1.29.0.1 libsumo==1.29.0.1
sumo-data==1.29.0.1 networkx numpy pyyaml.
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import yaml  # noqa: E402 - found through the path above

from campus_crowds import check, export, walk, walks  # noqa: E402 - found through the path above
from campus_crowds.day import PARAMS, day_type  # noqa: E402 - found through the path above


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["check", "day", "week"])
    ap.add_argument("--campus", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seeds", default="101-160")
    ap.add_argument("--people", type=float, default=1.0, help="check: this many times as many people, the cart's trips only (a stress test)")
    ap.add_argument("--date", default=None)
    ap.add_argument("--what-if", default="normal")
    ap.add_argument("--change", action="append", default=[], metavar="DATE=WHAT_IF", help="week: a day that is not a normal one; repeatable")
    ap.add_argument("--days", type=int, default=6, help="day: random versions of the date, to show the spread")
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    p = yaml.safe_load(PARAMS.read_text())
    w = walks.Walks(a.campus / "campus_life.json", a.campus / "campus_manifest.json", p["walking"]["route_taste"])
    net = w.network(a.out, walk.tool("netconvert"))
    if a.what == "check":
        lo, hi = (int(x) for x in a.seeds.split("-"))
        verdict, _ = check.run(w, net, a.out, range(lo, hi + 1), a.workers, {"people": a.people} if a.people != 1 else None, a.people != 1)
        print(json.dumps(verdict, indent=1))
        return
    date = datetime.date.fromisoformat(a.date) if a.date else datetime.datetime.now(ZoneInfo("America/Chicago")).date()
    changes = dict(c.split("=", 1) for c in a.change)
    if not {a.what_if, *changes.values()} <= set(p["what_ifs"]):
        sys.exit(f"a what-if must be one of: {', '.join(p['what_ifs'])}")
    if a.what == "week":
        monday = date - datetime.timedelta(date.weekday())
        dates = [monday + datetime.timedelta(i) for i in range(7)]
        if stray := set(changes) - {str(d) for d in dates}:
            sys.exit(f"--change names a day outside the week of {monday}: {', '.join(sorted(stray))}")
        print(export.week(w, net, a.out, [(d, day_type(d, p), changes.get(str(d), "normal")) for d in dates], p["what_ifs"], a.days, a.workers))
        return
    print(json.dumps(export.day(w, net, a.out, date, day_type(date, p), a.what_if, p["what_ifs"][a.what_if], a.days, a.workers), indent=1))


if __name__ == "__main__":
    main()
