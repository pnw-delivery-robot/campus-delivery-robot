#!/usr/bin/env python3
"""The campus ground must be readable: car surfaces dark, walkways light, lawns green. No simulator.

The ground picture is painted by tools/campus_paint.py when the campus world is built. This reads the built
picture back and compares it with the ground the cart actually drives on (campus/levels.npz):

  * where the ground is at road level, the picture is dark (painted lines excepted);
  * where the delivery route runs on the raised level, the aerial photo itself shows concrete under it (or
    cannot tell: shadow, a roof). Stretches where it shows lawn are listed: there the walkway line is not
    where the real walkway is. The painted picture cannot answer this, it draws every mapped walkway;
  * a lawn the model itself defines (the Calumet Hall site patch) is green;
  * the curbs of the diagonal drive south-west of the Student Union are straight lines in the built mesh;
  * a walkway's two painted edges are straight and parallel (measured on one walk).

It checks looks against levels. It says nothing about whether the levels are right. Simulation only.

    python tools/unity_look/build_all.py && python tests/campus_ground_look_check.py [--share <its --work>]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SHARE = ROOT / "build/campus"     # tools/unity_look/build_all.py's default --work
CAR_DARK_ROUTE, CAR_DARK_CAMPUS = 0.93, 0.80     # share of road-level ground that must be dark (15 cm, 50 cm picture)
ROUTE_OFF = 0.03                                  # share of the raised route the photo may show as not concrete
CALUMET_SITE_NORTH = -268.0                       # m: south of this the 2023 photo shows the car park the hall replaced
LAWN_GREEN = 0.95
EDGE_SPREAD = 0.15                                # m: how much a walkway's painted edge may wander along a straight stretch
STRAIGHT_RMS, STRAIGHT_MAX = 0.1, 0.25            # m: a curb line may stray this much from a straight line


def kind(rgb) -> str:
    r, g, b = (int(v) for v in rgb)
    spread = max(r, g, b) - min(r, g, b)
    if g > r + 18 and g > b + 18:
        return "green"
    if min(r, g, b) > 140 and spread < 45:
        return "light"
    if max(r, g, b) < 115 and spread < 35:
        return "dark"
    return "other"


class Picture:
    def __init__(self, path: Path, ext: dict, lat0: float, lon0: float):
        kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
        self.a = np.asarray(Image.open(path).convert("RGB"))
        self.x0, self.x1 = (ext["xmin"] - lon0) * kx, (ext["xmax"] - lon0) * kx
        self.y0, self.y1 = (ext["ymin"] - lat0) * ky, (ext["ymax"] - lat0) * ky

    def at(self, x: float, y: float):
        h, w, _ = self.a.shape
        u, v = int((x - self.x0) / (self.x1 - self.x0) * w), int((self.y1 - y) / (self.y1 - self.y0) * h)
        return kind(self.a[v, u]) if 0 <= u < w and 0 <= v < h else None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None, help="write the result JSON here")
    ap.add_argument("--share", default=None, help="a built campus (campus/, models/), e.g. from build_all.py's --work;"
                    " default: build/campus")
    a = ap.parse_args()
    global SHARE
    if a.share:
        SHARE = Path(a.share)
    tex = SHARE / "models/pnw_ground/materials/textures"
    if not (tex / "painted.json").exists():
        print("FAIL: no painted ground in the build (built with --ground-look photo, or not built)")
        return 1
    meta = json.loads((ROOT / "worlds_src/indiana/meta.json").read_text())
    route_pic = Picture(tex / "route.jpg", meta["route_img"]["ext"], meta["lat0"], meta["lon0"])
    campus_pic = Picture(tex / "aerial.jpg", meta.get("campus_img_15cm", meta["img"])["ext"], meta["lat0"], meta["lon0"])
    lv = np.load(SHARE / "campus/levels.npz")
    z, x0, y1, res = lv["z_mm"], float(lv["x0"]), float(lv["y1"]), float(lv["res"])
    curb = int(z.max())

    # 1. road level -> dark. Cells at least 1.5 m inside a car surface, so that edges do not count.
    car = z == 0
    inner = car.copy()
    for dr in range(-3, 4):
        for dc in range(-3, 4):
            inner &= np.roll(np.roll(car, dr, 0), dc, 1)
    cells = np.argwhere(inner)
    cells = cells[np.random.default_rng(1).choice(len(cells), min(20000, len(cells)), replace=False)]
    out = {"simulation_only": True, "road_level": {}}
    ok = True
    for name, pic, need in (("route picture (15 cm)", route_pic, CAR_DARK_ROUTE), ("campus picture (50 cm)", campus_pic, CAR_DARK_CAMPUS)):
        c = Counter(pic.at(x0 + (cc + .5) * res, y1 - (rr + .5) * res) for rr, cc in cells)
        c.pop(None, None)
        n = sum(c.values())
        share = {k: round(v / n, 3) for k, v in c.items()}
        passed = share.get("dark", 0) >= need and share.get("green", 0) <= 0.01
        ok &= passed
        out["road_level"][name] = {"samples": n, "share": share, "dark_needed": need, "pass": passed}

    # 2. the route on the raised level -> on concrete in the PHOTO. The painted picture draws every mapped
    #    walkway, so it cannot answer this; the painter keeps what the photo itself shows beside it
    #    (255 concrete, 128 cannot tell: shadow or under a roof, 0 something else).
    ev_route = Picture(tex / "route_photo_concrete.png", meta["route_img"]["ext"], meta["lat0"], meta["lon0"])
    ev_campus = Picture(tex / "aerial_photo_concrete.png", meta.get("campus_img_15cm", meta["img"])["ext"], meta["lat0"], meta["lon0"])

    def evidence(x, y):
        for pic in (ev_route, ev_campus):
            h, w, _ = pic.a.shape
            u, v = int((x - pic.x0) / (pic.x1 - pic.x0) * w), int((pic.y1 - y) / (pic.y1 - pic.y0) * h)
            if 0 <= u < w and 0 <= v < h:
                g = int(pic.a[v, u, 0])
                return "concrete" if g > 200 else "cannot tell" if g > 60 else "not concrete"
        return "cannot tell"
    wp = json.loads((SHARE / "campus/route_sulb_calumet.json").read_text())["waypoints"]
    pts = []
    for (xa, ya), (xb, yb) in zip(wp, wp[1:]):
        n = max(1, int(math.dist((xa, ya), (xb, yb)) / 0.5))
        pts += [(xa + (xb - xa) * i / n, ya + (yb - ya) * i / n) for i in range(n)]
    raised = [(x, y, evidence(x, y)) for x, y in pts if int(z[int((y1 - y) / res), int((x - x0) / res)]) == curb]
    # Calumet Hall was built after the photo was taken: south of the drive (y < -268) the photo shows the old car
    # park, which says nothing about today's walk. Those samples are listed below and left out of the share
    # (since 16 Dec, when the route's end moved to the corner door, D-025; until then they were counted and
    # the limit was 8 %).
    dated = [(x, y, e) for x, y, e in raised if y >= CALUMET_SITE_NORTH]
    share = {k: round(sum(e == k for _, _, e in dated) / max(1, len(dated)), 3) for k in ("concrete", "cannot tell", "not concrete")}
    runs, run = [], []
    for x, y, e in raised:
        if e == "not concrete":
            if run and math.dist((x, y), run[-1]) > 1.0:
                runs.append(run)
                run = []
            run.append((x, y))
    if run:
        runs.append(run)
    off = [{"from": [round(r[0][0], 1), round(r[0][1], 1)], "to": [round(r[-1][0], 1), round(r[-1][1], 1)],
            "length_m": round(0.5 * len(r), 1)} for r in runs if len(r) >= 4]
    for o in off:                                              # the hall was built after the photo was taken
        if o["from"][1] < CALUMET_SITE_NORTH and o["to"][1] < CALUMET_SITE_NORTH:
            o["note"] = "on the Calumet Hall site, which is a car park on the 2023 photo"
    passed = share["not concrete"] <= ROUTE_OFF
    ok &= passed
    out["route_on_raised_ground"] = {
        "samples": len(dated), "samples_on_the_calumet_hall_site_left_out": len(raised) - len(dated), "photo_shows": share, "not_concrete_allowed": ROUTE_OFF, "pass": passed,
        "off_the_concrete_m": round(sum(o["length_m"] for o in off), 1), "where": off,
        "meaning": "what the 2023 aerial photo shows under the route's line where the model has a walkway"}

    # 3. a lawn the model defines -> green (the Calumet Hall site, west of the apron)
    lawn = [(x, y) for x in np.arange(-155, -135, 1.0) for y in np.arange(-340, -272, 1.0)]
    green = sum((route_pic.at(x, y) or campus_pic.at(x, y)) == "green" for x, y in lawn) / len(lawn)
    passed = green >= LAWN_GREEN
    ok &= passed
    out["lawn"] = {"samples": len(lawn), "green_share": round(green, 3), "green_needed": LAWN_GREEN, "pass": passed}

    # 4. a diagonal is a diagonal: the two curb lines of the drive that runs south-west from the Student Union
    #    to the west car park (2023 aerial: straight, kerbs on both sides), read from the built curb mesh
    pts = []
    for line in (SHARE / "models/pnw_ground/meshes/curbs.obj").read_text().splitlines():
        if line.startswith("v "):
            x, y, zz = map(float, line.split()[1:])
            if -106 < x < -80 and -72 < y < -36 and zz < 0.01:
                pts.append((x, y))
    pts = np.array(pts)
    centre = pts.mean(0)
    along_dir = np.linalg.svd(pts - centre)[2][0]
    along, across = (pts - centre) @ along_dir, (pts - centre) @ np.array([-along_dir[1], along_dir[0]])
    sides = []
    for side in (across < 0, across > 0):
        keep = side & (np.abs(along) < 14)
        line_fit = np.polyfit(along[keep], across[keep], 1)
        off = across[keep] - np.polyval(line_fit, along[keep])
        sides.append({"points": int(keep.sum()), "rms_m": round(float(np.sqrt((off ** 2).mean())), 3),
                      "max_m": round(float(np.abs(off).max()), 3)})
    passed = all(s["rms_m"] <= STRAIGHT_RMS and s["max_m"] <= STRAIGHT_MAX for s in sides)
    ok &= passed
    out["diagonal_drive_curbs"] = {"sides": sides, "width_m": round(float(abs(np.median(across[across > 0]) - np.median(across[across < 0]))), 2),
                                   "rms_allowed_m": STRAIGHT_RMS, "max_allowed_m": STRAIGHT_MAX, "pass": passed,
                                   "meaning": "how far each curb line strays from a straight line over 28 m; the old 0.5 m grid gave a staircase"}

    # 5. a walkway's edges are two straight parallel lines: the walk from the Student Union's south-west corner
    #    to the dock court (pnw_hammond_extra.yaml, path_corrections), read across every half metre from where it leaves
    #    the triangle of paving in the drive's corner (6 m from the corner on the 2023 photo, 25 Dec 2026)
    (ax, ay), (bx, by) = (-66.5, -9.4), (-51.9, -34.2)
    length = math.hypot(bx - ax, by - ay)
    ux, uy = (bx - ax) / length, (by - ay) / length
    lefts, rights = [], []
    for t in np.arange(6.5, length - 3.0, 0.5):
        cx, cy = ax + ux * t, ay + uy * t
        if route_pic.at(cx, cy) != "light":
            continue
        edge = []
        for side in (-1, 1):
            d = 0.0
            while d < 4.0 and route_pic.at(cx - uy * side * (d + 0.05), cy + ux * side * (d + 0.05)) == "light":
                d += 0.05
            edge.append(d)
        lefts.append(edge[0])
        rights.append(edge[1])
    spread = round(float(max(np.std(lefts), np.std(rights))), 3) if len(lefts) > 10 else None
    passed = spread is not None and spread <= EDGE_SPREAD
    ok &= passed
    out["walkway_edges"] = {"walk": "Student Union south-west corner to the dock court", "sections": len(lefts),
                            "width_m": round(float(np.median(lefts) + np.median(rights)), 2) if lefts else None,
                            "edge_spread_m": spread, "allowed_m": EDGE_SPREAD, "pass": bool(passed),
                            "meaning": "standard deviation of each edge's distance from the walkway's line; a ragged edge is 0.3 m or more"}

    out["all_pass"] = bool(ok)
    text = json.dumps(out, indent=1)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
