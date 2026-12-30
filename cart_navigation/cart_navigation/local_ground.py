"""Height over the LOCAL ground, so that a ramp or a tilted lidar does not look like a wall. numpy only, no ROS.

In: one turn of the 3D lidar in base_link (x forward, y left, z up from the plane the wheels stand on). The ground is followed
outward from the cart in rings of 0.15 m cells: a cell is ground if its low points sit within a ramp's slope of the ground
already known next to it. What stands over that ground is a thing; a patch of ground 5 cm or more under it is a drop, and a
patch 5 cm or more over it is a step.
Out: points (x, y, height over ground) for Nav2's obstacle layer, where "z over 0.08 m" then really means a thing.
"""
from __future__ import annotations

import numpy as np

CELL, X0, X1, Y1 = 0.15, -0.90, 6.0, 3.0               # metres: the grid from behind the cart to 6 m ahead
NX, NY = round((X1 - X0) / CELL), round(2 * Y1 / CELL)
NEAR = 2                                               # cells: how far a cell looks for ground that is already known
WIDE = NY + 2 * NEAR                                   # cells in a row of the grid, with a border of empty ones on both sides
NZ = 7                                                 # height cells over the ground, CELL each
SOLID = 0.003                                          # m2 of something solid that must be there: 6 x 5 cm seen square on
THING, TOO_HIGH = 0.08, 1.0                            # m over the ground: lower is ground, higher passes over the cart
STEP = 0.05                                            # m: a drop or a step is passed on from here
MARK = 0.50                                            # m: ... as a thing this high, so that the planner goes round it


def neighbour_sum(a: np.ndarray) -> np.ndarray:
    """The sum over each cell and all its neighbours, corners included."""
    for axis in range(a.ndim):
        q = np.moveaxis(np.pad(a, [(1, 1) if i == axis else (0, 0) for i in range(a.ndim)]), axis, 0)
        a = np.moveaxis(q[:-2] + q[1:-1] + q[2:], 0, axis)
    return a


