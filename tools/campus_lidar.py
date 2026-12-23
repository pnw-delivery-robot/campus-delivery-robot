#!/usr/bin/env python3
"""Derive campus facts from the public lidar point cloud: where cars drive, where trees stand, how high curbs are.

    python tools/campus_lidar.py            # rewrites the three outputs below and prints the measurements
    python tools/campus_lidar.py --edge-trees   # only the trees outside the 12 tiles (from the ring round them)

Input (committed):
    worlds_src/indiana/lidar/*.laz     USGS 3DEP lidar, project IN_Statewide_Opt2_B1_2017 (Lake County flown
                                       2018, about 2 points per m2), public domain. 12 tiles of the Entwine
                                       point-tile set at usgs-lidar-public.s3.amazonaws.com, EPSG:3857.
    worlds_src/indiana/lidar_edge/*.laz  the 12 depth-9 tiles round them (18 Dec: 9-41-396..401, 9-38..40-396 and
                                       9-38..40-401), same survey and source: trees only, outside the 12 tiles
    worlds_src/indiana/campus_dem_2018.npz   bare-earth elevation from the same survey (Indiana GIO, CC0)
    worlds_src/pnw_hammond_osm.json, worlds_src/pnw_hammond_extra.yaml
Outputs (committed, read by tools/gen_campus.py):
    worlds_src/indiana/car_surface_2018.png   1 = asphalt a car drives on (streets, drives, parking lots), 0.5 m cells
    worlds_src/pnw_hammond_trees.json         one row per tree: x, y, height, crown radius
    worlds_src/indiana/lidar_measurements.json  curb and walkway height differences measured on this campus

How:
  * car surfaces: asphalt returns a weak laser echo (about 10,000-20,000 here), concrete and grass a strong
    one (28,000-40,000). Cells of weak single-return ground echoes, at least 3 m wide, are car surfaces.
    Concrete streets (171st, 172nd, Woodmar) cannot be told from sidewalks this way and come from the
    OpenStreetMap centreline at the width measured across each (CONCRETE_STREETS), drawn on the 0.5 m cells.
    So does a street the echo misses for another reason (170th Street, pale paving fading out of the tiles).
    Asphalt of 2018 that the 2023 aerial photo shows as light concrete or lawn (the plaza south of the
    Nils K. Nelson building, for one) is taken out again.
  * trees: anything 3 m or more above the bare-earth model that is not a building and returns several echoes
    per pulse (branches) or is rough. Tree top = local height maximum; crown = the canopy cells nearest to it.
  * heights: median ground elevation on one surface minus the median on the surface next to it.
Needs: numpy, scipy, laspy[lazrs], pillow, pyyaml, matplotlib (only this tool; gen_campus.py does not).
The survey is from 2018: later building work is corrected by hand in pnw_hammond_extra.yaml (site_patches).
"""
from __future__ import annotations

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
GRID = {"x0": -280.0, "y1": 440.0, "res": 0.5, "W": 1220, "H": 1920}   # car_surface_2018.png; the 50 cm photo's extent
# Trees beyond the 12 tiles (18 Dec): the ring of depth-9 tiles round them (worlds_src/indiana/lidar_edge/), heights
# above the lidar's own ground points (the bare-earth model stops at x 330, y 440), on this grid
EDGE_GRID = {"x0": -283.0, "y1": 518.0, "res": 0.5, "W": 1456, "H": 2168}
ASPHALT_MAX_INTENSITY = 22000
MIN_CAR_WIDTH_M = 3.0
PHOTO_CONCRETE_MIN_VALUE = 172       # brightness (0-255) of the 2023 photo above which pavement is concrete
PHOTO_LAWN_MIN_SATURATION = 0.2      # colourfulness above which the photo shows lawn or soil, not pavement
SERVICE_DRIVE_WIDTH_M = 4.5          # the diagonal drive south of SULB measures 4.5 m on the 15 cm photo
COVERED_M = 2.0                      # m from the nearest lidar point (any class) within which the lidar decides
# Concrete streets echo like a sidewalk, so the lidar cannot find them: each is drawn from OpenStreetMap's line at
# its own curb-to-curb width. Rows: (from, to) along the street (y for a north-south street, x for an east-west
# one), width in m, and where the street's middle lies from OpenStreetMap's line in m (+ = east of a north-south
# street, north of an east-west one; moved only where every reading there is puts it on the same side, all along).
# Measured 10 Dec 2026 with tools/campus_street_width.py (docs/reports/2026-12-10-street-widths/): medians over
# stretches of 5 m [quartiles], three readings: the lidar's curb step (2018), the 2023 50 cm photo's brightness
# and its saturation. Ontario Avenue is concrete too: a `street` site patch in pnw_hammond_extra.yaml.
CONCRETE_STREETS = {
    # lidar step 9.18 [9.07, 9.38] m north of 171st (51 stretches), 9.21 [9.12, 9.41] south of it (49); photo
    # brightness 8.98 and 9.30, saturation 9.74 and 9.85. Middle not moved: lidar -0.39 [-0.56, -0.11] north of
    # 171st and +0.40 [+0.08, +0.76] south of it (brightness -0.12 and +0.65, saturation -0.08 and +0.32): the
    # street is straight (curbs at x = -175.8 and -166.5 from y = 10 to 106) and OSM's line wanders about it.
    "Woodmar Avenue": [((-1e9, 1e9), 9.2, 0.0)],
    # lidar step 9.29 [9.23, 9.58] m west of Woodmar (11 stretches), middle -0.88 [-1.00, -0.54]; east of Ontario
    # (lidar too sparse) photo saturation 10.01 [8.00, 10.88], middle -0.74 [-1.16, -0.01]. Saturation reads
    # 0.2 to 0.8 m wide where both exist. Street View May 2024: concrete, a gravel strip on the north side.
    "171st Street": [((-1e9, 1e9), 9.3, -0.9)],
    # no curb to step over (Street View May 2024: narrow jointed concrete, lawns and driveways meet it flush), so
    # photo only: brightness 4.92 [4.55, 5.91] m (21 stretches), saturation 6.22 [5.40, 7.47] (18). Middle: +0.06
    # and -0.81 disagree, so on the line.
    "172nd Street": [((-1e9, 1e9), 5.5, 0.0)],
    # First (10 Dec) only x = 250 to 274, where the lidar finds nothing (docs/reports/2026-12-10-170th-street-gap/). Not sparse
    # points (0.5 per m2, as all along the street): the weak-echo strip in the street's middle fades out between
    # x = 250 and 256 and the paving east of it echoes like concrete (median 28,800 at x 256 to 262); then the 12
    # tiles end at x = 262.5, inside the margin where `covered` still trusts them, so OpenStreetMap is not drawn
    # either until x = 272. Street View May 2024: one narrow street of pale, coarse paving (no joints seen), no
    # raised curb, lawns flush. Photo over the whole street: brightness 6.16 [5.49, 7.54] m (13 stretches),
    # saturation 6.04 [5.82, 7.36] (11); in this stretch 9 of 10 readings put the middle south of the line
    # (medians -0.24 and -0.58), where the 2018 asphalt strip west of it lies.
    # Since the later 10 Dec change (docs/reports/2026-12-10-kerbs/) the whole street is drawn so: it was 4 m west
    # of the stretch (the 2018 asphalt strip only) and 9 m east of it (the default width outside the tiles). Over
    # the whole street the middle reads -0.11 [-0.65, 0.01] (brightness) and -0.40 [-0.53, 0.10] (saturation):
    # both south, so -0.25, one straight line (the street and OpenStreetMap's line are straight).
    "170th Street": [((-1e9, 1e9), 6.0, -0.25)],
}
# streets concrete along their whole length: not in the asphalt width median, not drawn again outside the tiles
WHOLLY_CONCRETE = {k for k, v in CONCRETE_STREETS.items() if any(lo <= -1e9 and hi >= 1e9 for (lo, hi), _, _ in v)}


