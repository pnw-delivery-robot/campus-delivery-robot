"""What the planner should do about the edges that slab_edges.py found: which ones to go round, as points it takes for a wall. numpy only, no ROS.

- An edge that the cart cannot take (too high to climb, or so deep that the curb sensors call it a drop) is a wall. With level walk beside it
  the planner passes there. Without, it finds no way, route_feed calls a person, and no wheel ever stood against the edge.
- An edge that the cart can take is a wall only while there is level walk beside it. If the cart stands before one for a while, because
  something else is in the way there, the wall goes and it drives over the edge.
- An edge that it can take but would meet at a slant, as in a bend of the walk, gets a gate: two short walls square to the edge, so that the
  way between them leads over it straight. A caster climbs less the more slanted it meets a step.
- A low one is nothing.

These walls are only for finding the way. They take nothing away from what stops the cart, and stop nothing themselves.
"""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from cart_navigation.slab_edges import Edge

LOW, SHALLOW = 0.013, 0.020                            # m: a step up, and down, that is not worth going round
UNSURE = 0.003                                         # m: how far off a height told by slab_edges can be; edges near the limit are tried
ROOM = 0.95                                            # m of level walk beside an edge: the cart with the planner's margins needs 0.84
HIDDEN = 0.30                                          # m
TOO_CLOSE = 0.20                                       # m in front of the bumper: too late for another way
HEAD_ON = math.radians(42)                             # an edge that lies more along the way than across is passed beside, not over
WAITED = 6.0                                           # s of standing after which an edge that can be taken is taken
SLANTED = math.radians(20)                             # met straighter than this, a slant costs a caster nothing (15 degrees in the lip tests)
TOO_SLANTED = math.radians(65)
WHOLE = 1.5                                            # m: a shorter piece is the side of a slab, or not seen well enough
RADIUS = 0.80                                          # m, the planner's own turning radius
HALF_GATE = 0.55                                       # m from the gate's middle to each of its walls: 0.42 for the cart, the rest for a slant of 15 degrees
GATE_FROM, GATE_TO = -0.35, 0.60                       # m before and behind the edge: the casters go over it when the front is already 0.5 m past
STRAIGHT = 0.30                                        # m of straight way before the edge
GATE_WAITED = 2.0                                      # s of standing after which a gate goes
STEP = 0.05                                            # m between two points of a wall


@dataclass
class EdgeMarks:
    climbs: float                                      # m, the highest step up the cart takes at its usual speed
    drops: float                                       # m, the deepest step down it takes without its curb sensors calling it a drop
    front: float                                       # m from the drive axle to the bumper
    taken: list[Edge] = field(default_factory=list)    # edges it drives over after all
    marked: list[Edge] = field(default_factory=list)
    gates: list[tuple[Edge, float]] = field(default_factory=list)       # m along the edge from its own middle to the gate's
    rooms: dict[int, tuple[bool, bool]] = field(default_factory=dict)    # of the marked ones: is there room on the left, and on the right
    stood: float = 0.0                                 # s

    def walls(self, edges: list[Edge], pose: tuple[float, float, float], walk: Callable[[np.ndarray], np.ndarray], moving: bool, dt: float) -> np.ndarray:
        """pose and edges in odom; walk: (n, 2) points in odom -> which of them lie on the walk. -> (m, 2) points in odom"""
        self.stood = 0.0 if moving else self.stood + dt
        out = []
        self.marked, before = [], self.marked
        for e in edges:
            if any(e is q for q in self.taken):
                continue
            can = -e.height <= self.drops + UNSURE if e.height < 0 else e.height <= self.climbs + UNSURE
            if can and (-SHALLOW <= e.height <= LOW):
                continue
            if not (any(e is q for q in before) or self._in_time(e, pose)):
                out += self._gate(e, pose, walk) if can else []
                continue
            room = self._room(e, walk)
            if can and self.stood > WAITED:
                self.taken = [*self.taken, e][-20:]
                continue
            if can and not any(room):                  # none, or not seen yet. A wall that stands already stays: the end is only hidden for a moment
                if not any(e is q for q in before):
                    out += self._gate(e, pose, walk)
                    continue
                room = self.rooms[id(e)]
            self.marked.append(e)
            self.rooms[id(e)] = room
            out.append(_wall(e, *room))
        self.rooms = {id(e): self.rooms[id(e)] for e in self.marked}
        return np.vstack(out) if out else np.empty((0, 2))

    def _in_time(self, e: Edge, pose) -> bool:
        turned = abs((e.normal - pose[2] + math.pi) % (2 * math.pi) - math.pi)
        c, s = math.cos(e.normal), math.sin(e.normal)
        ahead = (e.x - pose[0]) * c + (e.y - pose[1]) * s
        return turned < HEAD_ON and ahead > self.front + TOO_CLOSE

    def _gate(self, e: Edge, pose, walk) -> list[np.ndarray]:
        """The walls of a gate where the cart, going on as it looks now and then turning, comes to the edge straight"""
        where = next((v for q, v in self.gates if q is e), None)
        if where is None:
            c, s = math.cos(e.normal), math.sin(e.normal)
            before, side = (e.x - pose[0]) * c + (e.y - pose[1]) * s, -(pose[0] - e.x) * s + (pose[1] - e.y) * c
            turned = (pose[2] - e.normal + math.pi) % (2 * math.pi) - math.pi
            first = (before + GATE_FROM - STRAIGHT - RADIUS * math.sin(abs(turned))) / math.cos(turned)
            if e.height < 0 or e.left - e.right < WHOLE or not SLANTED < abs(turned) < TOO_SLANTED or first < 0:
                return []
            where = side + first * math.sin(turned) + math.copysign(RADIUS * (1 - math.cos(turned)), turned)
            lane = where + np.arange(-HALF_GATE, HALF_GATE + .01, STEP)
            if not walk(_along(e, lane)).all():
                return []
            self.gates = [*self.gates, (e, where)][-20:]
        if self.stood > GATE_WAITED:
            self.taken = [*self.taken, e][-20:]
            return []
        ahead = np.arange(GATE_FROM, GATE_TO + .01, STEP)
        out = []
        for way in (-1, 1):
            x, y = _along(e, np.array([where + way * HALF_GATE]))[0]
            out.append(np.c_[x + ahead * math.cos(e.normal), y + ahead * math.sin(e.normal)])
        return out

    @staticmethod
    def _room(e: Edge, walk) -> tuple[bool, bool]:
        """Is there level walk to pass on beside the edge's left end, and beside its right end? Only where the lidar saw it: from far off an edge
        looks shorter than it is"""
        beyond = np.arange(STEP, ROOM + .01, STEP)
        return tuple(level and bool(walk(_along(e, end + way * beyond)).all()) for end, way, level in ((e.left, 1, e.level_left), (e.right, -1, e.level_right)))


def _along(e: Edge, v: np.ndarray) -> np.ndarray:
    return np.c_[e.x - v * math.sin(e.normal), e.y + v * math.cos(e.normal)]


def _wall(e: Edge, left: bool, right: bool) -> np.ndarray:
    """A little longer where no level walk was seen beside it: an end looks nearer than it is. Not much longer, because it can also be a low thing
    that stands on the walk, with room beside it that something hides"""
    return _along(e, np.arange(e.right - (0 if right else HIDDEN), e.left + (0 if left else HIDDEN) + STEP / 2, STEP))
