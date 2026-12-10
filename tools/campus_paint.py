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


def _strips(seen: np.ndarray, walks: list, x0: float, y1: float, mx: float, my: float):
    """One straight-edged strip per stretch of mapped walkway. Returns ([(quad, [quads to clear])], counts).
    quad: the strip's four corners in metres. To clear: where the photo's own ragged run of that walkway lies."""
    H, W = seen.shape
    lat = np.arange(-REACH, REACH + 1e-6, max(mx, my))
    mid = len(lat) // 2
    out, counts = [], {"edges read off the photo": 0, "map width, photo shows nothing": 0, "paved place, photo kept": 0}
    for width, pts in walks:
        for a, b in zip(pts[:-1], pts[1:]):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            if L < 0.3:
                continue
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            nx, ny = -uy, ux
            ts = np.arange(0.25, L, 0.5) if L >= 1.0 else np.array([L / 2])
            px = a[0] + ux * ts[:, None] + nx * lat[None, :]
            py = a[1] + uy * ts[:, None] + ny * lat[None, :]
            u, v = ((px - x0) / mx).astype(int), ((y1 - py) / my).astype(int)
            ok = (u >= 0) & (u < W) & (v >= 0) & (v < H)
            on_picture = bool(ok[:, mid].any())
            rows = np.zeros(u.shape, bool)
            rows[ok] = seen[v[ok], u[ok]]
            runs = []                                          # (t, left, right) of the concrete at the line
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
            left, right, kind = -width / 2, width / 2, "map width, photo shows nothing"
            if len(runs) >= max(3, 0.3 * len(ts)):
                lo, hi = float(np.median([r[1] for r in runs])), float(np.median([r[2] for r in runs]))
                if hi - lo >= PLAZA:
                    kind = "paved place, photo kept"
                elif abs((lo + hi) / 2) <= MAX_OFF and hi - lo >= 0.9:
                    left, right, kind = lo, hi, "edges read off the photo"
            counts[kind] += on_picture
            e = (right - left) / 2                              # square ends, so strips meet at corners

            def quad(t0, t1, l, r):
                return [(a[0] + ux * t0 + nx * l, a[1] + uy * t0 + ny * l), (a[0] + ux * t1 + nx * l, a[1] + uy * t1 + ny * l),
                        (a[0] + ux * t1 + nx * r, a[1] + uy * t1 + ny * r), (a[0] + ux * t0 + nx * r, a[1] + uy * t0 + ny * r)]
            cleared = []
            if kind == "edges read off the photo":             # take out the photo's version of this stretch,
                beyond_l = _adjoining([left - l for t, l, r in runs])     # but not paving that adjoins the walk
                beyond_r = _adjoining([r - right for t, l, r in runs])
                for (t, l, r), bl, br in zip(runs, beyond_l, beyond_r):
                    if bl or br:
                        cleared.append(quad(t - 0.3, t + 0.3, left if bl else min(left, l - 0.3), right if br else max(right, r + 0.3)))
                    elif r - l <= (right - left) + 1.5:
                        cleared.append(quad(t - 0.3, t + 0.3, l - 0.3, r + 0.3))
            out.append((quad(-e, L + e, left, right), cleared))
    return out, counts


