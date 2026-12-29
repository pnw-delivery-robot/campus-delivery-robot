"""Where does this lidar cloud fit on the saved map? ROS-free, tested in test/test_position.py.

`match` moves a place until the upright points lie on the surfaces of the map. It is an iterated Kalman update: each point pulls only across the
surface it lies on. Beside one long wall the distance to the wall is corrected, and the place along the wall is left to the wheels.

A place is the filter's state: x, y, heading, wheel scale, gyro bias. Points are upright, levelled, and seen from the cart."""
from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np

from cart_navigation.saved_map import SavedMap, View

ROUGH, SHARED = 0.10, 40.0                             # m: how flat a surface is; points of one cloud share their errors and count this many times less
FITS = 0.30                                            # m: a point fits when the map has something this near


class Place(NamedTuple):
    fit: float                                         # share of the points that lie on the map
    state: np.ndarray
    cov: np.ndarray
    found: int                                         # points that found something on the map


def turned(angle: float) -> float:
    """The same angle between -180 and 180 degrees."""
    return (angle + math.pi) % (2 * math.pi) - math.pi


def distance(a: np.ndarray, b: np.ndarray) -> float:
    return math.hypot(*(a[:2] - b[:2]))


def on_map(points: np.ndarray, x: np.ndarray, z: float) -> np.ndarray:
    c, s = math.cos(x[2]), math.sin(x[2])
    return np.c_[c * points[:, 0] - s * points[:, 1] + x[0], s * points[:, 0] + c * points[:, 1] + x[1], points[:, 2] + z]


def share(saved: SavedMap, points: np.ndarray, x: np.ndarray, z: float, within: float = FITS) -> float:
    """Share of the points with something of the map this near."""
    d, _ = saved.tree.query(on_map(points, x, z), distance_upper_bound=within)
    return float(np.isfinite(d).mean())


def match(saved: SavedMap, points: np.ndarray, x0: np.ndarray, cov0: np.ndarray, z: float, steps: int = 8, reach: float = 1.2) -> Place:
    """The place near x0 where the points fit best, held back by how sure x0 is."""
    x, before, weight = x0.copy(), np.linalg.inv(cov0), 1 / (ROUGH**2 * SHARED)
    info = before
    for i in range(steps):
        c, s = math.cos(x[2]), math.sin(x[2])
        w = np.c_[c * points[:, 0] - s * points[:, 1], s * points[:, 0] + c * points[:, 1]]
        g = np.c_[w + x[:2], points[:, 2] + z]
        d, j = saved.tree.query(g, distance_upper_bound=reach if i < 3 else .6)
        ok = np.isfinite(d)
        if ok.sum() < 8:
            return Place(0.0, x0, cov0, int(ok.sum()))
        n = saved.normals[j[ok]]
        off = ((g[ok, :2] - saved.points[j[ok], :2]) * n).sum(1)
        trust = weight * (.3**2 / (.3**2 + off**2))**2 * (np.abs(g[ok, 2] - saved.points[j[ok], 2]) < .6)      # what lies far off counts little
        jac = np.zeros((len(off), 5))
        jac[:, 0], jac[:, 1] = n.T
        jac[:, 2] = -w[ok, 1] * n[:, 0] + w[ok, 0] * n[:, 1]
        e = x - x0
        e[2] = turned(e[2])
        info = jac.T @ (jac * trust[:, None]) + before
        dx = -np.linalg.solve(info, jac.T @ (trust * off) + before @ e)
        x = x + dx
        if np.abs(dx[:2]).max() < .003 and abs(dx[2]) < 5e-4 and i >= 3:
            break
    cov = np.linalg.inv(info)
    cov[0, 0] += .03**2                                # the map itself is no better than this
    cov[1, 1] += .03**2
    cov[2, 2] += math.radians(.15)**2
    return Place(share(saved, points, x, z), x, cov, int(ok.sum()))


def look_round(saved: SavedMap, points: np.ndarray, x: np.ndarray, cov: np.ndarray, z: float, half: float, turn: float, near: float) -> list[Place]:
    """Other places that fit, the best first: a coarse grid of `half` m and `turn` degrees to each side, then the best six made exact.
    near: m, places farther off than about this have to fit a little better."""
    few = points[:: max(1, len(points) // 200)]
    side = np.arange(-half, half + .01, .7)
    grid = np.array([(a, b, h) for h in np.radians(np.arange(-turn, turn + .1, 4.)) for a in side for b in side])
    shifted = []
    for a, b, h in grid:
        c, s = math.cos(x[2] + h), math.sin(x[2] + h)
        shifted.append(np.c_[c * few[:, 0] - s * few[:, 1] + x[0] + a, s * few[:, 0] + c * few[:, 1] + x[1] + b, few[:, 2] + z])
    d, _ = saved.tree.query(np.vstack(shifted), distance_upper_bound=1.)
    d = np.where(np.isfinite(d), d, 9.).reshape(len(grid), -1)
    score = np.exp(-(d / .35)**2).mean(1) - .1 * (grid[:, 0]**2 + grid[:, 1]**2) / near**2 / 9
    best: list[np.ndarray] = []
    for i in np.argsort(-score)[:40]:
        if len(best) < 6 and all(math.hypot(grid[i][0] - o[0], grid[i][1] - o[1]) > .9 or abs(grid[i][2] - o[2]) > .12 for o in best):
            best.append(grid[i])
    places = []
    for shift in best:
        x0, cov0 = x.copy(), cov.copy()
        x0[:3] += shift
        cov0[:3, :3] = np.diag([.5**2, .5**2, math.radians(4)**2])
        cov0[:3, 3:] = cov0[3:, :3] = 0
        places.append(match(saved, points, x0, cov0, z, 12))
    return sorted(places, key=lambda p: -p.fit)


def speaks_against(saved: SavedMap, points: np.ndarray, x: np.ndarray, z: float, view: View, fit: float) -> float:
    """How much this cloud speaks against the cart being here (above 0) or for it (below). A logistic regression, fitted on simulated clouds
    at the right place and 1, 2 and 4 m beside it."""
    there, through = saved.borne_out(view, x, z)
    many, n = min(len(points), 400) / 400, there + through
    seen, enough = (there + 1) / (n + 2), min(n, 200) / 200
    odds = 1.86 - 2.63 * fit * many - 6.46 * fit + 5.66 * many - 1.69 * seen * enough + .16 * enough - 3.43 * seen
    return float(np.clip(odds, -3, 1.2 if n >= 30 else 0))
