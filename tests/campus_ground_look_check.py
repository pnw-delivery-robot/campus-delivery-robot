#!/usr/bin/env python3
"""The campus ground must be readable: car surfaces dark, walkways light, lawns green. No simulator.

The ground picture is painted by tools/campus_paint.py when the campus world is built. This reads the built
picture back and compares it with the ground the cart actually drives on (campus/levels.npz):

  * where the ground is at road level, the picture is dark (painted lines excepted);
  * where the delivery route runs on the raised level, the picture is light. Where it is green instead, the
    map's walkway line runs along the edge of, or beside, the concrete on the aerial photo: those stretches
    are listed, they are places where the modelled walkway is not quite where the real one is;
  * a lawn the model itself defines (the Calumet Hall site patch) is green.

It checks looks against levels. It says nothing about whether the levels are right. Simulation only.

    colcon build --packages-select cart_gazebo && python tests/campus_ground_look_check.py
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
SHARE = ROOT / "install/cart_gazebo/share/cart_gazebo"
CAR_DARK_ROUTE, CAR_DARK_CAMPUS = 0.93, 0.80     # share of road-level ground that must be dark (15 cm, 50 cm picture)
ROUTE_LIGHT = 0.80                                # share of the raised part of the route that must be light
LAWN_GREEN = 0.95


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
    a = ap.parse_args()
    tex = SHARE / "models/pnw_ground/materials/textures"
    if not (tex / "painted.json").exists():
        print("FAIL: no painted ground in the build (built with --ground-look photo, or not built)")
        return 1
    meta = json.loads((ROOT / "worlds_src/indiana/meta.json").read_text())
    route_pic = Picture(tex / "route.jpg", meta["route_img"]["ext"], meta["lat0"], meta["lon0"])
    campus_pic = Picture(tex / "aerial.jpg", meta["img"]["ext"], meta["lat0"], meta["lon0"])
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

    # 2. the route on the raised level -> light
    wp = json.loads((SHARE / "campus/route_sulb_calumet.json").read_text())["waypoints"]
    pts = []
    for (xa, ya), (xb, yb) in zip(wp, wp[1:]):
        n = max(1, int(math.dist((xa, ya), (xb, yb)) / 0.5))
        pts += [(xa + (xb - xa) * i / n, ya + (yb - ya) * i / n) for i in range(n)]
    raised = [(x, y, route_pic.at(x, y) or campus_pic.at(x, y)) for x, y in pts
              if int(z[int((y1 - y) / res), int((x - x0) / res)]) == curb]
    light = sum(k == "light" for _, _, k in raised) / max(1, len(raised))
    runs, run = [], []
    for x, y, k in raised:
        if k != "light":
            if run and math.dist((x, y), run[-1]) > 1.0:
                runs.append(run)
                run = []
            run.append((x, y))
    if run:
        runs.append(run)
    off = [{"from": [round(r[0][0], 1), round(r[0][1], 1)], "to": [round(r[-1][0], 1), round(r[-1][1], 1)],
            "length_m": round(0.5 * len(r), 1)} for r in runs if len(r) >= 4]
    passed = light >= ROUTE_LIGHT
    ok &= passed
    out["route_on_raised_ground"] = {
        "samples": len(raised), "light_share": round(light, 3), "light_needed": ROUTE_LIGHT, "pass": passed,
        "not_on_painted_walkway_m": round(sum(o["length_m"] for o in off), 1), "where": off,
        "meaning": "here the route's line runs along the edge of, or beside, the concrete seen on the aerial photo"}

    # 3. a lawn the model defines -> green (the Calumet Hall site, west of the apron)
    lawn = [(x, y) for x in np.arange(-155, -135, 1.0) for y in np.arange(-340, -272, 1.0)]
    green = sum((route_pic.at(x, y) or campus_pic.at(x, y)) == "green" for x, y in lawn) / len(lawn)
    passed = green >= LAWN_GREEN
    ok &= passed
    out["lawn"] = {"samples": len(lawn), "green_share": round(green, 3), "green_needed": LAWN_GREEN, "pass": passed}

    out["all_pass"] = bool(ok)
    text = json.dumps(out, indent=1)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
