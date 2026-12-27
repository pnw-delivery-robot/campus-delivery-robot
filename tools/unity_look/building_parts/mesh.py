"""Triangles per material, and the boxes and cylinders made of them."""
from __future__ import annotations

import math

import numpy as np
import unity_export as ue


def v3(x):
    return np.asarray(x, dtype=np.float64)


class Mesh:
    """Triangles per material in the campus frame (e, n, u), each corner with a normal and a UV."""

    def __init__(self):
        self.t = {}                      # material -> [P(3,3), N(3,), UV(3,2)]

    def tri(self, mat, p, n, uv):
        self.t.setdefault(mat, []).append((np.array(p, float), np.array(n, float), np.array(uv, float)))

    def quad(self, mat, p0, p1, p2, p3, n, uv=None):
        """p0..p3 counter-clockwise seen from where n points to."""
        if uv is None:
            uv = [(0, 0)] * 4
        self.tri(mat, (p0, p1, p2), n, (uv[0], uv[1], uv[2]))
        self.tri(mat, (p0, p2, p3), n, (uv[0], uv[2], uv[3]))

    def add(self, other):
        for k, v in other.t.items():
            self.t.setdefault(k, []).extend(v)

    def ntri(self):
        return sum(len(v) for v in self.t.values())

    def soups(self):
        out = {}
        for mat, tris in self.t.items():
            if not tris:
                continue
            P = np.array([t[0] for t in tris])
            N = np.repeat(np.array([t[1] for t in tris])[:, None, :], 3, axis=1)
            UV = np.array([t[2] for t in tris])
            s, _, _ = ue.fix_winding(ue.Soup(P, N, UV))
            out[mat] = s
        return out


def box_mesh(m: Mesh, mat, c, half, R=None, tile=(1.0, 1.0), faces="all"):
    """A box centred at c (e, n, u) with half sizes; R a 3x3 rotation (campus). UVs in metres / tile."""
    R = np.eye(3) if R is None else R
    hx, hy, hz = half
    corners = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                corners[(sx, sy, sz)] = v3(c) + R @ v3((sx * hx, sy * hy, sz * hz))
    spec = [((1, 0, 0), [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)], (hy, hz)),
            ((-1, 0, 0), [(-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)], (hy, hz)),
            ((0, 1, 0), [(1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)], (hx, hz)),
            ((0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)], (hx, hz)),
            ((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], (hx, hy)),
            ((0, 0, -1), [(-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1)], (hx, hy))]
    for nrm, cs, (a, b) in spec:
        if faces != "all" and nrm not in faces:
            continue
        uvs = [(0, 0), (2 * a / tile[0], 0), (2 * a / tile[0], 2 * b / tile[1]), (0, 2 * b / tile[1])]
        p0, p1, p2, p3 = (corners[k] for k in cs)
        m.quad(mat, p0, p1, p2, p3, R @ v3(nrm), uvs)


def cylinder_mesh(m: Mesh, mat, c, r, h, seg=16, tile=(1.0, 1.0)):
    c = v3(c)
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        p0 = c + v3((r * math.cos(a0), r * math.sin(a0), -h / 2))
        p1 = c + v3((r * math.cos(a1), r * math.sin(a1), -h / 2))
        p2, p3 = p1 + v3((0, 0, h)), p0 + v3((0, 0, h))
        am = (a0 + a1) / 2
        u0, u1 = r * a0 / tile[0], r * a1 / tile[0]
        m.quad(mat, p0, p1, p2, p3, (math.cos(am), math.sin(am), 0), [(u0, 0), (u1, 0), (u1, h / tile[1]), (u0, h / tile[1])])
        top = c + v3((0, 0, h / 2))
        m.tri(mat, (top, p3, p2), (0, 0, 1), ((0, 0), (0, 0), (0, 0)))
