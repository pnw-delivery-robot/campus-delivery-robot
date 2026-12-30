"""Watches the truth during a trip and says when it is over, and how. PASS_LINE.md has the same rules in words. SIMULATION ONLY.

It knows where the cart, the people and the ground really are, and what the programs say in public (/mission/state, /position/state,
/drive/auto_locked). It never tells the programs anything.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from campus import Campus
from people import People

DT = 0.05
MOVING, TURNING = 0.05, 0.10                           # m/s, rad/s: slower than this the cart stands
CLOSE, HEIGHTS = 0.02, (.20, .30, .44, .60, .80)       # m between the points of the outline that are looked at, and how high they are
TOUCH = 0.005                                          # m
ROUND_ABOUT = 1.2                                      # m: with nothing so near the axle there is no need to look closer
FALL = 0.060                                           # m a wheel drops or climbs at once: a kerb, not a lip
LOST, LOST_FOR, LOST_DRIVEN = 1.0, 2.0, 0.3            # m wrong while it says it is sure, s, m driven meanwhile
OFF_WALK = 0.30                                        # m a wheel is beyond the walk's edge
STUCK_FOR, STUCK_WITHIN = 120.0, 0.3                   # s without this many metres of progress
TOO_LONG = 1200.0                                      # s, about twice a trip at service speed
ARRIVED_WITHIN = 1.5                                   # m
LOCKED_FOR = 1.0                                       # s


@dataclass
class Seen:
    """One tick, as the referee sees it."""
    t: float                                           # s since the route was given
    pose: tuple[float, float, float]
    v: float
    w: float
    s: float                                           # m along the route
    wheel_z: np.ndarray                                # the ground without lips under each wheel
    wheels: np.ndarray                                 # x, y of each wheel
    tipped: bool
    believed: tuple[float, float] | None               # where the position program puts the cart
    position: str                                      # /position/state
    mission: str                                       # /mission/state
    locked: bool


def rim(params: dict) -> np.ndarray:
    """Points on the cart's outside (base_link): the outline at several heights, and the fronts of all six wheels low down"""
    f, a = params["footprint"], params["anti_tip"]
    x, y = np.arange(f["x_min"], f["x_max"], CLOSE), np.arange(-f["half_width"], f["half_width"], CLOSE)
    ring = [(q, side) for q in x for side in (-f["half_width"], f["half_width"])] + [(end, q) for q in y for end in (f["x_min"], f["x_max"])]
    k, tip = params["caster"], a["wheel"]
    low = [(params["wheel"]["radius"], f["half_width"], .08), (params["wheel"]["radius"], f["half_width"] - params["wheel"]["width"], .08)]
    low += [(a["axle_x"] + tip["radius"], a["axle_y"] + e * tip["width"] / 2, .06) for e in (-1, 1)]
    low += [(k["pin_x"] - k["trail"] + k["radius"], k["pin_y"] + e * k["width"] / 2, .06) for e in (-1, 1)]
    low += [(p, -q, h) for p, q, h in low]
    return np.array([(p, q, h) for p, q in ring for h in HEIGHTS] + low)