def kind(p):
    return p["fw"] if p["hw"] == "footway" and p["fw"] else p["hw"]


def read_tiles(folder="lidar"):
    """Every point of the tiles in worlds_src/indiana/<folder>/: x, y in campus metres, z, intensity, class, returns."""
    import laspy
    meta = json.loads((SRC / "indiana" / "meta.json").read_text())
    lat0, lon0 = meta["lat0"], meta["lon0"]
    kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
    cols = []
    for f in sorted(glob.glob(str(SRC / "indiana" / folder / "*.laz"))):
        l = laspy.read(f)
        cols.append(np.c_[np.asarray(l.x), np.asarray(l.y), np.asarray(l.z), np.asarray(l.intensity),
                          np.asarray(l.classification), np.asarray(l.number_of_returns)])
    P = np.vstack(cols)
    x = (P[:, 0] / 20037508.34 * 180 - lon0) * kx
    y = (np.degrees(2 * np.arctan(np.exp(P[:, 1] / 20037508.34 * math.pi)) - math.pi / 2) - lat0) * ky
    return {"x": x, "y": y, "z": P[:, 2], "i": P[:, 3], "cls": P[:, 4], "nr": P[:, 5]}


def load_points():
    P = read_tiles()
    meta = json.loads((SRC / "indiana" / "meta.json").read_text())
    lat0, lon0 = meta["lat0"], meta["lon0"]
    kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
    x, y = P["x"], P["y"]
    d = np.load(SRC / "indiana" / "campus_dem_2018.npz")
    dem = d["z_m"].astype(float) / 100 + float(d["min_ft"]) * 0.3048
    H, W = dem.shape
    e = meta["dem"]["ext"]
    X0, X1 = (e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx
    Y0, Y1 = (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky
    c = np.clip(((x - X0) / (X1 - X0) * W).astype(int), 0, W - 1)
    r = np.clip(((Y1 - y) / (Y1 - Y0) * H).astype(int), 0, H - 1)
    return dict(P, hag=P["z"] - dem[r, c])


def tile_box(P):
    """x0, x1, y0, y1 of what a set of tiles covers (their points' extremes)."""
    return float(P["x"].min()), float(P["x"].max()), float(P["y"].min()), float(P["y"].max())


SEAM_M = 4.0     # m: a top found outside the 12 tiles this near a tree kept inside them is the same crown


def edge_trees(osm, extra, keep_box, inside=()):
    """Trees outside keep_box (what the 12 tiles cover) from the 12 tiles and the ring round them, with heights
    above the lidar's own ground: mean of the ground points (class 2) in each 1 m cell, empty cells from the
    nearest (the points agree with the bare-earth model to 2 cm: median -0.001 m, research of 16 Dec). The same
    finder as trees(); the ring is depth 9 like the 12 tiles, about 1 point per m2 east of x = 172 (2 to 3 west)."""
    A, B = read_tiles(), read_tiles("lidar_edge")
    P = {k: np.r_[A[k], B[k]] for k in A}
    g = EDGE_GRID
    res, W, H = 1.0, int(g["W"] * g["res"]), int(g["H"] * g["res"])
    c, r = cells(P["x"], P["y"], res, g["x0"], g["y1"])
    ok = (c >= 0) & (c < W) & (r >= 0) & (r < H)
    gr = ok & (P["cls"] == 2)
    s, n = np.zeros((H, W)), np.zeros((H, W))
    np.add.at(s, (r[gr], c[gr]), P["z"][gr])
    np.add.at(n, (r[gr], c[gr]), 1)
    _, (ri, ci) = ndi.distance_transform_edt(n == 0, return_indices=True)
    ground = (s / np.maximum(n, 1))[ri, ci]
    P["hag"] = np.where(ok, P["z"] - ground[np.clip(r, 0, H - 1), np.clip(c, 0, W - 1)], 0.0)
    car = np.zeros((g["H"], g["W"]), bool)             # the ground builder drops trees on car surfaces and walks
    tr, dropped = trees(P, osm, extra, car, g)
    import campus_ground as cg
    x0, x1, y0, y1 = keep_box
    gx0, gx1, gy0, gy1 = cg.X0, cg.X0 + cg.W * cg.RES, cg.Y1 - cg.H * cg.RES, cg.Y1      # the ground's grid
    out = [t for t in tr if not (x0 <= t[0] <= x1 and y0 <= t[1] <= y1) and gx0 <= t[0] <= gx1 and gy0 <= t[1] <= gy1]
    if len(inside):
        d, _ = cKDTree(np.asarray(inside, float)[:, :2]).query(np.asarray(out, float)[:, :2])
        out = [t for t, dd in zip(out, d) if dd >= SEAM_M]
    return out, dropped


def cells(x, y, res, x0, y1):
    return ((x - x0) / res).astype(int), ((y1 - y) / res).astype(int)


def polygon_mask(polys, res=GRID["res"], grid=None):
    GRID = grid or globals()["GRID"]
    W, H = int(GRID["W"] * GRID["res"] / res), int(GRID["H"] * GRID["res"] / res)
    gx, gy = np.meshgrid(GRID["x0"] + (np.arange(W) + .5) * res, GRID["y1"] - (np.arange(H) + .5) * res)
    m = np.zeros((H, W), bool)
    for p in polys:
        xs, ys = [q[0] for q in p], [q[1] for q in p]
        c0, c1 = max(0, int((min(xs) - GRID["x0"]) / res)), min(W, int((max(xs) - GRID["x0"]) / res) + 2)
        r0, r1 = max(0, int((GRID["y1"] - max(ys)) / res)), min(H, int((GRID["y1"] - min(ys)) / res) + 2)
        if c1 > c0 and r1 > r0:
            sub = MplPath(p).contains_points(np.c_[gx[r0:r1, c0:c1].ravel(), gy[r0:r1, c0:c1].ravel()])
            m[r0:r1, c0:c1] |= sub.reshape(r1 - r0, c1 - c0)
    return m


def line_mask(lines, half_width, res=GRID["res"], grid=None):
    """Cells within half_width of any polyline."""
    GRID = grid or globals()["GRID"]
    W, H = int(GRID["W"] * GRID["res"] / res), int(GRID["H"] * GRID["res"] / res)
    m = np.zeros((H, W), bool)
    for pts in lines:
        for a, b in zip(pts[:-1], pts[1:]):
            L = math.dist(a, b)
            for t in np.arange(0, L + res / 2, res / 2):
                f = t / L if L else 0
                c, r = cells(np.array([a[0] + (b[0] - a[0]) * f]), np.array([a[1] + (b[1] - a[1]) * f]),
                             res, GRID["x0"], GRID["y1"])
                if 0 <= c[0] < W and 0 <= r[0] < H:
                    m[r[0], c[0]] = True
    return ndi.distance_transform_edt(~m) * res <= half_width


def street_band(pts, half_width, shift, north_south, span):
    """0.5 m cells within half_width of the polyline moved `shift` m across itself (+ = east for a north-south
    street, north for an east-west one), only where the cell's y (north-south) or x (east-west) lies in span."""
    res, W, H = GRID["res"], GRID["W"], GRID["H"]
    m = np.zeros((H, W), bool)
    for a, b in zip(pts[:-1], pts[1:]):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        L = math.hypot(d[0], d[1])
        if L == 0:
            continue
        n = np.array([-d[1], d[0]]) / L
        if (n[0] if north_south else n[1]) < 0:
            n = -n
        a = a + shift * n
        lo, hi = np.minimum(a, a + d) - half_width - res, np.maximum(a, a + d) + half_width + res
        c0, c1 = max(0, int((lo[0] - GRID["x0"]) / res)), min(W, int((hi[0] - GRID["x0"]) / res) + 1)
        r0, r1 = max(0, int((GRID["y1"] - hi[1]) / res)), min(H, int((GRID["y1"] - lo[1]) / res) + 1)
        if c1 <= c0 or r1 <= r0:
            continue
        X, Y = np.meshgrid(GRID["x0"] + (np.arange(c0, c1) + .5) * res, GRID["y1"] - (np.arange(r0, r1) + .5) * res)
        t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / (L * L), 0, 1)
        along = Y if north_south else X
        m[r0:r1, c0:c1] |= ((np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]) <= half_width)
                            & (along >= span[0]) & (along < span[1]))
    return m


