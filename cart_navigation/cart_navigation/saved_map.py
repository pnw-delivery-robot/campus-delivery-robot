"""The saved 3D map of the campus, and what the lidar should see of it from a given place. ROS-free, tested in test/test_position.py.

The map is a cloud of points in campus coordinates, from an earlier drive. Only upright things in it say where the cart is: walls, trunks,
posts, parked cars. The flat ones give the height of the ground."""
from __future__ import annotations

import math
from typing import NamedTuple

import numpy as np
import small_gicp
from cart_perception.sweep3d import rpy_matrix
from scipy.spatial import cKDTree

from cart_navigation.car_parks import CarParks

MAP_GRID, CLOUD_GRID = 0.20, 0.25                      # m: one point is kept in a cell of this size
UPRIGHT, FLAT = 0.5, 0.9                               # how far a surface's normal points up: less than this, more than this
MIDDLE = 1.2                                           # m over the ground: what stands round the cart is looked up from here
STEP, AROUND, UP = 3, 120, 60                          # degrees of one window of a view, and how many windows there are


class View(NamedTuple):
    """What the lidar met: the nearest and the farthest distance in each window of 3 by 3 degrees."""
    nearest: np.ndarray
    farthest: np.ndarray
    lidar: np.ndarray                                  # where the lidar is, in the levelled frame of the cart


def thinned(points: np.ndarray, grid: float) -> tuple[np.ndarray, np.ndarray]:
    """One point per cell, and the direction its surface faces."""
    cloud = small_gicp.preprocess_points(np.asarray(points, float), downsampling_resolution=grid, num_neighbors=10, num_threads=1)[0]
    return cloud.points()[:, :3], cloud.normals()[:, :3]


def upright_points(points: np.ndarray, roll: float, pitch: float) -> np.ndarray:
    """The points on upright things, thinned and levelled, without what is closer than 0.8 m. points: in base_link."""
    return upright_faces(points, roll, pitch)[0]


def upright_faces(points: np.ndarray, roll: float, pitch: float) -> tuple[np.ndarray, np.ndarray]:
    """The same points, and for each the direction it faces, flat."""
    kept, facing = thinned(points, CLOUD_GRID)
    up = np.abs(facing[:, 2]) < UPRIGHT
    p, n = (q[up] @ rpy_matrix(roll, pitch, 0.0).T for q in (kept, facing))
    far = np.hypot(p[:, 0], p[:, 1]) > .8
    return p[far], n[far][:, :2] / np.linalg.norm(n[far][:, :2], axis=1)[:, None]


def _windows(p: np.ndarray, r: np.ndarray) -> np.ndarray:
    round_ = np.floor(np.degrees(np.arctan2(p[:, 1], p[:, 0])) / STEP).astype(int) % AROUND
    up = np.floor((np.degrees(np.arcsin(np.clip(p[:, 2] / np.maximum(r, .01), -1, 1))) + 90) / STEP).astype(int)
    return round_ * UP + np.clip(up, 0, UP - 1)


def seen_from(points: np.ndarray, lidar: np.ndarray, roll: float, pitch: float) -> View:
    """points: the whole cloud in base_link; lidar: where the lidar sits in base_link"""
    level = rpy_matrix(roll, pitch, 0.0)
    p = (points - lidar) @ level.T
    r = np.linalg.norm(p, axis=1)
    i = _windows(p, r)
    nearest, farthest = np.full(AROUND * UP, np.inf), np.full(AROUND * UP, -np.inf)
    np.minimum.at(nearest, i, r)
    np.maximum.at(farthest, i, r)
    return View(nearest.reshape(AROUND, UP), farthest.reshape(AROUND, UP), level @ lidar)


class SavedMap:
    """points: (N, 3) in campus coordinates; car_parks: what stands low in them is left out, on the map and in every cloud"""

    def __init__(self, points: np.ndarray, car_parks: CarParks | None = None):
        p, facing = thinned(points, MAP_GRID)
        up, flat = np.abs(facing[:, 2]) < UPRIGHT, np.abs(facing[:, 2]) > FLAT
        ground = self._lowest(p[flat])
        self.ground_z, self.ground, self.car_parks = ground[:, 2], cKDTree(ground[:, :2]), car_parks
        if car_parks is not None:
            up[up] = ~car_parks.hold(p[up], self.ground_z[self.ground.query(p[up][:, :2])[1]])
        self.points, self.normals = p[up], facing[up][:, :2] / np.linalg.norm(facing[up][:, :2], axis=1)[:, None]
        self.tree = cKDTree(self.points)

    @staticmethod
    def _lowest(flat: np.ndarray) -> np.ndarray:
        """In each cell of 2 m the lowest level: ground, not roofs."""
        _, cell = np.unique(np.floor(flat[:, :2] / 2).astype(int), axis=0, return_inverse=True)
        low = np.full(cell.max() + 1, np.inf)
        np.minimum.at(low, cell.ravel(), flat[:, 2])
        return flat[flat[:, 2] < low[cell.ravel()] + .5]

    def ground_height(self, x: float, y: float) -> float:
        _, i = self.ground.query([x, y], k=15)
        return float(np.median(self.ground_z[i]))

    def borne_out(self, view: View, place: np.ndarray, z: float, far: float = 20.0) -> tuple[int, int]:
        """Of the map round this place (x, y, heading): how many points the lidar bears out, and how many it looks straight through."""
        g = self.points[self.tree.query_ball_point([place[0], place[1], z + MIDDLE], far)]
        if len(g) < 10:
            return 0, 0
        c, s = math.cos(place[2]), math.sin(place[2])
        d = g[:, :2] - place[:2]
        p = np.c_[c * d[:, 0] + s * d[:, 1], -s * d[:, 0] + c * d[:, 1], g[:, 2] - z] - view.lidar
        r = np.linalg.norm(p, axis=1)
        a, b = np.divmod(_windows(p, r), UP)
        round_it = np.stack([view.nearest[(a + k) % AROUND, np.clip(b + j, 0, UP - 1)] for k in (-1, 0, 1) for j in (-1, 0, 1)])
        looked = (r > 1.0) & np.isfinite(view.nearest[a, b])
        there = looked & (view.nearest[a, b] < r + .35) & (view.farthest[a, b] > r - .35)
        through = looked & (round_it.min(0) > r + .5)
        return int(there.sum()), int(through.sum())
