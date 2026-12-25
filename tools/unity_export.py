#!/usr/bin/env python3
"""Export the PNW Hammond campus to Unity at exactly 1:1 scale (1 unit = 1 metre, no scale factors).

    python tools/unity_export.py                     # runs tools/gen_campus.py into a temp folder, then exports
    python tools/unity_export.py --from /tmp/ue      # reuse a generator run (see GEN_ARGS below for its command)
    python tools/unity_export.py --out /tmp/out --crowns none

The campus generator (tools/gen_campus.py, worlds_src/) stays the source of truth. This tool reads what it
writes: the SDF world (models, links, visual and collision poses; box, cylinder, sphere, plane, polyline and
mesh geometry; colours and albedo maps), the OBJ meshes and textures of the ground model, truth.json,
route.json and levels.npz. It writes into --out (default unity/com.pnw.campus-sim/Campus/):

    campus.glb              glTF 2.0 binary, textures embedded
    campus_manifest.json    what every node is, the buildings, their doors, the route (Unity JsonUtility
                            friendly: objects and flat arrays only)
    cart.json               the cart's numbers from params/cart.yaml

FRAMES. Campus frame (the generator's): e east, n north, u up, metres, origin at the SULB centroid.
glTF: X = -e, Y = u, Z = n (right-handed; a rotation, so winding and normals carry over). A standard glTF
import into Unity negates X, which gives Unity X = east, Y = up, Z = north. The four anchor nodes let a
Unity script check this.

HOLLOW BUILDINGS. Gazebo has every building as a solid block. Here each of them is a shell: walls WALL_T
thick on the inside of the outline, a roof slab ROOF_T thick with its top at the building height, a floor
slab from u = 0 up to FLOOR_ABOVE_GROUND above the local ground, and nothing inside. How:
  * the outline is the SDF polyline (14 buildings) or the union of the SDF slab boxes (the 3 buildings with an
    open ground floor or a courtyard, snapped to the corner coordinates in truth.json because the SDF rounds
    box centres to 1 cm);
  * every outline edge gets its own wall prism, mitred at both ends with its neighbours (the inward offset of
    the outline, edge by edge). Inner corners, courtyards and the back wall of a covered walkway are outline
    edges like any other, so concave footprints and holes need no special case;
  * where a clean inward offset fails (an edge too short to survive it, or two walls closer than twice the
    wall thickness) the prisms of the edges involved overlap or shrink to a triangle: the walls are then the
    union of those prisms, still WALL_T thick wherever there is room, and the building is listed with
    "offset_clean": false in the manifest;
  * above an open ground floor the upper storeys are closed underneath by a soffit slab WALL_T thick whose
    underside is at the clear height the generator used.
The 169th St. Parking Garage is a shell like the others. The Street View notes say it is an open parking
structure (decks, open sides with grilles, stair towers); none of that has a measured height or place, so none
of it is built: the manifest says so in the building's "source_notes".

LOOKS THAT ONLY WORKED BECAUSE GAZEBO'S BLOCKS WERE SOLID. The generator's building fronts are thin panels
standing a few centimetres off each wall, and its floor pads under open ground floors are boxes at the floor's
height. Inside a solid block a stray piece was hidden; inside a hollow shell it is not. So:
  * front panels are clipped to open air (clip_to_open_air): whatever part of a panel lies inside any
    building's storey outline is dropped. That is the part buried in the wall of a building that abuts this
    one, and the part of a ground-floor back wall's panel that runs up past the open floor's ceiling into the
    storey above;
  * a floor pad is cut back to the open floor (clip_pad): the generator draws it as the bounding box of the open
    area, which at Gyte runs 1.5 m x 10.5 m into the east wing at the shell floor's own height.

DOORS. Cut only where a door position with coordinates and a source is written down in
worlds_src/pnw_hammond_building_details.yaml (`doors` with `at`) or worlds_src/pnw_hammond_extra.yaml
(`endpoints.*.door`). Street View notes (worlds_src/street_view/*.yaml) never give a position or a length (team
rule, street-view-survey skill), so no door is cut from them, even where a note's words carry a coordinate. They
go into the manifest per building as "entrances_noted": wall side, where along it in words (any coordinate in
the words left out), kind, imagery date and source file, for a person to place later from a measured source.

Dependencies: numpy, pyyaml, pillow. Simulation only: nothing here is measured on site.
"""
from __future__ import annotations

import argparse
import copy
import datetime
import json
import math
import re
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "worlds_src"
DEFAULT_OUT = ROOT / "unity/com.pnw.campus-sim/Campus"

WALL_T = 0.30                 # m, exterior wall thickness (task: 0.30)
ROOF_T = 0.30                 # m, roof slab thickness, top at the building height (task: 0.30)
FLOOR_ABOVE_GROUND = 0.010    # m, floor top above the local ground: the same 10 mm the generator gives the
#                               floor pads under roofs (campus_buildings.sdf: ground_z + 0.010), which keeps
#                               the floor above the ground picture (drawn 3 and 6 mm above the ground)
DOOR_W, DOOR_H = 1.8, 2.1     # m, default opening (task)
DOOR_SNAP = 0.75              # m: a written position counts as "on a wall" within this distance. Positions in
#                               the street-view notes are whole metres, so up to 0.71 m of rounding
DOOR_END_GAP = 0.05           # m of wall left between an opening and the end of its wall's inner face
MATTE_ROUGHNESS = 0.9         # for SDF materials without a <pbr> block (chosen here, not from the SDF)
CYL_SEGMENTS = 24             # sides of an exported cylinder (inscribed: corners at the SDF radius)
GROUPS = ("Anchors", "Ground", "Curbs", "Trees", "Buildings", "Structures", "Furniture", "Collision")
ANCHORS = (("anchor_origin", 0.0, 0.0, 0.0), ("anchor_east_100", 100.0, 0.0, 0.0),
           ("anchor_north_100", 0.0, 100.0, 0.0), ("anchor_up_10", 0.0, 0.0, 10.0))
FACING = {"north": (0.0, 1.0), "south": (0.0, -1.0), "east": (1.0, 0.0), "west": (-1.0, 0.0)}
# What the sources say about a building that this export does not build (manifest "source_notes").
SOURCE_NOTES = {
    "169th St. Parking Garage": (
        "An open parking structure by the Street View notes (worlds_src/street_view/east_south.yaml, "
        "entrances_2026-12-09.yaml; Jul 2011 and May 2024): ground level, one covered deck and an open roof deck; "
        "open sides between brick piers, with mesh grilles at ground level; stair towers at three corners with "
        "pedestrian doors; cars in and out through three open lanes in the middle of the north face. "
        "worlds_src/pnw_hammond_building_details.yaml lists it under seen_not_built_elsewhere. Exported as a closed, "
        "empty shell like every other building: no deck, opening or stair tower is built, because none has a "
        "measured height or place."),
}


def gen_args(work: Path) -> list:
    """The generator's command. Explicit output paths always: its defaults overwrite tracked files."""
    return [sys.executable, str(ROOT / "tools/gen_campus.py"), "--world", str(work / "campus.sdf"),
            "--graph", str(work / "g.geojson"), "--no-map", "--no-cart", "--truth-json", str(work / "truth.json"),
            "--ground-model-out", str(work / "models"), "--levels-out", str(work / "levels.npz"),
            "--route-json", str(work / "route.json")]


# ---- small geometry --------------------------------------------------------------------------------------

def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1])


def _unit(v):
    L = math.hypot(v[0], v[1])
    return (v[0] / L, v[1] / L)


def _cross(o, a, b):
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
    keep = [q for i, q in enumerate(out) if abs(_cross(out[i - 1], q, out[(i + 1) % len(out)])) > 1e-9]
    return keep


def seg_dist(a, b, p):
    """(distance from p to segment a-b, parameter along a->b in metres, length)."""
    L = math.dist(a, b)
    if L < 1e-12:
        return math.dist(a, p), 0.0, 0.0
    s = ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L
    sc = max(0.0, min(L, s))
    return math.dist(p, (a[0] + (b[0] - a[0]) * sc / L, a[1] + (b[1] - a[1]) * sc / L)), s, L


def point_in_ring(x, y, ring) -> bool:
    c = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def triangulate(poly) -> list:
    """Ear clipping of a simple counter-clockwise polygon: [(i, j, k)] into poly. The areas are checked."""
    def run(strict):
        idx, tris = list(range(len(poly))), []
        while len(idx) > 3:
            m = len(idx)
            for k in range(m):
                i0, i1, i2 = idx[k - 1], idx[k], idx[(k + 1) % m]
                a, b, c = poly[i0], poly[i1], poly[i2]
                cr = _cross(a, b, c)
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
                    if _cross(a, b, p) > lim and _cross(b, c, p) > lim and _cross(c, a, p) > lim:
                        blocked = True
                        break
                if not blocked:
                    tris.append((i0, i1, i2))
                    idx.pop(k)
                    break
            else:
                return None
        if abs(_cross(poly[idx[0]], poly[idx[1]], poly[idx[2]])) > 1e-10:
            tris.append(tuple(idx))
        return tris
    for strict in (False, True):       # first: a corner on an ear's edge blocks it; if that finds no ear, only inside
        tris = run(strict)
        if tris is not None:
            got = sum(0.5 * _cross(poly[i], poly[j], poly[k]) for i, j, k in tris)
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


# ---- triangle soups --------------------------------------------------------------------------------------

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

        def split(X):
            Xl = X[long_]
            m = (Xl[r, a] + Xl[r, b]) / 2
            t1 = np.stack([Xl[r, a], m, Xl[r, c]], axis=1)
            t2 = np.stack([m, Xl[r, b], Xl[r, c]], axis=1)
            return np.concatenate([X[~long_], t1, t2])
        P, N = split(P), split(N)
        UV = None if UV is None else split(UV)
    return Soup(P, N, UV)


def enclosed_regions(buildings: list) -> dict:
    """{building id: shapely geometry} of the ground each building encloses: its footprint less its courtyards and its
    open ground floor (outdoors, under the building), with its low parts outside the outline (`low_parts`, which the
    landmark layer draws), where two outlines overlap the first building keeping it. The
    same rule as the ground layer's slab-on-grade under a building (tools/unity_look/ground.py, `SLABS`)."""
    import shapely
    from shapely.geometry import Polygon

    def poly(points):
        return shapely.make_valid(Polygon([(p["e"], p["n"]) for p in points]))
    out, taken = {}, Polygon()
    for b in buildings:
        g = poly(b["footprint"])
        for o in (b.get("courtyards") or []) + (b.get("open_ground_floor") or []):
            g = shapely.difference(g, poly(o["outline"]))
        g = shapely.union_all([g] + [poly(o["outline"]) for o in b.get("low_parts") or []])
        g = shapely.difference(g, taken)
        taken = shapely.union(taken, g)
        if g.area > 1e-6:
            out[b["id"]] = g
    return out


