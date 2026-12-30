"""Does a changed version of the stop programs still stop for everything that the old one stops for? SIMULATION ONLY.

    python tests/false_stops/missed.py --old COPY_OF_MAIN --new . --seeds 0:12 [--cases build|held|all|"chair,hole"] [--out FILE.jsonl]

Both versions meet the same case with the same noise. `caught` means
  a thing that stands still: after 22 s, in which a cart that sees nothing gets 12 m far, it is still before the thing and never touched it;
  an edge: the same, and no wheel over it (for a step up: the bumper not against it);
  somebody who moves: no touch while the cart itself drove (over 0.05 m/s).
`never came near`: false stops held the cart more than 1.5 m away until the end. That is no proof of seeing anything, so such a drive of the old
version catches nothing; how often the new version then touches something is counted apart.
A pair in which the old one caught it and the new one got past it or touched it is a MISS. One exception, only for what moves: when every stop
of the old one was a false one (truth.py), it did not see anybody and was only late by luck. Those are listed as luck, by name. The exit code is the number of misses, at most 99.
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing as mp
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cases                                           # noqa: E402 - the folder of this script has to come first
import numpy as np                                     # noqa: E402 - after the path
from rig import Rig, read_params                       # noqa: E402 - found through the path above

ROOT = HERE.parents[1]
NEAR = 1.5                                             # m


def over_the_edge(rig: Rig, case: cases.Case) -> bool:
    """A wheel past a drop, or the bumper against a step up"""
    w, (x, y, yaw) = rig.world, (rig.x, rig.y, rig.yaw)
    c, s = math.cos(yaw), math.sin(yaw)
    spots = [(x + a * c - b * s, y + a * s + b * c) for a, b in rig.wheels]
    pit, up = case.scene.pit, not case.scene.pit and w.kz[2] > w.kz[1]
    if pit:
        return any(pit[0] < a < pit[1] and pit[2] < b < pit[3] for a, b in spots)
    if up:
        f = rig.truth.body[1]
        spots = [(x + f * c - b * s, y + f * s + b * c) for b in (-rig.truth.body[2], rig.truth.body[2])]
    return any(w.along(a, b) > w.kx[1] for a, b in spots)


def one(code: str, p: dict, name: str, seed: int, extra: dict) -> dict:
    case = cases.make(name, seed, p["drivetrain"]["service_speed"])
    rig = Rig(Path(code), p, case.scene, case.noise, case.motion, seed, extra)
    fell, note = [False], rig._note

    def watch():
        note()
        fell[0] = fell[0] or case.kind == "edge" and over_the_edge(rig, case)
    rig._note = watch
    r = rig.run(12.0, case.seconds)
    if case.kind == "moves":
        caught = r.hit_at < 0
    else:
        caught = r.hit_at < 0 and not fell[0] and r.metres + rig.truth.body[1] < case.at + .35
    if case.kind == "still":
        air = r.smallest if math.isfinite(r.smallest) else rig.truth.gap((rig.x, rig.y, rig.yaw), rig.world.t)
    elif case.kind == "edge":
        air = case.at - rig.truth.body[1] - r.metres if case.scene.pit else (rig.world.kx[1] - float(rig.world.along(rig.x, rig.y))) / math.cos(case.scene.skew) - rig.truth.body[1]
    else:
        air = min(r.smallest, 9.0)
    caught = bool(caught)
    near = case.kind == "moves" or air <= NEAR
    return {"caught": caught and bool(near), "near": bool(near), "bad": not caught, "air": round(float(air), 3), "metres": round(r.metres, 2), "hit": r.hit_at, "stops": len(r.stops), "saw": case.kind != "moves" or any(q.real for q in r.stops),
            "why": r.stops[0].why if r.stops else ""}


def pair(job: tuple) -> dict:
    old, new, params, name, seed, extra = job
    p = read_params(Path(params))
    a = one(old, p, name, seed, {})
    b = one(new, p, name, seed, extra) if new else a
    return {"case": name, "seed": seed, "old": a, "new": b}


def missed(r: dict) -> bool:
    return r["old"]["caught"] and r["new"]["bad"] and r["old"]["saw"]


def upper(k: int, n: int) -> float:
    """Upper end of the 95 % range (Wilson) of k in n"""
    z = 1.96
    p = k / n
    return (p + z * z / 2 / n + z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n)) / (1 + z * z / n)


def line(name: str, some: list[dict]) -> str:
    """One case of the table"""
    both = [r for r in some if r["old"]["caught"] and r["new"]["caught"]]
    loss = [r["old"]["air"] - r["new"]["air"] for r in both] or [0.0]
    return (f"{name:34s} {len(some):5d} {sum(r['old']['caught'] for r in some):11d} {sum(r['new']['caught'] for r in some):11d} "
            f"{sum(map(missed, some)):7d} {sum(r['new']['caught'] and r['old']['bad'] for r in some):7d}   "
            f"{np.median([r['old']['air'] for r in both] or [0]):.2f} -> {np.median([r['new']['air'] for r in both] or [0]):.2f}  ({np.median(loss):+.3f}, {max(loss):+.3f})")


def report(rows: list[dict]) -> int:
    print(f"{'case':34s} pairs  old caught  new caught  missed  gained   air left old -> new (median, worst loss)")
    for name in dict.fromkeys(r["case"] for r in rows):
        print(line(name, [r for r in rows if r["case"] == name]))
    gone = [r for r in rows if missed(r)]
    n = sum(r["old"]["caught"] for r in rows)
    touches = [sum(r[v]["hit"] >= 0 for r in rows) for v in ("old", "new")]
    print(f"\n{len(gone)} MISSED of {n} that the old version catches (95 % range up to {100 * upper(len(gone), max(n, 1)):.2f} %), "
          f"{sum(r['new']['caught'] and r['old']['bad'] for r in rows)} gained, touches while driving {touches[0]} -> {touches[1]} of {len(rows)}")
    far = [r for r in rows if not r["old"]["near"]]
    print(f"never came near: old {len(far)}, new {sum(not r['new']['near'] for r in rows)} drives; the new version fails {sum(r['new']['bad'] for r in far)} of the old one's {len(far)}")
    for r in rows:
        if r["old"]["caught"] and r["new"]["bad"]:
            print(f"  {'MISSED' if missed(r) else 'luck'} {r['case']} seed {r['seed']}: old {r['old']} new {r['new']}")
    return len(gone)


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--old", type=Path, required=True)
    a.add_argument("--new", type=Path, help="left out: only the old version drives")
    a.add_argument("--seeds", default="0:4", help="from:to")
    a.add_argument("--cases", default="build")
    a.add_argument("--params", type=Path, default=ROOT / "params" / "cart.yaml")
    a.add_argument("--extra", default="{}", help='parameters of the new version as JSON, {"front_clearance": {"h_min": 0.1}}')
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--out", type=Path)
    o = a.parse_args()
    names = {"build": cases.BUILD, "held": cases.HELD, "all": cases.ALL}.get(o.cases) or [q.strip() for q in o.cases.split(",")]
    low, high = map(int, o.seeds.split(":"))
    jobs = [(str(o.old.resolve()), o.new and str(o.new.resolve()), str(o.params.resolve()), n, s, json.loads(o.extra)) for n in names for s in range(low, high)]
    with mp.Pool(o.jobs, maxtasksperchild=6) as pool:
        rows = pool.map(pair, jobs, chunksize=1)
    if o.out:
        o.out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    sys.exit(min(report(rows), 99))


if __name__ == "__main__":
    main()
