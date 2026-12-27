"""The triangles of a wall: its outer face in materials, its inner face, its top, the coping, and the holes for doors."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import unity_export as ue
from building_parts.defaults import D
from building_parts.mesh import v3
from building_parts.site import WALL_T, Building
from building_parts.style import wall_material
from building_parts.walls import Wall
from building_parts.window_meshes import mesh_window


@dataclass
class DoorHole:
    """A door's opening, clipped to one wall piece: a tall door may run on into the piece above (head False)."""
    s0: float
    s1: float
    z0: float
    z1: float
    head: bool

    def covers(self, s: float, z: float) -> bool:
        return self.s0 <= s <= self.s1 and self.z0 <= z <= self.z1


def mesh_wall(b: Building, w: Wall) -> None:
    if w.inner is None:                       # a wall too short for a clean offset: a plain prism (exporter's)
        _plain_prism(b, w)
        return
    doors = [DoorHole(d["s0"], d["s1"], max(d["z0"], w.z0), min(d["z1"], w.z1), d["z1"] <= w.z1 + 1e-6)
             for d in w.doors if min(d["z1"], w.z1) - max(d["z0"], w.z0) > 1e-6]
    _outer_face(b, w, doors)
    _inner_face(b, w, doors)
    _top(b, w, doors)
    for hole in w.holes:
        mesh_window(b, w, hole)
    for d in doors:
        _door_reveal(b, w, d)
    if _is_top(b, w):
        _coping(b, w)


def _is_top(b: Building, w: Wall) -> bool:
    return abs(w.z1 - b.h) < 1e-6


def _edge(b: Building) -> tuple[str, float]:
    """(material, height) of the coping at the roof edge."""
    edge = b.style.get("edge", {})
    return edge.get("mat", "stone_pale"), float(edge.get("h", D("coping_m")))


def _plain_prism(b: Building, w: Wall) -> None:
    t = ue.TriList()
    t.prism(w.w["plan"], w.z0, w.z1)
    for P in t.soup().P:
        n = np.cross(P[1] - P[0], P[2] - P[0])
        n = n / (np.linalg.norm(n) + 1e-12)
        b.shell.tri(b.site.mat(b.style["wall"], b.tint), P, n, ((0, 0), (0, 0), (0, 0)))


# ---- the outer face ----------------------------------------------------------------------------------------------

def _bands(b: Building, w: Wall) -> list:
    """[(z0, z1, material)]: the coping and the horizontal bands of the style."""
    edge_mat, coping = _edge(b)
    top, floors, sill = _is_top(b, w), [zs for zs, _ in b.storeys[1:]], D("sill_above_floor_m")
    out = [(b.h - coping, b.h, edge_mat)] if top else []
    for name, mat, h in b.style.get("bands", []):
        if name == "floors":
            out += [(zs - h / 2, zs + h / 2, mat) for zs in floors]
        elif name == "floor1" and len(b.storeys) > 2:
            out.append((floors[1] - h / 2, floors[1] + h / 2, mat))
        elif name == "parapet" and top:
            out.append((b.roof_top - 0.2, b.h - coping, mat))
        elif name == "base":
            out.append((b.floor_u - 0.2, b.floor_u + h, mat))
        elif name == "sills":
            out += [(zs + sill - h, zs + sill, mat) for zs in floors]
    return out


def _cuts(b: Building, w: Wall, holes: list, bands: list) -> tuple[list, list]:
    """The places along the wall and the heights where the face may change."""
    heights = [z for h in holes for z in (h.z0, h.z1)]
    asked = [z for z0, z1, _ in bands for z in (z0, z1)] + [z for zs, _ in b.storeys for z in (zs,)]
    asked += [zone[1] for zone in b.style.get("zones", []) + (b.side(w).get("zones") or []) if zone[0] in ("below", "above")]
    asked += [z for zone in w.zones for z in zone[2:4]]
    zs = {w.z0, w.z1, *heights, *(min(max(z, w.z0), w.z1) for z in asked)}
    ss = {0.0, w.L, *(s for h in holes for s in (h.s0, h.s1)), *(min(max(s, 0.0), w.L) for zone in w.zones for s in zone[:2])}
    return sorted(ss), sorted(zs)


def _material_at(b: Building, w: Wall, bands: list, s: float, z: float) -> str:
    for s0, s1, z0, z1, mat in reversed(w.zones):
        if s0 <= s <= s1 and z0 <= z <= z1:
            return mat
    for z0, z1, mat in bands:
        if z0 <= z <= z1:
            return mat
    storey = max([i for i, (a, _) in enumerate(b.storeys) if a <= z + 1e-6] or [0])
    return wall_material(b.style, w.side, storey, z)


def _outer_face(b: Building, w: Wall, doors: list) -> None:
    holes, bands = w.holes + doors, _bands(b, w)
    ss, zs = _cuts(b, w, holes, bands)
    for z0, z1 in zip(zs[:-1], zs[1:], strict=True):
        if z1 - z0 < 1e-6:
            continue
        zm = (z0 + z1) / 2
        run = None                            # neighbouring cells of one material become one face: [s0, s1, material]
        for s0, s1 in zip(ss[:-1], ss[1:], strict=True):
            if s1 - s0 < 1e-6:
                continue
            sm = (s0 + s1) / 2
            in_hole = any(h.s0 <= sm <= h.s1 and h.z0 <= zm <= h.z1 for h in holes)
            mat = None if in_hole else _material_at(b, w, bands, sm, zm)
            if run and run[2] == mat:
                run[1] = s1
                continue
            if run:
                _face(b, w, run, z0, z1)
            run = None if in_hole else [s0, s1, mat]
        if run:
            _face(b, w, run, z0, z1)