def cut_ground_under_buildings(soups: dict, regions: dict, keep_inside=("collision_raised_ground",),
                               bare_from="collision_road_plane") -> tuple:
    """Cut the ground's collision meshes along the building outlines. soups: {node name: Soup} of flat or sloping
    ground (no upright faces); regions: enclosed_regions(). Returns ({name: the Soup outside every region}, {building
    id: Soup inside its region}, stats). Inside a region the parts of the meshes in keep_inside are kept, one Soup a
    building (its own node, which the interiors layer of a furnished building hides); where they leave some of the
    region bare, the part of bare_from there (the road plane, u 0) is kept with them, so the ground under a building is
    exactly what it was. Every other part inside is dropped. Heights are interpolated on each triangle's own plane."""
    import shapely
    from shapely.geometry import Polygon
    if not regions:
        return dict(soups), {}, {}
    allr = shapely.union_all(list(regions.values()))
    shapely.prepare(allr)
    ids = list(regions)
    tree = shapely.STRtree([regions[i] for i in ids])

    def tris_of(geom):
        """Triangles (k, 3, 2) of a polygonal geometry, counter-clockwise."""
        if geom.is_empty:
            return np.zeros((0, 3, 2))
        T = [np.asarray(t.exterior.coords)[:3] for t in shapely.get_parts(shapely.constrained_delaunay_triangles(geom))
             if t.area > 1e-7]
        if not T:
            return np.zeros((0, 3, 2))
        T = np.array(T)
        cw = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 1, 1] - T[:, 0, 1]) * (T[:, 2, 0] - T[:, 0, 0]) < 0
        T[cw] = T[cw][:, ::-1]
        return T

    def lift(T2, P3):
        """2 D triangles T2 onto the plane of the 3 D triangle P3."""
        a, b, c = P3
        n = np.cross(b - a, c - a)
        z = a[2] - (n[0] * (T2[..., 0] - a[0]) + n[1] * (T2[..., 1] - a[1])) / n[2]
        return np.concatenate([T2, z[..., None]], axis=-1)
    outside, inside, stats = {}, {}, {}
    inside_cover = {i: [] for i in ids}
    order = list(keep_inside) + [k for k in soups if k not in keep_inside]
    for name in order:
        s = soups[name]
        P = s.P
        g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        if np.any(np.abs(g[:, 2]) < 1e-9 * np.maximum(np.linalg.norm(g, axis=1), 1e-12)):
            raise ValueError(f"{name}: an upright triangle; only ground surfaces are cut along the building outlines")
        polys = shapely.polygons(P[:, :, :2])
        hit = shapely.intersects(allr, polys) & ~shapely.touches(allr, polys)
        keep_out, add_out = [P[~hit]], []
        removed = 0.0
        for k in np.flatnonzero(hit):
            tri = polys[k]
            add_out.append(lift(tris_of(shapely.difference(tri, allr)), P[k]))
            for j in tree.query(tri, predicate="intersects"):
                piece = shapely.intersection(tri, regions[ids[j]])
                if piece.area < 1e-7:
                    continue
                removed += piece.area
                if name in keep_inside:
                    inside.setdefault(ids[j], []).append(lift(tris_of(piece), P[k]))
                    inside_cover[ids[j]].append(piece)
        out = np.concatenate(keep_out + [a for a in add_out if len(a)])
        outside[name] = Soup(out)
        stats[name] = {"triangles_cut": int(hit.sum()), "area_inside_m2": round(removed, 1)}
    # what the kept meshes leave bare inside a region: the lowest mesh there (road level), as it was
    low = bare_from if bare_from in soups else None
    bare_total = 0.0
    for i in ids:
        bare = shapely.difference(regions[i], shapely.union_all(inside_cover[i])) if inside_cover[i] else regions[i]
        if low is not None and bare.area > 1e-4:
            z0 = float(np.median(soups[low].P[:, :, 2]))
            T2 = tris_of(bare)
            inside.setdefault(i, []).append(np.concatenate([T2, np.full(T2.shape[:2] + (1,), z0)], axis=-1))
            bare_total += bare.area
    stats["bare_inside_filled_at_road_level_m2"] = round(bare_total, 2)
    return outside, {i: Soup(np.concatenate(v)) for i, v in inside.items() if v}, stats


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
    first = f[0].split()
    uniform = len(first) == 3 and first[0].count("/") == 2 and "//" not in first[0]
    idx = None
    if uniform:                                   # the fast way: every face "a/b/c a/b/c a/b/c"
        flat = " ".join(f).replace("/", " ").split()
        if len(flat) == 9 * len(f):
            idx = np.array(flat, dtype=np.int64).reshape(-1, 3, 3)
    if idx is None:
        rows = []
        for line in f:
            corners = []
            for c in line.split():
                p = (c.split("/") + ["", ""])[:3]
                corners.append([int(p[0]), int(p[1]) if p[1] else 0, int(p[2]) if p[2] else 0])
            rows += [[corners[0], corners[k], corners[k + 1]] for k in range(1, len(corners) - 1)]
        idx = np.array(rows, dtype=np.int64)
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


# ---- SDF -------------------------------------------------------------------------------------------------

def pose_matrix(text) -> np.ndarray:
    """SDF pose "x y z roll pitch yaw": rotation = Rz(yaw) Ry(pitch) Rx(roll)."""
    M = np.eye(4)
    if not text or not text.strip():
        return M
    x, y, z, r, p, w = ([float(v) for v in text.split()] + [0.0] * 6)[:6]
    cr, sr, cp, sp, cw, sw = math.cos(r), math.sin(r), math.cos(p), math.sin(p), math.cos(w), math.sin(w)
    M[:3, :3] = (np.array([[cw, -sw, 0], [sw, cw, 0], [0, 0, 1]]) @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
                 @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]]))
    M[:3, 3] = (x, y, z)
    return M


class Shape:
    """One <visual> or <collision> of the world, with its pose in the campus frame."""

    def __init__(self, model, link, name, role, T, geom, rgba, albedo, roughness):
        self.model, self.link, self.name, self.role, self.T, self.geom = model, link, name, role, T, geom
        self.rgba, self.albedo, self.roughness = rgba, albedo, roughness

    @property
    def sig(self):
        g = self.geom
        return (g["type"], tuple(np.round(self.T, 4).ravel()),
                tuple(sorted((k, str(v)) for k, v in g.items() if k != "type")))


def _pose_of(el):
    p = el.find("pose")
    if p is not None and p.get("relative_to"):
        raise NotImplementedError(f"pose relative_to={p.get('relative_to')!r} is not handled")
    return pose_matrix(p.text if p is not None else "")


def _geometry(el, base_dir: Path | None, model_path: Path) -> dict:
    kinds = [c for c in el if c.tag in ("box", "cylinder", "sphere", "plane", "polyline", "mesh")]
    if len(kinds) != 1:
        raise NotImplementedError(f"geometry with {[c.tag for c in el]} is not handled")
    g = kinds[0]
    fl = lambda tag: [float(v) for v in g.findtext(tag).split()]          # noqa: E731
    if g.tag == "box":
        return {"type": "box", "size": tuple(fl("size"))}
    if g.tag == "cylinder":
        return {"type": "cylinder", "radius": fl("radius")[0], "length": fl("length")[0]}
    if g.tag == "sphere":
        return {"type": "sphere", "radius": fl("radius")[0]}
    if g.tag == "plane":
        return {"type": "plane", "normal": tuple(fl("normal")), "size": tuple(fl("size"))}
    if g.tag == "polyline":
        return {"type": "polyline", "points": tuple(tuple(float(v) for v in p.text.split()) for p in g.findall("point")),
                "height": fl("height")[0]}
    uri = g.findtext("uri").strip()
    scale = tuple(fl("scale")) if g.find("scale") is not None else (1.0, 1.0, 1.0)
    if uri.startswith("model://"):
        path = model_path / uri[len("model://"):]
    elif uri.startswith("file://"):
        path = Path(uri[len("file://"):])
    else:
        path = (base_dir or model_path) / uri
    return {"type": "mesh", "path": str(path), "scale": scale}


def _material(el, base_dir: Path | None, model_path: Path):
    m = el.find("material")
    if m is None:
        return (0.7, 0.7, 0.7, 1.0), None, MATTE_ROUGHNESS
    d = m.findtext("diffuse") or m.findtext("ambient") or "0.7 0.7 0.7 1"
    rgba = tuple(([float(v) for v in d.split()] + [1.0])[:4])
    amap, rough = m.findtext("pbr/metal/albedo_map"), m.findtext("pbr/metal/roughness")
    albedo = None
    if amap:
        amap = amap.strip()
        albedo = (model_path / amap[len("model://"):]) if amap.startswith("model://") else (base_dir or model_path) / amap
    return rgba, albedo, float(rough) if rough else MATTE_ROUGHNESS


def _model_shapes(el, T_parent, name, base_dir, model_path, out):
    T_model = T_parent @ _pose_of(el)
    for link in el.findall("link"):
        T_link = T_model @ _pose_of(link)
        for role in ("visual", "collision"):
            for s in link.findall(role):
                rgba, albedo, rough = _material(s, base_dir, model_path) if role == "visual" else (None, None, None)
                out.append(Shape(name, link.get("name"), s.get("name"), role, T_link @ _pose_of(s),
                                 _geometry(s.find("geometry"), base_dir, model_path), rgba, albedo, rough))
    for sub in el.findall("model"):
        _model_shapes(sub, T_model, f"{name}/{sub.get('name')}", base_dir, model_path, out)


def parse_world(world: Path, model_path: Path) -> tuple:
    """([Shape], world facts). <include>d models are read from model_path/<name>/ (model.config names the file)."""
    w = ET.parse(world).getroot().find("world")
    shapes, sc = [], w.find("spherical_coordinates")
    facts = {"world": w.get("name"),
             "lat": float(sc.findtext("latitude_deg")), "lon": float(sc.findtext("longitude_deg")),
             "heading_deg": float(sc.findtext("heading_deg") or 0), "includes": []}
    for el in w:
        if el.tag == "model":
            _model_shapes(el, np.eye(4), el.get("name"), None, model_path, shapes)
        elif el.tag == "include":
            uri = el.findtext("uri").strip()
            if not uri.startswith("model://"):
                raise NotImplementedError(f"include {uri!r}: only model:// is handled")
            mdir = model_path / uri[len("model://"):]
            cfg = mdir / "model.config"
            sdf_name = ET.parse(cfg).getroot().findtext("sdf") if cfg.exists() else "model.sdf"
            inc = ET.parse(mdir / (sdf_name or "model.sdf")).getroot().find("model")
            name = el.findtext("name") or inc.get("name")
            facts["includes"].append({"name": name, "uri": uri})
            _model_shapes(inc, _pose_of(el), name, mdir, model_path, shapes)
    return shapes, facts


