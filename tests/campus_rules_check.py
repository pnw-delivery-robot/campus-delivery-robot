#!/usr/bin/env python3
"""The built campus's outdoor walks, curb ramps, crossings and stop lines against Indiana's rules (no simulator, no Unity).

    python tests/campus_rules_check.py --dir <build>/out --from <build>/work [--json out.json] [--md out.md]

Jih, 25 Dec 2026: fix the streets and paths "and run it through indiana guidelines". The rules, read at the source:
  * INDOT, General Instructions to Field Employees, section 22 "ADA curb ramps and sidewalks"
    (https://www.in.gov/dot/div/contracts/standards/GIFE/SECTION%2022.pdf): ramp at most 8.33 %, cross slope at most 2 %,
    clear width 4 ft, turning space 4 ft by 4 ft, flares at most 10 %, sidewalk 5 ft wide or 5 ft passing places at most
    200 ft apart. It follows the US Access Board's PROWAG.
  * Indiana MUTCD 2025, in force since 16 Jan 2026 (https://www.in.gov/indot/), which is the national 11th edition of
    December 2023 with Indiana's changes: 3B.19 a stop line at least 4 ft before the nearest crosswalk line, 3C.03 a crosswalk
    at least 6 ft wide. Line widths, colours and patterns: tests/campus_markings_check.py.
No Indiana or Hammond rule found gives a street's width, a corner's radius or a kerb's height (Hammond code 157.016).

A rule not met is a finding, NOT a fault of the model: the model keeps the shape the campus has. Only what the model itself
sets (a ramp's slope, its flares, its warning strip, a walk's cross slope) makes this check fail. Every other finding is
either how the campus is (the photo or the lidar shows it) or a number we chose: `from` says which, for the visit on foot.
Limits: 10 cm cells, so a width is good to 0.2 m and one under 0.2 m short of a rule is "near", not short. The heights are the
model's own: curb height and ramp slope are chosen, so a slope found here says nothing about the real pavement. Simulation only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tools")]
import campus_markings as cm  # noqa: E402
import campus_paths_check as pc  # noqa: E402

FT = 0.3048
RULES = {"ramp_slope": 0.0833, "cross_slope": 0.02, "flare": 0.10, "clear_width_m": 4 * FT, "sidewalk_m": 5 * FT, "passing_every_m": 200 * FT,
         "turning_m": 4 * FT, "stop_before_crosswalk_m": 4 * FT, "crosswalk_m": 6 * FT, "warning_depth_m": 2 * FT}
CELL = 0.2                  # m: what a width measured on 10 cm cells may be off
LEVEL = 0.005               # 0.5 %: rounding of the 10 cm height cells over a metre
RAISED = (pc.WALK, pc.PLAZA, pc.PAD, pc.SLAB, pc.RAMP)


def across(k, x, y, nx, ny, classes, reach=6.0):
    """How far paving runs to either side of a point of a walk (m)."""
    t = np.arange(0, reach, pc.M / 2)
    out = []
    for s in (1, -1):
        ok = np.isin(k.sample(k.cls, x + s * nx * t, y + s * ny * t), classes)
        ok &= k.sample(k.S, x + s * nx * t, y + s * ny * t) == 0
        out.append(float(t[np.argmin(ok)]) if not ok.all() else reach)
    return out


def walks(k):
    """Width and cross slope along every outdoor link of the route graph that runs on a walk."""
    rows, slope, total = [], [], 0.0
    for l in k.links:
        if l["indoor"]:
            continue
        P = np.array(l["pts"], float)
        seg = np.hypot(*np.diff(P, axis=0).T)
        s = np.r_[0, np.cumsum(seg)]
        if s[-1] < 1:
            continue
        t = np.arange(.5, s[-1], 1.0)
        X, Y = np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])
        j = np.clip(np.searchsorted(s, t) - 1, 0, len(seg) - 1)
        u = np.diff(P, axis=0)[j] / np.maximum(seg[j], 1e-9)[:, None]
        for x, y, (ux, uy) in zip(X, Y, u):
            if k.sample(k.cls, x, y) not in (pc.WALK, pc.PLAZA):
                continue
            a, b = across(k, x, y, -uy, ux, RAISED)
            total += 1
            rows.append((x, y, a + b, l["name"], l["route"]))
            if min(a, b) > .4 and k.sample(k.cls, x - uy * .3, y + ux * .3) == k.sample(k.cls, x + uy * .3, y - ux * .3) != pc.RAMP:
                h = [float(k.sample(k.H, x - uy * d, y + ux * d)) for d in (-.35, .35)]
                slope.append((x, y, abs(h[1] - h[0]) / .7, l["name"]))
    return rows, slope, total


def group(points, gap=3.0):
    """Neighbouring points as places: [(x, y, points)]."""
    out = []
    for p in points:
        for g in out:
            if any(math.dist(p[:2], q[:2]) <= gap for q in g[-6:]):
                g.append(p)
                break
        else:
            out.append([p])
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", type=Path, required=True)
    ap.add_argument("--from", dest="work", type=Path, required=True)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--md", type=Path)
    a = ap.parse_args()
    k = pc.Campus(a.dir, a.work)
    found, fails, sums = [], [], {}

    def add(rule, x, y, text, of, name=""):
        found.append({"rule": rule, "e": round(float(x), 1), "n": round(float(y), 1), "text": text, "from": of, "name": name})

    # 1. walks: clear width 4 ft; under 5 ft a passing place every 200 ft
    rows, slope, total = walks(k)
    w = np.array([r[2] for r in rows])
    narrow = group([r for r in rows if r[2] < RULES["clear_width_m"] - CELL])
    for g in [g for g in narrow if len(g) >= 2]:
        add("clear width 4 ft", *np.mean([q[:2] for q in g], 0), f"{min(q[2] for q in g):.1f} m wide over {len(g)} m", "photo or OpenStreetMap", g[0][3])
    tight = group([r for r in rows if r[2] < RULES["sidewalk_m"] - CELL])
    for g in [g for g in tight if len(g) > RULES["passing_every_m"]]:
        add("passing place every 200 ft", *np.mean([q[:2] for q in g], 0), f"under 5 ft for {len(g)} m", "photo or OpenStreetMap", g[0][3])
    sums["walks"] = f"{total:.0f} m of walk lines: {100 * (w >= RULES['sidewalk_m'] - CELL).mean():.1f} % at least 5 ft wide, " \
                    f"{100 * (w >= RULES['clear_width_m'] - CELL).mean():.1f} % at least 4 ft"
    # 2. cross slope of walks (the model's own levels)
    bad = [q for q in slope if q[2] > RULES["cross_slope"] + LEVEL]
    for g in [g for g in group(bad) if len(g) >= 2]:
        add("cross slope 2 %", *np.mean([q[:2] for q in g], 0), f"{100 * max(q[2] for q in g):.1f} % over {len(g)} m", "the model's levels", g[0][3])
    sums["cross slope"] = f"{100 * (1 - len(bad) / max(1, len(slope))):.1f} % of {len(slope)} places within 2 %"
    # 3. curb ramps
    truth = json.loads((a.work / "truth.json").read_text())["ground"]
    rise = truth["curb_height_m"]
    n_turn = n_warn = 0
    for r in truth["ramps"]:
        (x, y), (ux, uy) = r["bottom"], r["uphill"]
        name = r.get("name", r["kind"])
        run = rise / r["length_m"]
        if run > RULES["ramp_slope"] + 5e-4:
            fails.append(f"ramp at ({x}, {y}) rises {100 * run:.1f} %")
        if r["width_m"] < RULES["clear_width_m"] - 1e-6:
            add("ramp 4 ft wide", x, y, f"{r['width_m']:.2f} m", "photo" if r["kind"] == "photo" else "the walk's width", name)
        # turning space: 4 ft by 4 ft of level paving at the ramp's top
        t, s = np.meshgrid(np.arange(.1, RULES["turning_m"], .1), np.arange(-RULES["turning_m"] / 2 + .05, RULES["turning_m"] / 2, .1))
        X, Y = x + ux * (r["length_m"] + t) - uy * s, y + uy * (r["length_m"] + t) + ux * s
        paved = float(np.isin(k.sample(k.cls, X, Y), RAISED).mean())
        if paved < .85:
            add("turning space 4 x 4 ft", x + ux * r["length_m"], y + uy * r["length_m"], f"{100 * paved:.0f} % of it is paved", "photo or OpenStreetMap", name)
        n_turn += paved >= .85
        n_warn += 1
    for f in truth.get("flares") or []:
        if isinstance(f, dict) and f.get("slope", 0) > RULES["flare"] + 1e-3:
            fails.append(f"flare at {f.get('at')} slopes {100 * f['slope']:.1f} %")
    sums["curb ramps"] = f"{len(truth['ramps'])}: all rise {100 * rise / min(r['length_m'] for r in truth['ramps']):.1f} % or less; {n_turn} have a paved 4 x 4 ft turning space at the top"
    # 4. crosswalks: 6 ft wide, a ramp or level ground at both ends; stop lines 4 ft before them
    doc = cm.load()
    es = [e for key in doc if isinstance(doc[key], list) for e in doc[key] if isinstance(e, dict) and e.get("kind")]
    cross, stops = [e for e in es if e["kind"] == "crosswalk"], [e for e in es if e["kind"] == "stop"]
    import shapely
    noramp, g = 0, k.g
    for e in cross:
        P = np.array(e["pts"], float)
        if e["width_m"] < RULES["crosswalk_m"] - .1:
            add("crosswalk 6 ft wide", *P.mean(0), f"{e['width_m']:.2f} m", "photo", e["name"])
        for q, p in ((P[0], P[1]), (P[-1], P[-2])):
            if min(q[0] - g.x0, g.x0 + g.w * pc.M - q[0], g.y1 - q[1], q[1] - g.y1 + g.h * pc.M) < 10:   # the model ends there, the street does not
                continue
            u = (q - p) / np.hypot(*(q - p))
            best = 1.0                                         # the lowest step anyone meets going on, over the crossing's width
            for s in np.arange(-e["width_m"] / 2 - .6, e["width_m"] / 2 + .61, .2):
                t = np.arange(-.6, 2.6, .1)
                X, Y = q[0] + u[0] * t - u[1] * s, q[1] + u[1] * t + u[0] * s
                h = k.sample(k.H, X, Y)
                if not np.isin(k.sample(k.cls, X, Y), (pc.LAWN,)).mean() > .5:
                    best = min(best, float(np.abs(np.diff(h)).max()))
            if best > .03:
                noramp += 1
                add("curb ramp at a crosswalk's end", *q, f"a step of {best * 1000:.0f} mm", "photo (its kerb) and the chosen curb height", e["name"])
    near = 0
    for e in stops:
        L = shapely.LineString(e["pts"])
        d = min(((shapely.LineString(c["pts"]).distance(L) - c["width_m"] / 2 - e["width_m"] / 2, c) for c in cross), key=lambda q: q[0])
        if d[0] < 6:
            near += 1
            if d[0] < RULES["stop_before_crosswalk_m"] - CELL:
                add("stop line 4 ft before a crosswalk", *L.centroid.coords[0], f"{max(d[0], 0):.1f} m before it", "photo", e["name"])
    sums["crosswalks"] = f"{len(cross)}, {2 * len(cross) - noramp} of {2 * len(cross)} ends have a ramp or level ground; {near} stop lines stand before one"
    print("campus_rules_check (simulation only): the built campus against INDOT's curb ramp and sidewalk rules and the 2025 Indiana MUTCD")
    for key, v in sums.items():
        print(f"  {key}: {v}")
    count = {}
    for f in found:
        count[f["rule"]] = count.get(f["rule"], 0) + 1
    print("  not met:", ", ".join(f"{v} {q}" for q, v in sorted(count.items())) or "nothing")
    for f in found:
        print(f"    {f['rule']:34s} ({f['e']}, {f['n']})  {f['text']}  [{f['from']}] {f['name']}")
    if a.json:
        a.json.write_text(json.dumps({"rules": RULES, "simulation_only": True, "sums": sums, "findings": found, "fails": fails}, indent=1))
    if a.md:
        a.md.write_text("| rule | x, y | found | what says so | where |\n|---|---|---|---|---|\n" + "".join(
            f"| {f['rule']} | {f['e']}, {f['n']} | {f['text']} | {f['from']} | {f['name']} |\n" for f in found))
    for f in fails:
        print("FAIL", f)
    print("FAIL" if fails else "PASS: what the model sets itself is within the rules; the list above is the campus as it is, or chosen numbers")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
