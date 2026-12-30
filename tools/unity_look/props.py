#!/usr/bin/env python3
"""The props layer of the Unity campus: street furniture and parked cars, as low-poly models with colliders.

    python tools/unity_look/props.py --truth unity/com.pnw.campus-sim/Campus --from build/campus \
        --out unity/com.pnw.campus-sim/Campus [--kit /tmp/props_kit.glb] [--stalls-json PATH]

Writes campus_props.glb and campus_props_manifest.json (the contract is docs/unity/layers.md). The layer replaces
the truth layer's Furniture group (render and colliders). Simulation only.

Where each prop stands (nothing is placed without a source):
  * furniture that stands at a known place: the generator's run (`--from`, truth.json "placed" entries, in the
    order of worlds_src/pnw_hammond_building_details.yaml), with the yaml's own source text;
  * lamp posts and a map board whose position the survey notes (worlds_src/street_view/*.yaml, the details file)
    give as coordinates: marked approximate, with the note quoted;
  * parked cars, sign posts and car-park light poles come from the 2023 15 cm aerial photo
    (worlds_src/indiana/route_ortho_2023_15cm.jpg, CC0): the painted stall lines of the car park east of the main
    walk are measured from it (peaks of brightness across the lines, a straight pitch fitted through them), and
    cars go only into stalls that stand on car surface (road level) in the truth layer;
  * kinds with no position in the data (bollard, planter, bike rack) have a model but no instance.
Sizes are typical ones for US campus furniture, "typical, not measured", except the stalls, which are measured.
Each prop stands on the truth layer's collision surface (walk, lawn, road: the highest of them), sampled here
from campus.glb's Collision group.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pygltflib
import yaml
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[2]
GENERATOR = "tools/unity_look/props.py"
SEED = 20261210

# ----------------------------------------------------------------------------------------------------------------
# materials: name -> (base colour rgb, metallic, roughness, emissive rgb)
# ----------------------------------------------------------------------------------------------------------------
MATERIALS = {
    "dark_metal":   ((0.13, 0.14, 0.15), 0.60, 0.50, None),      # painted steel
    "galvanized":   ((0.60, 0.62, 0.64), 0.85, 0.40, None),
    "stainless":    ((0.72, 0.74, 0.76), 0.90, 0.30, None),
    "wood":         ((0.47, 0.32, 0.19), 0.00, 0.80, None),
    "concrete":     ((0.62, 0.61, 0.58), 0.00, 0.95, None),
    "brick":        ((0.50, 0.25, 0.18), 0.00, 0.90, None),
    "bin_green":    ((0.10, 0.27, 0.18), 0.30, 0.55, None),
    "sign_white":   ((0.90, 0.91, 0.90), 0.00, 0.50, None),
    "rubber":       ((0.04, 0.04, 0.045), 0.00, 0.90, None),
    "glass":        ((0.05, 0.08, 0.10), 0.10, 0.06, None),
    "lens":         ((0.82, 0.84, 0.80), 0.00, 0.30, (0.35, 0.35, 0.30)),
    "tail_light":   ((0.45, 0.02, 0.02), 0.00, 0.30, (0.25, 0.0, 0.0)),
    "soil":         ((0.17, 0.12, 0.09), 0.00, 1.00, None),
    "foliage_a":    ((0.14, 0.34, 0.13), 0.00, 0.85, None),
    "foliage_b":    ((0.20, 0.40, 0.15), 0.00, 0.85, None),
    "yellow_paint": ((0.80, 0.62, 0.08), 0.20, 0.55, None),
}
CAR_COLOURS = {   # plain car paint: low roughness, no marks
    "car_white": ((0.86, 0.87, 0.88), 0.35, 0.22), "car_silver": ((0.62, 0.64, 0.66), 0.55, 0.28),
    "car_black": ((0.04, 0.04, 0.05), 0.35, 0.18), "car_charcoal": ((0.19, 0.20, 0.22), 0.45, 0.25),
    "car_red": ((0.55, 0.05, 0.06), 0.35, 0.20), "car_blue": ((0.06, 0.15, 0.40), 0.35, 0.20),
    "car_dark_green": ((0.05, 0.19, 0.13), 0.35, 0.22), "car_beige": ((0.62, 0.55, 0.42), 0.30, 0.28),
    "car_maroon": ((0.26, 0.04, 0.08), 0.35, 0.20), "car_steel_blue": ((0.27, 0.38, 0.50), 0.45, 0.25),
}
CAR_WEIGHTS = {"car_white": 5, "car_silver": 5, "car_black": 5, "car_charcoal": 4, "car_red": 2, "car_blue": 3,
               "car_dark_green": 1, "car_beige": 1, "car_maroon": 1, "car_steel_blue": 2}


# ----------------------------------------------------------------------------------------------------------------
# mesh construction (campus-local frame: x east-ish forward, y left, z up; converted to glTF when written)
# ----------------------------------------------------------------------------------------------------------------
def Rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def Ry(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])


def Rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])


class Mesh:
    """Triangles per material: material -> list of (P (n,3), N (n,3), I (m,3)) pieces."""

    def __init__(self):
        self.d = {}

    def add(self, mat, piece, R=None, t=(0, 0, 0)):
        P, N, I = piece
        if R is not None:
            P, N = P @ R.T, N @ R.T
        P = P + np.asarray(t, float)
        self.d.setdefault(mat, []).append((P, N, I))
        return self

    def merged(self):
        out = {}
        for mat, pieces in self.d.items():
            Ps, Ns, Is, off = [], [], [], 0
            for P, N, I in pieces:
                Ps.append(P)
                Ns.append(N)
                Is.append(I + off)
                off += len(P)
            out[mat] = (np.vstack(Ps), np.vstack(Ns), np.vstack(Is).astype(np.uint32))
        return out

    def bounds(self):
        allp = np.vstack([P for ps in self.d.values() for P, _, _ in ps])
        return allp.min(0), allp.max(0)


def _flat(tri_pts, outward_from=None):
    """Non-indexed flat-shaded triangles from (m,3,3) points; windings made to face away from `outward_from`."""
    tri_pts = np.asarray(tri_pts, float)
    n = np.cross(tri_pts[:, 1] - tri_pts[:, 0], tri_pts[:, 2] - tri_pts[:, 0])
    if outward_from is not None:
        c = tri_pts.mean(1) - np.asarray(outward_from, float)
        flip = (n * c).sum(1) < 0
        tri_pts = tri_pts.copy()
        tri_pts[flip] = tri_pts[flip][:, ::-1]
        n = np.cross(tri_pts[:, 1] - tri_pts[:, 0], tri_pts[:, 2] - tri_pts[:, 0])
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    ln[ln == 0] = 1
    n = n / ln
    m = len(tri_pts)
    return tri_pts.reshape(-1, 3), np.repeat(n, 3, axis=0), np.arange(m * 3).reshape(-1, 3)


def hull_piece(points):
    """Convex hull of points, flat shaded."""
    pts = np.asarray(points, float)
    h = ConvexHull(pts)
    return _flat(pts[h.simplices], outward_from=pts.mean(0))


def box(size, centre=(0, 0, 0), bevel=0.0):
    sx, sy, sz = (s / 2 for s in size)
    b = min(bevel, sx * 0.9, sy * 0.9, sz * 0.9)
    pts = []
    for ex in (-1, 1):
        for ey in (-1, 1):
            for ez in (-1, 1):
                if b <= 0:
                    pts.append((ex * sx, ey * sy, ez * sz))
                else:
                    pts += [(ex * sx, ey * (sy - b), ez * (sz - b)), (ex * (sx - b), ey * sy, ez * (sz - b)),
                            (ex * (sx - b), ey * (sy - b), ez * sz)]
    P, N, I = hull_piece(np.array(pts))
    return P + np.asarray(centre, float), N, I


def cyl(r0, r1, h, z0=0.0, seg=12, centre_xy=(0, 0), caps=True):
    """Tapered cylinder along +z from z0 to z0+h; smooth sides, flat caps."""
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    cx, cy = centre_xy
    ring0 = np.stack([cx + r0 * np.cos(a), cy + r0 * np.sin(a), np.full(seg, z0)], 1)
    ring1 = np.stack([cx + r1 * np.cos(a), cy + r1 * np.sin(a), np.full(seg, z0 + h)], 1)
    slope = (r0 - r1) / h if h else 0.0
    nrm = np.stack([np.cos(a), np.sin(a), np.full(seg, slope)], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
    P = np.vstack([ring0, ring1])
    N = np.vstack([nrm, nrm])
    I = []
    for i in range(seg):
        j = (i + 1) % seg
        I += [(i, j, seg + j), (i, seg + j, seg + i)]
    I = np.array(I)
    pieces = [(P, N, I)]
    if caps:
        for ring, z, up in ((ring0, z0, -1.0), (ring1, z0 + h, 1.0)):
            r = r0 if up < 0 else r1
            if r <= 1e-6:
                continue
            c = np.array([[cx, cy, z]])
            Pc = np.vstack([c, ring])
            Nc = np.tile([0, 0, up], (seg + 1, 1)).astype(float)
            Ic = np.array([(0, 1 + (i + 1) % seg, 1 + i) if up > 0 else (0, 1 + i, 1 + (i + 1) % seg) for i in range(seg)])
            pieces.append((Pc, Nc, Ic))
    Ps, Ns, Is, off = [], [], [], 0
    for p, n, i in pieces:
        Ps.append(p)
        Ns.append(n)
        Is.append(i + off)
        off += len(p)
    return np.vstack(Ps), np.vstack(Ns), np.vstack(Is)


def cyl_axis(axis, r, length, centre, seg=14):
    """A cylinder of radius r and the given length along axis 'x' or 'y', centred at `centre`."""
    P, N, I = cyl(r, r, length, z0=-length / 2, seg=seg)
    R = Ry(math.pi / 2) if axis == "x" else Rx(-math.pi / 2)
    return P @ R.T + np.asarray(centre, float), N @ R.T, I


def strut(p0, p1, w, t, up=(0, 0, 1.0)):
    """A box from p0 to p1 with cross-section w (sideways) by t (along `up`)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    x = d / L
    u = np.asarray(up, float)
    if abs(np.dot(x, u)) > 0.98:
        u = np.array([1.0, 0, 0])
    y = np.cross(u, x)
    y /= np.linalg.norm(y)
    z = np.cross(x, y)
    R = np.stack([x, y, z], 1)
    P, N, I = box((L, w, t))
    return P @ R.T + (p0 + p1) / 2, N @ R.T, I


def tube(path, r, seg=8):
    """A smooth tube of radius r along a polyline."""
    path = np.asarray(path, float)
    n = len(path)
    rings, nrms = [], []
    for i in range(n):
        d = path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        d /= np.linalg.norm(d)
        u = np.array([0, 0, 1.0]) if abs(d[2]) < 0.95 else np.array([1.0, 0, 0])
        a = np.cross(d, u)
        a /= np.linalg.norm(a)
        b = np.cross(d, a)
        ang = np.linspace(0, 2 * math.pi, seg, endpoint=False)
        dirs = np.cos(ang)[:, None] * a + np.sin(ang)[:, None] * b
        rings.append(path[i] + r * dirs)
        nrms.append(dirs)
    P = np.vstack(rings)
    N = np.vstack(nrms)
    I = []
    for k in range(n - 1):
        for i in range(seg):
            j = (i + 1) % seg
            a0, a1, b0, b1 = k * seg + i, k * seg + j, (k + 1) * seg + i, (k + 1) * seg + j
            I += [(a0, b0, b1), (a0, b1, a1)]
    # caps
    Pc, Nc, Ic = [P], [N], [np.array(I)]
    off = len(P)
    for k, sgn in ((0, -1), (n - 1, 1)):
        d = path[min(k + 1, n - 1)] - path[max(k - 1, 0)]
        d = sgn * d / np.linalg.norm(d)
        Pc.append(np.vstack([path[k][None], rings[k]]))
        Nc.append(np.tile(d, (seg + 1, 1)))
        Ic.append(np.array([(0, 1 + (i + 1) % seg, 1 + i) if sgn > 0 else (0, 1 + i, 1 + (i + 1) % seg)
                            for i in range(seg)]) + off)
        off += seg + 1
    # make every triangle face outward for the side wall
    P_all, N_all, I_all = np.vstack(Pc), np.vstack(Nc), np.vstack(Ic)
    return P_all, N_all, I_all


