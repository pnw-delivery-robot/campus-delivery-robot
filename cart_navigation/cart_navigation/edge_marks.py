"""What the planner should do about the edges that slab_edges.py found: which ones to go round, as points it takes for a wall. numpy only, no ROS.

- An edge that the cart cannot take (too high to climb, or so deep that the curb sensors call it a drop) is a wall. With level walk beside it
  the planner passes there. Without, it finds no way, route_feed calls a person, and no wheel ever stood against the edge.
- An edge that the cart can take is a wall only while there is level walk beside it. If Nav2 finds no way for a while, because something else
  is in the way there, such walls go for a few seconds. If that gives it a way, the cart drives over the edge. If not, because a person stands
  there, they come back. A stop for a person or before Start is no reason: Nav2 has a way then.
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
UNSURE = 0.001                                         # m over what the cart takes: slab_edges reads a tall step up to 5 mm too low, seldom too high
ROOM = 0.95                                            # m of level walk beside an edge: the cart with the planner's margins needs 0.84
HIDDEN, SHORT = 0.30, 1.0                              # m
SPARE = 0.08                                           # m that a wall ends earlier at its level end: the planner's outline is 0.15 m wider than the cart
TOO_CLOSE = 0.20                                       # m in front of the bumper: too late for another way
HEAD_ON = math.radians(42)                             # an edge that lies more along the way than across is passed beside, not over
WAITED, LIFTED = 8.0, 6.0                              # s without a way after which the walls that can be driven over go, and for how long they stay away
STEP = 0.05                                            # m between two points of a wall


@dataclass
class EdgeMarks:
    climbs: float                                      # m, the highest step up the cart takes at its usual speed
    drops: float                                       # m, the deepest step down it takes without its curb sensors calling it a drop
    front: float                                       # m from the drive axle to the bumper
    taken: list[Edge] = field(default_factory=list)    # edges it drives over after all
    marked: list[Edge] = field(default_factory=list)
    rooms: dict[int, tuple[bool, bool]] = field(default_factory=dict)    # of the marked ones: is there room on the left, and on the right
    away: list[Edge] = field(default_factory=list)     # edges whose walls are lifted just now
    stood: float = 0.0                                 # s without a way

    def walls(self, edges: list[Edge], pose: tuple[float, float, float], walk: Callable[[np.ndarray], np.ndarray], stuck: bool, dt: float) -> np.ndarray:
        """pose and edges in odom; walk: (n, 2) points in odom -> which of them lie on the walk; stuck: Nav2 has been told to drive and
        finds no way. -> (m, 2) points in odom"""
        lifted = self.stood > WAITED
        if lifted and not stuck:                       # it has a way now, over the edges that were no walls
            self.taken = [*self.taken, *(e for e in self.away if self._in_time(e, pose))][-20:]
        self.stood = self.stood + dt if stuck and self.stood < WAITED + LIFTED else 0.0
        lifted, self.away = self.stood > WAITED, []
        out = []
        self.marked, before = [], self.marked
        for e in edges:
            can = -e.height <= self.drops + UNSURE if e.height < 0 else e.height <= self.climbs + UNSURE
            if can and (-SHALLOW <= e.height <= LOW or any(e is q for q in self.taken)):      # taken, but too high after all: a wall again
                continue
            if not (any(e is q for q in before) or self._in_time(e, pose)):
                continue
            room = self._room(e, walk)
            if can and lifted:
                self.away.append(e)
                continue
            if can and not any(room):                  # none, or not seen yet. A wall that stands already stays: the end is only hidden for a moment
                if not (any(e is q for q in before) and any(self.rooms[id(e)])):      # or a wall only because it was read too high at first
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
    more = HIDDEN if e.left - e.right > SHORT else 0.0
    return _along(e, np.arange(e.right + (SPARE if right else -more), e.left - (SPARE if left else -more) + STEP / 2, STEP))
