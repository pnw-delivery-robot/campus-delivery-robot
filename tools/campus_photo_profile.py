#!/usr/bin/env python3
"""Where is this edge? The brightness of the 2023 aerial photo across it, as numbers.

    python tools/campus_photo_profile.py x -67,-57 --over -192,-222     # across the car park's kerb, going east
    python tools/campus_photo_profile.py y -146,-153 --over -63.5,-60   # across an access aisle, going south
    python tools/campus_photo_profile.py x -67,-57 --over -192,-222 --json out.json --name "kerb, south part"

First argument: the direction the profile runs in (x or y) and its two ends. `--over`: the stretch of the
other coordinate it is taken over; each value is the MEDIAN brightness over that stretch, so a parked car, a
painted line or a tree's shadow on part of it does not move the result. Prints the profile and its edges: the
places where brightness changes by more than `--jump` within 0.3 m, each with what lies on either side.

Concrete in the sun is about 190 to 205, asphalt 95 to 120, lawn in early spring 90 to 115 (brownish: use
`--colour` to see it), a kerb's top 145 to 175, a shadow 60 to 90. The photo is IndianaMap 2023, CC0, 15 cm
across and 20 cm along north-south; an edge read this way is good to about 0.2 m. Read edges and widths with
this, not by eye: on 4 Dec a walk read by eye was written down 0.7 m too wide. Only the route picture
(x -150 to -30, y -335 to 35). The photo shows colour, not height: `tools/campus_edge_step.py` says whether an
edge is a curb.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "worlds_src" / "indiana"


def _protect(argv: list) -> list:
    """argparse takes "-67,-57" for an option. Mark every a,b pair so that it reads as a value."""
    return ["ab:" + a if re.fullmatch(r"-?\d+(\.\d+)?,-?\d+(\.\d+)?", a) else a for a in argv]


def _ab(s: str) -> tuple:
    a, b = s.removeprefix("ab:").split(",")
    return float(a), float(b)


class Photo:
    def __init__(self):
        meta = json.loads((SRC / "meta.json").read_text())
        lat0, lon0 = meta["lat0"], meta["lon0"]
        kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
        e = meta["route_img"]["ext"]
        self.x0, self.x1 = (e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx
        self.y0, self.y1 = (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky
        self.rgb = np.asarray(Image.open(SRC / meta["route_img"]["file"]).convert("RGB")).astype(float)
        self.H, self.W, _ = self.rgb.shape

    def at(self, x: float, y: float) -> np.ndarray:
        if not (self.x0 <= x < self.x1 and self.y0 < y <= self.y1):
            raise SystemExit(f"({x:.1f}, {y:.1f}) is outside the route picture (x {self.x0:.0f} to {self.x1:.0f}, "
                             f"y {self.y0:.0f} to {self.y1:.0f})")
        return self.rgb[int((self.y1 - y) / (self.y1 - self.y0) * self.H), int((x - self.x0) / (self.x1 - self.x0) * self.W)]


def profile(photo: Photo, along: str, a: float, b: float, over: tuple, step: float = 0.1):
    """[(coordinate, median brightness, median red minus blue)] from a to b."""
    lo, hi = sorted(over)
    others = np.arange(lo, hi + 1e-6, 0.15)
    out = []
    for c in np.arange(a, b + (step if b > a else -step) / 2, step if b > a else -step):
        px = np.array([photo.at(c, o) if along == "x" else photo.at(o, c) for o in others])
        out.append((float(c), float(np.median(px.mean(1))), float(np.median(px[:, 0] - px[:, 2]))))
    return out


def edges(prof: list, jump: float = 35.0, span: float = 0.3) -> list:
    """[(where brightness passes half way, brightness before, after, red minus blue before, after)] for every
    change of more than `jump` within `span` metres."""
    c = np.array([p[0] for p in prof])
    v = np.array([p[1] for p in prof])
    n = max(1, int(round(span / abs(c[1] - c[0]))))
    d = np.abs(v[n:] - v[:-n])
    out, i = [], 0
    while i < len(d):
        if d[i] <= jump:
            i += 1
            continue
        j = i
        while j + 1 < len(d) and d[j + 1] > jump:
            j += 1
        first, last = max(0, i - 1), min(len(v) - 1, j + n + 1)     # the level on either side of the change
        mid = (v[first] + v[last]) / 2
        cross = min(range(i, min(len(v) - 1, j + n) + 1), key=lambda q: abs(v[q] - mid))
        out.append((float(c[cross]), float(v[first]), float(v[last]), float(prof[first][2]), float(prof[last][2])))
        i = j + n + 1
    return out


def kind(v: float, red_blue: float = 0.0) -> str:
    if v >= 180:
        return "concrete or paint"
    if v >= 135:
        return "kerb top, worn paint or a mix"
    if red_blue >= 15:
        return "lawn or bare soil"
    return "shadow" if v < 85 else "asphalt"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("along", choices=["x", "y"], help="the coordinate the profile runs along")
    ap.add_argument("ends", help="from,to along that coordinate, campus metres")
    ap.add_argument("--over", required=True, help="from,to of the other coordinate: the stretch the median is taken over")
    ap.add_argument("--step", type=float, default=0.1)
    ap.add_argument("--jump", type=float, default=35.0, help="a change of brightness this large within 0.3 m is an edge")
    ap.add_argument("--colour", action="store_true", help="also print red minus blue (lawn is 15 or more, asphalt about 11, concrete under 6)")
    ap.add_argument("--json", default=None, help="append this reading to a JSON file (for a report)")
    ap.add_argument("--name", default=None)
    a = ap.parse_args(_protect(sys.argv[1:]))
    photo = Photo()
    c0, c1 = _ab(a.ends)
    prof = profile(photo, a.along, c0, c1, _ab(a.over), a.step)
    es = edges(prof, a.jump)
    other = "y" if a.along == "x" else "x"
    print(f"{a.name + ': ' if a.name else ''}brightness along {a.along} from {c0} to {c1}, median over {other} {a.over.removeprefix('ab:')}")
    every = max(1, int(round(0.2 / a.step)))
    print(" ".join(f"{c:.1f}:{v:.0f}" + (f"({rb:+.0f})" if a.colour else "") for c, v, rb in prof[::every]))
    rows = []
    for c, before, after, rb0, rb1 in es:
        rows.append({"at": round(c, 2), "from": kind(before, rb0), "to": kind(after, rb1), "brightness": [round(before), round(after)]})
        print(f"  edge at {a.along} = {c:.2f}: {kind(before, rb0)} ({before:.0f}) -> {kind(after, rb1)} ({after:.0f})")
    if not es:
        print("  no edge: nothing changes by more than --jump here")
    if a.json:
        p = Path(a.json)
        doc = json.loads(p.read_text()) if p.exists() else {"source": "IndianaMap 2023 aerial, 15 cm, CC0 (route_ortho_2023_15cm.jpg)",
                                                               "how": "tools/campus_photo_profile.py", "readings": []}
        doc["readings"].append({"name": a.name, "along": a.along, "from": c0, "to": c1, "median_over": {other: list(_ab(a.over))},
                                "edges": rows, "profile": [[round(c, 2), round(v)] for c, v, _ in prof[::every]]})
        p.write_text(json.dumps(doc, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
