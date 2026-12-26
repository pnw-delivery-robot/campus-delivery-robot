"""Questions to a costmap (nav_msgs/OccupancyGrid, or anything with the same fields). ROS-free, tested in test/test_route.py."""
from __future__ import annotations

import math

import numpy as np

WALL, TAKEN = 99, 90                                   # Nav2's costmap topic: 100 is a thing, 99 is so near that the cart touches it


def cells(m) -> np.ndarray:
    return np.asarray(m.data, np.int8).reshape(m.info.height, m.info.width)      # a view: a walk map of the campus has 40 million cells


def shows_map(costmap, walk, frame: tuple[float, float, float]) -> bool | None:
    """Does the costmap show the walls of the walk map? frame: (x, y, yaw) of the costmap's frame in the map frame.
    None: no wall near the cart, so nobody can tell."""
    c, s, r, o = math.cos(frame[2]), math.sin(frame[2]), costmap.info.resolution, costmap.info.origin.position
    half_x, half_y = costmap.info.width * r / 2, costmap.info.height * r / 2
    mid, reach = (o.x + half_x, o.y + half_y), math.hypot(half_x, half_y)
    middle = frame[0] + c * mid[0] - s * mid[1], frame[1] + s * mid[0] + c * mid[1]
    rw, ow = walk.info.resolution, walk.info.origin.position           # only the part of the walk map round the costmap
    i0, j0 = max(0, int((middle[0] - reach - ow.x) / rw)), max(0, int((middle[1] - reach - ow.y) / rw))
    i1, j1 = max(0, int((middle[0] + reach - ow.x) / rw) + 2), max(0, int((middle[1] + reach - ow.y) / rw) + 2)
    j, i = np.nonzero(cells(walk)[j0:j1, i0:i1] >= 100)
    dx, dy = ow.x + (i + i0 + .5) * rw - frame[0], ow.y + (j + j0 + .5) * rw - frame[1]
    a, b = np.floor((c * dx + s * dy - o.x) / r).astype(int), np.floor((c * dy - s * dx - o.y) / r).astype(int)
    inside = (a > 2) & (a < costmap.info.width - 3) & (b > 2) & (b < costmap.info.height - 3)
    if inside.sum() < 20:
        return None
    return bool((cells(costmap)[b[inside], a[inside]] >= WALL).mean() > .8)


def free(costmap, frame: tuple[float, float, float], x: float, y: float) -> bool:
    """Is there room for the cart at a place of the map? Off the costmap: yes, nobody knows better."""
    c, s, r, o = math.cos(frame[2]), math.sin(frame[2]), costmap.info.resolution, costmap.info.origin.position
    dx, dy = x - frame[0], y - frame[1]
    i, j = int((c * dx + s * dy - o.x) // r), int((c * dy - s * dx - o.y) // r)
    if not (0 <= i < costmap.info.width and 0 <= j < costmap.info.height):
        return True
    return costmap.data[j * costmap.info.width + i] < TAKEN
