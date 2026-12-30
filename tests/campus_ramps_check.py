#!/usr/bin/env python3
"""Every curb ramp of the built campus lies in its kerb, whole, clear of the others, and faces the crossing it serves.

    python tools/unity_look/build_all.py && python tests/campus_ramps_check.py [--share <its --work>] [--json out.json]

Written after a council of three who built none of round 6 found ramps that stood in the lane, cut into each other
(ledges of 70 to 150 mm) or looked past their crossing while every other check passed (25 Dec 2026). Fails when
  foot     a ramp's foot lies over 0.5 m in front of the kerb beside it, or over 0.8 m behind it (on a round corner the
           kerb falls away beside a ramp: the sag of a 4 m radius is allowed). Not for the ramps read off the photo (`ground.curb_ramps`);
  overlap  two ramps' outlines share over 0.1 m2;
  top      a ramp's top ends over ground at road level: a drop of a whole kerb;
  facing   a painted crossing's end has ramps within 2.5 m, and none of them faces along it within 70 degrees (one
           ramp for two crossings stands across the corner, 45 degrees off each, more where the streets meet askew).
Not covered: a ramp the photo shows and the model lacks (only a look at the photo finds it). Simulation only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import campus_ground as cg  # noqa: E402 - the path is set above
import campus_markings as cm  # noqa: E402 - the path is set above

FRONT, BEHIND, OVERLAP, FACING, NEAR, RADIUS = 0.5, 0.8, 0.1, 70.0, 2.5, 4.0


def outline(r):
    if r.get("cut"):
        return Polygon(r["cut"])
    b, u = np.array(r["bottom"]), np.array(r["uphill"])
    n = np.array([-u[1], u[0]]) * r["width_m"] / 2
    t = b + u * r["length_m"]
    return Polygon([b - n, t - n, t + n, b + n])


def in_its_kerb(r, raised):
    """[(kind, point, what)]: the ramp's foot off the kerb beside it, or its top over road level."""
    out = []
    b, u, w = np.array(r["bottom"]), np.array(r["uphill"]), r["width_m"]
    n, name = np.array([-u[1], u[0]]), r.get("name", r["kind"])
    S, at = np.arange(-3.0, 3.01, 0.05), []
    for side in (-1, 1):                                        # the kerb 0.8 m beside the ramp, along its slope
        v = [cg._field_at(raised, *(b + n * side * (w / 2 + 0.8) + u * s)) for s in S]
        hits = [S[i] for i in range(len(S) - 1) if v[i] < 0.5 <= v[i + 1]]
        if hits:
            at.append(min(hits, key=abs))
    if at and r["kind"] != "photo":                              # `curb_ramps` are read off the photo, noses of islands too
        sag = (w / 2 + 0.8) ** 2 / (2 * RADIUS)
        off = float(min(at)) if min(at) > 0 else float(min(0, max(at)))      # against the side that speaks for it most
        if off > FRONT + sag:
            out.append(("foot", b, f"{off:.1f} m in front of the kerb beside it ({name})"))
        elif off < -BEHIND:
            out.append(("foot", b, f"{-off:.1f} m behind the kerb beside it ({name})"))
    T = b + u * (r["length_m"] + cg.TOP_CLEAR_M + 0.4)                            # level paving must go on past the ramp's top
    if sum(cg._field_at(raised, *(T + n * c)) < 0.5 for c in (-w / 4, 0.0, w / 4)) > 1:
        out.append(("top", b, f"its top hangs over road level ({name})"))
    return out


def overlaps(ramps):
    O = [outline(r) for r in ramps]
    return [("overlap", ramps[i]["bottom"], f"{O[i].intersection(O[j]).area:.1f} m2 with the ramp at {ramps[j]['bottom']}")
            for i in range(len(O)) for j in range(i)
            if math.dist(ramps[i]["bottom"], ramps[j]["bottom"]) < 9 and O[i].intersection(O[j]).area > OVERLAP]


def facing(ramps, e):
    """The ramps at the two ends of the crossing `e` that point elsewhere."""
    out, P = [], [np.array(p, float) for p in e["pts"]]
    for q, other in ((P[0], P[-1]), (P[-1], P[0])):
        d = (q - other) / math.dist(q, other)
        by = [r for r in ramps if math.dist(r["bottom"], q) < NEAR + r["width_m"] / 2]
        turn = [math.degrees(math.acos(max(-1.0, min(1.0, float(np.array(r["uphill"]) @ d))))) for r in by]
        if turn and min(turn) > FACING:
            out.append(("facing", q, f"the nearest ramp is {min(turn):.0f} degrees off '{e['name']}'"))
    return out


def findings(ramps, raised, crossings):
    """[(kind, x, y, what)]"""
    out = [f for r in ramps for f in in_its_kerb(r, raised)] + overlaps(ramps) + [f for e in crossings for f in facing(ramps, e)]
    return [(k, round(float(p[0]), 1), round(float(p[1]), 1), what) for k, p, what in out]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--share", type=Path, default=ROOT / "build" / "campus")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    lv = np.load(a.share / "campus" / "levels.npz")
    raised = lv["raised"].astype(float)
    raised /= 255.0 if raised.max() > 2 else 1.0
    g = json.loads((a.share / "campus" / "truth.json").read_text())["ground"]
    crossings = [e for e in cm.load()["markings"] if e["kind"] == "crosswalk"]
    found = findings(g["ramps"], raised, crossings)
    # the check finds what it is for: a ramp pushed 2.5 m into the street, and one laid over another
    r = g["ramps"][0]
    pushed = dict(r, bottom=[r["bottom"][k] - 2.5 * r["uphill"][k] for k in (0, 1)], name="planted")
    kinds = {k for k, *_ in findings([pushed, r, dict(r, name="planted")], raised, [])}
    planted = {"foot", "overlap"} <= kinds
    for f in sorted(found):
        print(f"  {f[0]:8s} {f[1]:7.1f}, {f[2]:7.1f}  {f[3]}")
    ok = not found and planted
    print(f"[{'PASS' if ok else 'FAIL'}] {len(g['ramps'])} curb ramps in their kerbs, whole, apart and facing their crossings: {len(found)} faults"
          + ("" if planted else "; the planted fault was not found"))
    if a.json:
        a.json.write_text(json.dumps([dict(zip(("kind", "x", "y", "what"), f)) for f in found], indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