SURFACE = {"lawn": 0, "pavement": 80, "car surface": 160, "paving at road level": 240}    # grey values of *_surface.png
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
        Image.BILINEAR)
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
    strips, counts = _strips(seen, walks, x0, y1, mx, my)
    strip_im, clear_im = Image.new("L", (W, H), 0), Image.new("L", (W, H), 0)
    ds, dc = ImageDraw.Draw(strip_im), ImageDraw.Draw(clear_im)
    for quad, cleared in strips:
        ds.polygon(to_px(quad), fill=255)
        for q in cleared:
            dc.polygon(to_px(q), fill=255)
    seen = seen & ~(np.asarray(clear_im) > 127)
    filled = (np.asarray(strip_im) > 127) & ~is_roof

    forced = np.zeros((H, W), np.uint8)                        # 1 grass, 2 concrete: later patches lie on earlier ones
    for material, pts in patches:
        forced[area_mask([pts], step=1)] = {"grass": 1, "concrete": 2, "concrete_at_road_level": 3}.get(material, 0)
    flush = (forced == 3) & is_car                             # paving at road level, like a pad beside a drive
    is_ramp = area_mask(ramps, step=1) if len(ramps) else np.zeros((H, W), bool)
    is_grade = area_mask(grades, step=1) & ~is_ramp if len(grades) else np.zeros((H, W), bool)
    is_car &= ~is_ramp & ~is_grade
    walk = ((seen | filled | is_paved) & (forced != 1)) | (forced == 2)
    # straight edges: the walkways as outlines, smoothed over 0.25 m and simplified to straight runs within
    # 0.2 m, then drawn again. A walkway's edge is a line, not the photo's pixel noise.
    walk = _straighten(walk, 0.25 / mx, 0.2 / mx, 1.5 / (mx * my))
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
    edge = _morph(walk, 1, True) & ~walk & ~is_car             # a thin darker line round every walkway
    out[edge] *= 0.72
    picture = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    # what the photo itself says, for tests/campus_ground_look_check.py: 255 concrete, 128 cannot tell
    # (shadow, under a roof), 0 something else
    picture.info["evidence"] = Image.fromarray(evidence)
    picture.info["strips"] = counts
    picture.info["surface"] = Image.fromarray(surface)
    return picture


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
    for key in ("img", "route_img"):
        if key in meta:
            h.update((SRC / "indiana" / meta[key]["file"]).read_bytes())
    stamp = out_dir / "painted.json"
    if stamp.exists():
        old = json.loads(stamp.read_text())
        if old.get("inputs") == h.hexdigest() and all((out_dir / n).exists() for n in old.get("walkway_share", {})):
            return old["walkway_share"]
    done, strips = {}, {}
    for key, name in (("img", "aerial.jpg"), ("route_img", "route.jpg")):
        if key not in meta:
            continue
        im = paint(SRC / "indiana" / meta[key]["file"], meta[key]["ext"], meta["lat0"], meta["lon0"], raised, roofs, walks,
                   campus, paved, open_sky, campus_paths, patches, ramps, markings, houses, grades, low_lawns)
        im.save(out_dir / name, quality=90)
        im.info["evidence"].save(out_dir / (Path(name).stem + "_photo_concrete.png"), optimize=True)
        im.info["surface"].save(out_dir / (Path(name).stem + "_surface.png"), optimize=True)
        a = np.asarray(im).astype(int)
        done[name] = round(float(((a[..., 0] > 150) & (abs(a[..., 0] - a[..., 2]) < 40)).mean()), 3)
        strips[name] = im.info["strips"]
    stamp.write_text(json.dumps({"inputs": h.hexdigest(), "walkway_share": done, "walkway_stretches": strips}))
    return done


def ramp_outlines(ramps: list, foot: float = 0.5, top: float = 0.0) -> list:
    """campus_ground's ramps (or grades) as outlines: the cut in the raised ground, from `foot` m below the bottom
    edge (the ramp's own road-level apron; 0 for a grade, whose apron is street) to `top` m past the top (a grade's
    top edge runs along its whole length, and the smoothed level edge wanders a few centimetres past it)."""
    out = []
    for rp in ramps:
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
    car_ = np.array(Image.open(SRC / "indiana" / extra["ground"]["car_surface_mask"]).convert("1"), dtype=bool).copy()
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
                               [[sp.get("material", "grass"), sp["pts"]] for sp in extra.get("site_patches", [])
                                if sp.get("picture") is not False], (), extra.get("markings", []),
                               [b["pts"] for b in extra.get("house_blocks", [])])))