def blob(radius, seed, squash=0.8):
    """A low-poly shrub lump: a jittered icosphere, flat shaded."""
    rng = np.random.RandomState(seed)
    t = (1 + 5 ** 0.5) / 2
    v = np.array([(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
                  (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)], float)
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
         (8, 6, 7), (9, 8, 1)]
    v = v / np.linalg.norm(v, axis=1, keepdims=True)
    v = v * (1 + 0.16 * rng.uniform(-1, 1, len(v)))[:, None]
    v[:, 2] *= squash
    return _flat(v[np.array(f)] * radius, outward_from=(0, 0, 0))


def loft(rings, cap_start=True, cap_end=True, mats=None):
    """Quads between consecutive rings (each (k,3)); returns {mat: piece}. mats[i] names the material of the side quads
    k..k+1 of ring edge i (default one material 'm'); flat shaded, outward = away from each ring's centre."""
    rings = [np.asarray(r, float) for r in rings]
    out = {}
    k = len(rings[0])
    for s in range(len(rings) - 1):
        a, b = rings[s], rings[s + 1]
        ca, cb = a.mean(0), b.mean(0)
        for i in range(k):
            j = (i + 1) % k
            mat = mats[i] if mats else "m"
            if mat is None:
                continue
            tris = [(a[i], a[j], b[j]), (a[i], b[j], b[i])]
            out.setdefault(mat, []).append((np.array(tris), (ca + cb) / 2))
    caps = []
    for flag, ring in ((cap_start, rings[0]), (cap_end, rings[-1])):
        if flag:
            c = ring.mean(0)
            tris = [(c, ring[i], ring[(i + 1) % k]) for i in range(k)]
            caps.append((np.array(tris), c))
    return out, caps


def loft_pieces(rings, mats=None, cap_start=True, cap_end=True, cap_mat="m"):
    sides, caps = loft(rings, cap_start, cap_end, mats)
    res = {}
    for mat, lst in sides.items():
        pcs = []
        for tris, c in lst:
            pcs.append(_flat(tris, outward_from=c))
        res.setdefault(mat, []).extend(pcs)
    for tris, c in caps:
        # a cap faces away from the loft's own middle
        mid = np.vstack(rings).mean(0)
        res.setdefault(cap_mat, []).append(_flat(tris, outward_from=mid))
    return res


def add_pieces(mesh, pieces, R=None, t=(0, 0, 0), rename=None):
    for mat, pcs in pieces.items():
        for pc in pcs:
            mesh.add(rename.get(mat, mat) if rename else mat, pc, R, t)


# ----------------------------------------------------------------------------------------------------------------
# the models. Local frame: x forward (the long side of long things), y left, z up, origin on the ground at the
# footprint centre. Every size is typical for US campus furniture, "typical, not measured".
# ----------------------------------------------------------------------------------------------------------------
def model_bench():
    """Park bench with back, slats: 1.60 x 0.60 m, seat 0.45 m up, back to 0.88 m. The back is on the -y side."""
    m = Mesh()
    for k in range(3):                                   # seat slats
        m.add("wood", box((1.60, 0.11, 0.04), (0, -0.16 + 0.17 * k, 0.43), bevel=0.008))
    tilt = Rx(math.radians(-12))
    for k in range(3):                                   # back slats, leaning back
        m.add("wood", box((1.60, 0.035, 0.12), (0, 0, 0), bevel=0.006), tilt, (0, -0.27 - 0.04 * k, 0.56 + 0.16 * k))
    for sx in (-0.72, 0.72):                             # cast-iron style ends
        m.add("dark_metal", strut((sx, 0.22, 0.0), (sx, 0.22, 0.43), 0.045, 0.04, up=(1, 0, 0)))
        m.add("dark_metal", strut((sx, -0.22, 0.0), (sx, -0.22, 0.43), 0.045, 0.04, up=(1, 0, 0)))
        m.add("dark_metal", strut((sx, -0.22, 0.43), (sx, -0.34, 0.88), 0.045, 0.04, up=(1, 0, 0)))
        m.add("dark_metal", box((0.045, 0.52, 0.035), (sx, 0.0, 0.64 - 0.17), bevel=0.006))
        m.add("dark_metal", box((0.05, 0.50, 0.04), (sx, 0.02, 0.63), bevel=0.01))   # arm rest
        m.add("dark_metal", strut((sx, 0.24, 0.43), (sx, 0.24, 0.63), 0.04, 0.035, up=(1, 0, 0)))
    return m


def model_slab_bench():
    """Backless concrete slab bench on a narrower brick base (the kind seen on the Student Union's covered walk)."""
    m = Mesh()
    m.add("concrete", box((1.40, 0.50, 0.10), (0, 0, 0.40), bevel=0.015))
    m.add("brick", box((0.90, 0.30, 0.35), (0, 0, 0.175), bevel=0.004))
    return m


def model_round_table():
    """Round pedestal table, top 1.16 m across at 0.76 m, four seats on sloping legs reaching 0.98 m from the centre."""
    m = Mesh()
    m.add("dark_metal", cyl(0.58, 0.58, 0.05, z0=0.71, seg=20))
    m.add("dark_metal", cyl(0.07, 0.09, 0.70, z0=0.02, seg=10))
    m.add("dark_metal", cyl(0.30, 0.32, 0.03, z0=0.0, seg=14))
    for k in range(4):
        a = k * math.pi / 2
        ux, uy = math.cos(a), math.sin(a)
        R = Rz(a)
        m.add("dark_metal", box((0.38, 0.40, 0.05), (0, 0, 0), bevel=0.012), R, (0.80 * ux, 0.80 * uy, 0.44))
        m.add("dark_metal", strut((0.10 * ux, 0.10 * uy, 0.12), (0.70 * ux, 0.70 * uy, 0.43), 0.07, 0.05))
        m.add("dark_metal", strut((0.04 * ux, 0.04 * uy, 0.36), (0.66 * ux, 0.66 * uy, 0.42), 0.04, 0.04))
    return m


def model_picnic_table():
    """Wooden picnic table, 1.8 m long, top 0.74 m, two attached benches at 0.44 m."""
    m = Mesh()
    for k in range(3):
        m.add("wood", box((1.80, 0.235, 0.04), (0, -0.25 + 0.25 * k, 0.74), bevel=0.006))
    for sy in (-1, 1):
        for k in range(2):
            m.add("wood", box((1.80, 0.12, 0.04), (0, sy * (0.55 + 0.13 * k + 0.01), 0.44), bevel=0.006))
    for sx in (-0.72, 0.72):
        for sy in (-1, 1):
            m.add("wood", strut((sx, sy * 0.78, 0.0235), (sx, sy * 0.16, 0.72), 0.07, 0.045, up=(1, 0, 0)))
        m.add("wood", box((0.07, 1.30, 0.045), (sx, 0, 0.38), bevel=0.006))
        m.add("wood", box((0.07, 0.70, 0.045), (sx, 0, 0.70)))
    return m


def model_bin():
    """Round litter bin, 0.60 m across, 0.98 m high: dark green steel body, band, flat lid with an opening."""
    m = Mesh()
    m.add("bin_green", cyl(0.30, 0.285, 0.92, z0=0.04, seg=16))
    m.add("dark_metal", cyl(0.30, 0.30, 0.04, z0=0.0, seg=16))
    m.add("galvanized", cyl(0.305, 0.305, 0.04, z0=0.50, seg=16))
    m.add("dark_metal", cyl(0.31, 0.29, 0.06, z0=0.92, seg=16))
    m.add("rubber", cyl(0.17, 0.17, 0.004, z0=0.981, seg=14))
    return m


def model_bollard():
    """Steel bollard, 0.15 m across, 0.90 m high, with a domed cap and a reflective band."""
    m = Mesh()
    m.add("dark_metal", cyl(0.075, 0.075, 0.84, seg=12))
    m.add("dark_metal", cyl(0.075, 0.03, 0.06, z0=0.84, seg=12))
    m.add("sign_white", cyl(0.077, 0.077, 0.08, z0=0.70, seg=12, caps=False))
    return m


def model_sign_post():
    """Galvanised square post, 2.15 m, with a blank white panel 0.30 x 0.45 m facing +x (no text, no symbol)."""
    m = Mesh()
    m.add("galvanized", box((0.05, 0.05, 2.15), (0, 0, 1.075)))
    m.add("galvanized", box((0.012, 0.31, 0.46), (-0.006, 0, 1.78), bevel=0.004))      # backing, slightly larger
    m.add("sign_white", box((0.006, 0.28, 0.43), (0.003, 0, 1.78)))                    # blank face
    m.add("galvanized", cyl(0.07, 0.07, 0.02, seg=10))
    return m


def model_lamp_post():
    """Campus pedestrian lamp post: round tapered dark pole 4.2 m, short curved arm, box luminaire. Arm towards +x."""
    m = Mesh()
    m.add("concrete", cyl(0.20, 0.17, 0.30, seg=14))
    m.add("dark_metal", cyl(0.10, 0.065, 3.85, z0=0.30, seg=14))
    m.add("dark_metal", cyl(0.12, 0.10, 0.12, z0=0.30, seg=14))
    m.add("dark_metal", tube([(0, 0, 4.10), (0.0, 0, 4.30), (0.18, 0, 4.42), (0.55, 0, 4.44)], 0.035, seg=8))
    m.add("dark_metal", box((0.60, 0.26, 0.10), (0.78, 0, 4.46), bevel=0.02))
    m.add("lens", box((0.50, 0.20, 0.025), (0.78, 0, 4.405)))
    return m


def model_light_pole():
    """Car-park light pole: square tapered steel pole 8.5 m on a 0.5 m concrete plinth, two shoebox heads on arms."""
    m = Mesh()
    m.add("concrete", box((0.55, 0.55, 0.55), (0, 0, 0.275), bevel=0.03))
    m.add("dark_metal", cyl(0.17, 0.13, 0.05, z0=0.55, seg=4))
    for z0, z1, w0, w1 in ((0.60, 4.6, 0.20, 0.17), (4.6, 8.35, 0.17, 0.13)):
        P, N, I = cyl(w0 / 2 * 1.414, w1 / 2 * 1.414, z1 - z0, z0=z0, seg=4)
        m.add("dark_metal", (P @ Rz(math.pi / 4).T, N @ Rz(math.pi / 4).T, I))
    for sy in (-1, 1):
        m.add("dark_metal", strut((0, 0, 8.20), (0, sy * 0.85, 8.45), 0.06, 0.06))
        m.add("dark_metal", box((0.60, 0.34, 0.12), (0, sy * 0.95, 8.46), bevel=0.02))
        m.add("lens", box((0.52, 0.28, 0.02), (0, sy * 0.95, 8.395)))
    return m


