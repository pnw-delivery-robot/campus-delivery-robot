#!/usr/bin/env python3
"""Is every walkway line in the middle of its walkway? Measured against the 2023 aerial photo.

    source install/setup.bash          # needs a built campus
    python tools/campus_walk_fit.py                     # every straight walk on the route picture
    python tools/campus_walk_fit.py --route             # only the walks the delivery route uses
    python tools/campus_walk_fit.py --yaml              # the `path_corrections` entries that would fix them
    python tools/campus_walk_fit.py --look /tmp/fit     # pictures: the photo, the line now, the line fitted
    python tools/campus_walk_fit.py --wide --yaml       # the rest of the campus, on the 50 cm export

OpenStreetMap's walkway lines are drawn by hand: they run along a walk's edge, or a metre or three beside it.
The ground picture then shows two walks, a curb ramp lands beside its walk, and the cart is steered along
the grass edge. This reads where the photo itself shows concrete across every walkway line (the same
evidence picture the painter writes, `route_photo_concrete.png`, 7.5 cm), joins stretches that run on in a
straight line into one walk, fits ONE straight line to each walk's middle (walks are straight and of one
width from end to end), and says where each corner and junction has to move to: onto the fitted line of its
walk, or where the fitted lines of two walks cross.

It suggests; a person looks at the pictures and writes the corrections with their source into
`worlds_src/pnw_hammond_extra.yaml`. What it cannot see: a walk under a roof (not read at all: beside a tall
light wall the photo shows the wall leaning, which reads as concrete) or in deep shadow (no fit, the line stays), a walk rebuilt since 2023. Outside the 15 cm picture `--wide` reads the 50 cm export of the same photo
(9 Dec 2026): pixels 0.50 by 0.66 m, so a walk under 1.5 m wide is often missed and a fit is good to about 0.4 m.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "worlds_src" / "indiana"
REACH = 6.0            # m: how far across a line the photo is read
NEAR = 3.5             # m: concrete further than this from the line belongs to something else
STRAIGHT = 8.0         # deg: two stretches that meet within this of a straight line are one walk
WIDTHS = (0.9, 7.5)    # m: narrower is a kerb or a painted line, wider is a paved place
TRIM = 0.35            # m: a reading this far from the fitted line is something else (a junction, a pad)
MIN_READINGS, MIN_SHARE = 8, 0.25
WIDE_MAX_WIDTH, WIDE_MAX_RMS = 3.5, 0.25   # --wide: a fit wider or more ragged than this is not trusted
BEYOND = 20.0          # m: a point further than this past the last reading (or 15 % of the read length) keeps its place
GRID, OFF_GRID = 3.0, 0.2  # deg: a line this near the campus grid is laid along it; m: unless its readings scatter
#   more than this about the grid line (and half as much again as about a tilted one)
TURN = 4.0             # deg: concrete that runs further off the line's direction than this is another walk's
SPLIT_BEND = 0.3       # m: --split cuts a walk where its own corners leave a straight line by more than this
JOINT = 20.0           # deg: two pieces of one walk meeting more nearly straight than this share their joint point
PROFILE = np.round(np.arange(-4.0, 4.0001, 0.1), 2)       # m: offsets of the lines the photo's brightness is read on
STRIP_WINDOW, STRIP_NEAR = 8.0, 2.4   # m: --profile reads the light strip in windows this long, this far from the line
STRIP_WIDTH, STRIP_MIN, STRIP_RMS = 0.4, 3, 0.2   # its width may vary this much; windows that must agree; and how well
STRIP_NARROWEST = 1.0  # m: a light strip narrower than this at half height is a painted line or a kerb, not a walk


def find_share(arg):
    for p in ([Path(arg)] if arg else []) + [ROOT / "install/cart_gazebo/share/cart_gazebo", ROOT / "build/cart_gazebo"]:
        if (p / "campus/levels.npz").exists():
            return p
    raise SystemExit("no built campus: run colcon build, or give --share <.../share/cart_gazebo>")


def _inside(x: float, y: float, poly: list) -> bool:
    n, c = len(poly), False
    for i in range(n):
        (x1, y1), (x2, y2) = poly[i][:2], poly[(i + 1) % n][:2]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


class Evidence:
    """Where the photo shows concrete (255), cannot tell (128: shadow, a roof) or shows something else (0)."""

    def __init__(self, share: Path, wide: bool = False):
        """wide: the rest of the campus, read on the 50 cm export of the same 2023 photo (its concrete picture,
        `aerial_photo_concrete.png`, 25 cm); the 15 cm route picture is left out, it is read without `wide`."""
        meta = json.loads((SRC / "meta.json").read_text())
        lat0, lon0 = meta["lat0"], meta["lon0"]
        kx, ky = math.cos(math.radians(lat0)) * 111320, 110574

        def box(key):
            e = meta[key]["ext"]
            return (e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx, (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky
        key, picture = ("img", "aerial_photo_concrete.png") if wide else ("route_img", "route_photo_concrete.png")
        self.x0, self.x1, self.y0, self.y1 = box(key)
        self.skip = box("route_img") if wide else None
        self.a = np.asarray(Image.open(share / "models/pnw_ground/materials/textures" / picture))
        self.H, self.W = self.a.shape
        self.mx, self.my = (self.x1 - self.x0) / self.W, (self.y1 - self.y0) / self.H
        self.photo = SRC / meta[key]["file"]
        self._lum = None

    def brightness(self, x, y) -> np.ndarray:
        """The photo's own brightness (mean of red, green, blue) at campus points, interpolated between pixels.
        Not the concrete picture: this is what `--profile` reads, so a strip under 3 pixels wide still shows."""
        if self._lum is None:
            self._lum = np.asarray(Image.open(self.photo).convert("RGB"), dtype=np.float32).mean(axis=2)
        H, W = self._lum.shape
        fu = (np.asarray(x, float) - self.x0) / (self.x1 - self.x0) * W - 0.5
        fv = (self.y1 - np.asarray(y, float)) / (self.y1 - self.y0) * H - 0.5
        u0 = np.clip(np.floor(fu).astype(int), 0, W - 2)
        v0 = np.clip(np.floor(fv).astype(int), 0, H - 2)
        du, dv = np.clip(fu - u0, 0, 1), np.clip(fv - v0, 0, 1)
        L = self._lum
        return ((L[v0, u0] * (1 - du) + L[v0, u0 + 1] * du) * (1 - dv)
                + (L[v0 + 1, u0] * (1 - du) + L[v0 + 1, u0 + 1] * du) * dv)

    def inside(self, p, margin=2.0) -> bool:
        if self.skip and self.skip[0] - margin < p[0] < self.skip[1] + margin and self.skip[2] - margin < p[1] < self.skip[3] + margin:
            return False
        return self.x0 + margin < p[0] < self.x1 - margin and self.y0 + margin < p[1] < self.y1 - margin

    def across(self, p, n):
        """The concrete nearest to point p along the normal n: (left, right, sure) in metres from p, or None."""
        lat = np.arange(-REACH, REACH + 1e-6, max(self.mx, self.my))
        u = ((p[0] + n[0] * lat - self.x0) / self.mx).astype(int)
        v = ((self.y1 - (p[1] + n[1] * lat)) / self.my).astype(int)
        ok = (u >= 0) & (u < self.W) & (v >= 0) & (v < self.H)
        row = np.zeros(len(lat), np.uint8)
        row[ok] = self.a[v[ok], u[ok]]
        hit = np.nonzero((row == 255) & (np.abs(lat) <= NEAR))[0]
        if not len(hit):
            return None
        mid = len(lat) // 2
        i = j = int(hit[np.argmin(np.abs(hit - mid))])
        while i > 0 and row[i - 1] == 255:
            i -= 1
        while j < len(lat) - 1 and row[j + 1] == 255:
            j += 1
        # an edge that ends in shadow, under a roof or at the reach is not the walk's edge
        sure = 0 < i and j < len(lat) - 1 and row[i - 1] == 0 and row[j + 1] == 0
        return float(lat[i]), float(lat[j]), bool(sure)


def walks_of(graph: dict, route: list):
    """(points, stretches, walks): stretches are point-index pairs; a walk is a list of stretches in a line."""
    key, pts = {}, []

    def pid(q):
        k = (round(q[0], 1), round(q[1], 1))
        if k not in key:
            key[k] = len(pts)
            pts.append((float(q[0]), float(q[1])))
        return key[k]
    stretches, kinds = [], {}
    for f in graph["features"]:
        if f["geometry"]["type"] != "MultiLineString" or f["properties"]["startid"] > f["properties"]["endid"]:
            continue
        for ln in f["geometry"]["coordinates"]:
            for a, b in zip(ln[:-1], ln[1:]):
                s = tuple(sorted((pid(a), pid(b))))
                if s[0] != s[1] and s not in kinds:
                    kinds[s] = f["properties"]["metadata"].get("name") or f["properties"]["metadata"].get("kind")
                    stretches.append(s)
    at = {}
    for k, (a, b) in enumerate(stretches):
        at.setdefault(a, []).append((k, b))
        at.setdefault(b, []).append((k, a))
    parent = list(range(len(stretches)))

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    for p, ends in at.items():                 # at every point: pair up the stretches that run straight on
        pairs = []
        for i in range(len(ends)):
            for j in range(i + 1, len(ends)):
                (ki, qi), (kj, qj) = ends[i], ends[j]
                a1 = math.atan2(pts[qi][1] - pts[p][1], pts[qi][0] - pts[p][0])
                a2 = math.atan2(pts[qj][1] - pts[p][1], pts[qj][0] - pts[p][0])
                bend = abs(180 - abs(math.degrees((a1 - a2 + math.pi) % (2 * math.pi) - math.pi)))
                if bend <= STRAIGHT:
                    pairs.append((bend, ki, kj))
        taken = set()
        for bend, ki, kj in sorted(pairs):
            if ki not in taken and kj not in taken:
                taken |= {ki, kj}
                parent[find(ki)] = find(kj)
    groups = {}
    for k in range(len(stretches)):
        groups.setdefault(find(k), []).append(k)
    on_route = set()
    rk = [key.get((round(q[0], 1), round(q[1], 1))) for q in route]
    for a, b in zip(rk[:-1], rk[1:]):
        if a is not None and b is not None:
            on_route.add(tuple(sorted((a, b))))
    walks = []
    for ks in groups.values():
        ends = [p for k in ks for p in stretches[k]]
        tips = [p for p in set(ends) if ends.count(p) == 1]
        if len(tips) != 2:                     # a loop: leave it alone
            continue
        a, b = sorted(tips, key=lambda p: (pts[p][1], pts[p][0]), reverse=True)     # from the north end
        walks.append({"stretches": [stretches[k] for k in ks], "a": a, "b": b, "name": kinds[stretches[ks[0]]],
                      "on_route": any(stretches[k] in on_route for k in ks),
                      "route_stretches": {stretches[k] for k in ks if stretches[k] in on_route}})
    return pts, stretches, walks, {k for k in rk if k is not None}


def _chain(w: dict) -> list:
    """A walk's points in order, from its first end to its second."""
    nxt = {}
    for a, b in w["stretches"]:
        nxt.setdefault(a, []).append(b)
        nxt.setdefault(b, []).append(a)
    out, prev = [w["a"]], None
    while out[-1] != w["b"] and len(out) <= len(w["stretches"]):
        cur = out[-1]
        out.append(next(q for q in nxt[cur] if q != prev))
        prev = cur
    return out


