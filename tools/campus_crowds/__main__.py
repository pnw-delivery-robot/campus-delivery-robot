"""Simulated people on PNW's Hammond campus. SIMULATION ONLY: nobody has counted the real ones.

    python tools/campus_crowds check  --campus DIR --out DIR [--seeds 101-160] [--people 2]
    python tools/campus_crowds day    --campus DIR --out DIR [--date 2027-01-20] [--what-if "snow warning"] [--days 6]

--campus is the Campus folder tools/unity_look/build_all.py writes (campus_life.json, campus_manifest.json).
`check` holds the crowd against the pass lines; `day` writes people per walk and quarter hour for one date (counts.csv, by the
route graph's own edge ids) and a short summary. Needs: pip install eclipse-sumo==1.29.0 libsumo==1.29.0 networkx numpy pyyaml.
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import yaml  # noqa: E402

from campus_crowds import check, export, walk, walks  # noqa: E402
from campus_crowds.day import PARAMS, day_type  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["check", "day"])
    ap.add_argument("--campus", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seeds", default="101-160")
    ap.add_argument("--people", type=float, default=1.0, help="check: this many times as many people (a stress test)")
    ap.add_argument("--date", default=None)
    ap.add_argument("--what-if", default="normal")
    ap.add_argument("--days", type=int, default=6, help="day: random versions of the date, to show the spread")
    ap.add_argument("--workers", type=int, default=3)
    a = ap.parse_args()
    p = yaml.safe_load(PARAMS.read_text())
    w = walks.Walks(a.campus / "campus_life.json", a.campus / "campus_manifest.json", p["walking"]["route_taste"])
    net = w.network(a.out, walk.tool("netconvert"))
    if a.what == "check":
        lo, hi = (int(x) for x in a.seeds.split("-"))
        verdict, _ = check.run(w, net, a.out, range(lo, hi + 1), a.workers, {"people": a.people} if a.people != 1 else None)
        print(json.dumps(verdict, indent=1))
        return
    date = datetime.date.fromisoformat(a.date) if a.date else datetime.date.today()
    if a.what_if not in p["what_ifs"]:
        sys.exit(f"--what-if must be one of: {', '.join(p['what_ifs'])}")
    print(json.dumps(export.day(w, net, a.out, date, day_type(date, p), a.what_if, p["what_ifs"][a.what_if], a.days, a.workers), indent=1))


if __name__ == "__main__":
    main()
