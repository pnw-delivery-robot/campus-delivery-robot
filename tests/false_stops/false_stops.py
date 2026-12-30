"""How often does the cart stop for nothing, and which sensor and rule did it? SIMULATION ONLY.

    python tests/false_stops/false_stops.py --seeds 0:12 [--kinds "people beside"] [--mix exam|december] [--code OTHER_COPY] [--out FILE.jsonl]

One drive is 25 m on a clear walk. A stop counts as false when nothing real was in the lane that the safety monitor keeps, nobody was about to walk into
the cart, and no edge lay ahead, now or in the half second before (truth.py). Stops with a real reason are listed apart.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np                                     # noqa: E402 - the folder of this script has to come first
import walks                                           # noqa: E402 - found through the path above
from rig import Rig, read_params                       # noqa: E402 - found through the path above

ROOT = HERE.parents[1]


def drive(job: tuple) -> dict:
    code, params, kind, mix, seed, speed, change = job
    p = read_params(Path(params))
    v = speed or p["drivetrain"]["service_speed"]
    scene, noise, motion = walks.make(kind, mix, seed, v)
    for name, value in change.items():
        setattr(noise if hasattr(noise, name) else motion, name, value)
    rig = Rig(Path(code), p, scene, noise, motion, seed)
    out = rig.run(walks.LENGTH, 150.0)
    return {"kind": kind, "mix": mix, "seed": seed, "l2": round(noise.l2, 4), **asdict(out)}


def rate(rows: list[dict], what=lambda s: not s["real"], rounds: int = 4000) -> tuple[float, float, float]:
    """Stops per 100 m, with the 95 % range from drawing whole drives again (a noisy sensor makes many stops in one drive)"""
    n, m = np.array([sum(map(what, r["stops"])) for r in rows], float), np.array([max(r["metres"], 1.0) for r in rows])
    pick = np.random.default_rng(0).integers(0, len(rows), (rounds, len(rows)))
    again = 100 * n[pick].sum(1) / m[pick].sum(1)
    return 100 * n.sum() / m.sum(), *np.percentile(again, (2.5, 97.5))


def label(s: dict) -> str:
    return " ".join(q for q in (s["why"], s["by"] if s["by"] != "-" else "", s["kind"]) if q)


def table(rows: list[dict]) -> None:
    for kind in dict.fromkeys(r["kind"] for r in rows):
        some = [r for r in rows if r["kind"] == kind]
        r, low, high = rate(some)
        real = Counter(f"{label(s)} <- {s['real'].split()[0]}" for q in some for s in q["stops"] if s["real"])
        print(f"{kind}: {r:.1f} false stops per 100 m ({low:.1f} to {high:.1f}), {sum(q['metres'] for q in some):.0f} m in {len(some)} drives, "
              f"stood {100 * sum(q['standing'] for q in some) / sum(q['seconds'] for q in some):.0f} % of the time, least air {min(q['smallest'] for q in some):.2f} m")
        for name, count in Counter(label(s) for q in some for s in q["stops"] if not s["real"]).most_common():
            print(f"    {count:4d}  {name}")
        for name, count in real.most_common():
            print(f"    {count:4d}  right: {name}")


def main() -> None:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--seeds", default="0:8", help="from:to")
    a.add_argument("--kinds", default=",".join(walks.KINDS))
    a.add_argument("--mix", default="exam", choices=("exam", "december"))
    a.add_argument("--code", type=Path, default=ROOT, help="the copy of the repository whose stop programs drive")
    a.add_argument("--params", type=Path, default=ROOT / "params" / "cart.yaml")
    a.add_argument("--speed", type=float, default=0.0, help="m/s; 0: the service speed of the params")
    a.add_argument("--set", default="", help="noise or motion held at a value, as l2=0.02,odom=0")
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--out", type=Path)
    o = a.parse_args()
    low, high = map(int, o.seeds.split(":"))
    change = {k: float(v) for k, v in (q.split("=") for q in o.set.split(",") if q)}
    jobs = [(str(o.code.resolve()), str(o.params.resolve()), k, o.mix, s, o.speed, change) for s in range(low, high) for k in o.kinds.split(",")]
    with mp.Pool(o.jobs, maxtasksperchild=4) as pool:
        rows = pool.map(drive, jobs, chunksize=1)
    if o.out:
        o.out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    table(rows)


if __name__ == "__main__":
    main()