def split_walks(pts: list, walks: list, every: float, bend: float = SPLIT_BEND) -> list:
    """Each walk cut at its own points into stretches that are straight: first where its corners leave the
    straight line between its ends by more than `bend` (at the corner furthest off, again and again), then
    every `every` metres or so (at the corner nearest the middle). OpenStreetMap joins a sidewalk that bends a
    little at each corner into one long walk, and no one straight line fits all of it (the south street's,
    10 Dec). Every piece is fitted on its own; `parent` says which walk it was part of."""
    out = []
    for wi, w in enumerate(walks):
        chain = _chain(w)
        P = np.array([pts[p] for p in chain])

        def cut(i, j):
            if j - i < 2:
                return [(i, j)]
            A, B = P[i], P[j]
            L = float(np.linalg.norm(B - A))
            u = (B - A) / L
            off = np.abs((P[i + 1:j] - A) @ np.array([-u[1], u[0]]))
            if off.max() > bend:
                k = i + 1 + int(np.argmax(off))
                return cut(i, k) + cut(k, j)
            if L > every:
                k = i + 1 + int(np.argmin(np.abs((P[i + 1:j] - A) @ u - L / 2)))
                return cut(i, k) + cut(k, j)
            return [(i, j)]
        pieces = cut(0, len(chain) - 1) if chain[-1] == w["b"] else [(0, len(chain) - 1)]
        if len(pieces) == 1:
            out.append(dict(w, parent=wi, piece=(1, 1)))
            continue
        for k, (i, j) in enumerate(pieces):
            seq = chain[i:j + 1]
            st = [tuple(sorted(s)) for s in zip(seq[:-1], seq[1:])]
            a, b = sorted((seq[0], seq[-1]), key=lambda p: (pts[p][1], pts[p][0]), reverse=True)
            out.append({"stretches": st, "a": a, "b": b, "name": w["name"], "parent": wi, "piece": (k + 1, len(pieces)),
                        "on_route": any(s in w["route_stretches"] for s in st),
                        "route_stretches": {s for s in st if s in w["route_stretches"]}})
    return out


