"""Hollow a building: its floor plan, the wall along each edge of it, and the slabs."""
from __future__ import annotations

import math

import numpy as np
from geo2d import point_in_ring
from truth_layer.geometry import area2d, clean_ring, clip_convex, cross, seg_dist, sub, triangulate, unit
from truth_layer.soup import TriList

WALL_T = 0.30                 # m, exterior wall thickness (task: 0.30)
ROOF_T = 0.30                 # m, roof slab thickness, top at the building height (task: 0.30)


class PolyRegion:
    """A building floor plan that is one simple polygon."""

    def __init__(self, ring):
        self.ring = clean_ring(ring)
        self._tris = triangulate(self.ring)

    def loops(self):
        return [self.ring]

    def area(self):
        return area2d(self.ring)

    def contains(self, x, y):
        return point_in_ring(x, y, self.ring)

    def slab(self, out: TriList, z0, z1):
        out.prism(self.ring, z0, z1, self._tris)


class GridRegion:
    """A floor plan that is a union of rectangles on one grid (the buildings campus_buildings.decompose built)."""

    def __init__(self, xs, ys, cover):
        self.xs, self.ys, self.cover = xs, ys, cover

    @staticmethod
    def from_rects(xs, ys, rects):
        cover = np.zeros((len(ys) - 1, len(xs) - 1), bool)
        for x0, y0, x1, y1 in rects:
            for j in range(len(ys) - 1):
                cy = (ys[j] + ys[j + 1]) / 2
                if not y0 < cy < y1:
                    continue
                for i in range(len(xs) - 1):
                    if x0 < (xs[i] + xs[i + 1]) / 2 < x1:
                        cover[j, i] = True
        return GridRegion(xs, ys, cover)

    def minus(self, other):
        return GridRegion(self.xs, self.ys, self.cover & ~other.cover)

    def within(self, other) -> bool:
        return not (self.cover & ~other.cover).any()

    def area(self):
        return float(sum((self.xs[i + 1] - self.xs[i]) * (self.ys[j + 1] - self.ys[j])
                         for j, i in np.argwhere(self.cover).tolist()))

    def contains(self, x, y):
        i, j = int(np.searchsorted(self.xs, x)) - 1, int(np.searchsorted(self.ys, y)) - 1
        return 0 <= j < self.cover.shape[0] and 0 <= i < self.cover.shape[1] and bool(self.cover[j, i])

    def _edges(self):
        """Boundary edges between grid nodes (i, j), the solid on their left."""
        c, (ny, nx) = self.cover, self.cover.shape

        def on(j: int, i: int) -> bool:
            return 0 <= j < ny and 0 <= i < nx and c[j, i]
        for j, i in np.argwhere(c).tolist():
            if not on(j - 1, i):
                yield (i, j), (i + 1, j)
            if not on(j, i + 1):
                yield (i + 1, j), (i + 1, j + 1)
            if not on(j + 1, i):
                yield (i + 1, j + 1), (i, j + 1)
            if not on(j, i - 1):
                yield (i, j + 1), (i, j)

    def loops(self):
        nxt = {}
        for a, b in self._edges():
            if a in nxt:
                raise NotImplementedError("two parts of a floor plan touch at one corner only")
            nxt[a] = b
        loops = []
        while nxt:
            start = next(iter(nxt))
            ring, cur = [], start
            while True:
                ring.append(cur)
                cur = nxt.pop(cur)
                if cur == start:
                    break
            pts = [(self.xs[i], self.ys[j]) for i, j in ring]
            pts = [q for k, q in enumerate(pts) if abs(cross(pts[k - 1], q, pts[(k + 1) % len(pts)])) > 1e-12]
            loops.append(pts)
        return sorted(loops, key=lambda p: -area2d(p))          # outline first (positive area), then holes

    def slab(self, out: TriList, z0, z1):
        """One closed solid: a top and a bottom per grid cell (so cells share corners), sides on the boundary."""
        if z1 - z0 <= 1e-9:
            return
        xs, ys = self.xs, self.ys
        for j, i in np.argwhere(self.cover).tolist():
            a, b, c, d = (xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])
            out.quad((*a, z1), (*b, z1), (*c, z1), (*d, z1))
            out.quad((*a, z0), (*d, z0), (*c, z0), (*b, z0))
        for (i0, j0), (i1, j1) in self._edges():
            a, b = (xs[i0], ys[j0]), (xs[i1], ys[j1])
            out.quad((*a, z0), (*b, z0), (*b, z1), (*a, z1))