def disk(radius_cells):
    k = int(math.ceil(radius_cells))
    yy, xx = np.ogrid[-k:k + 1, -k:k + 1]
    return xx * xx + yy * yy <= radius_cells * radius_cells


def car_surface(P, osm, extra):
    res = 1.0                                   # the survey has about one single-return ground point per m2
    W, H = int(GRID["W"] * GRID["res"] / res), int(GRID["H"] * GRID["res"] / res)
    g = (P["cls"] == 2) & (P["nr"] == 1)        # single returns only: echoes through branches are weak too
    c, r = cells(P["x"][g], P["y"][g], res, GRID["x0"], GRID["y1"])
    ok = (c >= 0) & (c < W) & (r >= 0) & (r < H)
    s, n = np.zeros((H, W)), np.zeros((H, W))
    np.add.at(s, (r[ok], c[ok]), P["i"][g][ok])
    np.add.at(n, (r[ok], c[ok]), 1)
    have = n > 0
    dark = have & (s / np.maximum(n, 1) < ASPHALT_MAX_INTENSITY)
    # cells with no ground point (parked cars, gaps): take the majority of the neighbours that have one
    kd, kh = ndi.uniform_filter(dark.astype(float), 5), ndi.uniform_filter(have.astype(float), 5)
    building_polys = [b["pts"] for b in osm["buildings"]] + [b["pts"] for b in extra["buildings"]]
    buildings = polygon_mask(building_polys, res)
    filled = dark | (~have & (kh > 0.12) & (kd / np.maximum(kh, 1e-6) > 0.5) & ~buildings)
    filled = ndi.binary_closing(filled, disk(1.5)) & ~buildings
    wide = ndi.binary_opening(filled, disk(MIN_CAR_WIDTH_M / 2 / res))
    window = ndi.uniform_filter(have.astype(float), 25) > 0.05           # the photo's service drives are read here
    # where the lidar decides what is a car surface: within COVERED_M of one of its points (any class). The 25 m
    # window above reaches about 9 m past the last point at the tiles' edges, where neither the lidar nor
    # OpenStreetMap drew anything: 10 m gaps in Wicker Avenue (north) and 173rd Street (east), 170th Street
    # until 10 Dec, and 1,290 m2 of mapped car parks (docs/reports/2026-12-10-kerbs/)
    allp = np.zeros((H, W), bool)
    ca, ra = cells(P["x"], P["y"], res, GRID["x0"], GRID["y1"])
    ok = (ca >= 0) & (ca < W) & (ra >= 0) & (ra < H)
    allp[ra[ok], ca[ok]] = True
    covered = ndi.distance_transform_edt(~allp) * res <= COVERED_M
    # keep asphalt that belongs to the road network: touches a street, service drive or parking lot in OSM
    nodes = osm["nodes"]
    service = [[nodes[k] for k in p["n"]] for p in osm["paths"] if kind(p) == "service"]
    seeds = line_mask([r_["pts"] for r_ in osm["roads"]] + service, 2.0, res) | polygon_mask(osm["parking"], res)
    lab, _ = ndi.label(wide)
    keep = np.unique(lab[seeds & wide])
    car = np.isin(lab, keep[keep > 0])
    # 2018 asphalt that the 2023 photo shows as light concrete or as lawn has been rebuilt since: not a car surface
    photo = np.array(Image.open(SRC / "indiana" / "campus_ortho_2023.jpg").convert("RGB").resize((W, H), Image.BILINEAR)).astype(float)
    val, sat = photo.max(2), (photo.max(2) - photo.min(2)) / np.maximum(photo.max(2), 1)
    val, sat = ndi.median_filter(val, 5), ndi.median_filter(sat, 5)
    changed = ndi.binary_opening(((val > PHOTO_CONCRETE_MIN_VALUE) & (sat < 0.15)) | (sat > PHOTO_LAWN_MIN_SATURATION), disk(1.0))
    rebuilt = car & changed
    car = ndi.binary_opening(car & ~changed, disk(MIN_CAR_WIDTH_M / 2 / res))
    lab, _ = ndi.label(car)
    keep = np.unique(lab[seeds & car])
    car = np.isin(lab, keep[keep > 0])
    # narrow or newer drives: an OpenStreetMap service drive that the 2023 photo shows as dark pavement
    drives = line_mask(service, SERVICE_DRIVE_WIDTH_M / 2, res) & (val < 145) & (sat < 0.13) & window
    car |= ndi.binary_opening(ndi.binary_closing(drives, disk(1.5)), disk(1.0))
    # street widths, measured where the street is asphalt
    widths = {}
    for r_ in osm["roads"]:
        w = []
        for a, b in zip(r_["pts"][:-1], r_["pts"][1:]):
            L = math.dist(a, b)
            if L < 15:
                continue
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            for t in np.arange(8, L - 8, 4.0):
                q = (a[0] + ux * t, a[1] + uy * t)
                span = 0
                for side in (-1, 1):
                    for o in np.arange(0, 12, 0.5):
                        cc, rr = int((q[0] - uy * o * side - GRID["x0"]) / res), int((GRID["y1"] - q[1] - ux * o * side) / res)
                        if not (0 <= cc < W and 0 <= rr < H and car[rr, cc]):
                            break
                        span += 0.5
                if span > 4:
                    w.append(span)
        if len(w) >= 5:
            widths.setdefault(r_["name"], []).extend(w)
    widths = {k: round(float(np.median(v)), 1) for k, v in widths.items()}
    asphalt_named = [v for k, v in widths.items() if k not in WHOLLY_CONCRETE]
    default_w = round(float(np.median(asphalt_named)), 1) if asphalt_named else 9.0
    # everything outside the lidar tiles: OpenStreetMap geometry at the measured width (the default where none)
    for r_ in osm["roads"]:
        if r_["name"] not in WHOLLY_CONCRETE:
            car |= line_mask([r_["pts"]], widths.get(r_["name"], default_w) / 2, res) & ~covered
    car |= (line_mask(service, 2.5, res) | polygon_mask(osm["parking"], res)) & ~covered
    car &= ~buildings
    # to 0.5 m cells with rounded corners
    up = ndi.zoom(car.astype(float), res / GRID["res"], order=1)
    up = (ndi.gaussian_filter(up, 0.8) > 0.5)[:GRID["H"], :GRID["W"]]
    # concrete streets at their own width, on the 0.5 m cells (on the 1 m cells a width moves in steps of 1 m)
    concrete = np.zeros_like(up)
    for r_ in osm["roads"]:
        ns = abs(r_["pts"][-1][1] - r_["pts"][0][1]) > abs(r_["pts"][-1][0] - r_["pts"][0][0])
        for span, width, shift in CONCRETE_STREETS.get(r_["name"], []):
            concrete |= street_band(r_["pts"], width / 2, shift, ns, span)
    up |= concrete & ~polygon_mask(building_polys, GRID["res"])
    sq = np.ones((5, 5), bool)                    # straighten: curbs are straight, 1 m lidar cells wobble
    up = ndi.binary_opening(ndi.binary_closing(up, sq), sq)
    concrete_info = {k: [{"from": lo if lo > -1e9 else None, "to": hi if hi < 1e9 else None, "width_m": w, "middle_from_osm_m": sh}
                         for (lo, hi), w, sh in v] for k, v in CONCRETE_STREETS.items()}
    return up, {"asphalt_in_2018_rebuilt_by_2023_m2": int(rebuilt.sum() * res * res), "street_width_m": widths, "default_street_width_m": default_w,
                "concrete_street_width_m": concrete_info, "cells_without_lidar_use": "OpenStreetMap geometry"}