def _slope(x: np.ndarray, y: np.ndarray) -> float:
    """Theil-Sen: the median slope between pairs of readings at least 3 m apart. A third of them may be wrong."""
    if len(x) > 160:
        pick = np.linspace(0, len(x) - 1, 160).astype(int)
        x, y = x[pick], y[pick]
    dx = x[None, :] - x[:, None]
    far = dx >= 3.0
    return float(np.median((y[None, :] - y[:, None])[far] / dx[far])) if far.sum() >= 10 else 0.0


def _line(g: np.ndarray, A, u, n):
    """One straight line through the readings (s along the walk, d across it): d = a + b s, and which readings
    lie on it. The campus is built on a north-south grid: a walk that runs within GRID degrees of it, and whose
    concrete does too, gets a line exactly along the grid (one x or one y for its whole length)."""
    s, d = g[:, 0], g[:, 1]
    heading = math.degrees(math.atan2(u[1], u[0])) % 180          # 0 east-west, 90 north-south
    k = 1 if min(heading, 180 - heading) <= GRID else (0 if abs(heading - 90) <= GRID else None)
    keep = np.ones(len(g), bool)
    a = b = 0.0
    for _ in range(4):
        if keep.sum() < MIN_READINGS:
            break
        b = _slope(s[keep], d[keep]) if np.ptp(s[keep]) >= 6.0 else 0.0
        a = float(np.median(d[keep] - b * s[keep]))
        keep = np.abs(d - (a + b * s)) <= TRIM
    if k is None or keep.sum() < MIN_READINGS:
        return a, b, keep, False
    tilted = float(np.sqrt(np.mean((d[keep] - (a + b * s[keep])) ** 2)))
    world = A[k] + u[k] * s + n[k] * d                              # each reading's x (or y)
    c = float(np.median(world[keep]))
    on = keep
    for _ in range(3):
        on = np.abs(world - c) <= TRIM
        if on.sum() < MIN_READINGS:
            return a, b, keep, False
        c = float(np.median(world[on]))
    # shadows clip one edge and tilt a short fit: the grid line stands unless the readings really leave it
    if on.sum() < 0.8 * keep.sum() or float(np.sqrt(np.mean((world[on] - c) ** 2))) > max(OFF_GRID, 1.5 * tilted):
        return a, b, keep, False                                    # the walk itself is not on the grid
    keep = on
    return (c - A[k]) / n[k], -u[k] / n[k], keep, True


