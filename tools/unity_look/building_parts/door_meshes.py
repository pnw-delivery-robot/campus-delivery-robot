"""The triangles of a door: the frame, each leaf (its own node, with its origin at the hinge) and the canopy over it."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from building_parts.defaults import D
from building_parts.gltf import rot_about
from building_parts.mesh import Mesh, box_mesh, v3
from building_parts.site import WALL_T, Building
from building_parts.walls import Wall

FACE = 0.01                   # m, how far a leaf stands behind the wall face
CLEAR = 0.003                 # m between a leaf and its frame
GLASS_DEPTH = 0.05            # m behind the wall face, for panes beside and over a door


@dataclass
class Leaf:
    name: str
    hinge: np.ndarray
    rect: tuple               # (s0, s1, z0, z1) on the wall
    side: str                 # where the hinge is: "s0", "s1" or "head"
    axis: np.ndarray
    sign: int                 # the way to turn about the axis to open outward
    out: np.ndarray           # away from the building
    mesh: Mesh = field(default_factory=Mesh)


@dataclass
class Pen:
    """Draws boxes and panes on one wall into one mesh."""
    b: Building
    w: Wall
    mesh: Mesh

    def box(self, s0, s1, z0, z1, mat: str, depth0=0.0, depth1=0.10) -> None:
        c = self.w.P((s0 + s1) / 2, (z0 + z1) / 2, (depth0 + depth1) / 2)
        box_mesh(self.mesh, self.b.site.mat(mat), c, ((s1 - s0) / 2, (depth1 - depth0) / 2, (z1 - z0) / 2), R=self.w.turn())

    def glass(self, s0, s1, z0, z1, depth=GLASS_DEPTH) -> None:
        """A pane seen from both sides."""
        gm, P, uv = self.b.site.mat("glass_dark"), self.w.P, [(0.01, 0.49), (0.49, 0.49), (0.49, 0.01), (0.01, 0.01)]
        back = depth + 0.001
        self.mesh.quad(gm, P(s0, z0, depth), P(s1, z0, depth), P(s1, z1, depth), P(s0, z1, depth), self.w.out, uv)
        self.mesh.quad(gm, P(s1, z0, back), P(s0, z0, back), P(s0, z1, back), P(s1, z1, back), -self.w.out, uv)

    def glass_over_panel(self, s0, s1, z0, z1, mat: str) -> None:
        self.glass(s0, s1, z0 + 0.3, z1)
        self.box(s0, s1, z0, z0 + 0.3, mat)


def mesh_door(b: Building, d: dict) -> tuple[Mesh, list, Mesh | None]:
    """(frame, leaves, canopy or None) of a placed door. Notes the canopy's size on the door."""
    frame = Pen(b, d["wall"], Mesh())
    s0, s1, top = _mesh_frame(frame, d)
    leaves = _leaves(d, s0, s1, top)
    for leaf in leaves:
        _mesh_leaf(Pen(b, d["wall"], leaf.mesh), d, leaf)
    return frame.mesh, leaves, _canopy(b, d) if d.get("canopy") else None


def _frame_material(d: dict) -> str:
    if d["frame"] != "white":
        return "frame_" + d["frame"]
    return "frame_grey" if d["units"]["style"] in ("solid", "vision") else "frame_dark"


def _mesh_frame(pen: Pen, d: dict) -> tuple:
    """The frame with its side lights and transom. Returns the opening left for the leaves: (s0, s1, top)."""
    u, fw, mat = d["units"], D("frame_w_m"), _frame_material(d)
    s0, s1, z0, z1 = d["s0"], d["s1"], d["z0"], d["z1"]
    pen.box(s0, s0 + fw, z0, z1, mat)
    pen.box(s1 - fw, s1, z0, z1, mat)
    pen.box(s0, s1, z1 - fw, z1, mat)
    in0, in1, top = s0 + fw, s1 - fw, z1 - fw
    left, right = in0, in1
    if u["style"] != "overhead":
        if u["transom"] or d["from"] == "position":
            top = min(z0 + D("door_h_m"), top)
        if u["sidelights"] >= 1:
            left = in0 + D("door_sidelight_m")
            pen.box(left - fw, left, z0, z1 - fw, mat)
            pen.glass_over_panel(in0, left - fw, z0, top, mat)
        if u["sidelights"] >= 2:
            right = in1 - D("door_sidelight_m")
            pen.box(right, right + fw, z0, z1 - fw, mat)
            pen.glass_over_panel(right + fw, in1, z0, top, mat)
        if u["leaves"] == 1 and right - left > 1.15:            # one leaf in a wide opening: a fixed panel beside it
            right = _fixed_panel(pen, u, left + 0.95, right, z0, top, mat)
        if top < z1 - fw - 0.05:
            pen.box(in0, in1, top, top + fw, mat)
            pen.glass(in0, in1, top + fw, z1 - fw)
    pen.box(s0, s1, z0 - 0.002, z0 + 0.012, "frame_grey", 0.0, WALL_T)            # the threshold
    return left, right, top


