"""Where parked cars stand, so that nobody takes them for landmarks. ROS-free, tested in test/test_car_parks.py.

The saved map comes from one drive. The cars of that day are on it, and most of them have left since. The outlines are those of the campus map
(config/car_parks.json, from OpenStreetMap). What stands inside one and is no higher than a van says nothing about where the cart is; a lamp
post, a tree or a wall above that height still does."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

CELL = 0.5                                             # m: the outlines are kept as a grid of yes and no
GROWN = 1.5                                            # m: how far a car can stand out of the drawn outline, and the outline beside the real one
HIGH = 2.3                                             # m over the ground: a tall van


class CarParks:
    def __init__(self, outlines, grown: float = GROWN):
        """outlines: lists of (x, y) corners in campus metres"""
        rings = [np.asarray(o, float).reshape(-1, 2) for o in outlines]
        if not rings:
            raise ValueError("no car parks: leave them out instead")
        self.low = np.vstack(rings).min(0) - grown - CELL
        size = np.ceil((np.vstack(rings).max(0) + grown + CELL - self.low) / CELL).astype(int) + 1
        self.grid = np.zeros(size, bool)
        for ring in rings:
            first = np.maximum(((ring.min(0) - grown - self.low) / CELL).astype(int), 0)
            last = np.minimum(((ring.max(0) + grown - self.low) / CELL).astype(int) + 2, size)
            i, j = np.meshgrid(*(np.arange(a, b) for a, b in zip(first, last)), indexing="ij")
            self.grid[i, j] |= _within(ring, self.low + (np.stack([i, j], -1) + .5) * CELL, grown)

    @classmethod
    def read(cls, file: str | Path) -> CarParks:
        return cls(json.loads(Path(file).read_text(encoding="utf-8"))["outlines"])

    def hold(self, points: np.ndarray, ground: np.ndarray | float) -> np.ndarray:
        """Which of these points, (n, 3) in campus metres, can belong to a parked car. ground: its height there"""
        cell = np.floor((points[:, :2] - self.low) / CELL).astype(int)
        ok = ((cell >= 0) & (cell < self.grid.shape)).all(1) & (points[:, 2] - ground < HIGH)
        ok[ok] = self.grid[tuple(cell[ok].T)]
        return ok


def _within(ring: np.ndarray, q: np.ndarray, grown: float) -> np.ndarray:
    """Which places q (..., 2) lie inside the ring or this near to it"""
    inside, far = np.zeros(q.shape[:-1], bool), np.full(q.shape[:-1], np.inf)
    for a, b in zip(ring, np.roll(ring, -1, axis=0)):
        side = b - a
        along = np.clip(((q - a) @ side) / max(side @ side, 1e-9), 0, 1)
        far = np.minimum(far, np.hypot(*np.moveaxis(q - a - along[..., None] * side, -1, 0)))
        if a[1] != b[1]:
            crosses = (a[1] > q[..., 1]) != (b[1] > q[..., 1])
            inside ^= crosses & (q[..., 0] < a[0] + (q[..., 1] - a[1]) * side[0] / side[1])
    return inside | (far <= grown)