def strip_centre(prof: np.ndarray, near: float = 1.6):
    """The light strip nearest the line in a brightness profile read at PROFILE offsets: (centre, width) in metres,
    its edges where the brightness is half way between its top and the darker ground on each side. None when no
    strip stands out by 15 or more, or it runs off the profile. Good to a fraction of a pixel where the strip is
    a single light band between darker ground, as most walks are."""
    o, v = PROFILE, np.asarray(prof, float)
    k = int(np.argmax(np.where(np.abs(o) <= near, v, -1e9)))
    lo_l, lo_r = v[:k + 1].min(), v[k:].min()
    if v[k] - max(lo_l, lo_r) < 15:
        return None
    hl, hr = (v[k] + lo_l) / 2, (v[k] + lo_r) / 2
    i = k
    while i > 0 and v[i - 1] >= hl:
        i -= 1
    j = k
    while j < len(o) - 1 and v[j + 1] >= hr:
        j += 1
    if i == 0 or j == len(o) - 1:
        return None
    el = o[i - 1] + (hl - v[i - 1]) / (v[i] - v[i - 1]) * (o[i] - o[i - 1])
    er = o[j] + (v[j] - hr) / (v[j] - v[j + 1]) * (o[j + 1] - o[j])
    return float((el + er) / 2), float(er - el)


def _line_samples(ev: Evidence, w: dict, pts: list, under_a_roof, s_range=None) -> np.ndarray:
    """(s along the walk, d of the line as drawn) every half metre of a walk's line, where the photo can be read."""
    A, u, n = w["A"], w["u"], w["n"]
    out = []
    for a, b in w["stretches"]:
        P, Q = np.array(pts[a]), np.array(pts[b])
        l = float(np.linalg.norm(Q - P))
        for t in np.arange(0.25, l, 0.5):
            p = P + (Q - P) * t / l
            s = float(np.dot(p - A, u))
            if (s_range is None or s_range[0] <= s <= s_range[1]) and ev.inside(p) and not under_a_roof(p):
                out.append((s, float(np.dot(p - A, n))))
    return np.array(out).reshape(-1, 2)


def _read_across(ev: Evidence, w: dict, S: np.ndarray, off: np.ndarray) -> np.ndarray:
    """Mean brightness at PROFILE offsets from the lines at `off` (one per sample s of S)."""
    A, u, n = w["A"], w["u"], w["n"]
    d = off[:, None] + PROFILE[None, :]
    return ev.brightness(A[0] + u[0] * S[:, :1] + n[0] * d, A[1] + u[1] * S[:, :1] + n[1] * d).mean(axis=0)


def strip_fit(ev: Evidence, w: dict, pts: list, under_a_roof):
    """A straight middle line read off the photo itself, not the concrete picture: the light strip nearest the
    line (`strip_centre`) in windows of STRIP_WINDOW metres, a straight line through the windows' middles. For a
    walk the concrete picture cannot settle on the 50 cm export: under 3 pixels wide, read together with a kerb
    strip or a pad, or seen in pieces between tree crowns. Same keys as a fit, `how` says which. None when fewer
    than STRIP_MIN windows show one strip of one width in one straight line."""
    S = _line_samples(ev, w, pts, under_a_roof)
    if len(S) < 8:
        return None
    S = S[np.argsort(S[:, 0])]
    c0, rows = S[0, 0], []
    asked = 0
    while c0 <= S[-1, 0]:
        k = (S[:, 0] >= c0) & (S[:, 0] < c0 + STRIP_WINDOW)
        if k.sum() >= 6:
            asked += 1
            prof = _read_across(ev, w, S[k], S[k, 1])
            c = strip_centre(prof, STRIP_NEAR)
            if c:
                rows.append((float(S[k, 0].mean()), float(S[k, 1].mean()) + c[0], c[1]))
        c0 += STRIP_WINDOW / 2
    if len(rows) < STRIP_MIN:
        return None
    g = np.array(rows)
    width = float(np.median(g[:, 2]))
    if width < STRIP_NARROWEST:
        return None
    g = g[np.abs(g[:, 2] - width) <= STRIP_WIDTH]
    if len(g) < STRIP_MIN:
        return None
    keep = np.ones(len(g), bool)
    for _ in range(3):
        if keep.sum() < STRIP_MIN:
            return None
        b, a = np.polyfit(g[keep, 0], g[keep, 1], 1) if np.ptp(g[keep, 0]) >= 6.0 else (0.0, float(np.median(g[keep, 1])))
        keep = np.abs(g[:, 1] - (a + b * g[:, 0])) <= TRIM
    if keep.sum() < STRIP_MIN or keep.sum() < 0.5 * asked:
        return None
    rms = float(np.sqrt(np.mean((g[keep, 1] - (a + b * g[keep, 0])) ** 2)))
    if rms > STRIP_RMS or abs(math.degrees(math.atan(b))) > TURN:
        return None
    gk = g[keep]
    line_at = lambda s: float(np.interp(s, S[:, 0], S[:, 1]))
    res = np.array([a + b * s - line_at(s) for s in gk[:, 0]])
    return {"a": float(a), "b": float(b), "rms": rms, "on_grid": False, "n": int(keep.sum()), "asked": asked,
            "width": float(np.median(gk[:, 2])), "width_spread": float(np.ptp(gk[:, 2])) / 2,
            "off_a": float(a), "off_b": float(a + b * w["length"]), "s": (float(gk[:, 0].min()), float(gk[:, 0].max())),
            "off_read": float(np.max(np.abs(res))), "off_first": float(res[0]), "off_last": float(res[-1]),
            "how": f"light strip in the photo itself, {int(keep.sum())} of {asked} windows of {STRIP_WINDOW:.0f} m"}