def shape_soup(s: Shape, obj_cache: dict) -> Soup:
    g = s.geom
    if g["type"] == "box":
        base = box_soup(g["size"])
    elif g["type"] == "cylinder":
        base = cylinder_soup(g["radius"], g["length"])
    elif g["type"] == "sphere":
        base = sphere_soup(g["radius"])
    elif g["type"] == "plane":
        base = plane_soup(g["normal"], g["size"])
    elif g["type"] == "polyline":
        base = polyline_soup(g["points"], g["height"])
    else:
        if g["path"] not in obj_cache:
            obj_cache[g["path"]] = load_obj(Path(g["path"]))
        base = obj_cache[g["path"]]
        if g["scale"] != (1.0, 1.0, 1.0):
            raise NotImplementedError(f"{s.model}/{s.name}: mesh <scale> {g['scale']} (the campus is 1:1, none expected)")
    return base.transformed(s.T)


# ---- outlines, walls, slabs ----------------------------------------------------------------------------------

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
        on = lambda j, i: 0 <= j < ny and 0 <= i < nx and c[j, i]      # noqa: E731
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
            pts = [q for k, q in enumerate(pts) if abs(_cross(pts[k - 1], q, pts[(k + 1) % len(pts)])) > 1e-12]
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
            d1, d2 = _unit(_sub(loop[i], loop[i - 1])), _unit(_sub(loop[(i + 1) % n], loop[i]))
            n1, n2 = (-d1[1], d1[0]), (-d2[1], d2[0])
            den = 1.0 + n1[0] * n2[0] + n1[1] * n2[1]
            if den < 0.05:
                raise ValueError(f"outline corner at {loop[i]} turns back on itself: no mitre possible")
            M.append((loop[i][0] + t * (n1[0] + n2[0]) / den, loop[i][1] + t * (n1[1] + n2[1]) / den))
        inner.append(M)
        for k in range(n):
            a, b, Ma, Mb = loop[k], loop[(k + 1) % n], M[k], M[(k + 1) % n]
            d = _unit(_sub(b, a))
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


# ---- doors -----------------------------------------------------------------------------------------------

def collect_low_parts(root: Path = ROOT) -> dict:
    """{building name: [{name, outline}]}: the parts joined to a building outside its outline, lower than its one height
    (worlds_src/pnw_hammond_building_details.yaml, `low_parts`). The truth layer draws and walls none of them (the
    landmark layer does); it gives the ground under them to the building."""
    det = yaml.safe_load((root / "worlds_src" / "pnw_hammond_building_details.yaml").read_text()) or {}
    return {n: [{"name": str(p["name"]), "outline": [{"e": float(x), "n": float(y)} for x, y in p["pts"]]}
                for p in d["low_parts"]] for n, d in (det.get("buildings") or {}).items() if d.get("low_parts")}


def collect_doors(root: Path = ROOT) -> dict:
    """Every door position that is written down with coordinates and a source, outside the Street View notes.
    {"records": [{building, name, e, n, facing, facade_edge, kind, source, origin}], "without_position": [{building, file, where}]}
    Sources read: worlds_src/pnw_hammond_building_details.yaml (doors with `at`) and worlds_src/pnw_hammond_extra.yaml
    (`endpoints.*.door`). worlds_src/street_view/*.yaml is NOT read here: Street View never gives a position
    (team rule), so its doors are only listed, without coordinates, by collect_entrances_noted."""
    src = root / "worlds_src"
    recs, nopos = [], []
    det = yaml.safe_load((src / "pnw_hammond_building_details.yaml").read_text()) or {}
    for bname, d in (det.get("buildings") or {}).items():
        for k, door in enumerate(d.get("doors") or []):
            if not door.get("at"):
                nopos.append({"building": bname, "file": "pnw_hammond_building_details.yaml", "where": str(door.get("name", k))})
                continue
            recs.append({"building": bname, "name": str(door.get("name", f"door {k}")), "e": float(door["at"][0]),
                         "n": float(door["at"][1]), "facing": door.get("facing"), "facade_edge": None,
                         "kind": door.get("kind", ""), "origin": "building_details",
                         "source": f"worlds_src/pnw_hammond_building_details.yaml, {bname}, doors[{k}]: {door.get('source', 'no source given')}"})
    extra = yaml.safe_load((src / "pnw_hammond_extra.yaml").read_text())
    for label, ep in (extra.get("endpoints") or {}).items():
        if ep.get("door"):
            recs.append({"building": ep["building"], "name": f"delivery endpoint {label}", "e": float(ep["door"][0]),
                         "n": float(ep["door"][1]), "facing": None, "facade_edge": None, "kind": "delivery endpoint",
                         "origin": "endpoint",
                         "source": f"worlds_src/pnw_hammond_extra.yaml, endpoints.{label}.door (where the cart stops; estimated until surveyed)"})
    return {"records": recs, "without_position": nopos}


# A coordinate written into a note's words: "[x, y]" (with "about", "near", "from" before it) or "x about -118",
# "y about 93 to 97", "about x 150 to 160", "(footprint y about 88 to 92)", "x = 150".
_NUM = r"-?\d+(?:\.\d+)?"
_XY = r"[xy]\s*(?:=|about)?\s*" + _NUM + r"(?:\s*to\s*" + _NUM + r")?"
_LEFT_OUT = "(position left out)"
_COORD_PATTERNS = [
    re.compile(r"\(\s*(?:about|near)?\s*\[\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*\]\s*\)"),                # (near [x, y])
    re.compile(r"\((?:footprint\s+)?(?:about\s+)?" + _XY + r"(?:\s*,\s*" + _XY + r")?\s*\)"),              # (x about 45 to 50, y ...)
    re.compile(r"\b(?:about|near)\s*\[\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*\]"),                         # about [x, y]
    re.compile(r"\[\s*" + _NUM + r"\s*,\s*" + _NUM + r"\s*\]"),                                            # [x, y]
    re.compile(r"\b(?:about\s+)?[xy]\s*(?:=|about)\s*" + _NUM + r"(?:\s*to\s*" + _NUM + r")?"),             # x about -118, y = 3
    re.compile(r"\babout\s+[xy]\s+" + _NUM + r"(?:\s*to\s*" + _NUM + r")?"),                               # about y 93 to 97
]
_COORD_LEFT = re.compile(r"\[\s*-?\d|\b[xy]\s*(?:=|about)\s*-?\d|\babout\s+[xy]\s+-?\d")


def strip_coordinates(text: str) -> tuple:
    """(the words with every coordinate replaced by "(position left out)", whether one was replaced). Street View
    gives no positions, so a coordinate in a note's words is somebody's estimate and must not travel on as if it
    were a measured place."""
    src = str(text).strip()
    out = src
    for rx in _COORD_PATTERNS:
        out = rx.sub(_LEFT_OUT, out)
    lo = re.escape(_LEFT_OUT)
    out = re.sub(r"\(\s*" + lo + r"\s*\)", _LEFT_OUT, out)
    out = re.sub(lo + r"(?:\s*(?:,|and)\s*" + lo + r")+", _LEFT_OUT, out)
    out = re.sub(r"\s{2,}", " ", out)
    if _COORD_LEFT.search(out):
        raise ValueError(f"a coordinate survived in {out!r}")
    return out, out != src


def collect_entrances_noted(root: Path = ROOT) -> dict:
    """Every door or entrance a Street View note describes, per building, WITHOUT coordinates.
    {building name: [{side, where, kind, leaves, steps, imagery, confidence, source_file}]} and the count of
    entries whose words carried a coordinate that was left out. Reads the `doors` lists of the older notes and
    the `entrances` lists of entrances_2026-12-09.yaml, wherever they sit in a building's entry."""
    out, stripped = {}, 0
    for f in sorted((root / "worlds_src/street_view").glob("*.yaml")):
        doc = yaml.safe_load(f.read_text()) or {}
        if not isinstance(doc, dict):
            continue
        file_date = str(doc.get("imagery_date") or "")
        for b in doc.get("buildings") or []:
            if not isinstance(b, dict) or not b.get("name"):
                continue
            b_img = ", ".join(sorted({str(i.get("captured")) for i in b.get("imagery") or [] if isinstance(i, dict) and i.get("captured")}))

            def facade_img(facade):
                if not facade:
                    return ""
                if isinstance(facade.get("imagery_used"), str):
                    return facade["imagery_used"]
                dates = sorted({str(v.get("captured")) for v in facade.get("views") or [] if isinstance(v, dict) and v.get("captured")})
                return ", ".join(dates)

            def add(door, facade):
                nonlocal stripped
                where, cut = strip_coordinates(door.get("where", ""))
                kind, cut_k = strip_coordinates(door.get("kind", ""))
                stripped += bool(cut or cut_k)
                img = door.get("imagery") if isinstance(door.get("imagery"), str) else ""
                img = img or facade_img(facade) or b_img or file_date
                img = ", ".join(sorted(set(re.findall(r"\b(?:19|20)\d\d-\d\d\b", img)))) or "not stated"   # capture months only
                out.setdefault(b["name"], []).append({
                    "side": strip_coordinates((facade or {}).get("side", "not stated"))[0],
                    "where": where, "kind": kind,
                    "leaves": str(door.get("leaves", door.get("count", ""))),
                    "steps": str(door.get("steps", "")),
                    "imagery": img,
                    "confidence": str((facade or {}).get("confidence", "")),
                    "source_file": f"worlds_src/street_view/{f.name}"})

            def walk(node, facade):
                if isinstance(node, dict):
                    if "side" in node:
                        facade = node
                    for key, v in node.items():
                        if key in ("doors", "entrances") and isinstance(v, list):
                            for door in v:
                                if isinstance(door, dict):
                                    add(door, facade)
                        else:
                            walk(v, facade)
                elif isinstance(node, list):
                    for v in node:
                        walk(v, facade)
            walk(b, None)
    return {"by_building": out, "coordinates_left_out": stripped}