def _face(b: Building, w: Wall, run: list, z0: float, z1: float) -> None:
    s0, s1, m = run
    mat = b.site.mat(m, b.tint if m.startswith("brick") else None)
    tw, th = b.site.mats.tile(mat)
    u0, v0 = w.perim0, 0.0
    if m in ("precast_cream", "precast_pale", "metal_panel_silver"):     # one panel per bay and storey
        precast = m.startswith("precast")
        tw = b.bay_width(w) if precast else 1.5
        hs = [hi - lo for lo, hi in b.storeys]
        th = (sum(hs) / len(hs)) / (2 if precast else 3)
        u0, v0 = 0.0, b.storeys[0][0]
    left, right, low, high = (u0 + s0) / tw, (u0 + s1) / tw, (z0 - v0) / th, (z1 - v0) / th
    b.shell.quad(mat, w.P(s0, z0), w.P(s1, z0), w.P(s1, z1), w.P(s0, z1), w.out, [(left, low), (right, low), (right, high), (left, high)])


# ---- the other faces ---------------------------------------------------------------------------------------------

def _inner_face(b: Building, w: Wall, doors: list) -> None:
    """Holes only where doors go through; above the roof membrane it is the parapet's back."""
    top = _is_top(b, w)
    zs = {w.z0, w.z1} | {z for d in doors for z in (d.z0, d.z1)} | ({b.roof_top} if top and w.z0 < b.roof_top < w.z1 else set())
    ss = sorted(set(w.inner) | {s for d in doors for s in (d.s0, d.s1)})
    zs = sorted(zs)
    for z0, z1 in zip(zs[:-1], zs[1:], strict=True):
        parapet_back = top and z0 >= b.roof_top - 1e-6
        for s0, s1 in zip(ss[:-1], ss[1:], strict=True):
            if any(d.covers((s0 + s1) / 2, (z0 + z1) / 2) for d in doors):
                continue
            m = b.site.mat(b.style["wall"], b.tint) if parapet_back else b.site.mat("interior")
            tw, th = b.site.mats.tile(m)
            b.shell.quad(m, w.P(s1, z0, WALL_T), w.P(s0, z0, WALL_T), w.P(s0, z1, WALL_T), w.P(s1, z1, WALL_T), -w.out,
                         [(-s1 / tw, z0 / th), (-s0 / tw, z0 / th), (-s0 / tw, z1 / th), (-s1 / tw, z1 / th)])


def _top(b: Building, w: Wall, doors: list) -> None:
    """The top of the wall: the coping's top (top walls) or a hidden ledge."""
    mat = b.site.mat(_edge(b)[0]) if _is_top(b, w) else b.site.mat(b.style["wall"], b.tint)
    tw, th = b.site.mats.tile(mat)
    pieces = [w.w["plan"]]
    for d in doors:
        if not d.head:                         # a door that ends in this piece leaves its top whole
            cut = [ue.clip_convex(pc, w.a, w.d, below, s) for pc in pieces for below, s in ((True, d.s0), (False, d.s1))]
            pieces = [q for q in cut if q]
    for pc in pieces:
        pts = [v3((q[0], q[1], w.z1)) for q in pc]
        for i in range(1, len(pts) - 1):
            tri = (pts[0], pts[i], pts[i + 1])
            b.shell.tri(mat, tri, (0, 0, 1), tuple((p[0] / tw, p[1] / th) for p in tri))


def _door_reveal(b: Building, w: Wall, d: DoorHole) -> None:
    """Jambs and head through the whole wall."""
    m = b.site.mat(wall_material(b.style, w.side, 0, d.z0 + 1.0), b.tint)
    tw, th = b.site.mats.tile(m)
    deep, low, high = WALL_T / tw, d.z0 / th, d.z1 / th
    for s, n in ((d.s0, w.along), (d.s1, -w.along)):
        b.shell.quad(m, w.P(s, d.z0, 0), w.P(s, d.z0, WALL_T), w.P(s, d.z1, WALL_T), w.P(s, d.z1, 0), n,
                     [(0, low), (deep, low), (deep, high), (0, high)])
    if d.head:
        b.shell.quad(m, w.P(d.s0, d.z1, 0), w.P(d.s1, d.z1, 0), w.P(d.s1, d.z1, WALL_T), w.P(d.s0, d.z1, WALL_T), (0, 0, -1),
                     [(d.s0 / tw, 0), (d.s1 / tw, 0), (d.s1 / tw, WALL_T / th), (d.s0 / tw, WALL_T / th)])


def _coping(b: Building, w: Wall) -> None:
    """The coping cap: a lip standing out of the wall face (visual only), longer by the lip at each end so that
    neighbouring caps meet."""
    edge_mat, height = _edge(b)
    lip, L, trim = float(b.style.get("edge", {}).get("lip", D("coping_lip_m"))), w.L, b.trim
    mat = b.site.mat(edge_mat)
    tw, th = b.site.mats.tile(mat)
    low, more, up = b.h - height, w.along * lip, v3((0, 0, height))
    a_out, b_out = w.P(0, low, -lip) - more, w.P(L, low, -lip) + more
    a_top, b_top = a_out + up, b_out + up
    flat = [(0, 0), (L / tw, 0), (L / tw, lip / th), (0, lip / th)]
    wide = (L + 2 * lip) / tw
    trim.quad(mat, a_out, b_out, b_top, a_top, w.out, [(0, low / th), (wide, low / th), (wide, b.h / th), (0, b.h / th)])
    trim.quad(mat, a_top, b_top, w.P(L, b.h, 0) + more, w.P(0, b.h, 0) - more, (0, 0, 1), flat)
    trim.quad(mat, w.P(0, low, 0) - more, w.P(L, low, 0) + more, b_out, a_out, (0, 0, -1), flat)
