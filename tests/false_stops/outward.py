"""What do the curb sensors catch, and what do they stop for, when they look outward and not straight ahead? SIMULATION ONLY.

    python tests/false_stops/outward.py --seeds 0:12 [--turns 0,18] [--groups "kerb down,hole"] [--out FILE.jsonl]
    python tests/false_stops/outward.py --seeds 0:12 --known edges|all                                 # the cases of missed.py: the first turn is `old`, the second `new`

One line for each group and place, and one number for each turn. The whole stop chain drives, lidars included, on the made-up walk of world.py; every turn meets the same place with the same noise.
`over`: a tyre or a caster went over the edge or into the hole. `stands`: the cart stopped and stayed. `on`: it drove on past the place.
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np                                     # noqa: E402 - the folder of this script has to come first
import cases                                           # noqa: E402 - found through the path above
import missed                                          # noqa: E402 - the same
from cases import FAR, FRONT, HALF                     # noqa: E402 - found through the path above
from rig import Rig, read_params                       # noqa: E402 - the same
from route import CART, ROOT, turned                   # noqa: E402 - the same
from walks import motion, noise                        # noqa: E402 - the same
from world import Scene, Thing                         # noqa: E402 - the same

FIRST, PAST = 2.6, 7.6                                 # m from the start to where the first tyre would meet it, and to the end of the drive


def edge(g, degrees: float, height: float, side: int) -> Scene:
    """A kerb over the whole width, met so many degrees off square; the tyre on `side` comes to it first, after FIRST metres"""
    skew = side * math.radians(degrees)
    at = (FIRST + g.uniform(0, .3)) * math.cos(skew) + HALF * abs(math.sin(skew))
    return Scene([], ((-50.0, 0.0), (at, 0.0), (at + .004, height), (FAR, height)), skew=skew, lawn=None)


def along(g, air: float, height: float, side: int) -> Scene:
    """From FIRST metres on a kerb runs beside the cart's way and exactly along it, `air` from the tyre"""
    del g
    low, high = sorted((side * (HALF + air), side * (HALF + air + 3.0)))
    if height < 0:
        return Scene([], pit=(FIRST, FAR, low, high, -height), lawn=None)
    return Scene([Thing(FIRST + 10, (low + high) / 2, 0.0, height, a=10.0, b=1.5)], lawn=None)


def hole(g, size: float, off: float, side: int) -> Scene:
    x, y = FRONT + FIRST + g.uniform(0, .3), side * off
    return Scene([], pit=(x, x + size, y - size / 2, y + size / 2, g.uniform(.10, .5)), lawn=None)


def wall(g, air: float, _, side: int) -> Scene:
    del g
    return Scene([Thing(FIRST + 10, side * (HALF + air + .05), 0.0, 2.5, a=10.0, b=.05)], lawn=None)


def post(g, air: float, r: float, side: int) -> Scene:
    del g
    return Scene([Thing(FRONT + FIRST + 2.5 * k, side * (HALF + air + r), 0.0, 1.0, r=r) for k in range(3)], lawn=None)


GROUPS = {                                             # name: (how it is made, first numbers, second numbers, what counts)
    "kerb down, degrees off square": (edge, (0, 30, 45, 60, 70, 75, 80, 85), (-.10, -.15), "caught"),
    "kerb up, degrees off square": (edge, (0, 45, 70, 80, 85), (.10, .15), "caught"),
    "hole in the casters' track, m": (hole, (.3, .4, .5), (0.0, .1, .2), "caught"),
    "drop along the way, m of air": (along, (.02, .05, .08, .10, .12, .15, .20, .30), (-.04, -.15), "passes"),
    "kerb up along the way, m of air": (along, (.02, .05, .10, .15), (.15,), "passes"),
    "wall along the way, m of air": (wall, (.03, .05, .10, .15, .20, .30), (0.0,), "passes"),
    "posts beside the way, m of air": (post, (.03, .05, .10, .15, .20), (.05,), "passes"),
}