def _fixed_panel(pen: Pen, u: dict, post: float, s1: float, z0: float, top: float, mat: str) -> float:
    fw = D("frame_w_m")
    pen.box(post, post + fw, z0, top, mat)
    if u["style"] == "glass":
        pen.glass_over_panel(post + fw, s1, z0, top, mat)
    else:
        pen.box(post + fw, s1, z0, top, u["paint"], 0.04, 0.09)
    return post


def _leaves(d: dict, s0: float, s1: float, top: float) -> list:
    z0, hi = d["z0"], top - CLEAR
    if d["units"]["style"] == "overhead":
        return [_leaf(d, "leaf", (s0 + CLEAR, s1 - CLEAR, z0 + 0.01, hi), "head", ((s0 + s1) / 2, hi))]
    left, right = (s0 + CLEAR, z0), (s1 - CLEAR, z0)
    if d["units"]["leaves"] == 2:
        mid = (s0 + s1) / 2
        return [_leaf(d, "leaf_l", (s0 + CLEAR, mid - CLEAR, z0 + 0.01, hi), "s0", left),
                _leaf(d, "leaf_r", (mid + CLEAR, s1 - CLEAR, z0 + 0.01, hi), "s1", right)]
    return [_leaf(d, "leaf", (s0 + CLEAR, s1 - CLEAR, z0 + 0.01, hi), "s0", left)]


def _leaf(d: dict, name: str, rect: tuple, side: str, hinge_at: tuple) -> Leaf:
    w, (s0, s1, z0, z1) = d["wall"], rect
    hinge = w.P(*hinge_at, FACE)
    if side == "head":
        axis, free = w.along, w.P((s0 + s1) / 2, z0, FACE)
    else:
        axis, free = v3((0, 0, 1)), w.P(s1 if side == "s0" else s0, (z0 + z1) / 2, FACE)

    def swings_out(sign: int) -> bool:
        q = rot_about(axis, math.radians(90 * sign)) @ (free - hinge) + hinge
        return (q[0] - hinge[0]) * w.n_out[0] + (q[1] - hinge[1]) * w.n_out[1] > 0.1
    return Leaf(f"{d['id']}_{name}", hinge, rect, side, axis, -1 if swings_out(-1) else 1, w.out)


def _mesh_leaf(pen: Pen, d: dict, leaf: Leaf) -> None:
    u, (s0, s1, z0, z1), front, back = d["units"], leaf.rect, FACE, FACE + D("leaf_t_m")
    if u["style"] == "overhead":
        pen.box(s0, s1, z0, z1, "metal_ribbed_pale", front, back)
        return
    if u["style"] == "glass":
        stile, rail, grip, handle = 0.09, 0.22, 0.2, (z0 + 0.9, z0 + 1.2, -0.06)
        mat = "frame_" + ("dark" if d["frame"] == "white" else d["frame"])
        for bar in ((s0, s0 + stile, z0, z1), (s1 - stile, s1, z0, z1), (s0, s1, z0, z0 + rail), (s0, s1, z1 - stile, z1)):
            pen.box(*bar, mat, front, back)
        pen.glass(s0 + stile, s1 - stile, z0 + rail, z1 - stile, FACE + D("leaf_t_m") / 2)
    else:
        grip, handle = 0.12, (z0 + 0.95, z0 + 1.1, -0.05)
        pen.box(s0, s1, z0, z1, u["paint"], front, back)
        if u["style"] == "vision":
            mid = (s0 + s1) / 2
            pen.glass(mid - 0.07, mid + 0.07, z0 + 1.0, z1 - 0.25, 0.008)
    c = s1 - grip if leaf.side == "s0" else s0 + grip
    pen.box(c - 0.02, c + 0.02, handle[0], handle[1], "handle", handle[2], FACE)


def _canopy(b: Building, d: dict) -> Mesh | None:
    """A slab over the door, on two supports for a porch. Never into another building (or back into this one across a
    court): it is shortened until it is clear, and left out when nothing useful is left."""
    w, s0, s1, z0 = d["wall"], d["s0"] - 0.5, d["s1"] + 0.5, d["z0"]
    under = max(d["z1"] + 0.45, z0 + 2.9)

    def hits(depth: float) -> bool:
        pts = [w.P(s, under, -out) for s in np.linspace(s0, s1, 5) for out in (depth * 0.5, depth + 0.1)]
        return any(b.buried(q[0], q[1], under) or any(reg.contains(q[0], q[1]) for reg in b.regions) for q in pts)
    depth = D("porch_depth_m") if d["canopy"] == "porch" else D("canopy_depth_m")
    while depth >= 0.6 and hits(depth):
        depth -= 0.2
    if depth < 0.6:
        d["canopy"] = None
        return None
    pen = Pen(b, w, Mesh())
    pen.box(s0, s1, under, under + D("canopy_t_m"), "concrete_light", -depth, 0.0)
    if d["canopy"] == "porch" or "two supports" in d["source"]:
        for c in (d["s0"] - 0.35, d["s1"] + 0.35):
            pen.box(c - 0.12, c + 0.12, z0, under, "concrete_light", -depth + 0.1, -depth + 0.34)
    return pen.mesh