def photo_profile(ev: Evidence, w: dict, pts: list, under_a_roof) -> dict:
    """Mean brightness of the photo itself along lines parallel to a fitted walk, at PROFILE offsets (+ is left,
    walking from the first end to the second): `before` measured from the line as it is drawn now, `after` from
    the fitted middle. Read only where the fit read the photo. Before, a line beside its concrete has the light
    strip to one side; after, the strip is centred on 0. `strip_*`: (centre, width) of that strip
    (`strip_centre`), an independent check of the fit that does not use the concrete picture."""
    f = w["fit"]
    S = _line_samples(ev, w, pts, under_a_roof, f["s"])
    if len(S) < 4:
        return {}
    before, after = _read_across(ev, w, S, S[:, 1]), _read_across(ev, w, S, f["a"] + f["b"] * S[:, 0])
    return {"samples": len(S), "before": before, "after": after,
            "strip_before": strip_centre(before, STRIP_NEAR), "strip_after": strip_centre(after)}


def fit(share: Path, wide: bool = False, split: float = 0.0, profile: bool = False):
    """Every straight walk on the route picture (or with `wide`, off it) with its fitted middle line, and where
    each point should be. split: cut walks into straight pieces of about this many metres first (0: as mapped).
    profile: also read the photo's brightness across each fitted walk (`photo_profile`)."""
    ev = Evidence(share, wide)
    graph = json.loads((share / "campus/pnw_hammond.geojson").read_text())
    route = json.loads((share / "campus/route_sulb_calumet.json").read_text())["waypoints"]
    pts, stretches, walks, route_pts = walks_of(graph, route)
    if split:
        walks = split_walks(pts, walks, split)
    # under a roof the photo shows the roof, and beside a tall wall it shows the wall leaning: no reading there
    truth = json.loads((share / "campus/truth.json").read_text())
    roofs = [b["pts"] for b in truth.get("buildings", [])]

    def under_a_roof(p):
        return any(_inside(p[0], p[1], poly) for poly in roofs)
    out = []
    for w in walks:
        A, B = np.array(pts[w["a"]]), np.array(pts[w["b"]])
        L = float(np.linalg.norm(B - A))
        if L < 2.0:
            continue
        u = (B - A) / L
        n = np.array([-u[1], u[0]])
        bent = max(abs(float(np.dot(np.array(pts[p]) - A, n))) for s in w["stretches"] for p in s)
        reads, asked = [], 0     # (s along the walk, d of the concrete's middle, width, sure, d of the line itself)
        for a, b in w["stretches"]:
            P, Q = np.array(pts[a]), np.array(pts[b])
            l = float(np.linalg.norm(Q - P))
            for t in np.arange(0.25, l, 0.5):
                p = P + (Q - P) * t / l
                if not ev.inside(p) or under_a_roof(p):
                    continue
                asked += 1
                r = ev.across(p, n)
                if r is None:
                    continue
                lo, hi, sure = r
                off = float(np.dot(p - A, n))
                reads.append((float(np.dot(p - A, u)), off + (lo + hi) / 2, hi - lo, sure, off))
        w.update(length=L, u=u, n=n, A=A, B=B, bent=bent, asked=asked, fit=None, why="")
        if asked < 4:
            continue                           # not on the picture
        good = [r for r in reads if r[3] and WIDTHS[0] <= r[2] <= WIDTHS[1]]
        if len(good) < MIN_READINGS or len(good) < MIN_SHARE * asked:
            w["why"] = f"the photo shows concrete with both edges at {len(good)} of {asked} places"
            out.append(w)
            continue
        g = np.array(good)
        width = float(np.median(g[:, 2]))
        g = g[np.abs(g[:, 2] - width) <= max(0.45, 0.2 * width)]        # the walk itself, not where it meets another
        a0, b0, keep, on_grid = _line(g, A, u, n)
        if keep.sum() < MIN_READINGS or keep.sum() < MIN_SHARE * asked:
            w["why"] = f"no straight line through the readings ({int(keep.sum())} of {asked} agree)"
            out.append(w)
            continue
        if abs(math.degrees(math.atan(b0))) > TURN:
            w["why"] = f"the concrete there runs {abs(math.degrees(math.atan(b0))):.0f} deg off the line: another walk's"
            out.append(w)
            continue
        rms = float(np.sqrt(np.mean((g[keep, 1] - (a0 + b0 * g[keep, 0])) ** 2)))
        w["fit"] = {"a": float(a0), "b": float(b0), "rms": rms, "on_grid": bool(on_grid), "n": int(keep.sum()), "asked": asked,
                    "width": float(np.median(g[keep, 2])), "width_spread": float(np.percentile(g[keep, 2], 84) - np.percentile(g[keep, 2], 16)) / 2,
                    "off_a": float(a0), "off_b": float(a0 + b0 * L),
                    "s": (float(g[keep, 0].min()), float(g[keep, 0].max()))}
        # how far the line as drawn (corners and all) is from the fitted middle, where the photo was actually read
        res = a0 + b0 * g[keep, 0] - g[keep, 4]
        order = np.argsort(g[keep, 0])
        w["fit"].update(off_read=float(np.max(np.abs(res))), off_first=float(np.median(res[order][:5])),
                        off_last=float(np.median(res[order][-5:])))
        if ev.skip and (w["fit"]["width"] > WIDE_MAX_WIDTH or rms > WIDE_MAX_RMS):
            # at 50 cm a sidewalk and the kerb strip or drive beside it read as one wide strip: its middle is not the walk's
            w["why"] = (f"50 cm export: {w['fit']['width']:.1f} m wide, rms {rms:.2f} m, too wide or ragged to trust "
                        "(a walk read together with a kerb strip, a drive or a pad)")
            w["fit"] = None
        out.append(w)
    for w in out if profile else []:
        # the photo itself, read across each walk: a check of the fit, or the fit where the concrete picture has none
        if w["fit"]:
            w["photo"] = photo_profile(ev, w, pts, under_a_roof)
            sa = w["photo"].get("strip_after")
            if sa and abs(sa[0]) <= TRIM:
                continue
        sf = strip_fit(ev, w, pts, under_a_roof)
        if sf:
            if w["fit"]:
                w["concrete_fit"] = w["fit"]
                w["why"] = ("the concrete picture's fit puts the light strip "
                            + (f"{w['photo']['strip_after'][0]:+.2f} m off its middle" if w["photo"].get("strip_after")
                               else "nowhere near its middle") + ": fitted on the strip instead")
            w["fit"] = sf
            w["photo"] = photo_profile(ev, w, pts, under_a_roof)
        elif w["fit"]:
            w["photo_disagrees"] = True
    # where each point should be: on its walk's fitted line, or where two walks' fitted lines cross
    lines = {}
    for w in out:
        if not w["fit"]:
            continue
        f = w["fit"]
        d = w["u"] + f["b"] * w["n"]
        d /= np.linalg.norm(d)
        nn = np.array([-d[1], d[0]])
        q = w["A"] + w["n"] * f["a"]
        for p in {p for s in w["stretches"] for p in s}:
            at = float(np.dot(np.array(pts[p]) - w["A"], w["u"]))
            reach = max(BEYOND, 0.15 * (f["s"][1] - f["s"][0]))
            if f["s"][0] - reach <= at <= f["s"][1] + reach:        # not far past where the photo was read
                lines.setdefault(p, []).append((nn, q, w))
    moves = []
    for p, cs in lines.items():
        P = np.array(pts[p])
        M = np.array([c[0] for c in cs])
        o = np.array([float(np.dot(c[0], c[1] - P)) for c in cs])
        joint = (len(cs) == 2 and "parent" in cs[0][2] and cs[0][2]["parent"] == cs[1][2].get("parent")
                 and abs(np.linalg.det(M)) < math.sin(math.radians(JOINT)))
        if joint:
            # where two pieces of one walk meet nearly straight on: half way between the two fitted lines, not
            # where they cross (that can be metres along the walk when they are nearly parallel)
            d = (M * o[:, None]).mean(axis=0)
        elif len(cs) >= 2 and abs(np.linalg.det(M[:2])) < 0.2 and len(cs) == 2:
            d = np.linalg.pinv(M) @ o          # two walks that run nearly the same way: the middle of both
        else:
            d = np.linalg.lstsq(M, o, rcond=None)[0]
        moves.append({"p": p, "from": pts[p], "to": (float(P[0] + d[0]), float(P[1] + d[1])),
                      "by": float(np.linalg.norm(d)), "walks": [c[2] for c in cs],
                      "on_route": p in route_pts, "joint": bool(joint)})
    return ev, pts, out, moves


