"""Takes falling snow out of the 3D lidar's clouds, one after another. numpy and scipy, no ROS.

A solid thing sends back a number of points that falls with the square of its distance; a snowflake is alone. A point over the
ground stays when enough other points OVER THE GROUND lie close to it (the ground never vouches for a flake):
- many of them: it stays at once;
- just enough: it stays only if something stood near there in the cloud before too, so it is seen one cloud (0.2 s) later at most.

What it can hide, by our own tests in simulation: thin or small things that send back few points, such as a cable or a 5 cm box
that is wet or dark. That is why the safety monitor does not use this filter unless a person decides so (README.md).
"""
from __future__ import annotations

import numpy as np
from cart_perception.sweep3d import to_base
from scipy.spatial import cKDTree

from cart_navigation.local_ground import SOLID

GROUND, REACH, TOP = 0.06, 4.0, 1.1                    # m: up to this height it may be ground; flakes farther away or higher do no harm
CLOSE, CLOSE_PER_M = 0.10, 0.03                        # m: how near the others must lie, and more for each metre of distance
AT_ONCE = 4.0                                          # so many times the points needed: no second look
MOVED = 0.5                                            # m a thing may move between two clouds: a person running at 2.5 m/s


def l2_points(direction: np.ndarray) -> np.ndarray:
    """Points a turn of the Unitree L2 sends per sr, times the smallest solid area: its sweeps crowd together near its own axis."""
    return 1056.0 * 0.002 / np.sqrt(np.maximum(1 - direction[:, 2] ** 2, .01))


class SnowFilter:
    def __init__(self, mount, body: tuple[float, float, float], density: float | None = None):
        """mount: (x, y, z, roll, pitch, yaw) of the sensor; density: points per sr of a sensor that is not the L2"""
        self.mount, self.body, self.density = mount, body, density
        self.before: cKDTree | None = None

    def run(self, p: np.ndarray) -> np.ndarray:
        """p: one raw cloud (n, 3) in the sensor's frame, all numbers finite -> the same points without the flakes"""
        q, d = to_base(p, self.mount), np.sqrt((p ** 2).sum(1))
        x0, x1, half = self.body
        own = (q[:, 0] > x0 - .03) & (q[:, 0] < x1 + .03) & (np.abs(q[:, 1]) < half + .03)
        i = np.nonzero((q[:, 2] > GROUND) & (q[:, 2] < TOP) & (d < REACH) & (d > 0) & ~own)[0]
        keep, before = np.ones(len(p), bool), self.before
        self.before = None
        if len(i):
            points, d = q[i], d[i]
            n = cKDTree(points).query_ball_point(points, CLOSE + CLOSE_PER_M * d, return_length=True) - 1
            solid = l2_points(p[i] / d[:, None]) if self.density is None else self.density * SOLID
            need = np.maximum(3, solid / d ** 2)
            enough = n >= need
            again = np.isfinite(before.query(points, distance_upper_bound=MOVED)[0]) if before else np.zeros(len(i), bool)
            keep[i] = (n >= AT_ONCE * need) | (enough & again)
            if enough.any():
                self.before = cKDTree(points[enough])
        return p[keep]
