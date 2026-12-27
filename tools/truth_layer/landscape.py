"""Everything that is not a building: the ground and its pictures, kerbs, trees, furniture and free-standing structures."""
from __future__ import annotations

import re

import numpy as np

from truth_layer.scene import Scene, solid_and_visual
from truth_layer.sdf import Shape
from truth_layer.soup import Soup, subdivide_long

# The ground model's visuals that have a node of their own: {name in the SDF: (group, node, category)}
GROUND_NODES = {
    "aerial": ("Ground", "ground_aerial", "ground"),
    "route_strip": ("Ground", "ground_route_strip", "route"),
    "warning_strips": ("Ground", "ground_warning_strips", "ground"),
    "curb_faces": ("Curbs", "curb_faces", "curb"),
    "trunks": ("Trees", "tree_trunks", "trunk"),
}


def add_ground_pictures(scene: Scene, shapes: list[Shape], crowns: str) -> list:
    """The ground model's visuals. Returns the building fronts, [(node, shape)], which wait for the buildings."""
    fronts = []
    for s in shapes:
        if s.role != "visual":
            continue
        if s.name.startswith("facade_"):
            fronts.append((scene.node("Buildings", s.name, "building_detail"), s))
            continue
        if s.name == "roofs":
            scene.skip("roofs: the generator's thin dark roof covers; the roof slabs take their colour")
            continue
        if s.name.startswith("crowns"):
            if crowns == "none":
                scene.skip(f"{s.name}: left out (--crowns none)")
                continue
            place = ("Trees", "tree_" + s.name, "crown")
        else:
            place = GROUND_NODES.get(s.name, ("Ground", "ground_" + s.name, "ground"))
        scene.node(*place).add(scene.soup_of(s), s.rgba, s.albedo, s.roughness)
    return fronts


def add_ground_levels(scene: Scene, by_model: dict, curb_h: float) -> dict:
    """The road plane, the surfaces and the collision meshes. Returns the meshes that are walked on, {node name: Soup}:
    they are cut along the building outlines after the buildings (cut_ground_under_buildings)."""
    walked_on = {}
    for s in by_model.get("ground", []):
        if s.role == "visual":
            scene.node("Ground", "ground_plane", "ground").add(scene.soup_of(s), s.rgba)
        else:
            scene.unseen("collision_road_plane", "road")
            walked_on["collision_road_plane"] = scene.soup_of(s, subdivide_long)
    for s in by_model.get("surfaces", []):
        if s.role == "visual":
            scene.node("Ground", "surface_" + s.name, "ground").add(scene.soup_of(s), s.rgba, s.albedo, s.roughness)
    for s in by_model.get("ground_levels", []):
        if s.role != "collision":
            continue
        sp = scene.soup_of(s)
        if s.name == "raised":
            scene.unseen("collision_raised_ground", "walk")
            walked_on["collision_raised_ground"], curbs, trunks = split_raised_ground(sp, curb_h)
            scene.unseen("collision_curb_faces", "curb").add_unseen(curbs)
            scene.unseen("collision_tree_trunks", "tree").add_unseen(trunks)
        elif s.name == "turf":
            scene.unseen("collision_turf", "lawn", category="turf")
            walked_on["collision_turf"] = sp
        else:
            scene.unseen("collision_" + s.name, "none").add_unseen(sp)
    return walked_on


def split_raised_ground(sp: Soup, curb_h: float) -> tuple[Soup, Soup, Soup]:
    """One mesh in the SDF; here by what a face is: tops and ramps (walked on), curb faces, tree trunks."""
    g = np.cross(sp.P[:, 1] - sp.P[:, 0], sp.P[:, 2] - sp.P[:, 0])
    up = g[:, 2] > 0.5 * np.linalg.norm(g, axis=1)
    trunk = ~up & (sp.P[:, :, 2].max(axis=1) > curb_h + 1e-3)
    top, curb, tree = (Soup(sp.P[m], sp.N[m]) for m in (up, ~up & ~trunk, trunk))
    return top, curb, tree


def add_things(scene: Scene, model: str, shapes: list[Shape], group: str, category: str, name_of: str) -> None:
    """Furniture or structures: one node per thing. `name_of`: the thing's name inside a shape's name, as a pattern."""
    solid, visual_only, col_only = solid_and_visual(shapes)
    for group_of, collider, suffix in ((solid, "mesh", ""), (visual_only, "none", "_visual")):
        for s in group_of:
            m = re.fullmatch(name_of, s.name)
            nd = scene.node(group, f"{category}_{m.group(1) if m else s.name}{suffix}", category, True, collider, category)
            nd.add(scene.soup_of(s), s.rgba, s.albedo, s.roughness)
    for s in col_only:
        scene.unseen(f"collision_{model}_{s.name}", category).add_unseen(scene.soup_of(s))
