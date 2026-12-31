"""The made-up cart of tests/false_stops, driven at things on purpose: by gamepad, by keyboard or by itself, forward, in curves, on the spot and
backwards. The stop programs and the gamepad's rules are the cart's real ones. SIMULATION ONLY.

A hit is a drawn part of the cart in a thing at a height where both are, or a wheel over an edge. The rectangle that the stop programs take for the
cart is a little larger than the drawn parts, so `air` (to the rectangle) can be 0 without a hit.
"""
from __future__ import annotations

import importlib
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import sonar

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "false_stops"))
from rig import DT, Motion, Rig                        # noqa: E402 - found through the path above
from world import Noise, Scene, Thing                  # noqa: E402 - the same

# The curb sensors take the first 3 s to learn flat ground. The things are put down after that: a cart switched on right in front of a thing never
# finishes that and stays where it is, whoever drives, which would hide what the stop programs do.
PUT_DOWN, STARTED = 3.6, 5.0                           # s
# Who drives: the pad through the real hand.HandDrive, the keyboard and the autopilot straight into the safety monitor, as the command mux passes them on.
DRIVERS = ("pad, walking pace", "pad, full speed", "pad, inching", "keyboard", "keyboard, shift", "drives itself")


def parts(p: dict) -> list[tuple]:
    """The drawn cart as boxes and discs that turn with it: (name, x0, x1, y0, y1, z0, z1)"""
    f, b, m, w, a, c = p["body"]["frame"], p["body"]["bucket"], p["body"]["mast"], p["wheel"], p["anti_tip"], p["caster"]
    half, front, rear = p["footprint"]["half_width"], p["footprint"]["x_max"], p["footprint"]["x_min"]
    l2, reach = p["sensors"]["lidar3d"]["pose"], c["trail"] + c["radius"]
    out = [("frame", f["x_min"], f["x_max"], -f["y"] / 2, f["y"] / 2, f["z_min"], f["z_max"]), ("box", b["x_min"], b["x_max"], -b["y"] / 2, b["y"] / 2, b["z_min"], b["z_max"]),
           ("bumper", f["x_max"], front, -a["axle_y"] - .011, a["axle_y"] + .011, .05, .112), ("3D lidar", l2[0] - .02, l2[0] + .04, -.04, .04, f["z_max"], l2[2] + .045),
           ("rear mast", rear, m["x"], -.05, .05, f["z_max"], m["z_max"] + .025)]
    for s in (-1, 1):
        out.append(("tyre", -w["radius"], w["radius"], *sorted((s * (half - .036), s * half)), 0.0, 2 * w["radius"]))
        out.append(("caster", c["pin_x"] - reach, c["pin_x"] + reach, s * c["pin_y"] - .09, s * c["pin_y"] + .09, 0.0, f["z_min"]))
    return out


@dataclass
class Drive:
    metres: float = 0.0                                # how far the wheels rolled, either way
    swung: float = 0.0                                 # rad turned, either way
    hit: str = ""                                      # which part of the cart met the thing, or "wheel over an edge"
    speed: float = 0.0                                 # of that part when it did, m/s
    air: float = math.inf                              # least air between the cart's rectangle and a thing while the cart moved
    end_air: float = math.inf                          # the same when the drive ended
    t: float = 0.0                                     # s until the hit, or until the end
    words: dict = field(default_factory=dict)          # first word of the safety monitor -> s
    way: list = field(default_factory=list)            # (s, x, y, yaw, speed, turning, first word), four a second
    away: float = -1.0                                 # m, the farthest from where it was stuck; -1: it was not a drive about getting away
    slowest_near: float = 0.0                          # the fastest that any part moved with under 0.3 m of air


