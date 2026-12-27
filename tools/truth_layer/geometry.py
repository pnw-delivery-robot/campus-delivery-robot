"""Points, rings and polygons in the plane, in metres."""
from __future__ import annotations

import math


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def unit(v):
    L = math.hypot(v[0], v[1])
    return (v[0] / L, v[1] / L)


def cross(o, a, b):
    return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])


def area2d(poly) -> float:
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))


def clean_ring(pts, eps=1e-6) -> list:
    """Counter-clockwise ring without a repeated closing point, repeated points or exactly straight corners."""
    p = [(float(x), float(y)) for x, y in pts]
    if len(p) > 1 and math.dist(p[0], p[-1]) < eps:
        p = p[:-1]
    out = []
    for q in p:
        if not out or math.dist(out[-1], q) >= eps:
            out.append(q)
    if area2d(out) < 0:
        out.reverse()
    return [q for i, q in enumerate(out) if abs(cross(out[i - 1], q, out[(i + 1) % len(out)])) > 1e-9]


def seg_dist(a, b, p):
    """(distance from p to segment a-b, parameter along a->b in metres, length)."""
    L = math.dist(a, b)
    if L < 1e-12:
        return math.dist(a, p), 0.0, 0.0
    s = ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L
    sc = max(0.0, min(L, s))
    return math.dist(p, (a[0] + (b[0] - a[0]) * sc / L, a[1] + (b[1] - a[1]) * sc / L)), s, L


def triangulate(poly) -> list:
    """Ear clipping of a simple counter-clockwise polygon: [(i, j, k)] into poly. The areas are checked."""
    def run(strict):
        idx, tris = list(range(len(poly))), []
        while len(idx) > 3:
            m = len(idx)
            for k in range(m):
                i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % m]
                a, b, c = poly[i0], poly[i1], poly[i2]
                cr = cross(a, b, c)
                if abs(cr) <= 1e-10:                 # a straight corner: drop it, no triangle
                    idx.pop(k)
                    break
                if cr < 0:
                    continue
                lim = 1e-10 if strict else -1e-10
                blocked = False
                for j in idx:
                    if j in (i0, i1, i2):
                        continue
                    p = poly[j]
                    if cross(a, b, p) > lim and cross(b, c, p) > lim and cross(c, a, p) > lim:
                        blocked = True
                        break
                if not blocked:
                    tris.append((i0, i1, i2))
                    idx.pop(k)
                    break
            else:
                return None
        if abs(cross(poly[idx[0]], poly[idx[1]], poly[idx[2]])) > 1e-10:
            tris.append(tuple(idx))
        return tris
    for strict in (False, True):       # first: a corner on an ear's edge blocks it; if that finds no ear, only inside
        tris = run(strict)
        if tris is not None:
            got = sum(0.5 * cross(poly[i], poly[j], poly[k]) for i, j, k in tris)
            if abs(got - area2d(poly)) < 1e-6 * max(1.0, area2d(poly)):
                return tris
    raise ValueError("could not triangulate an outline (is it self-intersecting?)")


def clip_convex(poly, origin, direction, keep_below, s):
    """Clip a convex polygon to the points whose distance along `direction` from `origin` is <= s (or >= s)."""
    def val(p):
        return (p[0] - origin[0]) * direction[0] + (p[1] - origin[1]) * direction[1] - s
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        va, vb = val(a), val(b)
        ia, ib = (va <= 1e-12, vb <= 1e-12) if keep_below else (va >= -1e-12, vb >= -1e-12)
        if ia:
            out.append(a)
        if ia != ib and abs(va - vb) > 1e-15:
            f = va / (va - vb)
            out.append((a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])))
    res = []
    for q in out:
        if not res or math.dist(res[-1], q) > 1e-9:
            res.append(q)
    if len(res) > 1 and math.dist(res[0], res[-1]) <= 1e-9:
        res.pop()
    return res if len(res) >= 3 and abs(area2d(res)) > 1e-9 else []