def place_doors(records, walls, snap=DOOR_SNAP, width=DOOR_W) -> tuple:
    """Put the written positions of one building onto its ground-floor walls.
    Returns ([placed door], [not placed, with the reason]). A door goes on the nearest wall within `snap`. A
    stated facing must agree. A street-view note belongs to one side of its building (`edge_campus_m`): a wall
    within `snap` that runs along that side wins over a nearer one that does not; when there is none the
    nearest wall is used and the door says so ("wall_along_noted_side": "no"). Along its wall the opening is
    moved just far enough to fit whole."""
    placed, refused = [], []
    for r in records:
        p = (r["e"], r["n"])
        cands = []
        for w in walls:
            dist, s, L = seg_dist(w["a"], w["b"], p)
            if dist <= snap:
                cands.append((dist, s, w))
        if r.get("facing"):
            fx, fy = FACING[r["facing"]]
            cands = [c for c in cands if c[2]["n_out"][0] * fx + c[2]["n_out"][1] * fy > 0.5]
        if not cands:
            near = min(seg_dist(w["a"], w["b"], p)[0] for w in walls)
            refused.append(dict(r, reason=(f"the nearest wall is {near:.2f} m from the written position (limit {snap} m)"
                                           if near > snap else f"no wall within {snap} m faces {r['facing']}")))
            continue
        cands.sort(key=lambda c: c[0])
        along_facade = None
        if r.get("facade_edge"):               # the note belongs to one side of the building: a wall along that side first
            fd = _unit(_sub(r["facade_edge"][1], r["facade_edge"][0]))
            parallel = [c for c in cands if abs(c[2]["d"][0] * fd[0] + c[2]["d"][1] * fd[1]) >= 0.9]
            along_facade = bool(parallel)
            cands = parallel or cands
        dist, s, w = cands[0]
        lo, hi = w["s_lo"] + DOOR_END_GAP + width / 2, w["s_hi"] - DOOR_END_GAP - width / 2
        if hi < lo:
            refused.append(dict(r, reason=f"its wall has only {w['s_hi'] - w['s_lo']:.2f} m of plain wall: a {width} m opening does not fit"))
            continue
        sc = max(lo, min(hi, s))
        if abs(sc - s) > width / 2 + WALL_T + DOOR_END_GAP + 1e-9:
            refused.append(dict(r, reason=f"the opening would have to move {abs(sc - s):.2f} m along the wall to fit"))
            continue
        if any(q["wall"] is w and abs(q["s"] - sc) < width + 0.1 for q in placed):
            twin = next(q for q in placed if q["wall"] is w and abs(q["s"] - sc) < width + 0.1)
            if math.dist((twin["rec_e"], twin["rec_n"]), p) < 0.5:       # the same door written down twice
                twin["source"] += " | also: " + r["source"]
                continue
            refused.append(dict(r, reason=f"overlaps the opening '{twin['name']}' on the same wall"))
            continue
        placed.append({"name": r["name"], "wall": w, "s": sc, "e": w["a"][0] + w["d"][0] * sc, "n": w["a"][1] + w["d"][1] * sc,
                       "rec_e": r["e"], "rec_n": r["n"], "snap_m": dist, "shift_m": abs(sc - s), "kind": r["kind"],
                       "along_facade": along_facade,
                       "source": r["source"], "width_m": width})
    return placed, refused


def cut_facade_doors(s: Soup, openings) -> tuple:
    """Take the door openings out of the building-front panels (thin quads just outside the walls).
    openings: [(centre (e, n) on the wall face, outward normal, half width, z0, z1)]. Returns (soup, quads cut)."""
    if not len(s) or not openings or len(s) % 2:
        return s, 0
    P, N, UV = s.P, s.N, s.UV
    keep = np.ones(len(P), bool)
    addP, addN, addUV, cut = [], [], [], 0
    for q in range(0, len(P), 2):
        if not (np.allclose(P[q, 0], P[q + 1, 0]) and np.allclose(P[q, 2], P[q + 1, 1])):
            continue                                              # not a quad written as (0 1 2) (0 2 3)
        v0, v1, v3 = P[q, 0], P[q, 1], P[q + 1, 2]
        Lq, zq0, zq1 = math.dist(v0[:2], v1[:2]), v0[2], v3[2]
        if Lq < 1e-6 or zq1 - zq0 < 1e-6 or abs(v1[2] - v0[2]) > 1e-6:
            continue
        et = (v1[:2] - v0[:2]) / Lq
        nq = N[q, 0][:2]
        for c, n_out, hw, z0, z1 in openings:
            if nq[0] * n_out[0] + nq[1] * n_out[1] < 0.99:
                continue
            off = (v0[0] - c[0]) * n_out[0] + (v0[1] - c[1]) * n_out[1]
            if not -0.01 <= off <= 0.10:
                continue
            tc = (c[0] - v0[0]) * et[0] + (c[1] - v0[1]) * et[1]
            ta, tb, za, zb = max(0.0, tc - hw), min(Lq, tc + hw), max(zq0, z0), min(zq1, z1)
            if tb - ta < 1e-6 or zb - za < 1e-6:
                continue
            keep[q] = keep[q + 1] = False
            cut += 1
            uv0, uv1, uv3 = (UV[q, 0], UV[q, 1], UV[q + 1, 2]) if UV is not None else (np.zeros(2),) * 3

            def at(t, z):
                pos = np.array([v0[0] + et[0] * t, v0[1] + et[1] * t, z])
                return pos, uv0 + (uv1 - uv0) * t / Lq + (uv3 - uv0) * (z - zq0) / (zq1 - zq0)
            ts, zs = [0.0, ta, tb, Lq], [zq0, za, zb, zq1]
            for i in range(3):
                for j in range(3):
                    if (i == 1 and j == 1) or ts[i + 1] - ts[i] < 1e-6 or zs[j + 1] - zs[j] < 1e-6:
                        continue
                    c4 = [at(ts[i], zs[j]), at(ts[i + 1], zs[j]), at(ts[i + 1], zs[j + 1]), at(ts[i], zs[j + 1])]
                    for tri in ((0, 1, 2), (0, 2, 3)):
                        addP.append([c4[k][0] for k in tri])
                        addUV.append([c4[k][1] for k in tri])
                        addN.append([N[q, 0]] * 3)
            break
    if not cut:
        return s, 0
    parts = [Soup(P[keep], N[keep], None if UV is None else UV[keep]), Soup(addP, addN, addUV if UV is not None else None)]
    return Soup.join(parts), cut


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
    loops_cache = {}
    keepP, keepN, keepUV = [], [], []
    for q in range(0, len(P), 2):
        quad_ok = np.allclose(P[q, 0], P[q + 1, 0]) and np.allclose(P[q, 2], P[q + 1, 1])
        v0, v1, v3 = P[q, 0], P[q, 1], P[q + 1, 2]
        Lq, zq0, zq1 = math.dist(v0[:2], v1[:2]), v0[2], v3[2]
        if not quad_ok or Lq < 1e-6 or zq1 - zq0 < 1e-6 or abs(v1[2] - v0[2]) > 1e-6 or not np.allclose(v3[:2], v0[:2]):
            raise ValueError(f"front panel {q // 2} is not a vertical rectangle")
        stats["area_m2"] += Lq * (zq1 - zq0)
        a, b = (float(v0[0]), float(v0[1])), (float(v1[0]), float(v1[1]))
        lo_x, hi_x, lo_y, hi_y = min(a[0], b[0]), max(a[0], b[0]), min(a[1], b[1]), max(a[1], b[1])
        near = [e for e in envelopes if e["bbox"][0] - 0.01 <= hi_x and lo_x <= e["bbox"][2] + 0.01
                and e["bbox"][1] - 0.01 <= hi_y and lo_y <= e["bbox"][3] + 0.01 and zq0 < e["zb"][-1] and zq1 > e["zb"][0]]
        pieces = None
        if near:
            zs = sorted({zq0, zq1} | {z for e in near for z in e["zb"] if zq0 < z < zq1})
            pieces, changed = [], False
            for za, zc in zip(zs[:-1], zs[1:]):
                zm = (za + zc) / 2
                inside = []
                for e in near:
                    k = next((i for i in range(len(e["regions"])) if e["zb"][i] <= zm < e["zb"][i + 1]), None)
                    if k is None:
                        continue
                    reg = e["regions"][k]
                    if id(reg) not in loops_cache:
                        loops_cache[id(reg)] = reg.loops()
                    ts = sorted({0.0, Lq, *_segment_cuts(a, b, loops_cache[id(reg)])})
                    for t0, t1 in zip(ts[:-1], ts[1:]):
                        tm = (t0 + t1) / 2
                        if t1 - t0 > 1e-9 and reg.contains(a[0] + (b[0] - a[0]) * tm / Lq, a[1] + (b[1] - a[1]) * tm / Lq):
                            inside.append((t0, t1))
                            stats["by_building"][e["id"]] = stats["by_building"].get(e["id"], 0.0) + (t1 - t0) * (zc - za)
                keep, t = [], 0.0
                for t0, t1 in sorted(inside):
                    if t0 > t + 1e-9:
                        keep.append((t, t0))
                    t = max(t, t1)
                if t < Lq - 1e-9:
                    keep.append((t, Lq))
                keep = [(t0, t1) for t0, t1 in keep if t1 - t0 > 1e-6]
                changed |= keep != [(0.0, Lq)]
                pieces += [(t0, t1, za, zc) for t0, t1 in keep]
            if not changed:
                pieces = None
        if pieces is None:                                    # untouched: the quad as it was
            keepP += [P[q], P[q + 1]]
            keepN += [N[q], N[q + 1]]
            if UV is not None:
                keepUV += [UV[q], UV[q + 1]]
            continue
        stats["quads_changed"] += 1
        stats["area_removed_m2"] += Lq * (zq1 - zq0) - sum((t1 - t0) * (zc - za) for t0, t1, za, zc in pieces)
        et = (v1[:2] - v0[:2]) / Lq
        uv0, uv1, uv3 = (UV[q, 0], UV[q, 1], UV[q + 1, 2]) if UV is not None else (np.zeros(2),) * 3

        def at(t, z):
            return (np.array([v0[0] + et[0] * t, v0[1] + et[1] * t, z]),
                    uv0 + (uv1 - uv0) * t / Lq + (uv3 - uv0) * (z - zq0) / (zq1 - zq0))
        for t0, t1, za, zc in pieces:
            c4 = [at(t0, za), at(t1, za), at(t1, zc), at(t0, zc)]
            for tri in ((0, 1, 2), (0, 2, 3)):
                keepP.append([c4[k][0] for k in tri])
                keepUV.append([c4[k][1] for k in tri])
                keepN.append([N[q, 0]] * 3)
    return Soup(keepP, keepN, keepUV if UV is not None else None), stats


