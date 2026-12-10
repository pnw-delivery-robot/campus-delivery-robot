#!/usr/bin/env python3
"""Where do the campus building outlines sit against the 2018 lidar roofs? Measures; changes nothing.

    python tools/campus_building_fit.py                  # a table per building, the overall shift
    python tools/campus_building_fit.py --json out.json  # the same as numbers, wall by wall
    python tools/campus_building_fit.py --look DIR       # pictures: lidar roof points with the outline drawn,
                                                         # the 2023 photo round three buildings, a summary
    python tools/campus_building_fit.py --cut NAME       # a moved building's outline cut back to the neighbours it overlaps

On 10 Dec 2026 OpenStreetMap's walk lines were found to lie about 0.8 m west and 0.7 m north of their concrete
on the 2023 IndianaMap aerial (docs/reports/2026-12-10-campus-walk-lines/). The building outlines come from the
same OSM extract. This measures them against the roofs in the 2018 lidar point tiles: a lidar point sits where
the roof is, while a roof in an aerial photo leans away from the camera (here up to a third of the building's
height, and in different directions across the campus).

How:
  * roof points: first returns more than 2.5 m above the bare-earth model that lie on a plane (the first returns
    within 1.5 m vary in height by under 0.3 m, median absolute) and of which under 30 % of the pulses near
    them split into several returns. Trees fail both. The survey has no building class (classes 1, 2, 7 only).
  * one wall: every straight piece of outline 8 m or longer, less 1.5 m at each end. Across it, from 4 m inside
    to 4 m outside, the share of the first returns in each 0.25 m band that are roof (trees count as neither).
    Points nearer another wall of the outline, or inside another building, are left out; a wall with another
    building beyond it is not read. A band outside with no point at all is ground the wall hides from the
    laser: no roof. The roof edge is where the share falls from its level inside to its level outside (the
    area under the normalised step), from every point along the wall; its spread is a bootstrap over 2 m
    pieces. A second reading uses roof points alone: per metre along the wall the last roof point before a gap
    of over 1.2 m, the median over the wall (short by about half a point spacing on every side).
  * one building: offset_i = n_i . shift + grow (+ turn with 6 walls or more), weighted least squares over its
    walls, n_i the outward normal of wall i. An eave, the laser's spot size, or an outline drawn on the walls
    rather than the roof edge make a building wider or narrower on every side alike: that is `grow`, and it
    does not move `shift`. Only an eave or canopy deeper on one side than on the other leaks into `shift`
    (half the difference). Walls more than 3 robust spreads (at least 0.5 m) off the fit are dropped one at a
    time. A shift along an axis is trusted only when walls facing both ways along it were read (marked * when
    not: it then rests on the other axis's grow).
  * the 2018 lidar against the 2023 photo: ground-return brightness against the photo's brightness (edges of
    both, cross-correlated) in 60 m squares off buildings and trees (30 m on the 15 cm route picture), so the
    buildings' shift can be compared with the walk lines' (read on the photo).
  * the datum: NAD83(2011) minus ITRF2008 (about WGS 84 as GPS and OSM's imagery use it) at this place, by
    NGS's 14-parameter transformation (Pearson and Snay 2013). IndianaMap's photo and the USGS lidar are NAD83
    survey products; OpenStreetMap is drawn over imagery placed in WGS 84.
  * what a move would touch: metres of the committed route graph's walk lines inside each measured outline
    and within 1 m outside it, as it is and moved by its fit.

Inputs (committed): worlds_src/indiana/lidar/*.laz, campus_dem_2018.npz, campus_ortho_2023.jpg,
route_ortho_2023_15cm.jpg, meta.json; worlds_src/pnw_hammond_osm.json; worlds_src/pnw_hammond_extra.yaml;
cart_navigation/graphs/pnw_hammond.geojson. Needs: numpy, scipy, laspy[lazrs], pillow, pyyaml, shapely,
matplotlib. No built campus needed. About 10 s. The numbers are about the model's inputs, not the real cart.
"""
from __future__ import annotations

import argparse
import glob
import json
import math
from pathlib import Path

import numpy as np
import yaml
from matplotlib.path import Path as MplPath
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "worlds_src"
IND = SRC / "indiana"

ROOF_MIN_HAG = 2.5      # m above the bare-earth model
PLANE_R = 1.5           # m: neighbourhood of a roof point
PLANE_MAD = 0.3         # m: median absolute height deviation in it, at most
PLANE_MULTI = 0.3       # share of split pulses in it, at most (trees: about half)
MIN_EDGE = 8.0          # m: shorter pieces of outline are not measured
TRIM = 1.5              # m left out at each end of an edge (corners)
REACH_IN, REACH_OUT = 4.0, 4.0   # m read inside and outside an edge
BAND = 0.25             # m
PIECE = 2.0             # m: bootstrap unit along an edge
MIN_ROOF_POINTS = 30    # roof points inside an edge, at least
PLATEAU = 1.0           # m at each end of the profile that give its inside and outside level
STEP_MIN = 0.5          # inside level minus outside level, at least
MODEL_SIGMA = 0.15      # m added to every edge's own spread in the building fit (walls are not straight lines)
DROP_K, DROP_MIN = 3.0, 0.5
TILES = {"img": 60.0, "route_img": 30.0}   # m: squares for the lidar-photo registration, per picture
REG_RES = 0.25          # m
REG_REACH = 3.0         # m: largest shift looked for

# Walk lines against the 2023 aerial, docs/reports/2026-12-10-campus-walk-lines/: the correction they needed.
WALK_LINES = {"east_m": 0.83, "east_q": (0.58, 0.98), "n_ns": 35,
              "north_m": -0.70, "north_q": (-0.97, -0.53), "n_ew": 16}


# ---------------------------------------------------------------------------------------------- inputs
def frame():
    meta = json.loads((IND / "meta.json").read_text())
    lat0, lon0 = meta["lat0"], meta["lon0"]
    return meta, lat0, lon0, math.cos(math.radians(lat0)) * 111320, 110574


