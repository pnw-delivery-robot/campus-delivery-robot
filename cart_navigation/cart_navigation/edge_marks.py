"""What the planner should do about the edges that slab_edges.py found: which ones to go round, as points it takes for a wall. numpy only, no ROS.

- An edge that the cart cannot take is a wall. With level walk beside it the planner passes there. Without, it finds no way, route_feed calls a
  person, and no wheel ever stood against the edge.
- Steps up and steps down have limits of their own. Up, the casters and the small front wheels jam at 2 to 3 cm. Down, the whole cart rolls off
  twice that, also when it has to stop with its wheels on both sides of the edge. A step down that ends on the walk keeps a lower limit: there
  one side of the cart can stand low and the other high, and its wheels hang at the low part's border.
- A step down into a sunken slab or a gutter, where the ground comes up again by more than the cart climbs, is one it cannot take (sunken.py):
  it would roll in and not get out.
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
RISES = 0.9                                            # of what the cart climbs: sunken.py reads a rise 3 to 5 mm too low
HALF_DROPS = 0.024                                     # m, the deepest step down that ends on the walk that it takes with no room beside it
ENDS_ON_WALK = 0.50                                    # m of level walk beyond its end: then it ends there, and not at the walk's border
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
    drops: float                                       # m, the deepest step down over the whole walk that it takes
    front: float                                       # m from the drive axle to the bumper
    taken: list[Edge] = field(default_factory=list)    # edges it drives over after all
    marked: list[Edge] = field(default_factory=list)
    rooms: dict[int, tuple[bool, bool]] = field(default_factory=dict)    # of the marked ones: is there room on the left, and on the right
    away: list[Edge] = field(default_factory=list)     # edges whose walls are lifted just now
    halves: list[Edge] = field(default_factory=list)   # steps down that end on the walk
    stood: float = 0.0                                 # s without a way

    def walls(self, edges: list[Edge], pose: tuple[float, float, float], walk: Callable[[np.ndarray], np.ndarray], stuck: bool, dt: float) -> np.ndarray:
        """pose and edges in odom; walk: (n, 2) points in odom -> which of them lie on the walk; stuck: Nav2 has been told to drive and
        finds no way. -> (m, 2) points in odom"""
        self.halves = [e for e in edges if e.height < 0 and any(self._room(e, walk, ENDS_ON_WALK))]
        lifted = self.stood > WAITED
        if lifted and not stuck:                       # it has a way now, over the edges that were no walls
            self.taken = [*self.taken, *(e for e in self.away if self._in_time(e, pose))][-20:]
        self.stood = self.stood + dt if stuck and self.stood < WAITED + LIFTED else 0.0
        lifted, self.away = self.stood > WAITED, []
        matter = [e for e in edges if self._matters(e, pose)]
        if lifted:
            self.away = [e for e in matter if self._can(e)]
        return self._mark([e for e in matter if not _among(e, self.away)], walk)

    def _mark(self, edges: list[Edge], walk) -> np.ndarray:
        """Those of them that are walls: all that the cart cannot take, and the others that have room beside them"""
        rooms = {id(e): self._room_or_last(e, walk) for e in edges}
        self.marked = [e for e in edges if any(rooms[id(e)]) or not self._can(e)]
        self.rooms = {id(e): rooms[id(e)] for e in self.marked}
        return np.vstack([_wall(e, *self.rooms[id(e)]) for e in self.marked]) if self.marked else np.empty((0, 2))

    def _matters(self, e: Edge, pose) -> bool:
        if self._can(e) and (-SHALLOW <= e.height <= LOW or _among(e, self.taken)):           # taken, but too high after all: a wall again
            return False
        return _among(e, self.marked) or self._in_time(e, pose)

    def _can(self, e: Edge) -> bool:
        """Can the cart drive over it?"""
        if e.height > 0:
            return e.height <= self.climbs + UNSURE
        if -e.height > self.climbs and e.rose > 1 and e.rises > RISES * self.climbs:
            return False
        return -e.height <= (min(HALF_DROPS, self.drops) if _among(e, self.halves) else self.drops) + UNSURE

    def _room_or_last(self, e: Edge, walk) -> tuple[bool, bool]:
        """Where there is room beside it. The end of an edge that the cart can take may be hidden for a moment: then what was seen before counts"""
        room = self._room(e, walk)
        return self.rooms.get(id(e), room) if self._can(e) and not any(room) else room

    def _in_time(self, e: Edge, pose) -> bool:
        turned = abs((e.normal - pose[2] + math.pi) % (2 * math.pi) - math.pi)
        c, s = math.cos(e.normal), math.sin(e.normal)
        ahead = (e.x - pose[0]) * c + (e.y - pose[1]) * s
        return turned < HEAD_ON and ahead > self.front + TOO_CLOSE

    @staticmethod
    def _room(e: Edge, walk, much: float = ROOM) -> tuple[bool, bool]:
        """Is there level walk to pass on beside the edge's left end, and beside its right end? Only where the lidar saw it: from far off an edge
        looks shorter than it is"""
        beyond = np.arange(STEP, much + .01, STEP)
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
