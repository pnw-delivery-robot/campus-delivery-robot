"""Height over the LOCAL ground, so that a ramp or a tilted lidar does not look like a wall. numpy only, no ROS.

In: one turn of the 3D lidar in base_link (x forward, y left, z up from the plane the wheels stand on). The ground is followed
outward from the cart in rings of 0.15 m cells: a cell is ground if its low points sit within a ramp's slope of the ground
already known next to it. What stands over that ground is a thing; a patch of ground 5 cm or more under it is a drop, and a
patch 5 cm or more over it is a step. Except where the ground simply rises or falls from under the wheels: see _slopes().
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
LEAN = .025                                            # the lidar may hang 1.3 degrees off
FOOT, LINE, FIRST = 0.06, 0.015, 6                     # a slope from under the wheels is told from 6 % on, if the first 6 cells (0.9 m) lie on it to 1.5 cm: a step or a hump does not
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
        self.ahead, self.lane = i1, slice(j0 - 2, j1 + 2)        # the first row of cells before the cart, and the columns Nav2 wants free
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
        low, high, top, count = self._cells(p, key)
        ground, edge = self._follow_ground(low, high, top, count)
        h, on_it = p[:, 2] - ground.ravel()[key], np.zeros_like(edge)
        slopes = self._slopes(low)
        if slopes is not None:                         # look once more, measured from the slope: all that either look finds counts, except the slope itself
            rise = np.median(slopes[1:-1])
            fall = rise * np.maximum(self.xc, 0)[:, None]
            ground, more = self._follow_ground(low - fall, high - fall, top - fall, count)
            with np.errstate(invalid="ignore"):        # cells on the line one after the other from the bumper on are the slope, and no step
                line = np.abs(low[self.ahead:, self.lane] - np.outer(self.xc[self.ahead:], slopes)) <= LINE
            on_it[self.ahead:, self.lane] = np.logical_and.accumulate(line) & (slopes != 0)
            h2 = p[:, 2] - rise * np.maximum(p[:, 0], 0) - ground.ravel()[key]
            h = np.where((h2 > h) & (h2 < TOO_HIGH), h2, h)
            edge = edge | more
        unsure = self._unsure(p, key, h)
        if slopes is not None:                         # only now, so that a small thing on the slope counts as many points as it did
            off = p[:, 2] - p[:, 0] * np.pad(slopes, (self.lane.start, NY - self.lane.stop))[key % NY]
            h, on_it = np.where(on_it.ravel()[key] & (np.abs(off) < 2 * LINE), off, h), on_it & ~more
        keep = ~unsure & (h < TOO_HIGH)
        points = np.stack([p[keep, 0], p[keep, 1], np.maximum(h[keep], -0.4)], 1)
        # an edge must have been there in 2 of the 3 turns before too: mirrors in puddles move, holes do not
        now = edge & (sum(((neighbour_sum(q.astype(int)) > 0).astype(int) for q in self.old_edges), np.zeros((NX, NY), int)) >= 2)
        self.old_edges = [*self.old_edges, edge][-3:]
        a, b = np.nonzero(now & ~on_it & ~self._plane(low, count))
        return np.vstack([points, np.stack([self.xc[a], self.yc[b], np.full(len(a), MARK)], 1)])

    def _plane(self, low: np.ndarray, count: np.ndarray) -> np.ndarray:
        """Which cells lie on the one plane that the ground in the lane ahead lies on: no drop and no step. Just past a ramp's top the casters are still on the ramp, so the
        level ground ahead falls away from the plane of the wheels; behind a gap in what the lidar sees it was a drop then, and Nav2 found no way. Only a plane that leans by
        more than the lidar may hang: elsewhere nothing changes. Anything that is not on the plane keeps every edge within two cells"""
        nothing = np.zeros_like(low, bool)
        rows = slice(self.ahead + 2, self.ahead + 22)  # 0.3 to 3.3 m before the bumper
        x, z = np.broadcast_to(self.xc[rows, None], low[rows, self.lane].shape), low[rows, self.lane]
        good = count[rows, self.lane] >= 2
        if good.sum() < 40:
            return nothing
        rise, height = np.polyfit(x[good], z[good], 1)
        off = np.abs(z - height - rise * x)[good]
        if not LEAN < abs(rise) <= self.slope + .01 or np.quantile(off, .9) > LINE:
            return nothing
        level = low - height - rise * self.xc[:, None]
        near = (self.xc[:, None] > 0) & (self.xc[:, None] < 2.0) & (np.abs(level) < .06)
        level -= (level * self.yc)[near].sum() / max((self.yc ** 2 * near).sum(), 1e-9) * self.yc
        with np.errstate(invalid="ignore"):
            flat = np.abs(level) <= 2 * LINE
            odd = ~flat & (count >= 1)
            for k in range(1, 6):                      # 3 cm up or down within 5 cells is no plane either
                odd[k:] |= np.abs(level[k:] - level[:-k]) > 2 * LINE
                odd[:, k:] |= np.abs(level[:, k:] - level[:, :-k]) > 2 * LINE
        return flat & (neighbour_sum(neighbour_sum(odd.astype(int))) == 0) & (self.xc[:, None] > 0)

    def _slopes(self, low: np.ndarray) -> np.ndarray | None:
        """The slope that begins under the drive wheels, for each column before the cart, or None. With them at the foot of a ramp and the casters still on it, level
        ground 0.5 m ahead lies 5 cm over the plane of the wheels. Until 31 December that was a step, and Nav2 stood before that wall for good. The slope has to be
        there over the whole width of the cart: beside a hole the ground looks like one too"""
        first = slice(self.ahead, self.ahead + FIRST)
        x, z = self.xc[first], low[first, self.lane]
        slopes = x @ z / (x @ x)                       # a line through the axle; not a number where a cell was not seen
        off = z - np.outer(x, slopes)
        with np.errstate(invalid="ignore"):
            told = (np.abs(slopes) > FOOT) & (np.abs(slopes) <= self.slope + .01) & (np.abs(off) <= LINE).all(0)
            straight = (np.abs(off[:, 1:-1].mean(1)) <= LINE * 2 / 3).all()        # over the whole width the noise is small enough to tell a rounded hump
        return np.where(told, slopes, 0.0) if told[1:-1].all() and straight else None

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