class LocalGround:
    """Keeps the last three turns, because a thing must be there in 2 of them, unless it is dense at once."""

    def __init__(self, body: tuple[float, float, float], at: tuple[float, float, float], density: float = 1900.0,
                 slope: float = 0.13, tolerance: float = 0.02, body_margin: float = 0.03):
        """body: (x_min, x_max, half_width) of the cart; at: the lidar's place; density: points a turn sends per sr."""
        self.body, self.at, self.density = body, np.array(at), density
        self.slope, self.tolerance, self.body_margin = slope, tolerance, body_margin
        self.xc, self.yc = X0 + (np.arange(NX) + .5) * CELL, -Y1 + (np.arange(NY) + .5) * CELL
        i0, i1 = np.searchsorted(self.xc, body[0]), np.searchsorted(self.xc, body[1])
        j0, j1 = np.searchsorted(self.yc, -body[2]), np.searchsorted(self.yc, body[2])
        i, j = np.meshgrid(np.arange(NX), np.arange(NY), indexing="ij")
        ring = np.maximum(np.maximum(i0 - i, i - i1), np.maximum(j0 - j, j - j1)).clip(0)        # 0 round the cart's outline
        self.rings = [np.nonzero(ring == k) for k in range(ring.max() + 1)]
        # for _follow_ground, worked out once: the cells round a cell, one row each, and where every ring's cells and theirs lie in a flat grid
        da, db = np.array([(a, b) for a in range(-NEAR, NEAR + 1) for b in range(-NEAR, NEAR + 1)]).T[:, :, None]
        self.closeness, self.steps = da * da + db * db + .25, np.hypot(da, db)
        flat = [(a + NEAR) * WIDE + b + NEAR for a, b in self.rings]
        self.cells = [(cell, cell + da * WIDE + db) for cell in flat]
        self.old_edges: list[np.ndarray] = []
        self.old_things: list[np.ndarray] = []

    def run(self, p: np.ndarray) -> np.ndarray:
        """p: (n, 3) in base_link -> (m, 3): x, y and height over the ground; drops and steps as points MARK high"""
        p, key = self._in_grid(p)
        ground, edge = self._follow_ground(*self._cells(p, key))
        h = p[:, 2] - ground.ravel()[key]
        unsure = self._unsure(p, key, h)
        keep = ~unsure & (h < TOO_HIGH)
        points = np.stack([p[keep, 0], p[keep, 1], np.maximum(h[keep], -0.4)], 1)
        # an edge must have been there in 2 of the 3 turns before too: mirrors in puddles move, holes do not
        now = edge & (sum(((neighbour_sum(q.astype(int)) > 0).astype(int) for q in self.old_edges), np.zeros((NX, NY), int)) >= 2)
        self.old_edges = [*self.old_edges, edge][-3:]
        a, b = np.nonzero(now)
        return np.vstack([points, np.stack([self.xc[a], self.yc[b], np.full(len(a), MARK)], 1)])

    def _in_grid(self, p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Without the cart itself and what is off the grid, sorted by cell and height; and each point's cell number."""
        (x0, x1, half), m = self.body, self.body_margin
        p = p[np.isfinite(p).all(1)]
        p = p[~((p[:, 0] > x0 - m) & (p[:, 0] < x1 + m) & (np.abs(p[:, 1]) < half + m))]
        i, j = np.floor((p[:, 0] - X0) / CELL).astype(int), np.floor((p[:, 1] + Y1) / CELL).astype(int)
        ok = (i >= 0) & (i < NX) & (j >= 0) & (j < NY)
        p, key = p[ok], (i * NY + j)[ok]
        order = np.lexsort((p[:, 2], key))
        return p[order], key[order]

    @staticmethod
    def _cells(p: np.ndarray, key: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Per cell: a low height (30 % of its points lie under it), a high one (70 %), the top, and how many points."""
        low, high, top, count = np.full(NX * NY, np.nan), np.full(NX * NY, np.nan), np.full(NX * NY, np.nan), np.zeros(NX * NY, int)
        if len(key):
            u, start, n = np.unique(key, return_index=True, return_counts=True)
            low[u], high[u] = p[start + (0.3 * (n - 1)).astype(int), 2], p[start + np.ceil(0.7 * (n - 1)).astype(int), 2]
            top[u], count[u] = p[start + n - 1, 2], n
        shape = NX, NY
        return low.reshape(shape), high.reshape(shape), top.reshape(shape), count.reshape(shape)

    def _follow_ground(self, low, high, top, count) -> tuple[np.ndarray, np.ndarray]:
        """-> the ground's height in every cell, and which cells are a drop or a step"""
        size = (NX + 2 * NEAR) * WIDE                  # the border of empty cells keeps the neighbour sums simple
        g, sure, edge = np.zeros(size), np.zeros(size), np.zeros((NX, NY), bool)        # new ones every turn: run() keeps the last edges
        sure[self.cells[0][0]] = 1.0                   # the wheels stand on z = 0
        for (a, b), (here, around) in zip(self.rings[1:], self.cells[1:], strict=True):
            known = sure[around]
            w = known / self.closeness
            weight, height = np.add.reduce(w, 0), np.add.reduce(w * g[around], 0)       # row by row: another order rounds differently
            far = np.where(known > 0, self.steps, 9.0).min(0)
            expected = height / np.maximum(weight, 1e-9)
            reach = self.slope * CELL * 1.6 * far + self.tolerance
            lo, hi, n = low[a, b], high[a, b], count[a, b]
            with np.errstate(invalid="ignore"):
                ground = (n >= 1) & (np.abs(lo - expected) <= reach)
                drop = (n >= 2) & (hi < expected - np.maximum(reach, STEP)) & (top[a, b] < expected - reach) & (hi - lo < .06)
                step = (n >= 3) & (lo > expected + np.maximum(reach, STEP)) & (lo < expected + .25) & (hi - lo < .04)
            edge[a, b] = drop | step
            g[here] = np.where(ground, lo, expected)
            sure[here] = np.where(ground, np.minimum(n, 4) / 4, np.where(weight > 0, np.minimum(.05, weight), 0.0))
        return g.reshape(-1, WIDE)[NEAR:-NEAR, NEAR:-NEAR], edge

    def _unsure(self, p: np.ndarray, key: np.ndarray, h: np.ndarray) -> np.ndarray:
        """Points over the ground that are not a thing. The idea is that of the radius filters used against snow (DROR): a solid
        thing sends back a number of points that falls with the square of its distance. Counted in cubes of 3 cells."""
        up = (h > THING) & (h < TOO_HIGH)
        cube = key * NZ + np.clip((h / CELL).astype(int), 0, NZ - 1)
        n = neighbour_sum(np.bincount(cube[up], minlength=NX * NY * NZ).reshape(NX, NY, NZ)).ravel()[cube]
        need = np.maximum(2, self.density * SOLID / ((p - self.at) ** 2).sum(1))
        solid = up & (n >= need)
        now = np.zeros(NX * NY * NZ, bool)
        now[cube[solid]] = True
        before = sum(((neighbour_sum(q.astype(int)) > 0).astype(int) for q in self.old_things), np.zeros((NX, NY, NZ), int)).ravel()[cube]
        self.old_things = [*self.old_things, now.reshape(NX, NY, NZ)][-3:]
        return up & ~(solid & ((before >= 2) | (n >= 5 * need)))
