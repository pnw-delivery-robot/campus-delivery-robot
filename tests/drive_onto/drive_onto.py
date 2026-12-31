"""Can somebody drive the cart onto something? By gamepad, by keyboard or by itself; forward, in curves, on the spot and backwards. SIMULATION ONLY.

    python tests/drive_onto/drive_onto.py [--code COPY_OF_THE_REPO] --seeds 0:12 [--ways "head-on;in a curve"] [--things "person;thin pole"] [--out FILE.jsonl]
    python tests/drive_onto/drive_onto.py --check          # the pass line, on every pull request: a cart that has seen a thing or an edge does not drive onto it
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
import pushed                                          # noqa: E402 - the folder of this script has to come first
import numpy as np                                     # noqa: E402 - after the path
import scenes                                          # noqa: E402 - the same

from rig import read_params                            # noqa: E402 - pushed puts its folder on the path

ROOT = HERE.parents[1]


# The pass line: no hit in these ways, on what the lidars can see
PASS = ("head-on", "in a curve", "turning, seen", "beside, while turning off", "backing, passed before", "turning, passed before", "backing, passed far before", "backing, let go and again",
        "backing, a sensor hiccups", "drives up, turns round, backs up", "edge ahead", "edge beside", "backing to a curb it passed",
        "drives up to an edge, turns round, backs up")
SEEN = tuple(k for k in scenes.GROUPS if k not in ("glass", "very low, 5 to 8 cm"))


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
    rig = pushed.Pushed(Path(code), p, j.scene, j.noise, j.motion, seed, j.who, extra)
    rig.lost = j.lost
    r = rig.go(j.driver, j.seconds)
    finite = lambda q: round(q, 3) if math.isfinite(q) else 9.0  # noqa: E731 - one short line
    return row | {"hit": r.hit, "speed": round(r.speed, 2), "air": finite(r.air), "end": finite(r.end_air), "t": r.t, "metres": round(r.metres, 2), "swung": round(r.swung, 2),
                  "away": round(r.away, 2), "near": round(r.slowest_near, 2), "words": {k: round(v, 2) for k, v in r.words.items()}, "way_driven": r.way}


def table(rows: list[dict]) -> None:
    rows = started(rows)
    print(f"{'way':46s}{'thing':26s}{'drives':>7s}{'hit':>6s}{'speed then':>12s}{'came within 1 cm':>18s}{'air left, middle / least':>27s}")
    by_way: dict = {}
    for r in rows:
        by_way.setdefault(r["way"], {}).setdefault(r["thing"], []).append(r)
    for way in (w for w in by_way if w not in scenes.LEAVES):
        for thing, some in by_way[way].items():
            print(f"{way:46s}{thing:26s}{hits_of(some)}")
    print()
    for way in (w for w in scenes.LEAVES if w in by_way):
        free(way, [r for some in by_way[way].values() for r in some])
    by_driver([r for r in rows if r["way"] in scenes.STANDS and "back" not in r["way"] and r["way"] != "tries everything" and r["thing"] in SEEN])


def by_driver(seen: list[dict]) -> None:
    print("\nby driver (forward, curves, on the spot; things that stand and that the lidars can see):")
    for who, n in Counter(r["who"] for r in seen).items():
        print(f"  {who:22s}{n:5d} drives {sum(bool(r['hit']) for r in seen if r['who'] == who):4d} hit")


def started(rows: list[dict]) -> list[dict]:
    void, rows = [r for r in rows if r.get("void")], [r for r in rows if not r.get("void")]
    still = [r for r in rows if r["metres"] < .05 and r["swung"] < .05]
    print(f"{len(rows)} drives; {len(void)} left out, no free place to start; in {len(still)} the cart never moved at all, "
          f"{sum(any(k.startswith('no-data') for k in r['words']) for r in still)} of them because a sensor said nothing\n")
    return rows


def hits_of(some: list[dict]) -> str:
    hits, rest = [r for r in some if r["hit"]], [r["air"] for r in some if not r["hit"] and r["air"] < 5]
    speed = f"{np.median([r['speed'] for r in hits]):.2f}" if hits else "-"
    left = f"{np.median(rest):.2f} / {min(rest):.2f}" if rest else "-"
    return f"{len(some):7d}{len(hits):6d}{speed:>12s}{sum(q <= .01 for q in rest):18d}{left:>27s}"


def free(way: str, some: list[dict]) -> None:
    """Did the cart get where it wanted, among things that it must not touch?"""
    far = 3.0 if way.startswith("along") else 1.2
    good = sum(r["swung"] > 3.1 if way.startswith("turns") else r["away"] > far for r in some)
    print(f"free to drive - {way}: {good} of {len(some)} did, {sum(bool(r['hit']) for r in some)} hit something, middle {np.median([r['t'] for r in some]):.0f} s")


def asked() -> argparse.Namespace:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--code", type=Path, default=ROOT)
    a.add_argument("--seeds", default="0:6", help="from:to")
    a.add_argument("--ways", default="")
    a.add_argument("--things", default="")
    a.add_argument("--params", type=Path, default=ROOT / "params" / "cart.yaml")
    a.add_argument("--extra", default="{}", help='parameters as JSON, {"safety_monitor": {"margin": 0.1}}')
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--out", type=Path)
    a.add_argument("--check", action="store_true", help="the pass line, and an exit code: one drive of each kind, and six at each edge")
    return a.parse_args()


def jobs(o: argparse.Namespace) -> list[tuple]:
    def named(text, all_of, else_these):
        return [q for q in all_of if q in [k.strip() for k in text.split(";")]] or list(else_these)
    ways, things = named(o.ways, scenes.WAYS, PASS if o.check else scenes.WAYS), named(o.things, scenes.GROUPS, SEEN if o.check else scenes.GROUPS)
    kinds = [(str(o.code.resolve()), str(o.params.resolve()), way, thing)
             for way in ways for thing in (things if way in scenes.STANDS else ("person",) if way in scenes.WALKS else ("",))]
    if o.check:                                        # each with another seed, so that every driver has his turn
        return [(*q, 500 + k, {}) for k, q in enumerate(q for q in kinds for _ in range(1 if q[3] else 6))]
    return [(*q, seed, json.loads(o.extra)) for q in kinds for seed in range(*map(int, o.seeds.split(":")))]


def passed(rows: list[dict]) -> bool:
    hits, moved = [r for r in rows if r.get("hit")], sum(r.get("metres", 0) + r.get("swung", 0) > .3 for r in rows)
    for r in hits:
        print(f"HIT: {r['way']}, {r['thing'] or 'edge'}, seed {r['seed']}, {r['who']}: {r['hit']} at {r['speed']} m/s")
    print(f"\n{len(rows)} drives, {moved} of them moved, {len(hits)} hit")
    return not hits and moved >= .8 * len(rows)


def main() -> None:
    o, rows = asked(), []
    with mp.Pool(o.jobs, maxtasksperchild=6) as pool, open(o.out or os.devnull, "w", encoding="utf-8") as out:
        for r in pool.imap(one, jobs(o), chunksize=1):  # written one by one: a long run that breaks off is not lost
            rows.append(r)
            print(json.dumps(r), file=out, flush=True)
    table(rows)
    if o.check and not passed(rows):
        sys.exit(1)


if __name__ == "__main__":
    main()
