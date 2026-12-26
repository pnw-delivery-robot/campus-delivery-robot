"""Triangles: loose corners in the campus frame, the simple solids made of them, and the OBJ reader."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from truth_layer.geometry import clean_ring, triangulate

CYL_SEGMENTS = 24             # sides of an exported cylinder (inscribed: corners at the SDF radius)


class Soup:
    """Triangles as loose corners in the campus frame: P (n, 3, 3), N (n, 3, 3), UV (n, 3, 2) or None."""

    def __init__(self, P=None, N=None, UV=None):
        self.P = np.zeros((0, 3, 3)) if P is None else np.asarray(P, dtype=np.float64).reshape(-1, 3, 3)
        self.N = flat_normals(self.P) if N is None else np.asarray(N, dtype=np.float64).reshape(-1, 3, 3)
        self.UV = None if UV is None else np.asarray(UV, dtype=np.float64).reshape(-1, 3, 2)

    def __len__(self):
        return len(self.P)

    def transformed(self, T):
        R = T[:3, :3]
        return Soup(self.P @ R.T + T[:3, 3], self.N @ R.T, self.UV)

    @staticmethod
    def join(soups):
        soups = [s for s in soups if len(s)]
        if not soups:
            return Soup()
        uv = None
        if any(s.UV is not None for s in soups):
            uv = np.concatenate([s.UV if s.UV is not None else np.zeros((len(s), 3, 2)) for s in soups])
        return Soup(np.concatenate([s.P for s in soups]), np.concatenate([s.N for s in soups]), uv)


def flat_normals(P):
    g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    L = np.linalg.norm(g, axis=1, keepdims=True)
    g = np.divide(g, L, out=np.zeros_like(g), where=L > 0)
    return np.repeat(g[:, None, :], 3, axis=1)


def subdivide_long(s: Soup, max_edge: float = 100.0) -> Soup:
    """Split every triangle at the midpoint of its longest edge until no edge is longer than max_edge (metres).
    PhysX warns about a collision mesh with triangles over 500 units across ("can impact simulation and query
    stability", Unity 6000.3 console); the road-level plane was two triangles 1720 m across. Flat triangles only
    gain vertices on their own plane, so heights and the surface stay exactly as they were."""
    P, N = s.P, s.N
    UV = s.UV
    while len(P):
        e = np.stack([np.linalg.norm(P[:, 1] - P[:, 0], axis=1), np.linalg.norm(P[:, 2] - P[:, 1], axis=1),
                      np.linalg.norm(P[:, 0] - P[:, 2], axis=1)], axis=1)
        long_ = e.max(axis=1) > max_edge
        if not long_.any():
            break
        k = e[long_].argmax(axis=1)                      # edge k runs from corner k to corner (k + 1) % 3
        r = np.arange(long_.sum())
        a, b, c = k, (k + 1) % 3, (k + 2) % 3
        parts = []
        for X in (P, N) if UV is None else (P, N, UV):
            Xl = X[long_]
            m = (Xl[r, a] + Xl[r, b]) / 2
            t1 = np.stack([Xl[r, a], m, Xl[r, c]], axis=1)
            t2 = np.stack([m, Xl[r, b], Xl[r, c]], axis=1)
            parts.append(np.concatenate([X[~long_], t1, t2]))
        P, N, UV = parts[0], parts[1], None if UV is None else parts[2]
    return Soup(P, N, UV)


def fix_winding(s: Soup) -> tuple:
    """Make every triangle counter-clockwise seen from the side its normals point to; drop zero-area ones.
    Returns (soup, flipped, dropped)."""
    if not len(s):
        return s, 0, 0
    g = np.cross(s.P[:, 1] - s.P[:, 0], s.P[:, 2] - s.P[:, 0])
    ok = np.linalg.norm(g, axis=1) > 1e-10
    flip = (np.einsum("ij,ij->i", g, s.N.sum(axis=1)) < 0) & ok
    P, N, UV = s.P.copy(), s.N.copy(), None if s.UV is None else s.UV.copy()
    for A in (P, N) + (() if UV is None else (UV,)):
        A[flip] = A[flip][:, [0, 2, 1]]
    return Soup(P[ok], N[ok], None if UV is None else UV[ok]), int(flip.sum()), int((~ok).sum())


class TriList:
    """Flat-shaded triangles collected one by one (the shells); corners counter-clockwise seen from outside."""

    def __init__(self):
        self.t = []

    def tri(self, a, b, c):
        self.t.append((a, b, c))

    def quad(self, a, b, c, d):
        self.t.append((a, b, c))
        self.t.append((a, c, d))

    def prism(self, poly, z0, z1, tris=None):
        """A closed prism of a counter-clockwise polygon between z0 and z1."""
        if z1 - z0 <= 1e-9 or len(poly) < 3:
            return
        if tris is None:
            tris = [(0, k, k + 1) for k in range(1, len(poly) - 1)]          # convex: a fan
        for i, j, k in tris:
            a, b, c = poly[i], poly[j], poly[k]
            self.tri((a[0], a[1], z1), (b[0], b[1], z1), (c[0], c[1], z1))
            self.tri((a[0], a[1], z0), (c[0], c[1], z0), (b[0], b[1], z0))
        for a, b in zip(poly, poly[1:] + poly[:1]):
            self.quad((a[0], a[1], z0), (b[0], b[1], z0), (b[0], b[1], z1), (a[0], a[1], z1))

    def soup(self) -> Soup:
        return Soup(np.array(self.t, dtype=np.float64).reshape(-1, 3, 3)) if self.t else Soup()


def box_soup(size) -> Soup:
    hx, hy, hz = (v / 2 for v in size)
    t = TriList()
    t.prism([(-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy)], -hz, hz)
    return t.soup()


def cylinder_soup(radius, length, seg=CYL_SEGMENTS) -> Soup:
    ang = [2 * math.pi * k / seg for k in range(seg)]
    ring = [(radius * math.cos(a), radius * math.sin(a)) for a in ang]
    P, N = [], []
    h = length / 2
    for k in range(seg):
        a, b = ring[k], ring[(k + 1) % seg]
        na, nb = (a[0] / radius, a[1] / radius, 0.0), (b[0] / radius, b[1] / radius, 0.0)
        P += [[(a[0], a[1], -h), (b[0], b[1], -h), (b[0], b[1], h)], [(a[0], a[1], -h), (b[0], b[1], h), (a[0], a[1], h)]]
        N += [[na, nb, nb], [na, nb, na]]
        P += [[(0, 0, h), (a[0], a[1], h), (b[0], b[1], h)], [(0, 0, -h), (b[0], b[1], -h), (a[0], a[1], -h)]]
        N += [[(0, 0, 1)] * 3, [(0, 0, -1)] * 3]
    return Soup(P, N)


def sphere_soup(radius, seg=16, rings=10) -> Soup:
    def pt(i, j):
        th, ph = math.pi * i / rings, 2 * math.pi * j / seg
        return (math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th))
    P, N = [], []
    for i in range(rings):
        for j in range(seg):
            a, b, c, d = pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)
            for tri in ((a, b, c), (a, c, d)):
                if len({tri[0], tri[1], tri[2]}) == 3:
                    P.append([tuple(radius * v for v in q) for q in tri])
                    N.append(list(tri))
    return Soup(P, N)


def polyline_soup(points, height) -> Soup:
    ring = clean_ring(points)
    t = TriList()
    t.prism(ring, 0.0, height, triangulate(ring))
    return t.soup()


def plane_soup(normal, size) -> Soup:
    n = np.asarray(normal, dtype=float)
    n /= np.linalg.norm(n)
    ref = np.array([1.0, 0.0, 0.0]) if abs(n[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    ax = ref - n * (ref @ n)
    ax /= np.linalg.norm(ax)
    ay = np.cross(n, ax)
    hx, hy = size[0] / 2, size[1] / 2
    q = [-hx * ax - hy * ay, hx * ax - hy * ay, hx * ax + hy * ay, -hx * ax + hy * ay]
    return Soup([[q[0], q[1], q[2]], [q[0], q[2], q[3]]], [[n] * 3, [n] * 3])


def _face_corners(f: list[str]) -> np.ndarray:
    """(triangles, 3, 3): the place in v, vt and vn of each corner, 0 where a corner names none; polygons as fans."""
    first = f[0].split()
    uniform = len(first) == 3 and first[0].count("/") == 2 and "//" not in first[0]
    if uniform:                                   # the fast way: every face "a/b/c a/b/c a/b/c"
        flat = " ".join(f).replace("/", " ").split()
        if len(flat) == 9 * len(f):
            return np.array(flat, dtype=np.int64).reshape(-1, 3, 3)
    rows = []
    for line in f:
        corners = []
        for c in line.split():
            p = (c.split("/") + ["", ""])[:3]
            corners.append([int(p[0]), int(p[1]) if p[1] else 0, int(p[2]) if p[2] else 0])
        rows += [[corners[0], corners[k], corners[k + 1]] for k in range(1, len(corners) - 1)]
    return np.array(rows, dtype=np.int64)


def load_obj(path: Path) -> Soup:
    """A Wavefront OBJ as a soup (v, vt, vn and f with v, v/vt, v//vn or v/vt/vn corners; polygons as fans).
    OBJ texture coordinates have v up from the bottom of the picture; glTF's go down from the top, so v is
    turned over here."""
    v, vt, vn, f = [], [], [], []
    with open(path) as fh:
        for line in fh:
            if line.startswith("v "):
                v.append(line[2:])
            elif line.startswith("vt "):
                vt.append(line[3:])
            elif line.startswith("vn "):
                vn.append(line[3:])
            elif line.startswith("f "):
                f.append(line[2:])
    V = np.array(" ".join(v).split(), dtype=np.float64).reshape(len(v), -1)[:, :3]
    VT = np.array(" ".join(vt).split(), dtype=np.float64).reshape(len(vt), -1)[:, :2] if vt else None
    VN = np.array(" ".join(vn).split(), dtype=np.float64).reshape(len(vn), -1)[:, :3] if vn else None
    if not f:
        return Soup()
    idx = _face_corners(f)
    if (idx < 0).any():
        raise ValueError(f"{path}: negative OBJ indices are not handled")
    P = V[idx[:, :, 0] - 1]
    UV = None
    if VT is not None and (idx[:, :, 1] > 0).all():
        UV = VT[idx[:, :, 1] - 1].copy()
        UV[:, :, 1] = 1.0 - UV[:, :, 1]
    N = None
    if VN is not None and (idx[:, :, 2] > 0).all():
        N = VN[idx[:, :, 2] - 1].copy()
        L = np.linalg.norm(N, axis=2, keepdims=True)
        N = np.divide(N, L, out=np.zeros_like(N), where=L > 0)
        bad = (L[:, :, 0] == 0).any(axis=1)
        if bad.any():
            N[bad] = flat_normals(P[bad])
    return Soup(P, N, UV)