def describe(w, pts) -> str:
    a, b = pts[w["a"]], pts[w["b"]]
    head = f"({a[0]:7.1f},{a[1]:7.1f}) -> ({b[0]:7.1f},{b[1]:7.1f}) {w['length']:6.1f} m  {'ROUTE ' if w['on_route'] else '      '}"
    if w.get("piece", (1, 1))[1] > 1:
        head += f"[piece {w['piece'][0]} of {w['piece'][1]}] "
    f = w["fit"]
    if not f:
        return head + f"no fit: {w['why']}"
    ph = w.get("photo") or {}
    if ph:
        cs = lambda c: f"{c[0]:+.2f} m, {c[1]:.2f} m wide" if c else "none stands out"
        pick = [k for k, o in enumerate(PROFILE) if abs(o * 2 - round(o * 2)) < 1e-6 and abs(o) <= 1.5]
        row = lambda v: " ".join(f"{v[k]:.0f}" for k in pick)
        head += (f"\n      photo brightness at {' '.join(f'{PROFILE[k]:+.1f}' for k in pick)} m (+ left): "
                 f"line now {row(ph['before'])}, fitted {row(ph['after'])}; light strip from the line now "
                 f"{cs(ph['strip_before'])}, from the fitted line {cs(ph['strip_after'])}"
                 + ("; THE PHOTO'S STRIP IS NOT ON THIS FIT" if w.get("photo_disagrees") else "")
                 + (f"\n      fitted on the {f['how']}" + (f" ({w['why']})" if w["why"] else "") if f.get("how") else "")
                 + "\n      ")
    side = lambda d: f"{abs(d):.2f} m {'left' if d > 0 else 'right'}"       # looking from the first end to the second
    grid = ""
    if f["on_grid"]:
        P = w["A"] + w["n"] * f["off_a"]
        ns = abs(w["u"][1]) > abs(w["u"][0])
        grid = f" On the grid: {'x' if ns else 'y'} = {P[0 if ns else 1]:.2f}."
    return (head + f"middle of the concrete {side(f['off_first'])} of the line at the first readings, "
            f"{side(f['off_last'])} at the last, at most {f['off_read']:.2f} m; "
            f"width {f['width']:.2f} +/- {f['width_spread']:.2f} m; {f['n']} of {f['asked']} readings, rms {f['rms']:.2f} m.{grid}")


