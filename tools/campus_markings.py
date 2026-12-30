#!/usr/bin/env python3
"""Pavement markings of the streets, drives, crossings and car parks: what worlds_src/pnw_hammond_markings.yaml lists, as
shapes. Used by tools/unity_look/ground.py (`paint_regions`) and tests/campus_markings_check.py.

    python tools/campus_markings.py --read       # how far each marking stands out of the asphalt on the 2023 photo
    python tools/campus_markings.py --fit        # moves every entry without `fit:` onto its paint and rewrites its line

The photo says whether a marking is there and where; the rule book says its colour, width and pattern (RULES below, the
MUTCD 11th edition, part 3, December 2023). Where the photo shows something else than the rule book (car park stalls
are yellow here, the campus drives' centre lines partly white) the photo wins and the entry says so in its colour.
A line on the photo is one or two pixels of 0.113 by 0.15 m: its middle is read to about 0.1 m, its width is not.

An entry is one line of the file. Kinds:
  line       pts, style solid | double | broken | dotted | twltl (solid outside, broken inside: `inside` left | right of
             the points' direction); dash_m, gap_m, start_m for broken and dotted
  stop       pts (two ends), width_m
  crosswalk  pts (its middle line, kerb to kerb), width_m, style transverse | bars | ladder; bar_m, pitch_m, start_m
  stalls     pts (the line the cars' noses or tails stand on), n lines, first_m, pitch_m, left_m and right_m (how long the
             lines are either side of it), spine (is that line painted too), skew_deg
  hatch      pts (outline), stripe_deg, spacing_m (across the stripes), first_m, stripe_m, double (two lines round it)
  arrow      at, heading_deg, turn (through, left, right, through_left, through_right, left_right), length_m
  word       at, heading_deg, text ONLY (8 ft letters) or ONE WAY (two rows, height_m each)
  block      pts (two ends of its middle), width_m: a speed bump's yellow. The model has no height for it.
Simulation only. Needs numpy, PyYAML, shapely; --read and --fit also Pillow and scipy.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import shapely
import yaml
from shapely import affinity
from shapely.geometry import LineString, MultiLineString, Polygon, box

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "worlds_src" / "pnw_hammond_markings.yaml"
IN, FT = 0.0254, 0.3048

# MUTCD 11th edition, part 3 (https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/part3.pdf, read 25 Dec 2026): (least, most) m
RULES = {
    "line_m": (4 * IN, 6 * IN),              # 3A.04: a normal line is 4 to 6 in wide
    "double_gap_m": (0.02, 12 * IN),         # 3A.04: a gap one can see, not over two line widths
    "stop_m": (12 * IN, 24 * IN),            # 3B.19: stop lines 12 to 24 in
    "transverse_m": (6 * IN, 24 * IN),       # 3C.03: a crosswalk's two lines 6 to 24 in
    "bar_m": (12 * IN, 24 * IN),             # 3C.06, 3C.07: bars 12 to 24 in ...
    "bar_gap_m": (12 * IN, 60 * IN),         # ... 12 to 60 in apart and not over 2.5 bars
    "crosswalk_m": (6 * FT, None),           # 3C.03: at least 6 ft wide
}
LINE = 4 * IN                                # m: chosen, the narrow end of the rule; the photo cannot measure it
DOUBLE = 2 * LINE                            # m between the two lines' middles (a gap of one line's width; chosen)
CROSS_LINE = 8 * IN                          # m: chosen inside 6 to 24 in
PATTERN = {"broken": (10 * FT, 30 * FT), "dotted": (2 * FT, 4 * FT)}      # 3A.04: 10 ft and 30 ft; 2 ft, 2 to 6 ft apart
COLOURS = ("white", "yellow", "blue")
FAINT = 5.0                                  # steps of 255 brighter than the asphalt: under this an entry says why (`note`)


def load(path: Path = FILE) -> dict:
    return yaml.safe_load(Path(path).read_text())


def _rect(a, b, w):
    return LineString([a, b]).buffer(w / 2, cap_style="flat")


def _strip(pts, w, off=0.0):
    ln = LineString(pts)
    if off:
        ln = ln.offset_curve(off, join_style="mitre")
    return ln.buffer(w / 2, cap_style="flat", join_style="mitre")


def _unit(a, b):
    L = math.dist(a, b)
    return (b[0] - a[0]) / L, (b[1] - a[1]) / L, L


def dashes(pts, dash, gap, start, w, off=0.0):
    """Dashes `dash` long, `gap` apart along pts, the first at start_m (which may be before the line's begin)."""
    from shapely.ops import substring
    ln = LineString(pts)
    if off:
        ln = ln.offset_curve(off, join_style="mitre")
    out, s = [], start % (dash + gap) - (dash + gap)
    while s < ln.length:
        a, b = max(0.0, s), min(ln.length, s + dash)
        if b - a > 0.3 * dash:
            out.append(substring(ln, a, b).buffer(w / 2, cap_style="flat", join_style="mitre"))
        s += dash + gap
    return out


def _place(g, at, heading):
    return affinity.translate(affinity.rotate(g, heading - 90.0, origin=(0, 0)), at[0], at[1])


def arrow(turn: str, length: float):
    """Our own arrow, pointing north about its middle, in the proportions of a lane-use arrow (3B.20 leaves the shape
    to Standard Highway Signs and Markings): a shaft with a head at its end and one bent out for each turn."""
    h, w = length, 0.16 * length ** 0.5
    head, hw = 0.32 * h, 0.23 * h
    parts = []
    if "through" in turn:
        parts += [box(-w / 2, -h / 2, w / 2, h / 2 - head), Polygon([(-hw, h / 2 - head), (hw, h / 2 - head), (0, h / 2)])]
    for side, s in (("left", -1), ("right", 1)):
        if side not in turn:
            continue
        y = h / 2 - 1.1 * hw if "through" not in turn else -0.02 * h
        bend = LineString([(0, -h / 2), (0, y - 0.35 * h), (s * 0.05 * h, y - 0.15 * h), (s * 0.17 * h, y - 0.02 * h), (s * 0.24 * h, y)])
        parts += [bend.buffer(w / 2, cap_style="flat", join_style="mitre"),
                  Polygon([(s * 0.22 * h, y + hw), (s * 0.22 * h, y - hw), (s * (0.22 * h + head), y)])]
    return shapely.union_all(parts)


def word_only(height=8 * FT, width=2.3, w=0.17):
    """ONLY in block strokes, 8 ft tall (3B.21: at least 6 ft)."""
    cw, g = width / 4 * 0.78, width / 4
    x0, h = -width / 2 + 0.11 * g, height
    L = lambda pts, k: LineString([(x0 + k * g + x * cw, (y - 0.5) * h) for x, y in pts]).buffer(w / 2, cap_style="square", join_style="mitre")
    return shapely.union_all([L([(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)], 0), L([(0, 0), (0, 1), (1, 0), (1, 1)], 1), L([(0, 1), (0, 0), (1, 0)], 2),
                              L([(0, 1), (.5, .5), (1, 1)], 3), L([(.5, .5), (.5, 0)], 3)])


def word_one_way(height=1.1, width=1.9, w=0.14, gap=0.35):
    """ONE over WAY in block strokes, as painted on the drive (its letters are lower than the rule book's 6 ft)."""
    cw, g = width / 3 * 0.76, width / 3
    x0 = -width / 2 + 0.12 * g
    def row(letters, y0):
        return [LineString([(x0 + k * g + x * cw, y0 + y * height) for x, y in pts]).buffer(w / 2, cap_style="square", join_style="mitre")
                for k, strokes in enumerate(letters) for pts in strokes]
    one = [[[(0, 0), (0, 1), (1, 1), (1, 0), (0, 0)]], [[(0, 0), (0, 1), (1, 0), (1, 1)]], [[(1, 1), (0, 1), (0, 0), (1, 0)], [(0, .5), (.8, .5)]]]
    way = [[[(0, 1), (.25, 0), (.5, .7), (.75, 0), (1, 1)]], [[(0, 0), (.5, 1), (1, 0)], [(.2, .35), (.8, .35)]], [[(0, 1), (.5, .5), (1, 1)], [(.5, .5), (.5, 0)]]]
    return shapely.union_all(row(one, gap / 2) + row(way, -gap / 2 - height))


def stall_places(e):
    """[(point on the head line, unit along the lines to the left)] of every line of a `stalls` entry."""
    a, b = e["pts"][0], e["pts"][-1]
    ux, uy, _ = _unit(a, b)
    t = math.radians(90.0 + e.get("skew_deg", 0.0))
    n = (ux * math.cos(t) - uy * math.sin(t), ux * math.sin(t) + uy * math.cos(t))
    return [((a[0] + ux * s, a[1] + uy * s), n) for s in (e["first_m"] + k * e["pitch_m"] for k in range(e["n"]))]


def bar_places(e):
    """Middles of a crosswalk's bars along its line, m from its first point."""
    L = math.dist(*e["pts"])
    w, p = e["bar_m"], e["pitch_m"]
    s = e.get("start_m", 0.0) % p
    return [s + k * p for k in range(int(L / p) + 2) if s + k * p + w / 2 <= L + 0.02 and s + k * p - w / 2 >= -0.02]


def shape(e: dict):
    """One entry as an area of paint."""
    k = e["kind"]
    if k == "line":
        st, w, p = e.get("style", "solid"), e.get("width_m", LINE), e["pts"]
        if st == "solid":
            g = [_strip(p, w)]
        elif st == "double":
            g = [_strip(p, w, o) for o in (-DOUBLE / 2, DOUBLE / 2)]
        elif st in PATTERN:
            g = dashes(p, e["dash_m"], e["gap_m"], e.get("start_m", 0.0), w)
        elif st == "twltl":                                   # 3B.05: solid outside, broken towards the turn lane
            s = 1 if e["inside"] == "left" else -1
            g = [_strip(p, w, -s * DOUBLE / 2)] + dashes(p, *PATTERN["broken"], e.get("start_m", 0.0), w, s * DOUBLE / 2)
        else:
            raise ValueError(f"line style {st}")
    elif k in ("stop", "block"):
        g = [_strip(e["pts"], e["width_m"])]
    elif k == "crosswalk":
        a, b = e["pts"]
        ux, uy, L = _unit(a, b)
        W, st, g = e["width_m"], e["style"], []
        if st in ("transverse", "ladder"):
            g += [_strip(e["pts"], CROSS_LINE, o) for o in (-(W - CROSS_LINE) / 2, (W - CROSS_LINE) / 2)]
        if st in ("bars", "ladder"):
            for s in bar_places(e):
                c = (a[0] + ux * s, a[1] + uy * s)
                g.append(_rect((c[0] - uy * W / 2, c[1] + ux * W / 2), (c[0] + uy * W / 2, c[1] - ux * W / 2), e["bar_m"]))
    elif k == "stalls":
        g = [_rect((c[0] - n[0] * e.get("right_m", 0), c[1] - n[1] * e.get("right_m", 0)),
                   (c[0] + n[0] * e.get("left_m", 0), c[1] + n[1] * e.get("left_m", 0)), LINE) for c, n in stall_places(e)]
        if e.get("spine"):
            g.append(_strip(e["pts"], LINE))
    elif k == "hatch":
        poly, w = shapely.make_valid(Polygon(e["pts"])), e.get("stripe_m", LINE)
        inner = poly.buffer(-LINE, join_style="mitre")
        g = [shapely.difference(poly, inner)]
        if e.get("double"):
            i2 = inner.buffer(-LINE, join_style="mitre")
            g.append(shapely.difference(i2, i2.buffer(-LINE, join_style="mitre")))
        t = math.radians(e["stripe_deg"])
        c, R = poly.centroid, math.hypot(*np.subtract(poly.bounds[2:], poly.bounds[:2])) / 2 + 1
        rows = [LineString([(c.x - math.sin(t) * q - math.cos(t) * R, c.y + math.cos(t) * q - math.sin(t) * R),
                            (c.x - math.sin(t) * q + math.cos(t) * R, c.y + math.cos(t) * q + math.sin(t) * R)])
                for q in np.arange(e.get("first_m", 0.0) - math.ceil(R / e["spacing_m"]) * e["spacing_m"], R, e["spacing_m"])]
        g.append(shapely.intersection(MultiLineString(rows).buffer(w / 2, cap_style="flat"), poly))
    elif k == "arrow":
        g = [_place(arrow(e["turn"], e.get("length_m", 2.9)), e["at"], e["heading_deg"])]
    elif k == "word":
        g = [_place(word_one_way(e.get("height_m", 1.1)) if e.get("text") == "ONE WAY" else word_only(), e["at"], e["heading_deg"])]
    else:
        raise ValueError(f"kind {k}")
    return shapely.make_valid(shapely.union_all(g))


def shapes(doc: dict):
    """[(entry, colour, area)] of every entry."""
    return [(e, e["colour"], shape(e)) for e in doc["markings"]]


def without(doc: dict, hatches: list, arrows: list):
    """The older marks (paint_marks_2023.json) that none of this file's own covers: (hatches, arrows)."""
    H = shapely.union_all([shape_outline(e["pts"]) for e in doc["markings"] if e["kind"] == "hatch"])
    A = shapely.union_all([shape(e).buffer(0.8) for e in doc["markings"] if e["kind"] in ("arrow", "word")])
    left = lambda h: (lambda p: shapely.intersection(p, H).area < 0.3 * p.area)(shape_outline(h["pts"]))
    return [h for h in hatches if left(h)], [a for a in arrows if not A.contains(shapely.Point(a["at"]))]


# ---- the photo --------------------------------------------------------------------------------------------------

class Photo:
    """How much brighter than the 1.5 m round it a point of the 2023 photo is."""

    def __init__(self):
        from PIL import Image
        from scipy import ndimage as ndi
        Image.MAX_IMAGE_PIXELS = None
        meta = json.loads((ROOT / "worlds_src/indiana/meta.json").read_text())
        r, kx, ky = meta["campus_img_15cm"], math.cos(math.radians(meta["lat0"])) * 111320, 110574
        im = np.asarray(Image.open(ROOT / "worlds_src/indiana" / r["file"]).convert("L")).astype(np.float32)
        e = r["ext"]
        self.x0, self.y1 = (e["xmin"] - meta["lon0"]) * kx, (e["ymax"] - meta["lat0"]) * ky
        self.mx = (e["xmax"] - e["xmin"]) * kx / im.shape[1]
        self.my = (e["ymax"] - e["ymin"]) * ky / im.shape[0]
        self.C = np.clip(im - ndi.uniform_filter(im, (int(1.5 / self.my) | 1, int(1.5 / self.mx) | 1)), -25, 45)
        self.L = im
        self.map = ndi.map_coordinates

    def at(self, P, raw=False):
        P = np.asarray(P, float)
        return self.map(self.L if raw else self.C, [(self.y1 - P[..., 1]) / self.my - .5, (P[..., 0] - self.x0) / self.mx - .5], order=1, mode="nearest")


def _samples(pts, step=0.3):
    ln = LineString(pts)
    s = np.arange(step / 2, ln.length, step)
    P = shapely.get_coordinates(ln.interpolate(s))
    Q = shapely.get_coordinates(ln.interpolate(np.minimum(s + .05, ln.length))) - shapely.get_coordinates(ln.interpolate(np.maximum(s - .05, 0)))
    Q /= np.linalg.norm(Q, axis=1, keepdims=True) + 1e-9
    return s, P, np.c_[-Q[:, 1], Q[:, 0]]


def _on(ph, pts):
    s, P, n = _samples(pts)
    return float(np.mean([ph.at(P + n * o).mean() for o in (-.06, 0, .06)]))


def _fit_line(ph, pts, reach=0.6):
    pts = [tuple(p) for p in pts]
    normal = []
    for i in range(len(pts)):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        ux, uy, _ = _unit(a, b)
        normal.append((-uy, ux))
    mv = lambda o: [(p[0] + n[0] * d, p[1] + n[1] * d) for p, n, d in zip(pts, normal, o)]
    off = [0.0] * len(pts)
    off = max(([d] * len(pts) for d in np.arange(-reach, reach + .01, .1)), key=lambda o: _on(ph, mv(o)))
    for span, step in ((reach, .1), (.15, .05), (.1, .025)):
        for i in range(len(pts)):
            off = max((off[:i] + [off[i] + d] + off[i + 1:] for d in np.arange(-span, span + 1e-6, step) if abs(off[i] + d) <= reach + .2),
                      key=lambda o: _on(ph, mv(o)))
    return [[round(x, 2), round(y, 2)] for x, y in mv(off)]


def _fit_pattern(ph, pts, dash, gap, spread=0.03, width=0.0):
    """Pitch and phase of dashes (or bars) along pts: (start of the first, pitch, brighter in dashes than in gaps by)."""
    ln = LineString(pts)
    s, P, n = _samples(pts, 0.05)
    v = np.mean([ph.at(P + n * o, raw=True) for o in (np.linspace(-width / 2, width / 2, 7) if width else (-.06, 0, .06))], axis=0)
    best = (-1e9, 0, 0)
    p0 = dash + gap
    for p in np.linspace(p0 * (1 - spread), p0 * (1 + spread), 25):
        for t in np.arange(0, p, 0.05):
            m = ((s - t) % p) < dash
            d = v[m].mean() - v[~m].mean()
            if d > best[0]:
                best = (d, t, p)
    return round(best[1], 2), round(best[2], 3), round(float(best[0]), 1)


def _fit_dashes(ph, pts, dash, gap):
    """A dashed line moved onto its dashes. What counts is dash against gap: a wheel track is as bright in both."""
    pts = np.asarray(pts, float)
    ln = LineString(pts)
    s, P, n = _samples(pts, 0.05)
    at = np.array([0.0] + [math.dist(a, b) for a, b in zip(pts[:-1], pts[1:])]).cumsum()
    node = n[np.clip(np.searchsorted(s, at), 0, len(s) - 1)]
    p0, best = dash + gap, (-1e9,)
    for d in np.arange(-.6, .61, .1):
        v = ph.at(P + n * d)
        for p in np.linspace(p0 * .85, p0 * 1.15, 91):
            b = ((s % p) / 0.1).astype(int)
            tot, cnt = np.bincount(b, v), np.bincount(b)
            prof, k = tot / np.maximum(cnt, 1), max(1, round(dash / 0.1))
            on = np.array([np.take(prof, range(i, i + k), mode="wrap").mean() for i in range(len(prof))])
            i = int(np.argmax(on - (prof.sum() - on * k) / (len(prof) - k)))
            q = on[i] - (prof.sum() - on[i] * k) / (len(prof) - k) - 8 * abs(d)
            if q > best[0]:
                best = (q, d, p, i * 0.1)
    _, d0, p, t = best
    m = ((s - t) % p) < dash
    off = [d0] * len(pts)
    f = lambda o: (lambda v: v[m].mean() - v[~m].mean())(ph.at(P + n * np.interp(s, at, o)[:, None])) - 8 * float(np.abs(o).mean())
    for span, step in ((.2, .1), (.1, .025)):
        for i in range(len(pts)):
            off = max((off[:i] + [off[i] + d] + off[i + 1:] for d in np.arange(-span, span + 1e-6, step)), key=f)
    return [[round(float(x), 2), round(float(y), 2)] for x, y in pts + node * np.array(off)[:, None]]


def _fit_stripes(ph, e):
    """Spacing, direction and phase of a hatch's stripes."""
    inner = shape_outline(e["pts"]).buffer(-0.3)
    if inner.is_empty:
        return e, 0.0
    x0, y0, x1, y1 = inner.bounds
    X, Y = np.meshgrid(np.arange(x0, x1, .08), np.arange(y0, y1, .08))
    k = shapely.contains_xy(inner, X, Y)
    P = np.c_[X[k], Y[k]]
    if len(P) < 50:
        return e, 0.0
    v, c, best = ph.at(P, raw=True), shape_outline(e["pts"]).centroid, (-1e9,)
    w = max(e.get("stripe_m", LINE), .15)
    for a in np.arange(-10, 10.1, 2):
        t = math.radians(e["stripe_deg"] + a)
        q = -(P[:, 0] - c.x) * math.sin(t) + (P[:, 1] - c.y) * math.cos(t)
        for sp in e["spacing_m"] * np.linspace(.88, 1.12, 13):
            for f in np.arange(0, sp, .06):
                m = ((q - f + w / 2) % sp) < w
                if m.sum() > 5 and (~m).sum() > 5:
                    d = v[m].mean() - v[~m].mean()
                    if d > best[0]:
                        best = (d, e["stripe_deg"] + a, sp, f)
    return dict(e, stripe_deg=round(float(best[1]), 1), spacing_m=round(float(best[2]), 3), first_m=round(float(best[3]), 2)), float(best[0])


def shape_outline(pts):
    return shapely.make_valid(Polygon(pts))


def _shift(ph, e, reach=0.6):
    """Moves an entry's points so that its shape is brightest against the 0.4 m round it."""
    g = shape(e)
    ring = shapely.difference(g.buffer(0.45), g.buffer(0.12))
    rng = np.random.default_rng(0)

    def pts(a, n=500):
        x0, y0, x1, y1 = a.bounds
        P = rng.uniform((x0, y0), (x1, y1), (n * 12, 2))
        return P[shapely.contains_xy(a, P[:, 0], P[:, 1])][:n]
    A, B = pts(g), pts(ring)
    f = lambda d: float(ph.at(A + d, raw=True).mean() - ph.at(B + d, raw=True).mean())
    c = max(((x, y) for x in np.arange(-reach, reach + .01, .1) for y in np.arange(-reach, reach + .01, .1)), key=f)
    c = max(((c[0] + x, c[1] + y) for x in (-.05, 0, .05) for y in (-.05, 0, .05)), key=f)
    return c, f(c)


def fit_entry(ph, e: dict) -> dict:
    e, k = dict(e), e["kind"]
    if k == "line":
        e["pts"] = _fit_dashes(ph, e["pts"], e["dash_m"], e["gap_m"]) if e.get("style") in PATTERN else _fit_line(ph, e["pts"])
        if e.get("style") in PATTERN:
            e["start_m"], p, r = max((_fit_pattern(ph, e["pts"], e["dash_m"], e["gap_m"] * k) for k in np.linspace(.7, 1.3, 13)), key=lambda q: q[2])
            e["gap_m"] = round(p - e["dash_m"], 3)
        elif e.get("style") == "twltl":
            s = 1 if e["inside"] == "left" else -1
            e["start_m"] = _fit_pattern(ph, [list(q) for q in LineString(e["pts"]).offset_curve(s * DOUBLE).coords], 10 * FT, 30 * FT, 0.02)[0]
            r = round(_on(ph, e["pts"]), 1)
        else:
            r = round(_on(ph, e["pts"]), 1)
    elif k == "stalls":
        if e.get("spine"):
            e["pts"] = _fit_line(ph, e["pts"], 0.4)
        lo, hi, best = -e.get("right_m", 0), e.get("left_m", 0), (-1e9,)
        q = np.array([t for t in np.arange(lo + .4, hi - .39, .3) if abs(t) > .4])
        for p in e["pitch_m"] * np.linspace(.96, 1.04, 33):
            for t in np.arange(-.9, .91, .06):
                f = dict(e, pitch_m=p, first_m=e["first_m"] + t)
                pl = stall_places(f)
                P = np.array([c for c, _ in pl])[:, None] + np.array(pl[0][1]) * q[None, :, None]
                v = ph.at(P)
                d = float(np.median(v, axis=1).mean() - 0.02 * abs(t))
                if d > best[0]:
                    best = (d, p, f["first_m"])
        r, e["pitch_m"], e["first_m"] = round(best[0], 1), round(best[1], 3), round(best[2], 2)
    elif k == "crosswalk":
        (dx, dy), r = _shift(ph, dict(e, style="transverse")) if e["style"] == "transverse" else ((0, 0), 0)
        e["pts"] = [[round(x + dx, 2), round(y + dy, 2)] for x, y in e["pts"]]
        if e["style"] != "transverse":
            t, e["pitch_m"], r = _fit_pattern(ph, e["pts"], e["bar_m"], e["pitch_m"] - e["bar_m"], 0.08, 0.6 * e["width_m"])
            e["start_m"] = round((t + e["bar_m"] / 2) % e["pitch_m"], 2)
        r = round(r, 1)
    elif k in ("stop", "arrow", "word", "block"):
        (dx, dy), r = _shift(ph, e, 0.5)
        if "at" in e:
            e["at"] = [round(e["at"][0] + dx, 2), round(e["at"][1] + dy, 2)]
        else:
            e["pts"] = [[round(x + dx, 2), round(y + dy, 2)] for x, y in e["pts"]]
        r = round(r, 1)
    else:                                                       # a hatch: its outline is read by eye
        e, r = _fit_stripes(ph, e)
        r = round(r, 1)
    e["read"] = float(r)
    if r >= FAINT:
        e.pop("note", None)                                     # `note` explains faint paint only
    return json.loads(json.dumps(e, default=float))


def dump(e: dict) -> str:
    return "  - " + yaml.safe_dump(e, default_flow_style=True, sort_keys=False, width=10 ** 6).strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fit", action="store_true")
    ap.add_argument("--read", action="store_true")
    ap.add_argument("--file", type=Path, default=FILE)
    a = ap.parse_args()
    ph, out = Photo(), []
    for ln in a.file.read_text().split("\n"):
        if ln.startswith("  - {"):
            e = yaml.safe_load(ln)[0]
            if "kind" in e:
                f = e if e.get("fit") is False else fit_entry(ph, e)
                print(f"{f.get('read', 0):6.1f}  {e['kind']:9s} {e['name']}", flush=True)
                if a.fit:
                    ln = dump(f)
        out.append(ln)
    if a.fit:
        a.file.write_text("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
