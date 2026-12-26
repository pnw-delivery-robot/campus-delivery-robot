"""The building fronts' thin panels and the floor pads: keep the parts that are in open air, and open the doors."""
from __future__ import annotations

import math

import numpy as np
from truth_layer.sdf import Shape
from truth_layer.shells import GridRegion
from truth_layer.soup import Soup, TriList


class Quad:
    """An upright rectangle written as the triangles (0 1 2) (0 2 3) at index q of a soup."""

    def __init__(self, s: Soup, q: int):
        self.v0, self.v1, self.v3 = s.P[q, 0], s.P[q, 1], s.P[q + 1, 2]
        self.length, self.z0, self.z1 = math.dist(self.v0[:2], self.v1[:2]), self.v0[2], self.v3[2]
        self.is_quad = np.allclose(s.P[q, 0], s.P[q + 1, 0]) and np.allclose(s.P[q, 2], s.P[q + 1, 1])
        self.is_upright = self.length >= 1e-6 and self.z1 - self.z0 >= 1e-6 and abs(self.v1[2] - self.v0[2]) <= 1e-6
        self.normal = s.N[q, 0]
        self.uv = (np.zeros(2),) * 3 if s.UV is None else (s.UV[q, 0], s.UV[q, 1], s.UV[q + 1, 2])
        self.along = (self.v1[:2] - self.v0[:2]) / self.length if self.is_upright else np.zeros(2)

    def at(self, t: float, z: float) -> tuple:
        """The point t metres along the bottom edge at height z, and its place in the picture."""
        uv0, uv1, uv3 = self.uv
        return (np.array([self.v0[0] + self.along[0] * t, self.v0[1] + self.along[1] * t, z]),
                uv0 + (uv1 - uv0) * t / self.length + (uv3 - uv0) * (z - self.z0) / (self.z1 - self.z0))

    def piece(self, t0: float, t1: float, z0: float, z1: float) -> tuple[list, list, list]:
        """The part from t0 to t1 and z0 to z1 as two triangles: (points, normals, picture places)."""
        c4 = [self.at(t0, z0), self.at(t1, z0), self.at(t1, z1), self.at(t0, z1)]
        tris = ((0, 1, 2), (0, 2, 3))
        return [[c4[k][0] for k in tri] for tri in tris], [[self.normal] * 3 for _ in tris], [[c4[k][1] for k in tri] for tri in tris]


def _opening_in(quad: Quad, opening: tuple) -> tuple | None:
    """Where a door opening falls on a panel, (t0, t1, z0, z1), or None if it is on another wall or beside the panel."""
    c, n_out, hw, z0, z1 = opening
    v0, et, n = quad.v0, quad.along, quad.normal
    if n[0] * n_out[0] + n[1] * n_out[1] < 0.99:
        return None
    if not -0.01 <= (v0[0] - c[0]) * n_out[0] + (v0[1] - c[1]) * n_out[1] <= 0.10:
        return None
    tc = (c[0] - v0[0]) * et[0] + (c[1] - v0[1]) * et[1]
    ta, tb, za, zb = max(0.0, tc - hw), min(quad.length, tc + hw), max(quad.z0, z0), min(quad.z1, z1)
    return (ta, tb, za, zb) if tb - ta >= 1e-6 and zb - za >= 1e-6 else None


def _around(quad: Quad, hole: tuple) -> list:
    """The up to eight pieces of a panel around a hole in it: [(t0, t1, z0, z1)]."""
    ta, tb, za, zb = hole
    ts, zs = [0.0, ta, tb, quad.length], [quad.z0, za, zb, quad.z1]
    return [(ts[i], ts[i + 1], zs[j], zs[j + 1]) for i in range(3) for j in range(3)
            if (i, j) != (1, 1) and ts[i + 1] - ts[i] >= 1e-6 and zs[j + 1] - zs[j] >= 1e-6]


