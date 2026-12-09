#!/usr/bin/env python3
"""Plan a walk round the campus in Google Street View, and say what the simulator has at every stop.

Street View is for LOOKING (rules: .claude/skills/street-view-survey/SKILL.md): this tool makes no request to
Google and saves no picture. It turns campus metres into panorama links, a panorama link back into campus
metres, and reads the built campus to tell you what to compare against.

    python tools/street_view_walk.py route --every 25                 # stops along SULB -> Calumet Hall
    python tools/street_view_walk.py path -72,-76 -90,-124 --every 15 # stops along any line of points
    python tools/street_view_walk.py at -105,-262 --towards -105,-275 # one stop
    python tools/street_view_walk.py where "<a Google Maps link>"     # where a panorama stands, campus metres
    python tools/street_view_walk.py route --every 25 --views views.json   # the same stops for campus_snapshot.py
    python tools/street_view_walk.py route --every 25 --rows rows.yaml     # empty survey rows to fill in

For each stop it prints the link and `model_says`: the level under the stop, what lies ahead (a step down or
up, a ramp), and how far to the left and right the ground changes level. That is the question to answer from
the picture: is there really a car surface there, is its edge a curb or flush, is there a ramp.
Needs a built campus for `model_says` (`colcon build`, or `--campus <dir with levels.npz>`); without one it
prints the links only. Positions are campus metres: x east, y north (worlds_src/indiana/meta.json).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
META = json.loads((ROOT / "worlds_src/indiana/meta.json").read_text())
LAT0, LON0 = META["lat0"], META["lon0"]
KX, KY = math.cos(math.radians(LAT0)) * 111320.0, 110574.0
EYE = 2.0            # camera height for the matching simulator views, m (the 2011 path camera stood about this high)


def _protect_points(argv: list) -> list:
    """argparse takes "-72,-261.2" for an option. Mark every x,y pair so that it reads as a value."""
    return ["xy:" + a if re.fullmatch(r"-?\d+(\.\d+)?,-?\d+(\.\d+)?", a) else a for a in argv]


def _xy(s: str) -> tuple:
    x, y = s.removeprefix("xy:").split(",")
    return float(x), float(y)


def latlon(x: float, y: float) -> tuple:
    return LAT0 + y / KY, LON0 + x / KX


def campus(lat: float, lon: float) -> tuple:
    return (lon - LON0) * KX, (lat - LAT0) * KY


def link(x: float, y: float, heading_deg: float, pitch: float = 0.0, fov: int = 90) -> str:
    """heading_deg is a compass bearing (0 north, 90 east), as Google wants it."""
    la, lo = latlon(x, y)
    return (f"https://www.google.com/maps/@?api=1&map_action=pano&viewpoint={la:.7f},{lo:.7f}"
            f"&heading={heading_deg:.0f}&pitch={pitch:.0f}&fov={fov}")


def bearing(dx: float, dy: float) -> float:
    return math.degrees(math.atan2(dx, dy)) % 360.0


def where(url: str) -> dict:
    """Camera position (and heading, if the link has one) of a Google Maps panorama link, in campus metres."""
    m = re.search(r"@(-?\d+\.\d+),(-?\d+\.\d+)", url) or re.search(r"viewpoint=(-?\d+\.\d+),(-?\d+\.\d+)", url)
    if not m:
        raise SystemExit("no latitude,longitude in that link")
    x, y = campus(float(m.group(1)), float(m.group(2)))
    h = re.search(r",(\d+(?:\.\d+)?)h[,/]", url) or re.search(r"heading=(-?\d+(?:\.\d+)?)", url)
    return {"at": [round(x, 1), round(y, 1)], "heading_deg": round(float(h.group(1))) if h else None,
            "is_a_panorama": "!1e1" in url or "map_action=pano" in url or bool(re.search(r",\d+(\.\d+)?h,", url))}


def stops_along(pts: list, every: float) -> list:
    """[(x, y, bearing)] every `every` metres along a line of points, the last point included."""
    out, carry = [], 0.0
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b)
        if L < 1e-6:
            continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        d = carry
        while d < L:
            out.append((a[0] + ux * d, a[1] + uy * d, bearing(ux, uy)))
            d += every
        carry = d - L
    a, b = pts[-2], pts[-1]
    out.append((b[0], b[1], bearing(b[0] - a[0], b[1] - a[1])))
    return out


class Campus:
    """The built ground: its two levels (levels.npz of a build) and its curb ramps (truth.json)."""

    def __init__(self, folder: Path):
        import numpy as np
        d = np.load(folder / "levels.npz")
        self.z = d["z_mm"].astype(float) / 1000.0
        self.x0, self.y1, self.res = float(d["x0"]), float(d["y1"]), float(d["res"])
        self.top = float(self.z.max())
        truth = folder / "truth.json"
        self.ramps = json.loads(truth.read_text())["ground"]["ramps"] if truth.exists() else []

    def h(self, x: float, y: float):
        c, r = int((x - self.x0) / self.res), int((self.y1 - y) / self.res)
        if 0 <= r < self.z.shape[0] and 0 <= c < self.z.shape[1]:
            return float(self.z[r, c])
        return None

    def on_ramp(self, x: float, y: float) -> bool:
        for rp in self.ramps:
            (bx, by), (ux, uy) = rp["bottom"], rp["uphill"]
            along = (x - bx) * ux + (y - by) * uy
            across = -(x - bx) * uy + (y - by) * ux
            if -0.1 <= along <= rp["length_m"] + 0.1 and abs(across) <= rp["width_m"] / 2:
                return True
        return False

    def kind(self, x: float, y: float) -> str:
        h = self.h(x, y)
        if h is None:
            return "off the map"
        if self.on_ramp(x, y):
            return "ramp"
        return "road level" if h < self.top / 2 else "raised"

    def scan(self, x: float, y: float, brg: float, reach: float) -> str:
        """What the ground does along a compass bearing from (x, y)."""
        ux, uy = math.sin(math.radians(brg)), math.cos(math.radians(brg))
        here, d, out = self.kind(x, y), 0.25, []
        while d <= reach and len(out) < 3:
            k = self.kind(x + ux * d, y + uy * d)
            if k != here:
                if k == "ramp":
                    out.append(f"a ramp from {d:.1f} m")
                elif here == "ramp":
                    k = self.kind(x + ux * (d + 0.5), y + uy * (d + 0.5))     # past the half cell at the ramp's end
                    out.append(f"to {d:.1f} m, then {k}")
                else:
                    out.append(f"a curb at {d:.1f} m ({here} -> {k})")
                here = k
            d += 0.25
        return "; ".join(out) if out else f"no change of level within {reach:.0f} m"

    def says(self, x: float, y: float, brg: float) -> str:
        on = {"road level": "on road-level ground", "raised": "on raised ground", "ramp": "on a ramp"}.get(self.kind(x, y), "off the map")
        return (f"stands {on}. Ahead: {self.scan(x, y, brg, 25)}. "
                f"Left: {self.scan(x, y, brg - 90, 8)}. Right: {self.scan(x, y, brg + 90, 8)}.")


def find_campus(arg):
    for p in ([Path(arg)] if arg else []) + [ROOT / "install/cart_gazebo/share/cart_gazebo/campus", ROOT / "build/cart_gazebo/campus"]:
        if (p / "levels.npz").exists():
            return p
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("route", "path", "at"):
        p = sub.add_parser(name)
        if name == "path":
            p.add_argument("points", nargs="+", help="x,y x,y ... in campus metres")
        if name == "at":
            p.add_argument("point", help="x,y")
            p.add_argument("--towards", default=None, help="x,y to look at")
            p.add_argument("--heading", type=float, default=0.0, help="compass bearing, if no --towards")
        p.add_argument("--every", type=float, default=25.0, help="metres between stops")
        p.add_argument("--campus", default=None, help="folder with levels.npz and the route file (default: the build)")
        p.add_argument("--views", default=None, help="write the same stops as views for tools/campus_snapshot.py")
        p.add_argument("--rows", default=None, help="write empty survey rows (YAML) to fill in while looking")
        p.add_argument("--prefix", default="sw", help="id prefix of the stops")
    w = sub.add_parser("where")
    w.add_argument("url")
    a = ap.parse_args(_protect_points(sys.argv[1:]))
    if a.cmd == "where":
        print(json.dumps(where(a.url)))
        return
    folder = find_campus(a.campus)
    xy = _xy
    if a.cmd == "route":
        if not folder or not (folder / "route_sulb_calumet.json").exists():
            sys.exit("no built route: run colcon build, or give --campus <folder>")
        stops = stops_along(json.loads((folder / "route_sulb_calumet.json").read_text())["waypoints"], a.every)
    elif a.cmd == "path":
        stops = stops_along([xy(p) for p in a.points], a.every)
    else:
        x, y = xy(a.point)
        t = xy(a.towards) if a.towards else None
        stops = [(x, y, bearing(t[0] - x, t[1] - y) if t else a.heading)]
    model = Campus(folder) if folder else None
    rows, views = [], {}
    for i, (x, y, brg) in enumerate(stops, 1):
        sid = f"{a.prefix}-{i:02d}"
        says = model.says(x, y, brg) if model else "no built campus found: run colcon build"
        rows.append({"id": sid, "at": [round(x, 1), round(y, 1)], "heading_deg": round(brg), "link": link(x, y, brg, -5),
                     "model_says": says})
        yaw = math.radians(90.0 - brg)                       # compass bearing -> simulator yaw (0 = east)
        views[sid.replace("-", "_")] = [f"{x:.1f} {y:.1f} {(model.h(x, y) or 0.0) + EYE if model else EYE:.2f} 0 0.09 {yaw:.3f}", 1.4]
        print(f"{sid}  at ({x:.1f}, {y:.1f}) looking {brg:.0f} deg\n  {rows[-1]['link']}\n  model: {says}\n")
    if a.views:
        Path(a.views).write_text(json.dumps(views, indent=1))
        print("wrote", a.views, "- python tools/campus_snapshot.py --world <world> --views-json", a.views)
    if a.rows:
        with open(a.rows, "w") as fh:
            fh.write("# Street View walk, rows to fill in. Our own words only; no picture is saved. Rules:\n"
                     "# .claude/skills/street-view-survey/SKILL.md. Delete the `link` lines before committing.\n")
            for r in rows:
                fh.write(f"- id: {r['id']}\n  at: {r['at']}\n  heading_deg: {r['heading_deg']}\n  link: {r['link']}\n"
                         f"  pano_from: null          # python tools/street_view_walk.py where \"<the link the page ends up at>\"\n"
                         f"  captured: null           # the month Google shows\n  coverage: null           # good | far | none\n"
                         f"  surface: null            # concrete walk | asphalt | pavers | lawn | ...\n"
                         f"  edge_left: null          # full_curb | low | flush | none | unclear\n  edge_right: null\n"
                         f"  ramp: null               # yes | no | unclear\n  notes: \"\"\n"
                         f"  model_says: \"{r['model_says']}\"\n  verdict: null            # agrees | disagrees | cannot_tell\n"
                         f"  action: null\n")
        print("wrote", a.rows)


if __name__ == "__main__":
    main()
