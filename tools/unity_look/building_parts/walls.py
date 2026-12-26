"""One wall of a building: its place, its two faces, and which way things lie along it."""
from __future__ import annotations

import math

import numpy as np
import unity_export as ue
from building_parts.mesh import v3

COMPASS = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0),
           "north-east": (0.7071, 0.7071), "north-west": (-0.7071, 0.7071),
           "south-east": (0.7071, -0.7071), "south-west": (-0.7071, -0.7071)}
OPPOSITE = {"west": "east", "east": "west", "north": "south", "south": "north"}
CRX = r"(north-east|north-west|south-east|south-west|north|south|east|west)"


def side_of(n):
    ang = math.degrees(math.atan2(n[0], n[1])) % 360          # 0 = north, 90 = east
    return ["north", "east", "south", "west"][int(((ang + 45) % 360) // 90)]


class Wall:
    """One outline edge's wall piece between z0 and z1: outer face on a->b, inner face t inside."""

    def __init__(self, w: dict, z0, z1, perim0, block, bid):
        self.w, self.z0, self.z1, self.perim0, self.block, self.bid = w, z0, z1, perim0, block, bid
        self.a, self.b, self.d, self.L = w["a"], w["b"], w["d"], w["L"]
        self.n_out = w["n_out"]
        self.n_in = (-self.n_out[0], -self.n_out[1])
        self.along, self.out = v3((*self.d, 0.0)), v3((*self.n_out, 0.0))
        plan = w["plan"]
        self.inner = None        # the stretch (s0, s1) of the inner face; None: too short for a clean offset
        if len(plan) == 4:
            Ma, Mb = plan[3], plan[2]
            self.inner = (self.place(Ma)[0], self.place(Mb)[0])
        self.holes = []          # windows: dict(s0, s1, z0, z1, ...)
        self.doors = []          # openings through: dict(s0, s1, z0, z1, door)
        self.zones = []          # (s0, s1, z0, z1, material)
        self.side = side_of(self.n_out)

    def P(self, s, z, depth=0.0):
        return v3((self.a[0] + s * self.d[0] + depth * self.n_in[0], self.a[1] + s * self.d[1] + depth * self.n_in[1], z))

    def mid(self):
        return ((self.a[0] + self.b[0]) / 2, (self.a[1] + self.b[1]) / 2)

    def at(self, s):
        return (self.a[0] + self.d[0] * s, self.a[1] + self.d[1] * s)

    def before(self, s, dist):
        """The point `dist` metres out in front of the wall face."""
        x, y = self.at(s)
        return (x + dist * self.n_out[0], y + dist * self.n_out[1])

    def place(self, p) -> tuple:
        """(metres along the wall, metres out from its face) of a point."""
        rel = (p[0] - self.a[0], p[1] - self.a[1])
        return rel[0] * self.d[0] + rel[1] * self.d[1], rel[0] * self.n_out[0] + rel[1] * self.n_out[1]

    def plain(self, margin: float) -> tuple:
        """The stretch where the wall has its full depth, less a margin at each end."""
        if self.inner is None:
            raise ValueError("a wall this short has no inner face")
        return max(0.0, self.inner[0]) + margin, min(self.L, self.inner[1]) - margin

    def turn(self):
        """Wall directions (along, into the building, up) -> campus directions."""
        return np.array([[self.d[0], self.n_in[0], 0], [self.d[1], self.n_in[1], 0], [0, 0, 1]])


def out_toward(p, direction) -> float:
    """How far a point lies in a direction."""
    return p[0] * direction[0] + p[1] * direction[1]


def end_of(wall: Wall, dname: str):
    """Which end of the wall lies toward compass direction dname: 'a' or 'b', or None when the wall runs across it."""
    proj = out_toward(wall.d, COMPASS[dname])
    if abs(proj) < 0.35:
        return None
    return "b" if proj > 0 else "a"


def reflex_end(walls: list, w: Wall, end: str) -> bool:
    """Is the outline corner at this end of the wall an inner (reflex) corner?"""
    same_loop = [q for q in walls if q.w["loop"] == w.w["loop"]]
    if end == "a":
        prev = next((q for q in same_loop if math.dist(q.b, w.a) < 1e-6), None)
        return prev is not None and ue._cross(prev.a, w.a, w.b) < -1e-9
    nxt = next((q for q in same_loop if math.dist(q.a, w.b) < 1e-6), None)
    return nxt is not None and ue._cross(w.a, w.b, nxt.b) < -1e-9
