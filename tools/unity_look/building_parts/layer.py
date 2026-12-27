"""Build the whole layer: every building in turn, then the structures beside them."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from building_parts.defaults import D
from building_parts.door_meshes import Leaf, mesh_door
from building_parts.door_places import place_doors
from building_parts.mesh import Mesh
from building_parts.site import Building, Site
from building_parts.slabs import mesh_details, mesh_slabs, mesh_structures
from building_parts.wall_meshes import mesh_wall
from building_parts.walls import out_toward
from building_parts.windows import lay_out_windows


@dataclass
class Node:
    name: str
    category: str
    collider: str
    surface: str
    building_id: str
    mesh: Mesh
    leaf: Leaf | None = None        # a door leaf turns about its hinge; everything else is static


class Layer:
    def __init__(self, truth_dir: Path, work: Path, quick: bool = False):
        self.site = Site(truth_dir, work, quick)
        self.nodes: list[Node] = []
        self.buildings: list[Building] = []
        self.doors: list[dict] = []
        self.not_placed: list[dict] = []

    def build(self) -> Layer:
        for plan in self.site.plans:
            self._add_building(Building(self.site, plan))
        for slug, mesh in mesh_structures(self.site).items():
            self._add(Node(f"bldg_structure_{slug}", "structure", "mesh", "structure", "", mesh))
        return self

    def _add(self, node: Node) -> None:
        if node.mesh.ntri():
            self.nodes.append(node)

    def _add_building(self, b: Building) -> None:
        b.doors, missing = place_doors(b)
        self.not_placed += missing
        for d in b.doors:
            _open_walls(b, d)
        for w in b.walls:
            lay_out_windows(b, w)
        for w in b.walls:
            mesh_wall(b, w)
        mesh_slabs(b)
        columns, canopies, paving = mesh_details(b)
        name = f"bldg_b{b.id.split('_')[1]}"
        for part, category, collider, surface, mesh in (
                ("walls", "building_wall", "mesh", "building", b.shell), ("roof", "building_roof", "mesh", "building", b.roof),
                ("floor", "building_floor", "mesh", "building", b.floor), ("trim", "building_trim", "none", "none", b.trim),
                ("columns", "building_column", "mesh", "structure", columns), ("canopy", "building_canopy", "mesh", "structure", canopies),
                ("paving", "building_paving", "none", "none", paving)):
            self._add(Node(f"{name}_{part}", category, collider, surface, b.id, mesh))
        for d in b.doors:
            self._add_door(b, d)
        self.buildings.append(b)

    def _add_door(self, b: Building, d: dict) -> None:
        frame, d["leaves"], canopy = mesh_door(b, d)
        self._add(Node(f"{d['id']}_frame", "door_frame", "mesh", "building", b.id, frame))
        if canopy is not None:
            self._add(Node(f"{d['id']}_canopy", "door_canopy", "mesh", "structure", b.id, canopy))
        for leaf in d["leaves"]:
            self._add(Node(leaf.name, "door_leaf", "box", "door", b.id, leaf.mesh, leaf))
        self.doors.append(d)

    def animations(self) -> list:
        return [{"name": f"{d['id']}_open", "seconds": D("door_open_s"), "nodes": [leaf.name for leaf in d["leaves"]]} for d in self.doors]


def _open_walls(b: Building, d: dict) -> None:
    """Open the door's wall, and the wall pieces above or below on the same plane that it runs into."""
    w0 = d["wall"]
    w0.doors.append(d)
    for w in b.walls:
        if w is w0 or w.z1 <= d["z0"] + 1e-6 or w.z0 >= d["z1"] - 1e-6:
            continue
        if out_toward(w.d, w0.d) < 0.9999 or abs(w0.place(w.a)[1]) > 1e-6:
            continue
        off = w.place(w0.a)[0]
        s0, s1 = d["s0"] + off, d["s1"] + off
        if w.inner is not None and s0 >= max(0.0, w.inner[0]) and s1 <= min(w.L, w.inner[1]):
            w.doors.append({"s0": s0, "s1": s1, "z0": d["z0"], "z1": d["z1"], "canopy": d["canopy"], "part_of": d["id"]})