def model_planter_round(seed=3):
    """Round concrete planter 1.0 m across, 0.55 m high, soil and a shrub."""
    m = Mesh()
    m.add("concrete", cyl(0.50, 0.46, 0.55, seg=18))
    m.add("concrete", cyl(0.52, 0.52, 0.05, z0=0.50, seg=18))
    m.add("soil", cyl(0.42, 0.42, 0.004, z0=0.545, seg=16))
    for k, (x, y, r, z, mt) in enumerate(((0, 0, 0.30, 0.78, "foliage_a"), (0.18, 0.10, 0.22, 0.74, "foliage_b"),
                                          (-0.17, 0.12, 0.21, 0.72, "foliage_b"), (0.02, -0.20, 0.22, 0.72, "foliage_a"))):
        m.add(mt, blob(r, seed + k), None, (x, y, z))
    return m


def model_planter_rect(seed=7):
    """Rectangular concrete planter 1.20 x 0.60 m, 0.50 m high, soil and two shrubs."""
    m = Mesh()
    m.add("concrete", box((1.20, 0.60, 0.50), (0, 0, 0.25), bevel=0.02))
    m.add("soil", box((1.06, 0.46, 0.004), (0, 0, 0.502)))
    for k, (x, r, z, mt) in enumerate(((-0.30, 0.28, 0.72, "foliage_a"), (0.28, 0.27, 0.70, "foliage_b"), (0.0, 0.2, 0.68, "foliage_a"))):
        m.add(mt, blob(r, seed + k), None, (x, 0.0, z))
    return m


def model_wheel_stop():
    """Precast concrete wheel stop, 1.8 m across the stall, 0.15 m deep, 0.12 m high (the catalogue's size)."""
    m = Mesh()
    m.add("concrete", box((0.15, 1.80, 0.12), (0, 0, 0.06), bevel=0.025))
    return m


def model_bike_rack():
    """Row of three inverted-U 'staple' racks, stainless tube 0.05 m, 0.85 m high, 0.60 m wide, 0.80 m apart."""
    m = Mesh()
    for y in (-0.8, 0.0, 0.8):
        arc = [(0.3 * math.cos(a), y, 0.55 + 0.3 * math.sin(a)) for a in np.linspace(math.pi, 0, 9)]
        path = [(-0.3, y, 0.0)] + arc + [(0.3, y, 0.0)]
        m.add("stainless", tube(path, 0.025, seg=8))
        for sx in (-0.3, 0.3):
            m.add("galvanized", box((0.09, 0.09, 0.006), (sx, y, 0.003)))
    return m


# ---- cars -------------------------------------------------------------------------------------------------------
def _ring(hw, zb, zs, inset_top=0.10, inset_bot=0.12, k=0.0):
    hb, ht = hw - inset_bot, hw - inset_top
    return [(-hb, zb), (hb, zb), (hw, zb + 0.12), (hw, zs - 0.07), (ht, zs), (-ht, zs), (-hw, zs - 0.07), (-hw, zb + 0.12)]


def _body_rings(secs):
    rings = []
    for x, hw, zb, zs in secs:
        pts = _ring(hw, zb, zs)
        rings.append(np.array([(x, y, z) for y, z in pts]))
    return rings


def _cabin_rings(secs):
    """secs: (x, half width at the belt, half width at the roof, z belt, z roof)."""
    rings = []
    for x, hb, hr, zb, zr in secs:
        rings.append(np.array([(x, -hb, zb), (x, hb, zb), (x, hr, zr), (x, -hr, zr)]))
    return rings


def _car(L, W, wheel_r, track, wheelbase, body_secs, cabin_secs, bed=None, ride=0.0):
    """A car in its own frame: nose at +x, centred on the footprint, wheels on z = 0."""
    m = Mesh()
    pcs = loft_pieces(_body_rings(body_secs), cap_mat="PAINT")
    sides = pcs.pop("m", [])
    add_pieces(m, {"PAINT": sides + pcs.get("PAINT", [])})
    # greenhouse: sides, windscreen and rear window are glass, roof is paint
    cp = loft_pieces(_cabin_rings(cabin_secs), mats=[None, "glass", "PAINT", "glass"], cap_start=True,
                     cap_end=True, cap_mat="glass")
    add_pieces(m, cp)
    hw = W / 2
    # wheels: tyre, hub, and a dark arch ring on the body side
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx = sx * wheelbase / 2
            m.add("rubber", cyl_axis("y", wheel_r + 0.05, 0.012, (cx, sy * (hw + 0.016), wheel_r + 0.05), seg=18))      # arch
            m.add("rubber", cyl_axis("y", wheel_r, 0.26, (cx, sy * (hw - 0.08), wheel_r), seg=16))                      # tyre
            m.add("galvanized", cyl_axis("y", wheel_r * 0.60, 0.26, (cx, sy * (hw - 0.07), wheel_r), seg=10))          # hub
    for sy in (-1, 1):                                                       # dark sill strip along each side
        m.add("rubber", box((L - 1.5, 0.04, 0.08), (0, sy * (hw + 0.004), body_secs[2][2] + 0.10), bevel=0.01))
    # lights: plain boxes
    nose, tail = L / 2, -L / 2
    for sy in (-1, 1):
        m.add("lens", box((0.05, 0.30, 0.10), (nose - 0.02, sy * (hw - 0.30), body_secs[0][3] - 0.03 + 0.12)))
        m.add("tail_light", box((0.05, 0.30, 0.09), (tail + 0.02, sy * (hw - 0.30), body_secs[-1][3] - 0.10)))
    m.add("dark_metal", box((0.07, W - 0.5, 0.12), (nose - 0.01, 0, 0.33)))      # lower grille / bumper insert
    m.add("dark_metal", box((0.07, W - 0.5, 0.10), (tail + 0.01, 0, 0.31)))
    if bed is not None:
        x0, x1, zl, zr = bed                       # open bed: dark liner and paint rim
        m.add("rubber", box((x1 - x0 - 0.14, W - 0.30, 0.01), ((x0 + x1) / 2, 0, zl + 0.005)))
        for sy in (-1, 1):
            m.add("PAINT", box((x1 - x0, 0.07, zr - zl + 0.05), ((x0 + x1) / 2, sy * (hw - 0.05), (zr + zl) / 2 - 0.02), bevel=0.01))
        m.add("PAINT", box((0.07, W - 0.1, zr - zl + 0.05), (x0 + 0.03, 0, (zr + zl) / 2 - 0.02), bevel=0.01))
        m.add("PAINT", box((0.07, W - 0.1, zr - zl + 0.0), (x1 - 0.03, 0, (zr + zl) / 2 - 0.04), bevel=0.01))
    return m


def model_sedan():
    body = [(2.40, 0.74, 0.40, 0.70), (2.28, 0.86, 0.28, 0.80), (1.45, 0.92, 0.22, 0.90), (-1.55, 0.92, 0.22, 0.95),
            (-2.28, 0.86, 0.30, 0.98), (-2.40, 0.74, 0.42, 0.92)]
    cab = [(0.95, 0.80, 0.62, 0.90, 0.93), (0.35, 0.83, 0.66, 0.93, 1.42), (-0.95, 0.83, 0.66, 0.95, 1.42),
           (-1.62, 0.80, 0.62, 0.97, 1.0)]
    return _car(4.80, 1.84, 0.33, 1.56, 2.85, body, cab)


def model_suv():
    body = [(2.35, 0.82, 0.42, 0.80), (2.22, 0.94, 0.30, 0.95), (1.45, 0.97, 0.26, 1.05), (-2.05, 0.97, 0.26, 1.10),
            (-2.28, 0.92, 0.34, 1.10), (-2.35, 0.84, 0.46, 1.06)]
    cab = [(1.00, 0.86, 0.72, 1.05, 1.08), (0.45, 0.90, 0.76, 1.07, 1.68), (-1.85, 0.90, 0.76, 1.10, 1.70),
           (-2.22, 0.86, 0.74, 1.10, 1.50)]
    return _car(4.70, 1.94, 0.37, 1.66, 2.85, body, cab)


def model_pickup():
    """Mid-size crew-cab pickup, 5.15 m (it has to fit a 5.3 m stall)."""
    k = 5.15 / 5.45
    body = [(2.72, 0.84, 0.44, 0.82), (2.58, 0.96, 0.32, 0.96), (1.55, 1.0, 0.28, 1.08), (-2.55, 1.0, 0.30, 1.06),
            (-2.72, 0.94, 0.36, 1.06)]
    cab = [(1.30, 0.88, 0.76, 1.08, 1.12), (0.78, 0.92, 0.80, 1.10, 1.78), (-0.35, 0.92, 0.80, 1.10, 1.80),
           (-0.62, 0.88, 0.78, 1.10, 1.42)]
    body = [(x * k,) + tuple(t) for x, *t in body]
    cab = [(x * k,) + tuple(t) for x, *t in cab]
    return _car(5.15, 2.0, 0.38, 1.72, 3.10, body, cab, bed=(-2.72 * k, -0.72 * k, 1.00, 1.12))


KINDS = {
    # kind: (builder, collider, surface, category, typical size note)
    "bench": (model_bench, "box", "furniture", "furniture_bench"),
    "slab_bench": (model_slab_bench, "box", "furniture", "furniture_slab_bench"),
    "round_table": (model_round_table, "box", "furniture", "furniture_round_table"),
    "picnic_table": (model_picnic_table, "box", "furniture", "furniture_picnic_table"),
    "bin": (model_bin, "box", "furniture", "furniture_bin"),
    "bollard": (model_bollard, "box", "furniture", "furniture_bollard"),
    "sign_post": (model_sign_post, "box", "furniture", "furniture_sign_post"),
    "lamp_post": (model_lamp_post, "box", "furniture", "furniture_lamp_post"),
    "light_pole": (model_light_pole, "box", "furniture", "furniture_light_pole"),
    "planter_round": (model_planter_round, "box", "furniture", "furniture_planter"),
    "planter_rect": (model_planter_rect, "box", "furniture", "furniture_planter"),
    "bike_rack": (model_bike_rack, "box", "furniture", "furniture_bike_rack"),
    "wheel_stop": (model_wheel_stop, "box", "furniture", "furniture_wheel_stop"),
    "car_sedan": (model_sedan, "convex", "vehicle", "vehicle_car"),
    "car_suv": (model_suv, "convex", "vehicle", "vehicle_car"),
    "car_pickup": (model_pickup, "convex", "vehicle", "vehicle_car"),
}
CAR_TYPES = ["car_sedan", "car_suv", "car_pickup"]
CAR_TYPE_P = [0.45, 0.35, 0.20]


def build_model(kind: str, colour: str | None = None) -> dict:
    """{material: (P, N, I)} in the model's local frame (x forward, y left, z up). Car paint takes `colour`."""
    m = KINDS[kind][0]()
    merged = m.merged()
    if colour and "PAINT" in merged:
        merged[colour] = merged.pop("PAINT")
    return merged


def model_bounds(model: dict):
    P = np.vstack([v[0] for v in model.values()])
    return P.min(0), P.max(0)


def model_tris(model: dict) -> int:
    return int(sum(len(v[2]) for v in model.values()))