def one(work: tuple) -> dict:
    group, a, b, seed, turns = work
    make = GROUPS[group][0]
    out = {}
    for t in turns:
        p, g = turned(read_params(CART), t), np.random.default_rng([seed, 11])
        n, m = noise("exam", g), motion("exam", g, .55)
        m.wander = .0 if make in (along, wall) else m.wander             # it keeps its distance to what runs beside it
        rig = Rig(ROOT, p, make(g, a, b, 1 if seed % 2 else -1), n, m, seed)
        r = rig.run(PAST, 18.0)
        out[str(t)] = {"over": bool(up_or_down(rig, r, b if make is edge else 0.0)), "stood": r.held > 2, **{k: v for k, v in asdict(r).items() if k in ("metres", "hit_at", "smallest")},
                       "why": [f"{s.why} {s.by} {s.kind}".strip() for s in r.stops]}
    return {"group": group, "a": a, "b": b, "seed": seed, "turns": out}


def up_or_down(rig: Rig, r, height: float) -> bool:
    if height <= 0:
        return r.dropped < -.04
    c, s, f = math.cos(rig.yaw), math.sin(rig.yaw), rig.truth.body[1]
    return any(rig.world.ground(rig.x + f * c - q * s, rig.y + f * s + q * c) > height / 2 for q in (-HALF, HALF))     # the bumper has met the kerb


def known(work: tuple) -> dict:
    """A case of missed.py, the same code with two turns"""
    name, seed, (old, new) = work
    a, b = (missed.one(str(ROOT), turned(read_params(CART), t), name, seed, {}) for t in (old, new))
    return {"case": name, "seed": seed, "old": a, "new": b}


def cell(some: list[dict], counts: str) -> str:
    over = sum(x["over"] for x in some)
    if counts == "caught":
        return f"{over} of {len(some)}"
    saw = sum(any("curb sensor" in w and "lost" not in w for w in x["why"]) for x in some)
    return f"{sum(x['metres'] < PAST - .1 for x in some)} / {saw} / {over} of {len(some)}"


def table(rows: list[dict], turns: list[float]) -> None:
    for group, (_, firsts, seconds, counts) in GROUPS.items():
        some = [r for r in rows if r["group"] == group]
        if not some:
            continue
        print(f"\n{group}: " + ("went over it or into it" if counts == "caught" else "did not get past / a curb sensor saw a drop, not only lost an answer / a wheel over"))
        print(" " * 18 + "".join(f"{f'{t:g} deg out':>18s}" for t in turns))
        for a, b in ((a, b) for a in firsts for b in seconds):
            here = [r["turns"] for r in some if (r["a"], r["b"]) == (a, b)]
            print(f"{a:8g} ({b:6.2f})" + "".join(f"{cell([q[str(t)] for q in here], counts):>18s}" for t in turns))
        why = Counter((t, w) for r in some for t in map(str, turns) for w in set(r["turns"][t]["why"]))
        print("   why:", "; ".join(f"{t}: {w} {n}" for (t, w), n in why.most_common(8)))


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--seeds", default="0:6", help="from:to")
    a.add_argument("--turns", default="0,18", help="degrees")
    a.add_argument("--groups", default="", help="beginnings of their names, with commas; empty: all")
    a.add_argument("--known", default="", choices=("", "edges", "all"))
    a.add_argument("--jobs", type=int, default=3)
    a.add_argument("--out", type=Path)
    o = a.parse_args()
    turns, (low, high) = [float(q) for q in o.turns.split(",")], map(int, o.seeds.split(":"))
    if o.known:
        edges = (*cases.EDGES, *cases.EDGES_HELD, *cases.FOUND_EDGES)
        with mp.Pool(o.jobs, maxtasksperchild=6) as pool:
            rows = pool.map(known, [(name, s, turns) for name in (cases.ALL if o.known == "all" else edges) for s in range(low, high)], chunksize=1)
        if o.out:
            o.out.write_text("".join(json.dumps(r) + "\n" for r in rows))
        sys.exit(min(missed.report(rows), 99))
    names = [k for k in GROUPS if not o.groups or k.startswith(tuple(q.strip() for q in o.groups.split(",")))]
    work = [(k, x, y, s, turns) for k in names for x in GROUPS[k][1] for y in GROUPS[k][2] for s in range(low, high)]
    with mp.Pool(o.jobs, maxtasksperchild=6) as pool:
        rows = pool.map(one, work, chunksize=1)
    if o.out:
        o.out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    table(rows, turns)


if __name__ == "__main__":
    main()
