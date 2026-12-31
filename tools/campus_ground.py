"""Ground levels of the campus world: car surfaces at the bottom, lawns and walkways one curb higher,
curb ramps where a walkway meets a car surface, and the real trees. Used by tools/gen_campus.py.

Where the numbers come from (details and sources in worlds_src/pnw_hammond_extra.yaml, `ground:`):
  * which cells are car surface: worlds_src/indiana/car_surface_2018.png, made by tools/campus_lidar.py from
    public lidar and checked against the 2023 aerial photo;
  * curb height 0.15 m: the 6 inch design curb, and what the lidar measures on this campus where there is a curb;
  * walkways level with the lawn: measured (lidar median difference 1 cm);
  * ramp slope 1:12 and the 0.61 m warning strip: the accessibility rules for curb ramps;
  * trees: worlds_src/pnw_hammond_trees.json (lidar canopy heights).

Why two flat levels and not the real relief: DART height maps were wrong in our tests (docs/campus-sources.md).
The raised level, its curb faces, the ramps and the nearby tree trunks are one collision mesh on top of the
ground plane (road level). The real ground also falls about 1 m along the route; that is not modelled.
Simulation only.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "worlds_src"
# The ground's grid: x -280 to 400, y -520 to 470 (18 Dec: 70 m further east and 30 m further north than the 2018 car
# mask, to take in Schneider Avenue, Griffin Hall's east end and 169th Street; the 15 cm photo was extended with it)
X0, Y1, RES, W, H = -280.0, 470.0, 0.5, 1360, 1980
MASK_X0, MASK_Y1 = -280.0, 440.0                         # where car_surface_2018.png (1220 x 1920 cells) lies in it
SAMPLE = 0.25                                           # m between samples along a walkway


def _cell(x, y):
    return int((x - X0) / RES), int((Y1 - y) / RES)


def car_mask_2018(name="car_surface_2018.png"):
    """The 2018 lidar's car surfaces (worlds_src/indiana/, tools/campus_lidar.py) on the ground's grid. Beyond the
    survey's grid (x over 330, y over 440) nothing is car surface: outlines and site patches say what is."""
    m = np.array(Image.open(SRC / "indiana" / name).convert("1"), dtype=bool)
    out = np.zeros((H, W), bool)
    c0, r0 = int(round((MASK_X0 - X0) / RES)), int(round((Y1 - MASK_Y1) / RES))
    out[r0:r0 + m.shape[0], c0:c0 + m.shape[1]] = m[:H - r0, :W - c0]
    return out


def _poly_mask(polys):
    im = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        d.polygon([((x - X0) / RES, (Y1 - y) / RES) for x, y in p], fill=1)
    return np.array(im, dtype=bool)


# site-patch materials that are car surface; the rest is raised. "street": a street the lidar mask missed, drawn
# like every other street whatever it is made of (Ontario Avenue is concrete, like 171st, 172nd and Woodmar)
ROAD_LEVEL = ("asphalt", "concrete_at_road_level", "street")
SS = 4                                                   # sub-cells per cell side when shapes are drawn
SMOOTH = 0.5                                             # m: the grid's steps are smoothed over this before meshing


def _coverage(polys, holes=()):
    """Share of every cell covered by the polygons (0 to 1): the same shapes as _poly_mask, without the staircase."""
    im = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(im)
    for fill, group in ((255, polys), (0, holes)):
        for p in group:
            if len(p) >= 3:
                d.polygon([((x - X0) / RES * SS, (Y1 - y) / RES * SS) for x, y in p], fill=fill)
    return np.asarray(im.reduce(SS), dtype=np.float32) / 255


def _strips(P, picked, half):
    """The stretches of a walkway line whose samples are picked, as strips `half` m wide on either side: straight
    edges where a row of discs left scallops in the kerb. Half a metre longer at each end, so no sliver is left."""
    import shapely
    out = []
    for i0, i1 in _runs(picked):
        q = np.array(P[max(0, i0 - 1):i1 + 1], float)
        if len(q) < 2:
            continue
        for end, nxt in ((0, 1), (-1, -2)):
            d = q[end] - q[nxt]
            q[end] = q[end] + d / max(float(np.hypot(*d)), 1e-9) * 0.5
        g = shapely.LineString(q).simplify(0.02).buffer(half, cap_style="flat", join_style="mitre")
        out += [list(p.exterior.coords) for p in shapely.get_parts(g) if p.geom_type == "Polygon"]
    return out


def _inside(q, poly):
    """Is point q inside the polygon (even-odd rule)?"""
    x, y, hit = q[0], q[1], False
    for (xa, ya), (xb, yb) in zip(poly, list(poly[1:]) + [poly[0]]):
        if (ya > y) != (yb > y) and x < xa + (y - ya) / (yb - ya) * (xb - xa):
            hit = not hit
    return hit


def _ring_area(ring):
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, list(ring[1:]) + [ring[0]]))


def rectangles(mask):
    """Cover the True cells with rectangles (c0, r0, c1, r1), merging equal runs of consecutive rows."""
    out, open_ = [], {}
    h = mask.shape[0]
    for r in range(h + 1):
        runs = set()
        if r < h:
            d = np.diff(np.r_[0, mask[r].astype(np.int8), 0])
            runs = set(zip(np.nonzero(d == 1)[0].tolist(), np.nonzero(d == -1)[0].tolist()))
        for k in list(open_):
            if k not in runs:
                out.append((k[0], open_.pop(k), k[1], r))
        for k in runs:
            open_.setdefault(k, r)
    return out


class Ground:
    """car: which 0.5 m cells are at road level; z: surface height per cell; raised: how much of each cell is
    raised ground, 0 to 1, smoothed - the meshes are cut where it crosses one half, so their edges are straight
    lines and curves, not the grid's staircase."""

    def __init__(self, car, curb, ramps, z, raised=None, grades=(), low_lawns=(), flares=()):
        self.car, self.curb, self.ramps, self.z = car, curb, ramps, z
        self.flares = list(flares)          # the sloping sides of the ramps that ask for them (`ground.curb_ramps`)
        self.grades = list(grades)          # street edges with no curb (`ground.kerbs`): lawn graded down to the street
        self.low_lawns = list(low_lawns)    # lawn as low as the car surface (`ground.lawn_at_road_level`): outlines
        self.raised = (~car).astype(np.float32) if raised is None else raised
        self._cut = None

    @property
    def slopes(self):
        """Every sloping surface: the curb ramps, their flared sides, then the grades. Built the same way, but only
        ramps carry a warning strip, and grades are lawn, not pavement."""
        return self.ramps + self.flares + self.grades

    def is_car(self, x, y):
        c, r = _cell(x, y)
        return bool(self.car[r, c]) if 0 <= c < W and 0 <= r < H else False

    def on_grade(self, x, y, margin=0.0):
        """Is the point on one of the grades (their sloping part, from the street's edge up)?"""
        return any(_in_slope(rp, x, y, 0.0, rp["length_m"], margin) for rp in self.grades)

    def on_low_lawn(self, x, y):
        """Is the point on lawn that lies at road level (`ground.lawn_at_road_level`)?"""
        return any(_inside((x, y), p) for p in self.low_lawns)

    def height(self, x, y):
        """Surface height (m) at a point: 0 on car surfaces, the curb height elsewhere, in between on ramps."""
        c, r = _cell(x, y)
        return float(self.z[r, c]) if 0 <= c < W and 0 <= r < H else 0.0


def _sample(pts):
    """Points every SAMPLE metres along a polyline, with the unit tangent at each."""
    P, T = [], []
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b)
        if L < 1e-6:
            continue
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        for t in np.arange(0, L, SAMPLE):
            P.append((a[0] + ux * t, a[1] + uy * t))
            T.append((ux, uy))
    if P:
        P.append(tuple(pts[-1]))
        T.append(T[-1])
    return P, T


def _key(q):
    return round(q[0], 2), round(q[1], 2)


def _loose_ends(lines):
    """Ends of walkway lines that no other line (and no other point of the same line) touches."""
    seen = {}
    for pts in lines:
        for q in pts:
            seen[_key(q)] = seen.get(_key(q), 0) + 1
    return {_key(q) for pts in lines for q in (pts[0], pts[-1]) if seen[_key(q)] == 1}


