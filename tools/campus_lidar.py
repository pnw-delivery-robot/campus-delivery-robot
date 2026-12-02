#!/usr/bin/env python3
"""Derive campus facts from the public lidar point cloud: where cars drive, where trees stand, how high curbs are.

    python tools/campus_lidar.py            # rewrites the three outputs below and prints the measurements

Input (committed):
    worlds_src/indiana/lidar/*.laz     USGS 3DEP lidar, project IN_Statewide_Opt2_B1_2017 (Lake County flown
                                       2018, about 2 points per m2), public domain. 12 tiles of the Entwine
                                       point-tile set at usgs-lidar-public.s3.amazonaws.com, EPSG:3857.
    worlds_src/indiana/campus_dem_2018.npz   bare-earth elevation from the same survey (Indiana GIO, CC0)
    worlds_src/pnw_hammond_osm.json, worlds_src/pnw_hammond_extra.yaml
Outputs (committed, read by tools/gen_campus.py):
    worlds_src/indiana/car_surface_2018.png   1 = asphalt a car drives on (streets, drives, parking lots), 0.5 m cells
    worlds_src/pnw_hammond_trees.json         one row per tree: x, y, height, crown radius
    worlds_src/indiana/lidar_measurements.json  curb and walkway height differences measured on this campus

How:
  * car surfaces: asphalt returns a weak laser echo (about 10,000-20,000 here), concrete and grass a strong
    one (28,000-40,000). Cells of weak single-return ground echoes, at least 3 m wide, are car surfaces.
    Concrete streets (171st, 172nd, part of Woodmar) cannot be told from sidewalks this way and come from the
    OpenStreetMap centreline with the width measured on the asphalt streets.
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
GRID = {"x0": -280.0, "y1": 440.0, "res": 0.5, "W": 1220, "H": 1920}   # same extent as the aerial photo
ASPHALT_MAX_INTENSITY = 22000
MIN_CAR_WIDTH_M = 3.0
PHOTO_CONCRETE_MIN_VALUE = 172       # brightness (0-255) of the 2023 photo above which pavement is concrete
PHOTO_LAWN_MIN_SATURATION = 0.2      # colourfulness above which the photo shows lawn or soil, not pavement
SERVICE_DRIVE_WIDTH_M = 4.5          # the diagonal drive south of SULB measures 4.5 m on the 15 cm photo
CONCRETE_STREETS = {"171st Street", "172nd Street", "Woodmar Avenue"}


def kind(p):
    return p["fw"] if p["hw"] == "footway" and p["fw"] else p["hw"]


def load_points():
    import laspy
    meta = json.loads((SRC / "indiana" / "meta.json").read_text())
    lat0, lon0 = meta["lat0"], meta["lon0"]
    kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
    cols = []
    for f in sorted(glob.glob(str(SRC / "indiana" / "lidar" / "*.laz"))):
        l = laspy.read(f)
        cols.append(np.c_[np.asarray(l.x), np.asarray(l.y), np.asarray(l.z), np.asarray(l.intensity),
                          np.asarray(l.classification), np.asarray(l.number_of_returns)])
    P = np.vstack(cols)
    x = (P[:, 0] / 20037508.34 * 180 - lon0) * kx
    y = (np.degrees(2 * np.arctan(np.exp(P[:, 1] / 20037508.34 * math.pi)) - math.pi / 2) - lat0) * ky
    d = np.load(SRC / "indiana" / "campus_dem_2018.npz")
    dem = d["z_m"].astype(float) / 100 + float(d["min_ft"]) * 0.3048
    H, W = dem.shape
    e = meta["dem"]["ext"]
    X0, X1 = (e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx
    Y0, Y1 = (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky
    c = np.clip(((x - X0) / (X1 - X0) * W).astype(int), 0, W - 1)
    r = np.clip(((Y1 - y) / (Y1 - Y0) * H).astype(int), 0, H - 1)
    return {"x": x, "y": y, "z": P[:, 2], "hag": P[:, 2] - dem[r, c], "i": P[:, 3], "cls": P[:, 4], "nr": P[:, 5]}


def cells(x, y, res, x0, y1):
    return ((x - x0) / res).astype(int), ((y1 - y) / res).astype(int)


def polygon_mask(polys, res=GRID["res"]):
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


def line_mask(lines, half_width, res=GRID["res"]):
    """Cells within half_width of any polyline."""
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
    buildings = polygon_mask([b["pts"] for b in osm["buildings"]] + [b["pts"] for b in extra["buildings"]], res)
    filled = dark | (~have & (kh > 0.12) & (kd / np.maximum(kh, 1e-6) > 0.5) & ~buildings)
    filled = ndi.binary_closing(filled, disk(1.5)) & ~buildings
    wide = ndi.binary_opening(filled, disk(MIN_CAR_WIDTH_M / 2 / res))
    covered = ndi.uniform_filter(have.astype(float), 25) > 0.05          # where the 12 tiles have data at all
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
    drives = line_mask(service, SERVICE_DRIVE_WIDTH_M / 2, res) & (val < 145) & (sat < 0.13) & covered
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
    asphalt_named = [v for k, v in widths.items() if k not in CONCRETE_STREETS]
    default_w = round(float(np.median(asphalt_named)), 1) if asphalt_named else 9.0
    # concrete streets, and everything outside the lidar tiles: OpenStreetMap geometry
    for r_ in osm["roads"]:
        hw = (default_w if r_["name"] in CONCRETE_STREETS or r_["name"] not in widths else widths[r_["name"]]) / 2
        m = line_mask([r_["pts"]], hw, res)
        car |= m if r_["name"] in CONCRETE_STREETS else (m & ~covered)
    car |= (line_mask(service, 2.5, res) | polygon_mask(osm["parking"], res)) & ~covered
    car &= ~buildings
    # to 0.5 m cells with rounded corners
    up = ndi.zoom(car.astype(float), res / GRID["res"], order=1)
    up = ndi.gaussian_filter(up, 0.8) > 0.5
    sq = np.ones((5, 5), bool)                    # straighten: curbs are straight, 1 m lidar cells wobble
    up = ndi.binary_opening(ndi.binary_closing(up, sq), sq)
    return up[:GRID["H"], :GRID["W"]], {"asphalt_in_2018_rebuilt_by_2023_m2": int(rebuilt.sum() * res * res), "street_width_m": widths, "default_street_width_m": default_w,
                                         "cells_without_lidar_use": "OpenStreetMap geometry"}


def trees(P, osm, extra, car):
    res = 1.0
    W, H = int(GRID["W"] * GRID["res"] / res), int(GRID["H"] * GRID["res"] / res)
    bm = ndi.binary_dilation(polygon_mask([b["pts"] for b in osm["buildings"]] + [b["pts"] for b in extra["buildings"]], res),
                             iterations=3)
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
    walks = line_mask([[nodes[q] for q in p["n"]] for p in osm["paths"] if kind(p) != "service"], 1.6, GRID["res"])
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


def main():
    osm = json.loads((SRC / "pnw_hammond_osm.json").read_text())
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    P = load_points()
    car, info = car_surface(P, osm, extra)
    Image.fromarray((car * 255).astype(np.uint8)).convert("1").save(SRC / "indiana" / "car_surface_2018.png", optimize=True)
    tr, dropped = trees(P, osm, extra, car)
    (SRC / "pnw_hammond_trees.json").write_text(json.dumps({
        "source": "USGS 3DEP lidar IN_Statewide_Opt2_B1_2017 (Lake County flown 2018, public domain), height above the "
                  "Indiana GIO bare-earth model; derived by tools/campus_lidar.py",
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
    main()
