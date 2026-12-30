"""A route as a line with metres along it. ROS-free, tested in test/test_route.py."""
from __future__ import annotations

import math

import numpy as np

GRID = 0.1                                             # m between the points of a route
SHARP = math.radians(100)                              # a turn sharper than this is driven to before a goal lies beyond it


def angle_between(a: float, b: float) -> float:
    return abs((a - b + math.pi) % (2 * math.pi) - math.pi)


class Route:
    def __init__(self, points):
        """points: (x, y) pairs in the map frame, two at least; ValueError if that is no route"""
        p = np.asarray(points, float).reshape(-1, 2)
        along = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))] if len(p) > 1 else np.zeros(1)
        if not np.isfinite(p).all() or along[-1] < 0.5:
            raise ValueError("no route: it needs two points at least, 0.5 m apart")
        s = np.arange(0, along[-1], GRID)
        self.xy = np.vstack([np.c_[np.interp(s, along, p[:, 0]), np.interp(s, along, p[:, 1])], p[-1]])
        self.length = (len(self.xy) - 1) * GRID

    def _index(self, s: float) -> int:
        return min(max(round(s / GRID), 0), len(self.xy) - 1)

    def at(self, s: float) -> tuple[float, float]:
        x, y = self.xy[self._index(s)]
        return float(x), float(y)

    def heading(self, s: float) -> float:
        """The direction of the half metre before s."""
        k = max(self._index(s), 1)
        (x0, y0), (x1, y1) = self.xy[max(k - 5, 0)], self.xy[k]
        return math.atan2(y1 - y0, x1 - x0)

    def nearest(self, x: float, y: float, start: float = 0.0, end: float = math.inf) -> tuple[float, float]:
        """-> the metre nearest to a place, looked for between start and end, and how far off that is"""
        a, b = self._index(start), self._index(min(end, self.length))
        d = np.hypot(*(self.xy[a:b + 1] - (x, y)).T)
        k = int(np.argmin(d))
        return (a + k) * GRID, float(d[k])

    def nearest_along(self, x: float, y: float, heading: float, start: float, end: float, off: float, turned: float) -> float | None:
        """The metre between start and end nearest to a cart that stands at most `off` m away and looks along the route there, `turned` rad at most.
        At a corner or a crossing the nearest metre of all can belong to a piece that goes another way. None: there is none"""
        a, b = self._index(start), self._index(min(end, self.length))
        d = np.hypot(*(self.xy[a:b + 1] - (x, y)).T)
        for k in np.argsort(d, kind="stable"):
            if d[k] > off:
                break
            if angle_between(heading, self.heading((a + k) * GRID + .5)) <= turned:
                return float((a + k) * GRID)
        return None

    def before_sharp_turn(self, s: float, want: float) -> float:
        """`want`, or a place just before the first sharp turn between s and want: with a goal beyond it the cart would cut it off"""
        now = self.heading(s + 0.8)
        for u in np.arange(s + 1.2, want + .01, .2):
            if angle_between(self.heading(u), now) > SHARP:
                return float(max(u - .4, s + .8))
        return want