def wall_edges(loops, t) -> tuple:
    """One wall per outline edge: [{loop, k, a, b, plan, s_lo, s_hi, n_out}], and why the offset is not clean ([] if it is).
    plan: the wall's footprint, counter-clockwise: a, b, then the mitre points on the inside. s_lo..s_hi: the
    stretch of a->b (metres from a) where the wall is a plain rectangle t deep, the only place a door can go."""
    walls, problems, inner = [], [], []
    for li, loop in enumerate(loops):
        n = len(loop)
        M = []
        for i in range(n):
            d1, d2 = unit(sub(loop[i], loop[i - 1])), unit(sub(loop[(i + 1) % n], loop[i]))
            n1, n2 = (-d1[1], d1[0]), (-d2[1], d2[0])
            den = 1.0 + n1[0] * n2[0] + n1[1] * n2[1]
            if den < 0.05:
                raise ValueError(f"outline corner at {loop[i]} turns back on itself: no mitre possible")
            M.append((loop[i][0] + t * (n1[0] + n2[0]) / den, loop[i][1] + t * (n1[1] + n2[1]) / den))
        inner.append(M)
        for k in range(n):
            a, b, Ma, Mb = loop[k], loop[(k + 1) % n], M[k], M[(k + 1) % n]
            d = unit(sub(b, a))
            L = math.dist(a, b)
            sa, sb = (Ma[0] - a[0]) * d[0] + (Ma[1] - a[1]) * d[1], (Mb[0] - a[0]) * d[0] + (Mb[1] - a[1]) * d[1]
            if sb - sa > 1e-6:
                plan = [a, b, Mb, Ma]
            else:                              # the inner edge does not survive the offset: the two mitres cross
                den = (Ma[0] - a[0]) * (Mb[1] - b[1]) - (Ma[1] - a[1]) * (Mb[0] - b[0])
                f = ((b[0] - a[0]) * (Mb[1] - b[1]) - (b[1] - a[1]) * (Mb[0] - b[0])) / den
                plan = [a, b, (a[0] + f * (Ma[0] - a[0]), a[1] + f * (Ma[1] - a[1]))]
                problems.append(f"edge {L:.2f} m long at ({a[0]:.1f}, {a[1]:.1f}) is too short for a {t} m inward offset")
            walls.append({"loop": li, "k": k, "a": a, "b": b, "plan": plan, "d": d, "L": L,
                          "s_lo": max(0.0, sa), "s_hi": min(L, sb), "n_out": (d[1], -d[0])})
    edges = [(lp[i], lp[(i + 1) % len(lp)]) for lp in loops for i in range(len(lp))]
    near = 0
    for M in inner:                            # two walls closer than 2 t: an inside corner nearer than t to another wall
        for m in M:
            if min(seg_dist(a, b, m)[0] for a, b in edges) < t - 1e-6:
                near += 1
    if near:
        problems.append(f"{near} inside corners lie closer than {t} m to another wall (walls less than {2 * t} m apart)")
    return walls, problems


def build_walls(out: TriList, walls, z0, z1, doors_by_edge=None):
    """Wall prisms between z0 and z1. doors_by_edge: {(loop, k): [(s0, s1, z_top)]}: openings from z0 to z_top."""
    for w in walls:
        cuts = sorted((doors_by_edge or {}).get((w["loop"], w["k"]), []))
        rest = w["plan"]
        for s0, s1, ztop in cuts:
            out.prism(clip_convex(rest, w["a"], w["d"], True, s0), z0, z1)
            mid = clip_convex(clip_convex(rest, w["a"], w["d"], False, s0), w["a"], w["d"], True, s1)
            out.prism(mid, ztop, z1)                                   # the lintel
            rest = clip_convex(rest, w["a"], w["d"], False, s1)
        out.prism(rest, z0, z1)