def trees(P, osm, extra, car, grid=None):
    GRID = grid or globals()["GRID"]
    res = 1.0
    W, H = int(GRID["W"] * GRID["res"] / res), int(GRID["H"] * GRID["res"] / res)
    bm = ndi.binary_dilation(polygon_mask([b["pts"] for b in osm["buildings"]] + [b["pts"] for b in extra["buildings"]], res,
                                          GRID), iterations=3)
    ok = (P["hag"] > 2.5) & (P["hag"] < 35)
    c, r = cells(P["x"][ok], P["y"][ok], res, GRID["x0"], GRID["y1"])
    inb = (c >= 0) & (c < W) & (r >= 0) & (r < H)
    c, r, h, multi = c[inb], r[inb], P["hag"][ok][inb], (P["nr"][ok][inb] > 1)
    chm, cnt, mu = np.zeros((H, W), np.float32), np.zeros((H, W)), np.zeros((H, W))
    np.maximum.at(chm, (r, c), h)
    np.add.at(cnt, (r, c), 1)
    np.add.at(mu, (r, c), multi)
    chm[bm] = 0
    k = np.ones((5, 5))
    frac = ndi.convolve(mu, k) / np.maximum(ndi.convolve(cnt, k), 1)
    filled = np.where(chm > 0, chm, np.nan)
    with np.errstate(all="ignore"):
        import warnings
        warnings.simplefilter("ignore")
        rough = np.nan_to_num(ndi.generic_filter(filled, np.nanstd, size=5, mode="constant", cval=np.nan))
    veg = (chm > 3) & ((frac > 0.25) | (rough > 1.0))
    veg = ndi.binary_opening(veg) | ((chm > 3) & (frac > 0.5))
    sm = ndi.gaussian_filter(np.where(veg, chm, 0), 1.0)
    pk = (sm == ndi.maximum_filter(sm, size=7)) & (sm > 3.0) & veg
    lab, n = ndi.label(pk)
    tops = np.array(ndi.center_of_mass(pk, lab, range(1, n + 1)))
    ii, jj = np.nonzero(veg)
    d, idx = cKDTree(tops).query(np.c_[ii, jj], distance_upper_bound=7 / res)
    area = np.bincount(idx[np.isfinite(d)], minlength=n) * res * res
    # a trunk cannot stand on pavement that exists today: drop trees on car surfaces or on a mapped walkway
    nodes = osm["nodes"]
    walks = line_mask([[nodes[q] for q in p["n"]] for p in osm["paths"] if kind(p) != "service"], 1.6, GRID["res"], GRID)
    out, dropped = [], 0
    for t, (ri, ci) in enumerate(tops):
        if area[t] < 4:                        # a pole or a stray echo
            continue
        x, y = GRID["x0"] + (ci + .5) * res, GRID["y1"] - (ri + .5) * res
        cc, rr = int((x - GRID["x0"]) / GRID["res"]), int((GRID["y1"] - y) / GRID["res"])
        if car[rr, cc] or walks[rr, cc]:
            dropped += 1
            continue
        hh = float(chm[max(0, int(ri) - 2):int(ri) + 3, max(0, int(ci) - 2):int(ci) + 3].max())
        out.append([round(x, 1), round(y, 1), round(hh, 1), round(min(6.5, max(1.2, math.sqrt(area[t] / math.pi))), 1)])
    out.sort(key=lambda t: (-t[1], t[0]))
    return out, dropped


