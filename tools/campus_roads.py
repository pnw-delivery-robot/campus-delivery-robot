#!/usr/bin/env python3
"""Where the asphalt really ends along the route: car-surface outlines traced from the 15 cm aerial photo.

The campus's car surfaces come from the 2018 lidar (car_surface_2018.png, 0.5 m cells made from 1 m lidar
cells). Along the route that grid is up to 1.5 m off the real edge of the asphalt and its edges are
staircases, so a straight diagonal drive came out as a jagged strip narrower than the real one. On the
2023 photo (IndianaMap, CC0, 15 cm pixels along the route) the asphalt is plain to see: grey, between light
concrete kerbs. This tool reads it off and writes straight-edged outlines:

    python tools/campus_roads.py            # rewrites worlds_src/indiana/car_outline_2023_route.json
    python tools/campus_roads.py --look /tmp/roads   # also writes pictures of the result over the photo

The 2018 grid still says WHICH areas are car surfaces; the photo moves their edges, by up to 2 m either way,
and up to 12 m outwards where plain asphalt joins on (a parking row the grid had cut off).
Within 2 m of a 2018 edge a pixel is car surface if it is asphalt-grey (red minus blue under 11.5, colour
spread under 15, brightness 78 to 138 of 255, each smoothed over 0.3 m), not car surface if it is lawn
(browner) or concrete (brighter), and stays what the 2018 grid said if it is anything else (paint, a parked
vehicle, deep shadow). Building outlines plus 3 m are never asphalt (roofs lean on the photo and many are
grey). Nothing narrower than 1.4 m is kept; outlines are smoothed over 0.5 m and simplified to straight runs
(0.6 m tolerance: a kerb is a straight line, and the photo's edge wobbles by that much under tree shadows).

What it cannot do: it sees colour, not height. A kerb, a flush edge and a painted line look the same from
above; whether there is a step is still the ground model's assumption (a 0.15 m curb everywhere). Asphalt
under trees in leaf or in a building's shadow keeps the 2018 outline. A car surface the 2018 grid does not
have at all is not found (add a site patch). Only the route strip has 15 cm pixels; the rest of the campus
keeps the 2018 grid. Look at the pictures before committing the file.

Needs numpy, Pillow and contourpy (comes with matplotlib).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import campus_ground as cg

SRC = cg.SRC
OUT = SRC / "indiana" / "car_outline_2023_route.json"
M = 0.1                       # working pixel, metres
MIN_AREA, MAX_HOLE, TOLERANCE, BAND, SMOOTH, GROW = 20.0, 6.0, 0.6, 2.0, 0.5, 12.0


def _blur(a, radius):
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))).astype(np.float32)


def _morph(mask, px, grow):
    if px < 1:
        return mask
    f = ImageFilter.MaxFilter(2 * px + 1) if grow else ImageFilter.MinFilter(2 * px + 1)
    return np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(f)) > 127


def simplify(ring: np.ndarray, tol: float) -> np.ndarray:
    """Douglas-Peucker on a closed ring (first point not repeated): fewest corners within `tol` of the line."""
    n = len(ring)
    if n < 5:
        return ring
    far = int(np.argmax(np.hypot(*(ring - ring[0]).T)))        # split the ring at two far-apart points
    keep = np.zeros(n + 1, bool)
    pts = np.vstack([ring, ring[:1]])
    keep[[0, far, n]] = True
    stack = [(0, far), (far, n)]
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        a, b = pts[i], pts[j]
        d = b - a
        L = math.hypot(*d)
        seg = pts[i + 1:j]
        dist = np.abs(d[0] * (seg[:, 1] - a[1]) - d[1] * (seg[:, 0] - a[0])) / L if L > 1e-9 else np.hypot(*(seg - a).T)
        k = int(np.argmax(dist))
        if dist[k] > tol:
            keep[i + 1 + k] = True
            stack += [(i, i + 1 + k), (i + 1 + k, j)]
    return pts[:-1][keep[:-1]]


def area(ring: np.ndarray) -> float:
    x, y = ring[:, 0], ring[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def outlines(mask: np.ndarray, to_xy, min_area: float, max_hole: float, tol: float, keep=None, keep_hole=None) -> list:
    """A boolean picture as polygons with holes, in metres. keep(ring_xy) -> True keeps a small polygon anyway;
    keep_hole(ring_xy) -> False fills a hole whatever its size."""
    import contourpy
    z = np.pad(mask.astype(np.float32), 1)
    # smoothed over 0.5 m first: the 0.5 m steps left from the 2018 grid become gentle bends, corners get a kerb's radius
    z = np.asarray(Image.fromarray((z * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(SMOOTH / M))).astype(np.float32) / 255
    gen = contourpy.contour_generator(z=z, fill_type=contourpy.FillType.OuterOffset)
    polys, offsets = gen.filled(0.5, 2.0)
    out = []
    for pts, offs in zip(polys, offsets):
        rings = [to_xy(pts[a:b - 1] - 1.0) for a, b in zip(offs[:-1], offs[1:])]      # -1: the padding; drop the repeat
        outer = rings[0]
        if abs(area(outer)) < min_area and not (keep and keep(outer)):
            continue
        outer = simplify(outer, tol)
        if len(outer) < 3:
            continue
        holes = [simplify(h, tol) for h in rings[1:] if abs(area(h)) >= max_hole and (keep_hole is None or keep_hole(h))]
        out.append({"outer": np.round(outer, 2).tolist(), "holes": [np.round(h, 2).tolist() for h in holes if len(h) >= 3]})
    return out


def trace(look: Path | None = None) -> dict:
    meta = json.loads((SRC / "indiana" / "meta.json").read_text())
    e = meta["route_img"]["ext"]
    kx, ky = math.cos(math.radians(meta["lat0"])) * 111320, 110574
    x0, x1 = (e["xmin"] - meta["lon0"]) * kx, (e["xmax"] - meta["lon0"]) * kx
    y0, y1 = (e["ymin"] - meta["lat0"]) * ky, (e["ymax"] - meta["lat0"]) * ky
    W, H = int(round((x1 - x0) / M)), int(round((y1 - y0) / M))
    im = Image.open(SRC / "indiana" / meta["route_img"]["file"]).convert("RGB").resize((W, H), Image.BICUBIC)
    a = np.asarray(im).astype(np.float32)
    R, B = a[..., 0], a[..., 2]
    lum = _blur(0.299 * R + 0.587 * a[..., 1] + 0.114 * B, 0.2 / M)
    warm = _blur(R - B + 100, 0.3 / M) - 100
    spread = _blur(a.max(2) - a.min(2), 0.3 / M)
    asphalt = (warm < 11.5) & (spread < 15) & (lum > 78) & (lum < 138)
    lawn = (warm > 14) & (lum < 140)

    old = np.array(Image.open(SRC / "indiana" / "car_surface_2018.png").convert("1"), dtype=bool)
    xs, ys = x0 + (np.arange(W) + .5) * M, y1 - (np.arange(H) + .5) * M
    c = np.clip(((xs - cg.X0) / cg.RES).astype(int), 0, cg.W - 1)
    r = np.clip(((cg.Y1 - ys) / cg.RES).astype(int), 0, cg.H - 1)
    old = old[np.ix_(r, c)]
    old = _blur(old * 255.0, 0.75 / M) > 127                       # without its 0.5 m staircase

    import yaml
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    osm = json.loads((SRC / "pnw_hammond_osm.json").read_text())
    roofs = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(roofs)
    for b in list(osm["buildings"]) + list(extra.get("buildings", [])) + list(extra.get("building_info", {}).values()):
        if b.get("pts"):
            d.polygon([((x - x0) / M, (y1 - y) / M) for x, y in b["pts"]], fill=255)
    roof = _morph(np.asarray(roofs) > 127, int(3.0 / M), True)     # roofs lean on the photo, and many are asphalt-grey
    asphalt &= ~roof
    concrete = (lum > 150) & (spread < 40)
    concrete = _morph(_morph(concrete, int(0.3 / M), False), int(0.3 / M), True)     # not painted lines
    asphalt = _morph(_morph(asphalt, int(0.3 / M), False), int(0.3 / M), True)       # no hair-thin bits
    # The 2018 grid says WHICH areas are car surfaces; the photo only moves their edges, by up to BAND metres.
    # Deeper inside than that it stays car surface whatever stands on it (parked cars, painted stalls), further
    # outside it never becomes one (a grey patch under a tree is not a road). In the band: asphalt-grey is car
    # surface, lawn and concrete are not, and anything else (paint, a vehicle, deep shadow) stays as it was.
    inside, reach = _morph(old, int(BAND / M), False), _morph(old, int(BAND / M), True)
    car = inside | (reach & (asphalt | (old & ~lawn & ~concrete)))
    # Further out than the band, only plain asphalt that hangs together with a known car surface is added, up
    # to GROW metres: a parking row the 2018 grid cut off, not a grey patch somewhere on a lawn.
    way = Image.fromarray((_morph(_morph(asphalt, int(0.3 / M), True), int(0.3 / M), False) * 255).astype(np.uint8))
    grown = Image.fromarray((car * 255).astype(np.uint8))
    for _ in range(int(GROW / M)):
        nxt = Image.fromarray(np.maximum(np.minimum(np.asarray(grown.filter(ImageFilter.MaxFilter(3))), np.asarray(way)),
                                         np.asarray(grown)))
        if nxt.tobytes() == grown.tobytes():
            break
        grown = nxt
    car = np.asarray(grown) > 127
    # painted stalls and hatching at the edge of a car park leave teeth: fill notches under 4 m wide, unless
    # the photo shows lawn or concrete there
    car |= _morph(_morph(car, int(2.0 / M), True), int(2.0 / M), False) & ~lawn & ~concrete & ~roof
    car = _morph(_morph(car, int(0.7 / M), True), int(0.7 / M), False)               # close painted lines and joints
    car = _morph(_morph(car, int(0.7 / M), False), int(0.7 / M), True)               # nothing narrower than 1.4 m
    lawn_share = lawn

    def to_xy(p):
        return np.column_stack([x0 + p[:, 0] * M + M / 2, y1 - p[:, 1] * M - M / 2])

    def is_lawn_island(ring):                                  # a hole stays only if it is mostly lawn
        cc = ((ring[:, 0] - x0) / M).astype(int)
        rr = ((y1 - ring[:, 1]) / M).astype(int)
        c0, c1, r0, r1 = max(0, cc.min()), min(W, cc.max() + 1), max(0, rr.min()), min(H, rr.max() + 1)
        m = Image.new("1", (c1 - c0, r1 - r0), 0)
        ImageDraw.Draw(m).polygon([(u - c0, v - r0) for u, v in zip(cc.tolist(), rr.tolist())], fill=1)
        m = np.asarray(m, bool)
        return m.any() and lawn_share[r0:r1, c0:c1][m].mean() > 0.5

    polys = outlines(car, to_xy, MIN_AREA, MAX_HOLE, TOLERANCE, keep_hole=is_lawn_island)
    polys = [p for p in polys if abs(area(np.array(p["outer"]))) >= 8.0]
    doc = {
        "what": "car surfaces along the route (asphalt as seen from above), outlines in campus metres",
        "source": meta["route_img"]["source"] + ", " + meta["route_img"]["file"] + "; kept from car_surface_2018.png where the photo cannot say",
        "made_by": "tools/campus_roads.py (do not edit by hand: change the tool, or add a site patch in pnw_hammond_extra.yaml)",
        "accuracy": "edges +/- 0.5 m where the asphalt is in the sun; the 2018 outline (+/- 1.5 m) under shadow, trees and parked cars",
        "extent": {"x0": round(x0 + 1.0, 2), "x1": round(x1 - 1.0, 2), "y0": round(y0 + 1.0, 2), "y1": round(y1 - 1.0, 2)},
        "simplify_tolerance_m": TOLERANCE,
        "polygons": polys,
    }
    if look:
        look.mkdir(parents=True, exist_ok=True)
        over = Image.fromarray(a.astype(np.uint8))
        d = ImageDraw.Draw(over, "RGBA")

        def px(ring):
            return [((x - x0) / M, (y1 - y) / M) for x, y in ring]
        for p in polys:
            d.polygon(px(p["outer"]), fill=(40, 80, 255, 70))
            d.line(px(p["outer"]) + px(p["outer"][:1]), fill=(0, 255, 255, 255), width=2)
            for h in p["holes"]:
                d.line(px(h) + px(h[:1]), fill=(255, 255, 0, 255), width=2)
        edge = _morph(old, 1, True) & ~_morph(old, 1, False)
        arr = np.asarray(over).copy()
        arr[edge] = (255, 0, 0)
        over = Image.fromarray(arr)
        n = 4
        for i in range(n):                                     # the strip in pieces, north to south
            over.crop((0, H * i // n, W, H * (i + 1) // n)).save(look / f"roads_{i + 1}_of_{n}.jpg", quality=85)
    return doc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--look", default=None, help="folder for pictures: new outlines (cyan, holes yellow) and the 2018 grid (red) over the photo")
    ap.add_argument("--out", default=str(OUT))
    a_ = ap.parse_args()
    doc_ = trace(Path(a_.look) if a_.look else None)
    Path(a_.out).write_text(json.dumps(doc_, separators=(",", ":")).replace('{"outer"', '\n{"outer"') + "\n")
    n_ = sum(len(p["outer"]) + sum(len(h) for h in p["holes"]) for p in doc_["polygons"])
    print(f"{len(doc_['polygons'])} outlines, {n_} corners, "
          f"{sum(abs(area(np.array(p['outer']))) for p in doc_['polygons']):.0f} m2 -> {a_.out}")
