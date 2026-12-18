#!/usr/bin/env python3
"""Where the asphalt really ends along the route: car-surface outlines traced from the 15 cm aerial photo.

The campus's car surfaces come from the 2018 lidar (car_surface_2018.png, 0.5 m cells made from 1 m lidar
cells). Along the route that grid is up to 1.5 m off the real edge of the asphalt and its edges are
staircases, so a straight diagonal drive came out as a jagged strip narrower than the real one. On the
2023 photo (IndianaMap, CC0, 15 cm pixels along the route) the asphalt is plain to see: grey, between light
concrete kerbs. This tool reads it off and writes straight-edged outlines:

    python tools/campus_roads.py            # rewrites worlds_src/indiana/car_outline_2023_route.json
    python tools/campus_roads.py --look /tmp/roads   # also writes pictures of the result over the photo
    python tools/campus_roads.py --campus   # the whole campus: rewrites car_outline_2023_campus.json (16 Dec)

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
have at all is not found (add a site patch). Since 16 Dec the 15 cm photo covers the whole campus: `--campus`
traces all of it the same way (0.15 m working pixels), and the ground builder lays the route strip's outlines on
top of the campus ones. Among the houses round the campus the 2018 grid's edge is kept, straightened. Look at
the pictures before committing either file.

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
OUT_CAMPUS = SRC / "indiana" / "car_outline_2023_campus.json"
M, M_CAMPUS = 0.1, 0.15       # working pixel, metres: the route strip; the whole campus (the photo's own 15 cm)
ON_CAMPUS = 30.0              # m: the photo moves an edge only this near a campus building or car park (--campus)
MIN_AREA, MAX_HOLE, TOLERANCE, BAND, SMOOTH, GROW = 20.0, 6.0, 0.6, 2.0, 0.5, 12.0


def _blur(a, radius):
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))).astype(np.float32)


def _morph(mask, px, grow):
    if px < 1:
        return mask
    try:                                   # separable: the whole campus is 26 million pixels
        from scipy import ndimage
        f = ndimage.maximum_filter if grow else ndimage.minimum_filter
        return f(np.asarray(mask, bool), size=2 * px + 1, mode="constant", cval=not grow)
    except ImportError:
        f = ImageFilter.MaxFilter(2 * px + 1) if grow else ImageFilter.MinFilter(2 * px + 1)
        return np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(f)) > 127


GRID_RUN, GRID_WANDER = 60.0, 1.3     # m: an edge along the campus grid is one straight line over this length;
#                                         how far the 2018 grid's edge wanders either side of it (--campus)


def _along_grid(car: np.ndarray, m: float) -> np.ndarray:
    """Edges that run north-south or east-west made straight. The campus is laid out on the street grid, and a
    car park's or a street's kerb there is a straight line; the 2018 grid has it wandering by a metre either way
    every 10 to 30 m wherever the photo could not move it (lawn under leaf litter, shadow, parked cars). Along
    each grid direction every pixel is compared with what most pixels are over GRID_RUN along that direction (a
    running median: it keeps corners and steps). Where the two differ in a sliver that lies wholly within
    GRID_WANDER of the edge, the sliver is the wandering and is flipped. Anything deeper (a bulb at an island's
    end, a bay, a drive that crosses) is a real shape and stays whole, as do slanted and curved edges."""
    from scipy import ndimage
    n, d = int(GRID_RUN / m) | 1, 2 * int(GRID_WANDER / m) + 1
    for axis in (0, 1):
        most = ndimage.uniform_filter1d(car.astype(np.float32), n, axis=axis, mode="nearest") > 0.5
        differs = most != car
        band = ndimage.maximum_filter(car, size=d) & ~ndimage.minimum_filter(car, size=d)
        lab, _ = ndimage.label(differs)
        deep = np.unique(lab[differs & ~band])
        car = np.where(differs & ~np.isin(lab, deep), most, car)
    return car


ISLAND_AREA, ISLAND_HALF, ISLAND_RING, ISLAND_KERB, ISLAND_JOIN, ISLAND_REACH = 6.0, 1.0, 0.15, 0.3, 1.3, 3.0
# m2, m: a lawn island inside a car park is at least this big and this wide (half its width: the painted double
# lines between stalls, yellow and as warm as lawn, are under 1 m wide); share of the 0.1 to 0.7 m round it that
# is bright: its concrete kerb (a hatched no-parking box painted on the asphalt has under 0.1); m: the kerb drawn
# round the lawn; m: lawn pieces this close to an island are part of it; m: how far from its lawn the rest of
# an island (walk, beds, shade) is looked for


def _islands(car: np.ndarray, lawn: np.ndarray, bright: np.ndarray, m: float) -> np.ndarray:
    """Lawn islands that the 2018 grid does not have (17 Dec): it says the whole car park is asphalt where a car
    park was rebuilt after 2018 with new islands (the one south of the Nelson building), and deeper inside than
    BAND the photo could not move that. Lawn on the photo, well inside the car surface, at least ISLAND_AREA big
    and 2 * ISLAND_HALF wide, with a kerb (ISLAND_RING) round it, is an island: its convex outline, with
    ISLAND_KERB of kerb round it, comes out of the car surface, and so do lawn pieces without a kerb of their
    own within ISLAND_JOIN of it. Islands are convex or nearly (row ends, medians); a curved one comes out as its
    pieces' outlines."""
    from scipy import ndimage
    from scipy.spatial import ConvexHull
    cand = ndimage.binary_opening(lawn & _morph(car, int(0.6 / m), False), iterations=max(1, int(0.6 / m)))
    lab, n = ndimage.label(cand)
    if not n:
        return np.zeros(car.shape, bool)
    idx = np.arange(1, n + 1)
    area = ndimage.sum(cand, lab, idx) * m * m
    half = ndimage.maximum(ndimage.distance_transform_edt(cand) * m, lab, idx)
    ims = [Image.new("L", (car.shape[1], car.shape[0]), 0) for _ in range(2)]      # with a kerb, without
    draw = [ImageDraw.Draw(i) for i in ims]
    pad, r0, r1 = int(1.0 / m) + 1, max(1, int(round(0.1 / m))), max(2, int(round(0.7 / m)))
    for i, sl in enumerate(ndimage.find_objects(lab)):
        if area[i] < ISLAND_AREA or half[i] < ISLAND_HALF:
            continue
        s0 = slice(max(0, sl[0].start - pad), sl[0].stop + pad)
        s1 = slice(max(0, sl[1].start - pad), sl[1].stop + pad)
        comp = lab[s0, s1] == i + 1
        ring = ndimage.binary_dilation(comp, iterations=r1) & ~ndimage.binary_dilation(comp, iterations=r0)
        r, c = np.nonzero(comp)
        pts = np.column_stack([c + s1.start, r + s0.start]).astype(float)
        hull = pts[ConvexHull(pts).vertices]
        draw[0 if bright[s0, s1][ring].mean() >= ISLAND_RING else 1].polygon([tuple(p) for p in hull], fill=255)
    kerbed, loose = (np.asarray(i) > 127 for i in ims)
    j = int(round(ISLAND_JOIN / m))
    lab, _ = ndimage.label(loose)
    near = np.unique(lab[loose & _morph(kerbed, 2 * j, True)])
    seed = kerbed | np.isin(lab, near[near > 0])
    # the rest of each island: lawn and concrete that hang together with its lawn, up to ISLAND_REACH from it (a
    # walk across it, lawn without a kerb of its own), then the outline of the whole. Not "whatever is not
    # asphalt": new asphalt is darker than the photo's asphalt test allows
    k = max(1, int(round(0.3 / m)))
    other = _morph(_morph(lawn | bright, k, False), k, True) & car & _morph(seed, int(round(ISLAND_REACH / m)), True)
    lab, _ = ndimage.label(other | seed)
    whole = np.isin(lab, np.unique(lab[seed]))
    lab, n = ndimage.label(whole)
    im = Image.new("L", (car.shape[1], car.shape[0]), 0)
    d = ImageDraw.Draw(im)
    for i, sl in enumerate(ndimage.find_objects(lab)):
        r, c = np.nonzero(lab[sl] == i + 1)
        if len(r) < 3:
            continue
        pts = np.column_stack([c + sl[1].start, r + sl[0].start]).astype(float)
        d.polygon([tuple(p) for p in pts[ConvexHull(pts).vertices]], fill=255)
    return _morph(np.asarray(im) > 127, int(round(ISLAND_KERB / m)), True) & car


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