def heights(P, osm, car):
    """Median ground height differences between neighbouring surfaces."""
    g = P["cls"] == 2
    x, y, z = P["x"][g], P["y"][g], P["z"][g]
    tree = cKDTree(np.c_[x, y])
    nodes = osm["nodes"]

    def med(q, r=0.6):
        idx = tree.query_ball_point(q, r)
        return float(np.median(z[idx])) if len(idx) >= 2 else float("nan")

    def is_car(q):
        c, r = int((q[0] - GRID["x0"]) / GRID["res"]), int((GRID["y1"] - q[1]) / GRID["res"])
        return bool(car[r, c]) if 0 <= c < GRID["W"] and 0 <= r < GRID["H"] else False

    lines = [[nodes[k] for k in p["n"]] for p in osm["paths"]]
    paved = line_mask(lines, 1.8) | car
    bld = ndi.binary_dilation(polygon_mask([b["pts"] for b in osm["buildings"]]), iterations=4)

    def lawn(q):
        c, r = int((q[0] - GRID["x0"]) / GRID["res"]), int((GRID["y1"] - q[1]) / GRID["res"])
        return 0 <= c < GRID["W"] and 0 <= r < GRID["H"] and not paved[r, c] and not bld[r, c]

    walk = []
    for p in osm["paths"]:
        if kind(p) not in ("footway", "sidewalk"):
            continue
        pts = [nodes[k] for k in p["n"]]
        for a, b in zip(pts[:-1], pts[1:]):
            L = math.dist(a, b)
            if L < 6:
                continue
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            for t in np.arange(1, L, 2.0):
                q = (a[0] + ux * t, a[1] + uy * t)
                if is_car(q):
                    continue
                zc = med(q)
                for side in (-1, 1):
                    for o in (2.5, 3.5, 4.5):
                        w = (q[0] - uy * o * side, q[1] + ux * o * side)
                        if lawn(w):
                            v = zc - med(w, 0.7)
                            if not math.isnan(v):
                                walk.append(v)
                            break
    # curb: walk outward across every edge of the car surface, 1.2 m inside versus 1.2 m outside
    edge = car & ~ndi.binary_erosion(car)
    gy_, gx_ = np.gradient(ndi.gaussian_filter(car.astype(float), 2.0))
    rr, cc = np.nonzero(edge)
    curb = []
    rng = np.random.default_rng(0)
    for k in rng.choice(len(rr), size=min(6000, len(rr)), replace=False):
        nx, ny = -gx_[rr[k], cc[k]], gy_[rr[k], cc[k]]          # points away from the car surface (y is flipped)
        nrm = math.hypot(nx, ny)
        if nrm < 1e-3:
            continue
        nx, ny = nx / nrm, ny / nrm
        q = (GRID["x0"] + (cc[k] + .5) * GRID["res"], GRID["y1"] - (rr[k] + .5) * GRID["res"])
        qi, qo = (q[0] - nx * 1.5, q[1] - ny * 1.5), (q[0] + nx * 1.5, q[1] + ny * 1.5)
        if not is_car(qi) or is_car(qo):
            continue
        v = med(qo, 0.7) - med(qi, 0.7)
        if not math.isnan(v):
            curb.append(v)
    def stat(v):
        v = np.array(v)
        return {"n": int(len(v)), "median_m": round(float(np.median(v)), 3),
                "quartiles_m": [round(float(q), 3) for q in np.percentile(v, [25, 75])]}
    return {"walkway_minus_lawn_beside_it": stat(walk), "ground_beside_car_surface_minus_car_surface": stat(curb),
            "share_of_car_edges_with_a_step_over_8cm": round(float((np.array(curb) > 0.08).mean()), 2),
            "median_of_steps_over_8cm_m": round(float(np.median([v for v in curb if v > 0.08])), 3),
            "note": "single lidar heights are good to about 5 cm; medians over hundreds of places are much better. "
                    "The outside point is 1.5 m beyond the edge, so it sits on lawn, verge or sidewalk."}


