#!/usr/bin/env python3
"""Path or grass? What the campus ground is at any place, and where the model's paths are not paths.

    python tools/unity_look/build_all.py   # needs a built campus (build/campus/, or give --share)
    python tools/campus_surface.py at -68,-150                  # what is here
    python tools/campus_surface.py trace route_trace.json       # metres a recorded drive spent on each surface
    python tools/campus_surface.py lines                        # walkway lines that run over lawn, longest first
    python tools/campus_surface.py lines --look /tmp/lawn       # ... with a picture of each
    python tools/campus_surface.py indoor                       # links through buildings: the ids to close in the route server

The simulator's ground has two heights: car surfaces, and everything else. The painted ground picture
(tools/campus_paint.py) also writes what each pixel is: lawn, pavement, car
surface, or paving at road level (`*_surface.png` beside the picture). This reads that map: 7.5 cm along the
route (x -150 to -30, y -335 to 35), 25 cm elsewhere.

`lines` is the review Jih asked for on 8 Dec ("find where some paths are not how human walkable is. like,
say, path and grass are merged"): every stretch of walkway line whose own middle is on lawn. Either the line
is beside its walk (`tools/campus_walk_fit.py`), or the walk is under trees or a roof and the photo could not
show it, or there is no walk there. The picture and this map come from the 2023 photo, not from a survey.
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
NAMES = {0: "lawn", 80: "pavement", 160: "car surface", 240: "paving at road level"}


def _protect(argv: list) -> list:
    return ["xy:" + a if re.fullmatch(r"-?\d+(\.\d+)?,-?\d+(\.\d+)?", a) else a for a in argv]


def _xy(s: str) -> tuple:
    x, y = s.removeprefix("xy:").split(",")
    return float(x), float(y)


DEFAULT_SHARE = ROOT / "build/campus"     # tools/unity_look/build_all.py's default --work


def find_share(arg=None):
    """A built campus (campus/ and models/): --share, else build_all.py's default work folder."""
    for p in ([Path(arg)] if arg else []) + [DEFAULT_SHARE]:
        if (p / "campus/levels.npz").exists():
            return p
    raise SystemExit("no built campus: run python tools/unity_look/build_all.py, or give --share <its --work>")


def _inside(x: float, y: float, poly: list) -> bool:
    n, c = len(poly), False
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i][:2], poly[(i + 1) % n][:2]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