def outlines(mask: np.ndarray, to_xy, min_area: float, max_hole: float, tol: float, keep=None, keep_hole=None,
             m: float = M) -> list:
    """A boolean picture as polygons with holes, in metres. keep(ring_xy) -> True keeps a small polygon anyway;
    keep_hole(ring_xy) -> False fills a hole whatever its size."""
    import contourpy
    z = np.pad(mask.astype(np.float32), 1)
    # smoothed over 0.5 m first: the 0.5 m steps left from the 2018 grid become gentle bends, corners get a kerb's radius
    z = np.asarray(Image.fromarray((z * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(SMOOTH / m))).astype(np.float32) / 255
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


def trace(look: Path | None = None, campus: bool = False) -> dict:
    """campus: the whole campus from the 15 cm photo of all of it (meta.json `campus_img_15cm`) instead of the
    route strip. There the photo moves an edge only within ON_CAMPUS of a campus building or car park and outside
    the house blocks (`house_blocks`): among the houses the asphalt-grey things are roofs and private drives. The
    rest keeps the 2018 grid's edge, smoothed and straightened like every outline here."""
    meta = json.loads((SRC / "indiana" / "meta.json").read_text())
    src = meta["campus_img_15cm" if campus else "route_img"]
    m = M_CAMPUS if campus else M
    e = src["ext"]
    kx, ky = math.cos(math.radians(meta["lat0"])) * 111320, 110574
    x0, x1 = (e["xmin"] - meta["lon0"]) * kx, (e["xmax"] - meta["lon0"]) * kx
    y0, y1 = (e["ymin"] - meta["lat0"]) * ky, (e["ymax"] - meta["lat0"]) * ky
    W, H = int(round((x1 - x0) / m)), int(round((y1 - y0) / m))
    im = Image.open(SRC / "indiana" / src["file"]).convert("RGB").resize((W, H), Image.BICUBIC)
    a = np.asarray(im).astype(np.float32)
    R, B = a[..., 0], a[..., 2]
    lum = _blur(0.299 * R + 0.587 * a[..., 1] + 0.114 * B, 0.2 / m)
    warm = _blur(R - B + 100, 0.3 / m) - 100
    spread = _blur(a.max(2) - a.min(2), 0.3 / m)
    asphalt = (warm < 11.5) & (spread < 15) & (lum > 78) & (lum < 138)
    lawn = (warm > 14) & (lum < 140)
    bright = lum > 150                                         # a kerb's top (_islands)
    lawn_isl = lawn & (_blur(R - a[..., 1] + 100, 0.3 / m) - 100 < 12)    # lawn is not red (brick, roofs)

    old = np.array(Image.open(SRC / "indiana" / "car_surface_2018.png").convert("1"), dtype=bool)
    xs, ys = x0 + (np.arange(W) + .5) * m, y1 - (np.arange(H) + .5) * m
    c = np.clip(((xs - cg.X0) / cg.RES).astype(int), 0, cg.W - 1)
    r = np.clip(((cg.Y1 - ys) / cg.RES).astype(int), 0, cg.H - 1)
    old = old[np.ix_(r, c)]
    old = _blur(old * 255.0, 0.75 / m) > 127                       # without its 0.5 m staircase

    import yaml
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    osm = json.loads((SRC / "pnw_hammond_osm.json").read_text())
    roofs = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(roofs)
    for b in list(osm["buildings"]) + list(extra.get("buildings", [])) + list(extra.get("building_info", {}).values()):
        if b.get("pts"):
            d.polygon([((x - x0) / m, (y1 - y) / m) for x, y in b["pts"]], fill=255)
    roof = _morph(np.asarray(roofs) > 127, int(3.0 / m), True)     # roofs lean on the photo, and many are asphalt-grey
    asphalt &= ~roof
    concrete = (lum > 150) & (spread < 40)
    concrete = _morph(_morph(concrete, int(0.3 / m), False), int(0.3 / m), True)     # not painted lines
    asphalt = _morph(_morph(asphalt, int(0.3 / m), False), int(0.3 / m), True)       # no hair-thin bits
    # The 2018 grid says WHICH areas are car surfaces; the photo only moves their edges, by up to BAND metres.
    # Deeper inside than that it stays car surface whatever stands on it (parked cars, painted stalls), further
    # outside it never becomes one (a grey patch under a tree is not a road). In the band: asphalt-grey is car
    # surface, lawn and concrete are not, and anything else (paint, a vehicle, deep shadow) stays as it was.
    inside, reach = _morph(old, int(BAND / m), False), _morph(old, int(BAND / m), True)
    car = inside | (reach & (asphalt | (old & ~lawn & ~concrete)))
    # Further out than the band, only plain asphalt that hangs together with a known car surface is added, up
    # to GROW metres: a parking row the 2018 grid cut off, not a grey patch somewhere on a lawn.
    way = Image.fromarray((_morph(_morph(asphalt, int(0.3 / m), True), int(0.3 / m), False) * 255).astype(np.uint8))
    grown = Image.fromarray((car * 255).astype(np.uint8))
    for _ in range(int(GROW / m)):
        nxt = Image.fromarray(np.maximum(np.minimum(np.asarray(grown.filter(ImageFilter.MaxFilter(3))), np.asarray(way)),
                                         np.asarray(grown)))
        if nxt.tobytes() == grown.tobytes():
            break
        grown = nxt
    car = np.asarray(grown) > 127
    # painted stalls and hatching at the edge of a car park leave teeth: fill notches under 4 m wide, unless
    # the photo shows lawn or concrete there
    car |= _morph(_morph(car, int(2.0 / m), True), int(2.0 / m), False) & ~lawn & ~concrete & ~roof
    car = _morph(_morph(car, int(0.7 / m), True), int(0.7 / m), False)               # close painted lines and joints
    car = _morph(_morph(car, int(0.7 / m), False), int(0.7 / m), True)               # nothing narrower than 1.4 m
    if campus:
        import campus_buildings as cb
        trust = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(trust)
        for b in list(cb.load_osm(extra)["buildings"]) + list(extra.get("buildings", [])):
            d.polygon([((x - x0) / m, (y1 - y) / m) for x, y in b["pts"]], fill=255)
        for pts in osm["parking"]:
            d.polygon([((x - x0) / m, (y1 - y) / m) for x, y in pts], fill=255)
        trust = Image.fromarray((_morph(np.asarray(trust) > 127, int(ON_CAMPUS / m), True) * 255).astype(np.uint8))
        d = ImageDraw.Draw(trust)
        for hb in extra.get("house_blocks", []):
            d.polygon([((x - x0) / m, (y1 - y) / m) for x, y in hb["pts"]], fill=0)
        car = np.where(np.asarray(trust) > 127, car, old)
        car = _along_grid(car, m)
    rebuilt = Image.new("L", (W, H), 0)                         # car parks with islands the 2018 grid lacks
    d = ImageDraw.Draw(rebuilt)
    for cp in extra["ground"].get("car_park_islands") or []:
        d.polygon([((x - x0) / m, (y1 - y) / m) for x, y in cp["pts"]], fill=255)
    rebuilt = np.asarray(rebuilt) > 127
    if rebuilt.any():
        car &= ~(_islands(car, lawn_isl, bright, m) & rebuilt)
    lawn_share = lawn

    def to_xy(p):
        return np.column_stack([x0 + p[:, 0] * m + m / 2, y1 - p[:, 1] * m - m / 2])

    def is_lawn_island(ring):                                  # a hole stays only if it is mostly lawn
        if campus and abs(area(ring)) >= 300.0:                # (a whole block between streets is not an island)
            return True
        cc = ((ring[:, 0] - x0) / m).astype(int)
        rr = ((y1 - ring[:, 1]) / m).astype(int)
        c0, c1, r0, r1 = max(0, cc.min()), min(W, cc.max() + 1), max(0, rr.min()), min(H, rr.max() + 1)
        isl = Image.new("1", (c1 - c0, r1 - r0), 0)
        ImageDraw.Draw(isl).polygon([(u - c0, v - r0) for u, v in zip(cc.tolist(), rr.tolist())], fill=1)
        isl = np.asarray(isl, bool)
        return isl.any() and lawn_share[r0:r1, c0:c1][isl].mean() > 0.5

    polys = outlines(car, to_xy, MIN_AREA, MAX_HOLE, TOLERANCE, keep_hole=is_lawn_island, m=m)
    polys = [p for p in polys if abs(area(np.array(p["outer"]))) >= 8.0]
    doc = {
        "what": "car surfaces " + ("of the whole campus" if campus else "along the route") + " (asphalt as seen from above), outlines in campus metres",
        "source": src["source"] + ", " + src["file"] + "; kept from car_surface_2018.png where the photo cannot say"
                  + (f", further than {ON_CAMPUS:.0f} m from a campus building or car park, and in the house blocks" if campus else ""),
        "made_by": "tools/campus_roads.py (do not edit by hand: change the tool, or add a site patch in pnw_hammond_extra.yaml)",
        "accuracy": "edges +/- 0.5 m where the asphalt is in the sun; the 2018 outline (+/- 1.5 m) under shadow, trees and parked cars",
        "extent": {"x0": round(max(x0, cg.X0) + 1.0, 2), "x1": round(min(x1, cg.X0 + cg.W * cg.RES) - 1.0, 2),
                   "y0": round(max(y0, cg.Y1 - cg.H * cg.RES) + 1.0, 2), "y1": round(min(y1, cg.Y1) - 1.0, 2)},
        "simplify_tolerance_m": TOLERANCE,
        "polygons": polys,
    }
    if look:
        look.mkdir(parents=True, exist_ok=True)
        over = Image.fromarray(a.astype(np.uint8))
        d = ImageDraw.Draw(over, "RGBA")

        def px(ring):
            return [((x - x0) / m, (y1 - y) / m) for x, y in ring]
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
            over.crop((0, H * i // n, W, H * (i + 1) // n)).save(look / f"roads_{'campus_' if campus else ''}{i + 1}_of_{n}.jpg", quality=85)
    return doc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--look", default=None, help="folder for pictures: new outlines (cyan, holes yellow) and the 2018 grid (red) over the photo")
    ap.add_argument("--campus", action="store_true",
                    help="the whole campus from the 15 cm photo of all of it; rewrites car_outline_2023_campus.json")
    ap.add_argument("--out", default=None)
    a_ = ap.parse_args()
    a_.out = a_.out or str(OUT_CAMPUS if a_.campus else OUT)
    doc_ = trace(Path(a_.look) if a_.look else None, a_.campus)
    Path(a_.out).write_text(json.dumps(doc_, separators=(",", ":")).replace('{"outer"', '\n{"outer"') + "\n")
    n_ = sum(len(p["outer"]) + sum(len(h) for h in p["holes"]) for p in doc_["polygons"])
    print(f"{len(doc_['polygons'])} outlines, {n_} corners, "
          f"{sum(abs(area(np.array(p['outer']))) for p in doc_['polygons']):.0f} m2 -> {a_.out}")