TREES_SOURCE = ("USGS 3DEP lidar IN_Statewide_Opt2_B1_2017 (Lake County flown 2018, public domain), height above the "
                "Indiana GIO bare-earth model (outside the 12 tiles in worlds_src/indiana/lidar/: from the ring of tiles "
                "in lidar_edge/, height above the lidar's own ground points); derived by tools/campus_lidar.py")


def main_edge_trees():
    """Replace only the trees outside the 12 tiles: the rest of the list stays as it is (the car mask and the trees
    inside were made from inputs that have changed since, and are not remade here)."""
    osm = json.loads((SRC / "pnw_hammond_osm.json").read_text())
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    box = tile_box(read_tiles())
    doc = json.loads((SRC / "pnw_hammond_trees.json").read_text())
    inside = [t for t in doc["trees"] if box[0] <= t[0] <= box[1] and box[2] <= t[1] <= box[3]]
    more, dropped = edge_trees(osm, extra, box, inside)
    doc["trees"] = sorted(inside + more, key=lambda t: (-t[1], t[0]))
    doc["source"] = TREES_SOURCE
    doc["edge_trees"] = {"box_of_the_12_tiles": [round(v, 1) for v in box], "trees_outside": len(more),
                         "dropped_on_mapped_walkways": dropped}
    (SRC / "pnw_hammond_trees.json").write_text(json.dumps(doc, separators=(",", ":")))
    print(f"{len(inside)} trees inside the 12 tiles kept, {len(more)} outside them ({dropped} dropped on walkways)")


