"""Whole trips for the position program alone, ten times faster than real time. SIMULATION ONLY, and see README.md for what it leaves out.

It borrows the trip exam's campus, sensors, GPS, people and cart body, and runs the real position.py on them. In place of Nav2 and route_feed there
is a cart that steers along the route by the place it believes, and stands and calls a person by route_feed's rules about the position."""
from __future__ import annotations

import math
import sys
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import yaml

STEP, SPEED = 0.05, 0.48                               # s; m/s, a little under the service speed: people make it slow down
BEFORE_START = 12.0                                    # s that it stands and looks round first
TURNS = 5                                              # turns of the lidar in one cloud, as in position_node.py
LOST, LOST_FOR, LOST_M = 1.0, 2.0, 0.3                 # m off while sure, for so many s and m of driving: "lost without knowing it", the exam's rule
TOO_LONG, STOOD = 1200.0, 120.0                        # s of a whole trip; s without 0.3 m of progress


@dataclass
class Switches:
    """What position.launch.py and navigation.launch.py can turn on"""
    cars_out: bool = False
    witnesses: bool = False
    unsure_for: float = 30.0


@dataclass
class Result:
    end: str
    metres: float = 0.0
    seconds: float = 0.0
    worst_off: float = 0.0
    share_unsure: float = 0.0
    events: list = field(default_factory=list)


def use(exam: Path, repo: Path) -> None:
    """Call it first: `exam` is the trip exam's folder, `repo` the checkout whose position program is driven."""
    sys.path[:0] = [str(exam), str(repo / "cart_navigation"), str(repo / "cart_perception")]


def turned(angle: float) -> float:
    return (angle + math.pi) % (2 * math.pi) - math.pi


class Standing:
    """route_feed.py's rules about the position: when the cart stands, and when somebody is called"""

    def __init__(self, route, unsure_for: float):
        self.route, self.unsure_for = route, unsure_for
        self.s, self.end = 0.0, ""
        self.last: tuple | None = None
        self.jumped_at: float | None = None
        self.unsure_at: float | None = None
        self.sure_at: float | None = None

    def may_go(self, t: float, place: np.ndarray, sure: bool) -> bool:
        if self.end:
            return False
        if not sure:
            self.sure_at = None
            if self.unsure_at is None:
                self.unsure_at = t
            elif t - self.unsure_at > self.unsure_for:
                self.end = "called: not sure where the cart is"
            return False
        if self.unsure_at is not None:
            return self._sure_again(t, place)
        if self.last and math.dist(place[:2], self.last[1:]) > .5 + .8 * (t - self.last[0]):
            self.jumped_at = t if self.jumped_at is None else self.jumped_at
            if t - self.jumped_at > 2:
                self.end = "called: the position jumped"
            return False
        self.last, self.jumped_at = (t, *place[:2]), None
        self.s, _ = self.route.nearest(*place[:2], self.s, self.s + 1.5)
        return True

    def _sure_again(self, t: float, place: np.ndarray) -> bool:
        self.sure_at = t if self.sure_at is None else self.sure_at
        if t - self.sure_at <= 1.0:
            return False
        self.s, off = self.route.nearest(*place[:2], self.s - 3, self.s + 3)
        if off > 1.0:
            self.end = "called: the cart is not on the route"
        self.unsure_at = self.last = self.jumped_at = None
        return not self.end