def cut_facade_doors(s: Soup, openings) -> tuple:
    """Take the door openings out of the building-front panels (thin quads just outside the walls).
    openings: [(centre (e, n) on the wall face, outward normal, half width, z0, z1)]. Returns (soup, quads cut)."""
    if not len(s) or not openings or len(s) % 2:
        return s, 0
    P, N, UV = s.P, s.N, s.UV
    keep = np.ones(len(P), bool)
    addP, addN, addUV, cut = [], [], [], 0
    for q in range(0, len(P), 2):
        quad = Quad(s, q)
        if not (quad.is_quad and quad.is_upright):
            continue
        hole = next((h for h in (_opening_in(quad, o) for o in openings) if h), None)
        if hole is None:
            continue
        keep[q] = keep[q + 1] = False
        cut += 1
        for t0, t1, z0, z1 in _around(quad, hole):
            for acc, new in zip((addP, addN, addUV), quad.piece(t0, t1, z0, z1), strict=True):
                acc += new
    if not cut:
        return s, 0
    parts = [Soup(P[keep], N[keep], None if UV is None else UV[keep]), Soup(addP, addN, addUV if UV is not None else None)]
    # again on what is left: two doors in one panel (each quad above is cut for one opening only)
    out, more = cut_facade_doors(Soup.join(parts), openings)
    return out, cut + more


def _segment_cuts(a, b, loops) -> list:
    """Parameters (metres from a) where segment a-b crosses an edge of the loops."""
    L = math.dist(a, b)
    dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    ts = []
    for lp in loops:
        for p, q in zip(lp, lp[1:] + lp[:1]):
            ex, ey = q[0] - p[0], q[1] - p[1]
            den = dx * ey - dy * ex
            if abs(den) < 1e-12:
                continue                                       # parallel: the midpoints decide
            wx, wy = p[0] - a[0], p[1] - a[1]
            t = (wx * ey - wy * ex) / den
            u = (wx * dy - wy * dx) / den
            if -1e-9 <= u <= 1 + 1e-9 and 0.0 < t < L:
                ts.append(t)
    return ts


def _stretches_inside(quad: Quad, regions: list, loops_of: dict) -> list:
    """[(place in `regions`, t0, t1)]: the stretches of a panel's bottom edge that lie inside a storey outline."""
    (ax, ay), (bx, by), L = quad.v0[:2].tolist(), quad.v1[:2].tolist(), quad.length
    found = []
    for i, reg in enumerate(regions):
        if id(reg) not in loops_of:
            loops_of[id(reg)] = reg.loops()
        ts = sorted({0.0, L, *_segment_cuts((ax, ay), (bx, by), loops_of[id(reg)])})
        for t0, t1 in zip(ts[:-1], ts[1:]):
            tm = (t0 + t1) / 2
            if t1 - t0 > 1e-9 and reg.contains(ax + (bx - ax) * tm / L, ay + (by - ay) * tm / L):
                found.append((i, t0, t1))
    return found


def _what_is_left(length: float, taken: list) -> list:
    """The stretches of 0 to `length` that no (t0, t1) in `taken` covers."""
    left, t = [], 0.0
    for t0, t1 in sorted(taken):
        if t0 > t + 1e-9:
            left.append((t, t0))
        t = max(t, t1)
    if t < length - 1e-9:
        left.append((t, length))
    return [(t0, t1) for t0, t1 in left if t1 - t0 > 1e-6]


def _beside(quad: Quad, e: dict) -> bool:
    (x0, x1), (y0, y1) = (sorted((float(quad.v0[i]), float(quad.v1[i]))) for i in (0, 1))
    bx0, by0, bx1, by1 = e["bbox"]
    return (bx0 - 0.01 <= x1 and x0 <= bx1 + 0.01 and by0 - 0.01 <= y1 and y0 <= by1 + 0.01
            and quad.z0 < e["zb"][-1] and quad.z1 > e["zb"][0])


def _open_pieces(quad: Quad, envelopes: list, loops_of: dict, by_building: dict) -> list | None:
    """The pieces of a panel in open air, [(t0, t1, z0, z1)], or None if that is all of it. Adds to by_building."""
    near = [e for e in envelopes if _beside(quad, e)]
    zs = sorted({quad.z0, quad.z1} | {z for e in near for z in e["zb"] if quad.z0 < z < quad.z1})
    pieces, changed = [], False
    for za, zc in zip(zs[:-1], zs[1:]):
        zm = (za + zc) / 2
        here = [(e["id"], reg) for e in near for reg, lo, hi in zip(e["regions"], e["zb"][:-1], e["zb"][1:]) if lo <= zm < hi]
        inside = _stretches_inside(quad, [reg for _, reg in here], loops_of)
        for i, t0, t1 in inside:
            by_building[here[i][0]] = by_building.get(here[i][0], 0.0) + (t1 - t0) * (zc - za)
        left = _what_is_left(quad.length, [(t0, t1) for _, t0, t1 in inside])
        changed |= left != [(0.0, quad.length)]
        pieces += [(t0, t1, za, zc) for t0, t1 in left]
    return pieces if changed else None


