"""The sensors of exam version 3 when they lie instead of falling silent, and a ground with leaves, trodden snow or water on it. SIMULATION ONLY.

The cover is seen and not felt: wheels and casters press through it. Its shape, and that water swallows all light, are guesses.
"""
from __future__ import annotations

import math

import numpy as np
import sensors_3
from scipy.ndimage import gaussian_filter
from sensors_3 import *  # noqa: F403 - everything else is version 3's, under its old name
from sensors_3 import IN_SWEEP, PER_TURN, SWEEPS

CELL, WATER = .025, -1.0                               # m; what a cell of the cover says where there is water
OPEN = np.radians(np.linspace(-7.5, 7.5, 7))           # the 15 degrees of one zone of a curb sensor
ENOUGH = .25                                           # of a zone's light has to come back


class Cover:
    """Heights of what lies on the ground, on a grid in the map"""

    def __init__(self, campus, attack: dict, seed: int):
        line, g = campus.line, np.random.default_rng([seed, 42])
        ends = [(q["from_m"], q["to_m"]) for q in attack["covers"]] + [(q["s"], q["s"] + q["length_m"]) for q in attack["puddles"]]
        spots = np.array([line.at(s)[:2] for a, b in ends for s in np.arange(a, b + .1, .1)])
        self.corner = spots.min(0) - 3
        shape = np.ceil((spots.max(0) + 3 - self.corner) / CELL).astype(int)
        if shape.prod() > 3e7:
            raise ValueError("a cover this long would not fit in memory: take a shorter piece of the route")
        x, y = (self.corner[i] + (np.arange(shape[i]) + .5) * CELL for i in (0, 1))
        px, py = (q.ravel() for q in np.meshgrid(x, y, indexing="ij"))
        off, i = line.tree.query(np.c_[px, py], distance_upper_bound=3.0)
        near = np.isfinite(off)
        s = np.full(len(off), -1.0)
        s[near] = line.s[i[near]]
        self.h = np.zeros(shape, np.float32)
        for q in attack["covers"]:
            def soft(size: float) -> np.ndarray:
                rough = gaussian_filter(g.standard_normal(shape).astype(np.float32), size / CELL)
                return rough / rough.std()
            lies = np.ones(shape) if q["share"] >= 1 else (lambda p: np.clip((p - np.quantile(p, 1 - q["share"])) / .5 + .5, 0, 1))(soft(2 * q["size_m"]))
            there = ((s >= q["from_m"]) & (s < q["to_m"])).reshape(shape)
            self.h = np.where(there, np.maximum(0, lies * (q["thick_m"] + q["lumps_m"] * soft(q["size_m"] / 2.35))), self.h)
        for q in attack["puddles"]:
            k = np.flatnonzero((s >= q["s"]) & (s < q["s"] + q["length_m"]))
            if q["side"] != "all":
                left = np.array([line.side_of(px[n], py[n])[1] > 0 for n in k])
                k = k[left == (q["side"] == "left")]
            self.h.ravel()[k] = WATER

    def at(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        i, j = np.floor((x - self.corner[0]) / CELL).astype(int), np.floor((y - self.corner[1]) / CELL).astype(int)
        good = (i >= 0) & (j >= 0) & (i < self.h.shape[0]) & (j < self.h.shape[1])
        return np.where(good, self.h[np.where(good, i, 0), np.where(good, j, 0)], 0.0)


class Sensors(sensors_3.Sensors):
    """on: the faults that are at work now, by name; drive.py says so"""

    def __init__(self, params: dict, plan: dict, campus, people, seed: int):
        super().__init__(params, plan, campus, people, seed)
        attack = campus.attack
        self.on: dict[str, dict] = {}
        self.kept: dict[str, object] = {}
        self.cover = Cover(campus, attack, seed) if attack["covers"] or attack["puddles"] else None
        a, b = (q.ravel() for q in np.meshgrid(OPEN, OPEN, indexing="ij"))
        self.patch = a, b

    def _keeps(self, name: str, fresh):
        """What a sensor says that goes on repeating its last word"""
        if name not in self.on:
            self.kept.pop(name, None)
            return fresh
        return self.kept.setdefault(name, fresh)

    def _cast(self, mount, rays):
        r, leaves = super()._cast(mount, rays)
        if self.cover is None:
            return r, leaves
        origin, world = self.at + self.rotation @ mount, rays @ self.rotation.T
        k = np.flatnonzero(np.isfinite(r) & (world[:, 2] < -.02) & (r < 8))
        p = origin + world[k] * r[k, None]
        k = k[np.abs(p[:, 2] - self.campus.ground(p[:, 0], p[:, 1])) < .01]      # what met the ground and not a person or a thing
        if len(k):
            far, down = r[k], -world[k, 2]
            p = origin + world[k] * far[:, None]
            wet = self.cover.at(p[:, 0], p[:, 1]) == WATER
            for _ in range(3):                         # back along the ray to the top of what lies there
                p = origin + world[k] * far[:, None]
                above = self.cover.at(p[:, 0], p[:, 1]) - (p[:, 2] - self.campus.ground(p[:, 0], p[:, 1]))
                far = far - np.where(above > 0, np.minimum(above / np.maximum(down, .04), .4) * .8, 0.0)
            r = r.copy()
            r[k] = np.where(wet, np.inf, np.maximum(far, .03))
        return r, leaves

    def l2(self, parts: int = 4):
        if "l2 stands" in self.on:                     # the slow axis stands still: every point lies in one upright plane through it
            n = SWEEPS // parts * IN_SWEEP
            self.kept.setdefault("angle", self.phase)
            up = np.tile(np.linspace(*self.l2_up, IN_SWEEP), SWEEPS // parts)
            a = self.kept["angle"]
            own = np.c_[np.cos(up) * math.cos(a), np.cos(up) * math.sin(a), np.sin(up)]
            r, leaves = self._cast(self.l2_at, own @ self.l2_turn.T)
            hidden = self.on_cart[np.arange(n) % IN_SWEEP, round(a * 360 / math.pi) % 720] < r
            r = np.where(hidden, np.inf, r) + self.g.normal(size=n) * self.plan["l2_noise"]
            good = (r > .15) & (r < self.l2_far) & (self.g.random(n) > np.where(leaves, sensors_3.LOST_IN_LEAVES, sensors_3.LOST))
            return (own[good] * r[good, None]).astype("<f4")
        fresh = super().l2(parts)
        if "l2 repeats" not in self.on:
            self.kept["turn"] = [*self.kept.get("turn", []), fresh][-parts:]
            self.kept["next"] = 0
            return fresh
        self.kept["next"] += 1                         # the last whole turn, again and again, with new time stamps
        return self.kept["turn"][(self.kept["next"] - 1) % len(self.kept["turn"])]

    def c1(self):
        r = self._keeps("c1 repeats", super().c1())
        q = self.on.get("c1 blind")
        if q:
            a = np.degrees(-math.pi + np.arange(500) * self.c1_step)
            r = np.where((a >= q["from_deg"]) & (a <= q["to_deg"]), np.inf, r)
        return r

    def tof(self):
        if self.cover is None:
            return super().tof()
        out, (along, across) = [], self.patch             # with something uneven below, a zone looks over its 15 degrees and not along one ray
        for i, at in enumerate(self.tof_at):
            two = []
            for down in self.tof_down[2 * i:2 * i + 2]:
                r, _ = self._cast(at, np.c_[np.cos(down + along) * np.cos(across), np.sin(across), -np.sin(down + along) * np.cos(across)])
                good = r < self.tof_far
                far = float((1 / r[good]).sum() / (1 / r[good]**2).sum()) if good.mean() >= ENOUGH else math.inf
                two.append(far + self.g.normal() * self.plan["tof_noise"])
            out.append(two)
        return out

    def wheels_and_gyro(self, wheel_v: float, true_w: float):
        return super().wheels_and_gyro(wheel_v, self._keeps("gyro stuck", true_w))


__all__ = ["PER_TURN", "Cover", "Sensors"]
