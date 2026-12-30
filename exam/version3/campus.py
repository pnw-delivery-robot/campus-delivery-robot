"""The campus of exam version 3: that of version 2, with one fault of its drawing mended. SIMULATION ONLY.

Version 2 drew a lifted slab as one straight board from its joint to 1.5 m further on, for the lidars and the curb sensors only. The wheels felt something else: the ground
plus every slab lifted there. The two part where the ground under a slab is not level (at the top of a kerb ramp the board stuck out over the slope, by up to 11 cm; at the foot it
lay under the slope) and where two slabs overlap (the sensors saw the higher one, the wheels climbed both). Here such a slab is drawn point by point on the ground that the wheels feel. A slab that lies alone on level
ground is drawn as before, to the last corner.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import campus_2
import numpy as np
from campus_2 import *  # noqa: F403 - everything else is version 2's, under its old name
from campus_2 import SLAB, Step

ALONG, ACROSS = .025, .05                              # m between the points at which such a slab is drawn
SAME = .001                                            # m: nearer than this the board of version 2 is right


@dataclass
class SlabOnTheGround(Step):
    campus: Campus | None = field(default=None, repr=False)

    def wedge(self, z: float):
        c, s = np.cos(self.heading), np.sin(self.heading)
        a = np.linspace(1e-6, SLAB - 1e-6, round(SLAB / ALONG) + 1)
        b = np.linspace(self.right + 1e-6, self.left - 1e-6, max(2, round((self.left - self.right) / ACROSS) + 1))
        along, across = np.meshgrid(a if self.height > 0 else -a, b, indexing="ij")
        x, y = self.x + along * c - across * s, self.y + along * s + across * c
        felt = self.campus.ground(x, y)
        if np.abs(z + self.over(x, y) - felt).max() < SAME:
            return super().wedge(z)
        # the surface, and a skirt round it down to just under the ground, which is the slab's face at the joint
        rows, cols = felt.shape
        n = np.arange(rows * cols).reshape(rows, cols)
        rim = np.concatenate([n[0], n[1:, -1], n[-1, -2::-1], n[-2:0:-1, 0]])
        under = self.campus.heights.at(x, y).ravel()[rim] - .01
        top = np.c_[x.ravel(), y.ravel(), felt.ravel()]
        low, i = rows * cols + np.arange(len(rim)), np.arange(len(rim))
        j = np.roll(i, -1)
        p, q, r, t = (part.ravel() for part in (n[:-1, :-1], n[1:, :-1], n[:-1, 1:], n[1:, 1:]))
        return (np.vstack([top, np.c_[top[rim, :2], under]]),
                np.vstack([np.c_[p, q, r], np.c_[q, t, r], np.c_[rim[i], rim[j], low[i]], np.c_[rim[j], low[j], low[i]]]))


class Campus(campus_2.Campus):
    def _step(self, q: dict) -> Step:
        return SlabOnTheGround(**vars(super()._step(q)), campus=self)