def clip_pad(s: Shape, ground, envelope_name: str) -> Soup:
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
    xs = sorted(set(round(v, 6) for v in list(ground.xs) + [x0, x1]))
    ys = sorted(set(round(v, 6) for v in list(ground.ys) + [y0, y1]))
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


# ---- glTF ------------------------------------------------------------------------------------------------

def to_gltf(a):
    """Campus (e, n, u) -> glTF (X, Y, Z) = (-e, u, n). Determinant +1: a rotation."""
    a = np.asarray(a, dtype=np.float64)
    return np.stack([-a[..., 0], a[..., 2], a[..., 1]], axis=-1)


def normals_int8(N):
    """Unit normals as KHR_mesh_quantization's signed bytes (normalized, n = c / 127): 4 bytes a vertex with the
    padding instead of 12, at most 0.5 deg off. Returns (k, 4) int8, the fourth byte 0."""
    N = np.asarray(N, dtype=np.float64)
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-15)
    q = np.zeros((len(N), 4), np.int8)
    q[:, :3] = np.clip(np.round(N * 127.0), -127, 127)
    return q


class Glb:
    normals_int8 = False        # True: NORMAL as signed bytes (KHR_mesh_quantization); the truth layer keeps floats

    def __init__(self, generator, copyright_):
        self.bin = bytearray()
        self.j = {"asset": {"version": "2.0", "generator": generator, "copyright": copyright_,
                            "extras": {"units": "metres", "axes": "X = -east, Y = up, Z = north (right-handed)"}},
                  "scene": 0, "scenes": [{"name": "campus", "nodes": []}], "nodes": [], "meshes": [], "materials": [],
                  "accessors": [], "bufferViews": [], "buffers": [{}],
                  "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}],
                  "textures": [], "images": []}
        self._img, self._mat = {}, {}

    def _view(self, data: bytes, target=None, stride=None) -> int:
        while len(self.bin) % 4:
            self.bin.append(0)
        v = {"buffer": 0, "byteOffset": len(self.bin), "byteLength": len(data)}
        if target:
            v["target"] = target
        if stride:
            v["byteStride"] = stride
        self.bin += data
        self.j["bufferViews"].append(v)
        return len(self.j["bufferViews"]) - 1

    def _accessor(self, arr, ctype, kind, target, bounds=False) -> int:
        a = {"bufferView": self._view(arr.tobytes(), target), "componentType": ctype, "count": int(len(arr)), "type": kind}
        if bounds:
            a["min"], a["max"] = [float(v) for v in arr.min(axis=0)], [float(v) for v in arr.max(axis=0)]
        self.j["accessors"].append(a)
        return len(self.j["accessors"]) - 1

    def image(self, path: Path) -> int:
        path = Path(path)
        if str(path) not in self._img:
            mime = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png"}[path.suffix.lower().lstrip(".")]
            with Image.open(path) as im:
                im.verify()
            self.j["images"].append({"name": path.stem, "mimeType": mime, "bufferView": self._view(path.read_bytes())})
            self.j["textures"].append({"name": path.stem, "sampler": 0, "source": len(self.j["images"]) - 1})
            self._img[str(path)] = len(self.j["textures"]) - 1
        return self._img[str(path)]

    def material(self, rgba, albedo, roughness, invisible=False) -> int:
        key = (tuple(round(float(v), 4) for v in rgba), str(albedo) if albedo else None, round(float(roughness), 3), invisible)
        if key not in self._mat:
            pbr = {"baseColorFactor": [float(v) for v in key[0]], "metallicFactor": 0.0, "roughnessFactor": key[2]}
            name = "collision_invisible" if invisible else (
                "tex_" + Path(albedo).stem + ("" if key[0][:3] == (1.0, 1.0, 1.0) else "_tint_" + "_".join(f"{v:g}" for v in key[0][:3]))
                if albedo else "rgb_" + "_".join(f"{v:g}" for v in key[0][:3]))
            m = {"name": name, "pbrMetallicRoughness": pbr}
            if albedo:
                pbr["baseColorTexture"] = {"index": self.image(albedo)}
            if invisible:
                m["alphaMode"] = "BLEND"
            self.j["materials"].append(m)
            self._mat[key] = len(self.j["materials"]) - 1
        return self._mat[key]

    def mesh(self, name, prims) -> tuple:
        """prims: [(Soup, material index)]. Welds equal corners. Returns (mesh index, triangles, vertices)."""
        out, ntri, nvert = [], 0, 0
        for soup, mat in prims:
            if not len(soup):
                continue
            cols = [to_gltf(soup.P).reshape(-1, 3), to_gltf(soup.N).reshape(-1, 3)]
            if self.normals_int8:                                    # weld on the normals as they will be stored
                cols[1] = normals_int8(cols[1])[:, :3].astype(np.float64)
            if soup.UV is not None:
                cols.append(soup.UV.reshape(-1, 2))
            rows = np.ascontiguousarray(np.concatenate(cols, axis=1).astype(np.float32)) + 0.0     # +0.0: no -0.0
            uniq, inv = np.unique(rows.view([("", rows.dtype)] * rows.shape[1]), return_inverse=True)
            V = uniq.view(rows.dtype).reshape(-1, rows.shape[1])
            idx = inv.reshape(-1)
            pacc = self._accessor(np.ascontiguousarray(V[:, 0:3]), 5126, "VEC3", 34962, bounds=True)
            if self.normals_int8:
                q = np.zeros((len(V), 4), np.int8)
                q[:, :3] = V[:, 3:6].astype(np.int8)
                self.j["accessors"].append({"bufferView": self._view(q.tobytes(), 34962, stride=4), "componentType": 5120,
                                            "normalized": True, "count": int(len(V)), "type": "VEC3"})
                nacc = len(self.j["accessors"]) - 1
            else:
                nacc = self._accessor(np.ascontiguousarray(V[:, 3:6]), 5126, "VEC3", 34962)
            attr = {"POSITION": pacc, "NORMAL": nacc}
            if soup.UV is not None:
                attr["TEXCOORD_0"] = self._accessor(np.ascontiguousarray(V[:, 6:8]), 5126, "VEC2", 34962)
            big = len(V) > 65535                                     # 32-bit indices only where needed
            ind = self._accessor(idx.astype(np.uint32 if big else np.uint16), 5125 if big else 5123, "SCALAR", 34963)
            out.append({"attributes": attr, "indices": ind, "material": mat, "mode": 4})
            ntri += len(idx) // 3
            nvert += len(V)
        self.j["meshes"].append({"name": name, "primitives": out})
        return len(self.j["meshes"]) - 1, ntri, nvert

    def node(self, name, mesh=None, children=None, translation=None, extras=None) -> int:
        n = {"name": name}
        if mesh is not None:
            n["mesh"] = mesh
        if children:
            n["children"] = list(children)
        if translation is not None:
            n["translation"] = [float(v) for v in translation]
        if extras:
            n["extras"] = extras
        self.j["nodes"].append(n)
        return len(self.j["nodes"]) - 1

    def write(self, path: Path, root: int) -> int:
        self.j["scenes"][0]["nodes"] = [root]
        while len(self.bin) % 4:
            self.bin.append(0)
        self.j["buffers"][0]["byteLength"] = len(self.bin)
        for k in ("textures", "images"):
            if not self.j[k]:
                del self.j[k]
        if "textures" not in self.j:
            del self.j["samplers"]
        if any(a["componentType"] == 5120 for a in self.j["accessors"]):
            for k in ("extensionsUsed", "extensionsRequired"):
                self.j[k] = sorted(set(self.j.get(k, [])) | {"KHR_mesh_quantization"})
        js = json.dumps(self.j, separators=(",", ":")).encode()
        js += b" " * (-len(js) % 4)
        total = 12 + 8 + len(js) + 8 + len(self.bin)
        with open(path, "wb") as fh:
            fh.write(struct.pack("<4sII", b"glTF", 2, total))
            fh.write(struct.pack("<I4s", len(js), b"JSON") + js)
            fh.write(struct.pack("<I4s", len(self.bin), b"BIN\x00") + bytes(self.bin))
        return total


# ---- the export ------------------------------------------------------------------------------------------

class Node:
    def __init__(self, group, name, category, render, collider, surface):
        self.group, self.name, self.category, self.render, self.collider, self.surface = group, name, category, render, collider, surface
        self.prims = {}                     # (rgba, albedo, roughness, invisible) -> [Soup]

    def add(self, soup, rgba, albedo=None, roughness=MATTE_ROUGHNESS, invisible=False):
        if len(soup):
            self.prims.setdefault((tuple(rgba), str(albedo) if albedo else None, roughness, invisible), []).append(soup)


def pts(points) -> list:
    return [{"e": round(float(x), 3), "n": round(float(y), 3)} for x, y in points]