def short(w, pts) -> str:
    """One fitted walk in a few words, for a correction's `source`."""
    f, a, b = w["fit"], pts[w["a"]], pts[w["b"]]
    where = "middle of the light strip in the photo" if f.get("how") else "fitted middle"
    if f["on_grid"]:
        ns = abs(w["u"][1]) > abs(w["u"][0])
        where = f"{'x' if ns else 'y'} = {(w['A'] + w['n'] * f['off_a'])[0 if ns else 1]:.2f}"
    ph = (w.get("photo") or {}).get("strip_after")
    return (f"walk ({a[0]:.1f}, {a[1]:.1f}) to ({b[0]:.1f}, {b[1]:.1f}): {where}, {f['width']:.1f} m wide, "
            f"{f['n']} {'windows of ' + str(int(STRIP_WINDOW)) + ' m' if f.get('how') else 'readings'}, rms {f['rms']:.2f} m"
            + (f", light strip {ph[0]:+.2f} m off it" if ph else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--share", default=None)
    ap.add_argument("--route", action="store_true", help="only the walks the delivery route uses")
    ap.add_argument("--min", type=float, default=0.3, help="list moves of at least this many metres")
    ap.add_argument("--yaml", action="store_true", help="print path_corrections entries")
    ap.add_argument("--json", default=None, help="write walks and moves here")
    ap.add_argument("--look", default=None, help="write a picture per walk that is off its concrete")
    ap.add_argument("--wide", action="store_true",
                    help="the walks OFF the 15 cm route picture, read on the 50 cm export of the same photo (coarser)")
    ap.add_argument("--split", type=float, default=0.0, metavar="M",
                    help="cut each walk into straight pieces (where it bends, then about every M metres) and fit each")
    ap.add_argument("--profile", action="store_true",
                    help="also read the photo's brightness across each fitted walk, before and after (a check that "
                         "does not use the concrete picture; for walks under 3 pixels wide on the 50 cm export)")
    ap.add_argument("--box", default=None, metavar="X0,X1,Y0,Y1", help="only walks with a point in this box")
    a = ap.parse_args()
    ev, pts, walks, moves = fit(find_share(a.share), a.wide, a.split, a.profile)
    if a.box:
        bx0, bx1, by0, by1 = (float(v) for v in a.box.split(","))
        inbox = lambda p: bx0 <= pts[p][0] <= bx1 and by0 <= pts[p][1] <= by1
        walks = [w for w in walks if any(inbox(p) for s in w["stretches"] for p in s)]
        moves = [m for m in moves if inbox(m["p"])]
    walks = [w for w in walks if w["on_route"] or not a.route]
    moves = sorted((m for m in moves if m["by"] >= a.min and (m["on_route"] or not a.route)), key=lambda m: -m["from"][1])
    worst = lambda w: w["fit"]["off_read"] if w["fit"] else -1
    print(f"{len(walks)} straight walks {'off' if a.wide else 'on'} the route picture; {sum(1 for w in walks if w['fit'])} with a fitted middle line. "
          "Left and right are as seen walking from the first end to the second.\n")
    for w in sorted(walks, key=worst, reverse=True):
        print(describe(w, pts))
    print(f"\n{len(moves)} points to move by {a.min} m or more (north to south):")
    for m in moves:
        print(f"  ({m['from'][0]:7.1f},{m['from'][1]:7.1f}) -> ({m['to'][0]:7.1f},{m['to'][1]:7.1f})  {m['by']:.2f} m"
              f"  {'ROUTE' if m['on_route'] else ''}  {len(m['walks'])} fitted walk(s)"
              + ("  (joint of two pieces)" if m.get("joint") else ""))
    if a.yaml:
        print("\npath_corrections:      # suggested; look at the pictures, then write each with its source")
        for m in moves:
            print(f"  - move: [{m['from'][0]:.1f}, {m['from'][1]:.1f}]\n    to: [{m['to'][0]:.1f}, {m['to'][1]:.1f}]")
    if a.json:
        Path(a.json).write_text(json.dumps({
            "walks": [{"from": pts[w["a"]], "to": pts[w["b"]], "length_m": round(w["length"], 1), "on_route": w["on_route"],
                       "name": w["name"], "why_no_fit": w["why"] or None, "piece": list(w.get("piece", (1, 1))),
                       "fit": {k: (round(v, 3) if isinstance(v, float) else v) for k, v in w["fit"].items()} if w["fit"] else None,
                       "photo": {"offsets_m": PROFILE.tolist(), "samples": w["photo"]["samples"],
                                 "before": [round(float(v), 1) for v in w["photo"]["before"]],
                                 "after": [round(float(v), 1) for v in w["photo"]["after"]],
                                 "strip_before": w["photo"]["strip_before"], "strip_after": w["photo"]["strip_after"]}
                       if w.get("photo") else None}
                      for w in walks],
            "moves": [{"from": m["from"], "to": [round(m["to"][0], 2), round(m["to"][1], 2)], "by_m": round(m["by"], 2),
                       "on_route": m["on_route"], "joint": m.get("joint", False),
                       "walks": [short(w, pts) for w in m["walks"]]} for m in moves]}, indent=1))
    if a.look:
        out = Path(a.look)
        out.mkdir(parents=True, exist_ok=True)
        photo = Image.open(ev.photo).convert("RGB")
        sx, sy = photo.width / (ev.x1 - ev.x0), photo.height / (ev.y1 - ev.y0)
        z = 16.0                               # pixels per metre; the photo has 6.7
        for k, w in enumerate(sorted((w for w in walks if w["fit"] and worst(w) >= a.min), key=worst, reverse=True)):
            A, B, f, L = w["A"], w["B"], w["fit"], w["length"]
            F0, F1 = A + w["n"] * f["off_a"], B + w["n"] * f["off_b"]
            pieces = max(1, math.ceil(L / 45.0))
            for j in range(pieces):                # a long walk in pieces, so that its edges can be seen
                P, Q = A + (B - A) * j / pieces, A + (B - A) * (j + 1) / pieces
                x0, x1 = min(P[0], Q[0]) - 9, max(P[0], Q[0]) + 9
                y0, y1 = min(P[1], Q[1]) - 9, max(P[1], Q[1]) + 9
                im = photo.crop((int((x0 - ev.x0) * sx), int((ev.y1 - y1) * sy), int((x1 - ev.x0) * sx), int((ev.y1 - y0) * sy)))
                im = im.resize((int((x1 - x0) * z), int((y1 - y0) * z)), Image.LANCZOS)
                d = ImageDraw.Draw(im)
                px = lambda p: ((p[0] - x0) * z, (y1 - p[1]) * z)
                for s in w["stretches"]:
                    d.line([px(pts[s[0]]), px(pts[s[1]])], fill=(255, 40, 40), width=1)
                for e in (-f["width"] / 2, f["width"] / 2):
                    d.line([px(F0 + w["n"] * e), px(F1 + w["n"] * e)], fill=(40, 255, 80), width=1)
                for t in np.arange(0, L, 2.0):     # the fitted middle as dots, so that the concrete stays visible
                    c = px(F0 + (F1 - F0) * t / L)
                    d.ellipse([c[0] - 1.5, c[1] - 1.5, c[0] + 1.5, c[1] + 1.5], fill=(40, 255, 80))
                gx = math.ceil(x0 / 5) * 5
                while gx < x1:
                    d.text((px((gx, 0))[0] + 2, im.height - 12), f"x {gx:.0f}", fill=(255, 255, 0))
                    d.line([(px((gx, 0))[0], im.height - 6), (px((gx, 0))[0], im.height)], fill=(255, 255, 0))
                    gx += 5
                gy = math.ceil(y0 / 5) * 5
                while gy < y1:
                    d.text((2, px((0, gy))[1] - 11), f"y {gy:.0f}", fill=(255, 255, 0))
                    d.line([(0, px((0, gy))[1]), (6, px((0, gy))[1])], fill=(255, 255, 0))
                    gy += 5
                d.text((60, 4), f"red: the line now. green: fitted middle (dots) and edges, {f['width']:.2f} m wide", fill=(255, 255, 0))
                im.save(out / f"walk_{k:02d}_{A[0]:.0f}_{A[1]:.0f}_{j}.jpg", quality=88)
        print(f"\npictures in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
