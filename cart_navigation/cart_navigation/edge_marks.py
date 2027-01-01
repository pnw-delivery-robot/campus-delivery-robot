"""What the planner should do about the edges that slab_edges.py found: which ones to go round, as points it takes for a wall. numpy only, no ROS.

- An edge with level walk beside it is a wall, so the planner passes there.
- An edge without is nothing, however high it is: the cart meets it as it does without this program. Until 31 December such an edge was a wall when it was
  too high for the cart, and the cart stood before it for good. On the trip exam's 40 trips that lost more than it saved: it also stood before edges that
  the cart gets over, and a trip that ends before an edge is as lost as one that ends on it.
- If Nav2 finds no way for a while, because something else is in the way on the level side, or because there was no edge or no room after all, the walls go
  for a few seconds, those of high edges a little later. A short order in between doesn't start the wait anew. If that gives it a way, the cart drives over the edge. If not, because a person stands there, they come
  back. A stop for a person or before Start is no reason: Nav2 has a way then.
- A low one is nothing.

These walls are only for finding the way. They take nothing away from what stops the cart, and stop nothing themselves.
"""
from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np

from cart_navigation.slab_edges import Edge

LOW, SHALLOW = 0.016, 0.020                            # m: a step up, and down, that is not worth going round. CAD's 183 drives over a half step up of 10 to 18 mm all got over
HIGH = 0.030                                           # m: over it the cart often stays stuck at its usual speed too (12 of 46 from 30 to 35 mm, none of 179 from 10 to 30)
ROOM = 0.95                                            # m of level walk beside an edge: the cart with the planner's margins needs 0.84
HIDDEN, SHORT = 0.30, 1.0                              # m
GREW = 0.25                                            # m that an edge reaches farther than when there was room beside it: then that room is gone
SPARE = 0.08                                           # m that a wall ends earlier at its level end: the planner's outline is 0.15 m wider than the cart
TOO_CLOSE = 0.80                                       # m in front of the bumper: too late for another way, and too short a run-up after waiting for one
HEAD_ON = math.radians(42)                             # an edge that lies more along the way than across is passed beside, not over
WAITED, LONGER, LIFTED = 8.0, 10.0, 6.0                # s without a way after which the walls go, those of high edges, and for how long. route_feed gives up after 12 s near the end
STEP = 0.05                                            # m between two points of a wall


@dataclass
class EdgeMarks:
    front: float                                       # m from the drive axle to the bumper
    taken: list[Edge] = field(default_factory=list)    # edges it drives over after all
    marked: list[Edge] = field(default_factory=list)
    rooms: dict[int, tuple] = field(default_factory=dict)      # of the marked ones: is there room on the left and on the right, and its two ends then, in odom
    away: list[Edge] = field(default_factory=list)     # edges whose walls are lifted just now
    stood: float = 0.0                                 # s without a way since there are walls

    def walls(self, edges: list[Edge], pose: tuple[float, float, float], walk: Callable[[np.ndarray], np.ndarray], stuck: bool, dt: float) -> np.ndarray:
        """pose and edges in odom; walk: (n, 2) points in odom -> which of them lie on the walk; stuck: Nav2 has been told to drive and
        finds no way. -> (m, 2) points in odom"""
        if self.away and not stuck:                    # it has a way now, over the edges that were no walls
            self.taken = [*self.taken, *self.away][-20:]
        self.stood = self.stood + dt * stuck if (self.marked or self.away) and self.stood < LONGER + LIFTED else 0.0
        matter = [e for e in edges if self._matters(e, pose)]
        rooms = {id(e): self._room(e, walk) for e in matter}
        beside = [e for e in matter if any(rooms[id(e)][0])]
        self.away = [e for e in beside if self._lifted(e)]
        self.marked = [e for e in beside if not _among(e, self.away)]
        self.rooms = {id(e): rooms[id(e)] for e in beside}
        return np.vstack([_wall(e, *rooms[id(e)][0]) for e in self.marked]) if self.marked else np.empty((0, 2))

    def _matters(self, e: Edge, pose) -> bool:
        return not -SHALLOW <= e.height <= LOW and not _among(e, self.taken) and (_among(e, self.marked) or self._in_time(e, pose))

    def _lifted(self, e: Edge) -> bool:
        return self.stood > (WAITED if abs(e.height) <= HIGH else LONGER)

    def _room(self, e: Edge, walk) -> tuple:
        """Where there is room beside it. Its end may be hidden for a moment: then what was seen before counts, unless it reaches farther now. From far off an
        edge looks shorter than it is"""
        room, last, ends = _level_beside(e, walk), self.rooms.get(id(e)), _along(e, np.array([e.right, e.left]))
        if not any(room) and last:
            right, left = (last[1] - ends) @ (-math.sin(e.normal), math.cos(e.normal))
            if right < GREW and left > -GREW:
                return last
        return room, ends

    def _in_time(self, e: Edge, pose) -> bool:
        turned = abs((e.normal - pose[2] + math.pi) % (2 * math.pi) - math.pi)
        c, s = math.cos(e.normal), math.sin(e.normal)
        ahead = (e.x - pose[0]) * c + (e.y - pose[1]) * s
        return turned < HEAD_ON and ahead > self.front + TOO_CLOSE


def _level_beside(e: Edge, walk) -> tuple[bool, bool]:
    """Is there level walk to pass on beside the edge's left end, and beside its right end? Only where the lidar saw it"""
    beyond = np.arange(STEP, ROOM + .01, STEP)
    return tuple(level and bool(walk(_along(e, end + way * beyond)).all()) for end, way, level in ((e.left, 1, e.level_left), (e.right, -1, e.level_right)))


def _among(e: Edge, some: list[Edge]) -> bool:
    return any(e is q for q in some)


def _along(e: Edge, v: np.ndarray) -> np.ndarray:
    return np.c_[e.x - v * math.sin(e.normal), e.y + v * math.cos(e.normal)]


def _wall(e: Edge, left: bool, right: bool) -> np.ndarray:
    """A little longer where no level walk was seen beside it: an end looks nearer than it is. Not much longer, because it can also be a low thing
    that stands on the walk, with room beside it that something hides"""
    more = HIDDEN if e.left - e.right > SHORT else 0.0
    return _along(e, np.arange(e.right + (SPARE if right else -more), e.left - (SPARE if left else -more) + STEP / 2, STEP))