class Surface:
    """`at(x, y)` -> "lawn" | "pavement" | "car surface" | "paving at road level" | "building" | None (off the map)."""

    def __init__(self, share: Path):
        meta = json.loads((SRC / "meta.json").read_text())
        lat0, lon0 = meta["lat0"], meta["lon0"]
        kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
        tex = share / "models/pnw_ground/materials/textures"
        self.maps = []                                    # the sharp one first
        for key, name in (("route_img", "route_surface.png"), ("img", "aerial_surface.png")):
            if key in meta and (tex / name).exists():
                # the painted campus picture covers the 15 cm photo's box since 18 Dec, not `img`'s (campus_paint.aerial_ext)
                e = meta.get("campus_img_15cm", meta["img"])["ext"] if key == "img" else meta[key]["ext"]
                self.maps.append((np.asarray(Image.open(tex / name)), (e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx,
                                  (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky))
        if not self.maps:
            raise SystemExit(f"no *_surface.png in {tex}: rebuild (python tools/unity_look/build_all.py)")
        truth = json.loads((share / "campus/truth.json").read_text())
        self.solid = [b["pts"] for b in truth.get("buildings", [])]
        self.open = [r["pts"] if isinstance(r, dict) else r for r in truth.get("roofed_areas", []) + truth.get("courtyards", [])]

    def at(self, x: float, y: float):
        if any(_inside(x, y, p) for p in self.solid) and not any(_inside(x, y, p) for p in self.open):
            return "building"                             # a solid block in the simulator: no way through
        for a, x0, x1, y0, y1 in self.maps:
            if x0 <= x < x1 and y0 < y <= y1:
                h, w = a.shape
                return NAMES.get(int(a[int((y1 - y) / (y1 - y0) * h), int((x - x0) / (x1 - x0) * w)]))
        return None

    def sharp(self, x: float, y: float) -> bool:
        a, x0, x1, y0, y1 = self.maps[0]
        return len(self.maps) > 1 and x0 <= x < x1 and y0 < y <= y1


def along(surface: Surface, points: list, step: float = 0.25) -> dict:
    """Metres of a polyline on each surface."""
    out = {}
    for p, q in zip(points[:-1], points[1:]):
        L = math.dist(p[:2], q[:2])
        n = max(1, int(round(L / step)))
        for k in range(n):
            t = (k + 0.5) / n
            s = surface.at(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) or "off the map"
            out[s] = out.get(s, 0.0) + L / n
    return {k: round(v, 1) for k, v in sorted(out.items(), key=lambda kv: -kv[1])}


def lines_over_lawn(share: Path, surface: Surface, reach: float = 0.6) -> list:
    """Every stretch of walkway line: metres whose middle (and `reach` either side) is lawn. Longest first."""
    graph = json.loads((share / "campus/pnw_hammond.geojson").read_text())
    seen, rows = set(), []
    for f in graph["features"]:
        if f["geometry"]["type"] != "MultiLineString" or f["properties"]["startid"] > f["properties"]["endid"]:
            continue
        for ln in f["geometry"]["coordinates"]:
            for a, b in zip(ln[:-1], ln[1:]):
                key = tuple(sorted(((round(a[0], 1), round(a[1], 1)), (round(b[0], 1), round(b[1], 1)))))
                L = math.dist(a, b)
                if key in seen or L < 1.0:
                    continue
                seen.add(key)
                nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
                lawn, runs, run, total, indoors = 0.0, [], 0.0, 0.0, 0.0
                for t in np.arange(0.25, L, 0.5):
                    x, y = a[0] + (b[0] - a[0]) * t / L, a[1] + (b[1] - a[1]) * t / L
                    kinds = [surface.at(x + nx * d, y + ny * d) for d in (-reach, 0.0, reach)]
                    if kinds[1] is None:
                        continue
                    total += 0.5
                    if kinds[1] == "building":
                        indoors += 0.5
                    if all(k == "lawn" for k in kinds):
                        lawn += 0.5
                        run += 0.5
                    else:
                        if run:
                            runs.append(run)
                        run = 0.0
                if run:
                    runs.append(run)
                if total:
                    rows.append({"from": [round(v, 1) for v in a], "to": [round(v, 1) for v in b], "length_m": round(L, 1),
                                 "lawn_m": lawn, "longest_run_m": max(runs, default=0.0), "inside_a_building_m": indoors,
                                 "sharp_photo": surface.sharp((a[0] + b[0]) / 2, (a[1] + b[1]) / 2),
                                 "indoor_link": bool(f["properties"]["metadata"].get("indoor")),
                                 "name": f["properties"]["metadata"].get("name")})
    return sorted(rows, key=lambda r: -r["lawn_m"])


def indoor_links(share: Path) -> dict:
    """The links of the route graph marked `indoor` (tools/gen_campus.py): through a building, never driven.
    `closed_edges` is ready for nav2_msgs/srv/DynamicEdges (both directions of every link)."""
    graph = json.loads((share / "campus/pnw_hammond.geojson").read_text())
    ind = [f for f in graph["features"] if f["geometry"]["type"] == "MultiLineString"
           and f["properties"]["metadata"].get("indoor")]
    one_way = [f for f in ind if f["properties"]["startid"] < f["properties"]["endid"]]
    return {"closed_edges": sorted(f["properties"]["id"] for f in ind), "links": len(one_way),
            "length_m": round(sum(f["properties"]["metadata"]["length_m"] for f in one_way), 1),
            "well_inside_m": round(sum(f["properties"]["metadata"]["indoor_m"] for f in one_way), 1),
            "list": [{"edges": sorted(g["properties"]["id"] for g in ind
                                      if {g["properties"]["startid"], g["properties"]["endid"]}
                                      == {f["properties"]["startid"], f["properties"]["endid"]}),
                      "name": f["properties"]["metadata"].get("name"), "length_m": f["properties"]["metadata"]["length_m"],
                      "well_inside_m": f["properties"]["metadata"]["indoor_m"],
                      "from": f["geometry"]["coordinates"][0][0], "to": f["geometry"]["coordinates"][0][-1]} for f in one_way]}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=["at", "trace", "lines", "indoor"])
    ap.add_argument("arg", nargs="?", help="x,y for `at`; a trace JSON ([[x, y], ...], e.g. from tests/campus_route_drive.py at the tag gazebo-final) for `trace`")
    ap.add_argument("--share", default=None)
    ap.add_argument("--min", type=float, default=3.0, help="lines: list stretches with at least this many metres on lawn")
    ap.add_argument("--look", default=None, help="lines: write a picture of each listed stretch here")
    ap.add_argument("--json", default=None)
    a = ap.parse_args(_protect(sys.argv[1:]))
    share = find_share(a.share)
    if a.what == "indoor":
        res = indoor_links(share)
        print(json.dumps(res, indent=1))
        if a.json:
            Path(a.json).write_text(json.dumps(res, indent=1))
        return 0
    s = Surface(share)
    if a.what == "at":
        x, y = _xy(a.arg)
        print(f"({x}, {y}): {s.at(x, y) or 'off the map'}" + ("" if s.sharp(x, y) else "  (from the 25 cm picture)"))
    elif a.what == "trace":
        d = json.loads(Path(a.arg).read_text())
        res = along(s, [(p[1], p[2]) for p in d["trace"]])
        print(json.dumps({"simulation_only": True, "metres_driven_on": res}, indent=1))
    else:
        rows = lines_over_lawn(share, s)
        tot = sum(r["length_m"] for r in rows)
        lawn = sum(r["lawn_m"] for r in rows)
        sharp = [r for r in rows if r["sharp_photo"]]
        print(f"{len(rows)} stretches of walkway line, {tot:.0f} m; {lawn:.0f} m of them with lawn under the line and "
              f"{0.6:.1f} m either side. On the 15 cm route picture: {sum(r['lawn_m'] for r in sharp):.0f} m of "
              f"{sum(r['length_m'] for r in sharp):.0f} m.")
        inside = sorted((r for r in rows if r["inside_a_building_m"] >= a.min), key=lambda r: -r["inside_a_building_m"])
        print(f"Inside a building (a solid block in the simulator, an indoor way in reality): "
              f"{sum(r['inside_a_building_m'] for r in rows):.0f} m on {len(inside)} stretches of {a.min:.0f} m or more:")
        for r in inside:
            print(f"  indoors {r['inside_a_building_m']:5.1f} m of {r['length_m']:5.1f}  {r['from']} -> {r['to']}  {r['name'] or ''}"
                  + ("  [indoor link: the planner leaves it out]" if r["indoor_link"] else "  [NOT marked: a line or an outline in the wrong place?]"))
        print("Lawn under the line:")
        listed = [r for r in rows if r["lawn_m"] >= a.min]
        for r in listed:
            print(f"  lawn {r['lawn_m']:5.1f} m of {r['length_m']:5.1f} (longest run {r['longest_run_m']:4.1f})  "
                  f"{r['from']} -> {r['to']}  {'15 cm' if r['sharp_photo'] else '25 cm'}  {r['name'] or ''}")
        if a.json:
            Path(a.json).write_text(json.dumps({"total_m": round(tot, 1), "lawn_m": round(lawn, 1), "stretches": rows}, indent=1))
        if a.look:
            out = Path(a.look)
            out.mkdir(parents=True, exist_ok=True)
            meta = json.loads((SRC / "meta.json").read_text())
            photo = Image.open(SRC / meta["route_img"]["file"]).convert("RGB")
            _, x0, x1, y0, y1 = s.maps[0]
            sx, sy = photo.width / (x1 - x0), photo.height / (y1 - y0)
            for k, r in enumerate(r for r in listed if r["sharp_photo"]):
                (ax, ay), (bx, by) = r["from"], r["to"]
                u0, u1, v0, v1 = min(ax, bx) - 7, max(ax, bx) + 7, min(ay, by) - 7, max(ay, by) + 7
                z = 14.0
                im = photo.crop((int((u0 - x0) * sx), int((y1 - v1) * sy), int((u1 - x0) * sx), int((y1 - v0) * sy)))
                im = im.resize((int((u1 - u0) * z), int((v1 - v0) * z)), Image.LANCZOS)
                d = ImageDraw.Draw(im)
                d.line([((ax - u0) * z, (v1 - ay) * z), ((bx - u0) * z, (v1 - by) * z)], fill=(255, 40, 40), width=1)
                d.text((6, 4), f"{r['from']} -> {r['to']}: {r['lawn_m']} m on lawn", fill=(255, 255, 0))
                im.save(out / f"lawn_{k:02d}.jpg", quality=86)
            print(f"pictures in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
