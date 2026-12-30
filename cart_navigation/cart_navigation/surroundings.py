"""How far the cart really moved, by what stands round it now. ROS-free, tested in test/test_surroundings.py.

Today's parked cars say nothing about where the cart is on the campus, because they are not those of the saved map. But they stand still while
the cart drives past, so they show whether the wheels are right. Each cloud is laid onto what the last clouds saw. It is a map of the last few
metres, in the frame of the wheels, and it is thrown away behind the cart."""
from __future__ import annotations

import math

import numpy as np
from scipy.spatial import cKDTree

from cart_navigation import cloud_match as cm

KEPT, FAR = 12, 16.0                                   # clouds that make up the map; m round the cart
ENOUGH = 60                                            # upright points without which a cloud says nothing
FITS = 0.45                                            # share of them that must lie on the map
SLIP, STEP = 0.06, 0.08                                # a correction can be this share of the way since the last cloud, and this many m
CLEAR, SOME, PLENTY, WIDE = 0.7, 120, 250, 8.0         # so good a fit of so many points, spread over so many m, is believed against the wheels: near by, far off
MOVED, LAST = 0.25, 9                                  # m off over so many clouds: the cart was pushed, or its wheels spin
TIED = .15                                             # m: a fit that is looser than this in some direction ties the cart down to nothing there
AGREE = .12                                            # m that wheels and surroundings may part over the last clouds, about 4 m
BEFORE = np.diag([.2**2, .2**2, math.radians(1.)**2, 1e-12, 1e-12])


class Seen:
    """The last clouds as cloud_match wants a map: points, the way they face, a tree"""

    def __init__(self, points: np.ndarray, normals: np.ndarray):
        self.points, self.normals, self.tree = points, normals, cKDTree(points)


def _all_round(points: np.ndarray, enough: int) -> bool:
    """Do they stand on all sides? A few people who walk along do not, and they alone must not say that the wheels are wrong."""
    return len(points) >= enough and bool(np.ptp(points[:, :2], axis=0).min() >= WIDE)


class Surroundings:
    def __init__(self):
        self.at = np.zeros(3)                          # x, y, heading by what stands round the cart, from the start
        self.wheels: np.ndarray | None = None          # the wheels' own place at the last cloud
        self.driven = 0.0
        self.clouds: list[tuple[np.ndarray, np.ndarray]] = []
        self.path: list[tuple[float, np.ndarray, np.ndarray, float]] = []               # (when, place by the surroundings, by the wheels, m driven)
        self.loose = math.inf                          # m: standard deviation of the last fit, in its worst direction
        self.held_since: float | None = None           # s: every cloud since then fitted, and tied the cart down in every direction
        self.agree = False                             # over the last clouds the cart moved as its wheels say
        self.heard_at = self.moved_at = -math.inf      # s: the last cloud; and when the cart last moved otherwise than its wheels say

    def place(self, wheels: np.ndarray) -> np.ndarray:
        """x, y, heading now: the last cloud's place, and the wheels since"""
        if self.wheels is None:
            return self.at.copy()
        d, turn = wheels - self.wheels, self.at[2] - self.wheels[2]
        c, s = math.cos(turn), math.sin(turn)
        return self.at + [c * d[0] - s * d[1], s * d[0] + c * d[1], d[2]]

    def cloud(self, t: float, points: np.ndarray, facing: np.ndarray, wheels: np.ndarray, driven: float) -> None:
        """points: upright ones in the levelled frame of the cart, and the direction each faces; wheels: place by wheels and gyro alone"""
        now, way = self.place(wheels), driven - self.driven
        self.wheels, self.driven, self.heard_at = wheels.copy(), driven, t
        fits = False
        if len(points) >= ENOUGH and self.clouds:
            seen, here = Seen(*(np.vstack(q) for q in zip(*self.clouds))), np.r_[now, 1., 0.]
            m = cm.match(seen, points, here, BEFORE, 0.0)
            fits = m.fit > FITS and cm.distance(m.state, now) < SLIP * way + STEP or m.fit > CLEAR and _all_round(points, SOME)
            if not fits and self.held_since is not None and _all_round(points, PLENTY):            # was the cart pushed?
                m = max(m, *cm.look_round(seen, points, here, BEFORE, 0.0, 1.4, 4., 1.5), key=lambda q: q.fit)
                fits = m.fit > CLEAR
            if fits:
                now, self.loose = m.state[:3], math.sqrt(np.linalg.eigvalsh(m.cov[:2, :2])[1])
        self.at = now
        if not fits:
            self.clouds = []
        if not fits or self.loose > TIED:              # beside one long wall any place along it fits: that says nothing about the wheels
            self.held_since = None
        elif self.held_since is None:
            self.held_since = t
        self._compare_with_wheels(t, _all_round(points, SOME))
        if len(points) >= ENOUGH:
            c, s = math.cos(now[2]), math.sin(now[2])
            faces = np.c_[c * facing[:, 0] - s * facing[:, 1], s * facing[:, 0] + c * facing[:, 1]]
            near = np.hypot(points[:, 0], points[:, 1]) < FAR
            self.clouds = [*self.clouds, (cm.on_map(points, now, 0.0)[near], faces[near])][-KEPT:]

    def _compare_with_wheels(self, t: float, believed: bool) -> None:
        """Over the last clouds that fitted: did the cart move as its wheels say?"""
        self.path = [*self.path, (t, self.at.copy(), self.wheels.copy(), self.driven)][-LAST:] if self.held_since is not None else []
        self.agree = False
        if len(self.path) < 4:
            return
        _, at, wheels, driven = self.path[0]
        ways = []
        for now, then in ((self.at, at), (self.wheels, wheels)):
            c, s, d = math.cos(then[2]), math.sin(then[2]), now - then
            ways.append((c * d[0] + s * d[1], -s * d[0] + c * d[1]))
        apart = math.dist(*ways)
        self.agree = apart < AGREE
        if believed and apart > MOVED + SLIP * (self.driven - driven):
            self.moved_at, self.path = t, self.path[-1:]
