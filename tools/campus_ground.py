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
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "worlds_src"
X0, Y1, RES, W, H = -280.0, 440.0, 0.5, 1220, 1920      # the grid of car_surface_2018.png
SAMPLE = 0.25                                           # m between samples along a walkway


def _cell(x, y):
    return int((x - X0) / RES), int((Y1 - y) / RES)


def _poly_mask(polys):
    im = Image.new("1", (W, H), 0)
    d = ImageDraw.Draw(im)
    for p in polys:
        d.polygon([((x - X0) / RES, (Y1 - y) / RES) for x, y in p], fill=1)
    return np.array(im, dtype=bool)


def _disk_set(mask, x, y, radius, value):
    c, r = _cell(x, y)
    k = int(math.ceil(radius / RES)) + 1
    for rr in range(max(0, r - k), min(H, r + k + 1)):
        for cc in range(max(0, c - k), min(W, c + k + 1)):
            if math.hypot(X0 + (cc + .5) * RES - x, Y1 - (rr + .5) * RES - y) <= radius:
                mask[rr, cc] = value


def rectangles(mask):
    """Cover the True cells with rectangles (c0, r0, c1, r1), merging equal runs of consecutive rows."""
    out, open_ = [], {}
    for r in range(H + 1):
        runs = set()
        if r < H:
            d = np.diff(np.r_[0, mask[r].astype(np.int8), 0])
            runs = set(zip(np.nonzero(d == 1)[0].tolist(), np.nonzero(d == -1)[0].tolist()))
        for k in list(open_):
            if k not in runs:
                out.append((k[0], open_.pop(k), k[1], r))
        for k in runs:
            open_.setdefault(k, r)
    return out


class Ground:
    def __init__(self, car, curb, ramps, z):
        self.car, self.curb, self.ramps, self.z = car, curb, ramps, z

    def is_car(self, x, y):
        c, r = _cell(x, y)
        return bool(self.car[r, c]) if 0 <= c < W and 0 <= r < H else False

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