def load_points():
    """Every lidar point in campus metres (east, north of the SULB centre), with its height above bare earth."""
    import laspy
    meta, lat0, lon0, kx, ky = frame()
    cols = []
    for f in sorted(glob.glob(str(IND / "lidar" / "*.laz"))):
        l = laspy.read(f)
        cols.append(np.c_[np.asarray(l.x), np.asarray(l.y), np.asarray(l.z), np.asarray(l.intensity),
                          np.asarray(l.classification), np.asarray(l.return_number),
                          np.asarray(l.number_of_returns)])
    P = np.vstack(cols)
    x = (P[:, 0] / 20037508.34 * 180 - lon0) * kx
    y = (np.degrees(2 * np.arctan(np.exp(P[:, 1] / 20037508.34 * math.pi)) - math.pi / 2) - lat0) * ky
    d = np.load(IND / "campus_dem_2018.npz")
    dem = d["z_m"].astype(float) / 100 + float(d["min_ft"]) * 0.3048
    H, W = dem.shape
    e = meta["dem"]["ext"]
    X0, X1 = (e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx
    Y0, Y1 = (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky
    c = np.clip(((x - X0) / (X1 - X0) * W).astype(int), 0, W - 1)
    r = np.clip(((Y1 - y) / (Y1 - Y0) * H).astype(int), 0, H - 1)
    return {"x": x, "y": y, "z": P[:, 2], "hag": P[:, 2] - dem[r, c], "i": P[:, 3], "cls": P[:, 4].astype(int),
            "rn": P[:, 5].astype(int), "nr": P[:, 6].astype(int)}


def classify(P):
    """roof: planar first returns high above ground. other: first returns that count as 'not roof' (ground,
    lawn, cars, low walls). Trees and anything else high and rough are neither."""
    first = P["rn"] == 1
    high = first & (P["cls"] == 1) & (P["hag"] > ROOF_MIN_HAG)
    idx = np.nonzero(high)[0]
    T = cKDTree(np.c_[P["x"][idx], P["y"][idx]])
    z, multi = P["z"][idx], P["nr"][idx] > 1
    roof_h = np.zeros(len(idx), bool)
    for k, nb in enumerate(T.query_ball_point(np.c_[P["x"][idx], P["y"][idx]], PLANE_R)):
        if len(nb) >= 4:
            zz = z[nb]
            roof_h[k] = np.median(np.abs(zz - np.median(zz))) < PLANE_MAD and multi[nb].mean() < PLANE_MULTI
    roof = np.zeros(len(P["x"]), bool)
    roof[idx[roof_h]] = True
    other = first & ~high & (P["cls"] != 7)
    return roof, other


MODEL = False      # --model: measure the outlines the generator builds now


def buildings(model=None):
    """The outlines to measure: OpenStreetMap's own (pnw_hammond_osm.json), then pnw_hammond_extra.yaml's. With
    --model, the ones the generator builds now (truth.json `buildings`): OSM's moved by `building_moves`, an
    outline in `building_info` in place of OSM's, then the extra ones."""
    model = MODEL if model is None else model
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    if model:
        import campus_buildings as cb
        osm = cb.load_osm(extra)
    else:
        osm = json.loads((SRC / "pnw_hammond_osm.json").read_text())
    info = extra.get("building_info") or {}
    out = []
    for b in osm["buildings"]:
        own = (info.get(b["name"]) or {}).get("pts")
        if model and own:
            out.append({"name": b["name"], "pts": own, "source": "building_info (traced on this lidar)", "osm": False})
        else:
            src = "OpenStreetMap" + (", moved %+.2f %+.2f" % tuple(b["moved_m"]) if b.get("moved_m") else "")
            out.append({"name": b["name"], "pts": b["pts"], "source": src, "osm": True, "replaced": bool(own)})
    for b in extra["buildings"]:
        src = "pnw_hammond_extra.yaml (approximate drawing)" if b.get("approximate") else \
            "pnw_hammond_extra.yaml (traced on this lidar: a check of the method)"
        out.append({"name": b["name"], "pts": b["pts"], "source": src, "osm": False})
    return out


# ---------------------------------------------------------------------------------------------- one edge
def ccw(pts):
    p = np.asarray(pts, float)
    if np.allclose(p[0], p[-1]):
        p = p[:-1]
    area = 0.5 * np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1])
    return p if area > 0 else p[::-1]


def seg_dist(px, py, a, b):
    ab = b - a
    L2 = ab @ ab
    t = np.clip(((px - a[0]) * ab[0] + (py - a[1]) * ab[1]) / L2, 0, 1)
    return np.hypot(px - a[0] - t * ab[0], py - a[1] - t * ab[1])


def edges_of(poly):
    """Straight pieces of a counter-clockwise outline (consecutive segments within 3 degrees joined)."""
    n = len(poly)
    segs = [(poly[i], poly[(i + 1) % n]) for i in range(n)]
    merged = []
    for a, b in segs:
        if merged:
            a0, b0 = merged[-1]
            u0, u1 = (b0 - a0) / np.linalg.norm(b0 - a0), (b - a) / np.linalg.norm(b - a)
            if np.linalg.norm(b - a) > 1e-6 and abs(math.degrees(math.atan2(u0[0] * u1[1] - u0[1] * u1[0], u0 @ u1))) < 3:
                merged[-1] = (a0, b)
                continue
        merged.append((a, b))
    out = []
    for k, (a, b) in enumerate(merged):
        L = float(np.linalg.norm(b - a))
        if L < 1e-6:
            continue
        u = (b - a) / L
        out.append({"k": k, "a": a, "b": b, "L": L, "u": u, "n": np.array([u[1], -u[0]])})  # outward for CCW
    return out


