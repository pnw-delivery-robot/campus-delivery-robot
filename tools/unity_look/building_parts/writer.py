"""Write campus_buildings.glb: a node per part, door leaves about their hinges, and an animation per door."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import unity_export as ue
from building_parts.defaults import D
from building_parts.door_meshes import Leaf
from building_parts.gltf import C_GL, Glb, quat_of, to_gl
from building_parts.layer import Layer

GEN = "tools/unity_look/buildings.py"
STEPS = 9                      # key frames of a door's animation


def write_glb(layer: Layer, path: Path) -> tuple[Glb, int, list]:
    """(the file's writer, its size in bytes, what each node is)."""
    credits_ = ["Building outlines, heights, storeys, open floors, columns and canopies: the truth layer (campus_manifest.json, "
                "tools/unity_export.py) from OpenStreetMap (ODbL), the 2018 USGS lidar and our notes",
                "Looks: procedural textures and our own geometry (tools/unity_look); Street View was looked at for counts and kinds "
                "only (worlds_src/street_view); no Google imagery or geometry is in this file"]
    glb = Glb(GEN + " (pnw-delivery-robot)", "; ".join(credits_))
    children = [glb.node_full("anchor_origin", translation=(0.0, 0.0, 0.0), extras={"e": 0.0, "n": 0.0, "u": 0.0})]
    index, listed = {}, []
    for nd in layer.nodes:
        prims = [(soup, glb.pbr_material(mat, layer.site.mats.defs[mat])) for mat, soup in sorted(nd.mesh.soups().items())]
        if nd.leaf is None:
            mi, ntri, _ = glb.mesh(nd.name, prims)          # campus coordinates: glb.mesh converts
            index[nd.name] = glb.node_full(nd.name, mesh=mi, extras={"category": nd.category})
        else:
            mi, ntri, _ = glb.mesh(nd.name, _about_the_hinge(nd.leaf, prims))
            index[nd.name] = glb.node_full(
                nd.name, mesh=mi, translation=to_gl(nd.leaf.hinge), rotation=quat_of(_turned(nd.leaf)) if nd.leaf.side == "head" else None,
                extras={"category": nd.category, "hinge": "local origin; opens about local +Y"})
        children.append(index[nd.name])
        listed.append({"name": nd.name, "category": nd.category, "render": True, "collider": nd.collider,
                       "surface": nd.surface, "static": nd.leaf is None, "building_id": nd.building_id, "triangles": ntri})
    for d in layer.doors:
        glb.animation(f"{d['id']}_open", [(index[leaf.name], *_opening(leaf)) for leaf in d["leaves"]])
    root = glb.node_full("CampusBuildings", children=children)
    path.parent.mkdir(parents=True, exist_ok=True)
    return glb, glb.write(path, root), listed


def _turned(leaf: Leaf) -> np.ndarray:
    """The leaf node's own rotation: for an overhead door local +Y runs along the head (the hinge line), +Z outward."""
    if leaf.side != "head":
        return np.eye(3)
    along, out = to_gl(leaf.axis), to_gl(leaf.out)
    return np.stack([np.cross(along, out), along, out], axis=1)


def _about_the_hinge(leaf: Leaf, prims: list) -> list:
    """The leaf's triangles in its node's own axes: local = R^T (C p - hinge). glb.mesh() turns campus axes into glTF
    axes itself (ue.to_gltf = q @ C^T), so it is handed local @ C."""
    R = _turned(leaf)
    turn, move = R.T @ C_GL, -R.T @ to_gl(leaf.hinge)
    return [(ue.Soup((s.P @ turn.T + move) @ C_GL, (s.N @ turn.T) @ C_GL, s.UV), mat) for s, mat in prims]


def open_degrees(leaf: Leaf) -> float:
    """The opening turn about the leaf's local +Y in glTF, 90 degrees outward."""
    return 90.0 * leaf.sign


def _opening(leaf: Leaf) -> tuple:
    """(times, turns) from closed, which is the node's own rotation, to 90 degrees outward, eased."""
    R, turns = _turned(leaf), []
    for t in np.linspace(0, 1, STEPS):
        a = math.radians(open_degrees(leaf) * (t * t * (3 - 2 * t)))
        turns.append(quat_of(R @ np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])))
    return np.linspace(0.0, D("door_open_s"), STEPS), np.array(turns)
