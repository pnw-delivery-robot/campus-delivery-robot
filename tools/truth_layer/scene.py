"""What has been collected for the file so far: named nodes with their triangles, and notes on what was changed."""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import numpy as np

from truth_layer.gltf import Glb, to_gltf
from truth_layer.sdf import MATTE_ROUGHNESS, Shape, shape_soup
from truth_layer.soup import Soup, fix_winding

GROUPS = ("Anchors", "Ground", "Curbs", "Trees", "Buildings", "Structures", "Furniture", "Collision")
ANCHORS = (("anchor_origin", 0.0, 0.0, 0.0), ("anchor_east_100", 100.0, 0.0, 0.0),
           ("anchor_north_100", 0.0, 100.0, 0.0), ("anchor_up_10", 0.0, 0.0, 10.0))
UNSEEN = (0.5, 0.5, 0.5, 0.0)       # the colour of what is there only to collide with


class Node:
    def __init__(self, group, name, category, render, collider, surface):
        self.group, self.name, self.category, self.render, self.collider, self.surface = group, name, category, render, collider, surface
        self.prims = {}                     # (rgba, albedo, roughness, invisible) -> [Soup]

    def add(self, soup, rgba, albedo=None, roughness=MATTE_ROUGHNESS, invisible=False):
        if len(soup):
            self.prims.setdefault((tuple(rgba), str(albedo) if albedo else None, roughness, invisible), []).append(soup)

    def add_unseen(self, soup: Soup) -> None:
        self.add(soup, UNSEEN, invisible=True)


class Levels:
    """The generator's Ground.height: one value per 0.5 m cell."""

    def __init__(self, path: Path, curb_h: float):
        self.curb_h = curb_h
        lv = np.load(path)
        self.z, self.x0, self.y1, self.res = lv["z_mm"].astype(np.float64) / 1000.0, float(lv["x0"]), float(lv["y1"]), float(lv["res"])

    def height(self, x, y) -> float:
        c, r = int((x - self.x0) / self.res), int((self.y1 - y) / self.res)
        return float(self.z[r, c]) if 0 <= r < self.z.shape[0] and 0 <= c < self.z.shape[1] else 0.0

    def inside(self, ring, contains: Callable) -> list:
        """The heights of the cells whose centre is inside, within the box around `ring`."""
        xs, ys, res = [p[0] for p in ring], [p[1] for p in ring], self.res
        rows = range(int((self.y1 - max(ys)) / res), int((self.y1 - min(ys)) / res) + 1)
        cols = range(int((min(xs) - self.x0) / res), int((max(xs) - self.x0) / res) + 1)
        centres = ((self.x0 + (c + 0.5) * res, self.y1 - (r + 0.5) * res) for r in rows for c in cols)
        return [self.height(x, y) for x, y in centres if contains(x, y)]


class Scene:
    def __init__(self):
        self.nodes: dict[str, Node] = {}
        self.notes = {"winding_flipped": {}, "degenerate_dropped": {}, "skipped": []}
        self._obj_cache = {}

    def node(self, group, name, category, render=True, collider="none", surface="none") -> Node:
        if name not in self.nodes:
            self.nodes[name] = Node(group, name, category, render, collider, surface)
        return self.nodes[name]

    def unseen(self, name: str, surface: str, category: str = "collision") -> Node:
        """A node that is only there to collide with."""
        return self.node("Collision", name, category, False, "mesh", surface)

    def soup_of(self, s: Shape, before: Callable[[Soup], Soup] | None = None) -> Soup:
        raw = shape_soup(s, self._obj_cache)
        sp, flipped, dropped = fix_winding(before(raw) if before else raw)
        if flipped:
            self.notes["winding_flipped"][f"{s.model}/{s.name}"] = flipped
        if dropped:
            self.notes["degenerate_dropped"][f"{s.model}/{s.name}"] = dropped
        return sp

    def skip(self, why: str) -> None:
        self.notes["skipped"].append(why)

    def write_glb(self, path: Path, copyright_: str) -> tuple[Glb, int, list, dict]:
        """(the file's writer, its size in bytes, what each node is, counts per group)."""
        glb = Glb("tools/unity_export.py (pnw-delivery-robot)", copyright_)
        children = {g: [] for g in GROUPS}
        for name, e, n, u in ANCHORS:
            children["Anchors"].append(glb.node(name, translation=to_gltf((e, n, u)), extras={"e": e, "n": n, "u": u}))
        listed, stats = [], {g: {"nodes": 0, "triangles": 0, "vertices": 0} for g in GROUPS}
        stats["Anchors"]["nodes"] = len(ANCHORS)
        for nd in sorted(self.nodes.values(), key=lambda q: (GROUPS.index(q.group), q.name)):
            prims = [(Soup.join(soups), glb.material((*rgba[:3], 0.0 if invisible else rgba[3]), albedo, roughness, invisible))
                     for (rgba, albedo, roughness, invisible), soups in nd.prims.items()]
            if not any(len(p[0]) for p in prims):
                continue
            mi, ntri, nvert = glb.mesh(nd.name, prims)
            children[nd.group].append(glb.node(nd.name, mesh=mi, extras={"category": nd.category}))
            listed.append({"name": nd.name, "group": nd.group, "category": nd.category, "render": nd.render,
                           "collider": nd.collider, "surface": nd.surface, "triangles": ntri})
            for k, v in (("nodes", 1), ("triangles", ntri), ("vertices", nvert)):
                stats[nd.group][k] += v
        root = glb.node("PnwHammondCampus", children=[glb.node(g, children=children[g]) for g in GROUPS])
        path.parent.mkdir(parents=True, exist_ok=True)
        return glb, glb.write(path, root), listed, stats


def solid_and_visual(shapes: list[Shape]) -> tuple[list, list, list]:
    """A model's visuals that a collision repeats exactly, its other visuals, and the collisions no visual shows."""
    col = {s.sig: s for s in shapes if s.role == "collision"}
    vis = [s for s in shapes if s.role == "visual"]
    seen = {s.sig for s in vis}
    return [s for s in vis if s.sig in col], [s for s in vis if s.sig not in col], [c for k, c in col.items() if k not in seen]