def main():
    osm = json.loads((SRC / "pnw_hammond_osm.json").read_text())
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    P = load_points()
    car, info = car_surface(P, osm, extra)
    Image.fromarray((car * 255).astype(np.uint8)).convert("1").save(SRC / "indiana" / "car_surface_2018.png", optimize=True)
    tr, dropped = trees(P, osm, extra, car)
    more, dropped_more = edge_trees(osm, extra, tile_box(P), tr)
    tr, dropped = sorted(tr + more, key=lambda t: (-t[1], t[0])), dropped + dropped_more
    (SRC / "pnw_hammond_trees.json").write_text(json.dumps({
        "source": TREES_SOURCE,
        "caveats": "2018 survey: trees planted or removed since are wrong. Trunk thickness is not measured. "
                   f"{dropped} tree tops were dropped because pavement mapped today is where the trunk would be.",
        "columns": ["x_m", "y_m", "height_m", "crown_radius_m"], "trees": tr}, separators=(",", ":")))
    hm = heights(P, osm, car)
    out = {"source": "USGS 3DEP lidar IN_Statewide_Opt2_B1_2017, Lake County 2018; tools/campus_lidar.py",
           "points": int(len(P["x"])), "grid": GRID, "car_surface_share": round(float(car.mean()), 3),
           "trees": len(tr), "trees_dropped_on_pavement": dropped, **info, "heights": hm}
    (SRC / "indiana" / "lidar_measurements.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    import sys
    main_edge_trees() if "--edge-trees" in sys.argv[1:] else main()
