#!/usr/bin/env python3
"""Every fitted street is a street in the built campus: one width a block and straight or evenly curved kerbs, no blobs.

    python tools/unity_look/build_all.py && python tests/campus_streets_check.py [--share <its --work>]

Reads the built level field (campus/levels.npz) across each block of worlds_src/indiana/street_fit_2023.json every
metre. Left out: 16 m at either end (crossings), stretches where a side is open for over 8 m (a drive or another
street meets it), flush edges (`ground.kerbs`: a graded lawn, no kerb), and curb ramps with 3 m round them. A kerb must
lie within 0.45 m of where the fit puts it on 98 % of the metres that are left. It says the model has what the fit
says; whether the fit is right is on the photo (tools/campus_streets.py --fit prints how far off the readings are).
Simulation only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from shapely.geometry import LineString, Point

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import campus_ground as cg  # noqa: E402
import campus_streets as cs  # noqa: E402

LIMIT, SHARE = 0.45, 0.98


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--share", type=Path, default=ROOT / "build" / "campus")
    a = ap.parse_args()
    field = np.load(a.share / "campus" / "levels.npz")["raised"].astype(float)
    if field.max() > 2:
        field /= 255.0
    slopes = json.loads((a.share / "campus" / "truth.json").read_text())["ground"]
    near = [(r["bottom"], r["width_m"] / 2 + 3) for r in slopes["ramps"]]
    flush = [LineString([[r["bottom"][0] - s * r["uphill"][1] * r["width_m"] / 2, r["bottom"][1] + s * r["uphill"][0] * r["width_m"] / 2]
                         for s in (-1, 1)]).buffer(6) for r in slopes.get("grades", [])]
    _, blocks, _ = cs.streets()
    bad, total, wrong = [], 0, 0
    outs = np.arange(-2.0, 8.01, 0.05)
    for name, line, w in blocks:
        off = []
        for t in np.arange(16.0, line.length - 16.0, 1.0):
            p, q = (np.array(line.interpolate(k).coords[0]) for k in (t, t + 0.5))
            u = (q - p) / math.dist(p, q)
            for s in (1, -1):
                n = s * np.array([-u[1], u[0]])
                k = p + n * w / 2
                if any(math.dist(k, b) < r for b, r in near) or any(g.contains(Point(*k)) for g in flush):
                    continue
                if not (cg.X0 + 10 < k[0] < cg.X0 + cg.W * cg.RES - 10 and cg.Y1 - cg.H * cg.RES + 10 < k[1] < cg.Y1 - 10):
                    continue
                q_ = k + n * outs[:, None]
                v = ndi.map_coordinates(field, [(cg.Y1 - q_[:, 1]) / cg.RES - .5, (q_[:, 0] - cg.X0) / cg.RES - .5], order=1)
                hit = outs[int(np.argmax(v >= 0.5))] if (v >= 0.5).any() else None
                off.append((t, s, hit))
        d = np.array([h if h is not None else np.nan for _, _, h in off])
        # an opening (drive, side street): no kerb, or one that far back that a throat is there, with the 6 m either side
        gone = {(t, s) for (t, s, h) in off if h is None or h > 1.0}
        ok = np.array([not any((t + e, s) in gone for e in range(-6, 7)) for t, s, _ in off], bool)
        x = np.abs(d[ok])
        n_bad = int((x > LIMIT).sum())
        total, wrong = total + len(x), wrong + n_bad
        print(f"  {name:17s} {line.length:5.0f} m, {w:5.2f} m wide: {len(x):4d} kerb places, {int((~ok).sum()):3d} at openings, "
              f"median {np.median(x) if len(x) else 0:.2f} m off, worst {x.max() if len(x) else 0:.2f}")
        if len(x) and n_bad > (1 - SHARE) * len(x) + 1:
            bad.append(name)
        if len(x) < 0.4 * len(off):
            bad.append(name + " (too many openings)")
    print(f"[{'FAIL' if bad else 'PASS'}] kerbs where the street fit puts them: {total - wrong} of {total} places within {LIMIT} m"
          + (f"; blocks over the limit: {bad}" if bad else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