def _runs(flags):
    out, start = [], None
    for i, f in enumerate(list(flags) + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append((start, i))
            start = None
    return out


def build(extra, walk_lines, buildings):
    """walk_lines: [(kind, width_m, [[x, y], ...])] for every walkway. Returns a Ground."""
    spec = extra["ground"]
    curb, slope = spec["curb_height_m"], spec["ramp_slope"]
    L = curb / slope                                           # ramp length on the ground
    car = np.array(Image.open(SRC / "indiana" / spec["car_surface_mask"]).convert("1"), dtype=bool).copy()
    assert car.shape == (H, W), car.shape
    for sp in extra.get("site_patches", []):                   # the campus as it is now, where the survey is older
        m = _poly_mask([sp["pts"]])
        car[m] = sp.get("material", "grass") == "asphalt"
    car[_poly_mask([b["pts"] for b in buildings])] = False

    def is_car(q):
        c, r = _cell(*q)
        return bool(car[r, c]) if 0 <= c < W and 0 <= r < H else False

    # 1. where does each walkway really cross a car surface, and where does it only graze its edge?
    #    A stretch of walkway on a car surface with car surface on BOTH sides is a crossing (or a concrete walk
    #    laid flush in a drive, like the one south of SULB): it stays at road level. With lawn on one side it is a
    #    sidewalk along the curb line that the 1 m lidar cells could not separate from the road: it is raised.
    win = int(1.0 / SAMPLE)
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
                # majority over +/- 1 m, so one odd cell does not split a crossing
                keep = [centre[i] and 2 * sum(both[max(0, i - win):i + win + 1]) >= len(both[max(0, i - win):i + win + 1])
                        for i in range(len(P))]
            for i0, i1 in _runs(keep):                         # too short to be a crossing: raised as well
                if (i1 - i0) * SAMPLE < (1.0 if k == "crossing" else 2.0):
                    keep[i0:i1] = [False] * (i1 - i0)
            carve += [(P[i], w / 2 + 0.3) for i in range(len(P)) if centre[i] and not keep[i]]
            runs = _runs(keep)
            for (a0, a1), (b0, b1) in zip(runs[:-1], runs[1:]):    # a short island between two crossings: cut through
                if (b0 - a1) * SAMPLE < 2 * L + 1.0:
                    sink += [(P[i], w / 2 + 0.3) for i in range(a1, b0)]
        before = car.copy()
        for (x, y), rad in carve:
            _disk_set(car, x, y, rad, False)
        for (x, y), rad in sink:
            _disk_set(car, x, y, rad, True)
        if (before == car).all():
            break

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
            ramps.append({"bottom": [round(B[0], 2), round(B[1], 2)], "uphill": [round(ux, 4), round(uy, 4)],
                          "length_m": round(L, 2), "width_m": round(max(1.5, w) + 0.6, 2),
                          # the sloping surface is built wider than the cut in the raised ground, so that no
                          # wheel-sized slot is left between the ramp and the 0.5 m cells beside it
                          "surface_width_m": round(max(1.5, w) + 1.4, 2), "kind": k})

    # 3. cut the ramps out of the raised ground and record the surface height everywhere
    z = np.where(car, 0.0, curb).astype(np.float32)
    for rp in ramps:
        (bx, by), (ux, uy), wr = rp["bottom"], rp["uphill"], rp["width_m"]
        c, r = _cell(bx, by)
        k = int((L + 3) / RES)
        for rr in range(max(0, r - k), min(H, r + k + 1)):
            for cc in range(max(0, c - k), min(W, c + k + 1)):
                dx, dy = X0 + (cc + .5) * RES - bx, Y1 - (rr + .5) * RES - by
                along, across = dx * ux + dy * uy, -dx * uy + dy * ux
                if -0.5 <= along <= L and abs(across) <= wr / 2:
                    car[rr, cc] = True
                    z[rr, cc] = min(float(z[rr, cc]), max(0.0, along / L) * curb) if along > 0 else 0.0
    return Ground(car, curb, ramps, z)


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
    for i, rp in enumerate(g.ramps):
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


def _surface_polys(g: Ground):
    polys = []
    for mask, zz in ((g.car, 0.0), (~g.car, g.curb)):
        for c0, r0, c1, r1 in rectangles(mask):
            xa, xb, ya, yb = X0 + c0 * RES, X0 + c1 * RES, Y1 - r1 * RES, Y1 - r0 * RES
            polys.append([(xa, ya, zz), (xb, ya, zz), (xb, yb, zz), (xa, yb, zz)])
    for rp in g.ramps:
        (bx, by), (ux, uy), L, wr = rp["bottom"], rp["uphill"], rp["length_m"], rp["surface_width_m"]
        nx, ny = -uy * wr / 2, ux * wr / 2
        tx, ty = bx + ux * L, by + uy * L
        e = 0.004
        polys.append([(bx - nx, by - ny, e), (tx - nx, ty - ny, g.curb + e), (tx + nx, ty + ny, g.curb + e), (bx + nx, by + ny, e)])
        # level landing above the ramp, as in the collision mesh: without it the cameras and ToF sensors see a
        # 15 cm pit wherever a 0.5 m cell was cut a little past the top of the ramp
        lx, ly = tx + ux * 0.8, ty + uy * 0.8
        polys.append([(tx - nx, ty - ny, g.curb + e), (lx - nx, ly - ny, g.curb + e), (lx + nx, ly + ny, g.curb + e), (tx + nx, ty + ny, g.curb + e)])
    return polys


def _curb_walls(g: Ground, o: Obj, both_sides):
    """Vertical faces wherever a raised cell touches a car cell."""
    raised = ~g.car

    def wall(xa, ya, xb, yb, normal):
        # counter-clockwise seen from the car side, so the face normal points out of the raised ground: the
        # collision detector pushes along that normal (with the wrong winding the cart is pulled through)
        if (yb - ya) * normal[0] - (xb - xa) * normal[1] < 0:
            xa, ya, xb, yb = xb, yb, xa, ya
        quad = [(xa, ya, 0.0), (xb, yb, 0.0), (xb, yb, g.curb), (xa, ya, g.curb)]
        o.tri(quad, [(0, 0)] * 4, normal)
        if both_sides:
            o.tri(quad[::-1], [(0, 0)] * 4, (-normal[0], -normal[1], 0))
    for r in range(1, H):                                    # edges between row r-1 (north) and row r (south)
        d = raised[r - 1].astype(np.int8) - raised[r].astype(np.int8)
        for sign in (1, -1):
            for c0, c1 in _runs(d == sign):
                wall(X0 + c0 * RES, Y1 - r * RES, X0 + c1 * RES, Y1 - r * RES, (0, -sign, 0))
    for c in range(1, W):
        d = raised[:, c - 1].astype(np.int8) - raised[:, c].astype(np.int8)
        for sign in (1, -1):
            for r0, r1 in _runs(d == sign):
                wall(X0 + c * RES, Y1 - r0 * RES, X0 + c * RES, Y1 - r1 * RES, (sign, 0, 0))


def write_collision_mesh(g: Ground, path: Path, solid_trees=(), max_edge=40.0):
    """Everything above road level as one triangle mesh: tops of the raised ground, curb faces, ramps and
    the trunks of the trees near walkways. One collision shape instead of about 4,000 boxes: measured on this
    world, DART steps 30 times slower with the boxes (every shape costs time on every step)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    o = Obj()
    for c0, r0, c1, r1 in rectangles(~g.car):
        xa, xb, ya, yb = X0 + c0 * RES, X0 + c1 * RES, Y1 - r1 * RES, Y1 - r0 * RES
        nx, ny = max(1, math.ceil((xb - xa) / max_edge)), max(1, math.ceil((yb - ya) / max_edge))
        for i in range(nx):                                  # no triangle longer than max_edge
            for j in range(ny):
                x_0, x_1 = xa + (xb - xa) * i / nx, xa + (xb - xa) * (i + 1) / nx
                y_0, y_1 = ya + (yb - ya) * j / ny, ya + (yb - ya) * (j + 1) / ny
                o.tri([(x_0, y_0, g.curb), (x_1, y_0, g.curb), (x_1, y_1, g.curb), (x_0, y_1, g.curb)], [(0, 0)] * 4, (0, 0, 1))
    for rp in g.ramps:
        (bx, by), (ux, uy), L, wr = rp["bottom"], rp["uphill"], rp["length_m"], rp["surface_width_m"]
        nx, ny = -uy * wr / 2, ux * wr / 2
        tx, ty = bx + ux * L, by + uy * L
        lx, ly = tx + ux * 0.8, ty + uy * 0.8                # level landing: no gap to the raised ground
        o.tri([(bx - nx, by - ny, 0.0), (tx - nx, ty - ny, g.curb), (tx + nx, ty + ny, g.curb), (bx + nx, by + ny, 0.0)],
              [(0, 0)] * 4, (0, 0, 1))
        o.tri([(tx - nx, ty - ny, g.curb), (lx - nx, ly - ny, g.curb), (lx + nx, ly + ny, g.curb), (tx + nx, ty + ny, g.curb)],
              [(0, 0)] * 4, (0, 0, 1))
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


def write_ground_meshes(g: Ground, trees, out_dir: Path, photos):
    """photos: [(obj name, (x0, x1, y0, y1) of the picture in metres, clip?)]."""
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
    _curb_walls(g, o, both_sides=True)
    o.write(out_dir / "curbs.obj", "GENERATED: curb faces between car surfaces and the raised ground")
    # detectable warning strips at the foot of each ramp (0.61 m = 24 in deep, full width)
    o = Obj()
    for rp in g.ramps:
        (bx, by), (ux, uy), L, wr = rp["bottom"], rp["uphill"], rp["length_m"], rp["width_m"]
        nx, ny = -uy * (wr - 0.6) / 2, ux * (wr - 0.6) / 2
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
    crowns.write(out_dir / "crowns.obj", "GENERATED: tree crowns (height and width from lidar)")


def load_trees(extra, walk_lines, buildings, g: Ground, inside):
    spec = extra["ground"]
    rows = json.loads((SRC / spec["trees"]).read_text())["trees"]
    segs = [(a, b) for _, _, pts in walk_lines for a, b in zip(pts[:-1], pts[1:])]
    patches = [sp["pts"] for sp in extra.get("site_patches", [])]
    keep = []
    for x, y, h, cr in rows:
        if g.is_car(x, y) or any(inside(x, y, b["pts"], 1.5) for b in buildings) or any(inside(x, y, p) for p in patches):
            continue
        near = min((_seg_dist(a, b, (x, y)) for a, b in segs), default=1e9)
        if near < 1.6:                                   # a trunk on a walkway that exists today
            continue
        keep.append((x, y, h, cr, near))
    return keep


def _seg_dist(a, b, p):
    L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L2))
    return math.hypot(p[0] - a[0] - t * (b[0] - a[0]), p[1] - a[1] - t * (b[1] - a[1]))


def save_levels(g: Ground, path: Path):
    """Surface height grid for anything that must stand on the ground (pedestrians.py)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, z_mm=np.round(g.z * 1000).astype(np.uint8), x0=X0, y1=Y1, res=RES)
