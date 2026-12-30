#!/usr/bin/env python3
"""Car surfaces with the edges streets have: centre lines, one width a block, straight or evenly curved kerbs, round
corners. Used by tools/campus_ground.py; the fit is made here once and committed.

    python tools/campus_streets.py --fit      # rewrites worlds_src/indiana/street_fit_2023.json

Why (25 Dec 2026): the outlines tools/campus_roads.py traces follow whatever separates grey from green pixel by
pixel. Tree shade, parked cars, house drives and sidewalk aprons all moved the kerb by 1 to 4 m, a walk close to a
kerb was cut out of the road as a row of discs, and the streets came out as blobs. A kerb is laid out as straight
lines and circular curves, so that is what is drawn:

  * streets (`fit`): OpenStreetMap's centre line, moved sideways onto the pavement, and one width a block (cross
    street to cross street). Both are what fits the block's two edges best all along it: where the 2023 aerial at
    15 cm turns from paving to lawn (red minus blue), and where the 2018 lidar has the kerb's step
    (tools/campus_street_width.py). A car, a shadow or a house drive spoils a few metres and moves nothing.
  * where two streets meet, a circular kerb return. Its radius is read on the photo the same way where the corner
    shows; else it is the median of those read.
  * every other car surface (`clean`: car parks, drives, 173rd and 169th Street): the outline as traced and
    patched, each side made one straight line, steps and wobbles under WOBBLE m taken out, square to the campus grid
    where it nearly is, a bend drawn as a curve, corners rounded. What is narrower than a lane is no drive.

  * since 25 Dec, round 5, both are then laid on the kerb itself (`kerb_path`): along every straight side the smoothest path
    through the step from paving to lawn, bed or concrete that the photo shows within CLOSE m, at the colour halfway
    between the two. Where the photo shows none the side runs on straight; docs/reports/2026-12-25-streets-and-rules/
    lists those stretches.

It cannot tell a kerb from a flush edge.
Simulation only. Needs numpy, scipy, shapely; --fit also Pillow and laspy[lazrs].
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "worlds_src"
FIT = SRC / "indiana" / "street_fit_2023.json"

# The streets drawn as strips, and where a block ends (the coordinate that runs along the street). 173rd and 169th
# Street are not here: turn lanes and medians change their width inside a block, so their two kerbs are cleaned.
STREETS = {
    "Woodmar Avenue": [470.0, 46.8, -355.9, -520.0],
    "Ontario Avenue": [44.7, -156.9, -358.2],
    "Wicker Avenue": [446.9, 244.7, 44.2, -159.6, -359.4],
    "Schneider Avenue": [445.2, 242.5, 42.7, -159.6, -360.0],
    "171st Street": [-280.0, -170.5, 77.5, 127.9, 227.1, 328.4, 400.0],
    "172nd Street": [128.4, 227.7, 329.3, 400.0],
    "170th Street": [226.4, 328.0],
}
# A block whose edges the photo hides (trees, houses' shadows) and the lidar cannot read (no kerb): the width measured on
# 10 Dec between two photo readings (docs/reports/2026-12-10-street-widths/). Only its middle is fitted.
KNOWN_WIDTH = {("172nd Street", 128.4): 5.5}
STEP, AVOID = 4.0, 13.0        # m between readings along a street; no reading this near a cross street
MID, WIDTHS = 1.6, (4.0, 12.0)  # m: how far the pavement's middle may lie from OpenStreetMap's line; widths tried
KNOT_DEG = 2.5                 # a bend of OpenStreetMap's line sharper than this is a bend of the street
CORNER_R = (3.0, 12.0)         # m: radii tried at a street corner
# Drive throats and what is not read: 4.6 m = 15 ft, the low end of the 15 to 25 ft AASHTO's Green Book (9.6.1)
# gives as adequate for passenger cars at minor streets. Chosen, not measured.
THROAT_R = 4.6
LOT_R, ISLAND_R = 1.5, 2.5     # m: corners of car parks; noses of islands (chosen; an island's half width if less)
APRON = 11.0                   # m: see _aprons
LANE = 2.6                     # m: a car surface narrower than this is no drive
STUB, STUB_AREA = 7.0, 25.0    # m, m2: a drive that has no more than this area further than this from its street is a
#                                house's apron
WOBBLE, FINE = 1.8, 0.5        # m: how far a long side may wander about its straight line; else how closely it is kept
LONG = 12.0                    # m: a side this long is read as one line if it only wanders
READ, CLOSE, READS = 4.0, 2.2, 7.0     # m, m: every straight side this long is laid on the kerb the photo shows within CLOSE
#                                m of it; the colour step that counts as shown
REACH, SURE, SHIFT, NEAR = 4.2, .4, 2.6, 1.2          # m: a long side that wanders this much is read again on the photo,
#                                what counts as read, how far its ends may move, how near most of the traced edge must be


# ---- fitting the streets ------------------------------------------------------------------------------------

def _unit(a, b):
    L = math.dist(a, b)
    return ((b[0] - a[0]) / L, (b[1] - a[1]) / L), L


def _blocks(osm):
    """(street, OpenStreetMap's points from cross street to cross street) for every block of STREETS."""
    out = []
    for name, cuts in STREETS.items():
        pts = [tuple(p) for r in osm["roads"] if r["name"] == name for p in r["pts"]]
        ax = 1 if name.endswith("Avenue") else 0      # avenues run north-south
        pts = sorted(set(pts), key=lambda p: p[ax], reverse=cuts[0] > cuts[-1])
        v = np.array([p[ax] for p in pts])
        o = np.array([p[1 - ax] for p in pts])
        s = np.argsort(v)
        for a, b in zip(cuts[:-1], cuts[1:]):
            if name == "171st Street" and a == -170.5:
                continue                                       # the campus lies between Woodmar and its east half
            lo, hi = min(a, b), max(a, b)
            c = sorted([a, b] + [q for q in v if lo + 2 < q < hi - 2], reverse=a > b)
            q = [(float(np.interp(k, v[s], o[s])), float(k)) if ax else (float(k), float(np.interp(k, v[s], o[s]))) for k in c]
            out.append((name, q))
    return out


def _knots(q):
    """Which points of a block's line are bends (the ends always are)."""
    keep = [0]
    for i in range(1, len(q) - 1):
        (u, _), (w, _) = _unit(q[keep[-1]], q[i]), _unit(q[i], q[i + 1])
        if abs(math.degrees(math.atan2(u[0] * w[1] - u[1] * w[0], u[0] * w[0] + u[1] * w[1]))) > KNOT_DEG:
            keep.append(i)
    return keep + [len(q) - 1]


class _Photo:
    def __init__(self):
        from PIL import Image
        from scipy import ndimage as ndi
        Image.MAX_IMAGE_PIXELS = None
        self.ndi = ndi
        meta = json.loads((SRC / "indiana" / "meta.json").read_text())
        src = meta["campus_img_15cm"]
        e = src["ext"]
        kx, ky = math.cos(math.radians(meta["lat0"])) * 111320, 110574
        self.x0, self.x1 = (e["xmin"] - meta["lon0"]) * kx, (e["xmax"] - meta["lon0"]) * kx
        self.y0, self.y1 = (e["ymin"] - meta["lat0"]) * ky, (e["ymax"] - meta["lat0"]) * ky
        a = np.asarray(Image.open(SRC / "indiana" / src["file"]).convert("RGB"), np.float32)
        self.H, self.W, _ = a.shape
        self.warm = ndi.gaussian_filter(a[..., 0] - a[..., 2], 1.3)
        self.lum = ndi.gaussian_filter(a @ np.array([.299, .587, .114], np.float32), 1.0)

    def at(self, X, Y, band=None):
        r = (self.y1 - Y) / (self.y1 - self.y0) * self.H - .5
        c = (X - self.x0) / (self.x1 - self.x0) * self.W - .5
        return self.ndi.map_coordinates(self.warm if band is None else band, [r, c], order=1, mode="nearest")


OFF = np.round(np.arange(-14, 14.001, .1), 2)


def _edge_scores(ph, lidar, q, u):
    """For a kerb at every offset on either side: how well it parts paving from lawn (photo), plus the lidar's step."""
    t = np.arange(-4, 4.01, .4)
    T, O = np.meshgrid(t, OFF, indexing="ij")
    X, Y = q[0] + u[0] * T - u[1] * O, q[1] + u[1] * T + u[0] * O
    w, lum = np.median(ph.at(X, Y), 0), np.median(ph.at(X, Y, ph.lum), 0)
    mid = np.abs(OFF) < 1.5
    v = np.clip((w - np.median(w[mid])) / 8, 0, 1.2)           # lawn is browner than any paving
    v = np.maximum(v, np.clip((lum - np.median(lum[mid])) / 30, 0, 1))     # a sidewalk against asphalt is brighter
    cs = np.r_[0, np.cumsum(v)]
    n, i = len(OFF), np.arange(len(OFF))
    after = (cs[np.minimum(i + 12, n)] - cs[i]) / 12
    before = (cs[i] - cs[np.maximum(i - 12, 0)]) / 12
    step = lidar.edges(np.asarray(q), u) if lidar else {-1: None, 1: None}
    out = {}
    for side, sc in ((1, after - before), (-1, before - after)):
        sc = np.clip(sc, 0, 1)
        if step[side]:
            sc = sc + .8 * np.exp(-((OFF * side - step[side]) / .3) ** 2 / 2)
        out[side] = sc
    return out


def fit() -> dict:
    import campus_street_width as sw
    osm = json.loads((SRC / "pnw_hammond_osm.json").read_text())
    ph, lidar = _Photo(), sw.Lidar()
    blocks = _blocks(osm)
    lines = [(r["name"], np.array(r["pts"], float)) for r in osm["roads"]]
    out = []
    for name, q in blocks:
        kn = _knots(q)
        cum = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(q[:-1], q[1:])])]
        ks, S, at = cum[kn], [], []
        others = [p for n, p in lines if n != name]
        for j, (a, b) in enumerate(zip(q[:-1], q[1:])):
            u, L = _unit(a, b)
            for t in np.arange(min(STEP, L / 2), L - 1, STEP):
                p = np.array([a[0] + u[0] * t, a[1] + u[1] * t])
                near = False
                for o in others:
                    d = o[1:] - o[:-1]
                    k = np.clip(((p - o[:-1]) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
                    near |= bool((np.hypot(*(o[:-1] + k[:, None] * d - p).T) < AVOID).any())
                if near or not (ph.x0 + 14 < p[0] < ph.x1 - 14 and ph.y0 + 14 < p[1] < ph.y1 - 14):
                    continue
                S.append(_edge_scores(ph, lidar, p, u))
                at.append(cum[j] + t)
        at = np.array(at)
        Lf, Rt = np.array([s[1] for s in S]), np.array([s[-1] for s in S])
        rows = np.arange(len(at))

        def score(m, w):
            mid = np.interp(at, ks, m)
            li = np.clip(np.round((mid + w / 2 + 14) / .1).astype(int), 0, len(OFF) - 1)
            ri = np.clip(np.round((mid - w / 2 + 14) / .1).astype(int), 0, len(OFF) - 1)
            return float(Lf[rows, li].mean() + Rt[rows, ri].mean())
        grid = np.arange(-MID, MID + .01, .1)
        known = KNOWN_WIDTH.get((name, q[0][0]))
        tried = [known] if known else np.arange(WIDTHS[0], WIDTHS[1] + .01, .1)
        best = max((score(np.full(len(ks), m), w), w, m) for w in tried for m in grid)
        w, m, sc = best[1], np.full(len(ks), best[2]), best[0]
        for _ in range(8):                                     # each bend in turn, then the width again
            old = sc
            for k in range(len(ks)):
                for g in grid:
                    n = m.copy()
                    n[k] = g
                    s = score(n, w)
                    if s > sc + 1e-9:
                        sc, m = s, n
            for g in [] if known else np.arange(max(WIDTHS[0], w - 1), w + 1.01, .1):
                s = score(m, g)
                if s > sc + 1e-9:
                    sc, w = s, g
            if sc <= old + 1e-9:
                break
        pts = []
        for i, k in enumerate(kn):
            a, b = q[kn[max(0, i - 1)]], q[kn[min(len(kn) - 1, i + 1)]]
            u, _ = _unit(a, b)
            pts.append([round(float(q[k][0] - u[1] * m[i]), 2), round(float(q[k][1] + u[0] * m[i]), 2)])
        mid = np.interp(at, ks, m)

        def off_line(A, sign):                                 # how far each reading's own best kerb lies from the fitted one
            o = OFF[None, :] - (mid + sign * w / 2)[:, None]
            v = np.where(np.abs(o) <= 1.5, A, -1)
            k = v.argmax(1)
            good = v[rows, k] > .5
            return np.abs(o[rows, k][good])
        d = np.r_[off_line(Lf, 1), off_line(Rt, -1)]
        out.append({"street": name, "width_m": round(float(w), 2), "line": pts, "readings": int(len(at)),
                    "kerb_readings": int(len(d)), "kerb_off_median_m": round(float(np.median(d)), 2) if len(d) else None,
                    "score": round(sc, 2)})
        print(f"{name:17s} {pts[0]} -> {pts[-1]}  {len(pts) - 2} bends  {w:5.2f} m, middle moved "
              f"{np.round(m, 1).tolist()}, {len(d)} kerb readings, median {np.median(d) if len(d) else 0:.2f} m off, score {sc:.2f}")
    _refine(out, ph)
    corners = _fit_corners(out, ph)
    return {"what": "streets as centre lines with one width a block, and the radius of their corner returns",
            "made_by": "tools/campus_streets.py --fit (do not edit by hand)",
            "source": "OpenStreetMap centre lines (ODbL); kerbs from the 2023 IndianaMap aerial at 15 cm (CC0) and the 2018 lidar's "
                      "kerb step (USGS 3DEP, public domain)",
            "blocks": out, "corners": corners}


def _refine(blocks, ph):
    """Each block's two kerbs laid where the photo's colour is halfway between the paving and the raised side
    (kerb_path): the fit above finds the step's plateau, a few decimetres to either side of it. Only kerbs that at
    least 15 m of the photo show at one distance (quartiles within 0.35 m) are moved."""
    for b in blocks:
        move = []
        for side in (1, -1):
            off = []
            for A, B in zip(np.array(b["line"][:-1]), np.array(b["line"][1:])):
                u, L = _unit(A, B)
                if L < 30:
                    continue
                u = np.array(u)
                n = np.array([-u[1], u[0]]) * side
                a, z = A + u * 12 + n * b["width_m"] / 2, B - u * 12 + n * b["width_m"] / 2
                Q, seen = kerb_path(ph, a, z, side < 0, 1.5)
                ok = (seen > READS) & (Q[:, 0] > ph.x0 + 5) & (Q[:, 0] < ph.x1 - 5) & (Q[:, 1] > ph.y0 + 5) & (Q[:, 1] < ph.y1 - 5)
                off += list(((Q - a) @ n)[ok])
            q = np.percentile(off, [25, 50, 75]) if len(off) >= 30 else [0, 0, 9]
            move.append(float(q[1]) if q[2] - q[0] <= .35 else 0.0)
        if (b["street"], b["line"][0][0]) in KNOWN_WIDTH:
            continue
        side, wider = (move[0] - move[1]) / 2, move[0] + move[1]
        P, new = b["line"], []
        for i in range(len(P)):
            u, _ = _unit(P[max(0, i - 1)], P[min(len(P) - 1, i + 1)])
            new.append([round(P[i][0] - u[1] * side, 2), round(P[i][1] + u[0] * side, 2)])
        b["line"], b["width_m"] = new, round(b["width_m"] + wider, 2)
        print(f"{b['street']:17s} {new[0]} left kerb {move[0]:+.2f}, right {move[1]:+.2f} m, {b['width_m']} m wide")


def _fit_corners(blocks, ph):
    """The radius of the kerb return at every corner of two fitted streets that the photo shows."""
    out = []
    ends = [(b, i) for b in blocks for i in (0, -1)]
    for i, (a, ia) in enumerate(ends):
        for b, ib in ends[i + 1:]:
            if a["street"] == b["street"] or math.dist(a["line"][ia], b["line"][ib]) > 6:
                continue
            ua, _ = _unit(a["line"][ia], a["line"][1 if ia == 0 else -2])      # away from the crossing
            ub, _ = _unit(b["line"][ib], b["line"][1 if ib == 0 else -2])
            cr = ua[0] * ub[1] - ua[1] * ub[0]
            if abs(cr) < .7:
                continue
            s = 1 if cr > 0 else -1
            pa = np.array(a["line"][ia]) + s * np.array([-ua[1], ua[0]]) * a["width_m"] / 2    # a point on either kerb line
            pb = np.array(b["line"][ib]) - s * np.array([-ub[1], ub[0]]) * b["width_m"] / 2
            t = np.linalg.solve(np.array([ua, [-ub[0], -ub[1]]]).T, pb - pa)
            P = pa + t[0] * np.array(ua)                       # where the two kerb lines meet
            bis = np.array(ua) + np.array(ub)
            bis /= np.hypot(*bis)
            half = math.acos(np.clip(np.dot(ua, bis), -1, 1))
            res = []
            for r in np.arange(CORNER_R[0], CORNER_R[1] + .01, .25):
                C = P + bis * r / math.sin(half)
                th = math.atan2(-bis[1], -bis[0]) + np.linspace(-1, 1, 25) * (math.pi / 2 - half) * .8
                ring = lambda rr: ph.at(C[0] + rr * np.cos(th), C[1] + rr * np.sin(th))
                inside = np.mean([ring(r + d) for d in (.3, .7, 1.1)], 0)       # the street side of the arc
                outside = np.mean([ring(r - d) for d in (.3, .7, 1.1)], 0)      # the corner's own ground
                res.append((float(np.median(np.clip((outside - inside) / 8, -1, 1))), float(r)))
            sc, r = max(res)
            out.append({"at": np.round(P, 2).tolist(), "streets": [a["street"], b["street"]],
                        "radius_m": r if sc > .3 and CORNER_R[0] < r < CORNER_R[1] else None, "score": round(sc, 2)})
    known = [c["radius_m"] for c in out if c["radius_m"]]
    print(f"{len(known)} of {len(out)} corners read, radius quartiles {np.percentile(known, [25, 50, 75]) if known else None}")
    return out


# ---- cleaning the outlines ----------------------------------------------------------------------------------

STILL = 8.0                    # m
BLOCK = 1500.0                 # m2: raised ground bigger than this is a block, not an island
RUN_ON, RUN_DEEP, RUN_GAP = .45, 3.5, 18.0       # m: see _grid_runs


def _dp(P, i, j, tol):
    """Douglas-Peucker: indices of the corners of P[i..j] within tol of the line."""
    keep, stack = {i, j}, [(i, j)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        d = P[b] - P[a]
        L = np.hypot(*d)
        seg = P[a + 1:b] - P[a]
        h = np.abs(d[0] * seg[:, 1] - d[1] * seg[:, 0]) / L if L > 1e-9 else np.hypot(*seg.T)
        k = int(h.argmax())
        if h[k] > tol:
            keep.add(a + 1 + k)
            stack += [(a, a + 1 + k), (a + 1 + k, b)]
    return sorted(keep)


def _line(P):
    """The straight line a side is: (point, unit direction, rms, worst, is it one line). The middle 80 % of the
    points decide (corners round off at the ends). A side LONG m long that wanders by up to WOBBLE m about its line
    is one line, unless the wandering is a bend (a parabola explains it) or a real step."""
    n = len(P)
    k = n // 10 if n > 10 else 0
    Q = P[k:n - k]
    c = Q.mean(0)
    _, _, vt = np.linalg.svd(Q - c, full_matrices=False)
    u = vt[0] if vt[0] @ (P[-1] - P[0]) >= 0 else -vt[0]
    t, h = (P - c) @ u, (P - c) @ np.array([-u[1], u[0]])
    L, worst, rms = float(t[-1] - t[0]), float(np.abs(h).max()), float(h.std())
    one = worst <= FINE and rms <= .3
    if not one and L >= LONG and worst <= WOBBLE and n >= 12:
        r1 = h - np.polyval(np.polyfit(t, h, 1), t)
        r2 = h - np.polyval(np.polyfit(t, h, 2), t)
        var = max(float((r1 ** 2).sum()), 1e-9)
        cs, i = np.r_[0, np.cumsum(r1)], np.arange(4, n - 4)
        a, b = cs[i] / i, (cs[-1] - cs[i]) / (n - i)
        step = float((i * a ** 2 + (n - i) * b ** 2).max()) / var if len(i) else 0
        one = float((r2 ** 2).sum()) > .45 * var and step < .75
        c = c + np.median(((Q - c) @ np.array([-u[1], u[0]]))) * np.array([-u[1], u[0]])
    return c, u, L, one


def _photo_side(ph, A, B, car_left):
    """The straight kerb the photo shows between A and B (a car park's side under trees: the traced outline follows
    each crown's shade): every line whose ends lie within SHIFT m of A and B, scored by how well it parts paving from
    lawn or concrete all along. Returns (point, direction) or None where no line does."""
    A, B = np.asarray(A, float), np.asarray(B, float)
    L = float(np.hypot(*(B - A)))
    u = (B - A) / L
    nrm = np.array([-u[1], u[0]]) * (-1 if car_left else 1)    # towards the raised side
    o, t = np.arange(-SHIFT - 2.6, SHIFT + 1.4, .1), np.arange(.08 * L, .92 * L, .5)
    T, O = np.meshgrid(t, o, indexing="ij")
    X, Y = A[0] + u[0] * T + nrm[0] * O, A[1] + u[1] * T + nrm[1] * O
    med = lambda a: ph.ndi.median_filter(a, size=(7, 1), mode="nearest")
    w, lum = med(ph.at(X, Y)), med(ph.at(X, Y, ph.lum))
    car = o < -SHIFT - .6                                      # deep on the car's side: what this paving looks like
    v = np.maximum(np.clip((w - np.median(w[:, car])) / 8, 0, 1.2), np.clip((lum - np.median(lum[:, car])) / 30, 0, 1))
    cs = np.pad(np.cumsum(v, 1), ((0, 0), (1, 0)))
    k = np.arange(12, len(o) - 12)
    step = np.clip((cs[:, k + 12] - 2 * cs[:, k] + cs[:, k - 12]) / 12, 0, 1)
    grid = np.arange(-SHIFT, SHIFT + .01, .15)
    best = (0.0, 0.0, 0.0)
    f, rows = t / L, np.arange(len(t))
    for a in grid:
        for b in grid:
            j = np.round((a + (b - a) * f - o[k[0]]) / .1).astype(int)
            s = float(step[rows, np.clip(j, 0, len(k) - 1)].mean()) - .01 * abs(b - a)
            if s > best[0]:
                best = (s, a, b)
    if best[0] < SURE:
        return None
    P, Q = A + nrm * best[1], B + nrm * best[2]
    return (P + Q) / 2, (Q - P) / np.hypot(*(Q - P))


def kerb_path(ph, A, B, car_left, close=None):
    """Where the kerb runs beside the straight side A to B: the colour step from paving to what is raised (browner or
    brighter), followed all along by the smoothest path within `close` m of the side, and laid where the colour is
    halfway between the two. Returns (points every half metre, how strong the step is at each: under READS the photo
    shows none there and the path only joins what it shows on either side)."""
    close = CLOSE if close is None else close
    A, B = np.asarray(A, float), np.asarray(B, float)
    L = float(np.hypot(*(B - A)))
    u = (B - A) / L
    nrm = np.array([-u[1], u[0]]) * (-1 if car_left else 1)    # towards the raised side
    t = np.linspace(.25, L - .25, max(3, int(L / .5)))
    o = np.round(np.arange(-close - .9, close + .91, .1), 2)
    X, Y = (A[k] + u[k] * t[:, None] + nrm[k] * o[None, :] for k in (0, 1))
    med = lambda a: ph.ndi.median_filter(a, size=(min(7, len(t) // 2 * 2 - 1), 1), mode="nearest")
    w, lum = med(ph.at(X, Y)), med(ph.at(X, Y, ph.lum)) / 2.5  # a step of 8 in warmth counts like one of 20 in light
    cw, cl = (np.pad(np.cumsum(a, 1), ((0, 0), (1, 0))) for a in (w, lum))
    k = np.arange(9, len(o) - 8)                               # the step between o[k - 1] and o[k]
    side = lambda c: ((c[:, k + 8] - c[:, k + 1]) - (c[:, k - 1] - c[:, k - 8])) / 7
    D = np.maximum(side(cw), side(cl))
    top = np.maximum(D.max(1, keepdims=True), READS)
    at = o[k] - .05
    score = np.minimum(D / np.minimum(top, 1.8 * READS), .9) - .03 * np.abs(at) - .05 * at      # the first real step from the car's side
    pay = .35
    best, back = score[0], []
    for row in score[1:]:                                      # the path moves at most 0.1 m sideways each half metre
        c = np.stack([np.r_[-9, best[:-1]] - pay, best, np.r_[best[1:], -9] - pay])
        j = c.argmax(0)
        back.append(j)
        best = c[j, np.arange(len(best))] + row
    i = int(best.argmax())
    path = [i]
    for j in back[::-1]:
        i += int(j[i]) - 1
        path.append(i)
    path = np.array(path[::-1])
    return A + u * t[:, None] + nrm * at[path][:, None], D[np.arange(len(t)), path]


def _snap(c, u, L):
    """A side nearly along the campus grid (north-south, east-west) is laid along it, if its ends move under 0.4 m."""
    for ax in ((1.0, 0.0), (0.0, 1.0)):
        ax = np.array(ax) * (1 if u @ np.array(ax) >= 0 else -1)
        if u @ ax > .985 and L / 2 * abs(ax[0] * u[1] - ax[1] * u[0]) < .4:
            return ax
    return u


def _grid_runs(P, still):
    """The campus is laid out north-south and east-west. Where most of a stretch of a traced edge lies on one such
    line (within RUN_ON m) and the rest are bites and bulges under RUN_DEEP m deep and RUN_GAP m long (a parked car, a tree's
    shade, a walk's end), the whole stretch is that line; an edge that was measured (`still`) is not moved.
    P: points every 0.5 m round a ring; returned moved."""
    P = P.copy()
    n = len(P)
    taken = np.zeros(n, bool)
    d = np.roll(P, -3, 0) - np.roll(P, 3, 0)
    for _ in range(60):
        best = None
        for ax in (0, 1):
            h, along = P[:, ax], P[:, 1 - ax]
            level = np.abs(d[:, ax]) < .2 * np.abs(d[:, 1 - ax])
            ok = level & ~taken
            if ok.sum() < 20:
                continue
            lo = h[ok].min() - 1
            cnt = np.bincount(((h[ok] - lo) / .25).astype(int), minlength=4)
            cnt = np.convolve(cnt, [1, 1, 1], "same")
            for b in np.argsort(-cnt, kind="stable")[:12]:
                if cnt[b] < 16:
                    break
                x = float(np.median(h[ok & (np.abs(h - lo - (b + .5) * .25) < .4)]))
                on = np.flatnonzero((np.abs(h - x) < RUN_ON) & ~taken & ~(still & (np.abs(h - x) > .12)))
                deep = np.r_[0, np.cumsum((np.abs(h - x) > RUN_DEEP) | taken | still & level & (np.abs(h - x) > .12))]
                i = 0
                while i < len(on):
                    j = i
                    while j + 1 < len(on) and (on[j + 1] - on[j] == 1 or (
                            deep[on[j + 1]] == deep[on[j]] and .5 * (on[j + 1] - on[j]) < 3 * abs(along[on[j + 1]] - along[on[j]])
                            and abs(along[on[j + 1]] - along[on[j]]) < RUN_GAP)):
                        j += 1
                    a, c = on[i], on[j]
                    L = abs(along[c] - along[a])
                    off = float(np.abs(h[a:c + 1] - x).max()) if c > a else 0
                    if L >= LONG and (j - i + 1) * .5 >= .55 * L and off > .3 and (best is None or L > best[0]):
                        best = (L, ax, x, a, c)
                    i = j + 1
        if best is None:
            break
        _, ax, x, a, c = best
        t = P[a:c + 1, 1 - ax]
        P[a:c + 1, ax] = x
        P[a:c + 1, 1 - ax] = np.maximum.accumulate(t) if t[-1] > t[0] else np.minimum.accumulate(t)
        taken[a:c + 1] = True
    return P


def _ring(R, radius, ph=None, car_inside=True, fixed=None, photo=None, street=None):
    """A closed ring as straight sides and round corners. `radius(point, turn, is the corner's inside car surface)`."""
    R = np.asarray(R, float)
    if np.hypot(*(R[0] - R[-1])) < 1e-9:
        R = R[:-1]
    seg = np.hypot(*(np.roll(R, -1, 0) - R).T)
    P = np.vstack([a + (b - a) * np.linspace(0, 1, max(1, int(math.ceil(s / .5))), endpoint=False)[:, None]
                   for a, b, s in zip(R, np.roll(R, -1, 0), seg)])
    if len(P) < 8:
        return R
    # start at a corner: the point farthest from the middle
    P = np.roll(P, -int(np.hypot(*(P - P.mean(0)).T).argmax()), 0)
    still = fixed(P) if fixed is not None else np.zeros(len(P), bool)
    # a measured edge the ring follows for STILL m; crossing one, or touching a corner of a patch, does not count
    k = int(STILL / .5)
    wrap = np.r_[still, still, still]
    edge = np.flatnonzero(np.diff(np.r_[0, wrap.astype(np.int8), 0]))
    for i, j in zip(edge[::2], edge[1::2]):
        if j - i < k:
            wrap[i:j] = False
    still = wrap[len(still):2 * len(still)]
    P = _grid_runs(P, still) if ph is not None else P
    P, still = np.vstack([P, P[:1]]), np.r_[still, still[:1]]
    kept = street(P) if street is not None else np.zeros(len(P), bool)        # a fitted street's own kerb
    ccw = float(np.sum(P[:-1, 0] * P[1:, 1] - P[1:, 0] * P[:-1, 1])) > 0
    far = int(np.hypot(*(P - P[0]).T).argmax())
    def agrees(a, b, line):                                    # a measured edge is not moved
        off = np.abs((P[a:b + 1] - line[0]) @ np.array([-line[1][1], line[1][0]]))
        return not np.any(off[still[a:b + 1]] > .6)

    read = {}                                                  # sides read on the photo: {(from, to): line}
    if ph is not None:
        big = sorted(set(_dp(P, 0, far, REACH) + _dp(P, far, len(P) - 1, REACH)))
        for a, b in zip(big[:-1], big[1:]):
            L = math.dist(P[a], P[b])
            if L < LONG or np.mean(still[a:b + 1]) > .3:
                continue                                       # short, or measured
            k = max(1, (b - a) // 10)
            Q = P[a + k:b - k + 1]
            u = (P[b] - P[a]) / L
            t, h = (Q - P[a]) @ u, (Q - P[a]) @ np.array([-u[1], u[0]])
            r1, r2 = (h - np.polyval(np.polyfit(t, h, n), t) for n in (1, 2))
            if len(Q) < 8 or r1.std() < .2 or (r2 ** 2).sum() < .5 * (r1 ** 2).sum() and r2.std() < .5:
                continue                                       # already straight, or a bend
            got = _photo_side(ph, P[a], P[b], ccw == car_inside)
            if got and np.median(np.abs((Q - got[0]) @ np.array([-got[1][1], got[1][0]]))) > NEAR:
                got = None                                     # most of the traced edge must lie by the line
            if got is None and L >= 1.5 * LONG and max(abs(u)) > .99 and np.percentile(np.abs(h - np.median(h)), 85) < SHIFT:
                # the photo shows no kerb there: along the campus grid, through the middle of the traced edge
                ax = np.round(u)
                got = (P[a] + P[b]) / 2 * np.abs(ax) + np.median(Q, 0) * (1 - np.abs(ax)), ax
            if got and agrees(a, b, got):
                read[a, b] = got
    cuts = set(_dp(P, 0, far, WOBBLE) + _dp(P, far, len(P) - 1, WOBBLE))
    for a, b in read:
        cuts = {i for i in cuts if not a < i < b} | {a, b}
    cuts = sorted(cuts)
    fine = []
    for a, b in zip(cuts[:-1], cuts[1:]):
        fine += [a] if (a, b) in read or np.mean(still[a:b + 1]) <= .3 and _line(P[a:b + 1])[3] and agrees(a, b, _line(P[a:b + 1])) else _dp(P, a, b, FINE)[:-1]
    fine.append(len(P) - 1)
    # neighbours that are one line together are one side
    merged = True
    while merged and len(fine) > 4:
        merged = False
        best = None
        for i in range(1, len(fine) - 1):
            a, b, c = fine[i - 1], fine[i], fine[i + 1]
            if (a, b) in read or (b, c) in read:
                continue
            u1, u2 = P[b] - P[a], P[c] - P[b]
            L1, L2 = np.hypot(*u1), np.hypot(*u2)
            turn = abs(math.atan2(u1[0] * u2[1] - u1[1] * u2[0], u1 @ u2))
            if min(L1, L2) > 2.5 and turn > .5:
                continue
            mid, u, L, one = _line(P[a:c + 1])
            if not agrees(a, c, (mid, u)):
                continue
            if np.mean(still[a:c + 1]) > .3 and len(_dp(P, a, c, .25)) > 2:
                continue
            if one and L > .8 * (L1 + L2) and (best is None or turn < best[0]):
                best = (turn, i)
        if best:
            del fine[best[1]]
            merged = True
    sides = []
    for a, b in zip(fine[:-1], fine[1:]):
        if (a, b) in read:
            c, u = read[a, b]
            sides.append([c, _snap(c, u, math.dist(P[a], P[b])), P[a], P[b]])
            continue
        c, u, L, _ = _line(P[a:b + 1]) if b - a > 3 else ((P[a] + P[b]) / 2, None, float(np.hypot(*(P[b] - P[a]))), True)
        if u is None:
            if L < 1e-6:
                continue
            u = (P[b] - P[a]) / L
        u = u if np.mean(still[a:b + 1]) > .5 else _snap(c, u, L)
        if photo is not None and L >= READ and np.mean(kept[a:b + 1]) < .3:
            A, B = (c + ((q - c) @ u) * u for q in (P[a], P[b]))
            Q, seen = kerb_path(photo, A, B, ccw == car_inside)
            if np.mean(seen > READS) > .4:                     # on the kerb the photo shows, as few straight lines as it takes
                cut = _dp(Q, 0, len(Q) - 1, .25)
                for i, j in zip(cut[:-1], cut[1:]):
                    if np.hypot(*(Q[j] - Q[i])) < 1:
                        continue
                    ci, ui, Li, _ = _line(Q[i:j + 1]) if j - i > 3 else ((Q[i] + Q[j]) / 2, (Q[j] - Q[i]) / math.dist(Q[i], Q[j]), 1, 1)
                    sides.append([ci, _snap(ci, ui, Li), Q[i], Q[j]])
                continue
        sides.append([c, u, P[a], P[b]])
    V = []
    for s, t in zip(sides, sides[1:] + sides[:1]):
        corner, x = s[3], None
        cr = s[1][0] * t[1][1] - s[1][1] * t[1][0]
        if abs(cr) > .12:
            k = ((t[0] - s[0])[0] * t[1][1] - (t[0] - s[0])[1] * t[1][0]) / cr
            x = s[0] + k * s[1]
        if x is not None and np.hypot(*(x - corner)) < 3.5:
            V.append(x)
        else:                                                  # two nearly parallel sides: a short joint between them
            a, b = s[0] + ((corner - s[0]) @ s[1]) * s[1], t[0] + ((corner - t[0]) @ t[1]) * t[1]
            V += [(a + b) / 2] if np.hypot(*(a - b)) < .3 else [a, b]
    V = np.array(V)
    keep = np.hypot(*(np.roll(V, -1, 0) - V).T) > .15
    V = V[keep]
    return _fillet(V, radius) if len(V) >= 3 else R


def _fillet(V, radius):
    """Every corner of a closed polygon rounded: a slight bend as widely as its sides allow, so that a row of them is a curve."""
    n, out = len(V), []
    E = np.roll(V, -1, 0) - V
    L = np.hypot(*E.T)
    ccw = np.sum(V[:, 0] * np.roll(V[:, 1], -1) - np.roll(V[:, 0], -1) * V[:, 1]) > 0
    for i in range(n):
        u, w = E[i - 1] / L[i - 1], E[i] / L[i]
        turn = math.atan2(u[0] * w[1] - u[1] * w[0], float(np.clip(u @ w, -1, 1)))
        room = .49 * min(L[i - 1], L[i])
        if abs(turn) < .02 or abs(turn) > 3.0:
            out.append(V[i])
            continue
        tan = math.tan(abs(turn) / 2)
        r = min(room / tan, 120.0 if abs(turn) < .5 else 15.0) if abs(turn) < 1.0 else min(radius(V[i], turn, (turn > 0) == ccw), room / tan)
        r = min(r, 120.0)
        a = V[i] - u * r * tan
        side = 1 if turn > 0 else -1
        C = a + side * r * np.array([-u[1], u[0]])
        k = max(2, int(math.ceil(abs(turn) * r / .6)), int(math.ceil(abs(turn) / .2)))
        k = min(k, 24)
        for f in np.linspace(0, turn, k + 1):
            d = a - C
            out.append(C + np.array([d[0] * math.cos(f) - d[1] * math.sin(f), d[0] * math.sin(f) + d[1] * math.cos(f)]))
    return np.array(out)


# Blocks the fit got wrong, read by hand on the photo with its shades lifted (tests/campus_streets_check.py holds the
# campus to these too): (street, x of the block's middle +/- 25 m) -> width, middle line
READ_BY_HAND = {
    # 25 Dec 2026: kerbs at y -154.9 to -155.3 and -163.6 to -164.0, x 336 to 400; the fit had 6 kerb readings and
    # took the dark strip of the parked cars' shade for street (10.05 m)
    ("172nd Street", 367): (8.65, [[329.54, -160.9], [337.72, -159.25], [399.98, -159.65]]),
}


def _by_hand(b):
    mid = (b["line"][0][0] + b["line"][-1][0]) / 2
    for (street, x), (w, line) in READ_BY_HAND.items():
        if b["street"] == street and abs(mid - x) < 25:
            return dict(b, width_m=w, line=line)
    return b


def streets():
    """The fitted streets as one shape, their blocks, and the corners' radii."""
    import shapely
    doc = json.loads(FIT.read_text())
    blocks = []
    for b in map(_by_hand, doc["blocks"]):
        line = shapely.LineString(b["line"])
        if len(b["line"]) > 2:                                 # its bends as curves: straight, then circular, then straight
            P = np.array(b["line"])
            closed = _fillet(np.vstack([P, P[::-1][1:-1] + 1e-7]), lambda *_: 0.0)
            stop = int(np.hypot(*(closed - P[-1]).T).argmin())
            line = shapely.LineString(np.vstack([P[:1], closed[1:stop], P[-1:]]))
        blocks.append((b["street"], line, b["width_m"]))
    # a block ends flat half a street past the crossing's middle: the crossing itself is covered by both streets
    shape = shapely.union_all([ln.buffer(w / 2, cap_style="flat", join_style="mitre") for _, ln, w in blocks]
                              + [shapely.Point(ln.coords[k]).buffer(.45 * w) for _, ln, w in blocks for k in (0, -1)])
    return shape, blocks, doc["corners"]


def _aprons(car, shape, ph):
    """The last metres of a drive, between a car park and a fitted street, that the traced outline left raised: a
    concrete apron with the sidewalk across it is as light as the sidewalk. Between two car surfaces up to APRON m
    apart, what the photo shows as paving at least a lane wide from one to the other is drive."""
    import contourpy
    import shapely
    from shapely.geometry import Polygon
    gap = shape.buffer(APRON).difference(car).intersection(car.difference(shape.buffer(1.0)).buffer(APRON))
    out = []
    for g in shapely.get_parts(gap):
        if g.geom_type != "Polygon" or g.area < 6:
            continue
        x0, y0, x1, y1 = g.buffer(1.0).bounds
        xs, ys = np.arange(x0, x1 + .3, .3), np.arange(y0, y1 + .3, .3)
        X, Y = np.meshgrid(xs, ys)
        paved = ph.ndi.binary_closing((ph.at(X, Y) < 18.5) & (ph.at(X, Y, ph.lum) > 122), iterations=2).astype(np.float32) * shapely.contains_xy(g.buffer(.6), X, Y)
        pts, offs = contourpy.contour_generator(x=xs, y=ys, z=paved, fill_type="OuterOffset").filled(.5, 2.0)
        for p, o in zip(pts, offs):
            q = Polygon(p[o[0]:o[1]]).buffer(0).intersection(g.buffer(.6))
            q = q.buffer(-LANE / 2 - .1, join_style="mitre").buffer(LANE / 2 + .1, join_style="mitre")
            for r in shapely.get_parts(q):
                if r.geom_type == "Polygon" and r.area > 8 and r.distance(shape) < .6 and r.distance(car.difference(shape.buffer(1.0))) < .6 \
                        and r.boundary.intersection(shape.buffer(.8)).length < 28:
                    out.append(r)
    return out


def clean(car, house_blocks=(), other_streets=(), measured=()):
    """car: every car surface as traced and patched (a shapely shape, metres). measured: outlines whose edges were read
    off the photo or the lidar one by one (site patches): they stay where they are. Returns it with clean edges."""
    import shapely
    from shapely.geometry import MultiPolygon, Polygon
    shape, blocks, corners = streets()
    ph = _Photo()
    parts = lambda g: [p for p in shapely.get_parts(g) if p.geom_type == "Polygon" and p.area > .5]
    # 1. what is not a fitted street: nothing narrower than a lane, no stubs of house drives, nothing among the houses
    rest = shapely.difference(car, shape.buffer(.3))
    rest = rest.buffer(-LANE / 2, join_style="mitre").buffer(LANE / 2, join_style="mitre")
    homes = shapely.union_all([Polygon(p) for p in house_blocks]) if len(house_blocks) else Polygon()
    near = shape.buffer(STUB)
    keep = []
    for p in parts(rest):
        if p.area < 20 or p.difference(near).area < STUB_AREA or p.intersection(homes).area > .6 * p.area:
            continue
        keep.append(p)
    # the same for the streets that are not fitted (their lines: other_streets)
    if len(other_streets):
        line = shapely.union_all([shapely.LineString(p) for p in other_streets])
        own, far_ = line.buffer(9.5), line.buffer(9.5 + STUB)
        whole = shapely.union_all(keep)
        off = [p for p in parts(whole.difference(own)) if p.difference(far_).area < STUB_AREA and p.distance(own) < .01 and p.area < 150]
        gone = shapely.union_all(off).buffer(.01) if off else Polygon()
        keep = parts(whole.difference(gone))
    keep += _aprons(shapely.union_all(keep + [shape]), shape, ph)
    # 2. the drives run into the streets, and notches narrower than a walk are closed
    joined = shapely.union_all([p.buffer(.8, join_style="mitre").intersection(shape.buffer(.9)).union(p) for p in keep] + [shape])
    joined = joined.buffer(.6, join_style="mitre").buffer(-.6, join_style="mitre")
    # 3. every ring as straight sides and round corners
    at = np.array([c["at"] for c in corners])
    known = [c["radius_m"] for c in corners if c["radius_m"]]
    usual = float(np.median(known))
    kerb = shape.boundary

    def radius(q, turn, inside_is_car):
        d = np.hypot(*(at - q).T)
        i = int(d.argmin())
        if d[i] < 3.0:
            return corners[i]["radius_m"] or usual
        if not inside_is_car and kerb.distance(shapely.Point(q)) < .6:
            return THROAT_R                                    # a drive leaves a street
        return LOT_R if inside_is_car else ISLAND_R
    ph = _Photo()
    shapely.prepare(kerb)
    known_edges = shapely.union_all([kerb] + [Polygon(p).exterior for p in measured])
    shapely.prepare(known_edges)
    street = lambda P: shapely.distance(known_edges, shapely.points(P)) < .3
    own_kerb = lambda P: shapely.distance(kerb, shapely.points(P)) < .3
    out = []
    for p in parts(joined):
        if p.area < 20:
            continue
        outer = Polygon(_ring(p.exterior.coords, radius, ph, True, street, ph, own_kerb)).buffer(0)
        holes = []
        for h in p.interiors:
            if Polygon(h).area >= 4:
                # a city block is a hole in the streets, its car parks' sides are read like any other; an island is not
                big = Polygon(h).area > BLOCK
                q = Polygon(_ring(h.coords, lambda pt, turn, car_in: radius(pt, turn, not car_in), ph if big else None, False,
                                  street, ph, own_kerb)).buffer(0)
                holes.append(q if q.area > .5 * Polygon(h).area else Polygon(h))
        if outer.area < .5 * Polygon(p.exterior).area:
            outer = Polygon(p.exterior)
        out.append((outer.area, outer.difference(shapely.union_all(holes)) if holes else outer))
    return MultiPolygon([q for _, g in out for q in parts(g)])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fit", action="store_true", required=True)
    ap.parse_args()
    FIT.write_text(json.dumps(fit(), separators=(",", ":")).replace('{"street"', '\n{"street"').replace('{"at"', '\n{"at"') + "\n")