# ----------------------------------------------------------------------------------------------------------------
# the truth layer: ground, buildings, route
# ----------------------------------------------------------------------------------------------------------------
class Ground:
    """The top of the truth layer's walkable collision meshes (turf, raised ground, road plane), sampled by point in
    triangle on a 2 D grid. glTF frame inside: X = -east, Y = up, Z = north."""
    NAMES = ("collision_turf", "collision_raised_ground", "collision_road_plane")

    def __init__(self, glb_path: Path, cell: float = 4.0):
        import trimesh
        sc = trimesh.load(str(glb_path), process=False)
        tris = []
        # with each building's own ground node (the raised ground inside its outline, tools/unity_export.py)
        for nm in self.NAMES + tuple(sorted(n for n in sc.graph.nodes_geometry if str(n).startswith("collision_ground_"))):
            T, gn = sc.graph[nm]
            m = sc.geometry[gn].copy()
            m.apply_transform(T)
            tris.append(m.triangles)
        self.T = np.concatenate(tris)
        self.cell = cell
        xs, zs = self.T[:, :, 0], self.T[:, :, 2]
        x0, x1 = np.floor(xs.min(1) / cell).astype(int), np.floor(xs.max(1) / cell).astype(int)
        z0, z1 = np.floor(zs.min(1) / cell).astype(int), np.floor(zs.max(1) / cell).astype(int)
        self.grid = {}
        for i in range(len(self.T)):
            for a in range(x0[i], x1[i] + 1):
                for b in range(z0[i], z1[i] + 1):
                    self.grid.setdefault((a, b), []).append(i)

    def height(self, e: float, n: float):
        X, Z = -e, n
        best = None
        for i in self.grid.get((int(math.floor(X / self.cell)), int(math.floor(Z / self.cell))), ()):
            a, b, c = self.T[i]
            d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
            if abs(d) < 1e-12:
                continue
            l1 = ((b[2] - c[2]) * (X - c[0]) + (c[0] - b[0]) * (Z - c[2])) / d
            l2 = ((c[2] - a[2]) * (X - c[0]) + (a[0] - c[0]) * (Z - c[2])) / d
            l3 = 1 - l1 - l2
            if l1 >= -1e-9 and l2 >= -1e-9 and l3 >= -1e-9:
                y = l1 * a[1] + l2 * b[1] + l3 * c[1]
                if best is None or y > best:
                    best = float(y)
        return best


def pip(x, y, ring):
    c = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / ((y1 - y0) or 1e-12) + x0:
            c = not c
    return c


def solid_regions(manifest):
    """[(outer ring, [hole rings])] of every building: the footprint minus open ground floors and courtyards."""
    out = []
    for b in manifest["buildings"]:
        outer = [(p["e"], p["n"]) for p in b["footprint"]]
        holes = [[(p["e"], p["n"]) for p in o["outline"]] for o in (b.get("open_ground_floor") or [])]
        holes += [[(p["e"], p["n"]) for p in o["outline"]] for o in (b.get("courtyards") or [])]
        out.append((b["id"], outer, holes))
    return out


def in_solid(x, y, regions):
    for bid, outer, holes in regions:
        if pip(x, y, outer) and not any(pip(x, y, h) for h in holes):
            return bid
    return None


def seg_dist_pt(p, a, b):
    p, a, b = (np.asarray(v, float) for v in (p, a, b))
    ab = b - a
    t = np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-12), 0, 1)
    return float(np.linalg.norm(p - (a + t * ab)))


def dist_to_route(x, y, route):
    return min(seg_dist_pt((x, y), route[i], route[i + 1]) for i in range(len(route) - 1))


def hull2d(points):
    pts = np.asarray(points, float)[:, :2]
    h = ConvexHull(pts)
    return pts[h.vertices]


def poly_seg_cross(poly, a, b):
    """True when segment a-b intersects the convex polygon (including lying inside)."""
    n = len(poly)
    if pip(*a, [tuple(p) for p in poly]) or pip(*b, [tuple(p) for p in poly]):
        return True

    def ccw(p, q, r):
        return (r[1] - p[1]) * (q[0] - p[0]) > (q[1] - p[1]) * (r[0] - p[0])
    for i in range(n):
        c, d = poly[i], poly[(i + 1) % n]
        if ccw(a, c, d) != ccw(b, c, d) and ccw(a, b, c) != ccw(a, b, d):
            return True
    return False


def footprint(model, e, n, yaw):
    """Convex footprint polygon (campus e, n) of a model placed at (e, n) with this yaw."""
    P = np.vstack([v[0] for v in model.values()])
    h = hull2d(P)
    R = np.array([[math.cos(yaw), -math.sin(yaw)], [math.sin(yaw), math.cos(yaw)]])
    return h @ R.T + np.array([e, n])


# ----------------------------------------------------------------------------------------------------------------
# the 2023 photo: stall lines
# ----------------------------------------------------------------------------------------------------------------
class Photo:
    def __init__(self, root: Path):
        from PIL import Image
        meta = json.loads((root / "worlds_src/indiana/meta.json").read_text())
        r = meta["route_img"]
        e = r["ext"]
        lat0, lon0 = meta["lat0"], meta["lon0"]
        c = math.cos(math.radians(lat0)) * 111320
        self.E0, self.E1 = (e["xmin"] - lon0) * c, (e["xmax"] - lon0) * c
        self.N0, self.N1 = (e["ymin"] - lat0) * 110574, (e["ymax"] - lat0) * 110574
        im = Image.open(root / "worlds_src/indiana" / r["file"]).convert("RGB")
        self.rgb = np.asarray(im).astype(np.float32)
        self.H, self.W = self.rgb.shape[:2]
        assert (self.W, self.H) == (r["W"], r["H"])
        self.sx = (self.E1 - self.E0) / self.W
        self.sy = (self.N1 - self.N0) / self.H
        gray = np.asarray(im.convert("L"))
        try:
            import cv2
            bg = cv2.medianBlur(gray, 31).astype(np.float32)
        except ImportError:
            from scipy.ndimage import median_filter
            bg = median_filter(gray, size=31).astype(np.float32)
        from scipy.ndimage import gaussian_filter
        self.gray = gray.astype(np.float32)
        self.th = self.gray - bg                       # paint stands out of the asphalt by this much
        self.sm = gaussian_filter(self.th, 0.7)
        self.source = r["source"] + ", " + r["file"] + f" ({self.sx:.3f} x {self.sy:.3f} m per pixel)"

    def px(self, e):
        return (e - self.E0) / self.sx - 0.5

    def py(self, n):
        return (self.N1 - n) / self.sy - 0.5

    def e_of(self, col):
        return self.E0 + (col + 0.5) * self.sx

    def n_of(self, row):
        return self.N1 - (row + 0.5) * self.sy


def _peaks(prof, thresh, dist=9):
    from scipy.signal import find_peaks
    p, _ = find_peaks(prof, distance=dist, prominence=thresh)
    return p


def _centroid(prof, half=2):
    """Sub-pixel position of the strongest peak of a 1 D profile: the weighted mean of its neighbours above the floor."""
    i = int(np.argmax(prof))
    lo, hi = max(0, i - half), min(len(prof), i + half + 1)
    w = np.clip(prof[lo:hi] - prof.min(), 0, None)
    return float((np.arange(lo, hi) * w).sum() / w.sum()) if w.sum() > 0 else float(i)


def _fit_line(vals):
    k = np.arange(len(vals))
    A = np.vstack([k, np.ones(len(k))]).T
    (pitch, off), *_ = np.linalg.lstsq(A, np.asarray(vals), rcond=None)
    fit = pitch * k + off
    return float(pitch), float(off), float(np.abs(fit - vals).max())


# What was read by eye from the photo: where to look, not what is there. Each band holds one row of stalls.
ROW_SPECS = [
    # name, axis ("ns": the lines run east-west and are spaced along north), band (e0, e1), span (n0, n1), where the head is
    dict(name="W_reg", axis="ns", band=(-63.9, -59.5), span=(-186.0, -247.0), head="west", spine=(-64.6, -63.4)),
    dict(name="C_west", axis="ns", band=(-51.0, -46.2), span=(-136.0, -245.0), head="east", spine=(-47.0, -44.6)),
    dict(name="C_east", axis="ns", band=(-45.2, -40.5), span=(-136.0, -245.0), head="west", spine=(-47.0, -44.6)),
    dict(name="S_strip", axis="ew", band=(-58.0, -30.5), span=(-248.6, -252.4), head="south", spine=(-254.0, -252.0)),
]


def measure_stalls(ph: Photo):
    """Stall rows from the painted lines. Returns (rows, stalls): each stall is a rectangle with its head end."""
    rows, stalls = [], []
    for sp in ROW_SPECS:
        if sp["axis"] == "ns":
            e0, e1 = sp["band"]
            n0, n1 = sp["span"]
            r0, r1 = int(round(ph.py(n0))), int(round(ph.py(n1)))
            c0, c1 = int(round(ph.px(e0))), int(round(ph.px(e1)))
            prof = ph.sm[r0:r1 + 1, c0:c1 + 1].mean(1)
            idx = _peaks(prof, 6)
            ns = [ph.n_of(r0 + i) for i in idx]
            pitch, off, resid = _fit_line(ns)
            lines = [off + k * pitch for k in range(len(ns))]
            # length of the lines: stack the line rows and read where the paint stops
            cc0, cc1 = int(round(ph.px(e0 - 3.5))), int(round(ph.px(e1 + 3.5)))
            acc = np.mean([ph.sm[r0 + i - 1:r0 + i + 2, cc0:cc1 + 1].max(0) for i in idx], axis=0)
            on = np.where(acc > 0.45 * acc.max())[0]
            run_lo, run_hi = ph.e_of(cc0 + on[0] - 0.5) - 0.0, ph.e_of(cc0 + on[-1] + 0.5)
            # the head line: a vertical line of paint (or the walk's kerb) where the stalls end
            h0, h1 = sp["spine"]
            hc0, hc1 = int(round(ph.px(h0))), int(round(ph.px(h1)))
            vprof = ph.sm[r0:r1 + 1, hc0:hc1 + 1].mean(0)
            head_e = ph.e_of(hc0 + _centroid(vprof))
            if sp["head"] == "west":
                e_head, e_open, nose = head_e, run_hi, (-1.0, 0.0)
            else:
                e_head, e_open, nose = head_e, run_lo, (1.0, 0.0)
            if sp["name"] == "W_reg":
                e_open = run_hi
            rows.append(dict(name=sp["name"], axis="ns", count_lines=len(ns), pitch_m=abs(pitch), fit_resid_m=resid,
                             head_line_e=head_e, open_end_e=e_open, line_run=(run_lo, run_hi)))
            for k in range(len(lines) - 1):
                na, nb = lines[k], lines[k + 1]
                lo, hi = sorted((e_head, e_open))
                stalls.append(dict(row=sp["name"], k=k, e_min=lo, e_max=hi, n_min=min(na, nb), n_max=max(na, nb),
                                   nose=nose, head=("e" if nose[0] > 0 else "w")))
        else:
            e0, e1 = sp["band"]
            n0, n1 = sp["span"]
            r0, r1 = int(round(ph.py(n0))), int(round(ph.py(n1)))
            c0, c1 = int(round(ph.px(e0))), int(round(ph.px(e1)))
            prof = ph.sm[r0:r1 + 1, c0:c1 + 1].mean(0)
            idx = _peaks(prof, 6, dist=8)
            es = [ph.e_of(c0 + i) for i in idx]
            pitch, off, resid = _fit_line(es)
            lines = [off + k * pitch for k in range(len(es))]
            rr0, rr1 = int(round(ph.py(n0 + 5.0))), int(round(ph.py(n1 - 3.0)))
            acc = np.mean([ph.sm[rr0:rr1 + 1, c0 + i - 1:c0 + i + 2].max(1) for i in idx], axis=0)
            on = np.where(acc > 0.45 * acc.max())[0]
            run_hi_n, run_lo_n = ph.n_of(rr0 + on[0] - 0.5), ph.n_of(rr0 + on[-1] + 0.5)
            h0, h1 = sp["spine"]
            hr0, hr1 = int(round(ph.py(h0))), int(round(ph.py(h1)))
            hprof = ph.sm[hr1:hr0 + 1, c0:c1 + 1].mean(1)
            head_n = ph.n_of(hr1 + _centroid(hprof))
            rows.append(dict(name=sp["name"], axis="ew", count_lines=len(es), pitch_m=abs(pitch), fit_resid_m=resid,
                             head_line_n=head_n, open_end_n=run_hi_n, line_run=(run_lo_n, run_hi_n)))
            for k in range(len(lines) - 1):
                ea, eb = lines[k], lines[k + 1]
                stalls.append(dict(row=sp["name"], k=k, e_min=min(ea, eb), e_max=max(ea, eb), n_min=head_n, n_max=run_hi_n,
                                   nose=(0.0, -1.0), head="s"))
    return rows, stalls