def export(work: Path, out: Path, crowns: str = "full", door_snap: float = DOOR_SNAP, keep_door_panels: bool = False) -> dict:
    shapes, facts = parse_world(work / "campus.sdf", work / "models")
    truth = json.loads((work / "truth.json").read_text())
    route = json.loads((work / "route.json").read_text())
    lv = np.load(work / "levels.npz")
    zgrid, gx0, gy1, gres = lv["z_mm"].astype(np.float64) / 1000.0, float(lv["x0"]), float(lv["y1"]), float(lv["res"])

    def ground_u(x, y) -> float:              # the generator's Ground.height: one value per 0.5 m cell
        c, r = int((x - gx0) / gres), int((gy1 - y) / gres)
        return float(zgrid[r, c]) if 0 <= r < zgrid.shape[0] and 0 <= c < zgrid.shape[1] else 0.0

    obj_cache, nodes, notes = {}, {}, {"winding_flipped": {}, "degenerate_dropped": {}, "skipped": []}

    def node(group, name, category, render=True, collider="none", surface="none") -> Node:
        if name not in nodes:
            nodes[name] = Node(group, name, category, render, collider, surface)
        return nodes[name]

    def soup_of(s: Shape, before=None) -> Soup:
        raw = shape_soup(s, obj_cache)
        sp, flipped, dropped = fix_winding(before(raw) if before else raw)
        if flipped:
            notes["winding_flipped"][f"{s.model}/{s.name}"] = flipped
        if dropped:
            notes["degenerate_dropped"][f"{s.model}/{s.name}"] = dropped
        return sp

    by_model = {}
    for s in shapes:
        by_model.setdefault(s.model, []).append(s)
    ground_model = next((i["name"] for i in facts["includes"] if i["uri"] == "model://pnw_ground"), None)
    building_models = sorted((m for m in by_model if re.fullmatch(r"bldg_\d+", m)), key=lambda m: int(m[5:]))
    if len(building_models) != len(truth["buildings"]):
        raise SystemExit(f"{len(building_models)} bldg_* models in the SDF but {len(truth['buildings'])} buildings in truth.json")

    def solid_and_visual(model_shapes):
        """Split a model's visuals into those a collision repeats exactly and the rest; and the collisions no visual shows."""
        col = {}
        for s in model_shapes:
            if s.role == "collision":
                col[s.sig] = s
        vis = [s for s in model_shapes if s.role == "visual"]
        seen = {s.sig for s in vis}
        return [s for s in vis if s.sig in col], [s for s in vis if s.sig not in col], [c for k, c in col.items() if k not in seen]

    # --- ground, curbs, trees, fronts: the ground model's visuals -------------------------------------------
    facade_nodes = []
    for s in by_model.get(ground_model, []):
        if s.role != "visual":
            continue
        if s.name == "aerial":
            nd = node("Ground", "ground_aerial", "ground")
        elif s.name == "route_strip":
            nd = node("Ground", "ground_route_strip", "route")
        elif s.name == "warning_strips":
            nd = node("Ground", "ground_warning_strips", "ground")
        elif s.name == "curb_faces":
            nd = node("Curbs", "curb_faces", "curb")
        elif s.name == "trunks":
            nd = node("Trees", "tree_trunks", "trunk")
        elif s.name.startswith("crowns"):
            if crowns == "none":
                notes["skipped"].append(f"{s.name}: left out (--crowns none)")
                continue
            nd = node("Trees", "tree_" + s.name, "crown")
        elif s.name.startswith("facade_"):
            nd = node("Buildings", s.name, "building_detail")
            facade_nodes.append((nd, s))
            continue
        elif s.name == "roofs":
            notes["skipped"].append("roofs: the generator's thin dark roof covers; the roof slabs take their colour")
            continue
        else:
            nd = node("Ground", "ground_" + s.name, "ground")
        nd.add(soup_of(s), s.rgba, s.albedo, s.roughness)
    roof_cover = next((s.rgba for s in by_model.get(ground_model, []) if s.name == "roofs"), (0.30, 0.30, 0.31, 1.0))

    # --- the ground plane, the surfaces model, the collision meshes ---------------------------------------
    # The ground's collision meshes that are walked on are cut along the building outlines after the buildings
    # (cut_ground_under_buildings): kept here until then.
    ground_cols = {}
    for s in by_model.get("ground", []):
        if s.role == "visual":
            node("Ground", "ground_plane", "ground").add(soup_of(s), s.rgba)
        else:
            node("Collision", "collision_road_plane", "collision", False, "mesh", "road")
            ground_cols["collision_road_plane"] = soup_of(s, subdivide_long)
    for s in by_model.get("surfaces", []):
        if s.role == "visual":
            node("Ground", "surface_" + s.name, "ground").add(soup_of(s), s.rgba, s.albedo, s.roughness)
    curb_h = float(truth["ground"]["curb_height_m"])
    for s in by_model.get("ground_levels", []):
        if s.role != "collision":
            continue
        sp = soup_of(s)
        if s.name == "raised":
            # one mesh in Gazebo; here by what a face is: tops and ramps (walked on), curb faces, tree trunks
            g = np.cross(sp.P[:, 1] - sp.P[:, 0], sp.P[:, 2] - sp.P[:, 0])
            up = g[:, 2] > 0.5 * np.linalg.norm(g, axis=1)
            trunk = ~up & (sp.P[:, :, 2].max(axis=1) > curb_h + 1e-3)
            for mask, name, surface in ((up, "collision_raised_ground", "walk"), (~up & ~trunk, "collision_curb_faces", "curb"),
                                        (trunk, "collision_tree_trunks", "tree")):
                nd = node("Collision", name, "collision", False, "mesh", surface)
                if name == "collision_raised_ground":
                    ground_cols[name] = Soup(sp.P[mask], sp.N[mask])
                else:
                    nd.add(Soup(sp.P[mask], sp.N[mask]), (0.5, 0.5, 0.5, 0.0), invisible=True)
        elif s.name == "turf":
            node("Collision", "collision_turf", "turf", False, "mesh", "lawn")
            ground_cols["collision_turf"] = sp
        else:
            node("Collision", "collision_" + s.name, "collision", False, "mesh", "none").add(sp, (0.5, 0.5, 0.5, 0.0), invisible=True)

    # --- furniture and structures: one node per thing --------------------------------------------------------
    for model, group, category, surface, rx in (("furniture", "Furniture", "furniture", "furniture", r"(.+)_\d+"),
                                                ("structures", "Structures", "structure", "structure", r"([a-z]+\d+)_\d+")):
        solid, visual_only, col_only = solid_and_visual(by_model.get(model, []))
        for group_of, collider, suffix in ((solid, "mesh", ""), (visual_only, "none", "_visual")):
            for s in group_of:
                m = re.fullmatch(rx, s.name)
                node(group, f"{category}_{m.group(1) if m else s.name}{suffix}", category, True, collider, surface).add(soup_of(s), s.rgba, s.albedo, s.roughness)
        for s in col_only:
            node("Collision", f"collision_{model}_{s.name}", "collision", False, "mesh", surface).add(soup_of(s), (0.5, 0.5, 0.5, 0.0), invisible=True)

    # --- buildings: shells ----------------------------------------------------------------------------------
    door_src = collect_doors(ROOT)
    low_parts = collect_low_parts(ROOT)
    noted = collect_entrances_noted(ROOT)
    known = {b["name"] for b in truth["buildings"]}
    doors_refused = [dict(r, reason="its building is not one of the world's buildings") for r in door_src["records"] if r["building"] not in known]
    noted_elsewhere = sorted(set(noted["by_building"]) - known)
    if noted_elsewhere:
        raise SystemExit(f"Street View notes name buildings the world does not have: {noted_elsewhere}")
    buildings_out, openings_all, door_count, envelopes, pads_cut = [], [], 0, [], []
    for bi, model in enumerate(building_models):
        tb = truth["buildings"][bi]
        bid = f"bldg_{bi:02d}"
        ms = by_model[model]
        vis = {s.name: s for s in ms if s.role == "visual"}
        slab_boxes = [s for s in ms if s.role == "visual" and re.fullmatch(r"s\d+_\d+", s.name)]
        if "v" in vis and vis["v"].geom["type"] == "polyline":
            if not np.allclose(vis["v"].T, np.eye(4)):
                raise NotImplementedError(f"{model}: a posed building block")
            h = vis["v"].geom["height"]
            regions, zb = [PolyRegion(vis["v"].geom["points"])], [0.0, h]
            wall_rgba = vis["v"].rgba
            roof_rgba = vis["roof"].rgba if "roof" in vis else roof_cover
            skip = {"v", "roof"}
        elif slab_boxes:
            own = [tb["pts"]] + [r["pts"] for r in truth["roofed_areas"] if r["building"] == tb["name"]] \
                + [c["pts"] for c in truth["courtyards"] if c["building"] == tb["name"]]
            gx = sorted({round(p[0], 2) for poly in own for p in poly})
            gy = sorted({round(p[1], 2) for poly in own for p in poly})

            def snap(v, grid):
                b = min(grid, key=lambda q: abs(q - v))
                if abs(b - v) > 0.006:
                    raise SystemExit(f"{model}: SDF box edge at {v:.3f} is not a corner coordinate of {tb['name']} in truth.json")
                return b
            slabs = {}
            for s in slab_boxes:
                if not np.allclose(s.T[:3, :3], np.eye(3)):
                    raise NotImplementedError(f"{model}/{s.name}: a turned slab box")
                (cx, cy, cz), (sx, sy, sz) = s.T[:3, 3], s.geom["size"]
                k = int(s.name[1:].split("_")[0])
                slabs.setdefault(k, {"rects": [], "z": set()})
                slabs[k]["rects"].append((snap(cx - sx / 2, gx), snap(cy - sy / 2, gy), snap(cx + sx / 2, gx), snap(cy + sy / 2, gy)))
                slabs[k]["z"].add((round(cz - sz / 2, 3), round(cz + sz / 2, 3)))
            regions, zb = [], [0.0]
            for k in sorted(slabs):
                if len(slabs[k]["z"]) != 1:
                    raise SystemExit(f"{model}: slab {k} has boxes of different heights")
                z0, z1 = next(iter(slabs[k]["z"]))
                if abs(z0 - zb[-1]) > 1e-3:
                    raise SystemExit(f"{model}: slab {k} starts at {z0}, the one below ends at {zb[-1]}")
                regions.append(GridRegion.from_rects(gx, gy, slabs[k]["rects"]))
                zb.append(z1)
            for lo, hi in zip(regions[:-1], regions[1:]):
                if not lo.within(hi):
                    raise NotImplementedError(f"{model}: a storey that is smaller than the one below it")
            h = zb[-1]
            wall_rgba, roof_rgba = slab_boxes[0].rgba, roof_cover
            skip = {s.name for s in slab_boxes}
        else:
            raise SystemExit(f"{model}: neither a polyline block nor slab boxes: do not know how to hollow it")

        # local ground under the building: the generator's level grid, cell centres inside the ground floor
        zs = [ground_u(gx0 + (c + 0.5) * gres, gy1 - (r + 0.5) * gres)
              for r in range(int((gy1 - max(p[1] for p in tb["pts"])) / gres), int((gy1 - min(p[1] for p in tb["pts"])) / gres) + 1)
              for c in range(int((min(p[0] for p in tb["pts"]) - gx0) / gres), int((max(p[0] for p in tb["pts"]) - gx0) / gres) + 1)
              if regions[0].contains(gx0 + (c + 0.5) * gres, gy1 - (r + 0.5) * gres)]
        g_u = float(np.median(zs))
        floor_u = round(g_u + FLOOR_ABOVE_GROUND, 4)
        if h - ROOF_T <= floor_u + DOOR_H or (len(zb) > 2 and zb[1] + WALL_T - floor_u <= DOOR_H):
            raise SystemExit(f"{model}: too low for a {DOOR_H} m door under a {ROOF_T} m roof")

        walls0, problems = wall_edges(regions[0].loops(), WALL_T)
        recs = [r for r in door_src["records"] if r["building"] == tb["name"]]
        placed, refused = place_doors(recs, walls0, door_snap)
        doors_refused += refused
        by_edge = {}
        for d in placed:
            by_edge.setdefault((d["wall"]["loop"], d["wall"]["k"]), []).append((d["s"] - d["width_m"] / 2, d["s"] + d["width_m"] / 2, floor_u + DOOR_H))
            openings_all.append(((d["e"], d["n"]), d["wall"]["n_out"], d["width_m"] / 2, floor_u - 0.02, floor_u + DOOR_H))
        door_count += len(placed)

        t_floor, t_walls, t_roof = TriList(), TriList(), TriList()
        regions[0].slab(t_floor, 0.0, floor_u)
        for k, reg in enumerate(regions):
            top = len(regions) - 1 == k
            lo = floor_u if k == 0 else zb[k] + WALL_T
            hi = h - ROOF_T if top else zb[k + 1] + WALL_T
            wk, pk = (walls0, []) if k == 0 else wall_edges(reg.loops(), WALL_T)
            problems += pk
            build_walls(t_walls, wk, lo, hi, by_edge if k == 0 else None)
            if k > 0:                                  # the underside of this storey where the one below is open
                reg.minus(regions[k - 1]).slab(t_walls, zb[k], zb[k] + WALL_T)
        regions[-1].slab(t_roof, h - ROOF_T, h)
        # the space the building takes up, storey by storey: front panels are clipped out of it (clip_to_open_air)
        env_pts = [q for reg in regions for lp in reg.loops() for q in lp]
        envelopes.append({"id": bid, "zb": list(zb), "regions": regions,
                          "bbox": (min(q[0] for q in env_pts), min(q[1] for q in env_pts), max(q[0] for q in env_pts), max(q[1] for q in env_pts))})
        node("Buildings", f"{bid}_walls", "building_wall", True, "mesh", "building").add(t_walls.soup(), wall_rgba)
        node("Buildings", f"{bid}_roof", "building_roof", True, "mesh", "building").add(t_roof.soup(), roof_rgba)
        node("Buildings", f"{bid}_floor", "building_floor", True, "mesh", "building").add(t_floor.soup(), (0.72, 0.71, 0.68, 1.0))

        # what stands outside the block, as it is: columns, canopies (solid), floor pads and window bands (looks only)
        block = skip | {"c"} | {n + "_c" for n in skip}          # the solid block itself: replaced by the shell
        solid, visual_only, col_only = solid_and_visual([s for s in ms if s.name not in block])
        for s in solid:
            node("Buildings", f"{bid}_details", "building_detail", True, "mesh", "building").add(soup_of(s), s.rgba, s.albedo, s.roughness)
        for s in visual_only:
            sp = None
            if re.fullmatch(r"floor\d+", s.name):            # a floor pad under the open ground floor: not into the shell
                pad = clip_pad(s, regions[0], model)
                if pad is not None:
                    sp, flipped, dropped = fix_winding(pad)
                    sx, sy = s.geom["size"][:2]
                    kept = float(sum(0.5 * np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) for t in sp.P
                                     if np.cross(t[1] - t[0], t[2] - t[0])[2] > 0))
                    pads_cut.append({"building": bid, "name": s.name, "area_before_m2": round(sx * sy, 2),
                                     "area_after_m2": round(kept, 2), "top_u": round(float(s.T[2, 3] + s.geom["size"][2] / 2), 4)})
            node("Buildings", f"{bid}_details_visual", "building_detail", True, "none", "none").add(
                sp if sp is not None else soup_of(s), s.rgba, s.albedo, s.roughness)
        for s in col_only:
            node("Collision", f"collision_{bid}_{s.name}", "collision", False, "mesh", "building").add(soup_of(s), (0.5, 0.5, 0.5, 0.0), invisible=True)

        top_loops = regions[-1].loops()
        opens = [r for r in truth["roofed_areas"] if r["building"] == tb["name"]]
        buildings_out.append({
            "low_parts": low_parts.get(tb["name"], []),
            "id": bid, "sdf_model": model, "name": tb["name"], "height_m": round(h, 3), "roof_u": round(h, 3),
            "roof_thickness_m": ROOF_T, "ground_u": round(g_u, 3), "floor_u": floor_u, "wall_thickness_m": WALL_T,
            "interior_empty": True, "offset_clean": not problems, "offset_notes": sorted(set(problems)),
            "footprint_area_m2": round(sum(area2d(lp) for lp in top_loops if area2d(lp) > 0), 2),
            "footprint": pts(top_loops[0]),
            "courtyards": [{"outline": pts(lp[::-1])} for lp in top_loops[1:]],
            "open_ground_floor": [{"clear_height_m": r["clear_height_m"], "ceiling_u": round(g_u + r["clear_height_m"], 3),
                                   "outline": pts(r["pts"])} for r in opens],
            "doors": [{"name": d["name"], "e": round(d["e"], 3), "n": round(d["n"], 3), "width_m": d["width_m"], "height_m": DOOR_H,
                       "sill_u": floor_u, "normal_e": round(d["wall"]["n_out"][0], 4), "normal_n": round(d["wall"]["n_out"][1], 4),
                       "recorded_e": d["rec_e"], "recorded_n": d["rec_n"], "snap_m": round(d["snap_m"], 3),
                       "shift_m": round(d["shift_m"], 3),
                       "wall_along_noted_side": {None: "not stated", True: "yes", False: "no"}[d["along_facade"]],
                       "kind": d["kind"], "source": d["source"]} for d in placed],
            "wall_node": f"{bid}_walls", "roof_node": f"{bid}_roof", "floor_node": f"{bid}_floor",
            "detail_node": f"{bid}_details" if solid else "", "approximate": bool("Calumet" in tb["name"]),
            "source_notes": SOURCE_NOTES.get(tb["name"], ""),
            "entrances_noted": noted["by_building"].get(tb["name"], [])})

    # --- the ground's collision meshes, cut along the building outlines -------------------------------------
    # No ground collision stands inside a building's enclosed outline in the shared nodes: the raised ground there is
    # the building's own node, collision_ground_<id> (walk level, as before, so without the interiors nothing the cart
    # or the people touch changes), which the interiors layer hides under a building it furnishes, as it hides the
    # ground layer's slab (Editor/CampusInteriorsBuilder.cs): its own lowest slab is then the floor, and no ground
    # collider passes through a storey below grade. The road plane and the turf inside are dropped (the raised ground
    # covers them; any bare piece is filled at road level in the building's node). Courtyards and open ground floors
    # are outdoors and keep their ground; so do the walks, steps and landings outside the walls.
    regions = enclosed_regions(buildings_out)
    cut_out, cut_in, cut_stats = cut_ground_under_buildings(ground_cols, regions)
    for name, sp in cut_out.items():
        nodes[name].add(sp, (0.5, 0.5, 0.5, 0.0), invisible=True)
    for b in buildings_out:
        sp = cut_in.get(b["id"])
        b["ground_node"] = f"collision_ground_{b['id']}" if sp is not None and len(sp) else ""
        if b["ground_node"]:
            node("Collision", b["ground_node"], "collision", False, "mesh", "walk").add(sp, (0.5, 0.5, 0.5, 0.0), invisible=True)
    notes["ground_under_buildings"] = dict(cut_stats, buildings=len(cut_in),
                                           enclosed_m2=round(sum(g.area for g in regions.values()), 1))

    cut_total = 0
    panels = {"quads": 0, "quads_changed": 0, "area_m2": 0.0, "area_removed_m2": 0.0}
    panels_by_building = {}
    for nd, s in facade_nodes:                      # building fronts: as generated, in open air only, minus the door openings
        cut = [0]

        def opened(raw):
            sp, st = clip_to_open_air(raw, envelopes)
            for k in panels:
                panels[k] += st[k]
            for k, v in st["by_building"].items():
                panels_by_building[k] = panels_by_building.get(k, 0.0) + v
            if not keep_door_panels:
                sp, cut[0] = cut_facade_doors(sp, openings_all)
            return sp
        nd.add(soup_of(s, opened), s.rgba, s.albedo, s.roughness)
        cut_total += cut[0]
    panels = {k: (round(v, 2) if isinstance(v, float) else v) for k, v in panels.items()}
    panels["removed_inside"] = [{"building": k, "area_m2": round(v, 2)} for k, v in sorted(panels_by_building.items())]

    handled = {ground_model, "ground", "surfaces", "ground_levels", "furniture", "structures", *building_models}
    for m in sorted(set(by_model) - handled):
        notes["skipped"].append(f"model {m}: not exported (no rule for it)")

    # --- write the GLB --------------------------------------------------------------------------------------
    osm = json.loads((SRC / "pnw_hammond_osm.json").read_text())
    attribution = [
        f"© OpenStreetMap contributors, ODbL 1.0 (snapshot {osm.get('osm_base', '?')}): building outlines and walkway lines",
        "Indiana GIO orthophoto 2023 (IndianaMap, Lake County, 6-inch), CC0: the ground pictures, repainted by tools/campus_paint.py",
        "USGS 3DEP lidar 2018 (IN_Statewide_Opt2_B1_2017), public domain: ground levels, trees, roof heights, some outlines",
        "Building fronts and tree crowns: our own generated pictures and shapes (tools/blender, worlds_src/assets)",
        "Google Street View was looked at for counts and kinds only (worlds_src/street_view); no Google imagery or geometry is in these files",
        "Calumet Hall: outline measured from PNW's illustrated campus map, about +/- 5 m; nothing copied",
        "Simulation only: nothing here is measured on site",
    ]
    glb = Glb("tools/unity_export.py (pnw-delivery-robot)", "; ".join(attribution[:3]))
    group_children = {g: [] for g in GROUPS}
    for name, e, n, u in ANCHORS:
        group_children["Anchors"].append(glb.node(name, translation=to_gltf((e, n, u)), extras={"e": e, "n": n, "u": u}))
    manifest_nodes, stats = [], {g: {"nodes": 0, "triangles": 0, "vertices": 0} for g in GROUPS}
    stats["Anchors"]["nodes"] = len(ANCHORS)
    for nd in sorted(nodes.values(), key=lambda q: (GROUPS.index(q.group), q.name)):
        prims = [(Soup.join(soups), glb.material((*key[0][:3], 0.0 if key[3] else key[0][3]), key[1], key[2], key[3]))
                 for key, soups in nd.prims.items()]
        if not any(len(p[0]) for p in prims):
            continue
        mi, ntri, nvert = glb.mesh(nd.name, prims)
        group_children[nd.group].append(glb.node(nd.name, mesh=mi, extras={"category": nd.category}))
        manifest_nodes.append({"name": nd.name, "group": nd.group, "category": nd.category, "render": nd.render,
                               "collider": nd.collider, "surface": nd.surface, "triangles": ntri})
        for k, v in (("nodes", 1), ("triangles", ntri), ("vertices", nvert)):
            stats[nd.group][k] += v
    root = glb.node("PnwHammondCampus", children=[glb.node(g, children=group_children[g]) for g in GROUPS])
    out.mkdir(parents=True, exist_ok=True)
    size = glb.write(out / "campus.glb", root)

    # --- the manifest ---------------------------------------------------------------------------------------
    try:
        sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        sha = "unknown"
    wps = [(float(x), float(y)) for x, y in route["waypoints"]]
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    manifest = {
        "schema": 1, "units": "metres", "generated": now, "generator": "tools/unity_export.py", "source_commit": sha,
        "simulation_only": True,
        "frame": {"campus": "e east, n north, u up, metres", "gltf": "X = -e, Y = u, Z = n (right-handed)",
                  "unity_after_gltf_import": "X = e, Y = u, Z = n (left-handed: the importer negates X)"},
        "origin": {"lat": facts["lat"], "lon": facts["lon"],
                   "note": ("campus frame origin: the centroid of the Student Union and Library outline in OpenStreetMap "
                            "(worlds_src/pnw_hammond_osm.json origin_latlon, read from the SDF's spherical_coordinates). "
                            "The generator's flat-earth scale: e = (lon - lon0) * cos(lat0) * 111320, n = (lat - lat0) * 110574. "
                            "Not surveyed; this is not yet the SLAM map frame.")},
        "anchors": [{"name": nm, "e": e, "n": n, "u": u} for nm, e, n, u in ANCHORS],
        "nodes": manifest_nodes,
        "buildings": buildings_out,
        "doors_not_cut": [{"building": r["building"], "name": r["name"], "e": r["e"], "n": r["n"], "reason": r["reason"],
                           "source": r["source"]} for r in doors_refused],
        "doors_policy": ("A door is cut only where worlds_src/pnw_hammond_building_details.yaml (doors with `at`) or "
                         "worlds_src/pnw_hammond_extra.yaml (endpoints.*.door) gives its position. Street View notes "
                         "(worlds_src/street_view/*.yaml) give no positions: their doors are listed per building under "
                         "entrances_noted, without coordinates, and are not cut."),
        "doors_without_position": [{"building": r["building"], "file": "worlds_src/" + r["file"], "where": r["where"]}
                                   for r in door_src["without_position"]],
        "entrances_noted_total": sum(len(v) for v in noted["by_building"].values()),
        "entrances_noted_coordinates_left_out": noted["coordinates_left_out"],
        "front_panels": dict(panels, note="building-front panels clipped to open air: the parts inside any building's storey "
                                          "outline (buried in an abutting wall, or above an open floor's ceiling) are left out"),
        "floor_pads_cut": pads_cut,
        "ground": {"curb_height_m": curb_h, "road_u": 0.0, "raised_u": curb_h,
                   "note": "two flat levels (tools/campus_ground.py): car surfaces at u = 0, lawns and walkways one curb higher, 1:12 ramps between"},
        "route": {"name": "SULB to Calumet Hall", "length_m": route["length_m"],
                  "length_from_waypoints_m": round(sum(math.dist(a, b) for a, b in zip(wps[:-1], wps[1:])), 3),
                  "waypoints": [{"e": x, "n": y, "u": round(ground_u(x, y), 3)} for x, y in wps]},
        "attribution": attribution,
    }
    (out / "campus_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    cart = cart_json(sha, now)
    (out / "cart.json").write_text(json.dumps(cart, indent=1) + "\n")

    return {"out": str(out), "campus_glb_bytes": size, "campus_glb_mb": round(size / 1e6, 2),
            "manifest_bytes": (out / "campus_manifest.json").stat().st_size, "cart_bytes": (out / "cart.json").stat().st_size,
            "groups": stats, "triangles": sum(v["triangles"] for v in stats.values()),
            "mesh_nodes": len(manifest_nodes), "materials": len(glb.j["materials"]), "textures": len(glb.j.get("images", [])),
            "buildings": len(buildings_out), "buildings_with_a_door": sum(1 for b in buildings_out if b["doors"]),
            "doors_cut": door_count, "doors_not_cut": len(doors_refused), "facade_panels_opened": cut_total,
            "entrances_noted": sum(len(v) for v in noted["by_building"].values()), "front_panels": panels, "floor_pads_cut": pads_cut,
            "offset_not_clean": [b["id"] for b in buildings_out if not b["offset_clean"]],
            "crowns": crowns, "notes": notes, "source_commit": sha}


def cart_json(sha: str, now: str) -> dict:
    """The cart's numbers for Unity, from params/cart.yaml (the single source of truth), names kept.
    Poses stay as the YAML has them: [x, y, z, roll, pitch, yaw] in base_link (x forward, y left, z up; metres,
    radians; origin on the ground under the middle of the drive axle). Keys ending in _computed are worked out here."""
    p = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    s, w, c, d, b = p["sensors"], p["wheel"], p["caster"], p["drivetrain"], p["body"]
    cam, li, l3 = s["camera"], s["lidar"], s.get("lidar3d")
    out = {
        "schema": 1, "units": "metres, kilograms, radians, seconds; degrees where a key ends in _deg",
        "generated": now, "generator": "tools/unity_export.py", "source": "params/cart.yaml", "source_commit": sha,
        "frame": "base_link: x forward, y left, z up; origin on the ground under the middle of the drive axle. pose = [x, y, z, roll, pitch, yaw]",
        "simulation_only": True,
        "meta": p["meta"],
        "envelope": p["envelope"],
        "mass_budget": p["mass_budget"],
        "mass": {"body": b["mass"], "wheel": w["mass"], "caster_wheel": c["wheel_mass"], "caster_fork": c["fork_mass"],
                 "total_computed": round(b["mass"] + 2 * w["mass"] + 2 * (c["wheel_mass"] + c["fork_mass"]), 3),
                 "total_note": "body.mass + 2 wheel.mass + 2 (caster.wheel_mass + caster.fork_mass), as tools/gen_model.py mass_and_com; no payload",
                 "com": list(b["com"])},
        "wheel": {k: w[k] for k in ("radius", "width", "mass", "friction")},
        "caster": {k: c[k] for k in ("pin_x", "pin_y", "radius", "width", "trail", "wheel_mass", "fork_mass", "friction")},
        "drivetrain": {"layout": d["layout"], "track_width": d["track_width"], "max_speed": d["max_speed"],
                       "service_speed": d["service_speed"], "max_accel": d["max_accel"], "max_decel": d["max_decel"],
                       "motor": d["motor"]},
        "footprint": p["footprint"],
        # The body's boxes, mass and centre of mass, for the Unity cart's collision boxes and inertia (CartBuilder,
        # CartAgent): the boxes and the inertia formula tools/gen_model.py gave the Gazebo cart (tag gazebo-final).
        "body": copy.deepcopy(b),
        "sensors": {
            "camera": {"pose": list(cam["pose"]), "rate": cam["rate"], "width": cam["width"], "height": cam["height"],
                       "hfov_deg": cam["hfov_deg"],
                       "vfov_deg_computed": round(math.degrees(2 * math.atan(math.tan(math.radians(cam["hfov_deg"]) / 2) * cam["height"] / cam["width"])), 3),
                       "vfov_note": "2 atan(tan(hfov / 2) * height / width): Unity cameras take the vertical angle"},
            "lidar": {"pose": list(li["pose"]), "fov_deg": li["fov_deg"], "rate": li["rate"], "samples": li["samples"],
                      "angular_resolution_deg_computed": round(li["fov_deg"] / li["samples"], 4),
                      "range_min": li["range_min"], "range_max": li["range_max"], "noise_std": li["noise_std"]},
        },
    }
    if p.get("anti_tip"):
        # Two free wheels ahead of the drive axle, off the ground (S30, 25 Dec 2026). Copied whole; the Unity cart does not build them yet:
        # CartBuilder would add two frictionless-rolling spheres of wheel.radius at (axle_x, +-axle_y, clearance + wheel.radius).
        out["anti_tip"] = copy.deepcopy(p["anti_tip"])
    if l3:
        out["sensors"]["lidar3d"] = {
            "pose": list(l3["pose"]), "elevation_min_deg": l3["elevation_min_deg"], "elevation_max_deg_computed": 90.0,
            "fov_note": "a hemisphere about the unit's own axis: 360 deg around it, from elevation_min_deg up to the axis (90 deg), as tools/gen_model.py",
            "spokes_per_s": l3["spokes_per_s"], "rev_per_s": l3["rev_per_s"], "points_per_s": l3["points_per_s"],
            "rate_computed": l3["rev_per_s"],
            "spokes_per_rev_computed": int(l3["spokes_per_s"] / l3["rev_per_s"]),
            "points_per_spoke_computed": int(l3["points_per_s"] / l3["spokes_per_s"]),
            "resolution_note": "int(spokes_per_s / rev_per_s) spokes per turn, int(points_per_s / spokes_per_s) points along each, as tools/gen_model.py",
            "range_min": l3["range_min"], "range_max": l3["range_max"], "noise_std": l3["noise_std"],
            "status": "proposed part (Unitree L2, D-017): not bought, not bench-checked"}
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from", dest="work", default=None,
                    help="folder of a finished tools/gen_campus.py run (campus.sdf, truth.json, route.json, levels.npz, models/); "
                         "default: run the generator into a temp folder (about 80 s)")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--crowns", choices=["full", "none"], default="full",
                    help="none: leave the tree crowns out (the heaviest group that nothing drives on); trunks stay")
    ap.add_argument("--door-snap-m", type=float, default=DOOR_SNAP, help="how far a written door position may be from its wall")
    ap.add_argument("--keep-door-panels", action="store_true", help="do not open the building-front panels at the doors")
    a = ap.parse_args()
    tmp = None
    if a.work:
        work = Path(a.work)
    else:
        tmp = tempfile.TemporaryDirectory(prefix="unity_export_")
        work = Path(tmp.name)
        r = subprocess.run(gen_args(work), capture_output=True, text=True)
        if r.returncode != 0:
            sys.stderr.write(r.stdout + r.stderr)
            raise SystemExit("tools/gen_campus.py failed")
    for need in ("campus.sdf", "truth.json", "route.json", "levels.npz", "models/pnw_ground/model.sdf"):
        if not (work / need).exists():
            raise SystemExit(f"{work / need} is missing: run the generator with\n  " + " ".join(gen_args(work)[1:]))
    print(json.dumps(export(work, Path(a.out), a.crowns, a.door_snap_m, a.keep_door_panels), indent=1))
    if tmp:
        tmp.cleanup()


if __name__ == "__main__":
    main()