class Drive:
    """One trip. trip: as exam/trip.py draws it; faults: [{"kind": "push" | "spin" | "gyro", "at_m", "seconds", ...}], see attacks.py"""

    def __init__(self, trip: dict, repo: Path, exam: Path, switches: Switches, faults: tuple | list = (), car_parks=None):
        from body import Body, Lip, Traits
        from campus import Campus
        from cart_navigation.car_parks import CarParks
        from cart_navigation.position import Position
        from cart_navigation.route import Route
        from cart_navigation.saved_map import SavedMap
        from gps import Gps
        from people import People
        from sensors import Sensors
        params = yaml.safe_load((repo / "params" / "cart.yaml").read_text(encoding="utf-8"))
        self.trip, self.campus, self.line = trip, Campus(trip), None
        self.line, foot, start = self.campus.line, params["footprint"], trip["start"]
        x, y, h = self.line.at(trip["from_m"])
        pose = (x + start["x_m"], y + start["y_m"], h + math.radians(start["turned_deg"]))
        self.body = Body(params, Traits(**trip["cart"]), [Lip(q.x, q.y, q.heading, q.height, q.left, q.right) for q in self.campus.steps], *pose)
        self.people = People(trip["people"], self.campus, (foot["x_min"], foot["x_max"], foot["half_width"]), pose)
        self.sensors, self.gps = Sensors(params, trip["sensors"], self.campus, self.people, trip["seed"]), Gps(trip["gps"], trip["seed"])
        self.mount, self.foot = [float(v) for v in params["sensors"]["lidar3d"]["pose"]], foot
        if switches.cars_out and car_parks is None:
            car_parks = CarParks.read(repo / "cart_navigation" / "config" / "car_parks.json")
        with np.load(exam / "saved_map.npz") as f:
            saved = SavedMap(f["points"], car_parks if switches.cars_out else None)
        antenna = params["sensors"]["gnss"]["antenna_pose"][0]
        self.position = Position(saved, (x, y, h), (.3, .3, math.radians(4)), antenna, self.mount[:3], switches.witnesses)
        marks = np.r_[np.arange(trip["from_m"], trip["to_m"] - .25, .5), trip["to_m"]]
        self.route = Route([self.line.at(s, trip["walk"]["map_off_m"])[:2] for s in marks])
        self.standing = Standing(self.route, switches.unsure_for)
        self.faults, self.begun = [dict(q) for q in faults], {}
        self.t, self.s, self.command = 0.0, trip["from_m"], (0.0, 0.0)
        self.odom: deque[tuple] = deque(maxlen=80)
        self.parts, self.clouds, self.tilt = [], [], (0.0, 0.0)
        self.result, self.gps_word, self.word = Result(""), "", ""
        self.off, self.sure = [], []
        self.wrong_s = self.wrong_m = 0.0
        self.progress = (0.0, 0.0)

    def run(self) -> Result:
        k = 0
        while not self.result.end:
            now, going = k * STEP, k * STEP >= BEFORE_START
            self.t = max(0.0, now - BEFORE_START)
            self._world(now, going)
            self._hear(k, now, going)
            self._note()
            if going:
                if k % 5 == 0:
                    self._steer()
                self._judge()
            k += 1
        r = self.result
        r.metres, r.seconds, r.worst_off = round(self.s, 1), round(self.t, 1), round(max(self.off, default=0.0), 2)
        r.share_unsure = round(1 - sum(self.sure) / max(len(self.sure), 1), 3)
        return r

    # ---- the world ---------------------------------------------------------------------------------------------------

    def _world(self, now: float, going: bool) -> None:
        self.body.step(now, self.command)
        self.body.jammed = None                        # a caster that hangs at a lip is another question
        for i, q in enumerate(self.faults if going else ()):
            if self.s >= q["at_m"]:
                self._fault(i, q)
        s, _ = self.line.nearest(self.body.x, self.body.y)
        if s < self.s + 3:
            self.s = max(self.s, s)
        if going:
            self.people.step((self.body.x, self.body.y, self.body.heading), self.s)
        self.sensors.stand(self.body.x, self.body.y, self.body.heading, self.body.leaning(), self.body.v, now)
        self.sensors.wheels_and_gyro(self.body.wheel_v, self.body.w)

    def _fault(self, i: int, q: dict) -> None:
        if i not in self.begun:
            self.begun[i] = self.t
            self._event("fault", q["kind"])
            if q["kind"] == "gyro":
                self.sensors.bias += math.radians(q["deg_s"])
        if self.t - self.begun[i] >= q["seconds"]:
            return
        c, s, steps = math.cos(self.body.heading), math.sin(self.body.heading), q["seconds"] / STEP
        if q["kind"] == "push":                        # over the ground, and the wheels hear nothing
            self.body.x += (c * q["ahead_m"] - s * q["left_m"]) / steps
            self.body.y += (s * q["ahead_m"] + c * q["left_m"]) / steps
        elif q["kind"] == "spin":                      # the wheels turn and the cart stays
            self.body.x -= self.body.v * STEP * c
            self.body.y -= self.body.v * STEP * s

    def _dead(self) -> set[str]:
        """The sensors that say nothing now"""
        out = set()
        for q in self.trip["sensors"]["dead"]:
            if self.s >= q["at_m"] and self.t > 0 and self.t - self.begun.setdefault(id(q), self.t) < q["seconds"]:
                out.add(q["sensor"])
        return out

    # ---- what the position program hears -----------------------------------------------------------------------------

    def _hear(self, k: int, now: float, going: bool) -> None:
        dead = self._dead()
        if "odom" not in dead:
            self._wheels(now)
        if k % 2:
            self.tilt = self.sensors.level()
        if k % 4 == 1:
            sensors = self.sensors
            fix = self.gps.fix(self.t, self.s if going else -1.0, sensors.at + sensors.rotation @ sensors.antenna, self.campus.cast)
            if fix is not None and "gps" not in dead:
                self.position.gps(fix[0], fix[1] < .1)
        self.parts.append(self.sensors.l2())
        if len(self.parts) == 4:
            if "l2" not in dead and len(self.odom) >= 5:
                self._one_turn(now)
            self.parts = []

    def _wheels(self, now: float) -> None:
        x, y, heading = self.sensors.odom
        if self.odom:
            t0, x0, y0, h0 = self.odom[-1]
            if now - t0 >= .5:
                self.odom.clear()
                self.clouds = []
                self.position.blind(now - t0)
            else:
                heading = h0 + turned(heading - h0)
                middle, dx, dy = (h0 + heading) / 2, x - x0, y - y0
                self.position.move(now - t0, dx * math.cos(middle) + dy * math.sin(middle), -dx * math.sin(middle) + dy * math.cos(middle), heading - h0)
        self.odom.append((now, x, y, heading))

    def _one_turn(self, now: float) -> None:
        """Puts one turn of the lidar with the last ones; five make a cloud, with the cart's own motion taken out."""
        from cart_perception.sweep3d import to_base
        points = np.vstack(self.parts)
        when = np.concatenate([np.full(len(q), now - (3 - i) * STEP) for i, q in enumerate(self.parts)])
        o = np.array(self.odom)
        self.clouds.append((to_base(points, self.mount), np.stack([np.interp(when, o[:, 0], o[:, i]) for i in (1, 2, 3)], -1)))
        if len(self.clouds) < TURNS:
            return
        x1, y1, h1 = o[-1, 1:]
        moved = []
        for p, at in self.clouds:
            c, s = np.cos(at[:, 2]), np.sin(at[:, 2])
            x, y = c * p[:, 0] - s * p[:, 1] + at[:, 0] - x1, s * p[:, 0] + c * p[:, 1] + at[:, 1] - y1
            moved.append(np.c_[math.cos(h1) * x + math.sin(h1) * y, -math.sin(h1) * x + math.cos(h1) * y, p[:, 2]])
        self.clouds = []
        self.position.cloud(np.vstack(moved), *self.tilt)

    # ---- driving and judging -----------------------------------------------------------------------------------------

    def _steer(self) -> None:
        go = self.standing.may_go(self.t, self.position.x[:3], self.word == "sure")
        if self.standing.end:
            self.result.end = self.standing.end
        x, y, heading = self.position.x[:3]
        ahead = self.standing.s + 1.0
        tx, ty = self.route.at(min(ahead, self.route.length))
        side = 0.0
        for q in self.campus.things:                   # round what is parked on the walk
            d = abs(q["s"] - (self.trip["from_m"] + self.standing.s + .7))
            if d < 2.5:
                side = (-1 if q["side_m"] > 0 else 1) * max(0., .75 - abs(q["side_m"])) * min(1., (2.5 - d) / 1.2)
        way = self.route.heading(ahead)
        turn = turned(math.atan2(ty + side * math.cos(way) - y, tx - side * math.sin(way) - x) - heading)
        speed = SPEED if go and not self._someone_in_front() else 0.0
        if abs(turn) > .5:
            speed *= .6
        self.command = (speed, float(np.clip(1.4 * turn, -.7, .7)) if speed else 0.0)
        if self.standing.s >= self.route.length - .4:
            self.result.end = "arrived"

    def _someone_in_front(self) -> bool:
        c, s = math.cos(self.body.heading), math.sin(self.body.heading)
        for p in self.people.all:
            dx, dy = p.x - self.body.x, p.y - self.body.y
            if p.here and p.kind != "beside" and 0 < dx * c + dy * s - self.foot["x_max"] < .8 and abs(dy * c - dx * s) < self.foot["half_width"] + .25:
                return True
        return False

    def _judge(self) -> None:
        off, sure = math.dist(self.position.x[:2], (self.body.x, self.body.y)), self.word == "sure"
        self.off.append(off)
        self.sure.append(sure)
        if off > LOST and sure:
            self.wrong_s, self.wrong_m = self.wrong_s + STEP, self.wrong_m + abs(self.body.v) * STEP
        else:
            self.wrong_s = self.wrong_m = 0.0
        if self.s > self.progress[0] + .3:
            self.progress = (self.s, self.t)
        if self.wrong_s >= LOST_FOR and self.wrong_m >= LOST_M:
            self.result.end = "LOST without knowing it"
        elif self.t - self.progress[1] > STOOD:
            self.result.end = "stood for two minutes"
        elif self.t > TOO_LONG:
            self.result.end = "too late"
        elif self.line.nearest(self.body.x, self.body.y)[1] > self.campus.width / 2 + .6:
            self.result.end = "left the walk"

    def _note(self) -> None:
        if self.gps.word != self.gps_word:
            self.gps_word = self.gps.word
            self._event("gps", self.gps_word)
        word = self.position.state()
        if word != self.word:
            self.word = word
            self._event("position", word)
        for _, *what in self.position.notes:
            self._event("note", *(str(q) for q in what))
        self.position.notes = []

    def _event(self, *what) -> None:
        off = math.dist(self.position.x[:2], (self.body.x, self.body.y))
        self.result.events.append((round(self.t, 1), round(self.s, 1), *what, round(off, 2)))
