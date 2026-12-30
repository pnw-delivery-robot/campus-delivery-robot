#!/usr/bin/env python3
"""No kerb of the built campus steps sideways between two straight runs, but where the photo shows it does.

    python tools/unity_look/build_all.py && python tests/campus_kerb_jogs_check.py [--share <its --work>] [--json out.json]

Written after the Unity pictures of rounds 4 and 5 showed the kerb of 173rd Street jump 1 m sideways on a straight block,
where one outline read by hand ended, while every other check passed (25 Dec 2026). Follows every kerb line (the edge of
the raised ground) and compares the straight run before a point with the one after it, 5.6 m each: running the same way
within 4 degrees, straight within 6 cm. Fails on a step of STEP metres or more that is not in READ: places read on the
2023 aerial, where the real kerb steps, or the photo cannot say. Smaller steps are counted, not failed. Within 3 m of a
curb ramp and near the model's edge nothing is measured. Simulation only: about the model's shape.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import contourpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import campus_ground as cg  # noqa: E402 - the path is set above

STEP, SMALL, MOST = 0.45, 0.18, 1.6          # m: fails from STEP; counted from SMALL; over MOST it is a bay, not a jog
RUN, GAP = 20, 6                             # points of 0.4 m: a run of 14 points on each side, 2.4 m left out in between
READ = [                                     # x, y, what the photo shows there (IndianaMap 2023, 15 cm, read 25 Dec 2026)
    (309.6, -330.0, "right: the walk along the car park ends here, and the building's foot stands 1.5 m further back"),
    (64.4, -331.3, "the old drive's east edge lies under leaves: not to be read to a metre"),
    (46.0, 310.4, "right: a corner of the University Police building"),
    (384.7, -395.5, "half a metre: the photo shows a kerb 0.8 m wide with its pan, and the model takes one edge, then the other"),
    (255.0, -495.6, "in the building's and a tree's shade: not to be read"),
]


def jogs(raised, ramps):
    """[(step in m, x, y)], the largest of each place."""
    feet = np.array([[r["bottom"][i] + r["uphill"][i] * 0.9 for i in (0, 1)] for r in ramps]).reshape(-1, 2)
    x0, y1 = cg.X0, cg.Y1
    x1, y0 = x0 + raised.shape[1] * cg.RES, y1 - raised.shape[0] * cg.RES
    out = []

    def fit(q):
        m = q.mean(0)
        u = np.linalg.svd(q - m, full_matrices=False)[2][0]
        u = u * np.sign((q[-1] - q[0]) @ u)
        n = np.array([-u[1], u[0]])
        return m, u, n, np.abs((q - m) @ n).max()

    for c in contourpy.contour_generator(z=raised).lines(0.5):
        p = np.c_[x0 + (c[:, 0] + 0.5) * cg.RES, y1 - (c[:, 1] + 0.5) * cg.RES]
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        if d[-1] < 2 * RUN * 0.4:
            continue
        s = np.arange(0, d[-1], 0.4)
        q, h = np.c_[np.interp(s, d, p[:, 0]), np.interp(s, d, p[:, 1])], []
        for i in range(RUN, len(q) - RUN):
            x = q[i]
            if not (x0 + 5 < x[0] < x1 - 5 and y0 + 5 < x[1] < y1 - 5):
                continue
            a, b = fit(q[i - RUN:i - GAP]), fit(q[i + GAP:i + RUN])
            if a[3] > 0.06 or b[3] > 0.06 or a[1] @ b[1] < 0.9976:
                continue
            step = abs(((a[0] + a[1] * ((x - a[0]) @ a[1])) - (b[0] + b[1] * ((x - b[0]) @ b[1]))) @ a[2])
            if SMALL < step < MOST and (not len(feet) or np.hypot(*(feet - x).T).min() > 3):
                h.append((float(step), float(x[0]), float(x[1]), i))
        while h:
            m = max(h)
            out.append(m[:3])
            h = [w for w in h if abs(w[3] - m[3]) > 25]
    return sorted(out, reverse=True)


def self_test():
    """A straight kerb passes; one with a 1 m step in it is found."""
    g = np.zeros((200, 400))
    g[:100] = 1.0
    bad = g.copy()
    bad[100:102, 200:] = 1.0
    assert not jogs(g, []), "a straight kerb is called a jog"
    found = jogs(bad, [])
    assert len(found) == 1 and abs(found[0][0] - 2 * cg.RES) < 0.1, f"a planted step is not found: {found}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--share", default=str(ROOT / "build" / "campus"))
    ap.add_argument("--json")
    a = ap.parse_args()
    self_test()
    d = Path(a.share) / "campus"
    raised = np.load(d / "levels.npz")["raised"].astype(float)
    raised /= max(1.0, raised.max())
    found = jogs(raised, json.loads((d / "truth.json").read_text())["ground"]["ramps"])
    big = [j for j in found if j[0] >= STEP]
    new = [j for j in big if all(np.hypot(j[1] - x, j[2] - y) > 3 for x, y, _ in READ)]
    for s, x, y in new:
        print(f"FAIL a kerb steps {s:.2f} m sideways at ({x:.1f}, {y:.1f}): read it on the photo")
    print(f"kerbs that step sideways: {len(new)} not read, {len(big) - len(new)} read on the photo and right (or in shade), "
          f"{len(found) - len(big)} of {SMALL} to {STEP} m, not failed")
    if a.json:
        Path(a.json).write_text(json.dumps([dict(step_m=round(s, 2), x=round(x, 1), y=round(y, 1)) for s, x, y in found], indent=1))
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
