#!/usr/bin/env python3
"""How wide is a street from curb to curb, and where is its middle? Read across it every 5 m, three ways.

    python tools/campus_street_width.py                                  # the concrete streets, plus two checks
    python tools/campus_street_width.py "Woodmar Avenue" --json out.json --look /tmp/widths

The lidar finds asphalt by its weak echo (tools/campus_lidar.py), so a concrete street has no measured width.
This measures one across every stretch of 5 m of OpenStreetMap's line (not within 14 m of another street):

  * photo, brightness: the 2023 IndianaMap aerial at 50 cm (campus_ortho_2023.jpg, CC0), the median of 21
    lines across the stretch. Edge = where brightness falls half way from the street's middle (1.5 m either
    side of the line) to the darkest point 2 to 8 m out. Concrete street 140 to 155, lawn in early spring 90 to 115.
  * photo, saturation: the same, with colourfulness rising half way to the most colourful point 2 to 8 m out.
  * lidar, curb step: the 2018 lidar's bare-ground points (class 2) in a stretch of 10 m, height against the
    street's middle in windows of 0.75 m every 0.25 m. The gutter is the lowest point 1.5 to 7 m out; the curb is
    where the ground rises 6 cm above it within the next 2 m (and it must rise 8 cm in all). Where the street
    has no curb, or the survey has under about 1 point per m2 (east of x = 170), there is no reading.

Each reading is the distance of either edge from the line; a section's width and middle are medians over its
stretches, with quartiles. Middle: + = north of the line for an east-west street, east for a north-south one.
Checked on 10 Dec 2026 against Wicker Avenue and Ontario Avenue (docs/reports/2026-12-10-street-widths/): the
lidar step is the tightest (quartiles 0.2 to 0.4 m apart); brightness reads narrower than it where gutters and
parked cars are dark, saturation 0.2 to 0.8 m wider (dead grass and gravel next to the street are grey too).
The photo is 0.5 m across and 0.66 m along north-south: no single reading is better than about 0.5 m.
Needs: numpy, scipy, pillow, laspy[lazrs] (through tools/campus_lidar.py).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "worlds_src"
sys.path.insert(0, str(ROOT / "tools"))

OFF = np.round(np.arange(-14, 14.001, 0.1), 2)       # across the street, m, + = left of OSM's drawing direction
ALONG = np.arange(-2.5, 2.501, 0.25)                 # the 21 lines of one 5 m stretch
LB = np.arange(-9, 9.001, 0.25)                      # lidar window centres across the street

# sections: (name, test on the stretch's (x, y)); stretches in no section are left out
SECTIONS = {
    "Woodmar Avenue": [("north of 171st Street", lambda q: q[1] > 61),
                       ("171st to 173rd Street", lambda q: -342 < q[1] < 33),
                       ("south of 173rd Street", lambda q: q[1] < -370)],
    "171st Street": [("west of Woodmar Avenue", lambda q: q[0] < -184),
                     ("east campus drive to Ontario Avenue", lambda q: 63 < q[0] < 114),
                     ("east of Ontario Avenue", lambda q: q[0] > 142)],
    "172nd Street": [("east of Ontario Avenue", lambda q: True)],
    "Ontario Avenue": [("171st to 173rd Street", lambda q: True)],
    "Wicker Avenue": [("all", lambda q: True)],
}
DEFAULT = ["Woodmar Avenue", "171st Street", "172nd Street", "Ontario Avenue", "Wicker Avenue"]


class Photo:
    def __init__(self):
        meta = json.loads((SRC / "indiana" / "meta.json").read_text())
        lat0, lon0 = meta["lat0"], meta["lon0"]
        kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
        e = meta["img"]["ext"]
        self.x0, self.x1 = (e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx
        self.y0, self.y1 = (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky
        self.rgb = np.asarray(Image.open(SRC / "indiana" / meta["img"]["file"]).convert("RGB")).astype(float)
        self.H, self.W, _ = self.rgb.shape

    def sample(self, x, y):
        c = (x - self.x0) / (self.x1 - self.x0) * self.W - 0.5
        r = (self.y1 - y) / (self.y1 - self.y0) * self.H - 0.5
        return np.stack([ndi.map_coordinates(self.rgb[:, :, k], [r, c], order=1, mode="nearest") for k in range(3)], -1)

    def strip(self, q, u, along=ALONG):
        ux, uy = u
        T, O = np.meshgrid(along, OFF, indexing="ij")
        return self.sample((q[0] + ux * T - uy * O).ravel(), (q[1] + uy * T + ux * O).ravel()).reshape(T.shape + (3,))


def stations(osm, name, photo, step=5.0, clear=14.0):
    """(point, unit direction) every `step` m along the street's lines, away from other streets and segment ends."""
    others = [np.array(r["pts"], float) for r in osm["roads"] if r["name"] != name]

    def near_other(q):
        for pts in others:
            a, b = pts[:-1], pts[1:]
            d = b - a
            t = np.clip(((q - a) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
            if (np.hypot(*(a + t[:, None] * d - q).T) < clear).any():
                return True
        return False

    out = []
    for r in osm["roads"]:
        if r["name"] != name:
            continue
        for a, b in zip(r["pts"][:-1], r["pts"][1:]):
            L = math.dist(a, b)
            if L < 8:
                continue
            u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
            for t in np.arange(4, L - 4 + 1e-6, step):
                q = np.array([a[0] + u[0] * t, a[1] + u[1] * t])
                if photo.x0 + 15 < q[0] < photo.x1 - 15 and photo.y0 + 15 < q[1] < photo.y1 - 15 and not near_other(q):
                    out.append((q, u))
    return out


def _half(p, side, centre, far, rising):
    """Distance out (m) on one side where p crosses half way from centre to far, walking out from the line."""
    o = OFF * side
    idx = np.where((o >= 0) & (o <= 8.0))[0]
    idx = idx[np.argsort(o[idx])]
    mid = (centre + far) / 2
    for a, b in zip(idx[:-1], idx[1:]):
        if (p[a] <= mid < p[b]) if rising else (p[a] >= mid > p[b]):
            return float(o[a] + (p[a] - mid) / (p[a] - p[b]) * (o[b] - o[a]))
    return None


def photo_edges(px):
    """{side: (brightness edge, saturation edge)} for one stretch; side -1 = right of the line, +1 = left."""
    v = ndi.uniform_filter1d(np.median(px.mean(-1), 0), 3)
    s = ndi.uniform_filter1d(np.median((px.max(-1) - px.min(-1)) / np.maximum(px.max(-1), 1), 0), 3)
    c = np.abs(OFF) <= 1.5
    out = {}
    for side in (-1, 1):
        w = (OFF * side >= 2.0) & (OFF * side <= 8.0)
        v0, vl, s0, sl = np.median(v[c]), v[w].min(), np.median(s[c]), s[w].max()
        out[side] = (_half(v, side, v0, vl, False) if v0 - vl > 20 else None,
                     _half(s, side, s0, sl, True) if sl - s0 > 0.04 else None)
    return out


class Lidar:
    def __init__(self):
        import campus_lidar
        P = campus_lidar.load_points()
        g = P["cls"] == 2
        self.x, self.y, self.z = P["x"][g], P["y"][g], P["z"][g]
        self.tree = cKDTree(np.c_[self.x, self.y])

    def edges(self, q, u, half_along=5.0):
        """{side: curb distance from the line or None} from the ground height across a 10 m stretch."""
        ux, uy = u
        idx = np.array(self.tree.query_ball_point(q, math.hypot(half_along, 10)), int)
        none = {-1: None, 1: None}
        if len(idx) == 0:
            return none
        dx, dy = self.x[idx] - q[0], self.y[idx] - q[1]
        t, o = dx * ux + dy * uy, -dx * uy + dy * ux
        k = (np.abs(t) <= half_along) & (np.abs(o) <= 10)
        o, z = o[k], self.z[idx][k]
        c = np.abs(o) < 1.0
        if c.sum() < 4:
            return none
        dz = z - np.median(z[c])
        prof = np.array([np.median(dz[np.abs(o - b) <= 0.375]) if (np.abs(o - b) <= 0.375).sum() >= 4 else np.nan for b in LB])
        out = {}
        for side in (-1, 1):
            lo = LB * side
            idx = np.where((lo >= 1.5) & (lo <= 8.5) & np.isfinite(prof))[0]
            idx = idx[np.argsort(lo[idx])]
            cand = idx[lo[idx] <= 7.0]
            out[side] = None
            if len(cand) < 4:
                continue
            g = cand[np.argmin(prof[cand])]
            beyond = idx[(lo[idx] > lo[g]) & (lo[idx] <= lo[g] + 2.0)]
            if len(beyond) < 3 or prof[beyond].max() - prof[g] < 0.08:
                continue
            mid = prof[g] + 0.06
            seq = [g] + list(beyond)
            for a, b in zip(seq[:-1], seq[1:]):
                if prof[a] <= mid < prof[b]:
                    out[side] = float(lo[a] + (mid - prof[a]) / (prof[b] - prof[a]) * (lo[b] - lo[a]))
                    break
        return out


def runs_north_south(name, osm):
    """True for a north-south street (its middle is then measured east of the line), from the whole line."""
    pts = [p for r in osm["roads"] if r["name"] == name for p in r["pts"]]
    return abs(pts[-1][1] - pts[0][1]) > abs(pts[-1][0] - pts[0][0])


def measure(name, osm, photo, lidar):
    ns = runs_north_south(name, osm)
    rows = []
    for q, u in stations(osm, name, photo):
        sec = next((n for n, f in SECTIONS.get(name, [("all", lambda q: True)]) if f(q)), None)
        if sec is None:
            continue
        n_ = (-u[1], u[0])                                     # the left normal
        sgn = 1 if (n_[0] if ns else n_[1]) > 0 else -1        # left is east / north?
        pe, le = photo_edges(photo.strip(q, u)), lidar.edges(q, u)
        row = {"at": [round(float(q[0]), 1), round(float(q[1]), 1)], "section": sec}
        for key, right, left in (("brightness", pe[-1][0], pe[1][0]), ("saturation", pe[-1][1], pe[1][1]),
                                 ("lidar_step", le[-1], le[1])):
            if right is None or left is None:
                row[key] = None
                continue
            row[key] = {"width_m": round(right + left, 2), "middle_m": round(sgn * (left - right) / 2, 2)}
        row["_u"] = u
        rows.append(row)
    return rows, ns


def summary(rows):
    out = {}
    for key in ("brightness", "saturation", "lidar_step"):
        r = [x[key] for x in rows if x[key]]
        if not r:
            out[key] = {"n": 0}
            continue
        w, m = np.array([x["width_m"] for x in r]), np.array([x["middle_m"] for x in r])
        q = lambda a: [round(float(np.median(a)), 2), [round(float(np.percentile(a, 25)), 2), round(float(np.percentile(a, 75)), 2)]]
        out[key] = {"n": len(r), "width_m": q(w)[0], "width_quartiles_m": q(w)[1], "middle_m": q(m)[0], "middle_quartiles_m": q(m)[1]}
    return out


def look(name, sec, rows, photo, path):
    """The street straightened along OSM's line (rows: 5 m stretches, columns: -10 to +10 m, + = left), with the
    readings: blue brightness, orange saturation, magenta lidar step."""
    keep = (np.abs(OFF) <= 10)
    blocks = [photo.strip(np.array(r["at"]), r["_u"], np.arange(-2.5, 2.5, 0.2))[:, keep] for r in rows]
    if not blocks:
        return
    A = np.concatenate(blocks).clip(0, 255).astype(np.uint8)
    im = Image.fromarray(A).resize((A.shape[1] * 3, A.shape[0] * 4), Image.NEAREST)
    d = ImageDraw.Draw(im)
    X = lambda o: int((o + 10) / 0.1 * 3)
    for k, r in enumerate(rows):
        y0 = k * 100
        sgn = r.get("_sgn", 1)
        for key, col, dy in (("brightness", (0, 200, 255), 20), ("saturation", (255, 160, 0), 50), ("lidar_step", (255, 0, 255), 80)):
            if r[key]:
                m, w = r[key]["middle_m"] * sgn, r[key]["width_m"]
                for e in (m - w / 2, m + w / 2):
                    d.line([(X(e), y0 + dy - 9), (X(e), y0 + dy + 9)], fill=col, width=3)
        d.text((3, y0 + 3), f"{r['at'][0]:.0f},{r['at'][1]:.0f}", fill=(255, 255, 0))
    for o in range(-10, 11, 2):
        d.line([(X(o), 0), (X(o), 8)], fill=(255, 0, 0) if o == 0 else (255, 255, 255), width=1)
    im.save(path, quality=88)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("streets", nargs="*", default=DEFAULT)
    ap.add_argument("--json", default=None, help="write every stretch and the summaries here")
    ap.add_argument("--look", default=None, help="folder for one straightened picture per section")
    a = ap.parse_args()
    osm = json.loads((SRC / "pnw_hammond_osm.json").read_text())
    photo, lidar = Photo(), Lidar()
    doc = {"how": "tools/campus_street_width.py", "photo": "IndianaMap 2023 aerial, 50 cm export (campus_ortho_2023.jpg), CC0",
           "lidar": "USGS 3DEP IN_Statewide_Opt2_B1_2017 (Lake County 2018), class 2 ground points",
           "middle": "+ = north of OpenStreetMap's line (east-west street) or east of it (north-south street)", "streets": {}}
    for name in a.streets:
        rows, ns = measure(name, osm, photo, lidar)
        doc["streets"][name] = {"runs": "north-south" if ns else "east-west", "sections": {}}
        for sec, _ in SECTIONS.get(name, [("all", None)]):
            rs = [r for r in rows if r["section"] == sec]
            sm = summary(rs)
            doc["streets"][name]["sections"][sec] = {"stretches": len(rs), **sm}
            print(f"{name}, {sec}: {len(rs)} stretches of 5 m")
            for key in ("brightness", "saturation", "lidar_step"):
                s = sm[key]
                if s["n"]:
                    print(f"  {key:11s} n {s['n']:3d}  width {s['width_m']:5.2f} m {s['width_quartiles_m']}  "
                          f"middle {s['middle_m']:+.2f} m {s['middle_quartiles_m']}")
                else:
                    print(f"  {key:11s} no reading")
            if a.look:
                Path(a.look).mkdir(parents=True, exist_ok=True)
                for r in rs:          # pictures are drawn in the stretch's own left/right frame
                    n_ = (-r["_u"][1], r["_u"][0])
                    r["_sgn"] = 1 if (n_[0] if ns else n_[1]) > 0 else -1
                look(name, sec, rs, photo, Path(a.look) / f"{name.replace(' ', '_')}_{sec.replace(' ', '_')}.jpg")
        doc["streets"][name]["stretches"] = [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]
    if a.json:
        Path(a.json).write_text(json.dumps(doc, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
