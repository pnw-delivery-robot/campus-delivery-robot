"""Questions to a costmap (nav_msgs/OccupancyGrid, or anything with the same fields). ROS-free, tested in test/test_route.py."""
from __future__ import annotations

import math

import numpy as np

WALL, TAKEN = 99, 90                                   # Nav2's costmap topic: 100 is a thing, 99 is so near that the cart touches it


def cells(m) -> np.ndarray:
    return np.array(m.data, np.int8).reshape(m.info.height, m.info.width)


def shows_map(costmap, walk, frame: tuple[float, float, float]) -> bool | None:
    """Does the costmap show the walls of the walk map? frame: (x, y, yaw) of the costmap's frame in the map frame.
    None: no wall near the cart, so nobody can tell."""
    j, i = np.nonzero(cells(walk) >= 100)
    r, o = walk.info.resolution, walk.info.origin.position
    dx, dy = o.x + (i + .5) * r - frame[0], o.y + (j + .5) * r - frame[1]
    c, s, r, o = math.cos(frame[2]), math.sin(frame[2]), costmap.info.resolution, costmap.info.origin.position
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
