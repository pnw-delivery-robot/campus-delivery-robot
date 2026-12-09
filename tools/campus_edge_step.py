#!/usr/bin/env python3
"""Is there a curb here? The step across a line on the ground, measured from the 2018 lidar points.

    python tools/campus_edge_step.py -72,-261.2 -128,-261.2 --raised right     # the drive north of Calumet Hall
    python tools/campus_edge_step.py -64.4,-190 -64.4,-246 --raised right --every 4

For every `--every` metres along the line from the first point to the second it takes the lidar's ground
points 0.5 to 2 m to each side and prints the median height of the `--raised` side (left or right of the
direction of travel) minus the other side, in centimetres. About 15 = a full curb; within a few centimetres of
0 = flush; `--` = too few points (trees, parked cars, a roof).

The survey is from 2018 (USGS 3DEP, about 2 points per square metre, heights to the centimetre). Anything
rebuilt since then - the walk and the drive round the bell tower, the Calumet Hall site - is NOT in it: check
the 2023 photo (tools/campus_tiles.py) before believing a number. Needs `pip install "laspy[lazrs]"`.
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))


def _protect_points(argv: list) -> list:
    """argparse takes "-72,-261.2" for an option. Mark every x,y pair so that it reads as a value."""
    return ["xy:" + a if re.fullmatch(r"-?\d+(\.\d+)?,-?\d+(\.\d+)?", a) else a for a in argv]


def _xy(s: str) -> tuple:
    x, y = s.removeprefix("xy:").split(",")
    return float(x), float(y)


def steps(points: dict, a, b, raised_right: bool, every: float = 4.0, near: float = 0.5, far: float = 2.0) -> list:
    """[(metres from a, step in m or None, points on the low side, points on the raised side)]."""
    g = points["cls"] == 2
    X, Y, Z = points["x"][g], points["y"][g], points["z"][g]
    L = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    s = -1 if raised_right else 1
    nx, ny = -uy * s, ux * s
    out, d = [], every / 2
    while d < L:
        cx, cy = a[0] + ux * d, a[1] + uy * d
        along, across = (X - cx) * ux + (Y - cy) * uy, (X - cx) * nx + (Y - cy) * ny
        m = np.abs(along) < every / 2
        hi, lo = m & (across > near) & (across < far), m & (across < -near) & (across > -far)
        ok = hi.sum() >= 3 and lo.sum() >= 3
        out.append((round(d, 1), round(float(np.median(Z[hi]) - np.median(Z[lo])), 3) if ok else None, int(lo.sum()), int(hi.sum())))
        d += every
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("a", help="x,y of the line's start, campus metres")
    ap.add_argument("b", help="x,y of its end")
    ap.add_argument("--raised", choices=["left", "right"], required=True, help="which side should be the higher one")
    ap.add_argument("--every", type=float, default=4.0)
    ap.add_argument("--near", type=float, default=0.5, help="m from the line where each side's band starts")
    ap.add_argument("--far", type=float, default=2.0, help="m from the line where it ends (to compare two "
                    "surfaces with a strip between them, e.g. a walk and a car park: --near 1.5 --far 3.5)")
    a = ap.parse_args(_protect_points(sys.argv[1:]))
    import campus_lidar
    pa, pb = _xy(a.a), _xy(a.b)
    rows = steps(campus_lidar.load_points(), pa, pb, a.raised == "right", a.every, a.near, a.far)
    vals = [r[1] for r in rows if r[1] is not None]
    print("step, cm, every %.0f m: " % a.every + " ".join("--" if r[1] is None else f"{r[1] * 100:.0f}" for r in rows))
    if vals:
        med = float(np.median(vals)) * 100
        kind = "a full curb" if med >= 10 else "a low curb" if med >= 5 else "flush" if med > -5 else "the other side is the higher one"
        if a.near > 0.5:      # bands far apart: a fall across the ground reads as a step
            apart = a.near + a.far
            print(f"median {med:.1f} cm over {len(vals)} of {len(rows)} places, between bands {apart:.1f} m apart on centres: "
                  f"a curb, or a fall of {abs(med) / apart:.1f} % with no step at all; measure each edge between them "
                  "with the default bands to tell (2018 lidar)")
        else:
            print(f"median {med:.1f} cm over {len(vals)} of {len(rows)} places: {kind} (2018 lidar)")
    else:
        print("no place with enough ground points on both sides")


if __name__ == "__main__":
    main()