def clip_to_open_air(s: Soup, envelopes) -> tuple:
    """Keep only the parts of the front panels (vertical rectangles written as (0 1 2) (0 2 3)) that lie in open
    air: outside the storey outline, at the panel's height, of every building. envelopes: [{"zb": [0, z1, ..., h],
    "regions": [region per storey], "bbox": (x0, y0, x1, y1)}]; storey k covers zb[k] <= u < zb[k + 1].
    Returns (soup, {"quads": n, "quads_changed": n, "area_m2": before, "area_removed_m2": removed,
    "by_building": {id: m2 removed inside that building's outline}})."""
    stats = {"quads": len(s) // 2, "quads_changed": 0, "area_m2": 0.0, "area_removed_m2": 0.0, "by_building": {}}
    if not len(s) or len(s) % 2:
        if len(s):
            raise ValueError("front panels are not quads")
        return s, stats
    P, N, UV = s.P, s.N, s.UV
    loops_of = {}
    keepP, keepN, keepUV = [], [], []
    for q in range(0, len(P), 2):
        quad = Quad(s, q)
        if not (quad.is_quad and quad.is_upright and np.allclose(quad.v3[:2], quad.v0[:2])):
            raise ValueError(f"front panel {q // 2} is not a vertical rectangle")
        area = quad.length * (quad.z1 - quad.z0)
        stats["area_m2"] += area
        pieces = _open_pieces(quad, envelopes, loops_of, stats["by_building"])
        if pieces is None:                                    # untouched: the quad as it was
            keepP += [P[q], P[q + 1]]
            keepN += [N[q], N[q + 1]]
            if UV is not None:
                keepUV += [UV[q], UV[q + 1]]
            continue
        stats["quads_changed"] += 1
        stats["area_removed_m2"] += area - sum((t1 - t0) * (zc - za) for t0, t1, za, zc in pieces)
        for t0, t1, za, zc in pieces:
            for acc, new in zip((keepP, keepN, keepUV), quad.piece(t0, t1, za, zc), strict=True):
                acc += new
    return Soup(keepP, keepN, keepUV if UV is not None else None), stats


def clip_pad(s: Shape, ground, envelope_name: str) -> Soup | None:
    """A floor pad (an unturned box that the generator lays under an open ground floor) without the part that
    lies inside the ground-floor outline `ground`, where it would sit at the shell floor's own height."""
    if s.geom["type"] != "box" or not np.allclose(s.T[:3, :3], np.eye(3)):
        raise NotImplementedError(f"{envelope_name}/{s.name}: a floor pad that is not an unturned box")
    (cx, cy, cz), (sx, sy, sz) = s.T[:3, 3], s.geom["size"]
    x0, x1, y0, y1 = cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2
    if not isinstance(ground, GridRegion):
        if any(ground.contains(x, y) for x in np.linspace(x0, x1, 9)[1:-1] for y in np.linspace(y0, y1, 9)[1:-1]):
            raise NotImplementedError(f"{envelope_name}/{s.name}: a floor pad over a polygon ground floor")
        return None
    xs = sorted({round(v, 6) for v in list(ground.xs) + [x0, x1]})
    ys = sorted({round(v, 6) for v in list(ground.ys) + [y0, y1]})
    cover = np.zeros((len(ys) - 1, len(xs) - 1), bool)
    for j in range(len(ys) - 1):
        my = (ys[j] + ys[j + 1]) / 2
        for i in range(len(xs) - 1):
            mx = (xs[i] + xs[i + 1]) / 2
            cover[j, i] = x0 < mx < x1 and y0 < my < y1 and not ground.contains(mx, my)
    if cover.sum() == ((np.array(xs[1:]) > x0) & (np.array(xs[:-1]) < x1)).sum() * ((np.array(ys[1:]) > y0) & (np.array(ys[:-1]) < y1)).sum():
        return None                                           # nothing of it inside: keep the box as it is
    t = TriList()
    GridRegion(np.array(xs), np.array(ys), cover).slab(t, cz - sz / 2, cz + sz / 2)
    return t.soup()