def _runs(flags):
    out, start = [], None
    for i, f in enumerate(list(flags) + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append((start, i))
            start = None
    return out


def _in_slope(rp, x, y, a0, a1, margin=0.0):
    """Is (x, y) on a ramp or grade between a0 and a1 m uphill from its foot, within its cut width (+ margin)?"""
    (bx, by), (ux, uy) = rp["bottom"], rp["uphill"]
    dx, dy = x - bx, y - by
    along, across = dx * ux + dy * uy, -dx * uy + dy * ux
    return a0 - margin <= along <= a1 + margin and abs(across) <= rp["width_m"] / 2 + margin


def slope_quads(rp, over=0.0):
    """A sloping surface and the level landing above it, as outlines ((x, y), ...) in the same order as before 25 Dec:
    foot, top, top, foot. A flare is a triangle: its `outline` is foot corner, far kerb point, top corner; a ramp askew to its
    walk has all four corners there."""
    (bx, by), (ux, uy), L = rp["bottom"], rp["uphill"], rp["length_m"]
    if rp.get("outline"):
        p = [tuple(q) for q in rp["outline"]]
        far, top = p[1], p[2]
        ex, ey = ux, uy
        if len(p) == 3:                                         # a flare that rises more towards the street than its kerb runs: its landing keeps to the kerb
            kx, ky = far[0] - p[0][0], far[1] - p[0][1]
            if (kx * uy - ky * ux) * (kx * (top[1] - p[0][1]) - ky * (top[0] - p[0][0])) < 0:
                ex, ey = kx / math.hypot(kx, ky), ky / math.hypot(kx, ky)
        return p, [far, (far[0] + ex * LANDING / 2, far[1] + ey * LANDING / 2), (top[0] + ux * LANDING / 2, top[1] + uy * LANDING / 2), top]
    wr = rp["surface_width_m"]
    nx, ny = -uy * wr / 2, ux * wr / 2
    tx, ty = bx + ux * L, by + uy * L
    lx, ly = tx + ux * LANDING, ty + uy * LANDING
    return ([(bx - nx, by - ny), (tx - nx, ty - ny), (tx + nx, ty + ny), (bx + nx, by + ny)],
            [(tx - nx, ty - ny), (lx - nx, ly - ny), (lx + nx, ly + ny), (tx + nx, ty + ny)])


def slope_height(rp, x, y, curb):
    (bx, by), (ux, uy) = rp["bottom"], rp["uphill"]
    return min(1.0, max(0.0, ((x - bx) * ux + (y - by) * uy) / rp["length_m"])) * curb


def _kerb_near(f, mid, t, name):
    """(metres to the model's kerb nearest the point along the way the ground rises, that way), square to the kerb's direction t."""
    best = None
    for n in (np.array([-t[1], t[0]]), np.array([t[1], -t[0]])):
        v = [_field_at(f, *(mid + n * s)) for s in np.arange(-2.5, 2.51, 0.05)]
        for i in range(len(v) - 1):
            if v[i] < 0.5 <= v[i + 1]:
                s = -2.5 + 0.05 * (i + (0.5 - v[i]) / (v[i + 1] - v[i]))
                deep = np.mean([_field_at(f, *(mid + n * (s + d))) > 0.5 for d in (0.5, 1.0, 1.5)])
                if best is None or (deep, -abs(s)) > (best[0], -abs(best[1])):
                    best = (deep, s, n)
    if best is None:
        raise SystemExit(f"ground.curb_ramps {name!r}: no kerb within 2.5 m of the middle of from -> to")
    return best[1:]


def _flare_ends(e):
    """The ends of a `ground.curb_ramps` entry whose side slopes: `flares: true` is both."""
    fl = e.get("flares") or []
    if fl is not True and (set(fl) - {"from", "to"} or fl and not e.get("along")):
        raise SystemExit(f"ground.curb_ramps {e['name']!r}: `flares` is true, or for a ramp with `along` a list of `from` and `to`")
    return [k for k in ("from", "to") if fl is True or k in fl]


def _flares(e, ends, f, B, t, n, L):
    """The sloping sides of one ramp of `photo_ramps`, whose foot has its middle at B and runs along t, uphill n."""
    w = math.dist(e["from"], e["to"])
    ups = np.broadcast_to(np.asarray(e["along"], float), (2, 2)) if e.get("along") else (n, n)     # uphill along the ramp's side, at each end
    out = []
    for way, end, up in zip((-t, t), ("from", "to"), ups):
        if end not in ends:
            continue
        A = B + way * w / 2                                     # foot corner of the ramp
        far, top = A + way * FLARE * L, A + up / (up @ n) * L
        if e["flares"] is not True:                             # beside this end the model's kerb may bend away from the ramp's foot: on to it
            off, to_kerb = _kerb_near(f, far, t, e["name"])
            far = far + to_kerb * off
        u = np.linalg.solve(np.array([far - A, top - A]), np.ones(2))   # the plane is 0 at A and one kerb up at far and top
        k = float(np.hypot(*u))
        out.append({"bottom": [round(float(A[0]), 3), round(float(A[1]), 3)], "uphill": [round(float(c), 5) for c in u / k],
                    "length_m": round(1 / k, 4), "width_m": 0.0, "surface_width_m": 0.0, "kind": "flare", "whole": e["flares"] is True,
                    "outline": [[round(float(c), 3) for c in q] for q in (A, far, top)], "name": e["name"]})
    return out


def photo_ramps(entries, f, L):
    """`ground.curb_ramps`: ramps where the photo shows one (its red warning strip or its paler apron). `from` and `to`:
    the ends of the ramp along the kerb. The ramp's foot is put on the model's own kerb, square to from -> to, and the
    ramp rises towards the raised side; `strip_width_m`: a warning strip narrower than the ramp; `flares`: its two sides slope as well (1:10 along the kerb) where a sidewalk
    runs over it, or `[from]`, `[to]` for one of them, where the ramp has `along`; `foot: photo`: the foot stays where it was read, and what the model has in front of it (a finger of walk
    the lines gave, `clear`) goes down to road level; `along: [x, y]`: the walk's direction where the kerb runs askew across
    it (`_askew`; two directions, one per end, where two ramps meet at a corner), with `past`: how far the slope runs on beyond each end, under the raised ground beside it. Returns (ramps, flares, clear)."""
    ramps, flares, clear = [], [], []
    for e in entries:
        if e.get("drop"):
            continue
        a, b = np.asarray(e["from"], float), np.asarray(e["to"], float)
        w = float(np.hypot(*(b - a)))
        t = (b - a) / w
        mid = (a + b) / 2
        s, n = _kerb_near(f, mid, t, e["name"])
        B = mid + n * s
        if e.get("foot") == "photo":
            if s < 0:
                h = t * (w / 2 + 0.8)
                clear.append([tuple(q) for q in (mid - h, mid + h, mid + h + n * (s - 1), mid - h + n * (s - 1))])
            B = mid
        fl = _flare_ends(e)
        ramps.append({"bottom": [round(float(B[0]), 2), round(float(B[1]), 2)], "uphill": [round(float(n[0]), 4), round(float(n[1]), 4)],
                      "length_m": round(L, 2), "width_m": round(w, 2), "surface_width_m": round(w if fl else w + 0.8, 2),
                      "kind": "photo", "name": e["name"], "strip": bool(e.get("strip", True))})
        if e.get("strip_width_m"):
            ramps[-1]["strip_width_m"] = float(e["strip_width_m"])
        if e.get("along"):
            ramps[-1].update(_askew(B, t * w / 2, n, np.asarray(e["along"], float), L, e.get("past", (0.4, 0.4))))
            if e.get("strip", True):                                # the warning strip lies along the askew foot
                foot, top, top_b, foot_b = [np.array(q) for q in ramps[-1]["cut"]]
                foot, foot_b = foot + 0.5 * n, foot_b + 0.5 * n      # (the cut's apron reaches 0.5 m into the road)
                ramps[-1]["strip_outline"] = _square_strip((foot, top, top_b, foot_b), t, n, L)
        flares += _flares(e, fl, f, B, t, n, L)
    return ramps, flares, clear


def _square_strip(cut, t, n, L, depth=(0.05, 0.66)):
    """The warning strip of an askew ramp: a rectangle along the foot (t), as long as fits between the ramp's sides from
    depth[0] to depth[1] m uphill (n). Cut along the sides it ended in a long point (Unity, 30 Dec 2026)."""
    foot, top, top_b, foot_b = cut
    a = max((foot + (top - foot) * d / L) @ t for d in depth)
    b = min((foot_b + (top_b - foot_b) * d / L) @ t for d in depth)
    if a >= b:
        raise SystemExit("ground.curb_ramps: an askew ramp too narrow for a square warning strip (`strip: false`, or read it again)")
    return [[round(float(c), 3) for c in t * s + n * (foot @ n + d)] for s, d in ((a, depth[0]), (a, depth[1]), (b, depth[1]), (b, depth[0]))]


def _askew(B, half, n, along, L, past):
    """A ramp whose foot runs askew across its walk: it rises square to the kerb as any other, but its sides follow the walk.
    With square sides the walk ran off the ramp's side, over a 44 mm ledge the cart stopped at (Unity, 27 Dec 2026).
    `outline`: the sloping surface, `past` (m, at `from` and at `to`; 0.4) wider than the `cut` in the raised ground, whose apron lies on the road."""
    up, up_b = [w / (w @ n) * L for w in np.broadcast_to(along, (2, 2))]      # one ramp's length uphill, going along the walk, at each end
    unit = half / np.hypot(*half)

    def ring(a, b, foot):
        return [[round(float(c), 3) for c in q] for q in (B - half - a - foot, B - half - a + up, B + half + b + up_b, B + half + b - foot)]
    return {"outline": ring(unit * past[0], unit * past[1], 0 * n), "cut": ring(0 * n, 0 * n, 0.5 * n), "strip": False}


TOP_CLEAR_M = 0.3      # m: the raised ground is cut this far past a ramp's top, under its landing. Cut at the top itself, its smoothed
#                        corners stood up to 45 mm out of the slope there (tests/campus_graph_check.py `ledge`, 27 Dec 2026)
LANDING = 0.8          # m: the level strip built past a ramp's top, hidden under the raised ground
UNDER_KERB_M = 0.4     # m: a flare asked for at one end runs on this far under the kerb. Cut at its tip, the kerb's smoothed corner drew back
#                        from the tip and left a notch there (bus lane ramp, 31 Dec 2026)
FLARE = 10 / 12        # a flare's run along the kerb, as a share of the ramp's own: 1:10 (ADA 406.3, at most 1:10)


def _field(cov):
    """Share of each cell that is raised ground, smoothed over SMOOTH: the meshes are cut where it crosses 0.5."""
    return np.asarray(Image.fromarray(np.round((1 - cov) * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(SMOOTH / RES)), dtype=np.float32) / 255


def _field_at(f, x, y):
    """The field between cell centres (bilinear), as the meshes and the Unity checks read it."""
    fx, fy = (x - X0) / RES - 0.5, (Y1 - y) / RES - 0.5
    c0, r0 = int(math.floor(fx)), int(math.floor(fy))
    if not (0 <= c0 < W - 1 and 0 <= r0 < H - 1):
        return 0.0
    ax, ay = fx - c0, fy - r0
    return float(f[r0, c0] * (1 - ax) * (1 - ay) + f[r0, c0 + 1] * ax * (1 - ay) + f[r0 + 1, c0] * (1 - ax) * ay
                 + f[r0 + 1, c0 + 1] * ax * ay)


# m: how straight the street's edge must be under a `kerbs` entry. The grade's foot is one straight line and its
# road-level apron reaches 0.5 m back from it, so with the edge never more than 0.45 m off the line no raised
# sliver is left between the street and the grade (and where the edge lies behind the line, the grade's first
# 0.45 m on the street rises under 2 cm). The 2018 mask's edges are a 0.5 m staircase wherever a street is not
# square to the grid, so a straight street reads up to 0.25 m either side of its line.
GRADE_FIT_RMS, GRADE_FIT_MAX = 0.25, 0.45


def grades_from(kerbs, cov):
    """`ground.kerbs` in pnw_hammond_extra.yaml: street edges that have no curb (`kind: flush`). The model's
    ground has two flat levels, so a flush edge is drawn as a grade: the raised ground is cut away along the
    street's edge and replaced by one sloping plane from the street (0 m) up to the raised level over `grade_m`,
    built like a curb ramp as long as the edge (no warning strip, lawn on top, return curbs at its two ends).
    The line `from` -> `to` only says which edge and how far: the grade's foot is put on the street's edge as the
    level field has it (where it crosses one half), fitted as one straight line; the build stops if that edge is
    not straight there. Only `flush` is drawn: no street edge here has measured as a low curb."""
    if not kerbs:
        return []
    f = _field(cov)
    out = []
    for k in kerbs:
        if k.get("kind", "flush") != "flush":
            raise SystemExit(f"ground.kerbs {k['name']!r}: kind {k.get('kind')!r}; only 'flush' is drawn")
        a, b = np.asarray(k["from"], float), np.asarray(k["to"], float)
        L = float(np.hypot(*(b - a)))
        u = (b - a) / L
        n = np.array([-u[1], u[0]]) * (1 if k["raised"] == "left" else -1)       # towards the raised side
        ts, offs = [], []
        steps = np.arange(-4.0, 4.0001, 0.05)
        for t in np.arange(0.0, L + 1e-6, 0.5):
            p = a + u * t
            v = [_field_at(f, *(p + n * s_)) for s_ in steps]
            hits = [i for i in range(len(steps) - 1) if v[i] < 0.5 <= v[i + 1]]
            if not hits:
                continue
            i = min(hits, key=lambda j: abs(steps[j]))
            ts.append(t)
            offs.append(steps[i] + (0.5 - v[i]) / (v[i + 1] - v[i]) * 0.05)
        if len(ts) < 0.8 * (L / 0.5 + 1):
            raise SystemExit(f"ground.kerbs {k['name']!r}: no street edge within 4 m of the line for "
                             f"{100 - 100 * len(ts) / (L / 0.5 + 1):.0f} % of it")
        c1, c0 = np.polyfit(ts, offs, 1)
        res_ = np.asarray(offs) - (c0 + c1 * np.asarray(ts))
        rms, worst = float(np.sqrt(np.mean(res_ ** 2))), float(np.abs(res_).max())
        if rms > GRADE_FIT_RMS or worst > GRADE_FIT_MAX:
            raise SystemExit(f"ground.kerbs {k['name']!r}: the street's edge is not straight there "
                             f"({rms:.2f} m rms, {worst:.2f} m at worst from one line); split the entry")
        p0, p1 = a + n * c0, b + n * (c0 + c1 * L)
        d = p1 - p0
        wid = float(np.hypot(*d))
        up = np.array([-d[1], d[0]]) / wid
        if up @ n < 0:
            up = -up
        mid = (p0 + p1) / 2
        out.append({"bottom": [round(float(mid[0]), 2), round(float(mid[1]), 2)],
                    "uphill": [round(float(up[0]), 4), round(float(up[1]), 4)],
                    "length_m": round(float(k["grade_m"]), 2), "width_m": round(wid, 2),
                    # 0.4 m longer at each end than the cut, as a ramp is wider than its cut: hidden under the
                    # raised ground there, and no slot is left between the grade and the cells beside it
                    "surface_width_m": round(wid + 0.8, 2), "kind": "flush_edge", "name": k["name"],
                    "edge_fit_rms_m": round(rms, 3), "edge_fit_max_m": round(worst, 3)})
    return out


def car_shape(extra):
    """The car surfaces as evidence has them, before their edges are cleaned (a shapely shape): the 2018 mask, on top
    of it the outlines traced from the 15 cm photo (tools/campus_roads.py) - the whole campus first (since 16 Dec), then the
    route strip, which was traced at 10 cm and checked edge by edge - and the site patches in their order."""
    import contourpy
    import shapely
    from shapely.geometry import Polygon
    spec = extra["ground"]
    z = np.pad(car_mask_2018(spec["car_surface_mask"]).astype(np.float32), 1)
    pts, offs = contourpy.contour_generator(z=z, fill_type="OuterOffset").filled(0.5, 2.0)
    shape = shapely.union_all([Polygon(r[0], r[1:]).buffer(0) for r in (
        [np.column_stack([X0 + (p[a:b, 0] - .5) * RES, Y1 - (p[a:b, 1] - .5) * RES]) for a, b in zip(o[:-1], o[1:])]
        for p, o in zip(pts, offs))])
    for key in ("car_outline_campus", "car_outline"):
        if not spec.get(key):
            continue
        doc = json.loads((SRC / "indiana" / spec[key]).read_text())
        e = doc["extent"]
        traced = Polygon()
        for p in sorted(doc["polygons"], key=lambda p: -abs(_ring_area(p["outer"]))):    # islands after what holds them
            holes = shapely.union_all([Polygon(h).buffer(0) for h in p["holes"]]) if p["holes"] else Polygon()
            traced = traced.difference(holes).union(Polygon(p["outer"]).buffer(0).difference(holes))
        frame = shapely.box(e["x0"], e["y0"], e["x1"], e["y1"])
        shape = shape.difference(frame).union(traced.intersection(frame))
    return patched(shape, extra.get("site_patches", []))       # the campus as it is now, where the survey is older


def patched(shape, patches):
    """The car surfaces with site patches laid over them in their order."""
    from shapely.geometry import Polygon
    for sp in patches:
        p = Polygon(sp["pts"]).buffer(0)
        shape = shape.union(p) if sp.get("material", "grass") in ROAD_LEVEL else shape.difference(p)
    return shape


def _shape_coverage(shape):
    """Share of every cell covered by a shapely shape: from the largest part down, so that a car park inside a block
    is drawn after the hole the block makes in the streets round it."""
    import shapely
    im = Image.new("L", (W * SS, H * SS), 0)
    d = ImageDraw.Draw(im)
    parts = [p for p in shapely.get_parts(shape) if p.geom_type == "Polygon"]
    for p in sorted(parts, key=lambda p: -shapely.Polygon(p.exterior).area):
        for ring, fill in [(p.exterior, 255)] + [(h, 0) for h in p.interiors]:
            d.polygon([((x - X0) / RES * SS, (Y1 - y) / RES * SS) for x, y in ring.coords], fill=fill)
    return np.asarray(im.reduce(SS), dtype=np.float32) / 255


def build(extra, walk_lines, buildings):
    """walk_lines: [(kind, width_m, [[x, y], ...])] for every walkway. Returns a Ground."""
    spec = extra["ground"]
    curb, slope = spec["curb_height_m"], spec["ramp_slope"]
    L = curb / slope                                           # ramp length on the ground
    # every car surface as shapes: the outlines traced from the 15 cm photo and the site patches, then drawn as streets
    # are: centre lines with one width a block, straight or evenly curved kerbs, round corners (tools/campus_streets.py)
    import campus_streets
    # patches marked `exact` were drawn on the photo kerb by kerb, curves and all: laid over the cleaned edges as they are
    cov = _shape_coverage(patched(campus_streets.clean(
        car_shape(extra), [hb["pts"] for hb in extra.get("house_blocks", [])],
        [r["pts"] for r in json.loads((SRC / "pnw_hammond_osm.json").read_text())["roads"] if r["name"] not in campus_streets.STREETS],
        [sp["pts"] for sp in extra.get("site_patches", [])]), [sp for sp in extra.get("site_patches", []) if sp.get("exact")]))
    # lawn as low as the car surface beside it (`ground.lawn_at_road_level`): at road level, so the step is at
    # the walk's own edge; tools/campus_paint.py and tools/unity_look/ground.py draw it as lawn
    low_lawns = [lp["pts"] for lp in spec.get("lawn_at_road_level") or []]
    if low_lawns:
        m = _coverage(low_lawns)
        cov = cov * (1 - m) + m
    # a building's low wings stand on the ground like the rest of it, so that no rounded corner cuts across one
    det = yaml.safe_load((SRC / "pnw_hammond_building_details.yaml").read_text())["buildings"]
    wings = [p["pts"] for b in buildings for p in (det.get(b["name"]) or {}).get("low_parts") or []]
    cov *= 1 - _coverage([b["pts"] for b in buildings] + wings)
    car = cov > 0.5

    def is_car(q):
        c, r = _cell(*q)
        return bool(car[r, c]) if 0 <= c < W and 0 <= r < H else False

    # car surfaces people are meant to walk on (a marked walking lane down the side of a drive): a walkway line
    # along one of these is not a sidewalk the lidar merged with the road, so step 1 must not raise it
    lanes = [sp["pts"] for sp in extra.get("site_patches", []) if sp.get("walked_on")]

    def walked_on(q):
        return any(_inside(q, p) for p in lanes)

    # 1. where does each walkway really cross a car surface, and where does it only graze its edge?
    #    A stretch of walkway on a car surface with car surface on BOTH sides is a crossing (or a concrete walk
    #    laid flush in a drive, like the one south of SULB): it stays at road level. With lawn on one side it is a
    #    sidewalk along the curb line that the 1 m lidar cells could not separate from the road: it is raised.
    #    A line that simply stops on a car surface (nothing joins it there, car surface on both sides of its end) is
    #    somebody walking out onto the asphalt, not a sidewalk: that stretch stays at road level. Raising it put
    #    fingers of walk 2 to 3 m into drives and street lanes the 2023 photo shows as flat asphalt (23 Dec 2026).
    win = int(1.0 / SAMPLE)
    loose = _loose_ends([pts for _, _, pts in walk_lines])
    for it in range(3):
        carve, sink = [], []
        for k, w, pts in walk_lines:
            P, T = _sample(pts)
            if len(P) < 3:
                continue
            centre = [is_car(p) for p in P]
            keep = list(centre)                                # samples that stay at road level
            if it == 0 and k != "crossing":
                off = w / 2 + 0.8
                both = [is_car((p[0] - t[1] * off, p[1] + t[0] * off)) and is_car((p[0] + t[1] * off, p[1] - t[0] * off))
                        for p, t in zip(P, T)]
                # majority over +/- 1 m, so one odd cell does not split a crossing; only samples on the car surface
                # vote: at the end of a crossing the samples already on the raised walk have lawn on both sides,
                # and counting them raised the crossing's last metre, so the curb was carved out into the road
                # by the walk's half width (2.3 m at Founders Plaza on Woodmar Avenue, 10 Dec 2026)
                keep = []
                for i in range(len(P)):
                    lo_, hi_ = max(0, i - win), i + win + 1
                    votes = [b for b, c in zip(both[lo_:hi_], centre[lo_:hi_]) if c]
                    keep.append(centre[i] and 2 * sum(votes) >= len(votes))
            for i0, i1 in _runs(keep):                         # too short to be a crossing: raised as well
                if (i1 - i0) * SAMPLE < (1.0 if k == "crossing" else 2.0):
                    keep[i0:i1] = [False] * (i1 - i0)
            for end, step in ((0, 1), (len(P) - 1, -1)):       # a loose end on open car surface: not a sidewalk
                i, off = end, w / 2 + 0.8
                while _key(pts[end and -1]) in loose and 0 <= i < len(P) and centre[i] and all(
                        is_car((P[i][0] - s * T[i][1] * off, P[i][1] + s * T[i][0] * off)) for s in (1, -1)):
                    keep[i] = True
                    i += step
            carve += _strips(P, [centre[i] and not keep[i] and not walked_on(P[i]) for i in range(len(P))], w / 2 + 0.3)
            runs = _runs(keep)
            for (a0, a1), (b0, b1) in zip(runs[:-1], runs[1:]):    # a short island between two crossings: cut through
                if (b0 - a1) * SAMPLE < 2 * L + 1.0:
                    sink += _strips(P, [a1 <= i < b0 for i in range(len(P))], w / 2 + 0.3)
        before = car
        if carve:
            cov = cov * (1 - _coverage(carve))
        if sink:
            cov = np.maximum(cov, _coverage(sink))
        car = cov > 0.5
        if (before == car).all():
            break
    # 1b. street edges with no curb: a grade from the street up to the raised level (`ground.kerbs`)
    grades = grades_from(spec.get("kerbs") or [], cov)

    # 2. a ramp at every place a walkway centreline changes level
    ramps = []
    for k, w, pts in walk_lines:
        P, T = _sample(pts)
        flags = [is_car(p) for p in P]
        for i in range(len(P) - 1):
            if flags[i] == flags[i + 1]:
                continue
            hi, lo = (i, i + 1) if flags[i + 1] else (i + 1, i)          # hi = raised side
            a, b = P[hi], P[lo]
            for _ in range(6):                                          # the curb line, to about 5 mm
                m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                a, b = (a, m) if is_car(m) else (m, b)
            B = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            step = -1 if hi < lo else 1
            j = max(0, min(len(P) - 1, hi + step * int(L / SAMPLE)))    # the walkway L metres back from the curb
            ux, uy = P[j][0] - B[0], P[j][1] - B[1]
            n = math.hypot(ux, uy)
            if n < 0.3:
                ux, uy = -T[hi][0] * (-step), -T[hi][1] * (-step)
                n = 1.0
            ux, uy = ux / n, uy / n
            if any(math.dist(B, r["bottom"]) < 1.2 for r in ramps):
                continue
            if any(_in_slope(gr, B[0], B[1], -0.5, gr["length_m"], 0.3) for gr in grades):
                continue                                                # a flush edge: walked over as it is
            ramps.append({"bottom": [round(B[0], 2), round(B[1], 2)], "uphill": [round(ux, 4), round(uy, 4)],
                          "length_m": round(L, 2), "width_m": round(max(1.5, w) + 0.6, 2),
                          # the sloping surface is built wider than the cut in the raised ground, so that no
                          # wheel-sized slot is left between the ramp and the 0.5 m cells beside it
                          "surface_width_m": round(max(1.5, w) + 1.4, 2), "kind": k})
    # Their feet go on the kerb the meshes get: the smoothed edge. At a corner it lies up to 1.6 m behind the 0.5 m grid's,
    # and the ramp's foot stood out in the street by that much (25 Dec 2026).
    edge = _field(cov)
    for r in ramps:
        (bx, by), (ux, uy) = r["bottom"], r["uphill"]
        S = np.arange(-2.0, 2.01, 0.05)
        v = [_field_at(edge, bx + s * ux, by + s * uy) for s in S]
        at = [S[i] + 0.05 * (0.5 - v[i]) / (v[i + 1] - v[i]) for i in range(len(S) - 1) if v[i] < 0.5 <= v[i + 1]]
        if at:
            s = min(at, key=abs)
            r["bottom"] = [round(float(bx + s * ux), 2), round(float(by + s * uy), 2)]
    # ... and where the photo shows one (`ground.curb_ramps`), in place of those the lines gave there
    entries = spec.get("curb_ramps") or []
    for e in entries:
        m = [(p + q) / 2 for p, q in zip(e["from"], e["to"])]
        reach = math.dist(e["from"], e["to"]) / 2 + (e.get("replaces_m", 2.0))
        ramps = [r for r in ramps if math.dist(r["bottom"], m) > reach]
    # A warning strip belongs where a walk meets a street (PROWAG R205). At car parks and drives the photo shows them only
    # where `curb_ramps` says so (the council of round 6, 25 Dec 2026).
    import shapely
    import campus_streets
    street = campus_streets.streets()[0]
    for r in ramps:
        r["strip"] = bool(street.distance(shapely.Point(r["bottom"])) < 2.5)
    more, flares, slots = photo_ramps(entries, edge, L)
    ramps += more

    # 3. cut the ramps out of the raised ground and record the surface height everywhere
    sloped = [(rp, L) for rp in ramps] + [(gr, gr["length_m"]) for gr in grades]
    for rp, Ls in sloped:
        if rp.get("cut"):
            slots.append([tuple(q) for q in rp["cut"]])
            continue
        (bx, by), (ux, uy), wr = rp["bottom"], rp["uphill"], rp["width_m"]
        nx, ny = -uy * wr / 2, ux * wr / 2
        top = Ls + (0.0 if rp.get("kind") == "flush_edge" else TOP_CLEAR_M)
        ax, ay, tx, ty = bx - 0.5 * ux, by - 0.5 * uy, bx + top * ux, by + top * uy
        slots.append([(ax - nx, ay - ny), (tx - nx, ty - ny), (tx + nx, ty + ny), (ax + nx, ay + ny)])
    for fl in flares:                                           # the kerb goes on along a flare's edge at the street
        (A, far, top), (ux, uy) = fl["outline"], next(r for r in ramps if r.get("name") == fl["name"])["uphill"]
        end = far if fl["whole"] else np.add(far, np.subtract(A, far) * (UNDER_KERB_M / math.dist(A, far)))
        slots.append([(A[0] - .5 * ux, A[1] - .5 * uy), (end[0] - .5 * ux, end[1] - .5 * uy), tuple(end), tuple(top)])
    was = _field(cov) >= 0.5                                    # raised before the ramps were cut
    cov = np.maximum(cov, _coverage(slots))
    # the edge the meshes are cut at: smoothed, so a diagonal kerb is a line and a corner has a kerb's radius
    raised = _field(cov)
    car = raised < 0.5
    z = np.where(car, 0.0, curb).astype(np.float32)
    slope = set()
    for rp, Ls in sloped:
        (bx, by), (ux, uy), wr = rp["bottom"], rp["uphill"], rp["width_m"]
        grade = rp.get("kind") == "flush_edge"
        c, r = _cell(bx, by)
        k = int((math.hypot(Ls, wr / 2) + 3) / RES)
        cut = rp.get("cut")
        for rr in range(max(0, r - k), min(H, r + k + 1)):
            for cc in range(max(0, c - k), min(W, c + k + 1)):
                dx, dy = X0 + (cc + .5) * RES - bx, Y1 - (rr + .5) * RES - by
                along, across = dx * ux + dy * uy, -dx * uy + dy * ux
                if _inside((bx + dx, by + dy), cut) if cut else -0.5 <= along <= Ls and abs(across) <= wr / 2:
                    car[rr, cc] = True
                    slope.add((rr, cc))     # on a narrow island one ramp's landing reaches the next one's slope
                    h = max(0.0, along / Ls) * curb if along > 0 else 0.0
                    # a ramp only lowers what it cuts (and its cells already at road level stay at 0, as before); a
                    # grade is the lawn's own surface, 3.5 m of it, so its slope is the height there
                    z[rr, cc] = h if grade else min(float(z[rr, cc]), h)
                elif not cut and Ls < along <= Ls + 0.5 and abs(across) <= wr / 2 and (rr, cc) not in slope and (grade or was[rr, cc]):
                    z[rr, cc] = curb        # the lawn above a grade's top or a ramp's landing, where the smoothed edge leaves a cell at 0
    for fl in flares:
        c, r = _cell(*fl["bottom"])
        k = int(4 / RES)
        for rr in range(max(0, r - k), min(H, r + k + 1)):
            for cc in range(max(0, c - k), min(W, c + k + 1)):
                x, y = X0 + (cc + .5) * RES, Y1 - (rr + .5) * RES
                if _inside((x, y), fl["outline"]):
                    car[rr, cc] = True
                    z[rr, cc] = min(float(z[rr, cc]), slope_height(fl, x, y, curb)) if z[rr, cc] > 0 else 0.0
    return Ground(car, curb, ramps, z, raised, grades, low_lawns, flares)


# ---- SDF pieces --------------------------------------------------------------------------------------

FRICTION = "<surface><friction><ode><mu>0.9</mu><mu2>0.9</mu2></ode></friction></surface>"


def collision_sdf(g: Ground, visuals=False):
    """The raised ground as boxes in one static link, plus the ramps."""
    out = []
    for i, (c0, r0, c1, r1) in enumerate(rectangles(~g.car)):
        sx, sy = (c1 - c0) * RES, (r1 - r0) * RES
        pose = f"<pose>{X0 + (c0 + c1) / 2 * RES:.2f} {Y1 - (r0 + r1) / 2 * RES:.2f} {g.curb - 0.25:.3f} 0 0 0</pose>"
        geom = f"<geometry><box><size>{sx:.2f} {sy:.2f} 0.5</size></box></geometry>"
        out.append(f'<collision name="s{i}">{pose}{geom}{FRICTION}</collision>')
        if visuals:
            out.append(f'<visual name="sv{i}">{pose}{geom}<material><ambient>0.32 0.45 0.25 1</ambient>'
                       "<diffuse>0.32 0.45 0.25 1</diffuse></material></visual>")
    t = 0.2
    for i, rp in enumerate(g.slopes):
        (bx, by), (ux, uy), L, wr = rp["bottom"], rp["uphill"], rp["length_m"], rp["surface_width_m"]
        th = math.atan2(g.curb, L)
        yaw = math.atan2(uy, ux)
        slen = math.hypot(L, g.curb)
        # box centre: middle of the sloping surface, moved half a thickness along the inward normal
        mx, my, mz = bx + ux * L / 2, by + uy * L / 2, g.curb / 2
        cx, cy, cz = mx + math.sin(th) * ux * t / 2, my + math.sin(th) * uy * t / 2, mz - math.cos(th) * t / 2
        out.append(f'<collision name="ramp{i}"><pose>{cx:.3f} {cy:.3f} {cz:.4f} 0 {-th:.5f} {yaw:.4f}</pose>'
                   f"<geometry><box><size>{slen:.3f} {wr:.2f} {t}</size></box></geometry>{FRICTION}</collision>")
        # level landing at the top: closes any gap between the ramp and the boxes of the raised ground
        out.append(f'<collision name="landing{i}"><pose>{bx + ux * (L + 0.4):.3f} {by + uy * (L + 0.4):.3f} '
                   f"{g.curb - 0.15:.3f} 0 0 {yaw:.4f}</pose><geometry><box><size>0.8 {wr:.2f} 0.3</size></box>"
                   f"</geometry>{FRICTION}</collision>")
    return "".join(out)


def tree_shape(h):
    """Trunk radius and height of the lowest branches for a tree of height h. Estimates: the lidar does not
    measure either (rule of thumb for street and park trees: trunk diameter about 2.5 % of height + 10 cm)."""
    return min(0.4, 0.0125 * h + 0.05), max(1.8, 0.3 * h)


# ---- meshes ------------------------------------------------------------------------------------------

class Obj:
    def __init__(self):
        self.v, self.vt, self.vn, self.f = [], [], [], []

    def tri(self, pts, uvs, normal):
        base = len(self.v)
        self.vn.append(normal)
        n = len(self.vn)
        for p, uv in zip(pts, uvs):
            self.v.append(p)
            self.vt.append(uv)
        for a, b, c in ((0, 1, 2),) if len(pts) == 3 else [(0, k, k + 1) for k in range(1, len(pts) - 1)]:
            self.f.append(f"f {base + a + 1}/{base + a + 1}/{n} {base + b + 1}/{base + b + 1}/{n} {base + c + 1}/{base + c + 1}/{n}")

    def write(self, path, comment):
        with open(path, "w") as fh:
            fh.write(f"# {comment}\n")
            fh.writelines(f"v {x:.3f} {y:.3f} {z:.3f}\n" for x, y, z in self.v)
            fh.writelines(f"vt {u:.5f} {v:.5f}\n" for u, v in self.vt)
            fh.writelines(f"vn {x:.3f} {y:.3f} {z:.3f}\n" for x, y, z in self.vn)
            fh.write("\n".join(self.f) + "\n")


def _clip(poly, x0, x1, y0, y1):
    """Clip a convex polygon of (x, y, z) to an axis-aligned box in x, y."""
    for axis, lim, keep_below in ((0, x0, False), (0, x1, True), (1, y0, False), (1, y1, True)):
        out = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            ia = a[axis] <= lim if keep_below else a[axis] >= lim
            ib = b[axis] <= lim if keep_below else b[axis] >= lim
            if ia:
                out.append(a)
            if ia != ib:
                f = (lim - a[axis]) / (b[axis] - a[axis])
                out.append(tuple(a[k] + f * (b[k] - a[k]) for k in range(3)))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def _cut(g: Ground):
    """Cut the ground where g.raised crosses one half (marching squares between cell centres).
    Returns raised_rects, car_rects [(xa, xb, ya, yb)], raised_polys, car_polys [[(x, y), ...] counter-clockwise]
    and walls [(xa, ya, xb, yb, nx, ny)] with the normal pointing from the raised ground to the car surface.
    Squares wholly on one side are merged into rectangles; only squares the edge passes through are cut."""
    if g._cut is not None:
        return g._cut
    # The squares lie between cell centres (x, y); the outermost reach on to the grid's rim, half a cell out. Without them the raised ground ended
    # there, with a kerb and 25 cm of asphalt round the whole model: a pale line across every lawn (Unity, 30 Dec 2026).
    f = g.raised
    f = np.concatenate([1.5 * f[:1] - 0.5 * f[1:2], f, 1.5 * f[-1:] - 0.5 * f[-2:-1]], 0)      # (carried on as straight as it runs)
    f = np.concatenate([1.5 * f[:, :1] - 0.5 * f[:, 1:2], f, 1.5 * f[:, -1:] - 0.5 * f[:, -2:-1]], 1)
    x = [X0, *(X0 + (np.arange(W) + .5) * RES).tolist(), X0 + W * RES]
    y = [Y1, *(Y1 - (np.arange(H) + .5) * RES).tolist(), Y1 - H * RES]
    ins = f >= 0.5
    count = ins[1:, :-1].astype(np.int8) + ins[1:, 1:] + ins[:-1, 1:] + ins[:-1, :-1]

    def rects(mask):
        return [(x[c0], x[c1], y[r1], y[r0])
                for c0, r0, c1, r1 in rectangles(mask)]
    raised_polys, car_polys, walls = [], [], []
    # Long straight edges along the grid first: where the edge crosses a run of squares at one height (or one
    # x), the run is one rectangle on each side and one wall, not a piece per square.
    done = np.zeros(count.shape, bool)
    with np.errstate(divide="ignore", invalid="ignore"):
        tv = (0.5 - f[:-1, :]) / (f[1:, :] - f[:-1, :])          # crossing on the line from node (r, c) down to (r+1, c)
        th = (0.5 - f[:, :-1]) / (f[:, 1:] - f[:, :-1])          # ... from node (r, c) right to (r, c+1)
        same_y = np.abs(tv[:, :-1] - tv[:, 1:]) < 1e-4            # (nan where the line is not crossed: False)
        same_x = np.abs(th[:-1, :] - th[1:, :]) < 1e-4
    nw, ne, sw, se = ins[:-1, :-1], ins[:-1, 1:], ins[1:, :-1], ins[1:, 1:]
    for north_up in (True, False):
        flat = (nw & ne & ~sw & ~se if north_up else ~nw & ~ne & sw & se) & same_y
        for r in np.nonzero(flat.any(1))[0].tolist():
            t = np.round(tv[r, :-1], 4)
            for c0, c1 in _runs(flat[r]):
                a = c0
                for c in range(c0 + 1, c1 + 1):                    # split where the height changes
                    if c == c1 or t[c] != t[a]:
                        xa, xb, yn, ys = x[a], x[c], y[r], y[r + 1]
                        yc = yn - float(tv[r, a]) * (yn - ys)
                        up, down = (xa, xb, yc, yn), (xa, xb, ys, yc)
                        if not north_up:
                            up, down = down, up
                        for (x_0, x_1, y_0, y_1), group in ((up, raised_polys), (down, car_polys)):
                            if y_1 - y_0 > 1e-6:
                                group.append([(x_0, y_0), (x_1, y_0), (x_1, y_1), (x_0, y_1)])
                        walls.append((xa, yc, xb, yc, 0.0, -1.0 if north_up else 1.0))
                        a = c
                done[r, c0:c1] = True
    for west_up in (True, False):
        flat = (nw & sw & ~ne & ~se if west_up else ~nw & ~sw & ne & se) & same_x & ~done
        for c in np.nonzero(flat.any(0))[0].tolist():
            t = np.round(th[:-1, c], 4)
            for r0, r1 in _runs(flat[:, c]):
                a = r0
                for r in range(r0 + 1, r1 + 1):
                    if r == r1 or t[r] != t[a]:
                        yb, ya, xw, xe = y[a], y[r], x[c], x[c + 1]
                        xc = xw + float(th[a, c]) * (xe - xw)
                        up, down = (xw, xc, ya, yb), (xc, xe, ya, yb)
                        if not west_up:
                            up, down = down, up
                        for (x_0, x_1, y_0, y_1), group in ((up, raised_polys), (down, car_polys)):
                            if x_1 - x_0 > 1e-6:
                                group.append([(x_0, y_0), (x_1, y_0), (x_1, y_1), (x_0, y_1)])
                        walls.append((xc, ya, xc, yb, 1.0 if west_up else -1.0, 0.0))
                        a = r
                done[r0:r1, c] = True
    for r, c in np.argwhere((count > 0) & (count < 4) & ~done).tolist():
        xw, xe, ys, yn = x[c], x[c + 1], y[r + 1], y[r]
        P = ((xw, ys), (xe, ys), (xe, yn), (xw, yn))                       # SW, SE, NE, NW: counter-clockwise
        V = (float(f[r + 1, c]), float(f[r + 1, c + 1]), float(f[r, c + 1]), float(f[r, c]))
        I = [v >= 0.5 for v in V]

        def cross(k):                                                      # where the edge k -> k+1 is crossed
            a, b, p, q = V[k], V[(k + 1) % 4], P[k], P[(k + 1) % 4]
            t = (0.5 - a) / (b - a)
            return (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))

        def pieces(flag):                                                  # one polygon per run of corners on a side
            out = []
            for k in range(4):
                if I[k] == flag and I[k - 1] != flag:
                    poly, j = [cross((k - 1) % 4)], k
                    while I[j % 4] == flag:
                        poly.append(P[j % 4])
                        j += 1
                    poly.append(cross((j - 1) % 4))
                    out.append(poly)
            return out

        def joined(flag):                                                  # a saddle's two corners as one hexagon
            poly = []
            for k in range(4):
                if I[k] == flag:
                    poly += [cross((k - 1) % 4), P[k], cross(k)]
            return [poly]
        up, down = pieces(True), pieces(False)
        split, sign = down, 1.0                                            # walls close the pieces of this side
        if len(up) == 2:                                                   # saddle: the middle goes to the majority
            if sum(V) >= 2.0:
                up = joined(True)
            else:
                down, split, sign = joined(False), up, -1.0
        raised_polys += up
        car_polys += down
        for poly in split:
            (xa, ya), (xb, yb), (px, py) = poly[-1], poly[0], poly[1]
            if math.hypot(xb - xa, yb - ya) < 1e-6:
                continue
            nx, ny = -(yb - ya), xb - xa
            if (nx * (px - xa) + ny * (py - ya)) * sign < 0:
                nx, ny = -nx, -ny
            n = math.hypot(nx, ny)
            walls.append((xa, ya, xb, yb, nx / n, ny / n))
    g._cut = (rects(count == 4), rects(count == 0), raised_polys, car_polys, walls)
    return g._cut


def _surface_polys(g: Ground):
    # road level is one sheet under everything (the raised ground and the ramps lie on top of it): cutting it
    # along the curb as well tripled the triangles the cameras and the LiDAR have to draw
    xa, xb, ya, yb = X0, X0 + W * RES, Y1 - H * RES, Y1
    polys = [[(xa, ya, 0.0), (xb, ya, 0.0), (xb, yb, 0.0), (xa, yb, 0.0)]]
    raised_rects, _, raised_polys, _, _ = _cut(g)
    for xa, xb, ya, yb in raised_rects:
        polys.append([(xa, ya, g.curb), (xb, ya, g.curb), (xb, yb, g.curb), (xa, yb, g.curb)])
    polys += [[(x, y, g.curb) for x, y in p] for p in raised_polys if len(p) >= 3]
    for rp in g.slopes:
        e = 0.004
        quad, landing = slope_quads(rp)
        polys.append([(x, y, slope_height(rp, x, y, g.curb) + e) for x, y in quad])
        # level landing above the ramp, as in the collision mesh: without it the cameras and ToF sensors see a
        # 15 cm pit wherever a 0.5 m cell was cut a little past the top of the ramp
        polys.append([(x, y, g.curb + e) for x, y in landing])
    return polys


def _curb_walls(g: Ground, o: Obj, both_sides):
    """Vertical faces along the edge between the raised ground and the car surfaces."""
    for xa, ya, xb, yb, nx, ny in _cut(g)[4]:
        # counter-clockwise seen from the car side, so the face normal points out of the raised ground: the
        # collision detector pushes along that normal (with the wrong winding the cart is pulled through)
        if (yb - ya) * nx - (xb - xa) * ny < 0:
            xa, ya, xb, yb = xb, yb, xa, ya
        quad = [(xa, ya, 0.0), (xb, yb, 0.0), (xb, yb, g.curb), (xa, ya, g.curb)]
        o.tri(quad, [(0, 0)] * 4, (nx, ny, 0))
        if both_sides:
            o.tri(quad[::-1], [(0, 0)] * 4, (-nx, -ny, 0))


def write_collision_mesh(g: Ground, path: Path, solid_trees=(), max_edge=40.0):
    """Everything above road level as one triangle mesh: tops of the raised ground, curb faces, ramps and
    the trunks of the trees near walkways. One collision shape instead of about 4,000 boxes: measured on this
    world, DART steps 30 times slower with the boxes (every shape costs time on every step)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    o = Obj()
    raised_rects, _, raised_polys, _, _ = _cut(g)
    for poly in raised_polys:
        if len(poly) >= 3:
            o.tri([(x, y, g.curb) for x, y in poly], [(0, 0)] * len(poly), (0, 0, 1))
    for xa, xb, ya, yb in raised_rects:
        nx, ny = max(1, math.ceil((xb - xa) / max_edge)), max(1, math.ceil((yb - ya) / max_edge))
        for i in range(nx):                                  # no triangle longer than max_edge
            for j in range(ny):
                x_0, x_1 = xa + (xb - xa) * i / nx, xa + (xb - xa) * (i + 1) / nx
                y_0, y_1 = ya + (yb - ya) * j / ny, ya + (yb - ya) * (j + 1) / ny
                o.tri([(x_0, y_0, g.curb), (x_1, y_0, g.curb), (x_1, y_1, g.curb), (x_0, y_1, g.curb)], [(0, 0)] * 4, (0, 0, 1))
    for rp in g.slopes:
        quad, landing = slope_quads(rp)                      # level landing: no gap to the raised ground
        up = lambda p: p if _ring_area(p) > 0 else p[::-1]   # (a flare on the other hand)
        for poly, h in ((quad, None), (landing, g.curb)):
            o.tri([(x, y, slope_height(rp, x, y, g.curb) if h is None else h) for x, y in (up(poly) if rp.get("outline") else poly)],
                  [(0, 0)] * len(poly), (0, 0, 1))
    _curb_walls(g, o, both_sides=False)
    ring = [(math.cos(a), math.sin(a)) for a in np.arange(8) * math.pi / 4]
    for x, y, h, _ in solid_trees:
        r, _base = tree_shape(h)
        z0, top = g.height(x, y) - 0.05, g.height(x, y) + min(h, 3.0)     # nothing on the cart reaches higher
        for (ca, sa), (cb, sb) in zip(ring, ring[1:] + ring[:1]):
            o.tri([(x + r * ca, y + r * sa, z0), (x + r * cb, y + r * sb, z0), (x + r * cb, y + r * sb, top),
                   (x + r * ca, y + r * sa, top)], [(0, 0)] * 4, ((ca + cb) / 2, (sa + sb) / 2, 0))
    o.write(path, "GENERATED by tools/gen_campus.py: collision surface of the raised ground, curbs and ramps")
    return len(o.f)


# The lawn near walks as its own surface. Defaults; `ground.turf` in worlds_src/pnw_hammond_extra.yaml overrides them.
# No grip number: in this simulator build (DART 6.19, gz-physics 7.5) a ground surface's friction does nothing, only
# the wheels' own counts (docs/reports/2026-12-09-grass/).
TURF = {"above_walk_m": 0.015, "crr": 0.2, "crr_per_mps": 0.2}


def _past_drawn_edges(drawn, xs, ys) -> np.ndarray:
    """Grid cells (middles xs, ys) that reach over the edge of a lawn drawn by hand (`ground.drawn_lawns`), inside its box."""
    import shapely
    over = np.zeros((len(ys), len(xs)), bool)
    for d in drawn:
        within = shapely.Polygon(d["within"])
        paved = shapely.difference(within, shapely.Polygon(d["lawn"]))
        x0, y0, x1, y1 = within.bounds
        rows, cols = np.flatnonzero((ys > y0 - RES) & (ys < y1 + RES)), np.flatnonzero((xs > x0 - RES) & (xs < x1 + RES))
        X, Y = np.meshgrid(xs[cols], ys[rows])
        cells = shapely.box(X - RES / 2, Y - RES / 2, X + RES / 2, Y + RES / 2)
        over[np.ix_(rows, cols)] |= shapely.area(shapely.intersection(cells, paved)) > 1e-6
    return over


def turf_cells(g: Ground, surface_at, buildings=(), drawn=()) -> np.ndarray:
    """Grid cells (the ground's own 0.5 m grid) that get turf: lawn all over the cell, on raised ground away
    from every curb and ramp, outside buildings.
    surface_at(xs, ys) -> array of surface classes, 0 where lawn (tools/campus_paint.py SURFACE).
    drawn: `ground.drawn_lawns`: inside their boxes no cell reaches over the drawn edge, so the lawn's steps do not show."""
    xs = X0 + (np.arange(W) + 0.5) * RES
    ys = Y1 - (np.arange(H) + 0.5) * RES
    lawn = np.ones((H, W), bool)
    for dx in (-0.24, 0.0, 0.24):                   # the whole cell, not just its middle: turf never lies on a walk
        for dy in (-0.24, 0.0, 0.24):
            X, Y = np.meshgrid(xs + dx, ys + dy)
            lawn &= surface_at(X, Y) == 0
    solid = g.raised >= 0.999
    for _ in range(2):                              # one metre back from every curb edge and ramp
        solid = solid & np.roll(solid, 1, 0) & np.roll(solid, -1, 0) & np.roll(solid, 1, 1) & np.roll(solid, -1, 1)
    for rp in g.ramps:
        (bx, by), (ux, uy), L, wr = rp["bottom"], rp["uphill"], rp["length_m"], rp["surface_width_m"]
        cx, cy = bx + ux * (L + 0.8) / 2, by + uy * (L + 0.8) / 2
        r = math.hypot(L + 0.8, wr) / 2 + 1.0
        c0, c1 = int((cx - r - X0) / RES), int((cx + r - X0) / RES) + 1
        r0, r1 = int((Y1 - cy - r) / RES), int((Y1 - cy + r) / RES) + 1
        solid[max(0, r0):r1, max(0, c0):c1] = False
    for fl in g.flares:
        c, r = _cell(*fl["bottom"])
        k = int(3.5 / RES)
        solid[max(0, r - k):r + k + 1, max(0, c - k):c + k + 1] = False
    if buildings:
        from PIL import Image, ImageDraw
        im = Image.new("1", (W, H), 0)
        d = ImageDraw.Draw(im)
        for poly in buildings:
            d.polygon([((x - X0) / RES, (Y1 - y) / RES) for x, y in poly], fill=1, outline=1)
        solid &= ~np.asarray(im, bool)
    cells = lawn & solid
    cells &= ~_past_drawn_edges(drawn, xs, ys)
    # np.roll wraps round the edge of the grid; and the painted maps' outermost half metre is not trusted (the
    # walk layer vectorises a sliver of pavement along it, which would then meet the turf edge to edge)
    cells[:2, :] = cells[-2:, :] = False
    cells[:, :2] = cells[:, -2:] = False
    return cells


def write_turf_mesh(g: Ground, cells: np.ndarray, path: Path, above_walk_m: float, max_edge=40.0) -> int:
    """The lawn as its own collision surface, a little above the walks: flat rectangles merged from the cells.
    It carries its own grip in the world file; the rolling resistance on it is LawnDrag.cs in Unity
    (cart_gazebo/plugins/terrain_drag.py at the tag gazebo-final)."""
    z = g.curb + above_walk_m
    o = Obj()
    rest = cells
    open_runs = {}                                   # (c0, c1) -> first row of a rectangle still growing
    for r in range(H + 1):
        runs = set()
        if r < H:
            row = rest[r]
            edges = np.flatnonzero(np.diff(np.concatenate(([0], row.view(np.int8), [0]))))
            runs = {(int(a), int(b)) for a, b in zip(edges[::2], edges[1::2])}
        for run in [k for k in open_runs if k not in runs]:           # these rectangles end above this row
            r0 = open_runs.pop(run)
            xa, xb = X0 + run[0] * RES, X0 + run[1] * RES
            yb, ya = Y1 - r0 * RES, Y1 - r * RES
            nx, ny = max(1, math.ceil((xb - xa) / max_edge)), max(1, math.ceil((yb - ya) / max_edge))
            for i in range(nx):
                for j in range(ny):
                    x_0, x_1 = xa + (xb - xa) * i / nx, xa + (xb - xa) * (i + 1) / nx
                    y_0, y_1 = ya + (yb - ya) * j / ny, ya + (yb - ya) * (j + 1) / ny
                    o.tri([(x_0, y_0, z), (x_1, y_0, z), (x_1, y_1, z), (x_0, y_1, z)], [(0, 0)] * 4, (0, 0, 1))
        for run in runs:
            open_runs.setdefault(run, r)
    path.parent.mkdir(parents=True, exist_ok=True)
    o.write(path, "GENERATED by tools/gen_campus.py: the lawn near walks and car surfaces, as its own collision surface")
    return len(o.f)


def save_turf_cells(cells: np.ndarray, path: Path) -> None:
    """Where the turf is, for the lawn's rolling resistance (Unity: LawnDrag.cs; tag gazebo-final: terrain_drag.py)."""
    np.savez_compressed(path, cells=cells.astype(np.uint8), x0=X0, y1=Y1, res=RES)


def turf_plugin_sdf(crr: float, crr_per_mps: float, model: str = "cart") -> str:
    return ('<plugin filename="gz-sim-python-system-loader-system" name="gz::sim::systems::PythonSystemLoader">'
            f"<module_name>terrain_drag</module_name><cells>model://pnw_ground/turf.npz</cells><crr>{crr}</crr>"
            f"<crr_per_mps>{crr_per_mps}</crr_per_mps><model>{model}</model></plugin>")


def turf_sdf() -> str:
    return ('<collision name="turf"><geometry><mesh><uri>model://pnw_ground/meshes/turf.obj</uri></mesh></geometry>'
            f"{FRICTION}</collision>")


def write_ground_meshes(g: Ground, trees, out_dir: Path, photos, blob_crowns=True):
    """photos: [(obj name, (x0, x1, y0, y1) of the picture in metres, clip?)]. blob_crowns False: the crowns
    come from tools/campus_looks.py instead (the trunks, which the LiDAR meets, are written here either way)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    polys = _surface_polys(g)
    for name, (px0, px1, py0, py1), clip in photos:
        o = Obj()
        for p in polys:
            q = _clip(p, px0, px1, py0, py1) if clip else p
            if len(q) >= 3:
                o.tri(q, [((x - px0) / (px1 - px0), (y - py0) / (py1 - py0)) for x, y, _ in q], (0, 0, 1))
        o.write(out_dir / name, "GENERATED by tools/gen_campus.py: campus ground surface, two levels and curb ramps")
    o = Obj()
    _curb_walls(g, o, both_sides=False)                      # seen from the car side only: the back is inside the ground
    o.write(out_dir / "curbs.obj", "GENERATED: curb faces between car surfaces and the raised ground")
    # detectable warning strips at the foot of each ramp (0.61 m = 24 in deep, full width but where the photo shows less)
    o = Obj()
    for rp in g.ramps:
        if not rp.get("strip", True):
            continue
        (bx, by), (ux, uy), L, wr = rp["bottom"], rp["uphill"], rp["length_m"], rp.get("strip_width_m", rp["width_m"])
        nx, ny = -uy * wr / 2, ux * wr / 2
        d0, d1 = 0.05, 0.05 + 0.61
        q = [(bx + ux * d + s * nx, by + uy * d + s * ny, d / L * g.curb + 0.012) for d, s in ((d0, -1), (d1, -1), (d1, 1), (d0, 1))]
        o.tri(q, [(0, 0)] * 4, (0, 0, 1))
    o.write(out_dir / "warning_strips.obj", "GENERATED: detectable warning strips on curb ramps")
    # trees: tapered 8-sided trunks and ellipsoid crowns
    trunks, crowns = Obj(), Obj()
    for x, y, h, cr in trees:
        r, base = tree_shape(h)
        z0 = g.height(x, y)
        ring = [(math.cos(a), math.sin(a)) for a in np.arange(8) * math.pi / 4]
        top = min(h * 0.75, base + (h - base) * 0.5)
        for (ca, sa), (cb, sb) in zip(ring, ring[1:] + ring[:1]):
            trunks.tri([(x + r * ca, y + r * sa, z0), (x + r * cb, y + r * sb, z0),
                        (x + r * 0.6 * cb, y + r * 0.6 * sb, z0 + top), (x + r * 0.6 * ca, y + r * 0.6 * sa, z0 + top)],
                       [(0, 0)] * 4, ((ca + cb) / 2, (sa + sb) / 2, 0))
        cz, rz = z0 + (h + base) / 2, (h - base) / 2
        lats = [-math.pi / 2 + k * math.pi / 5 for k in range(6)]
        for la, lb in zip(lats[:-1], lats[1:]):
            for (ca, sa), (cb, sb) in zip(ring, ring[1:] + ring[:1]):
                def pt(lat, c_, s_):
                    return (x + cr * math.cos(lat) * c_, y + cr * math.cos(lat) * s_, cz + rz * math.sin(lat))
                quad = [pt(la, ca, sa), pt(la, cb, sb), pt(lb, cb, sb), pt(lb, ca, sa)]
                lm = (la + lb) / 2
                crowns.tri(quad, [(0, 0)] * 4, (math.cos(lm) * (ca + cb) / 2, math.cos(lm) * (sa + sb) / 2, math.sin(lm)))
    trunks.write(out_dir / "trunks.obj", "GENERATED: tree trunks (positions and heights from lidar, thickness estimated)")
    if blob_crowns:
        crowns.write(out_dir / "crowns.obj", "GENERATED: tree crowns (height and width from lidar)")
    else:
        (out_dir / "crowns.obj").unlink(missing_ok=True)


def tree_rows(extra) -> list:
    """The lidar's trees (x, y, height, crown radius) with `ground.tree_edits` applied: a tree the 2023 photo shows
    is not there dropped, one whose trunk the lidar's 1 m grid put on paving moved onto the lawn beside it. Each edit
    names the row it changes (within 0.3 m) and says why; an edit that finds no row stops the build."""
    spec = extra["ground"]
    rows = [list(r) for r in json.loads((SRC / spec["trees"]).read_text())["trees"]]
    for ed in spec.get("tree_edits", []):
        x, y = ed["at"]
        j = min(range(len(rows)), key=lambda k: math.hypot(rows[k][0] - x, rows[k][1] - y))
        if math.hypot(rows[j][0] - x, rows[j][1] - y) > 0.3 or not ed.get("why"):
            raise SystemExit(f"ground.tree_edits: no lidar tree at {ed['at']} (or no why): look at the edit again")
        if ed.get("drop"):
            rows.pop(j)
        else:
            rows[j][0], rows[j][1] = float(ed["to"][0]), float(ed["to"][1])
    return [tuple(r) for r in rows]


def load_trees(extra, walk_lines, buildings, g: Ground, inside, graph_lines=()):
    rows = tree_rows(extra)
    segs = [(a, b) for _, _, pts in walk_lines for a, b in zip(pts[:-1], pts[1:])]
    beside = [(a, b) for pts in graph_lines for a, b in zip(pts[:-1], pts[1:]) if math.dist(a, b) > 0.5]
    # a patch marks ground rebuilt since the 2018 survey: its lidar trees are gone, unless the patch only
    # straightens an edge under trees that still stand (`keep_trees`)
    patches = [sp["pts"] for sp in extra.get("site_patches", []) if not sp.get("keep_trees")]
    keep = []
    for x, y, h, cr in rows:
        # a tree on a car surface goes; one on a lawn graded down to a street, or on lawn at road level, stays
        if (g.is_car(x, y) and not g.on_grade(x, y) and not g.on_low_lawn(x, y)) \
                or any(inside(x, y, b["pts"], 1.5) for b in buildings) or any(inside(x, y, p) for p in patches):
            continue
        # a sidewalk drawn from the photo: the lidar gives the crown's middle, not the trunk's, and the trunk stands beside the walk
        for a, b in beside:
            d = _seg_dist(a, b, (x, y))
            if 0.0 < d < TRUNK_CLEAR:
                ux, uy = (b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b)
                k = math.copysign(TRUNK_CLEAR - d, (y - a[1]) * ux - (x - a[0]) * uy)
                x, y = x - uy * k, y + ux * k
        near = min((_seg_dist(a, b, (x, y)) for a, b in segs), default=1e9)
        if near < 1.6:                                   # a trunk on a walkway that exists today
            continue
        keep.append((x, y, h, min(cr, crown_room(x, y, buildings, inside)), near))
    return keep


TRUNK_CLEAR = 1.2       # m from the middle of a sidewalk to a trunk: half the narrowest 1.5 m walk and a trunk's radius (chosen)
CROWN_WIDEST = 1.06     # campus_looks.write_crowns draws a crown up to 6 % wider than its radius


def crown_room(x, y, buildings, inside):
    """The widest crown radius that keeps a tree's crown out of the buildings beside it. The lidar gives a crown's
    width, not its shape: beside a wall a real crown is lopsided, ours are round."""
    d = 1e9
    for b in buildings:
        q = b["pts"][:-1] if b["pts"][0] == b["pts"][-1] else b["pts"]
        if not inside(x, y, q):                          # a tree in a courtyard is not kept off its own building
            d = min(d, min(_seg_dist(a, c, (x, y)) for a, c in zip(q, q[1:] + q[:1])))
    return max(0.5, (d - 0.1) / CROWN_WIDEST)


def _seg_dist(a, b, p):
    L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L2))
    return math.hypot(p[0] - a[0] - t * (b[0] - a[0]), p[1] - a[1] - t * (b[1] - a[1]))


def save_levels(g: Ground, path: Path):
    """Surface height grid for anything that must stand on the ground (the campus tools and checks: levels.npz)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    # raised: share of each cell that is raised ground, smoothed; the curb face stands where it crosses one half
    # between cell centres (the meshes are cut there), which is up to half a cell from the edge of the z grid
    np.savez_compressed(path, z_mm=np.round(g.z * 1000).astype(np.uint8), x0=X0, y1=Y1, res=RES,
                        raised=g.raised.astype(np.float16))
