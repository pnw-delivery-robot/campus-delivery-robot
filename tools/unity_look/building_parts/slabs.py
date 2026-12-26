"""Roof, floor and soffits, the columns and canopies the generator placed, and its structures beside the buildings."""
from __future__ import annotations

import math
import re

import numpy as np
import unity_export as ue
import yaml
from building_parts.mesh import Mesh, box_mesh, cylinder_mesh, v3
from building_parts.notes import SRC
from building_parts.site import ROOF_T, WALL_T, Building, Site


def _triangles(reg) -> list:
    """A floor plan as triangles of (e, n) corners."""
    if isinstance(reg, ue.PolyRegion):
        return [(reg.ring[i], reg.ring[j], reg.ring[k]) for i, j, k in reg._tris]
    out, xs, ys = [], reg.xs, reg.ys
    for j, i in np.argwhere(reg.cover).tolist():
        a, b, c, d = (xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])
        out += [(a, b, c), (a, c, d)]
    return out


def _flat(mesh: Mesh, mat: str, tris: list, z: float, up: bool, tile: tuple = (1, 1)) -> None:
    for a, b, c in tris:
        pts = [v3((q[0], q[1], z)) for q in ((a, b, c) if up else (a, c, b))]
        mesh.tri(mat, pts, (0, 0, 1 if up else -1), tuple((q[0] / tile[0], q[1] / tile[1]) for q in pts))


def _side(mesh: Mesh, mat: str, a, b, z0: float, z1: float, uv=None) -> None:
    """The upright face over the edge a -> b, facing away from a floor plan that lies to its left."""
    d = ue._unit(ue._sub(b, a))
    mesh.quad(mat, v3((a[0], a[1], z0)), v3((b[0], b[1], z0)), v3((b[0], b[1], z1)), v3((a[0], a[1], z1)), (d[1], -d[0], 0), uv)


def mesh_slabs(b: Building) -> None:
    mats = b.site.mats
    roof = mats.get(b.style.get("roof", "roof_membrane"))
    ceiling, inside = mats.get("ceiling"), mats.get("floor_interior")
    top = _triangles(b.regions[-1])
    _flat(b.roof, roof, top, b.roof_top, True, mats.tile(roof))
    _flat(b.roof, ceiling, top, b.roof_top - ROOF_T, False)
    ground = _triangles(b.regions[0])
    _flat(b.floor, inside, ground, b.floor_u, True)
    _flat(b.floor, inside, ground, 0.0, False)
    side = mats.get("concrete_grey")
    for loop in b.regions[0].loops():
        for p, q in zip(loop, loop[1:] + loop[:1], strict=True):
            _side(b.floor, side, p, q, 0.0, b.floor_u)
    for k in range(1, len(b.regions)):              # soffits over open ground floors (the edge beam is its outer side)
        _soffit(b, b.regions[k].minus(b.regions[k - 1]), b.zb[k])


def _soffit(b: Building, reg, z0: float) -> None:
    tris, z1, mats = _triangles(reg), z0 + WALL_T, b.site.mats
    if not tris:
        return
    edge = mats.get("concrete_light")
    tw, th = mats.tile(edge)
    _flat(b.shell, mats.get("ceiling"), tris, z0, False)
    _flat(b.shell, mats.get("floor_interior"), tris, z1, True)
    for (i0, j0), (i1, j1) in reg._edges():
        p, q = (reg.xs[i0], reg.ys[j0]), (reg.xs[i1], reg.ys[j1])
        long = math.dist(p, q) / tw
        _side(b.shell, edge, p, q, z0, z1, [(0, z0 / th), (long, z0 / th), (long, z1 / th), (0, z1 / th)])


def mesh_details(b: Building) -> tuple[Mesh, Mesh, Mesh]:
    """(columns, canopies, paving): what the generator stands outside the block, re-dressed."""
    cols, canopies, paving, mats = Mesh(), Mesh(), Mesh(), b.site.mats
    named = [b.style["wall"]] + [z[-1] for z in b.style.get("zones", [])]
    brick = next((m for m in named if str(m).startswith("brick")), "concrete_light")
    for s in b.plan["solid"]:
        if s.geom["type"] == "box":
            size = s.geom["size"]
            is_canopy = s.name.startswith("canopy") or size[2] < 1.0
            mat = mats.get("concrete_light") if is_canopy else b.site.mat(brick, b.tint)
            _box(canopies if is_canopy else cols, s, mat, mats.tile(mat))
        elif s.geom["type"] == "cylinder":
            mat = mats.get("concrete_light")
            cylinder_mesh(cols, mat, s.T[:3, 3], s.geom["radius"], s.geom["length"], seg=20, tile=mats.tile(mat))
    for s in b.plan["visual_only"]:
        pad = ue.clip_pad(s, b.regions[0], b.plan["model"]) if re.fullmatch(r"floor\d+", s.name) else None
        if pad is not None:
            _pave(paving, pad, mats)
    return cols, canopies, paving


def _box(mesh: Mesh, s, mat: str, tile: tuple) -> None:
    sx, sy, sz = s.geom["size"]
    box_mesh(mesh, mat, s.T[:3, 3], (sx / 2, sy / 2, sz / 2), R=s.T[:3, :3], tile=tile)


def _pave(mesh: Mesh, pad, mats) -> None:
    mat = mats.get("paving")
    tw, th = mats.tile(mat)
    for P in pad.P:
        n = np.cross(P[1] - P[0], P[2] - P[0])
        if np.linalg.norm(n) >= 1e-12:
            mesh.tri(mat, P, n / np.linalg.norm(n), tuple((q[0] / tw, q[1] / th) for q in P))


def mesh_structures(site: Site) -> dict:
    """{slug: Mesh}: one mesh per structure, so the landmarks layer can stand in for a single one."""
    names = _structure_names()
    out: dict[str, Mesh] = {}
    for s in site.structures:
        if s.geom["type"] == "box":
            mat = site.mat("concrete_light")
            _box(out.setdefault(_slug(names, s.name), Mesh()), s, mat, site.mats.tile(mat))
    return out


def _structure_names() -> list:
    """The structures of pnw_hammond_building_details.yaml in order, each as four words of a node name ('bell_tower')."""
    st = yaml.safe_load((SRC / "pnw_hammond_building_details.yaml").read_text())["structures"]
    heads = [re.split(r"[,(]", q.get("name", q["kind"]).lower())[0] for q in st]
    return ["_".join(re.sub(r"[^a-z0-9 ]", " ", head).split()[:4]) for head in heads]


def _slug(names: list, shape_name: str) -> str:
    """'thing5_2' -> the name of structures[5], numbered when several share it."""
    match = re.match(r"[a-z]+(\d+)_", shape_name)
    if match is None:
        raise ValueError(f"{shape_name}: not the name of a structure's part")
    i = int(match.group(1))
    same = [k for k, name in enumerate(names) if name == names[i]]
    return names[i] if len(same) == 1 else f"{names[i]}_{same.index(i) + 1}"
