"""Does the ground rise again behind a step down? A cart that rolls into a sunken slab or a gutter has to climb out of it. numpy only, no ROS.

slab_edges.py finds a step up of 3 cm from about 2.5 m on, too late when the slab before it is already lower. Here the place of the step down is
known, so all the ground from 1 m before it to 3 m behind it can tell together: is a step up somewhere behind it needed to explain it?
"""
from __future__ import annotations

import numpy as np

BEFORE, BEHIND = 1.0, 3.2                              # m along the edge's normal: the ground that is looked at
BIN, STRIP = 0.05, 0.60                                # m along the way, and across
FIRST, LAST = 0.30, 0.35                               # m behind the edge at which a rise is looked for, and m of ground that must be seen behind it
FEW = 3                                                # points in a bin of one group of turns: fewer don't count
BEND = 1.4                                             # times better that a ramp has to explain the ground than a step up, for the step to be none: skewed
                                                       # slabs and rough ground look a little like a bend, too
BOARD = 1.5                                            # m, how long a sidewalk slab is
SHORT_RAMPS = (0.6, 0.9, 1.2)                          # m
NEAR_THINGS = (2, 1)                                   # cells of 0.05 m along the way and 0.15 m across round a standing thing that don't count
SURE = 7.0                                             # times its own uncertainty that the rise has to be


def rise_behind(u: np.ndarray, v: np.ndarray, h: np.ndarray, group: np.ndarray) -> tuple[float, float]:
    """u: m of each point behind the edge along its normal (before it: below 0); v: m along the edge; h: its height over its turn's plane; group: which
    turns it is of. -> (m that the ground rises again, how many times its uncertainty), (0, 0) when a ramp explains it better or nothing is seen.
    Asked in strips along the way: a far edge that lies askew is a step in each of them, and only over the whole width looks like a ramp"""
    strip = np.floor(v / STRIP).astype(int)
    found = np.array([_in_strip(u[strip == k], h[strip == k], group[strip == k]) for k in np.unique(strip)]).reshape(-1, 3)
    rise, step, ramp = found[:, 0], (found[:, 1].clip(0) ** 2).sum(), (found[:, 2] ** 2).sum()
    if step == 0 or ramp > BEND ** 2 * step:
        return 0.0, 0.0
    return float((rise * found[:, 1].clip(0) ** 2).sum() / step), float(np.sqrt(step))


def _in_strip(u: np.ndarray, h: np.ndarray, group: np.ndarray) -> tuple[float, float, float]:
    """The step up behind the edge that explains the ground best: m, times its uncertainty; and how many times its uncertainty the best ramp is.
    Each group of turns has its own level and slope, and the slope may change at the edge"""
    n_bins, n_groups = round((BEFORE + BEHIND) / BIN), int(group.max()) + 1 if len(group) else 0
    k = np.floor((u + BEFORE) / BIN).astype(int)
    ok = (k >= 0) & (k < n_bins)
    cell = k[ok] + group[ok] * n_bins
    size = n_groups * n_bins
    n = np.bincount(cell, minlength=size).astype(float)
    total, square = np.bincount(cell, h[ok], minlength=size), np.bincount(cell, h[ok] ** 2, minlength=size)
    use = n >= FEW
    use &= np.abs(np.tile(np.arange(n_bins) + .5, n_groups) * BIN - BEFORE) > BIN                           # the bins at the edge itself are of both sides
    if use.sum() < 20:
        return 0.0, 0.0, 0.0
    at = (np.tile(np.arange(n_bins) + .5, n_groups) * BIN - BEFORE)[use]
    who, weight, mean = np.repeat(np.arange(n_groups), n_bins)[use], n[use], total[use] / n[use]
    noise2 = max(float((square[use] - weight * mean ** 2).sum() / max((weight - 1).sum(), 1)), 1e-6)
    root = np.sqrt(weight)
    known = np.zeros((len(at), 2 * n_groups + 2))
    known[np.arange(len(at)), 2 * who], known[np.arange(len(at)), 2 * who + 1] = root, root * at
    known[:, -2], known[:, -1] = root * (at > 0), root * np.maximum(at, 0.0)                                  # the step down, and a slope that differs behind it
    base = np.linalg.qr(known[:, known.any(0)])[0]
    places = np.arange(FIRST, at.max() - LAST, BIN)
    if not len(places):
        return 0.0, 0.0, 0.0
    left = root * mean - base @ (base.T @ (root * mean))
    unknowns = 2 * n_groups + 3

    def explained(shape: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """For each place: how big this shape is there, beyond what level, slope and the step down explain, and how many times its uncertainty"""
        shape = root[:, None] * shape
        shape = shape - base @ (base.T @ shape)
        worth = np.maximum((shape ** 2).sum(0), 1e-6)
        size = shape.T @ left / worth
        rest = ((left[:, None] - shape * size) ** 2).sum(0) / max(len(at) - unknowns, 1)                     # ground is not flat: what stays
        return size, size * np.sqrt(worth / np.maximum(noise2, rest))                                        # unexplained counts as noise, too

    beyond = at[:, None] - places
    ups = [explained(q) for q in ((beyond > 0).astype(float), (beyond > 0) * np.clip(1 - beyond / BOARD, 0.0, 1.0))]      # level behind it, or a lifted slab
    rise, sure = max(ups, key=lambda q: q[1].max())                                                         # that comes down again
    best = int(np.argmax(sure))
    bends = np.arange(-BEFORE / 2, at.max() - LAST, 2 * BIN)                                                 # the foot or the top of a ramp, or a short one
    ramps = [np.maximum(at[:, None] - bends, 0.0), *(np.clip((at[:, None] - bends[bends >= 0]) / long, 0.0, 1.0) for long in SHORT_RAMPS)]
    return float(rise[best]), float(sure[best]), float(max(np.abs(explained(q)[1]).max(initial=0.0) for q in ramps))


def beside_things(u: np.ndarray, v: np.ndarray, up: np.ndarray) -> np.ndarray:
    """Which points lie at or next to a standing thing: a leg's lowest points and the ground in its shadow would look like a rise. v: m along the edge"""
    i, k = np.floor(u / BIN).astype(int), np.floor(v / 0.15).astype(int)
    i, k = i - i.min(initial=0) + NEAR_THINGS[0], k - k.min(initial=0) + NEAR_THINGS[1]
    grid = np.zeros((i.max(initial=0) + NEAR_THINGS[0] + 1, k.max(initial=0) + NEAR_THINGS[1] + 1))
    np.add.at(grid, (i[up], k[up]), 1)
    things = np.zeros_like(grid, bool)
    for a, b in np.argwhere(grid > 2):
        things[a - NEAR_THINGS[0]:a + NEAR_THINGS[0] + 1, b - NEAR_THINGS[1]:b + NEAR_THINGS[1] + 1] = True
    return things[i, k]
