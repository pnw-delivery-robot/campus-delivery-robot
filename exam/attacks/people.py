"""The people of exam version 3, and with them dogs, children, runners, e-scooters and a crowd between two classes. SIMULATION ONLY.

Nobody here walks into the cart either: like everybody in the exam they stop 12 cm short of it. What counts is the cart that drives on into them.
"""
from __future__ import annotations

import math

import numpy as np
import people_3
from people_3 import *  # noqa: F403 - everything else is version 3's, under its old name
from people_3 import DT, SEES, Person

LOOP = people_3.LOOP
USUAL = people_3.PARTS[2][1]                           # m, the radius of a person in version 3


def upright(size: float) -> list[tuple]:
    return [(.0, .09 * size, .06 * size, .0, .8 * size), (.0, -.09 * size, .06 * size, .0, .8 * size), (.0, .0, .2 * size, .8 * size, 1.75 * size)]


def on_fours(length: float, half: float, belly: float, back: float, head: float) -> list[tuple]:
    """Upright round posts in a row, which is a rough body but has its true length, width and height"""
    row = [(a, 0.0, half, belly, back) for a in np.linspace(-length / 2 + half, length / 2 - half, 4)]
    legs = [(a * (length / 2 - half), b * half * .7, .015, 0.0, belly) for a in (-1, 1) for b in (-1, 1)]
    return [*row, *legs, (length / 2 + .04, 0.0, .05, back - .08, head)]


# forward, to the left, radius, from, to (m). Sizes are ordinary ones, not measured
SHAPES = {"dog": on_fours(.40, .07, .10, .22, .28), "big dog": on_fours(.70, .11, .28, .55, .70), "crawling child": on_fours(.50, .09, .08, .28, .29),
          "child": upright(.65), "adult": upright(1.0), "e-scooter": [(.0, .0, .17, .16, 1.75), (.45, .0, .03, .0, 1.1)]}
WIDE = {"dog": .07, "big dog": .11, "crawling child": .09, "child": .13, "adult": .20, "e-scooter": .17}


class People(people_3.People):
    def __init__(self, plan: dict, campus, outline, cart):
        attack, g = campus.attack, np.random.default_rng([campus.seed, 41])
        for q in attack["crowds"]:
            number, edge = round(q["per_100_m"] * (campus.line.length + LOOP) / 100), campus.width / 2 - .3
            plan = {**plan, "walkers": plan["walkers"] + [
                {"s": float(g.uniform(-LOOP / 2, campus.line.length + LOOP / 2)), "way": int(g.choice([-1, 1])), "side_m": float(g.uniform(-edge, edge)),
                 "speed": float(g.triangular(.9, 1.3, 1.7)), "looks": bool(g.random() < q["look"])} for _ in range(number)]}
        super().__init__(plan, campus, outline, cart)
        self.wide = USUAL                              # m, the radius of whoever is looked at now
        self.movers = []
        for q in attack["movers"]:
            low, high = q["ahead_m"] if isinstance(q["ahead_m"], list) else (q["ahead_m"],) * 2      # two numbers: drawn by the seed
            p = Person(q["kind"], q["s"], -q["way"] * q["from_side_m"], {**q, "ahead_m": float(g.uniform(low, high))}, here=False)
            p.x, p.y = self.spot(p.s, p.side)
            p.z = float(campus.heights.at(p.x, p.y))
            self.movers.append(p)
        self.faces = {id(p): self._towards_the_line(p) for p in self.movers}
        self.ordinary = list(self.all)
        self.all = self.ordinary + self.movers

    def _towards_the_line(self, p: Person) -> float:
        x, y = self.spot(p.s, 0.0)
        return math.atan2(y - p.y, x - p.x)

    def _gap_at(self, x, y, cart=None):
        return super()._gap_at(x, y, cart) + USUAL - self.wide

    def step(self, cart, s):
        self.all = self.ordinary
        super().step(cart, s)
        self.all = self.ordinary + self.movers
        for p in self.movers:
            old, self.wide = (p.x, p.y), WIDE[p.kind]
            self._cross(p, s)
            if old != (p.x, p.y):
                p.z = float(self.campus.heights.at(p.x, p.y))
        self.wide = USUAL

    def gaps(self, cart=None):
        out = []
        for p in self.all:
            if p.here:
                self.wide = WIDE.get(p.kind, USUAL)
                out.append((self._gap_at(p.x, p.y, cart), p))
        self.wide = USUAL
        return out

    def cast(self, origin, rays, reach):
        self.all = self.ordinary
        r, hit_any = super().cast(origin, rays, reach)
        self.all = self.ordinary + self.movers
        flat = rays[:, 0]**2 + rays[:, 1]**2 + 1e-12
        for p in self.movers:
            if not p.here or math.hypot(p.x - origin[0], p.y - origin[1]) > SEES:
                continue
            c, k = math.cos(self.faces[id(p)]), math.sin(self.faces[id(p)])
            for ahead, left, radius, low, high in SHAPES[p.kind]:
                ox, oy = origin[0] - p.x - ahead * c + left * k, origin[1] - p.y - ahead * k - left * c
                b = ox * rays[:, 0] + oy * rays[:, 1]
                root = b * b - flat * (ox * ox + oy * oy - radius * radius)
                t = np.where(root > 0, (-b - np.sqrt(np.maximum(root, 0))) / flat, np.inf)
                with np.errstate(divide="ignore", invalid="ignore"):      # and its back, which a lidar above it looks down on
                    lid = (p.z + high - origin[2]) / rays[:, 2]
                    inside = (ox + lid * rays[:, 0])**2 + (oy + lid * rays[:, 1])**2 < radius * radius
                for far, good in ((t, None), (lid, inside)):
                    z = origin[2] + np.where(np.isfinite(far), far, 0) * rays[:, 2] - p.z
                    hit = (far > .03) & (far < r) & ((z > low) & (z < high) if good is None else good)
                    r, hit_any = np.where(hit, far, r), hit_any | hit
        return r, hit_any


__all__ = ["DT", "People", "Person"]