def classify_stalls(ph: Photo, stalls):
    """Mark hatched (painted no-parking) intervals: a stripe pattern inside, far more paint than an empty stall."""
    for s in stalls:
        # interior: inset from every line
        ia, ib = (0.40, 0.40)
        e0, e1, n0, n1 = s["e_min"] + 0.45, s["e_max"] - 0.45, s["n_min"] + ia, s["n_max"] - ib
        if s["row"] == "S_strip":
            e0, e1, n0, n1 = s["e_min"] + ia, s["e_max"] - ib, s["n_min"] + 0.45, s["n_max"] - 0.45
        r0, r1 = int(round(ph.py(n1))), int(round(ph.py(n0)))
        c0, c1 = int(round(ph.px(e0))), int(round(ph.px(e1)))
        win = ph.th[r0:r1 + 1, c0:c1 + 1]
        s["paint_fraction"] = float((win > 20).mean())
        s["hatched"] = s["paint_fraction"] > 0.10


def measure_symbols(ph: Photo):
    """Accessible-stall symbols (white-blue marks) at the open end of the stalls beside the walk."""
    from scipy import ndimage as ndi
    b, r = ph.rgb[:, :, 2], ph.rgb[:, :, 0]
    c0, c1 = int(round(ph.px(-61.5))), int(round(ph.px(-57.5)))
    y0, y1 = int(round(ph.py(-126.0))), int(round(ph.py(-190.0)))
    m = ((b > 185) & (b - r > 6))[y0:y1, c0:c1]
    lab, n = ndi.label(ndi.binary_dilation(m, iterations=3))
    out = []
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if len(xs) > 40:
            out.append((ph.e_of(xs.mean() + c0), ph.n_of(ys.mean() + y0)))
    return sorted(out, key=lambda t: -t[1])


def measure_islands(ph: Photo):
    """Square concrete islands in the car park (each with a dark pole base in its middle): windows read by eye, the island
    found as the bright patch that holds the window's middle, its centre taken as the middle of its bounding box."""
    from scipy import ndimage as ndi
    out = []
    for (ce, cn) in ((-55.1, -157.5), (-34.6, -157.6), (-55.6, -242.3)):
        r0, r1 = int(round(ph.py(cn + 2.2))), int(round(ph.py(cn - 2.2)))
        c0, c1 = int(round(ph.px(ce - 2.2))), int(round(ph.px(ce + 2.2)))
        win = ph.gray[r0:r1 + 1, c0:c1 + 1]
        thr = (np.percentile(win, 10) + np.percentile(win, 90)) / 2
        m = ndi.binary_closing(win > thr, iterations=2)            # the dark base is a hole in the bright patch
        m = ndi.binary_fill_holes(m)
        lab, n = ndi.label(m)
        cy, cx = (win.shape[0] - 1) // 2, (win.shape[1] - 1) // 2
        k = lab[cy, cx]
        if k == 0:
            continue
        ys, xs = np.where(lab == k)
        w, h = (xs.max() - xs.min() + 1) * ph.sx, (ys.max() - ys.min() + 1) * ph.sy
        if 1.5 <= w <= 4.2 and 1.5 <= h <= 4.2:
            out.append((ph.e_of(c0 + (xs.min() + xs.max()) / 2), ph.n_of(r0 + (ys.min() + ys.max()) / 2), int(len(xs))))
    return out


# ----------------------------------------------------------------------------------------------------------------
# every other car park: stalls and parked cars from the whole-campus 15 cm photo
# ----------------------------------------------------------------------------------------------------------------
# Where to look (boxes read by eye from the photo, campus metres), which way the stall lines run ("ns": the lines
# run east-west and the stalls stack north-south, cars nose east or west; "ew": the other way) and how full a
# weekday makes the lot. The photo (spring 2023, trees bare) caught the teaching lots nearly empty and the
# residence lots nearly full: "photo" keeps exactly the cars the photo shows; a number fills that share of the
# usable stalls, the photo's own cars first, the rest drawn with a fixed seed (a guess of a weekday morning).
# The residence lots' rows were read from a scratch copy of the photo: moved by (+0.5, -0.85) m like LOT_POLES.
LOTS = [
    dict(name="NL", box=(-40.3, 62.0, -258.0, -128.0), axis="ns", fill=0.6, what="car park south of Nelson"),
    dict(name="SW", box=(-68.0, -12.0, -335.0, -262.0), axis="ns", fill=0.6, what="173rd Street lot west of the walk"),
    dict(name="SE", box=(-2.0, 62.0, -335.0, -262.0), axis="ns", fill=0.6, what="173rd Street lot east of the walk"),
    dict(name="N", box=(-46.0, 32.0, 150.0, 372.0), axis="ns", fill=0.6, what="north car park (169th Street)"),
    dict(name="NE", box=(28.0, 200.0, 150.0, 250.0), axis="ns", fill=0.6, what="car park west and north of the garage"),
    dict(name="NX", box=(160.0, 200.0, 250.0, 335.0), axis="ns", fill=0.6, what="car park east of University Services"),
    dict(name="FS", box=(-110.0, -45.0, -508.0, -388.0), axis="ew", fill=0.6, what="car park south of 173rd Street"),
    dict(name="RW", box=(80.0, 132.0, -500.0, -424.0), axis="ns", fill="photo",
         rows=[(88.7, 94.0, -486.95, -451.35, 13, "b"), (94.0, 99.3, -486.95, -451.35, 13, "a"),
               (109.1, 113.7, -487.15, -453.55, 12, "b")], what="residence lot west"),
    dict(name="RM", box=(160.0, 214.0, -500.0, -424.0), axis="ns", fill="photo",
         rows=[(172.6, 177.7, -485.15, -449.55, 13, "a"), (186.4, 191.6, -490.45, -452.15, 14, "b"),
               (191.6, 196.9, -490.45, -452.15, 14, "a"), (206.0, 210.5, -487.55, -451.95, 13, "b")],
         what="residence lot middle"),
    dict(name="RE", box=(214.0, 246.0, -500.0, -424.0), axis="ns", fill="photo",
         rows=[(220.4, 225.3, -486.25, -431.65, 20, "a"), (232.2, 237.0, -486.25, -441.65, 16, "b")],
         what="residence lot east"),
    dict(name="RS", box=(80.0, 246.0, -508.0, -484.0), axis="ew", fill="photo", what="residence lots, south rows"),
]
PITCH = (2.5, 2.9)            # a stall's width between line centres, metres (8.2 to 9.5 ft)
DEPTH = 5.4                   # a stall's depth from its head (18 ft), whatever length the paint has
LOT_SEED = SEED + 1
# Tall car-park light poles: (east, north) of each pole's foot, read from the 2023 15 cm photo as the south end of its
# shadow (a thin dark line 11 to 13 m long running north, ending in the shadow of the twin heads), +/- 0.5 m; the
# residence lots' (full of cars) from the heads seen from above, +/- 1 m. The poles are drawn by the landmarks layer
# (tools/unity_look/landmark_parts/car_parks.py); here no car is parked in a stall within POLE_CLEAR of one.
# Positions read off a scratch copy of that photo were moved by (+0.5, -0.85) m on 17 Dec 2026: the copy sat 0.5 m
# west and 0.85 m north of worlds_src/indiana (found by correlation with it; the 2018 lidar's poles and roofs
# agree).
LOT_POLES = [
    (3.3, 345.15), (3.3, 292.65), (3.3, 241.15), (3.3, 190.15), (29.0, 240.65),                      # north car park
    # south of Nelson
    (-28.0, -154.35), (-28.0, -209.85), (13.0, -153.85), (13.0, -210.35), (32.0, -155.35), (32.0, -209.35),
    (-42.5, -294.85), (32.5, -295.85),                                                            # the 173rd Street lots
    (62.5, 240.15), (61.5, 175.65), (98.5, 196.15), (138.5, 195.15), (32.5, 187.15), (171.5, 211.15), (191.5, 194.65),
    (175.0, 310.15), (187.5, 311.15), (196.5, 261.65),                                             # east of Services
    (-94.5, -408.85), (-90.0, -488.35), (-63.5, -432.85),                                          # south of 173rd Street
    (94.0, -448.85), (172.1, -452.85), (191.8, -455.85), (216.4, -471.7),          # residence lots (the last foot read again 25 Dec 2026: it stood on its own shadow;
    #   one at (113.9, -447.85) taken out 27 Dec 2026: the photo shows bare walk there, and a walk lamp at the lawn's edge)
]
POLE_CLEAR = 0.6                                  # metres from a stall's rectangle to a pole's centre


class CampusPhoto:
    """The whole-campus 2023 15 cm photo (worlds_src/indiana/campus_ortho_2023_15cm.jpg), read a box at a time."""

    def __init__(self, root: Path):
        from PIL import Image
        Image.MAX_IMAGE_PIXELS = None
        meta = json.loads((root / "worlds_src/indiana/meta.json").read_text())
        r = meta["campus_img_15cm"]
        e = r["ext"]
        c = math.cos(math.radians(meta["lat0"])) * 111320
        self.E0, self.E1 = (e["xmin"] - meta["lon0"]) * c, (e["xmax"] - meta["lon0"]) * c
        self.N0, self.N1 = (e["ymin"] - meta["lat0"]) * 110574, (e["ymax"] - meta["lat0"]) * 110574
        self.im = Image.open(root / "worlds_src/indiana" / r["file"]).convert("RGB")
        self.W, self.H = self.im.size
        self.sx, self.sy = (self.E1 - self.E0) / self.W, (self.N1 - self.N0) / self.H
        self.source = r["source"] + ", " + r["file"] + f" ({self.sx:.3f} x {self.sy:.3f} m per pixel)"

    def window(self, e0, e1, n0, n1):
        """(rgb, gray, paint, c0, r0) of a box: paint = how far each pixel stands out of the asphalt round it."""
        from scipy import ndimage as ndi
        c0, c1 = int((e0 - self.E0) / self.sx), int((e1 - self.E0) / self.sx)
        r0, r1 = int((self.N1 - n1) / self.sy), int((self.N1 - n0) / self.sy)
        rgb = np.asarray(self.im.crop((c0, r0, c1, r1))).astype(np.float32)
        g = rgb.mean(2)
        return rgb, g, ndi.gaussian_filter(g - ndi.median_filter(g, size=(21, 27)), 0.7), c0, r0

    def e_of(self, col):
        return self.E0 + col * self.sx

    def n_of(self, row):
        return self.N1 - row * self.sy


