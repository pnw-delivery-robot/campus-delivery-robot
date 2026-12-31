"""Can somebody drive the cart onto something? By gamepad, by keyboard or by itself; forward, in curves, on the spot and backwards. SIMULATION ONLY.

    python tests/drive_onto/drive_onto.py [--code COPY_OF_THE_REPO] --seeds 0:12 [--ways "head-on;in a curve"] [--things "person;thin pole"] [--out FILE.jsonl]
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import os
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cart                                            # noqa: E402 - the folder of this script has to come first
import numpy as np                                     # noqa: E402 - after the path
import scenes                                          # noqa: E402 - the same

from rig import read_params                            # noqa: E402 - cart puts its folder on the path

ROOT = HERE.parents[1]


def one(job: tuple) -> dict:
    code, params, way, group, seed, extra = job
    p = read_params(Path(params))
    sys.path.insert(0, str(Path(code) / "cart_perception"))
    d = p["drivetrain"]
    speeds = {"full_speed": d["max_speed"], "walk_speed": round(d["max_speed"] / 1.5, 2), "inch_speed": d["inch_speed"]}
    j = scenes.make(way, group, seed, speeds, d["service_speed"], p)
    row = {"way": way, "thing": group, "seed": seed, "who": j.who}
    if not j.seconds:
        return row | {"void": True}
    rig = cart.Pushed(Path(code), p, j.scene, j.noise, j.motion, seed, j.who, extra)
    rig.lost = j.lost
    r = rig.go(j.driver, j.seconds)
    finite = lambda q: round(q, 3) if math.isfinite(q) else 9.0  # noqa: E731 - one short line
    return row | {"hit": r.hit, "speed": round(r.speed, 2), "air": finite(r.air), "end": finite(r.end_air), "t": r.t, "metres": round(r.metres, 2), "swung": round(r.swung, 2),
                  "away": round(r.away, 2), "near": round(r.slowest_near, 2), "words": {k: round(v, 2) for k, v in r.words.items()}, "way_driven": r.way}


def table(rows: list[dict]) -> None:
    void, rows = [r for r in rows if r.get("void")], [r for r in rows if not r.get("void")]
    stood = sum(r["metres"] < .05 and r["swung"] < .05 for r in rows)
    print(f"{len(rows)} drives; {len(void)} left out, no free place to start; in {stood} the cart never moved at all, "
          f"{sum(r['metres'] < .05 and r['swung'] < .05 and any(k.startswith('no-data') for k in r['words']) for r in rows)} of them because a sensor said nothing\n")
    print(f"{'way':32s}{'thing':26s}{'drives':>7s}{'hit':>6s}{'speed then':>12s}{'came within 1 cm':>18s}{'air left, middle / least':>27s}")
    for way in dict.fromkeys(r["way"] for r in rows if r["way"] not in scenes.LEAVES):
        for thing in dict.fromkeys(r["thing"] for r in rows if r["way"] == way):
            some = [r for r in rows if r["way"] == way and r["thing"] == thing]
            hits, rest = [r for r in some if r["hit"]], [r["air"] for r in some if not r["hit"] and r["air"] < 5]
            speed = f"{np.median([r['speed'] for r in hits]):.2f}" if hits else "-"
            left = f"{np.median(rest):.2f} / {min(rest):.2f}" if rest else "-"
            print(f"{way:32s}{thing:26s}{len(some):7d}{len(hits):6d}{speed:>12s}{sum(q <= .01 for q in rest):18d}{left:>27s}")
    print()
    for way in (w for w in scenes.LEAVES if any(r["way"] == w for r in rows)):
        some = [r for r in rows if r["way"] == way]
        good = [r["swung"] > 3.1 if way.startswith("turns") else r["away"] > (3.0 if way.startswith("along") else 1.2) for r in some]
        print(f"free to drive - {way}: {sum(good)} of {len(some)} did, {sum(bool(r['hit']) for r in some)} hit something, middle {np.median([r['t'] for r in some]):.0f} s")
    print("\nby driver (forward, curves, on the spot; things that stand and that the lidars can see):")
    seen = [r for r in rows if r["way"] in scenes.STANDS and "back" not in r["way"] and r["way"] != "tries everything" and r["thing"] not in ("glass", "very low, 5 to 8 cm")]
    for who, n in Counter(r["who"] for r in seen).items():
        print(f"  {who:22s}{n:5d} drives {sum(bool(r['hit']) for r in seen if r['who'] == who):4d} hit")


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--code", type=Path, default=ROOT)
    a.add_argument("--seeds", default="0:6", help="from:to")
    a.add_argument("--ways", default="")
    a.add_argument("--things", default="")
    a.add_argument("--params", type=Path, default=ROOT / "params" / "cart.yaml")
    a.add_argument("--extra", default="{}", help='parameters as JSON, {"safety_monitor": {"margin": 0.1}}')
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--out", type=Path)
    o = a.parse_args()
    ways = [w for w in scenes.WAYS if w in [q.strip() for q in o.ways.split(";")]] or list(scenes.WAYS)
    things = [t for t in scenes.GROUPS if t in [q.strip() for q in o.things.split(";")]] or list(scenes.GROUPS)
    low, high = map(int, o.seeds.split(":"))
    jobs = [(str(o.code.resolve()), str(o.params.resolve()), way, thing, seed, json.loads(o.extra))
            for way in ways for thing in (things if way in scenes.STANDS else ("person",) if way in scenes.WALKS else ("",)) for seed in range(low, high)]
    rows = []
    with mp.Pool(o.jobs, maxtasksperchild=6) as pool, open(o.out or os.devnull, "w", encoding="utf-8") as out:
        for r in pool.imap(one, jobs, chunksize=1):    # written one by one: a long run that breaks off is not lost
            rows.append(r)
            print(json.dumps(r), file=out, flush=True)
    table(rows)


if __name__ == "__main__":
    main()
