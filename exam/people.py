"""Everybody who moves on the walk: walkers, people who cross, groups that stand about, and the one who walks beside the cart. SIMULATION ONLY.

Nobody here walks into the cart on purpose: they step aside for it, or stop short of it and step aside after a moment. A person is two legs
and a trunk. They pass through each other, and through a post beside the walk. What this flatters: nobody runs, falls, pushes a pram or walks a
dog; those are left to the attacker's cases (cases/FORMAT.md).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from campus import Campus, direction

DT = 0.05
PARTS = ((.09, .06, .0, .8), (-.09, .06, .0, .8), (.0, .2, .8, 1.75))    # beside the middle, radius, from, to (m): two legs and a trunk
SEES = 16.0                                            # m, beyond this neither lidar gets anything back from a leg
PERSONAL = .12                                         # m, closer than this nobody steps on their own to the cart
NOTICED = 6.0                                          # m ahead of the bumper at which a group's waiting time begins
CLEAR = 0.5                                            # m from the cart at which somebody has got past it
PATIENCE = 2.0                                         # s someone stands before the cart until they step aside after all
HEMMED_IN = 3.0                                        # s of getting nowhere after which somebody goes round the cart, over the grass if need be
PAST = 2.5                                             # m beyond the cart, where they come back to their way
STROLL = 0.8                                           # m/s of a group that makes way
ASIDE = 0.9                                            # m/s, stepping sideways
ROOM = 1.0                                             # m from the middle of the cart to somebody who makes room for it
LOOP = 40.0                                            # m of walk added to the route: who leaves at one end comes back at the other
CORNER = 1.5                                           # m before and after a corner over which people turn
ROUND = tuple(math.radians(a) for a in (0, 25, -25, 50, -50, 80, -80, 110, -110))


@dataclass
class Person:
    kind: str                                          # walker, crosser, group, beside
    s: float = 0.0                                     # m along the route and
    side: float = 0.0                                  # m to the left of it: where they are (not kept for the one beside the cart)
    plan: dict = field(default_factory=dict)
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0                                     # the ground there
    waited: float = 0.0
    minds: bool = False                                # makes room for the cart, or goes round it
    here: bool = True
    round: tuple[float, float, int] | None = None      # goes round the cart: to where (s, side), and on which hand


class People:
    """outline: (x_min, x_max, half_width) of the cart"""

    def __init__(self, plan: dict, campus: Campus, outline: tuple[float, float, float], cart: tuple[float, float, float]):
        self.campus, self.line, self.outline, self.cart, self.t = campus, campus.line, outline, cart, 0.0
        self.edge = campus.width / 2
        s = np.arange(-LOOP, self.line.length + LOOP, .1)
        turning = np.unwrap([self.line.at(q)[2] for q in s])
        reach = int(CORNER / .1)
        smooth = np.convolve(np.pad(turning, reach, "edge"), np.ones(2 * reach + 1) / (2 * reach + 1), "valid")
        self.headings = s, smooth                      # a person beside the line does not jump at its corners
        self.all: list[Person] = [Person("walker", q["s"], q["side_m"], q) for q in plan["walkers"]]
        self.all += [Person("crosser", q["s"], -q["way"] * (self.edge + .9), q, here=False) for q in plan["crossers"]]
        self.all += [Person("group", q["s"], q["side_m"] + .62 * (k - (q["number"] - 1) / 2), {**q, "met": None}) for q in plan["groups"] for k in range(q["number"])]
        self.all.append(Person("beside", plan=plan["beside"]))
        self.all[-1].x, self.all[-1].y = np.array(cart[:2]) - 1.3 * direction(cart[2])
        for p in self.all[:-1]:
            p.x, p.y = self.spot(p.s, p.side)
        for p in self.all:
            p.z = float(campus.heights.at(p.x, p.y))

    def spot(self, s: float, side: float) -> tuple[float, float]:
        x, y, _ = self.line.at(s)
        h = float(np.interp(s, *self.headings))
        return x - side * math.sin(h), y + side * math.cos(h)

    # ---- moving
    def step(self, cart: tuple[float, float, float], s: float) -> None:
        """One tick of 0.05 s. cart: where it truly is; s: how far along the route it is"""
        self.cart, self.t = cart, self.t + DT
        _, side = self.line.side_of(*cart[:2])
        for p in self.all:
            old = p.x, p.y
            if p.kind == "beside":
                self._accompany(p)
            elif p.kind == "walker":
                self._walk(p, s, side)
            elif p.kind == "crosser":
                self._cross(p, s)
            else:
                self._stand(p, s)
            if old != (p.x, p.y):
                p.z = float(self.campus.heights.at(p.x, p.y))

    def _try(self, p: Person, steps: list[tuple[float, float]]) -> None:
        """Takes the first step (along, sideways) that does not bring them too close to the cart; else they stand."""
        now = self._gap_at(p.x, p.y)
        for n, (along, beside) in enumerate(steps):
            x, y = self.spot(p.s + along, p.side + beside)
            then = self._gap_at(x, y)
            if then > PERSONAL or then > now:
                p.s, p.side, p.x, p.y = p.s + along, p.side + beside, x, y
                p.waited = p.waited + DT if n else 0.0 if then > CLEAR else p.waited      # half a step now and then is not getting past
                return
        p.waited += DT

    def _walk(self, p: Person, s: float, side: float) -> None:
        q = p.plan
        if self._goes_round(p, s + PAST * q["way"], q["side_m"], (.5 * q["way"], 0.0)):
            return
        ahead = (s - p.s) * q["way"]                    # m until they are level with the cart
        p.minds = -2.0 < ahead < 4.0 and (p.minds or q["looks"] or p.waited > PATIENCE)
        want = q["side_m"]
        for thing in self.campus.things:
            if abs(thing["s"] - p.s) < 1.8:
                want = self._aside(want, thing["side_m"], .75)
        if p.minds:
            want = self._aside(want if abs(p.side - side) < .05 else p.side, side, ROOM)
        along, beside = q["way"] * q["speed"] * DT, float(np.clip(want - p.side, -ASIDE * DT, ASIDE * DT))
        self._try(p, [(along, beside), (0.0, beside), (-along, beside), (along, 0.0)] if beside else [(along, 0.0)])
        end = self.line.length + LOOP / 2
        if not -LOOP / 2 <= p.s <= end:                 # out at one end, in at the other
            p.s = -LOOP / 2 if q["way"] > 0 else end
            p.x, p.y = self.spot(p.s, p.side)

    def _goes_round(self, p: Person, s: float, side: float, on: tuple[float, float]) -> bool:
        """Whether they walk freely over the ground now, close along the cart's outline, to (s, side), and by `on` further if the cart stands there. At a
        corner of the walk no step along or across the route may lead past the cart; somebody on foot just walks round it."""
        now = self._gap_at(p.x, p.y)
        if p.round is None:
            if p.waited <= HEMMED_IN or now >= CLEAR:
                return False
            (gx, gy), (cx, cy, _) = self.spot(s, side), self.cart
            p.round = s, side, -1 if (gx - p.x) * (cy - p.y) - (gy - p.y) * (cx - p.x) > 0 else 1      # the cart stays on the other hand
        s, side, hand = p.round
        while self._gap_at(*self.spot(s, side)) < CLEAR:
            s, side = s + on[0], side + on[1]
        p.round, (gx, gy), step = (s, side, hand), self.spot(s, side), p.plan.get("speed", STROLL) * DT
        if math.hypot(gx - p.x, gy - p.y) <= step:
            p.s, p.side, p.x, p.y, p.waited, p.round = s, side, gx, gy, 0.0, None
            return True
        aim = math.atan2(gy - p.y, gx - p.x)
        for turn in range(0, 181, 15):
            a = aim + hand * math.radians(turn)
            x, y = p.x + step * math.cos(a), p.y + step * math.sin(a)
            then = self._gap_at(x, y)
            if then > PERSONAL or then > now:
                p.x, p.y = x, y
                break
        return True

    def _aside(self, mine: float, other: float, room: float) -> float:
        """A place `room` beside something, on the nearer side; up to 1 m off the walk if there is no room on it"""
        if abs(mine - other) >= room:
            return mine
        way = 1 if mine >= other else -1
        if abs(other + way * room) > self.edge + 1.0:
            way = -way
        return other + way * room

    def _cross(self, p: Person, s: float) -> None:
        q = p.plan
        if not p.here:
            if p.waited < 0 or s + self.outline[1] < q["s"] - q["ahead_m"]:
                return
            p.here = True
        step, way = q["speed"] * DT, q["way"]
        if self._goes_round(p, q["s"], way * (self.edge + .9), (0.0, .5 * way)):
            return
        p.minds = p.minds or p.waited > PATIENCE        # from then on round the front of a cart that stands in the way
        self._try(p, [(0.0, way * step), *([(step, 0.0), (step, -way * step)] if p.minds else [])])
        if p.side * q["way"] > self.edge + 5.0:
            p.here, p.waited = False, -1.0

    def _stand(self, p: Person, s: float) -> None:
        q = p.plan
        if q["met"] is None:
            q["met"] = self.t if q["s"] - s - self.outline[1] < NOTICED else None
        elif self.t - q["met"] > q["waits_s"] and abs(p.side) < self.edge + .8:
            way = math.copysign(1.0, p.side or 1.0)
            if not self._goes_round(p, p.s, way * (self.edge + .9), (0.0, .5 * way)):
                self._try(p, [(0.0, way * STROLL * DT)])

    def _accompany(self, p: Person) -> None:
        """Beside the cart, or behind it where there is no room: jih says that somebody always walks along."""
        q, (cx, cy, h) = p.plan, self.cart
        c, k = math.cos(h), math.sin(h)
        out = q["side"] * (self.outline[2] + .2 + q["room_m"])

        def spot(a: float, b: float) -> tuple[float, float]:
            return cx + a * c - b * k, cy + a * k + b * c

        room = all(self._free(p, *spot(q["ahead_m"] + a, out)) for a in (0.0, .5, 1.0))
        along, beside = (p.x - cx) * c + (p.y - cy) * k, -(p.x - cx) * k + (p.y - cy) * c
        if room and (along > -.6 or beside * q["side"] > .4):
            goal = spot(q["ahead_m"], out)
        elif room:
            goal = spot(-1.2, out)                       # out to the side first, then forward
        elif along > -.9:
            goal = spot(-1.2, math.copysign(max(abs(beside), .55), beside))
        else:
            goal = spot(-1.2, out * .3)
        far = math.hypot(goal[0] - p.x, goal[1] - p.y)
        step, aim, now = min(min(1.6, far / .6) * DT, far), math.atan2(goal[1] - p.y, goal[0] - p.x), self._gap_at(p.x, p.y)
        for turn in ROUND:
            x, y = p.x + step * math.cos(aim + turn), p.y + step * math.sin(aim + turn)
            then = self._gap_at(x, y)
            if then > PERSONAL or then > now:
                p.x, p.y = x, y
                return

    def _free(self, me: Person, x: float, y: float) -> bool:
        if self.line.nearest(x, y)[1] > self.edge + .3:
            return False
        if any(p is not me and p.here and abs(p.x - x) < .75 and math.hypot(p.x - x, p.y - y) < .75 for p in self.all):
            return False
        z = float(self.campus.heights.at(x, y))
        return float(self.campus.solid.distance(np.array([[x, y, z + .6]]))[0]) > .3

    # ---- the cart and they
    def _gap_at(self, x: float, y: float, cart: tuple[float, float, float] | None = None) -> float:
        """m of air between the cart's outline and a person who stands at (x, y); below 0: they touch"""
        cx, cy, h = cart or self.cart
        c, k, (x0, x1, half) = math.cos(h), math.sin(h), self.outline
        dx, dy = x - cx, y - cy
        if abs(dx) + abs(dy) > 6:
            return 9.0
        a, b = dx * c + dy * k, abs(-dx * k + dy * c) - half
        a = max(x0 - a, a - x1)
        return math.hypot(max(a, 0), max(b, 0)) + min(max(a, b), 0) - PARTS[2][1]

    def gaps(self, cart: tuple[float, float, float] | None = None) -> list[tuple[float, Person]]:
        """To everybody who is there, now or with the cart somewhere else"""
        return [(self._gap_at(p.x, p.y, cart), p) for p in self.all if p.here]

    def ahead(self) -> str:
        """What kind of person stands in the 3 m before the cart, if any"""
        cx, cy, h = self.cart
        for p in self.all:
            a, b = (p.x - cx) * math.cos(h) + (p.y - cy) * math.sin(h), -(p.x - cx) * math.sin(h) + (p.y - cy) * math.cos(h)
            if p.here and p.kind != "beside" and 0 < a - self.outline[1] < 3.0 and abs(b) < self.outline[2] + .4:
                return p.kind
        return ""

    def cast(self, origin: np.ndarray, rays: np.ndarray, reach: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """reach: what the rays hit without people -> what they hit with them, and which rays hit somebody"""
        r, hit_any = reach.copy(), np.zeros(len(rays), bool)
        flat = rays[:, 0]**2 + rays[:, 1]**2 + 1e-12
        for p in self.all:
            if not p.here or math.hypot(p.x - origin[0], p.y - origin[1]) > SEES:
                continue
            face = math.atan2(p.y - origin[1], p.x - origin[0]) + math.pi / 2          # legs side by side as the lidar sees them
            for beside, radius, low, high in PARTS:
                ox, oy = origin[0] - p.x - beside * math.cos(face), origin[1] - p.y - beside * math.sin(face)
                b = ox * rays[:, 0] + oy * rays[:, 1]
                root = b * b - flat * (ox * ox + oy * oy - radius * radius)
                t = np.where(root > 0, (-b - np.sqrt(np.maximum(root, 0))) / flat, np.inf)
                z = origin[2] + np.where(root > 0, t, 0) * rays[:, 2] - p.z
                hit = (t > .03) & (t < r) & (z > low) & (z < high)
                r, hit_any = np.where(hit, t, r), hit_any | hit
        return r, hit_any