def _lines(cp: CampusPhoto, lot):
    """Stall lines of one box: (position across, start, end) of every straight paint run 3.6 to 12.5 m long."""
    from scipy import ndimage as ndi
    e0, e1, n0, n1 = lot["box"]
    rgb, g, th, c0, r0 = cp.window(e0, e1, n0, n1)
    ns = lot["axis"] == "ns"
    k = int(2.5 / (cp.sx if ns else cp.sy))
    op = ndi.binary_opening(th > 14, structure=np.ones((1, k)) if ns else np.ones((k, 1)))
    lab, _ = ndi.label(op)
    out = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        ys, xs = np.where(lab[sl] == i)
        if ns:
            L, T = (sl[1].stop - sl[1].start) * cp.sx, (sl[0].stop - sl[0].start) * cp.sy
            pos, a, b = cp.n_of(r0 + sl[0].start + ys.mean() + 0.5), cp.e_of(c0 + sl[1].start), cp.e_of(c0 + sl[1].stop)
        else:
            L, T = (sl[0].stop - sl[0].start) * cp.sy, (sl[1].stop - sl[1].start) * cp.sx
            pos, a, b = cp.e_of(c0 + sl[1].start + xs.mean() + 0.5), cp.n_of(r0 + sl[0].stop), cp.n_of(r0 + sl[0].start)
        if 3.6 <= L <= 12.5 and T <= 0.5:
            out.append((pos, a, b))
    return out, (rgb, g, th, c0, r0)


def _car_bodies(rgb, g):
    """What stands out of the asphalt (brighter, darker or coloured) and survives a 0.4 m erosion: car bodies."""
    from scipy import ndimage as ndi
    dev = (np.abs(g - float(np.median(g))) > 24) | (rgb.max(2) - rgb.min(2) > 30)
    dev = ndi.binary_fill_holes(ndi.binary_closing(dev, iterations=2))       # a car's outline and glass, filled
    return ndi.binary_erosion(dev, iterations=3)


def _overlap(s, q):
    """Square metres two stalls share."""
    de = min(s["e_max"], q["e_max"]) - max(s["e_min"], q["e_min"])
    dn = min(s["n_max"], q["n_max"]) - max(s["n_min"], q["n_min"])
    return max(0.0, de) * max(0.0, dn)


def measure_lot(cp: CampusPhoto, lot, ground: "Ground"):
    """Stalls of one car park. A line over 8 m is two stalls head to head, split in its middle; lines are grouped into
    rows by where they start and end; a gap of two to four pitches in a row is filled with the missing lines (worn
    paint), never more. The head is the end with raised ground (kerb, island) just beyond it, else the split's
    middle, else the end with paint beyond it (a head line), else the first end."""
    lines, (rgb, g, th, c0, r0) = _lines(cp, lot)
    ns = lot["axis"] == "ns"
    if lot.get("rows"):                       # rows read by eye where parked cars hide most of the paint
        lines = [(p, a, b) for a, b, p0, p1, n, _ in lot["rows"] for p in np.linspace(p0, p1, n + 1)]
    segs = []
    for p, a, b in lines:
        if b - a > 8.0 and not lot.get("rows"):
            m = (a + b) / 2
            segs += [(p, a, m, "b"), (p, m, b, "a")]
        else:
            segs.append((p, a, b, None))
    groups = []
    for s in sorted(segs, key=lambda s: s[0]):
        for gr in groups:
            if abs(gr[-1][1] - s[1]) < 0.9 and abs(gr[-1][2] - s[2]) < 0.9 and s[0] - gr[-1][0] < 4.5 * PITCH[1]:
                gr.append(s)
                break
        else:
            groups.append([s])

    def val(img, e, n):
        x, y = int((e - cp.E0) / cp.sx) - c0, int((cp.N1 - n) / cp.sy) - r0
        return img[min(max(y, 0), img.shape[0] - 1), min(max(x, 0), img.shape[1] - 1)]

    def at(pos, t):
        return (t, pos) if ns else (pos, t)

    stalls = []
    for gi, gr in enumerate(groups):
        if len(gr) < 2:
            continue
        gaps = [v[0] - u[0] for u, v in zip(gr, gr[1:]) if PITCH[0] <= v[0] - u[0] <= PITCH[1]]
        if not gaps:
            continue
        pitch = float(np.median(gaps))
        a, b = float(np.median([s[1] for s in gr])), float(np.median([s[2] for s in gr]))
        split = next((s[3] for s in gr if s[3]), None)
        pos = [gr[0][0]]
        for u, v in zip(gr, gr[1:]):
            k = int(round((v[0] - u[0]) / pitch))
            if 2 <= k <= 4 and abs(v[0] - u[0] - k * pitch) < 0.3:
                pos += [u[0] + j * (v[0] - u[0]) / k for j in range(1, k)]
            pos.append(v[0])
        mid = sum(pos) / len(pos)
        raised = []
        for end, beyond in ((a, a - 0.7), (b, b + 0.7)):
            h = ground.height(*at(mid, beyond))
            raised.append(h is None or h > 0.1)
        paint = [np.mean([val(th, *at(p, t)) for p in pos for t in ts]) for ts in ((a - 0.5, a - 1.0), (b + 0.5, b + 1.0))]
        given = next((r[5] for r in lot.get("rows", ()) if abs(r[0] - a) < 0.3 and abs(r[1] - b) < 0.3), None)
        if given:
            head = given
        elif raised[0] != raised[1]:
            head = "a" if raised[0] else "b"
        elif split:
            head = split
        else:
            head = "a" if paint[0] >= paint[1] else "b"
        if head == "a":                       # paint stops short of a stall's open end: a stall is 5.4 m deep at least
            b = max(b, a + DEPTH)
        else:
            a = min(a, b - DEPTH)
        for k, (p0, p1) in enumerate(zip(pos, pos[1:])):
            if not PITCH[0] <= p1 - p0 <= PITCH[1]:
                continue
            s = dict(row=f"{lot['name']}{gi:02d}", k=k, lot=lot["name"])
            if ns:
                s.update(e_min=a, e_max=b, n_min=p0, n_max=p1, head="w" if head == "a" else "e",
                         nose=(-1.0, 0.0) if head == "a" else (1.0, 0.0))
            else:
                s.update(e_min=p0, e_max=p1, n_min=a, n_max=b, head="s" if head == "a" else "n",
                         nose=(0.0, -1.0) if head == "a" else (0.0, 1.0))
            stalls.append(s)
    # what is in each stall on the photo: hatching (thin stripes), a car (a body that survives a 0.4 m erosion),
    # the blue of an accessible stall
    from scipy import ndimage as ndi
    bodies = _car_bodies(rgb, g)
    for s in stalls:
        x0, x1 = int((s["e_min"] + 0.45 - cp.E0) / cp.sx) - c0, int((s["e_max"] - 0.45 - cp.E0) / cp.sx) - c0
        y0, y1 = int((cp.N1 - s["n_max"] + 0.45) / cp.sy) - r0, int((cp.N1 - s["n_min"] - 0.45) / cp.sy) - r0
        win = (slice(max(0, y0), max(1, y1)), slice(max(0, x0), max(1, x1)))
        body = bodies[win]
        blue = (rgb[win][..., 2] > rgb[win][..., 0] + 18) & (rgb[win][..., 2] > 110)
        s["paint_fraction"] = float((th[win] > 20).mean()) if th[win].size else 0.0
        s["photo_car"] = bool(body.size and body.mean() > 0.12)
        s["accessible"] = bool(blue.size and blue.mean() > 0.03)
        s["hatched"] = not s["photo_car"] and s["paint_fraction"] > 0.10
    return stalls


# ----------------------------------------------------------------------------------------------------------------
# data: furniture at known places, lamp posts with coordinates
# ----------------------------------------------------------------------------------------------------------------
def placed_furniture(ue: Path, root: Path):
    truth = json.loads((ue / "truth.json").read_text())
    placed = [c for c in truth["clutter"] if c.get("placed")]
    d = yaml.safe_load((root / "worlds_src/pnw_hammond_building_details.yaml").read_text())
    entries = list(d.get("furniture") or [])
    for name, b in (d.get("buildings") or {}).items():
        entries += [dict(f, building=name) for f in (b.get("furniture") or [])]
    assert len(entries) == len(placed), (len(entries), len(placed))
    out = []
    for c, f in zip(placed, entries):
        assert f["kind"] == c["kind"] and abs(f["at"][0] - c["x"]) < 0.01 and abs(f["at"][1] - c["y"]) < 0.01, (c, f)
        out.append(dict(kind=c["kind"], e=c["x"], n=c["y"], yaw=c["yaw"], approximate=True,
                        source="worlds_src/pnw_hammond_building_details.yaml: " + " ".join(str(f.get("source", "")).split())[:230]))
    return out, truth


# Coordinates the survey notes give for the object itself (not for a camera). All are approximate; the quote says how.
SURVEY_POSTS = [
    dict(kind="lamp_post", e=-65.9, n=-134.3, approximate=False,
         source="worlds_src/pnw_hammond_building_details.yaml seen_not_built_elsewhere: dark mark on the 2023 15 cm photo at "
                "[-65.9, -134.3]; worlds_src/street_view/satellite_view_2026-12-09.yaml sat-01: a lamp post stands there (+/- 0.3 m)"),
    dict(kind="lamp_post", e=-47.3, n=-39.4, approximate=True,
         source="worlds_src/street_view/pass2_sulb_route.yaml: slim pole in the lawn wedge where two walkways fork, near [-47.3, -39.4]"),
    dict(kind="lamp_post", e=-111.0, n=244.0, approximate=True,
         source="worlds_src/street_view/northwest.yaml: on the lawn at about [-111, 244], pale tapered pole beside the walk junction"),
    dict(kind="lamp_post", e=-63.0, n=256.0, approximate=True,
         source="worlds_src/street_view/northwest.yaml: pale pole at about [-63, 256]"),
    # The survey's "near [175, 305] and [190, 308]" stood both in the car park's aisle. Where the poles are: their
    # feet and long shadows on the 2023 15 cm photo, in the planting strip in front of the stalls (19 Dec, +/- 0.3 m).
    dict(kind="lamp_post", e=175.1, n=310.2, approximate=True,
         source="worlds_src/street_view/pass2_buildings.yaml: tall poles in the planting islands near [175, 305] and [190, 308]; "
                "placed on the pole's foot in the planting strip on the 2023 15 cm photo, [175.1, 310.2] +/- 0.3 m"),
    dict(kind="lamp_post", e=193.6, n=310.2, approximate=True,
         source="worlds_src/street_view/pass2_buildings.yaml: tall poles in the planting islands near [175, 305] and [190, 308]; "
                "placed on the pole's foot in the planting strip on the 2023 15 cm photo, [193.6, 310.2] +/- 0.3 m"),
    dict(kind="sign_post", e=-46.0, n=196.0, approximate=True,
         source="worlds_src/street_view/northwest.yaml: campus map board on posts beside the walk at about [-46, 196]"),
]