def profile(dd, is_roof, w=None):
    """Share of roof per band from REACH_IN inside to REACH_OUT outside; NaN where no point."""
    bins = np.arange(-REACH_IN, REACH_OUT + 1e-9, BAND)
    w = np.ones(len(dd)) if w is None else w
    n_all = np.histogram(dd, bins, weights=w)[0]
    n_roof = np.histogram(dd[is_roof], bins, weights=w[is_roof])[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        f = np.where(n_all > 0, n_roof / n_all, np.nan)
    return bins, f, n_all


def step_edge(bins, f):
    """Where the profile steps from its inside level to its outside level (metres, + outward), or None.
    A band outside the outline with no point at all is ground hidden behind the wall from the laser: no roof
    (a roof is never hidden from above). Inside, an empty band is filled from its neighbours."""
    mid = 0.5 * (bins[:-1] + bins[1:])
    f = np.where(np.isnan(f) & (mid > -0.5), 0.0, f)
    ok = ~np.isnan(f)
    if ok.sum() < len(f) * 0.6:
        return None
    f = np.interp(mid, mid[ok], f[ok])
    k = int(round(PLATEAU / BAND))
    f_in, f_out = f[:k].mean(), f[-k:].mean()
    if f_in - f_out < STEP_MIN:
        return None
    g = np.clip((f - f_out) / (f_in - f_out), 0, 1)
    return float(-REACH_IN + g.sum() * BAND), float(f_in), float(f_out)


def outermost(t, d, r):
    """Second reading, from roof points alone: per metre along the edge the last roof point before a gap of
    more than 1.2 m, walking out from inside; the median over the edge. It reads about half a point spacing
    short on every side (0.2 to 0.5 m), which goes into `grow`, not into the shift."""
    out = []
    for k in np.unique(np.floor(t[r]).astype(int)):
        dd = np.sort(d[r & (np.floor(t).astype(int) == k)])
        if (dd < -1.0).sum() < 2:
            continue
        j = int(np.nonzero(dd < -1.0)[0][-1])
        while j + 1 < len(dd) and dd[j + 1] - dd[j] <= 1.2:
            j += 1
        out.append(dd[j])
    return (float(np.median(out)), len(out)) if len(out) >= 5 else (None, len(out))


def edge_offset(P, roof, other, tree_xy, edge, poly_edges, other_polys, rng):
    a, u, n, L = edge["a"], edge["u"], edge["n"], edge["L"]
    if L < MIN_EDGE:
        return None
    mid = a + u * L / 2
    idx = np.array(tree_xy.query_ball_point(mid, L / 2 + max(REACH_IN, REACH_OUT) + 1), int)
    if not len(idx):
        return None
    px, py = P["x"][idx], P["y"][idx]
    t = (px - a[0]) * u[0] + (py - a[1]) * u[1]
    d = (px - a[0]) * n[0] + (py - a[1]) * n[1]
    keep = (t > TRIM) & (t < L - TRIM) & (d > -REACH_IN) & (d < REACH_OUT) & (roof[idx] | other[idx])
    # nearest edge of this outline must be this one (concave corners, courtyards)
    own = seg_dist(px, py, edge["a"], edge["b"])
    for e2 in poly_edges:
        if e2["k"] != edge["k"]:
            keep &= own <= seg_dist(px, py, e2["a"], e2["b"]) + 1e-9
    for poly in other_polys:
        keep &= ~poly.contains_points(np.c_[px, py])
    idx, t, d = idx[keep], t[keep], d[keep]
    r = roof[idx]
    if (r & (d < 0)).sum() < MIN_ROOF_POINTS:
        return {"skip": "too few roof points inside"}
    # another building beyond this wall (a shared wall): nothing to read
    tt = rng.uniform(TRIM, L - TRIM, 2000)
    dd = rng.uniform(0.25, 3.0, 2000)
    q = np.c_[a[0] + u[0] * tt + n[0] * dd, a[1] + u[1] * tt + n[1] * dd]
    beyond = np.zeros(len(q), bool)
    for poly in other_polys:
        beyond |= poly.contains_points(q)
    if beyond.mean() > 0.4:
        return {"skip": "another building beyond this wall"}
    bins, f, n_all = profile(d, r)
    s = step_edge(bins, f)
    if s is None:
        return {"skip": "no clear step from roof to ground"}
    e, f_in, f_out = s
    # bootstrap over 2 m pieces along the edge
    piece = (t // PIECE).astype(int)
    ids = np.unique(piece)
    boot = []
    for _ in range(200):
        pick = rng.choice(ids, len(ids))
        w = np.bincount(np.searchsorted(ids, pick), minlength=len(ids))[np.searchsorted(ids, piece)].astype(float)
        sb = step_edge(*profile(d, r, w)[:2])
        if sb is not None:
            boot.append(sb[0])
    sig = float(np.std(boot)) if len(boot) > 20 else 1.0
    o2, n2 = outermost(t, d, r)
    return {"offset": e, "sigma": sig, "f_in": f_in, "f_out": f_out, "points": int(len(idx)),
            "roof_points": int(r.sum()), "outermost": o2, "outermost_n": n2,
            "profile": [None if np.isnan(v) else round(float(v), 3) for v in f]}


# ---------------------------------------------------------------------------------------------- one building
def fit_building(edges, centroid, key="offset"):
    """offset_i = n_i . shift + grow (+ turn * n_i . perp(m_i - c)); weighted, edges far off dropped one at a
    time. `turn` only with 6 edges or more. key: "offset" (the step) or "outermost" (the last roof point)."""
    use = [e for e in edges if e.get(key) is not None]
    dropped = []

    def sigma(e):
        return math.sqrt((e["sigma"] if key == "offset" else 0.25) ** 2 + MODEL_SIGMA ** 2)
    while True:
        turn = len(use) >= 6
        if len(use) < 4:
            return None
        A = np.array([[e["n"][0], e["n"][1], 1.0] + ([turn_row(e, centroid)] if turn else []) for e in use])
        y = np.array([e[key] for e in use])
        w = 1 / np.array([sigma(e) ** 2 for e in use])
        sw = np.sqrt(w)
        if np.linalg.matrix_rank(A * sw[:, None]) < A.shape[1]:
            return None
        x, *_ = np.linalg.lstsq(A * sw[:, None], y * sw, rcond=None)
        res = y - A @ x
        mad = 1.4826 * np.median(np.abs(res - np.median(res)))
        lim = max(DROP_K * mad, DROP_MIN)
        worst = int(np.argmax(np.abs(res)))
        if abs(res[worst]) > lim and len(use) > A.shape[1] + 1:
            dropped.append(use.pop(worst))
            continue
        cov = np.linalg.inv((A * w[:, None]).T @ A)
        dof = len(use) - A.shape[1]
        scale = max(1.0, float((res ** 2 * w).sum() / dof)) if dof > 0 else 1.0
        se = np.sqrt(np.diag(cov) * scale)
        out = {"east": float(x[0]), "north": float(x[1]), "grow": float(x[2]),
               "se_east": float(se[0]), "se_north": float(se[1]), "se_grow": float(se[2]),
               "edges_used": len(use), "edges_dropped": len(dropped),
               "rms": float(np.sqrt(np.mean(res ** 2))), "turn_fitted": turn}
        if turn:
            out["turn_deg"] = float(math.degrees(x[3]))
            out["se_turn_deg"] = float(math.degrees(se[3]))
        # a shift along an axis needs walls facing both ways along it; with one side only it rests on the
        # other axis's grow, which an eave or a canopy on one side can upset
        for ax, k in (("east", 0), ("north", 1)):
            both = any(e["n"][k] > 0.5 for e in use) and any(e["n"][k] < -0.5 for e in use)
            out[ax + "_both_sides"] = bool(both)
        if key == "offset":
            for e, rr in zip(use, res):
                e["residual"] = float(rr)
            for e in dropped:
                e["dropped"] = True
        return out


def turn_row(e, c):
    return float(e["n"] @ np.array([-(e["m"][1] - c[1]), e["m"][0] - c[0]]))


def pooled_fit(results):
    """One shift for every building, each with its own grow (and turn where it has one)."""
    fitted = [r for r in results if r.get("fit")]
    rows, ys, ws = [], [], []
    cols = 2
    for r in fitted:
        r["_col"] = cols
        cols += 2 if r["fit"]["turn_fitted"] else 1
    for r in fitted:
        for e in r["edges"]:
            if "offset" not in e or e.get("dropped"):
                continue
            row = np.zeros(cols)
            row[0], row[1] = e["n"]
            row[r["_col"]] = 1.0
            if r["fit"]["turn_fitted"]:
                row[r["_col"] + 1] = turn_row(e, r["centroid"])
            rows.append(row)
            ys.append(e["offset"])
            ws.append(1 / (e["sigma"] ** 2 + MODEL_SIGMA ** 2))
    for r in fitted:
        del r["_col"]
    A, y, w = np.array(rows), np.array(ys), np.array(ws)
    sw = np.sqrt(w)
    x, *_ = np.linalg.lstsq(A * sw[:, None], y * sw, rcond=None)
    res = y - A @ x
    cov = np.linalg.inv((A * w[:, None]).T @ A)
    scale = max(1.0, float((res ** 2 * w).sum() / max(len(y) - A.shape[1], 1)))
    se = np.sqrt(np.diag(cov) * scale)
    return {"east": float(x[0]), "north": float(x[1]), "se_east": float(se[0]), "se_north": float(se[1]),
            "edges": int(len(y)), "buildings": len(fitted), "rms": float(np.sqrt(np.mean(res ** 2)))}


def measure(P, roof, other, rng):
    T = cKDTree(np.c_[P["x"], P["y"]])
    bl = buildings()
    polys = [MplPath(ccw(b["pts"])) for b in bl]
    results = []
    for j, b in enumerate(bl):
        poly = ccw(b["pts"])
        others = [polys[k] for k in range(len(bl)) if k != j]
        es = edges_of(poly)
        c = poly.mean(axis=0)
        inside = MplPath(poly).contains_points(np.c_[P["x"], P["y"]])
        n_roof_in = int((roof & inside).sum())
        rec = {"name": b["name"], "source": b["source"], "osm": b["osm"], "replaced": b.get("replaced", False),
               "centroid": c, "roof_points_inside": n_roof_in,
               "area_m2": float(0.5 * abs(np.sum(poly[:, 0] * np.roll(poly[:, 1], -1)
                                                 - np.roll(poly[:, 0], -1) * poly[:, 1])))}
        if n_roof_in < 200:
            rec["skip"] = "no roof in the lidar (outside the tiles, or built after 2018)"
            rec["edges"] = []
            results.append(rec)
            continue
        out = []
        for e in es:
            e = dict(e, m=e["a"] + e["u"] * e["L"] / 2)
            r = edge_offset(P, roof, other, T, e, es, others, rng)
            if r:
                e.update(r)
            elif e["L"] < MIN_EDGE:
                e["skip"] = "shorter than %.0f m" % MIN_EDGE
            out.append(e)
        rec["edges"] = out
        rec["heights"] = float(np.median(P["hag"][roof & inside]))
        rec["fit"] = fit_building(out, c)
        rec["fit_outermost"] = fit_building(out, c, key="outermost")
        results.append(rec)
    return results


# ---------------------------------------------------------------------------------------------- lidar vs photo
def photo_grid(key):
    meta, lat0, lon0, kx, ky = frame()
    e = meta[key]["ext"]
    box = ((e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx, (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky)
    img = np.asarray(Image.open(IND / meta[key]["file"]).convert("L"), float)
    return img, box


def sample(img, box, X, Y):
    x0, x1, y0, y1 = box
    H, W = img.shape
    u = (X - x0) / (x1 - x0) * W - 0.5
    v = (y1 - Y) / (y1 - y0) * H - 0.5
    return ndi.map_coordinates(img, [v, u], order=1, mode="constant", cval=np.nan)


def lidar_vs_photo(P, roof, key):
    """Shift that puts the lidar's ground brightness on the photo's, per 60 m square off buildings and trees."""
    img, box = photo_grid(key)
    TILE = TILES[key]
    g = (P["cls"] == 2) & (P["nr"] == 1)
    gx, gy, gi = P["x"][g], P["y"][g], P["i"][g].astype(float)
    x0, x1, y0, y1 = box
    hi = (P["hag"] > ROOF_MIN_HAG)
    out = []
    for tx in np.arange(x0 + 5, x1 - TILE - 5, TILE):
        for ty in np.arange(y0 + 5, y1 - TILE - 5, TILE):
            m = (gx > tx) & (gx < tx + TILE) & (gy > ty) & (gy < ty + TILE)
            if m.sum() < TILE * TILE * 0.5:
                continue
            n = int(TILE / REG_RES)
            # lidar ground brightness, splatted onto a 0.25 m grid
            c = ((gx[m] - tx) / REG_RES).astype(int)
            r = ((ty + TILE - gy[m]) / REG_RES).astype(int)
            S = np.zeros((n, n))
            N = np.zeros((n, n))
            np.add.at(S, (np.clip(r, 0, n - 1), np.clip(c, 0, n - 1)), gi[m])
            np.add.at(N, (np.clip(r, 0, n - 1), np.clip(c, 0, n - 1)), 1)
            S, N = ndi.gaussian_filter(S, 2), ndi.gaussian_filter(N, 2)
            L = np.where(N > 0.05, S / np.maximum(N, 1e-9), np.nan)
            # high things (roofs, crowns, cars) and holes are masked
            hm = (P["x"] > tx) & (P["x"] < tx + TILE) & (P["y"] > ty) & (P["y"] < ty + TILE) & hi
            Hh = np.zeros((n, n), bool)
            Hh[np.clip(((ty + TILE - P["y"][hm]) / REG_RES).astype(int), 0, n - 1),
               np.clip(((P["x"][hm] - tx) / REG_RES).astype(int), 0, n - 1)] = True
            bad = ndi.binary_dilation(Hh | np.isnan(L), iterations=int(2.0 / REG_RES))
            if bad.mean() > 0.6:
                continue
            X, Y = np.meshgrid(tx + (np.arange(n) + .5) * REG_RES, ty + TILE - (np.arange(n) + .5) * REG_RES)
            I = sample(img, box, X, Y)
            if np.isnan(I).any():
                continue
            sh = best_shift(L, I, bad)
            if sh:
                out.append({"x": float(tx + TILE / 2), "y": float(ty + TILE / 2), **sh})
    return out


def best_shift(L, I, bad):
    """Shift (east, north) in metres to add to the lidar so its brightness edges best match the photo's."""
    def edges(a):
        a = np.where(bad, np.nanmean(np.where(bad, np.nan, a)), a)
        a = ndi.gaussian_filter(a, 1.5)
        return np.hypot(ndi.sobel(a, 0), ndi.sobel(a, 1))
    A, B = edges(L), edges(I)
    good = ~ndi.binary_dilation(bad, iterations=3)
    k = int(REG_REACH / REG_RES)
    best = None
    scores = np.full((2 * k + 1, 2 * k + 1), np.nan)
    n = A.shape[0]
    core = slice(k, n - k)
    b = B[core, core]
    gm = good[core, core]
    if gm.mean() < 0.3:
        return None
    bb = (b[gm] - b[gm].mean()) / (b[gm].std() + 1e-9)
    for di in range(-k, k + 1):           # rows: + is south
        for dj in range(-k, k + 1):       # cols: + is east
            a = A[k - di:n - k - di, k - dj:n - k - dj]   # lidar moved by (dj east, -di north)
            g2 = gm & good[k - di:n - k - di, k - dj:n - k - dj]
            if g2.mean() < 0.3:
                continue
            aa = a[g2]
            scores[di + k, dj + k] = float(np.mean((aa - aa.mean()) / (aa.std() + 1e-9) * bb[g2[gm]]))
    if np.all(np.isnan(scores)):
        return None
    i, j = np.unravel_index(np.nanargmax(scores), scores.shape)
    if i in (0, 2 * k) or j in (0, 2 * k):
        return None

    def sub(c_, l_, r_):
        den = l_ - 2 * c_ + r_
        return 0.5 * (l_ - r_) / den if den < 0 else 0.0
    di = i - k + sub(scores[i, j], scores[i - 1, j], scores[i + 1, j])
    dj = j - k + sub(scores[i, j], scores[i, j - 1], scores[i, j + 1])
    return {"east": float(dj * REG_RES), "north": float(-di * REG_RES), "score": float(scores[i, j])}


# ---------------------------------------------------------------------------------------------- datum
def datum_shift(lat, lon, epoch):
    """ITRF2008 minus NAD83(2011) at a place and epoch, east and north metres (NGS, Pearson and Snay 2013)."""
    a, f = 6378137.0, 1 / 298.257222101
    e2 = f * (2 - f)
    la, lo = math.radians(lat), math.radians(lon)
    N = a / math.sqrt(1 - e2 * math.sin(la) ** 2)
    X = np.array([N * math.cos(la) * math.cos(lo), N * math.cos(la) * math.sin(lo), N * (1 - e2) * math.sin(la)])
    mas, dt = 4.84813681109536e-9, epoch - 1997.0
    T = np.array([0.99343 + 0.00079 * dt, -1.90331 - 0.0006 * dt, -0.52655 - 0.00134 * dt])
    ex, ey, ez = ((25.91467 + 0.06667 * dt) * mas, (9.42645 - 0.75744 * dt) * mas, (11.59935 - 0.05133 * dt) * mas)
    s = (1.71504 - 0.10201 * dt) * 1e-9
    R = np.array([[1 + s, ez, -ey], [-ez, 1 + s, ex], [ey, -ex, 1 + s]])
    d = X - (T + R @ X)
    E = np.array([-math.sin(lo), math.cos(lo), 0])
    Nn = np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)])
    return float(d @ E), float(d @ Nn)


# ---------------------------------------------------------------------------------------------- what a move touches
def suggest_moves(results, overall):
    """`building_moves` for pnw_hammond_extra.yaml, as text. OSM buildings that touch move as one group, so a
    shared wall stays shared: by the fits of the group's measured buildings, each axis weighted by 1/se**2 over
    the buildings read from both sides along it, else by `overall` (the median over all measured buildings).
    Translation only. An OSM building whose outline `building_info` replaces is kept where OSM has it."""
    from shapely.geometry import Polygon
    pts = {b["name"]: b["pts"] for b in buildings(model=False)}
    osm = [r for r in results if r["osm"]]
    poly = {r["name"]: Polygon(pts[r["name"]]).buffer(0) for r in osm}
    groups = []
    for r in osm:
        if r["replaced"]:
            groups.append([r])
            continue
        hit = [g for g in groups if not g[0]["replaced"] and any(poly[r["name"]].distance(poly[q["name"]]) < 0.1 for q in g)]
        merged = [r] + [q for g in hit for q in g]
        groups = [g for g in groups if all(g is not h for h in hit)] + [sorted(merged, key=lambda q: osm.index(q))]
    groups.sort(key=lambda g: osm.index(g[0]))
    lines = ["building_moves:"]
    for g in groups:
        names = "[" + ", ".join(json.dumps(r["name"]) for r in g) + "]"
        if g[0]["replaced"]:
            lines += ["  - buildings: " + names, "    keep: true",
                      '    source: "building_info gives this building an outline traced on the 2018 lidar; OSM\'s own is kept for what still reads it"']
            continue
        move, why = [], []
        for ax, se_k, both in (("east", "se_east", "east_both_sides"), ("north", "se_north", "north_both_sides")):
            v = [(r["fit"][ax], r["fit"][se_k]) for r in g if r.get("fit") and r["fit"][both]]
            if v:
                w = np.array([1 / max(se, 0.05) ** 2 for _, se in v])
                move.append((float(np.sum(w * [x for x, _ in v]) / w.sum()), float(1 / math.sqrt(w.sum()))))
            else:
                move.append((overall["east" if ax == "east" else "north"], None))
        for r in g:
            f = r.get("fit")
            if f:
                why.append("%s %+.2f%s %+.2f%s (%d walls)" % (r["name"], f["east"], "" if f["east_both_sides"] else "*",
                                                           f["north"], "" if f["north_both_sides"] else "*", f["edges_used"]))
            else:
                why.append("%s not measured (%s)" % (r["name"], r.get("skip", "too few walls")))
        how = ("measured: 2018 lidar roof edges, tools/campus_building_fit.py --yaml: " if any(m[1] for m in move)
               else "not measured: the median over the measured buildings; ")
        how += "; ".join(why)
        if any(m[1] is None for m in move) and any(m[1] for m in move):
            how += "; an axis with no building read from both sides takes the median"
        lines += ["  - buildings: " + names,
                  "    east_m: %.2f" % move[0][0] + ("    # +/- %.2f" % move[0][1] if move[0][1] else ""),
                  "    north_m: %.2f" % move[1][0] + ("    # +/- %.2f" % move[1][1] if move[1][1] else ""),
                  "    source: " + json.dumps(how)]
    return "\n".join(lines)


def walks_against(results, overall):
    """Metres of the committed route graph's walk lines inside, and within 1 m outside, the measured OSM
    buildings: as they are, and moved by their own fit (an axis read from one side only takes `overall`)."""
    from shapely.geometry import LineString, Polygon
    from shapely.affinity import translate
    g = json.loads((ROOT / "cart_navigation" / "graphs" / "pnw_hammond.geojson").read_text())
    seen, open_lines, indoor_lines = set(), [], []
    for f in g["features"]:
        if f["geometry"]["type"] != "MultiLineString":
            continue
        pr = f["properties"]
        key = tuple(sorted((pr["startid"], pr["endid"]))) + (pr["metadata"].get("osm_way"),)
        if key in seen:
            continue
        seen.add(key)
        for part in f["geometry"]["coordinates"]:
            (indoor_lines if pr["metadata"].get("indoor") else open_lines).append(LineString(part))
    rows = []
    for r in results:
        f = r.get("fit")
        if not f or not r["osm"]:
            continue
        dx = f["east"] if f["east_both_sides"] else overall[0]
        dy = f["north"] if f["north_both_sides"] else overall[1]
        now = Polygon(ccw(next(b["pts"] for b in buildings() if b["name"] == r["name"])))
        moved = translate(now, dx, dy)

        def metres(poly, lines, ring=False):
            area = poly.buffer(1.0).difference(poly) if ring else poly.buffer(-0.3)
            return sum(ln.intersection(area).length for ln in lines)
        rows.append({"name": r["name"], "move": [round(dx, 2), round(dy, 2)],
                     "inside_now": metres(now, open_lines), "inside_moved": metres(moved, open_lines),
                     "within_1m_now": metres(now, open_lines, True),
                     "within_1m_moved": metres(moved, open_lines, True),
                     "indoor_inside_now": metres(now, indoor_lines), "indoor_inside_moved": metres(moved, indoor_lines)})
    return rows


# ---------------------------------------------------------------------------------------------- pictures
def slug(name):
    return "_".join(w for w in name.lower().replace(".", " ").replace("&", " ").split() if len(w) > 1)[:40]


def look(P, roof, results, names, outdir):
    """Per building: lidar points with the outline, the outline moved by the fit, and each edge's reading."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    outdir.mkdir(parents=True, exist_ok=True)
    for r in results:
        if r["name"] not in names or not r.get("fit"):
            continue
        poly = ccw(next(b["pts"] for b in buildings() if b["name"] == r["name"]))
        f = r["fit"]
        lo, hi = poly.min(axis=0) - 8, poly.max(axis=0) + 8
        m = (P["x"] > lo[0]) & (P["x"] < hi[0]) & (P["y"] > lo[1]) & (P["y"] < hi[1])
        fig, ax = plt.subplots(figsize=(8, 8 * (hi[1] - lo[1]) / (hi[0] - lo[0]) + 1.0), dpi=110)
        g = m & ~roof
        ax.scatter(P["x"][g], P["y"][g], s=1.2, c="#bdbdbd", lw=0, label="other lidar points")
        rr = m & roof
        sc = ax.scatter(P["x"][rr], P["y"][rr], s=2.5, c=P["hag"][rr], cmap="viridis", lw=0, label="roof points")
        cl = np.vstack([poly, poly[:1]])
        ax.plot(cl[:, 0], cl[:, 1], color="#d62728", lw=1.6,
                label="outline in the model now (moved onto the lidar)" if MODEL else "OpenStreetMap's own outline")
        sh = cl + np.array([f["east"], f["north"]])
        ax.plot(sh[:, 0], sh[:, 1], color="#1f77b4", lw=1.2, ls="--",
                label="the same moved %+.2f m east, %+.2f m north" % (f["east"], f["north"]))
        for e in r["edges"]:
            if "offset" in e:
                p = e["m"] + e["n"] * e["offset"]
                ax.annotate("%+.2f%s" % (e["offset"], " (dropped)" if e.get("dropped") else ""), p, fontsize=7,
                            xytext=(e["n"] * 16), textcoords="offset points", ha="center", va="center",
                            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
        ax.set_aspect("equal")
        ax.set_xlim(lo[0], hi[0])
        ax.set_ylim(lo[1], hi[1])
        ax.set_xlabel("east of the SULB centre (m)")
        ax.set_ylabel("north (m)")
        ax.set_title("%s: 2018 lidar roof points and the outline\nnumbers: roof edge outside (+) or inside (-) "
                     "the outline, m" % r["name"], fontsize=10)
        plt.colorbar(sc, ax=ax, shrink=0.6, label="height above ground (m)")
        ax.legend(loc="best", fontsize=7, framealpha=0.9)
        fig.tight_layout()
        fig.savefig(outdir / ("lidar_" + slug(r["name"]) + ".png"))
        plt.close(fig)


def look_photo(results, name, key, px, outdir):
    """The 2023 photo (CC0) round a building, the outline in red, the outline moved by the lidar fit in blue."""
    from PIL import ImageDraw
    meta = frame()[0]
    poly = ccw(next(b["pts"] for b in buildings() if b["name"] == name))
    f = next(r for r in results if r["name"] == name)["fit"]
    _, box = photo_grid(key)
    rgb = np.asarray(Image.open(IND / meta[key]["file"]).convert("RGB"), float)
    lo, hi = poly.min(0) - 8, poly.max(0) + 8
    X, Y = np.meshgrid(np.arange(lo[0], hi[0], px), np.arange(hi[1], lo[1], -px))
    im = Image.fromarray(np.nan_to_num(np.dstack([sample(rgb[:, :, k], box, X, Y) for k in range(3)]))
                         .clip(0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)

    def to_px(q):
        return ((q[0] - lo[0]) / px, (hi[1] - q[1]) / px)
    ring = np.vstack([poly, poly[:1]])
    dr.line([to_px(q) for q in ring], fill=(230, 30, 30), width=2)
    dr.line([to_px(q + np.array([f["east"], f["north"]])) for q in ring], fill=(40, 120, 255), width=2)
    outdir.mkdir(parents=True, exist_ok=True)
    im.save(outdir / ("photo_" + slug(name) + ".jpg"), quality=88)


def look_summary(results, reg, datum, outdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.5, 6), dpi=110)
    for r in results:
        f = r.get("fit")
        if not f or not r["osm"]:
            continue
        ok = f["east_both_sides"] and f["north_both_sides"]
        ax.errorbar(f["east"], f["north"], xerr=f["se_east"], yerr=f["se_north"], fmt="o" if ok else "o",
                    mfc="#1f77b4" if ok else "white", mec="#1f77b4", ecolor="#9ecae1", ms=6, capsize=2)
        ax.annotate(r["name"].replace(" Computer Education Building", "").replace(" and Library", "")
                    .replace("Purdue University ", "").replace(" Building", "").replace("169th St. ", ""),
                    (f["east"], f["north"]), xytext=(5, 4), textcoords="offset points", fontsize=7)
    w = WALK_LINES
    ax.add_patch(plt.Rectangle((w["east_q"][0], w["north_q"][0]), w["east_q"][1] - w["east_q"][0],
                               w["north_q"][1] - w["north_q"][0], fc="#fdd0a2", ec="#e6550d", alpha=0.6))
    ax.plot(w["east_m"], w["north_m"], "s", color="#e6550d", ms=7, label="walk lines against the 2023 photo "
            "(median, quartile box)")
    ax.plot(*datum, "*", color="#31a354", ms=12, label="NAD83(2011) minus WGS 84 (ITRF2008) here, 2018")
    e = np.array([q["east"] for q in reg]) if reg else np.zeros(1)
    n = np.array([q["north"] for q in reg]) if reg else np.zeros(1)
    ax.plot(np.median(e), np.median(n), "D", color="#636363", ms=6,
            label="2023 photo minus 2018 lidar, ground (median of %d squares)" % len(reg))
    ax.plot([], [], "o", color="#1f77b4", label="OSM building outline to lidar roof (fit ± 1 s.e.)")
    ax.plot([], [], "o", mfc="white", mec="#1f77b4", label="  one axis read from one side only")
    ax.axhline(0, color="#999", lw=0.6)
    ax.axvline(0, color="#999", lw=0.6)
    ax.set_xlabel("move east (m)")
    ax.set_ylabel("move north (m)")
    ax.set_title("How far OpenStreetMap features must move to sit on the 2023 photo / 2018 lidar", fontsize=10)
    ax.set_aspect("equal")
    ax.set_xlim(-0.6, 3.8)
    ax.set_ylim(-2.2, 0.8)
    ax.legend(loc="lower left", fontsize=7, framealpha=0.95)
    ax.grid(alpha=0.3)
    fig.tight_layout()
    outdir.mkdir(parents=True, exist_ok=True)
    fig.savefig(outdir / "summary.png")
    plt.close(fig)


# ---------------------------------------------------------------------------------------------- main
def cut_outline(name: str) -> str:
    """`pts` for building_moves: the building's moved outline less where it overlaps the moved outlines of its
    group's `cut_by` (or of every building it overlaps), as YAML text."""
    from shapely.geometry import Polygon
    import campus_buildings as cb
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    groups = extra.get("building_moves") or []
    g = next((g for g in groups if g.get("buildings") == [name]), None)
    if g is None:
        raise SystemExit(f"--cut: {name} is not alone in a building_moves group")
    g.pop("pts", None)
    osm = json.loads((SRC / "pnw_hammond_osm.json").read_text())
    cb.move_buildings(osm["buildings"], groups)
    polys = {b["name"]: Polygon(cb.ring(b["pts"])).buffer(0) for b in osm["buildings"] if b.get("name")}
    own = polys[name]
    by = g.get("cut_by") or [n for n, q in polys.items() if n != name and own.intersection(q).area > 1e-4]
    cut = own
    for n in by:
        cut = cut.difference(polys[n])
    cut = cut.simplify(0.005)
    if cut.geom_type != "Polygon":
        raise SystemExit(f"--cut: {name} falls apart into {cut.geom_type}")
    lost = {n: round(own.intersection(polys[n]).area, 2) for n in by}
    pts = [[round(x, 3), round(y, 3)] for x, y in cut.exterior.coords]
    return (f"    cut_by: {json.dumps(by)}    # overlap in m2 before the cut: {lost}\n"
            f"    pts: {json.dumps(pts)}")


def _clean(o):
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items() if k not in ("a", "b", "u")}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, np.ndarray):
        return [round(float(v), 3) for v in o]
    if isinstance(o, (bool, np.bool_)):
        return bool(o)
    if isinstance(o, (np.floating, float)):
        return round(float(o), 3)
    if isinstance(o, np.integer):
        return int(o)
    return o


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", default=None, help="write every number here")
    ap.add_argument("--look", default=None, help="write pictures here")
    ap.add_argument("--buildings", default="Purdue University Police,C.H. Lawshe Hall,Gene Stratton Porter Hall",
                    help="comma-separated names for --look")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--model", action="store_true",
                    help="measure the outlines the generator builds now (OSM's moved by `building_moves`)")
    ap.add_argument("--yaml", action="store_true", help="print the `building_moves` the fit suggests")
    ap.add_argument("--cut", default=None, metavar="NAME",
                    help="print `cut_by` and `pts` for a building moved apart from neighbours it now overlaps, and stop")
    a = ap.parse_args()
    if a.cut:
        print(cut_outline(a.cut))
        return
    global MODEL
    MODEL = a.model
    if a.model and a.yaml:
        raise SystemExit("--yaml reads OpenStreetMap's own outlines: leave out --model")
    rng = np.random.default_rng(a.seed)
    P = load_points()
    roof, other = classify(P)
    results = measure(P, roof, other, rng)

    print("Building outlines %s against the 2018 lidar roofs. Measures only; nothing in the model changes."
          % ("as the generator builds them now" if a.model else "as OpenStreetMap has them"))
    print("east/north: how far the outline must move to sit on the roof (* = read from walls on one side only);")
    print("grow: roof edge beyond the outline on every side (eaves, the laser spot); last point: the second reading")
    print("%-46s %5s %15s %15s %6s %6s %5s  %-13s  %s" % ("building", "edges", "east m", "north m", "grow",
                                                         "turn°", "rms", "last point", "outline from"))
    osm_e, osm_n = [], []
    for r in results:
        f, g = r.get("fit"), r.get("fit_outermost")
        if not f:
            print("%-46s %5s  %s" % (r["name"][:46], "-", r.get("skip", "too few walls measured")))
            continue
        print("%-46s %2d/%-2d %+6.2f%s± %.2f %+6.2f%s± %.2f %+6.2f %6s %5.2f  %-13s  %s" % (
            r["name"][:46], f["edges_used"], len([e for e in r["edges"] if e["L"] >= MIN_EDGE]),
            f["east"], " " if f["east_both_sides"] else "*", f["se_east"],
            f["north"], " " if f["north_both_sides"] else "*", f["se_north"], f["grow"],
            "%+.2f" % f["turn_deg"] if f["turn_fitted"] else "-", f["rms"],
            "%+.2f %+.2f" % (g["east"], g["north"]) if g else "-", r["source"].split(" (")[0]))
        if r["osm"]:
            if f["east_both_sides"]:
                osm_e.append(f["east"])
            if f["north_both_sides"]:
                osm_n.append(f["north"])
    osm_e, osm_n = np.array(osm_e), np.array(osm_n)
    pooled = pooled_fit([r for r in results if r["osm"]])
    print()
    print("OpenStreetMap buildings%s: %d measured east-west, %d north-south"
          % (" (moved)" if a.model else "", len(osm_e), len(osm_n)))
    print("  median %+.2f m east (quartiles %+.2f to %+.2f), %+.2f m north (quartiles %+.2f to %+.2f)"
          % (np.median(osm_e), *np.percentile(osm_e, [25, 75]), np.median(osm_n), *np.percentile(osm_n, [25, 75])))
    print("  one shift for all (each building its own grow and turn): %+.2f ± %.2f m east, %+.2f ± %.2f m north"
          " over %d walls, rms %.2f m" % (pooled["east"], pooled["se_east"], pooled["north"], pooled["se_north"],
                                          pooled["edges"], pooled["rms"]))
    overall = {"east": round(float(np.median(osm_e)), 2), "north": round(float(np.median(osm_n)), 2)}
    if a.yaml:
        print()
        print(suggest_moves(results, overall))
    if a.model:
        if a.json:
            Path(a.json).write_text(json.dumps(_clean({"mode": "model", "buildings": results, "pooled_osm": pooled,
                                                       "median_osm": overall}), indent=1) + "\n")
        if a.look:
            look(P, roof, results, set(a.buildings.split(",")), Path(a.look))
        return
    w = WALK_LINES
    print("  walk lines (10 Dec, against the 2023 photo): %+.2f m east (q %+.2f to %+.2f), %+.2f m north "
          "(q %+.2f to %+.2f)" % (w["east_m"], *w["east_q"], w["north_m"], *w["north_q"]))
    meta, lat0, lon0, kx, ky = frame()
    datum = {}
    for ep in (2010.0, 2018.0, 2023.0):
        de, dn = datum_shift(lat0, lon0, ep)
        datum[str(int(ep))] = (-de, -dn)
        print("  NAD83(2011) minus ITRF2008 here, epoch %.0f: %+.2f m east, %+.2f m north" % (ep, -de, -dn))
    rows = walks_against(results, (float(np.median(osm_e)), float(np.median(osm_n))))
    print("  the committed walk lines (links not marked indoor) against these buildings, now -> each moved by "
          "its fit:")
    for q in rows:
        print("    %-44s move %+.2f %+.2f: inside %5.1f -> %5.1f m, within 1 m outside %5.1f -> %5.1f m, "
              "indoor links inside %5.1f -> %5.1f m" % (q["name"][:44], *q["move"], q["inside_now"],
                                                        q["inside_moved"], q["within_1m_now"], q["within_1m_moved"],
                                                        q["indoor_inside_now"], q["indoor_inside_moved"]))
    tot = {k: sum(q[k] for q in rows) for k in ("inside_now", "inside_moved", "within_1m_now", "within_1m_moved")}
    print("    all: inside %.1f -> %.1f m, within 1 m outside %.1f -> %.1f m" % (
        tot["inside_now"], tot["inside_moved"], tot["within_1m_now"], tot["within_1m_moved"]))
    reg = {}
    for key in ("img", "route_img"):
        rows = lidar_vs_photo(P, roof, key)
        reg[key] = rows
        if rows:
            e = np.array([q["east"] for q in rows])
            n = np.array([q["north"] for q in rows])
            print("  2023 photo minus 2018 lidar, ground (%s, %d squares of %.0f m): median %+.2f m east, "
                  "%+.2f m north; quartiles east %+.2f to %+.2f, north %+.2f to %+.2f"
                  % ("50 cm export" if key == "img" else "15 cm route picture", len(rows), TILES[key],
                     np.median(e), np.median(n), *np.percentile(e, [25, 75]), *np.percentile(n, [25, 75])))

    if a.json:
        Path(a.json).write_text(json.dumps(_clean({
            "buildings": results, "pooled_osm": pooled, "walk_lines": WALK_LINES, "walks_against": rows,
            "datum_nad83_minus_itrf2008": datum, "lidar_vs_photo": reg}), indent=1) + "\n")
    if a.look:
        out = Path(a.look)
        look(P, roof, results, set(a.buildings.split(",")), out)
        look_photo(results, "C.H. Lawshe Hall", "route_img", 0.075, out)
        look_photo(results, "Purdue University Police", "img", 0.1, out)
        look_photo(results, "Gene Stratton Porter Hall", "img", 0.1, out)
        look_summary(results, reg["img"], datum["2018"], out)


if __name__ == "__main__":
    main()