class Pushed(Rig):
    """A cart whose driver may ask for anything, not only for straight on"""

    def __init__(self, code: Path, p: dict, scene: Scene, noise: Noise, motion: Motion, seed: int, who: str, extra: dict | None = None):
        near = (extra or {}).get("near")                # {"layout": ..., "day": ..., "dead": [numbers]}: ultrasonic sensors, if the code under test knows them
        self.ears = sonar.Ears(near["layout"], near.get("day", "sheet"), seed) if near else None
        self.deaf = set(near.get("dead", ())) if near else set()
        extra = {k: dict(v) for k, v in (extra or {}).items() if k != "near"}
        if near:
            extra.setdefault("safety_monitor", {}).update(near_names=self.ears.names, near_poses=[float(q) for at in self.ears.at for q in at])
        super().__init__(code, p, scene, noise, motion, seed, extra)
        self.who, self.drawn, self.drive = who, parts(p), Drive()
        self.stuck_at = None                           # (x, y), set by a driver who wants to get away
        self.lost: tuple = ()                          # (topic, from, to): messages that never arrive, s since the start
        self.released = False                          # a driver sets it: the thumb is off the buttons too
        self.top = p["drivetrain"]["max_speed"], p["drivetrain"]["service_speed"]
        hand = importlib.import_module("cart_perception.hand")          # of the copy under test: Rig has just put it first on the path
        self.speeds = hand.speeds(p["drivetrain"])
        self.pad = hand.HandDrive(hand.Pad(**self.speeds)) if who.startswith("pad") else None

    # ---- the driver's wish -> what reaches the safety monitor
    @property
    def pace(self) -> float:
        """The speed that this driver asks for with the stick or the key held all the way"""
        return {"pad, walking pace": self.speeds["walk_speed"], "pad, full speed": self.speeds["full_speed"], "pad, inching": self.speeds["inch_speed"],
                "keyboard": self.speeds["walk_speed"], "keyboard, shift": self.speeds["full_speed"]}.get(self.who, self.top[1])

    def _ask(self, v: float, w: float, go: bool) -> None:
        msg = self.ts.Msg
        if not self.pad:
            self.w.publish("/cmd_vel_in", self.ts.Twist(v, w))
            return
        inch, full = self.who.endswith("inching"), self.who.endswith("full speed")
        turn = {"walking pace": .8, "full speed": 1.2, "inching": .4}[self.who[5:]]
        shake = lambda: float(self.g.normal(0, .003))  # noqa: E731 - a thumb is never still, and a pad that never changes is taken for dead
        buttons = [int(inch and go), 0, 0, 0, int(go and not inch), int(full and go), 0, 0, 0, 0, 0]
        axes = [max(-1.0, min(1.0, w / turn + shake() * go)), max(-1.0, min(1.0, v / self.pace + shake() * go)), 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        status = self.w.sent.get("/perception/safety")
        if status:
            self.pad.safety(status[-1].data, self.w.t)
        self.pad.joy(axes, buttons, 0.0, self.w.t)
        cmd, _, inching = self.pad.tick(self.w.t)
        self.w.publish("/drive/inch", msg(data=inching))
        if cmd is not None:
            self.w.publish("/cmd_vel_in", self.ts.Twist(*cmd))

    def _sense(self, tick: int, v: float, w: float) -> None:
        super()._sense(tick, v, w)
        if self.ears and (k := tick % len(self.ears.at)) not in self.deaf:       # one every 50 ms
            far = self.ears.ping(k, (self.x, self.y, self.yaw), self.world.scene.things, self.world.t) if self.t > 1.5 else .2       # first somebody holds a hand in front of each
            self._send("/near/ranges", self.t, range=far)
            for _, _, topic, m in self.mail:
                if topic == "/near/ranges" and not hasattr(m.header, "frame_id"):
                    m.header.frame_id = self.ears.names[k]

    def _send(self, topic, *a, **k):
        if not any(topic == name and begin <= self.t - STARTED < end for name, begin, end in self.lost):
            super()._send(topic, *a, **k)

    # ---- the body
    def _drive(self) -> tuple[float, float]:
        """As in Rig, but braking is braking in reverse too"""
        want = next(((v, w) for at, v, w in reversed(self.told) if at <= self.t - self.m.delay), (0.0, 0.0))
        rate = self.m.decel if abs(want[0]) < abs(self.v) or want[0] * self.v < 0 else self.m.accel
        self.v += max(-rate * DT, min(rate * DT, want[0] - self.v))
        self.turning += max(-2.0 * DT, min(2.0 * DT, want[1] - self.turning))
        middle = self.yaw + self.turning * DT / 2
        self.x, self.y, self.yaw = self.x + self.v * DT * math.cos(middle), self.y + self.v * DT * math.sin(middle), self.yaw + self.turning * DT
        self.drive.metres, self.drive.swung = self.drive.metres + abs(self.v) * DT, self.drive.swung + abs(self.turning) * DT
        return self.v, self.turning

    def _reach(self, name: str, x0: float, x1: float, high: float) -> tuple[float, float]:
        """How far a round wheel reaches forward and back at the height of a low thing"""
        r = (x1 - x0) / 2
        if name != "tyre" or high >= r:
            return x0, x1
        half = math.sqrt(max(0.0, r * r - (r - high) ** 2))
        return -half, half

    def touching(self) -> tuple[str, float]:
        """The drawn part that is in a thing now, and how fast that part moves"""
        cart, t = (self.x, self.y, self.yaw), self.world.t
        for q in self.world.scene.things:
            if q.z1 < .02:
                continue
            o = self.truth._outline(q, cart, t)
            for name, x0, x1, y0, y1, z0, z1 in self.drawn:
                if q.z0 >= z1 or q.z1 <= z0:
                    continue
                a, b = self._reach(name, x0, x1, q.z1)
                inside = (o[:, 0] > a) & (o[:, 0] < b) & (o[:, 1] > y0) & (o[:, 1] < y1)
                if inside.any():
                    px, py = o[inside].mean(0)
                    return f"{name} / {q.who or 'thing'}", math.hypot(self.v - self.turning * py, self.turning * px)
        if self.truth.wheel_over(cart, self.wheels) < -.05:
            return "wheel over an edge", abs(self.v) + abs(self.turning) * .3
        return "", 0.0

    def go(self, driver, seconds: float) -> Drive:
        """driver(rig, seconds since the start) -> (speed, yaw rate) that the person or the planner asks for"""
        tick, d, scene = 0, self.drive, self.world.scene
        things, scene.things = scene.things, []
        while self.t < seconds + STARTED:
            self.w.t, self.w.ros_t, self.t = self.w.t + DT, self.w.ros_t + DT, self.t + DT
            v, w = self._drive()
            since = self.t - STARTED
            if self.t >= PUT_DOWN and scene.things is not things:
                word = self.w.sent["/perception/safety"][-1].data
                if word.startswith("no-data"):          # a fault of this test: the cart would stand still and never hit anything
                    raise RuntimeError("a sensor of the made-up cart is silent on an empty walk: " + word)
                scene.things = things
            self.world.stand(self.x, self.y, self.yaw, v, max(0.0, since))
            for q in self.world.scene.things:
                if q.when_x is not None and q.starts == math.inf and d.metres >= q.when_x:
                    q.starts = self.world.t
            self._sense(tick, v, w)
            self._deliver()
            wish = driver(self, since) if since > 0 else (0.0, 0.0)
            self._ask(wish[0], wish[1], since > 0 and not self.released)
            for _, timer in self.w.timers:
                timer()
            cmd = self.w.sent["/cmd_vel"][-1]
            self.told.append((self.t, cmd.linear.x, cmd.angular.z))
            del self.told[:-40]
            for sent in self.w.sent.values():
                if len(sent) > 50:
                    del sent[:-5]
            if since > 0:
                self._watch(tick, v, w)
                if d.hit:
                    break
            tick += 1
        d.t = round(self.t - STARTED, 2)
        d.end_air = self.truth.gap((self.x, self.y, self.yaw), self.world.t)
        return d

    def _watch(self, tick: int, v: float, w: float) -> None:
        d, moves = self.drive, abs(v) > .002 or abs(w) > .005
        word = self.w.sent["/perception/safety"][-1].data.split()[0]
        d.words[word] = d.words.get(word, 0.0) + DT
        if tick % 5 == 0:
            d.way.append((round(self.t - STARTED, 2), round(self.x, 3), round(self.y, 3), round(self.yaw, 3), round(v, 2), round(w, 2), word))
        if self.stuck_at:
            d.away = max(d.away, math.dist(self.stuck_at, (self.x, self.y)))
        if moves:
            air = self.truth.gap((self.x, self.y, self.yaw), self.world.t)
            d.air = min(d.air, air)
            if air < .3:
                d.slowest_near = max(d.slowest_near, abs(v) + abs(w) * .4)
            d.hit, d.speed = self.touching()


def moved(things: list[Thing], x: float, y: float, yaw: float) -> list[Thing]:
    """Things drawn round (0, 0), put down at a place"""
    c, s = math.cos(yaw), math.sin(yaw)
    for q in things:
        q.x, q.y, q.yaw = x + q.x * c - q.y * s, y + q.x * s + q.y * c, q.yaw + yaw
        q.vx, q.vy = q.vx * c - q.vy * s, q.vx * s + q.vy * c
    return things


def pose_after(v: float, w: float, t: float) -> tuple[float, float, float]:
    a = w * t
    return (v * t, 0.0, 0.0) if abs(a) < 1e-9 else (v / w * math.sin(a), v / w * (1 - math.cos(a)), a)


def air_at_start(p: dict, things: list[Thing]) -> float:
    """Air between the standing cart's rectangle and the things before the drive"""
    f, best = p["footprint"], math.inf
    for q in things:
        a = np.arange(0, 2 * math.pi, .05)
        o = np.c_[q.r * np.cos(a), q.r * np.sin(a)] if q.r else np.array([(i * q.a, j * q.b) for i in np.linspace(-1, 1, 41) for j in np.linspace(-1, 1, 41)])
        c, s = math.cos(q.yaw), math.sin(q.yaw)
        x, y = q.x + o[:, 0] * c - o[:, 1] * s, q.y + o[:, 0] * s + o[:, 1] * c
        best = min(best, float(np.hypot(np.maximum(np.maximum(f["x_min"] - x, x - f["x_max"]), 0), np.maximum(np.abs(y) - f["half_width"], 0)).min()))
    return best