# ----------------------------------------------------------------------------------------------------------------
# GLB writer
# ----------------------------------------------------------------------------------------------------------------
def to_gltf(P):
    """Campus local (east, north, up) -> glTF (X = -east, Y = up, Z = north); a proper rotation, windings kept."""
    return np.stack([-P[:, 0], P[:, 2], P[:, 1]], 1)


def material_def(name):
    if name in MATERIALS:
        c, mt, ro, em = MATERIALS[name]
        return c, mt, ro, em
    c, mt, ro = CAR_COLOURS[name]
    return c, mt, ro, None


def write_glb(path: Path, nodes: list, models: dict, root_name: str, copyright_text: str, extras: dict):
    """nodes: [{name, key, e, n, u, yaw}], models: key -> {material: (P, N, I)} in the local campus frame."""
    g = pygltflib.GLTF2()
    g.asset = pygltflib.Asset(version="2.0", generator=GENERATOR + " (pnw-delivery-robot)", copyright=copyright_text,
                              extras=extras)
    blob = bytearray()

    def add_view(arr, target):
        data = arr.tobytes()
        while len(blob) % 4:
            blob.append(0)
        g.bufferViews.append(pygltflib.BufferView(buffer=0, byteOffset=len(blob), byteLength=len(data), target=target))
        blob.extend(data)
        return len(g.bufferViews) - 1

    mat_index = {}

    def mat_of(name):
        if name not in mat_index:
            c, mt, ro, em = material_def(name)
            m = pygltflib.Material(name=name, pbrMetallicRoughness=pygltflib.PbrMetallicRoughness(
                baseColorFactor=[c[0], c[1], c[2], 1.0], metallicFactor=mt, roughnessFactor=ro), doubleSided=False)
            if em:
                m.emissiveFactor = list(em)
            g.materials.append(m)
            mat_index[name] = len(g.materials) - 1
        return mat_index[name]

    mesh_index = {}
    for key, model in models.items():
        prims = []
        for mat in sorted(model):
            P, N, I = model[mat]
            Pg, Ng = to_gltf(P).astype(np.float32), to_gltf(N).astype(np.float32)
            Ii = I.astype(np.uint32).reshape(-1)
            vp = add_view(Pg, pygltflib.ARRAY_BUFFER)
            vn = add_view(Ng, pygltflib.ARRAY_BUFFER)
            vi = add_view(Ii, pygltflib.ELEMENT_ARRAY_BUFFER)
            g.accessors.append(pygltflib.Accessor(bufferView=vp, componentType=pygltflib.FLOAT, count=len(Pg), type="VEC3",
                                                  min=[float(v) for v in Pg.min(0)], max=[float(v) for v in Pg.max(0)]))
            ap = len(g.accessors) - 1
            g.accessors.append(pygltflib.Accessor(bufferView=vn, componentType=pygltflib.FLOAT, count=len(Ng), type="VEC3"))
            an = len(g.accessors) - 1
            g.accessors.append(pygltflib.Accessor(bufferView=vi, componentType=pygltflib.UNSIGNED_INT, count=len(Ii),
                                                  type="SCALAR", min=[int(Ii.min())], max=[int(Ii.max())]))
            ai = len(g.accessors) - 1
            prims.append(pygltflib.Primitive(attributes=pygltflib.Attributes(POSITION=ap, NORMAL=an), indices=ai,
                                             material=mat_of(mat)))
        g.meshes.append(pygltflib.Mesh(name="mesh_" + key, primitives=prims))
        mesh_index[key] = len(g.meshes) - 1
    g.nodes.append(pygltflib.Node(name=root_name))                        # 0: root at identity, no scale
    g.nodes.append(pygltflib.Node(name="anchor_origin", translation=[0.0, 0.0, 0.0]))
    kids = [1]
    for nd in nodes:
        h = nd["yaw"] / 2
        g.nodes.append(pygltflib.Node(name=nd["name"], mesh=mesh_index[nd["key"]],
                                      translation=[-nd["e"], nd["u"], nd["n"]],
                                      rotation=[0.0, math.sin(h), 0.0, math.cos(h)]))
        kids.append(len(g.nodes) - 1)
    g.nodes[0].children = kids
    g.scenes = [pygltflib.Scene(name="props", nodes=[0])]
    g.scene = 0
    g.buffers = [pygltflib.Buffer(byteLength=len(blob))]
    g.set_binary_blob(bytes(blob))
    g.save_binary(str(path))


# ----------------------------------------------------------------------------------------------------------------
# the build
# ----------------------------------------------------------------------------------------------------------------
TYPICAL_NOTE = "typical, not measured"


