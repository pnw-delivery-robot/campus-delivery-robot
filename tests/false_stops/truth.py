"""What is really there: written apart from the code under test, so that both cannot be wrong in the same way."""
from __future__ import annotations

import math

import numpy as np
from world import Thing, World


class Truth:
    """body: (x_min, x_max, half width) of the cart; tall: height of what drives along, 5 cm of air included"""

    def __init__(self, world: World, body: tuple[float, float, float], tall: float):
        self.w, self.body, self.tall = world, body, tall

    def seen_from(self, x: float, y: float, cart: tuple[float, float, float]) -> tuple[float, float]:
        dx, dy, c, s = x - cart[0], y - cart[1], math.cos(cart[2]), math.sin(cart[2])
        return dx * c + dy * s, -dx * s + dy * c

    def _outline(self, q: Thing, cart, t: float) -> np.ndarray:
        """Points on its outline, seen from the cart"""
        x, y = q.at(t)
        if q.r:
            a = np.arange(48) * math.pi / 24
            p = np.c_[q.r * np.cos(a), q.r * np.sin(a)]
        else:
            u, v = np.linspace(-q.a, q.a, max(2, math.ceil(q.a / .01))), np.linspace(-q.b, q.b, max(2, math.ceil(q.b / .01)))
            p = np.concatenate([np.c_[u, 0 * u - q.b], np.c_[u, 0 * u + q.b], np.c_[0 * v - q.a, v], np.c_[0 * v + q.a, v]])
            c, s = math.cos(q.yaw), math.sin(q.yaw)
            p = np.c_[p[:, 0] * c - p[:, 1] * s, p[:, 0] * s + p[:, 1] * c]
        px, py = self.seen_from(x + p[:, 0], y + p[:, 1], cart)
        return np.c_[px, py]

    def in_front(self, cart, t: float, beside: float) -> tuple[float, str]:
        """Free metres ahead of the bumper in a lane that is the cart's width and `beside` on each side, and what ends it"""
        best, name = math.inf, ""
        for q in self.w.scene.things:
            if q.z0 > self.tall:
                continue
            p = self._outline(q, cart, t)
            p = p[(np.abs(p[:, 1]) <= self.body[2] + beside) & (p[:, 0] > self.body[1])]
            if len(p) and p[:, 0].min() - self.body[1] < best:
                best, name = float(p[:, 0].min() - self.body[1]), q.who or "thing"
        return best, name

    def gap(self, cart, t: float) -> float:
        """Air between the cart's outline and the nearest thing that it could touch; 0 when they touch"""
        best = math.inf
        for q in self.w.scene.things:
            if q.z0 > self.tall - .05 or q.z1 < .02:
                continue
            p = self._outline(q, cart, t)
            dx, dy = np.maximum(np.maximum(self.body[0] - p[:, 0], p[:, 0] - self.body[1]), 0), np.maximum(np.abs(p[:, 1]) - self.body[2], 0)
            best = min(best, float(np.hypot(dx, dy).min()))
        return best

    def meets(self, cart, v: float, w: float, t: float, within: float, room: float) -> bool:
        """Would somebody who moves come within `room` of the cart in the next `within` seconds, both going on as they do now?"""
        movers = [q for q in self.w.scene.things if t >= q.starts and math.hypot(q.vx, q.vy) > .3 and q.z0 < self.tall]
        if not movers:
            return False
        now = [self._closest(q, cart, t) for q in movers]
        for k in range(1, int(within / .05) + 1):
            s = .05 * k
            then = (cart[0] + v * s * math.cos(cart[2] + w * s / 2), cart[1] + v * s * math.sin(cart[2] + w * s / 2), cart[2] + w * s)
            if any(self._closest(q, then, t + s) < (room if before > room else .02) for q, before in zip(movers, now)):
                return True
        return False

    def _closest(self, q: Thing, cart, t: float) -> float:
        x, y = self.seen_from(*q.at(t), cart)
        return math.hypot(max(self.body[0] - x, x - self.body[1], 0.0), max(abs(y) - self.body[2], 0.0)) - (q.r or math.hypot(q.a, q.b))

    def edge_ahead(self, cart, reach: float, deeper: float) -> float:
        """Metres from the bumper to the first place, in either wheel's track, where the ground falls by `deeper` within 5 cm; inf if none"""
        c, s = math.cos(cart[2]), math.sin(cart[2])
        for d in np.arange(-.2, reach, .02):
            for side in (-self.body[2], 0.0, self.body[2]):
                f = self.body[1] + d
                x, y = cart[0] + f * c - side * s, cart[1] + f * s + side * c
                if float(self.w.ground(x, y)) - float(self.w.ground(x + .05 * c, y + .05 * s)) > deeper:
                    return float(d)
        return math.inf

    def wheel_over(self, cart, wheels) -> float:
        """The lowest ground under a wheel, next to that under the start of the drive: how far a wheel has dropped"""
        c, s = math.cos(cart[2]), math.sin(cart[2])
        return min(float(self.w.ground(cart[0] + a * c - b * s, cart[1] + a * s + b * c)) for a, b in wheels)