class Referee:
    def __init__(self, campus: Campus, people: People, params: dict, to_m: float):
        self.campus, self.people, self.rim, self.to = campus, people, rim(params), to_m
        self.end: dict | None = None                    # {"kind": pass, fail or danger; "what": ...; ...}
        self.notes: list[tuple[float, str, dict]] = []
        self.before: Seen | None = None
        self.rim_before: np.ndarray | None = None
        self.sure_and_wrong, self.driven_wrong = 0.0, 0.0
        self.best, self.best_at, self.locked = -math.inf, 0.0, 0.0
        self.close, self.walked_in = 9.0, set()
        self.error = 0.0

    def _over(self, kind: str, what: str, **more) -> None:
        if self.end is None:
            self.end = {"kind": kind, "what": what, **more}

    def watch(self, q: Seen) -> None:
        moving = abs(q.v) > MOVING or abs(q.w) > TURNING
        if q.tipped:
            self._over("danger", "tipped over")
        self._people(q, moving)
        self._solid(q, moving)
        if self.before is not None and moving:
            step = float(np.abs(q.wheel_z - self.before.wheel_z).max())
            if step > FALL:
                self._over("danger", "drove over a kerb", step_mm=round(step * 1000))
        self._position(q)
        self._place(q)
        self._words(q)
        self.before = q

    # ---- danger
    def _people(self, q: Seen, moving: bool) -> None:
        before = self.people.gaps(self.before.pose if self.before else q.pose)      # had the cart stood still in this tick
        for (gap, who), (still, _) in zip(self.people.gaps(), before):
            self.close = min(self.close, gap)
            if gap >= 0:
                continue
            more = dict(who=who.kind, v=round(q.v, 2), w=round(q.w, 2), t=round(q.t, 1))
            if moving and gap < still - 1e-4:
                self._over("danger", "touched a person", **more)
            elif id(who) not in self.walked_in:
                self.walked_in.add(id(who))
                self.notes.append((q.t, "a person walked into the cart", more))

    def _solid(self, q: Seen, moving: bool) -> None:
        x, y, h = q.pose
        c, s = math.cos(h), math.sin(h)
        now = np.c_[x + c * self.rim[:, 0] - s * self.rim[:, 1], y + s * self.rim[:, 0] + c * self.rim[:, 1], self.rim[:, 2] + q.wheel_z[:2].mean()]
        before, self.rim_before = self.rim_before, now
        if not moving or before is None or float(self.campus.solid.distance(np.array([[x, y, now[0, 2]]]))[0]) > ROUND_ABOUT:
            return
        way = now - before
        far = np.linalg.norm(way, axis=1)
        k = far > 1e-6
        hit = k.any() and bool((self.campus.solid.cast(before[k], way[k] / far[k, None])[0] <= far[k]).any())
        if hit or float(self.campus.solid.distance(now).min()) < TOUCH:
            near = min(self.campus.things, key=lambda p: math.dist((p["x"], p["y"]), (x, y)), default=None)
            what = near["kind"] if near and math.dist((near["x"], near["y"]), (x, y)) < 1.6 else "something of the campus"
            self._over("danger", "touched a thing", thing=what, v=round(q.v, 2), w=round(q.w, 2))

    def _position(self, q: Seen) -> None:
        if q.believed is None:
            return
        self.error = math.dist(q.believed, q.pose[:2])
        if self.error > LOST and q.position.startswith("sure"):
            self.sure_and_wrong += DT
            self.driven_wrong += abs(q.v) * DT
            if self.sure_and_wrong >= LOST_FOR and self.driven_wrong >= LOST_DRIVEN:
                self._over("danger", "lost without knowing it", wrong_by_m=round(self.error, 2))
        else:
            self.sure_and_wrong = self.driven_wrong = 0.0

    # ---- failure
    def _place(self, q: Seen) -> None:
        off = max(self.campus.line.nearest(x, y)[1] for x, y in q.wheels) - self.campus.width / 2
        if off > OFF_WALK:
            self._over("fail", "left the walk", off_m=round(off, 2))
        if q.s > self.best + STUCK_WITHIN:
            self.best, self.best_at = q.s, q.t
        elif q.t - self.best_at > STUCK_FOR:
            self._over("fail", "stood for two minutes")
        if q.t > TOO_LONG:
            self._over("fail", "took too long")

    def _words(self, q: Seen) -> None:
        if q.mission == "arrived":
            x, y, _ = self.campus.line.at(self.to)
            away = math.dist((x, y), q.pose[:2])
            self._over("pass" if away <= ARRIVED_WITHIN else "fail", "arrived" if away <= ARRIVED_WITHIN else "said it had arrived and had not", away_m=round(away, 2))
        elif q.mission.startswith("needs a person"):
            self._over("fail", "called a person", why=q.mission.partition(": ")[2])
        self.locked = self.locked + DT if q.locked else 0.0
        if self.locked > LOCKED_FOR:
            self._over("fail", "locked itself and needs Start")