def build(truth_dir: Path, ue: Path, out_dir: Path, kit: Path | None = None, fill: float = 0.65):
    manifest = json.loads((truth_dir / "campus_manifest.json").read_text())
    ground = Ground(truth_dir / "campus.glb")
    route = [(w["e"], w["n"]) for w in manifest["route"]["waypoints"]]
    regions = solid_regions(manifest)
    rng = np.random.RandomState(SEED)
    cache = {}

    def model(kind, colour=None):
        key = kind if not colour else f"{kind}__{colour}"
        if key not in cache:
            cache[key] = build_model(kind, colour)
        return key, cache[key]

    instances, skipped = [], []
    counters = {}

    def place(kind, e, n, yaw, source, approximate, colour=None, flat_tol=None, extra=None, name=None, route_clear=True):
        key, mod = model(kind, colour)
        label = kind
        counters[label] = counters.get(label, 0)
        nm = name or f"props_{kind}_{counters[label]:03d}"
        why = None
        u = ground.height(e, n)
        fp = footprint(mod, e, n, yaw)
        if u is None:
            why = "no truth-layer ground under it"
        else:
            hs = [ground.height(float(x), float(y)) for x, y in fp]
            if any(h is None for h in hs):
                why = "part of its footprint is off the truth layer's ground"
            else:
                spread = max(abs(h - u) for h in hs)
                if flat_tol is not None and spread > flat_tol:
                    why = f"ground under its footprint is not flat ({spread:.3f} m)"
        if why is None:
            b = in_solid(e, n, regions) or next((in_solid(float(x), float(y), regions) for x, y in fp
                                                  if in_solid(float(x), float(y), regions)), None)
            if b:
                why = f"inside the outline of {b}"
        if why is None and route_clear and any(poly_seg_cross(fp, route[i], route[i + 1]) for i in range(len(route) - 1)):
            why = "on the route's centreline"
        if why:
            skipped.append(dict(kind=kind, e=round(e, 2), n=round(n, 2), reason=why, source=source))
            return None
        counters[label] += 1
        bmin, bmax = model_bounds(mod)
        inst = dict(name=nm, kind=kind, key=key, e=float(e), n=float(n), u=float(u), yaw=float(yaw), source=source,
                    approximate=bool(approximate), colour=colour or "", spread=round(float(spread), 4),
                    size=[round(float(bmax[i] - bmin[i]), 3) for i in range(3)])
        inst.update(extra or {})
        instances.append(inst)
        return inst

    # 1. furniture at known places (the truth layer's Furniture group, all of it)
    placed, truth = placed_furniture(ue, ROOT)
    for f in placed:
        place(f["kind"], f["e"], f["n"], f["yaw"], f["source"], True, route_clear=False)
    # 2. survey coordinates: lamp posts, a map board
    for s in SURVEY_POSTS:
        yaw = 0.0
        if s["kind"] == "lamp_post":                              # the arm reaches towards the nearest bit of route
            best = min(route, key=lambda p: math.hypot(p[0] - s["e"], p[1] - s["n"]))
            yaw = math.atan2(best[1] - s["n"], best[0] - s["e"])
        place(s["kind"], s["e"], s["n"], yaw, s["source"], s["approximate"])
    # 3. the car park beside the main walk, from the 2023 photo
    ph = Photo(ROOT)
    rows, stalls = measure_stalls(ph)
    classify_stalls(ph, stalls)
    symbols = measure_symbols(ph)
    for e, n in symbols:                                          # one short sign post at the head of each accessible stall
        place("sign_post", -64.55, n, 0.0, "worlds_src/street_view/satellite_view_2026-12-09.yaml sat-02 (a short post at the "
              "head of every accessible stall, on the apron's edge): stall found from its symbol in the 2023 15 cm photo",
              True, extra=dict(stall_n=round(n, 2)))
    # The square pale islands with a dark dot in the middle (measure_islands) are storm-drain pads with a round grate
    # (parking video P 0:05, Sep 2023), not light-pole bases: the car-park light poles are in the landmarks layer
    # (tools/unity_look/landmark_parts/car_parks.py), each where the photo shows its head and the head's shadow.
    trunks = [(c["x"], c["y"], c["radius"]) for c in truth["clutter"] if c.get("kind") == "tree"]

    def usable(s):
        """None when a car may stand in stall s, else why not (the stall's status)."""
        ce, cn = (s["e_min"] + s["e_max"]) / 2, (s["n_min"] + s["n_max"]) / 2
        # the lines stand on the kerb / the walk's edge, so test the inside of the stall (0.4 m in from the lines and ends)
        corners = [(s["e_min"] + 0.4, s["n_min"] + 0.4), (s["e_min"] + 0.4, s["n_max"] - 0.4),
                   (s["e_max"] - 0.4, s["n_min"] + 0.4), (s["e_max"] - 0.4, s["n_max"] - 0.4), (ce, cn)]
        hs = [ground.height(x, y) for x, y in corners]
        if any(h is None for h in hs) or max(hs) - min(hs) > 0.01 or abs(hs[-1]) > 0.01:
            return "not car surface in the truth layer"
        if in_solid(ce, cn, regions) or any(in_solid(x, y, regions) for x, y in corners):
            return "inside a building outline"
        if any(math.hypot(ce - tx, cn - ty) < tr + 2.0 for tx, ty, tr in trunks):
            return "a tree trunk stands in it"
        c = POLE_CLEAR
        if any(s["e_min"] - c < px < s["e_max"] + c and s["n_min"] - c < py < s["n_max"] + c for px, py in LOT_POLES):
            return "skipped: a car-park light pole stands at its head (landmarks layer)"
        return None

    colours = list(CAR_WEIGHTS)
    cw = np.array([CAR_WEIGHTS[c] for c in colours], float)
    cw /= cw.sum()

    def park(s, r, where):
        """Put a car into stall s, nose to its head end; r = (type, colour, gap_u, lat_u, yaw_u) drawn for the stall."""
        t, colour, gap_u, lat_u, yaw_u = r
        depth = (s["e_max"] - s["e_min"]) if s["nose"][0] != 0 else (s["n_max"] - s["n_min"])
        width = (s["n_max"] - s["n_min"]) if s["nose"][0] != 0 else (s["e_max"] - s["e_min"])
        # the chosen type, or the next shorter one when it would overhang the stall's two ends
        order = [CAR_TYPES[t]] + [k for k in ("car_suv", "car_sedan") if k != CAR_TYPES[t]]
        kind = mod = None
        for cand in order:
            _, cm = model(cand, colour)
            lo_, hi_ = model_bounds(cm)
            if depth - float(hi_[0] - lo_[0]) >= 0.12 and width - 0.12 - float(hi_[1] - lo_[1]) >= 0.2:
                kind, mod = cand, cm
                break
        if kind is None:
            s["status"] = "too short for a car"
            return
        bmin, bmax = model_bounds(mod)
        L, W = float(bmax[0] - bmin[0]), float(bmax[1] - bmin[1])
        nose = np.array(s["nose"], float)
        room = depth - L - 0.05                                   # what is left of the stall after the car and a 5 cm margin
        gap = min(room, 0.35 + gap_u * 0.30)
        mid_e, mid_n = (s["e_min"] + s["e_max"]) / 2, (s["n_min"] + s["n_max"]) / 2
        head = {"w": (s["e_min"], mid_n), "e": (s["e_max"], mid_n), "s": (mid_e, s["n_min"]),
                "n": (mid_e, s["n_max"])}[s["head"]]
        slack = max(0.0, (width - 0.12 - W) / 2 - 0.05)
        side = np.array([-nose[1], nose[0]])
        ctr = np.array(head) - nose * (gap + L / 2) + side * lat_u * min(slack, 0.16)
        yaw = math.atan2(nose[1], nose[0]) + math.radians(1.2) * yaw_u
        inst = place(kind, float(ctr[0]), float(ctr[1]), yaw, "stall " + s["id"] + " of " + where, False, colour=colour,
                     flat_tol=0.01, name=f"props_car_{s['id'].lower()}", extra=dict(stall=s["id"], car_type=kind,
                                                                                    depth_gap_m=round(gap, 2)))
        if inst:
            s["status"], s["car"] = "filled", inst["name"]
        else:                                                      # the reason is the last entry of `skipped`
            s["status"] = "not car surface in the truth layer" if "ground" in skipped[-1]["reason"] else "skipped: " + skipped[-1]["reason"]

    def draw(rr):
        return (rr.choice(len(CAR_TYPES), p=CAR_TYPE_P), colours[rr.choice(len(colours), p=cw)], rr.uniform(),
                rr.uniform(-1, 1), rr.uniform(-1, 1))

    # cars: eligible stalls first
    eligible = []
    for i, s in enumerate(stalls):
        s["id"] = f"{s['row']}_{s['k']:02d}"
        s["status"] = "hatched" if s["hatched"] else "open"
        if s["hatched"]:
            continue
        why = usable(s)
        if why:
            s["status"] = why
            continue
        eligible.append(s)
    nfill = int(round(fill * len(eligible)))
    chosen = set(rng.permutation(len(eligible))[:nfill].tolist())
    for idx, s in enumerate(eligible):
        r = draw(rng)                                             # drawn for every stall: a fixed seed
        if idx not in chosen:
            s["status"] = "empty"
            continue
        park(s, r, "the car park east of the main walk (2023 15 cm photo); car chosen with a fixed seed")

    # 4. every other car park, from the whole-campus photo (LOTS): the photo's own cars, then a weekday's share
    lot_rng = np.random.RandomState(LOT_SEED)
    lot_info = []
    try:
        cp = CampusPhoto(ROOT)
    except FileNotFoundError:
        cp = None
    measured = []
    for lot in LOTS if cp else []:                     # a row read twice (two boxes, or two groups of one row's lines)
        got = []                                      # keeps its first reading: stalls never overlap
        for s in measure_lot(cp, lot, ground):
            if all(_overlap(s, q) < 0.5 for q in stalls + [q for _, g in measured for q in g] + got):
                got.append(s)
        measured.append((lot, got))
    for lot, got in measured:
        el = []
        for s in got:
            s["id"] = f"{s['row']}_{s['k']:02d}"
            if s["hatched"]:
                s["status"] = "hatched"
                continue
            s["status"] = "open" if s["accessible"] and not s["photo_car"] else (usable(s) or "")
            if not s["status"]:
                el.append(s)
        seen = [i for i, s in enumerate(el) if s["photo_car"]]
        want = len(seen) if lot["fill"] == "photo" else max(len(seen), int(round(lot["fill"] * len(el))))
        rest = [i for i in lot_rng.permutation(len(el)).tolist() if i not in set(seen)]
        chosen = set(seen + rest[:want - len(seen)])
        for i, s in enumerate(el):
            r = draw(lot_rng)
            if i not in chosen:
                s["status"] = "empty"
                continue
            why = "a car there on the photo" if s["photo_car"] else "a weekday guess"
            park(s, r, f"the {lot['what']} (2023 15 cm photo: {why})")
        stalls += got
        lot_info.append(dict(name=lot["name"], what=lot["what"], fill=str(lot["fill"]), stalls=len(got), usable=len(el),
                             on_photo=len(seen), filled=sum(1 for s in got if s.get("status") == "filled")))
    # -------------------------------------------------------------------------------------------------------------
    models_used = {}
    for inst in instances:
        models_used[inst["key"]] = cache[inst["key"]]
    out_dir.mkdir(parents=True, exist_ok=True)
    copyright_text = ("Models made in code (tools/unity_look/props.py), no third-party assets. Positions: generator run "
                      "(worlds_src/pnw_hammond_building_details.yaml), Street View survey notes, and the Indiana GIO orthophoto "
                      "2023 (IndianaMap, Lake County, 6-inch), CC0, for the stall lines.")
    glb_path = out_dir / "campus_props.glb"
    write_glb(glb_path, instances, models_used, "CampusProps", copyright_text,
              {"layer": "props", "units": "metres", "axes": "X = -east, Y = up, Z = north (right-handed)"})
    # ---- manifest ----
    kinds = {}
    for k in KINDS:
        bm = None
        key, mod = model(k, "car_white" if k.startswith("car_") else None)
        bmin, bmax = model_bounds(mod)
        kinds[k] = dict(kind=k, count=sum(1 for i in instances if i["kind"] == k), collider=KINDS[k][1], surface=KINDS[k][2],
                        size_x_m=round(float(bmax[0] - bmin[0]), 2), size_y_m=round(float(bmax[1] - bmin[1]), 2),
                        size_z_m=round(float(bmax[2] - bmin[2]), 2), size_note=TYPICAL_NOTE, triangles=model_tris(mod))
    try:
        sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        sha = "unknown"
    man = {
        "schema": 1, "layer": "props", "units": "metres", "generator": GENERATOR,
        "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source_commit": sha,
        "simulation_only": True, "hides_render_groups": ["Furniture"], "replaces_collider_groups": ["Furniture"],
        "seed": SEED, "car_fill_target": fill,
        "nodes": [dict(name=i["name"], category=KINDS[i["kind"]][3], render=True, collider=KINDS[i["kind"]][1],
                       surface=KINDS[i["kind"]][2], static=True, kind=i["kind"], e=round(i["e"], 3), n=round(i["n"], 3),
                       u=round(i["u"], 4), yaw_deg=round(math.degrees(i["yaw"]), 2), size_x_m=i["size"][0],
                       size_y_m=i["size"][1], size_z_m=i["size"][2], size_note=TYPICAL_NOTE,
                       ground_spread_m=i["spread"], approximate=i["approximate"], colour=i["colour"],
                       stall=i.get("stall", ""), source=i["source"]) for i in instances],
        "kinds": list(kinds.values()),
        "stalls": [dict(id=s["id"], row=s["row"], status=s["status"], car=s.get("car", ""), e_min=round(s["e_min"], 3),
                        e_max=round(s["e_max"], 3), n_min=round(s["n_min"], 3), n_max=round(s["n_max"], 3),
                        nose_e=s["nose"][0], nose_n=s["nose"][1], paint_fraction=round(s["paint_fraction"], 3),
                        lot=s.get("lot", "W"), on_photo=bool(s.get("photo_car", False))) for s in stalls],
        "stall_rows": [dict(name=r["name"], axis=r["axis"], lines=r["count_lines"], pitch_m=round(r["pitch_m"], 3),
                            fit_residual_m=round(r["fit_resid_m"], 3)) for r in rows],
        "stall_source": ph.source + ": painted stall lines read as brightness peaks across each row of lines, a straight "
                        "pitch fitted through them (+/- 0.15 m); the ends from where the paint stops; hatched intervals "
                        "and accessible stalls get no car; two groups of stalls east of x = -31 are outside the 15 cm photo",
        "lots": lot_info,
        "lots_source": (cp.source if cp else "the whole-campus photo is not in this checkout") + ": every other car park "
                       "(LOTS): stall lines are straight paint runs 3.6 to 12.5 m long (a run over 8 m is two stalls head "
                       "to "
                       "head), grouped into rows by their ends, 2.45 to 2.95 m apart, a gap of two to four stalls filled "
                       "(worn paint); a car on the photo is a body that survives a 0.4 m erosion of what stands out of the "
                       "asphalt; stalls with blue paint (accessible) and hatched ones get no car. The photo was taken on a "
                       "day the teaching lots were nearly empty: there a weekday share (LOTS fill, a guess) is filled, the "
                       "photo's own cars first; the residence lots keep exactly the photo's cars",
        "skipped": skipped,
        "materials": [dict(name=n, source="procedural, tools/unity_look/props.py") for n in sorted(
            {m for mod in models_used.values() for m in mod})],
        "animations": [],
    }
    (out_dir / "campus_props_manifest.json").write_text(json.dumps(man, indent=1))
    info = dict(instances=len(instances), skipped=skipped, glb_bytes=glb_path.stat().st_size,
                kinds={k: v["count"] for k, v in kinds.items()}, stalls=len(stalls), eligible=len(eligible),
                rows=rows, symbols=len(symbols), lots=lot_info)
    if kit:
        build_kit(kit)
    return info


def build_kit(path: Path):
    """One of every kind, lined up on flat ground (pictures only): rows of short furniture, tall posts and cars."""
    layout = [("bench", 0), ("slab_bench", 0), ("round_table", 0), ("picnic_table", 0), ("bin", 0), ("bollard", 1),
              ("planter_round", 1), ("planter_rect", 1), ("bike_rack", 1), ("wheel_stop", 1), ("sign_post", 2), ("lamp_post", 2),
              ("light_pole", 2)]
    nodes, models = [], {}
    xs = {0: 0.0, 1: 0.0, 2: 0.0}
    rown = {0: 0.0, 1: 3.6, 2: 9.0}
    for kind, row in layout:
        models[kind] = build_model(kind)
        bmin, bmax = model_bounds(models[kind])
        wx = max(bmax[0] - bmin[0], bmax[1] - bmin[1])
        nodes.append(dict(name="kit_" + kind, key=kind, e=xs[row] + wx / 2, n=rown[row], u=0.0,
                          yaw=math.radians(-90) if kind == "sign_post" else 0.0))
        xs[row] += wx + 1.2
    for ti, kind in enumerate(CAR_TYPES):
        for ci, colour in enumerate(("car_white", "car_blue", "car_red")):
            key = f"{kind}__{colour}"
            models[key] = build_model(kind, colour)
            nodes.append(dict(name=f"kit_{key}", key=key, e=ci * 6.4, n=15.0 + ti * 4.2, u=0.0, yaw=0.0))
    write_glb(path, nodes, models, "KitRoot", "tools/unity_look/props.py", {})


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--truth", default=str(ROOT / "unity/com.pnw.campus-sim/Campus"))
    ap.add_argument("--from", dest="ue", default=str(ROOT / "build/campus"), help="a run of tools/gen_campus.py (truth.json)")
    ap.add_argument("--out", default=str(ROOT / "unity/com.pnw.campus-sim/Campus"))
    ap.add_argument("--kit", default=None, help="also write a lineup of every model, for pictures")
    ap.add_argument("--fill", type=float, default=0.65, help="share of the eligible stalls that get a car")
    a = ap.parse_args()
    info = build(Path(a.truth), Path(a.ue), Path(a.out), Path(a.kit) if a.kit else None, a.fill)
    print(json.dumps({k: v for k, v in info.items() if k != "rows"}, indent=1, default=str))
    for r in info["rows"]:
        print("row", r["name"], {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k != "name"})


if __name__ == "__main__":
    sys.exit(main())
