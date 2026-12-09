#!/usr/bin/env python3
"""Walk the route from above: the 2023 aerial photo beside the painted ground, tile by tile, with the model's
lines drawn on both. The quickest way to see a walkway line that is not on its walkway, a car-surface edge
with teeth, or a ramp in the wrong place.

    source install/setup.bash          # needs a built campus
    python tools/campus_tiles.py --out /tmp/tiles                 # 8 tiles along SULB -> Calumet Hall
    python tools/campus_tiles.py --at -66,7 --size 30,22 --px 30 --out /tmp/tiles     # one close-up

Left: the photo (IndianaMap 2023, 15 cm, CC0). Right: what the simulator paints. On both: the walkway graph
(blue), the route (red), curb ramps (magenta, drawn from bottom to top), the model's curb line (yellow dots)
and a 10 m grid in campus metres. The tiles are for looking at; do not commit them outside a report.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "worlds_src" / "indiana"


def _protect_points(argv: list) -> list:
    """argparse takes "-72,-261.2" for an option. Mark every x,y pair so that it reads as a value."""
    return ["xy:" + a if re.fullmatch(r"-?\d+(\.\d+)?,-?\d+(\.\d+)?", a) else a for a in argv]


def _xy(s: str) -> tuple:
    x, y = s.removeprefix("xy:").split(",")
    return float(x), float(y)


def find_share(arg):
    for p in ([Path(arg)] if arg else []) + [ROOT / "install/cart_gazebo/share/cart_gazebo", ROOT / "build/cart_gazebo"]:
        if (p / "campus/levels.npz").exists():
            return p
    raise SystemExit("no built campus: run colcon build, or give --share <.../share/cart_gazebo>")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--share", default=None)
    ap.add_argument("--at", default=None, help="x,y: one tile centred here instead of the route's tiles")
    ap.add_argument("--size", default="64,46", help="tile width,height in metres")
    ap.add_argument("--px", type=float, default=12.0, help="pixels per metre")
    ap.add_argument("--plain", action="store_true", help="no lines: just the photo beside the paint")
    a = ap.parse_args(_protect_points(sys.argv[1:]))
    share = find_share(a.share)
    meta = json.loads((SRC / "meta.json").read_text())
    lat0, lon0 = meta["lat0"], meta["lon0"]
    kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
    e = meta["route_img"]["ext"]
    X0, X1, Y0, Y1 = (e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx, (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky
    photo = Image.open(SRC / meta["route_img"]["file"]).convert("RGB")
    paint = Image.open(share / "models/pnw_ground/materials/textures/route.jpg").convert("RGB")
    route = json.loads((share / "campus/route_sulb_calumet.json").read_text())["waypoints"]
    graph = json.loads((share / "campus/pnw_hammond.geojson").read_text())
    ramps = json.loads((share / "campus/truth.json").read_text())["ground"]["ramps"]
    lv = np.load(share / "campus/levels.npz")
    raised, gx0, gy1, res = lv["raised"], float(lv["x0"]), float(lv["y1"]), float(lv["res"])
    lines = [ln for f in graph["features"] if f["geometry"]["type"] == "MultiLineString"
             and f["properties"]["startid"] < f["properties"]["endid"] for ln in f["geometry"]["coordinates"]]
    w, h = _xy(a.size)
    if a.at:
        cx, cy = _xy(a.at)
        tiles = [(f"at_{cx:.0f}_{cy:.0f}", cx, cy)]
    else:                                   # tiles centred on the route, one every tile height less 8 m of overlap
        tiles, carry, every = [], 0.0, max(10.0, min(w, h) - 8.0)
        for p, q in zip(route[:-1], route[1:]):
            L = math.dist(p, q)
            d = carry
            while d < L:
                tiles.append((f"t{len(tiles) + 1}", p[0] + (q[0] - p[0]) * d / L, p[1] + (q[1] - p[1]) * d / L))
                d += every
            carry = d - L
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, cx, cy in tiles:
        x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2
        P = lambda p: ((p[0] - x0) * a.px, (y1 - p[1]) * a.px)  # noqa: E731
        halves = []
        for im in (photo, paint):
            W, H = im.size
            box = ((x0 - X0) / (X1 - X0) * W, (Y1 - y1) / (Y1 - Y0) * H, (x1 - X0) / (X1 - X0) * W, (Y1 - y0) / (Y1 - Y0) * H)
            t = im.crop(tuple(int(round(v)) for v in box)).resize((int(w * a.px), int(h * a.px)), Image.BICUBIC)
            d = ImageDraw.Draw(t, "RGBA")
            if not a.plain:
                for ln in lines:
                    if any(x0 - 5 < p[0] < x1 + 5 and y0 - 5 < p[1] < y1 + 5 for p in ln):
                        d.line([P(p) for p in ln], fill=(40, 90, 255, 170), width=2)
                d.line([P(p) for p in route], fill=(255, 40, 40, 200), width=2)
                for rp in ramps:
                    b, u = rp["bottom"], rp["uphill"]
                    if x0 < b[0] < x1 and y0 < b[1] < y1:
                        d.line([P(b), P((b[0] + u[0] * rp["length_m"], b[1] + u[1] * rp["length_m"]))], fill=(255, 0, 255, 255), width=5)
                c0, r0 = int((x0 - gx0) / res), int((gy1 - y1) / res)
                sub = raised[r0:int((gy1 - y0) / res) + 1, c0:int((x1 - gx0) / res) + 1].astype(float) >= 0.5
                edge = np.zeros_like(sub)
                edge[:-1, :] |= sub[:-1, :] != sub[1:, :]
                edge[:, :-1] |= sub[:, :-1] != sub[:, 1:]
                for r, c in zip(*np.where(edge)):
                    px, py = P((gx0 + (c0 + c + 1) * res, gy1 - (r0 + r + 1) * res))
                    d.ellipse([px - 1.5, py - 1.5, px + 1.5, py + 1.5], fill=(255, 230, 0, 220))
            step = 10 if w > 30 else 2
            for gx in range(int(math.ceil(x0 / step) * step), int(x1) + 1, step):
                d.line([P((gx, y0)), P((gx, y1))], fill=(255, 255, 255, 45), width=1)
                d.text((P((gx, y1))[0] + 2, 2), str(gx), fill=(255, 255, 255, 255))
            for gy in range(int(math.ceil(y0 / step) * step), int(y1) + 1, step):
                d.line([P((x0, gy)), P((x1, gy))], fill=(255, 255, 255, 45), width=1)
                d.text((2, P((x0, gy))[1] + 2), str(gy), fill=(255, 255, 255, 255))
            halves.append(t)
        s = Image.new("RGB", (halves[0].width * 2 + 8, halves[0].height), (255, 255, 255))
        s.paste(halves[0], (0, 0))
        s.paste(halves[1], (halves[0].width + 8, 0))
        s.save(out / f"{name}.jpg", quality=84)
        print(f"{name}: centre ({cx:.0f}, {cy:.0f}) -> {out / (name + '.jpg')}")


if __name__ == "__main__":
    main()
