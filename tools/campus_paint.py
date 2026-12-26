#!/usr/bin/env python3
"""A clear picture of the campus ground: grass green, walkways light, car surfaces dark.

The 2023 aerial photo (IndianaMap, CC0) was taken in early spring: brown lawns, grey concrete and grey asphalt
run into each other, and long shadows cover parts of the walks. Draped on the ground as it is, nobody can tell
a walkway from a lawn from a drive in the simulator. This makes the picture that is draped instead:

  car surface  where the model's ground is at road level (cut along the same edge as the meshes), dark;
               bright paint on it (the yellow walking lane, parking lines) is kept from the photo;
  curb top     a 0.4 m concrete band along every car surface, because the model has a curb along every one;
  road paint   the yellow ladder-marked walking lane and other `markings` of pnw_hammond_extra.yaml, drawn as lines;
  pads         concrete at road level (site patches of that material), a little greyer than a walkway;
  walkway      where the photo shows concrete: bright and colourless, or grey and colourless in shade; and where
               OpenStreetMap has a walkway and the photo is in shadow there or shows nothing within 2.5 m of
               it (coarse pixels), light. Every mapped walkway is one strip with straight parallel edges,
               its width read off the photo where the photo shows it;
  grass        everything else, green. Under building outlines too: the buildings stand on it.
The photo's own light and dark is kept faintly on top, so tree shadows and joints still show.

It changes what the ground LOOKS like, for people and for the simulated camera. It does not change a single
height or collision. `gen_campus.py --ground-look photo` drapes the untouched photo instead.

Only numpy and Pillow, so it runs wherever gen_campus.py runs.

    python tools/campus_paint.py --out /tmp/painted      # writes aerial.jpg and route.jpg to look at
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import campus_ground as cg

SRC = Path(__file__).resolve().parents[1] / "worlds_src"
GRASS, WALK, ASPHALT = (84, 128, 62), (205, 202, 192), (62, 62, 66)
FLUSH, YELLOW = (176, 174, 168), (222, 186, 48)     # concrete at road level (a pad beside a drive); road paint


def _morph(mask: np.ndarray, px: int, grow: bool) -> np.ndarray:
    """Grow or shrink a mask by `px` pixels (square neighbourhood)."""
    if px < 1:
        return mask
    try:                                   # separable, so the 15 cm campus photo (35 million pixels) takes seconds
        from scipy import ndimage
        f = ndimage.maximum_filter if grow else ndimage.minimum_filter
        return f(np.asarray(mask, bool), size=2 * px + 1, mode="constant", cval=not grow)
    except ImportError:
        f = ImageFilter.MaxFilter(2 * px + 1) if grow else ImageFilter.MinFilter(2 * px + 1)
        return np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(f)) > 127


def _blur(a: np.ndarray, radius: float) -> np.ndarray:
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))).astype(np.float32)


def _grain(H: int, W: int, tile: int, band: tuple, seed: int) -> np.ndarray:
    """Noise between about -1 and 1 that repeats every `tile` pixels without a seam (filtered in the frequency
    domain; `band`: the wavelengths kept, as cycles per tile), laid over an H x W picture."""
    rng = np.random.default_rng(seed)
    fy, fx = np.meshgrid(np.fft.fftfreq(tile), np.fft.fftfreq(tile), indexing="ij")
    f = np.hypot(fx, fy) * tile
    x = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((tile, tile))) * ((f >= band[0]) & (f <= band[1]))))
    x = np.clip(x / (2.5 * x.std()), -1.0, 1.0).astype(np.float32)
    return np.tile(x, (H // tile + 1, W // tile + 1))[:H, :W]


def _straighten(mask: np.ndarray, smooth_px: float, tol_px: float, min_area_px: float) -> np.ndarray:
    """A mask redrawn from its own outlines after smoothing and Douglas-Peucker simplification."""
    import contourpy
    from campus_roads import area, simplify
    z = np.pad(mask, 1).astype(np.uint8) * 255
    z = np.asarray(Image.fromarray(z).filter(ImageFilter.GaussianBlur(smooth_px)), dtype=np.float32) / 255
    polys, offsets = contourpy.contour_generator(z=z, fill_type=contourpy.FillType.OuterOffset).filled(0.5, 2.0)
    items = []
    for pts, offs in zip(polys, offsets):
        rings = [pts[a:b - 1] - 0.5 for a, b in zip(offs[:-1], offs[1:])]       # -1 for the padding, +0.5 to pixel corners
        size = abs(area(rings[0]))
        if size >= min_area_px:
            items.append((size, [simplify(r, tol_px) for r in rings]))
    out = Image.new("L", (mask.shape[1], mask.shape[0]), 0)
    d = ImageDraw.Draw(out)
    for _, rings in sorted(items, key=lambda t: -t[0]):                         # islands after what holds them
        for k, ring in enumerate(rings):
            if len(ring) >= 3 and (k == 0 or abs(area(ring)) >= min_area_px):
                d.polygon([tuple(q) for q in ring.tolist()], fill=0 if k else 255)
    return np.asarray(out) > 127


ROOF_LEAN = 2.5        # m: photo-seen paving this close to a building outline is not trusted (the roof's own edge)
REACH, NEAR, MAX_OFF, PLAZA = 5.0, 1.0, 1.5, 7.5      # m: how far across a walkway line the photo is read; how
#   near the line concrete must lie to belong to it; how far a walkway's middle may lie from its line; from what
#   width on it is a paved place, not a walkway


ADJOINS, ADJOINS_FOR = 1.0, 3.0    # m: concrete that reaches this far outside a strip's edge, for this long a stretch,
#   is paving that adjoins the walk (an apron, a landing) and stays in the picture; anything less is the walk's own
#   ragged edge and is taken out. Before 8 Dec a run up to 1.5 m wider than its strip was taken out whole, which
#   painted the 1.6 m apron beside the main walk as lawn wherever the photo read it a pixel narrow.


def _adjoining(excess: list, step: float = 0.5) -> list:
    """Which readings lie in a stretch of at least ADJOINS_FOR metres where the concrete reaches ADJOINS past the edge."""
    out, i = [False] * len(excess), 0
    while i < len(excess):
        if excess[i] <= ADJOINS:
            i += 1
            continue
        j = i
        while j + 1 < len(excess) and excess[j + 1] > ADJOINS:
            j += 1
        if (j - i + 1) * step >= ADJOINS_FOR:
            out[i:j + 1] = [True] * (j - i + 1)
        i = j + 1
    return out


STRAIGHT, FILLET_MIN, FILLET_MAX, FILLET_ANGLES = 4.0, 0.4, 6.0, (15.0, 150.0)
SAME_WIDTH, SAME_MIDDLE = 0.3, 0.35
# share: stretches of one walkway whose widths differ by less are one width; m: and whose middles lie this close
# to the line's, one middle (_strips)
# degrees: consecutive stretches of one walkway that turn less than this are one straight walk and get one pair
#   of edges; m: the smallest and largest radius of a rounded corner between two walks that is drawn as one
#   (larger: a paved place, the photo's outline is kept); degrees: between which angles two walks get one


def _strips(seen: np.ndarray, walks: list, x0: float, y1: float, mx: float, my: float):
    """One straight-edged strip per stretch of mapped walkway. Returns (stretches, counts). A stretch: its ends
    a and b, unit direction u, length L, lo and hi (its two edges, metres to the left of a -> b), kind and
    cleared (quads where the photo's own ragged run of that walkway lies). Stretches of one walkway that go
    straight on (within STRAIGHT degrees) are read together and share their edges, so a straight walk has no
    step at every map point."""
    H, W = seen.shape
    lat = np.arange(-REACH, REACH + 1e-6, max(mx, my))
    mid = len(lat) // 2
    out, counts = [], {"edges read off the photo": 0, "map width, photo shows nothing": 0, "paved place, photo kept": 0}

    def read(a, b):
        """The concrete at the line a -> b, every half metre: [(t, left, right)], how many places, on the picture?"""
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = -uy, ux
        ts = np.arange(0.25, L, 0.5) if L >= 1.0 else np.array([L / 2])
        px = a[0] + ux * ts[:, None] + nx * lat[None, :]
        py = a[1] + uy * ts[:, None] + ny * lat[None, :]
        u, v = ((px - x0) / mx).astype(int), ((y1 - py) / my).astype(int)
        ok = (u >= 0) & (u < W) & (v >= 0) & (v < H)
        rows = np.zeros(u.shape, bool)
        rows[ok] = seen[v[ok], u[ok]]
        runs = []
        for k in range(len(ts)):
            r = rows[k]
            close = np.nonzero(r & (np.abs(lat) <= NEAR))[0]
            if not len(close):
                continue
            i = j = int(close[np.argmin(np.abs(close - mid))])
            while i > 0 and r[i - 1]:
                i -= 1
            while j < len(lat) - 1 and r[j + 1]:
                j += 1
            runs.append((float(ts[k]), float(lat[i]), float(lat[j])))
        return runs, len(ts), bool(ok[:, mid].any())

    for width, pts in walks:
        legs = [(a, b) for a, b in zip(pts[:-1], pts[1:]) if math.hypot(b[0] - a[0], b[1] - a[1]) >= 0.05]
        groups = []                                            # runs of legs that go straight on
        for a, b in legs:
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            if groups and abs((ang - groups[-1][0] + math.pi) % (2 * math.pi) - math.pi) <= math.radians(STRAIGHT):
                groups[-1][1].append((a, b))
            else:
                groups.append((ang, [(a, b)]))
        done = []
        for _, group in groups:
            got = [read(a, b) for a, b in group]
            runs = [r for g in got for r in g[0]]
            places = sum(g[1] for g in got)
            left, right, kind = -width / 2, width / 2, "map width, photo shows nothing"
            if len(runs) >= max(3, 0.3 * places):
                lo, hi = float(np.median([r[1] for r in runs])), float(np.median([r[2] for r in runs]))
                if hi - lo >= PLAZA:
                    kind = "paved place, photo kept"
                elif abs((lo + hi) / 2) <= MAX_OFF and hi - lo >= 0.9:
                    left, right, kind = lo, hi, "edges read off the photo"
            done.append([group, got, left, right, kind, sum(math.dist(a, b) for a, b in group)])
        # one walkway, one width (17 Dec): the stretches between its bends were read one by one, and their widths
        # differed by a few tenths, a step at every bend. Where a stretch's width is within SAME_WIDTH of the
        # walkway's (the median over its read stretches, by length), it gets that width about its own middle;
        # a stretch the photo shows nothing of gets it about the line.
        read_ = [d_ for d_ in done if d_[4] == "edges read off the photo"]
        if len(read_) >= 2:
            ws = np.array([d_[3] - d_[2] for d_ in read_])
            order = np.argsort(ws)
            cum = np.cumsum(np.array([d_[5] for d_ in read_])[order])
            common = float(ws[order][np.searchsorted(cum, cum[-1] / 2)])
            mids = np.array([(d_[2] + d_[3]) / 2 for d_ in read_])
            middle = float(mids[order][np.searchsorted(cum, cum[-1] / 2)])   # (near enough: by width's order)
            for d_ in read_:
                if abs((d_[3] - d_[2]) - common) <= SAME_WIDTH * common:
                    centre = (d_[2] + d_[3]) / 2
                    if abs(centre - middle) <= SAME_MIDDLE:             # nor a step sideways at each bend
                        centre = middle
                    d_[2], d_[3] = centre - common / 2, centre + common / 2
            for d_ in done:                                    # under trees: that width too, not the map's
                if d_[4] == "map width, photo shows nothing":
                    d_[2], d_[3] = -common / 2, common / 2
        for group, got, left, right, kind, _ in done:
            for (a, b), (seg_runs, _, on_picture) in zip(group, got):
                L = math.hypot(b[0] - a[0], b[1] - a[1])
                ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
                nx, ny = -uy, ux
                counts[kind] += on_picture and L >= 0.3

                def quad(t0, t1, l, r):
                    return [(a[0] + ux * t0 + nx * l, a[1] + uy * t0 + ny * l), (a[0] + ux * t1 + nx * l, a[1] + uy * t1 + ny * l),
                            (a[0] + ux * t1 + nx * r, a[1] + uy * t1 + ny * r), (a[0] + ux * t0 + nx * r, a[1] + uy * t0 + ny * r)]
                cleared = []
                if kind == "edges read off the photo":         # take out the photo's version of this stretch,
                    beyond_l = _adjoining([left - l for t, l, r in seg_runs])     # but not paving that adjoins the walk
                    beyond_r = _adjoining([r - right for t, l, r in seg_runs])
                    for (t, l, r), bl, br in zip(seg_runs, beyond_l, beyond_r):
                        if bl or br:
                            cleared.append(quad(t - 0.3, t + 0.3, left if bl else min(left, l - 0.3), right if br else max(right, r + 0.3)))
                        elif r - l <= (right - left) + 1.5:
                            cleared.append(quad(t - 0.3, t + 0.3, l - 0.3, r + 0.3))
                out.append({"a": tuple(a), "b": tuple(b), "u": (ux, uy), "L": L, "lo": left, "hi": right, "kind": kind,
                            "quad": quad(0.0, L, left, right), "cleared": cleared})
    return out, counts


def _junctions(stretches: list, seen: np.ndarray, x0: float, y1: float, mx: float, my: float):
    """Where walkway stretches meet: one clean polygon per meeting point, and a rounded corner between two walks
    where the photo shows one. Returns (polygons to fill, polygons where the photo's own version is taken out,
    the rounded corners as [x, y, radius]).

    At a meeting point the stretches are taken in order round it. Two neighbours' facing edges meet in a
    corner; the strips end at the point itself (a walk's end keeps a square end half its width long), so no
    strip's square end sticks out past another walk's edge. A rounded corner is a circle touching both edges, its radius fitted to the
    photo (_fillet); shadow and trees give a square corner."""
    H, W = seen.shape

    def at(X, Y):
        u, v = ((X - x0) / mx).astype(int), ((y1 - Y) / my).astype(int)
        ok = (u >= 0) & (u < W) & (v >= 0) & (v < H)
        out = np.zeros(X.shape, bool)
        out[ok] = seen[v[ok], u[ok]]
        return out
    nodes = {}
    for s in stretches:
        ux, uy = s["u"]
        for end, d, lo, hi in ((s["a"], (ux, uy), s["lo"], s["hi"]), (s["b"], (-ux, -uy), -s["hi"], -s["lo"])):
            nodes.setdefault((round(end[0], 2), round(end[1], 2)), []).append({"d": d, "lo": lo, "hi": hi, "L": s["L"]})
    fills, clears, rounded = [], [], []
    for N, arms in nodes.items():
        arms.sort(key=lambda r: math.atan2(r["d"][1], r["d"][0]))
        poly = []
        for i, A in enumerate(arms):
            B = arms[(i + 1) % len(arms)]
            (dx, dy), (ex, ey) = A["d"], B["d"]
            P = (N[0] - dy * A["hi"], N[1] + dx * A["hi"])        # A's edge on its counter-clockwise side
            Q = (N[0] - ey * B["lo"], N[1] + ex * B["lo"])        # the next stretch's edge on its clockwise side
            poly.append(P)
            if len(arms) == 1:                                    # a walk's end: square, half its width long
                e = (A["hi"] - A["lo"]) / 2
                poly += [(P[0] - dx * e, P[1] - dy * e), (Q[0] - dx * e, Q[1] - dy * e), Q]
                continue
            phi = (math.atan2(ey, ex) - math.atan2(dy, dx)) % (2 * math.pi) or 2 * math.pi
            den = dx * ey - dy * ex
            if abs(den) > 0.17:                                   # the two edges are not parallel
                wx, wy = Q[0] - P[0], Q[1] - P[1]
                s_, t_ = (wx * ey - wy * ex) / den, (wx * dy - wy * dx) / den
                C = (P[0] + dx * s_, P[1] + dy * s_)
                widest = max(abs(A["hi"]), abs(A["lo"]), abs(B["hi"]), abs(B["lo"]))
                if phi < math.pi and -0.05 <= s_ <= A["L"] and -0.05 <= t_ <= B["L"]:
                    poly.append(C)
                    arc = _fillet(C, A["d"], B["d"], phi, min(A["L"] - s_, B["L"] - t_), at)
                    if arc:
                        fills.append(arc[0])
                        clears.append(arc[1])
                        rounded.append([round(C[0], 1), round(C[1], 1), round(arc[2], 1)])
                elif phi > math.pi and math.dist(C, N) <= 2.5 * widest:
                    poly.append(C)                                # the outside of a bend: a mitre
            poly.append(Q)
        if len(poly) >= 3:
            fills.append(poly)
    return fills, clears, rounded


def _fillet(C, d, e, phi, room, at):
    """The rounded corner at C between the edges that leave it along d and e (angle phi between them), fitted to
    the photo: `at(xs, ys)` says where it shows concrete. Every radius from none to FILLET_MAX is tried against
    the photo over the whole corner (points 0.2 m apart, none within 0.25 m of an edge, where a strip's edge and
    the photo's may differ); the one that explains most points better than a square corner is drawn, if the
    photo shows concrete on 85 % of it and lawn on 70 % of the metre beyond its arc. (outline, the area to take the photo's version out of, radius) or None."""
    if not math.radians(FILLET_ANGLES[0]) <= phi <= math.radians(FILLET_ANGLES[1]):
        return None
    half = phi / 2
    sn, tn = math.sin(half), math.tan(half)
    bn = math.hypot(d[0] + e[0], d[1] + e[1])
    bx, by = (d[0] + e[0]) / bn, (d[1] + e[1]) / bn
    reach = min(room, 12.0)                                       # how far along each edge the corner is looked at
    if reach < 1.0:
        return None
    g = np.arange(0.1, reach, 0.2)
    A, B = np.meshgrid(g, g)
    keep = (A * math.sin(phi) >= 0.25) & (B * math.sin(phi) >= 0.25)
    A, B = A[keep], B[keep]
    if len(A) < 12:
        return None
    X, Y = C[0] + d[0] * A + e[0] * B, C[1] + d[1] * A + e[1] * B
    photo = at(X, Y)
    along = (X - C[0]) * bx + (Y - C[1]) * by                     # how far out from the corner
    vote = np.where(photo, 1, -1)
    best = (0, 0.0, None)
    for R in np.arange(FILLET_MIN, min(FILLET_MAX, (reach - 0.3) * tn) + 1e-6, 0.1):
        T, oc = R / tn, R / sn
        cx, cy = C[0] + bx * oc, C[1] + by * oc
        paved = (A <= T) & (B <= T) & (along <= oc) & ((X - cx) ** 2 + (Y - cy) ** 2 >= R * R)
        gain = int(vote[paved].sum())                             # points this corner explains better than a square one
        if gain > best[0]:
            best = (gain, float(R), paved)
    gain, R, paved = best
    if R <= 0 or R >= FILLET_MAX - 0.05 or gain < 4:
        return None                    # none; or as large as was tried: a paved place, the photo's outline stays
    T = R / tn
    beyond = (A <= T + 1.0) & (B <= T + 1.0) & ~paved             # just past the arc there must be lawn
    if photo[paved].mean() < 0.85 or (beyond.sum() >= 4 and photo[beyond].mean() > 0.3):
        return None
    T, oc = R / tn, R / sn
    cx, cy = C[0] + bx * oc, C[1] + by * oc
    T1, T2 = (C[0] + d[0] * T, C[1] + d[1] * T), (C[0] + e[0] * T, C[1] + e[1] * T)
    a1, a2 = math.atan2(T1[1] - cy, T1[0] - cx), math.atan2(T2[1] - cy, T2[0] - cx)
    da = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    n = max(4, int(abs(da) * R / 0.15))
    arc = [(cx + R * math.cos(a1 + da * j / n), cy + R * math.sin(a1 + da * j / n)) for j in range(n + 1)]
    far = min(reach, T + 1.0)
    return [C] + arc, [C, (C[0] + d[0] * far, C[1] + d[1] * far), (C[0] + e[0] * far, C[1] + e[1] * far)], R


SHADE_FRINGE = 3.0   # m: how far from a strip paving seen only in deep shadow is not believed
FRINGE = 1.2      # m: paving the photo alone shows that lies wholly this close to a walkway strip is the strip's
#                   own ragged edge (teeth and bumps where shadow and leaves broke it up), not a pad of its own


def _off_the_strips(photo: np.ndarray, strips: np.ndarray, dark: np.ndarray, mx: float) -> np.ndarray:
    """photo without the strips' ragged fringe (17 Dec): within FRINGE of a strip, paving the photo alone shows
    is kept only next to paving it shows further out (where a plaza, a landing or a pad meets the walk), and
    what that leaves of a piece under 2 m2 goes too. In deep shadow (`dark`) within SHADE_FRINGE of a strip the
    photo is not trusted at all: there its 'concrete' is the edge of a tree's or a building's shadow."""
    try:
        from scipy import ndimage
    except ImportError:
        return photo
    f = max(1, int(round(FRINGE / mx)))
    photo = photo & ~(dark & _morph(strips, int(round(SHADE_FRINGE / mx)), True))
    band = _morph(strips, f, True)
    out = photo & (~band | _morph(photo & ~band, f, True))
    lab, n = ndimage.label(out)
    if n:
        size = ndimage.sum(out, lab, np.arange(1, n + 1)) * mx * mx
        small = np.isin(lab, np.nonzero(size < 2.0)[0] + 1) & _morph(strips, 2 * f, True)
        out &= ~small
    return out


CAMPUS_15CM = "campus_img_15cm"      # worlds_src/indiana/meta.json: the 2023 photo of the whole campus at 15 cm


def aerial_ext(meta: dict) -> dict:
    """lon/lat box of the painted campus picture (aerial.jpg and its *_surface.png): it is painted from the 15 cm
    photo, which since 18 Dec reaches further east and north than the 50 cm one (`img`)."""
    return meta[CAMPUS_15CM]["ext"] if CAMPUS_15CM in meta else meta["img"]["ext"]


SURFACE = {"lawn": 0, "pavement": 80, "car surface": 160, "paving at road level": 240}    # grey values of *_surface.png


def patch_material(sp: dict) -> str:
    """A site patch's material for paint_all: `exact` grass is drawn to the kerb's face, so the kerb's band stays."""
    m = sp.get("material", "grass")
    return "grass_kerbed" if m == "grass" and sp.get("exact") else m


KERB = 0.4             # m, the concrete band drawn along every car surface (the curb's top)
CAMPUS_MARGIN = 30.0   # the photo is trusted to show paving this far from a campus building or car park
PATH_MARGIN = 14.0     # and this far from a campus walkway


def paint(photo: Path, ext: dict, lat0: float, lon0: float, raised: np.ndarray, roofs: list, walks: list,
          campus: list = (), paved: list = (), open_sky: list = (), campus_paths: list = (),
          patches: list = (), ramps: list = (), markings: list = (), houses: list = (), grades: list = (),
          low_lawns: list = (), up: int = 2) -> Image.Image:
    """photo: the aerial picture; ext: its lon/lat box; raised: campus_ground's Ground.raised (share of each
    cell that is raised ground; under one half is road level); roofs: building outlines [[(x, y), ...]]; walks: [(width_m, [(x, y), ...])] from OpenStreetMap;
    campus: outlines of campus buildings and car parks - further than CAMPUS_MARGIN from all of them only the
    streets and the mapped sidewalks are drawn, because there the photo's light patches are house roofs and
    driveways (empty: the photo is trusted everywhere); campus_paths: walkways that are not street sidewalks,
    [[(x, y), ...]] - the photo is trusted within PATH_MARGIN of them too (the plaza and the bell pad are further
    than CAMPUS_MARGIN from any building); paved: areas that are paving whatever the photo shows
    (the floor under a roof on columns); open_sky: courtyards inside a building outline; patches: the site
    patches of pnw_hammond_extra.yaml, [(material, [(x, y), ...])] in file order - places where the photo is
    out of date or unclear, painted plainly as grass or concrete (asphalt ones are already in `car`); ramps:
    outlines of the curb ramps, which are concrete although the ground model cuts them into the car surface;
    markings: painted lines the model knows about (pnw_hammond_extra.yaml `markings`), drawn instead of what
    the photo shows of them; houses: blocks of houses next to the campus (`house_blocks`) - the model has no
    houses, and there the photo's light patches are roofs and driveways, so only streets and mapped walkways are
    drawn, as further than CAMPUS_MARGIN from the campus; grades: outlines of the street edges with no curb
    (campus_ground `grades`), lawn graded down to the street: lawn, not car surface, and no kerb band;
    low_lawns: outlines of lawn at road level (`ground.lawn_at_road_level`): lawn, with the kerb band on the walk
    beside it, where the step is."""
    kx, ky = math.cos(math.radians(lat0)) * 111320, 110574
    im = Image.open(photo).convert("RGB")
    im = im.resize((im.width * up, im.height * up), Image.BICUBIC)
    a = np.asarray(im).astype(np.float32)
    H, W, _ = a.shape
    x0, x1 = (ext["xmin"] - lon0) * kx, (ext["xmax"] - lon0) * kx
    y0, y1 = (ext["ymin"] - lat0) * ky, (ext["ymax"] - lat0) * ky
    mx, my = (x1 - x0) / W, (y1 - y0) / H                      # metres per pixel, each way

    def to_px(pts):
        return [((x - x0) / mx, (y1 - y) / my) for x, y in pts]

    # the ground model's own edge: `raised` is cut at one half for the meshes (campus_ground._cut), and
    # here in the same way, so the dark area ends where the curb face stands
    field = Image.fromarray(np.asarray(raised, dtype=np.float32), mode="F").transform(
        (W, H), Image.EXTENT, ((x0 - cg.X0) / cg.RES, (cg.Y1 - y1) / cg.RES, (x1 - cg.X0) / cg.RES, (cg.Y1 - y0) / cg.RES),
        Image.BILINEAR, fillcolor=1.0)        # past the grid's edge (a few cm of the photo): raised, no kerb band
    is_car = np.asarray(field) < 0.5
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    for p in roofs:
        d.polygon(to_px(p), fill=255)
    for p in open_sky:
        d.polygon(to_px(p), fill=0)
    is_roof = np.asarray(mask) > 127

    def area_mask(polys, grow_m=0.0, step=8):
        m = Image.new("L", (max(1, W // step), max(1, H // step)), 0)
        dd = ImageDraw.Draw(m)
        for p in polys:
            dd.polygon([(u / step, v / step) for u, v in to_px(p)], fill=255)
        if grow_m:
            m = m.filter(ImageFilter.MaxFilter(2 * max(1, int(round(grow_m / (step * mx)))) + 1))
        return np.asarray(m.resize((W, H), Image.NEAREST)) > 127

    on_campus = area_mask(campus, CAMPUS_MARGIN) if len(campus) else np.ones((H, W), bool)
    if len(campus) and len(campus_paths):
        m = Image.new("L", (max(1, W // 8), max(1, H // 8)), 0)
        dd = ImageDraw.Draw(m)
        for pts in campus_paths:
            dd.line([(u / 8, v / 8) for u, v in to_px(pts)], fill=255, width=max(1, int(round(2 * PATH_MARGIN / (8 * mx)))))
        on_campus |= np.asarray(m.resize((W, H), Image.NEAREST)) > 127
    if len(houses):
        on_campus &= ~area_mask(houses, step=1)
    is_paved = area_mask(paved, step=1) if len(paved) else np.zeros((H, W), bool)

    R, B = a[..., 0], a[..., 2]
    lum = 0.299 * R + 0.587 * a[..., 1] + 0.114 * B
    chroma = a.max(2) - a.min(2)
    lit = (lum > 138) & (chroma < 42)                          # concrete in the sun
    # concrete in shade has the pixel values of sunlit grass, so it is found by contrast: clearly brighter
    # than the ground a few metres round it, and with little colour (grass in the sun is yellower)
    f = max(1, int(round(0.5 / mx)))
    low = Image.fromarray(np.clip(lum, 0, 255).astype(np.uint8)).resize((max(1, W // f), max(1, H // f)), Image.BOX)
    around = low.filter(ImageFilter.MinFilter(2 * max(1, int(round(2.5 / (f * mx)))) + 1)).filter(
        ImageFilter.GaussianBlur(3.0 / (f * mx)))
    around = np.asarray(around.resize((W, H), Image.BILINEAR)).astype(np.float32)
    shaded = (lum > 75) & (lum > 1.35 * (around + 5)) & (chroma < 0.17 * a.max(2)) & (B >= R - 26)
    # roofs lean on the photo: the bright edge of a roof lies up to a few metres outside the building's outline
    # and reads as a ragged band of concrete along the wall. Paving that close to a wall is drawn only where
    # the map has a walkway.
    by_roof = _morph(is_roof, max(1, int(round(ROOF_LEAN / mx))), True)
    seen = (lit | shaded) & ~by_roof & on_campus
    k = max(1, int(round(0.35 / mx)))
    seen = _morph(_morph(seen, k, False), k, True)             # drop specks
    seen = _morph(_morph(seen, 2 * k, True), 2 * k, False)     # close joints and thin shadows
    lines = Image.new("L", (W, H), 0)                          # OpenStreetMap's walkways, at their widths
    d = ImageDraw.Draw(lines)
    for width, pts in walks:
        d.line(to_px(pts), fill=255, width=max(1, int(round(width / mx))), joint="curve")
    on_map = np.asarray(lines) > 127
    # keep only what hangs together with concrete that is certain: a good patch in the sun, or a mapped walkway.
    # Light patches on a lawn that touch neither are leaves, bare soil or glare, not paving.
    sure = (_morph(_morph(lit & ~is_roof, int(round(1.0 / mx)), False), int(round(1.0 / mx)), True) | on_map) & seen
    g = max(1, int(round(0.5 / mx)))
    shape = (max(1, W // g), max(1, H // g))
    grow = Image.fromarray((sure * 255).astype(np.uint8)).resize(shape, Image.BOX).point(lambda v: 255 if v > 40 else 0)
    limit = Image.fromarray((seen * 255).astype(np.uint8)).resize(shape, Image.BOX).point(lambda v: 255 if v > 40 else 0)
    for _ in range(120):                                       # spreads up to about 60 m along connected paving
        nxt = Image.fromarray(np.minimum(np.asarray(grow.filter(ImageFilter.MaxFilter(3))), np.asarray(limit)))
        if nxt.tobytes() == grow.tobytes():
            break
        grow = nxt
    seen &= np.asarray(grow.resize((W, H), Image.NEAREST).filter(ImageFilter.MaxFilter(2 * g + 1))) > 127

    in_shadow = _blur(lum, 1.5 / mx) < 85                      # a building's or a tree's shadow: the photo cannot tell
    # ... and all the others too, as straight strips: a walkway is one connected thing from end to end, and
    # the photo shows it in pieces wherever a tree stands over it (Jih, 4 Dec: "the tree is covering the paths
    # but they are straight"). Where a line lies beside the real concrete, both show: fix the line
    # (`path_corrections`), the picture is not the place to hide it.
    evidence = np.where(seen, 255, np.where(in_shadow | is_roof | is_paved, 128, 0)).astype(np.uint8)
    # A walkway has two straight, parallel edges (Jih, 4 Dec: "straighten the pathlines"). So each stretch of a
    # mapped walkway is drawn as one strip with straight edges: where its edges are is read off the photo
    # (the concrete seen across the line every half metre, median over the stretch), and the photo's own
    # ragged version of the same walkway is taken out. Where the photo shows nothing (trees, shadow) the strip
    # has the map's width, centred on the line. Wide paved places (a plaza) keep the photo's outline.
    stretches, counts = _strips(seen, walks, x0, y1, mx, my)
    meetings, rounded_clear, corners = _junctions(stretches, seen, x0, y1, mx, my)
    counts["rounded corners"] = len(corners)
    strip_im, clear_im = Image.new("L", (W, H), 0), Image.new("L", (W, H), 0)
    ds, dc = ImageDraw.Draw(strip_im), ImageDraw.Draw(clear_im)
    for st in stretches:
        ds.polygon(to_px(st["quad"]), fill=255)
        for q in st["cleared"]:
            dc.polygon(to_px(q), fill=255)
    for q in rounded_clear:
        dc.polygon(to_px(q), fill=255)
    for q in meetings:
        ds.polygon(to_px(q), fill=255)
    seen = seen & ~(np.asarray(clear_im) > 127)
    filled = (np.asarray(strip_im) > 127) & ~is_roof

    forced = np.zeros((H, W), np.uint8)                        # 1 grass, 2 concrete, 4 grass with its kerb band: later patches lie on earlier ones
    for material, pts in patches:
        forced[area_mask([pts], step=1)] = {"grass": 1, "concrete": 2, "concrete_at_road_level": 3, "grass_kerbed": 4}.get(material, 0)
    flush = (forced == 3) & is_car                             # paving at road level, like a pad beside a drive
    is_ramp = area_mask(ramps, step=1) if len(ramps) else np.zeros((H, W), bool)
    is_grade = area_mask(grades, step=1) & ~is_ramp if len(grades) else np.zeros((H, W), bool)
    is_car &= ~is_ramp & ~is_grade
    # What the photo alone shows (plazas, aprons, landings, walks the map does not have) gets straight edges:
    # its outlines smoothed over 0.25 m and simplified to straight runs within 0.2 m, then drawn again. The
    # strips, the meeting points, the rounded corners and the site patches are drawn as they are, after that:
    # they are exact shapes already, and simplifying them again cut every arc into a few flat pieces (the bell
    # tower's round pad came out as a lumpy twelve-sided blob).
    exact = filled | (forced == 2)
    photo = (seen | is_paved) & ~exact
    photo = _morph(_morph(photo, k, False), k, True)           # the ragged fringe along a strip's edge goes
    photo = _off_the_strips(photo, filled, in_shadow & ~is_paved, mx)    # and so do the teeth beside it
    # (straightened together with the exact shapes, so a plaza runs into its walks without a seam, and kept only
    # within 0.35 m of what the photo showed, so no exact edge is moved)
    photo = _straighten(photo | exact, 0.25 / mx, 0.2 / mx, 1.5 / (mx * my)) & _morph(photo, k, True)
    walk = ((photo | exact) & (forced != 1) & (forced != 4)) | (forced == 2)
    # the curb's top: a concrete band along every car surface, because the model has a curb along every one
    # (width estimated; real kerbs here are about 0.15 m of kerb and up to 0.6 m of gutter, by the photo)
    kerb = _morph(is_car, max(1, int(round(KERB / mx))), True) & ~is_car & (forced != 1) & ~is_grade
    walk = ((walk | kerb) & ~is_car) | is_ramp
    if len(low_lawns):                                         # lawn, though as low as the car surface
        low = area_mask(low_lawns, step=1) & is_car & ~is_ramp
        is_car &= ~low
        walk &= ~low
    # what each pixel IS, for anything that has to tell a path from the grass beside it (tools/campus_surface.py):
    # the picture only shows it. Same masks as the paint, so the two cannot disagree.
    surface = np.where(is_car, np.where(flush, SURFACE["paving at road level"], SURFACE["car surface"]),
                       np.where(walk, SURFACE["pavement"], SURFACE["lawn"])).astype(np.uint8)
    out = np.empty((H, W, 3), np.float32)
    out[:] = GRASS
    out[walk] = WALK
    out[is_car] = ASPHALT
    out[flush] = FLUSH
    shade = np.clip((lum + 20) / (_blur(lum, 6 / mx) + 20), 0.80, 1.18)      # the photo's own light and dark, faint
    shade[((forced > 0) & ~is_car) | is_ramp] = 1.0             # not where the photo shows something else
    shade = np.where(walk, np.clip(shade, 0.86, 1.06), shade)   # concrete in full sun must not burn out to white
    out *= shade[..., None]
    # grain, so that a lawn is not one flat green and asphalt not one flat grey when seen from the cart's height.
    # Looks only: each kind stays well inside the colour range tests/campus_ground_look_check.py reads it by.
    clumps, fine = _grain(H, W, 512, (2.0, 9.0), 11), _grain(H, W, 384, (40.0, 150.0), 12)
    lawn = ~walk & ~is_car & ~flush
    amp = np.where(lawn, 0.075, np.where(walk, 0.012, 0.03)).astype(np.float32)
    out *= (1.0 + amp * clumps + np.where(lawn, 0.07, np.where(walk, 0.03, 0.06)).astype(np.float32) * fine)[..., None]
    out[..., 0] *= 1.0 + np.where(lawn, 0.07, 0.0).astype(np.float32) * _grain(H, W, 640, (1.0, 4.0), 13)   # drier patches
    painted = Image.new("L", (W, H), 0)                        # markings the model draws itself
    lines_px = max(1, int(round(0.12 / mx)))
    d = ImageDraw.Draw(painted)
    own = []
    for mk in markings:
        if mk.get("kind") != "ladder_lane":
            continue
        (ax, ay), (bx, by) = mk["from"], mk["to"]
        L = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / L, (by - ay) / L
        nx, ny = -uy * mk["width_m"] / 2, ux * mk["width_m"] / 2
        own.append([(ax - nx, ay - ny), (bx - nx, by - ny), (bx + nx, by + ny), (ax + nx, ay + ny)])
        for s_ in (-1, 1):                                     # the two long lines
            d.line(to_px([(ax + s_ * nx, ay + s_ * ny), (bx + s_ * nx, by + s_ * ny)]), fill=255, width=lines_px)
        for k in range(int(L / mk["rung_spacing_m"]) + 1):     # the rungs
            t = k * mk["rung_spacing_m"]
            d.line(to_px([(ax + ux * t - nx, ay + uy * t - ny), (ax + ux * t + nx, ay + uy * t + ny)]), fill=255, width=lines_px)
    own_area = _morph(area_mask(own, step=1), max(1, int(round(0.3 / mx))), True) if own else np.zeros((H, W), bool)
    paint_on_asphalt = is_car & (lum > 150) & ~flush & ~own_area   # markings, and concrete laid flush in a drive
    out[paint_on_asphalt] = np.clip(a[paint_on_asphalt] * 1.05, 0, 255)
    out[(np.asarray(painted) > 127) & is_car] = YELLOW
    for mk in markings:                                        # pavers and joints laid into a plaza
        if mk.get("kind") == "paver_ring":
            _paver_ring(mk, out, walk, shade, x0, y1, mx, my)
    edge = _morph(walk, 1, True) & ~walk & ~is_car             # a thin darker line round every walkway
    out[edge] *= 0.72
    picture = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    # what the photo itself says, for tests/campus_ground_look_check.py: 255 concrete, 128 cannot tell
    # (shadow, under a roof), 0 something else
    picture.info["evidence"] = Image.fromarray(evidence)
    picture.info["strips"] = counts
    picture.info["corners"] = corners
    picture.info["surface"] = Image.fromarray(surface)
    return picture


BRICK = (150, 98, 80)


def _paver_ring(mk: dict, out: np.ndarray, walk: np.ndarray, shade: np.ndarray, x0: float, y1: float,
                mx: float, my: float) -> None:
    """A `paver_ring` marking: a band of brick pavers `band_m` wide inside a circle of `radius_m`, a brick
    square standing on a corner (`diamond_m` from its middle to a corner) at the centre, and straight joints
    from the ring out to the points in `joints_to`. Painted on paving only."""
    H, W = walk.shape
    (cx, cy), r, band = mk["centre"], mk["radius_m"], mk["band_m"]
    reach = max([r] + [math.dist((cx, cy), q) for q in mk.get("joints_to", [])]) + 1.0
    u0, u1 = max(0, int((cx - reach - x0) / mx)), min(W, int((cx + reach - x0) / mx) + 1)
    v0, v1 = max(0, int((y1 - cy - reach) / my)), min(H, int((y1 - cy + reach) / my) + 1)
    if u1 <= u0 or v1 <= v0:
        return
    dx = (x0 + (np.arange(u0, u1) + 0.5) * mx - cx)[None, :]
    dy = (y1 - (np.arange(v0, v1) + 0.5) * my - cy)[:, None]
    d = np.hypot(dx, dy)
    brick = np.abs(d - (r - band / 2)) <= band / 2
    if mk.get("diamond_m"):
        brick |= np.abs(dx) + np.abs(dy) <= mk["diamond_m"]
    joint = np.zeros(d.shape, bool)
    for qx, qy in mk.get("joints_to", []):
        L = math.hypot(qx - cx, qy - cy)
        ux, uy = (qx - cx) / L, (qy - cy) / L
        t = dx * ux + dy * uy
        joint |= (np.abs(-dx * uy + dy * ux) <= 0.06) & (t >= r) & (t <= L)
    on = walk[v0:v1, u0:u1]
    o, sh = out[v0:v1, u0:u1], np.clip(shade[v0:v1, u0:u1], 0.9, 1.05)
    o[joint & on] *= 0.8
    m = brick & on
    o[m] = np.array(BRICK, np.float32)[None, :] * sh[m][:, None]


def paint_all(out_dir: Path, raised: np.ndarray, roofs: list, walks: list, campus: list = (), paved: list = (),
              open_sky: list = (), campus_paths: list = (), patches: list = (), ramps: list = (),
              markings: list = (), houses: list = (), grades: list = (), low_lawns: list = ()) -> dict:
    """Write aerial.jpg (and route.jpg) into out_dir. Returns {name: share of the picture that is walkway}.
    Painting takes about half a minute, so it is skipped when nothing it depends on has changed."""
    import hashlib
    meta = json.loads((SRC / "indiana" / "meta.json").read_text())
    h = hashlib.sha256(Path(__file__).read_bytes() + Path(__file__).with_name("campus_roads.py").read_bytes())
    h.update(np.asarray(raised, dtype=np.float32).tobytes())
    h.update(json.dumps([roofs, walks, campus, paved, open_sky, campus_paths, patches, ramps, markings, houses]
                        + ([grades, low_lawns] if len(grades) or len(low_lawns) else []), sort_keys=True, default=float).encode())
    for key in ("img", "route_img", CAMPUS_15CM):
        if key in meta:
            h.update((SRC / "indiana" / meta[key]["file"]).read_bytes())
    stamp = out_dir / "painted.json"
    if stamp.exists():
        old = json.loads(stamp.read_text())
        if old.get("inputs") == h.hexdigest() and all((out_dir / n).exists() for n in old.get("walkway_share", {})):
            return old["walkway_share"]
    done, strips, corners = {}, {}, {}
    for key, name in (("img", "aerial.jpg"), ("route_img", "route.jpg")):
        if key not in meta:
            continue
        src, up = meta[key], 2
        if key == "img" and CAMPUS_15CM in meta:               # at 0.113 by 0.15 m: read as it is (aerial_ext)
            src, up = meta[CAMPUS_15CM], 1
        im = paint(SRC / "indiana" / src["file"], src["ext"], meta["lat0"], meta["lon0"], raised, roofs, walks,
                   campus, paved, open_sky, campus_paths, patches, ramps, markings, houses, grades, low_lawns, up=up)
        if up == 1:      # the picture is draped on the truth layer's ground, which the look layers cover: kept at
            im.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(out_dir / name, quality=90)   # its old size
        else:
            im.save(out_dir / name, quality=90)
        im.info["evidence"].save(out_dir / (Path(name).stem + "_photo_concrete.png"), optimize=True)
        im.info["surface"].save(out_dir / (Path(name).stem + "_surface.png"), optimize=True)
        a = np.asarray(im).astype(int)
        done[name] = round(float(((a[..., 0] > 150) & (abs(a[..., 0] - a[..., 2]) < 40)).mean()), 3)
        strips[name] = im.info["strips"]
        corners[name] = im.info["corners"]
    stamp.write_text(json.dumps({"inputs": h.hexdigest(), "walkway_share": done, "walkway_stretches": strips,
                                 "rounded_corners": corners}))
    return done


def ramp_outlines(ramps: list, foot: float = 0.5, top: float = 0.0) -> list:
    """campus_ground's ramps (or grades) as outlines: the cut in the raised ground, from `foot` m below the bottom
    edge (the ramp's own road-level apron; 0 for a grade, whose apron is street) to `top` m past the top (a grade's
    top edge runs along its whole length, and the smoothed level edge wanders a few centimetres past it)."""
    out = []
    for rp in ramps:
        if rp.get("outline"):                                      # a flare: its triangle, and the apron at its foot
            A, far, tp = rp["outline"]
            L_ = math.dist(A, tp)
            ux, uy = (tp[0] - A[0]) / L_ * foot, (tp[1] - A[1]) / L_ * foot
            out.append([[A[0] - ux, A[1] - uy], [far[0] - ux, far[1] - uy], list(far), list(tp)])
            continue
        (bx, by), (ux, uy), L, w = rp["bottom"], rp["uphill"], rp["length_m"], rp["width_m"]
        nx, ny = -uy * w / 2, ux * w / 2
        bx, by, tx, ty = bx - foot * ux, by - foot * uy, bx + ux * (L + top), by + uy * (L + top)
        out.append([[bx - nx, by - ny], [tx - nx, ty - ny], [tx + nx, ty + ny], [bx + nx, by + ny]])
    return out


if __name__ == "__main__":
    import argparse

    import yaml
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="/tmp/painted")
    a_ = ap.parse_args()
    import campus_buildings as cb
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    osm = cb.load_osm(extra)
    info = extra.get("building_info", {})
    blds = [dict(b, **info.get(b.get("name"), {})) for b in osm["buildings"]] + extra["buildings"]
    car_ = cg.car_mask_2018(extra["ground"]["car_surface_mask"])
    for sp in extra.get("site_patches", []):
        car_[cg._poly_mask([sp["pts"]])] = sp.get("material", "grass") in cg.ROAD_LEVEL
    widths = {"footway": 2.0, "sidewalk": 1.8, "crossing": 2.5, "pedestrian": 4.0, "traffic_island": 2.0}
    kinds_ = [(p.get("fw") or p.get("hw"), [osm["nodes"][n] for n in p["n"]]) for p in osm["paths"]]
    walks_ = [(widths[k], pts) for k, pts in kinds_ if k in widths]
    import campus_buildings as cb
    det = cb.load(cb.DETAILS)["buildings"]
    paved_ = [o["pts"] for d_ in det.values() for o in (d_.get("open_ground_floor") or []) + (d_.get("canopies") or [])]
    yards_ = [c["pts"] for d_ in det.values() for c in d_.get("courtyards") or []]
    Path(a_.out).mkdir(parents=True, exist_ok=True)
    # (no curb ramps here: those come from the ground model that gen_campus.py builds)
    print(json.dumps(paint_all(Path(a_.out), (~car_).astype(np.float32), [b["pts"] for b in blds] + [b["pts"] for b in osm["buildings"]], walks_,
                               [b["pts"] for b in blds] + osm["parking"], paved_, yards_,
                               [pts for k, pts in kinds_ if k in widths and k != "sidewalk"],
                               [[patch_material(sp), sp["pts"]] for sp in extra.get("site_patches", [])
                                if sp.get("picture") is not False], (), extra.get("markings", []),
                               [b["pts"] for b in extra.get("house_blocks", [])])))
