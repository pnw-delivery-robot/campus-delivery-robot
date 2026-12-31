"""A made-up walk with things and people on it, and what the cart's stop sensors would say there. SIMULATION ONLY: nothing here was measured.

World frame: x along the walk, y to the left, z up. The ground is a height profile along x, or along a line turned by `skew` for an edge that
the cart meets at an angle. Things are boxes and upright cylinders. Poses, ranges and the cart's own outline come from params/cart.yaml.

What it flatters: no glass, no mirror pictures in puddles, no sun in the sensors, a thing sends back the same share of light from every side.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

SWEEPS, IN_SWEEP, PER_TURN = 78, 152, 1.0137           # half sweeps and points in one turn of the L2 (Unitree's SDK); each turn starts a little on
DARK_FAR = 6.0                                         # m, the C1 on black (maker's page)
SHAKE = math.radians(.25)                              # how far the cart nods and rolls at full speed. Assumed


def turn(roll: float, pitch: float, yaw: float) -> np.ndarray:      # copy on purpose: the exam is frozen and this test must run without it
    cr, sr, cp, sp, cy, sy = (f(a) for a in (roll, pitch, yaw) for f in (math.cos, math.sin))
    return np.array([[cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr], [sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr], [-sp, cp * sr, cp * cr]])


@dataclass
class Thing:
    """A cylinder (x, y, r) or a box (x, y, half length, half width, turned by yaw), from z0 to z1 over the ground under it."""
    x: float
    y: float
    z0: float
    z1: float
    r: float = 0.0
    a: float = 0.0
    b: float = 0.0
    yaw: float = 0.0
    lost: float = 0.0                                  # share of the light that does not come back: dark, wet or shiny things
    vx: float = 0.0
    vy: float = 0.0
    who: str = ""                                      # of a person: one name for the legs and the trunk
    swing: float = 0.0                                 # phase of a walking leg
    starts: float = 0.0                                # s from the start of the drive at which it begins to move
    when_x: float | None = None                        # or: when the cart has come this far, m

    def at(self, t: float) -> tuple[float, float]:
        t = max(0.0, t - self.starts)
        x, y = self.x + self.vx * t, self.y + self.vy * t
        speed = math.hypot(self.vx, self.vy)
        if self.swing and t and speed > .1:
            s = .22 * math.sin(self.swing + math.pi * speed / .7 * t)
            x, y = x + s * self.vx / speed, y + s * self.vy / speed
        return x, y


def person(x: float, y: float, vx: float = 0.0, vy: float = 0.0, who: str = "person", height: float = 1.75, lost: float = 0.0, when_x: float | None = None) -> list[Thing]:
    """Two legs that swing while they walk, and a trunk with a head"""
    h = math.atan2(vy, vx) if vx or vy else 0.0
    k = height / 1.75
    dx, dy = -.09 * k * math.sin(h), .09 * k * math.cos(h)
    same = dict(vx=vx, vy=vy, who=who, lost=lost, when_x=when_x, starts=0.0 if when_x is None else math.inf)
    return [Thing(x + dx, y + dy, 0.0, .8 * k, r=.06 * k, swing=.5, **same), Thing(x - dx, y - dy, 0.0, .8 * k, r=.06 * k, swing=.5 + math.pi, **same),
            Thing(x, y, .8 * k, height, r=.18 * k, **same)]


@dataclass
class Noise:
    l2: float = .012                                   # m, one sigma of the range
    c1: float = .010
    tof: float = .005
    tof_lost: float = .005                             # share of the curb sensors' readings that never come
    l2_lost: float = .03
    stray: float = 0.0                                 # share of the L2's points that hang in the air: flakes, dust, rain
    late: float = .05                                  # s from measuring to arriving, both lidars
    curb_late: float = .04                             # the same for the curb sensors and the wheels, which hang on the same small computer
    jitter: float = .01
    tilt: tuple[float, float] = (0.0, 0.0)             # rad, how far the L2's mount is off, roll and pitch; nobody tells the software
    c1_tilt: tuple[float, float] = (0.0, 0.0)
    texture: float = .001                              # m, roughness of the ground


@dataclass
class Scene:
    things: list[Thing] = field(default_factory=list)
    knots: tuple = ((-50.0, 0.0), (200.0, 0.0))        # (distance, height) of the ground
    skew: float = 0.0                                  # rad: the profile runs along a line turned by this much
    pit: tuple | None = None                           # (x0, x1, y0, y1, depth): a hole in the ground
    dark_below: float = 0.0                            # share of the curb sensors' looks at ground over 4 cm down that never come back
    lawn: float | None = 1.4                           # m from the middle to where the grass begins; None: paving everywhere


class World:
    def __init__(self, params: dict, scene: Scene, noise: Noise, seed: int):
        s, body = params["sensors"], params["body"]
        self.scene, self.n, self.g = scene, noise, np.random.default_rng([seed, 77])
        self.kx, self.kz = (np.array([k[i] for k in scene.knots], float) for i in (0, 1))
        self.l2_at, self.l2_turn = np.array(s["lidar3d"]["pose"][:3]), turn(*noise.tilt, 0.0) @ turn(*s["lidar3d"]["pose"][3:])
        self.l2_up = math.radians(s["lidar3d"]["elevation_min_deg"]), math.pi / 2
        self.c1_at, self.c1_turn = np.array(s["lidar"]["pose"][:3]), turn(*noise.c1_tilt, 0.0)
        self.tof_at = [np.array(p[:3]) for p in s["tof"]["poses"]]
        self.tof_out = [p[5] for p in s["tof"]["poses"]]         # rad, how far each looks to the left (negative: right)
        off = math.radians(s["tof"]["zone_offset_deg"])
        self.tof_down, self.tof_far = [s["tof"]["poses"][0][4] + off, s["tof"]["poses"][0][4] - off], s["tof"]["range_max"]
        frame, bucket, mast = body["frame"], body["bucket"], body["mast"]
        self.own = [(bucket["x_min"], bucket["x_max"], bucket["y"] / 2, bucket["z_min"], bucket["z_max"]),
                    (frame["x_min"], frame["x_max"], frame["y"] / 2, frame["z_min"], frame["z_max"]),
                    (mast["x"] - .01, mast["x"] + .01, .01, frame["z_min"], mast["z_max"])]
        self.upright = max(body["uprights_x"])         # the front pair, just behind the C1
        self.caster = params["caster"]["pin_x"] - params["caster"]["trail"]
        self.phase = self.g.uniform(0, 2 * math.pi)
        self.grain = self.g.standard_normal((97, 89))
        self.t, self.at, self.rotation = 0.0, np.zeros(3), np.eye(3)

    # ---- the ground
    def along(self, x, y):
        return x * math.cos(self.scene.skew) + y * math.sin(self.scene.skew)

    def ground(self, x, y):
        z = np.interp(self.along(x, y), self.kx, self.kz)
        if self.scene.pit:
            x0, x1, y0, y1, deep = self.scene.pit
            z = np.where((x > x0) & (x < x1) & (y > y0) & (y < y1), z - deep, z)
        return z

    def stand(self, x: float, y: float, yaw: float, v: float, t: float) -> None:
        c, s, b = math.cos(yaw), math.sin(yaw), self.caster
        front, back = float(self.ground(x, y)), float(self.ground(x + b * c, y + b * s))
        shake = SHAKE * min(1.0, abs(v) / .55)
        pitch = -math.atan2(front - back, -b) + shake * math.sin(11 * t + 1)
        self.t, self.at, self.rotation = t, np.array([x, y, front]), turn(shake * math.sin(9 * t), pitch, yaw)

    def _on_ground(self, o: np.ndarray, d: np.ndarray) -> np.ndarray:
        best, c, s = np.full(len(d), np.inf), math.cos(self.scene.skew), math.sin(self.scene.skew)
        o1, d1 = o[0] * c + o[1] * s, d[:, 0] * c + d[:, 1] * s
        near = (self.kx[1:] > o1 - 16) & (self.kx[:-1] < o1 + 16)
        for x0, x1, z0, z1 in zip(self.kx[:-1][near], self.kx[1:][near], self.kz[:-1][near], self.kz[1:][near]):
            m = (z1 - z0) / (x1 - x0)
            with np.errstate(divide="ignore", invalid="ignore"):
                t = -(o[2] - z0 - m * (o1 - x0)) / (d[:, 2] - m * d1)
            x = o1 + t * d1
            best = np.where((t > 0) & (x >= x0) & (x <= x1) & (t < best), t, best)
        if self.scene.pit:
            best = self._in_pit(o, d, best)
        return best

    def _in_pit(self, o: np.ndarray, d: np.ndarray, r: np.ndarray) -> np.ndarray:
        x0, x1, y0, y1, deep = self.scene.pit
        p = o + d * np.where(np.isfinite(r), r, 0)[:, None]
        into = np.isfinite(r) & (p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1)
        if into.any():
            with np.errstate(divide="ignore", invalid="ignore"):
                q = d[into]
                floor = r[into] - deep / q[:, 2]
                wall = np.minimum(np.where(q[:, 0] > 0, (x1 - o[0]) / q[:, 0], (x0 - o[0]) / q[:, 0]),
                                  np.where(q[:, 1] > 0, (y1 - o[1]) / q[:, 1], (y0 - o[1]) / q[:, 1]))
            r = r.copy()
            r[into] = np.fmin(floor, wall)
        return r

    # ---- rays
    def cast(self, o: np.ndarray, d: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """-> range, and the share of light that whatever was hit swallows"""
        best = self._on_ground(o, d)
        p = o + d * np.where(np.isfinite(best), best, 0)[:, None]
        rough = self.grain[np.floor(p[:, 0] * 50).astype(int) % 97, np.floor(p[:, 1] * 50).astype(int) % 89] * self.n.texture
        if self.scene.lawn is not None:
            rough = np.where(np.abs(p[:, 1]) > self.scene.lawn, .02 * np.abs(self.grain[np.floor(p[:, 0] * 50).astype(int) % 97, np.floor(p[:, 1] * 50).astype(int) % 89]), rough)
        best, lost = best - rough / np.maximum(-d[:, 2], .05) * (d[:, 2] < 0), np.zeros(len(d))
        for q in self.scene.things:
            r = self._on_thing(q, o, d)
            lost = np.where(r < best, q.lost, lost)
            best = np.minimum(best, r)
        return best, lost

    def _on_thing(self, q: Thing, o: np.ndarray, d: np.ndarray) -> np.ndarray:
        x, y = q.at(self.t)
        z = float(self.ground(x, y))
        z0, z1, ox, oy = q.z0 + z, q.z1 + z, o[0] - x, o[1] - y
        miss = np.full(len(d), np.inf)
        with np.errstate(divide="ignore", invalid="ignore"):
            if q.r:
                a, b, c = d[:, 0] ** 2 + d[:, 1] ** 2, ox * d[:, 0] + oy * d[:, 1], ox * ox + oy * oy - q.r ** 2
                root = b * b - a * c
                side = (-b - np.sqrt(np.maximum(root, 0))) / a
                h = o[2] + side * d[:, 2]
                out = np.where((root > 0) & (side > 0) & (h > z0) & (h < z1), side, miss)
                for cap in (z0, z1):
                    t = (cap - o[2]) / d[:, 2]
                    out = np.where((t > 0) & (t < out) & ((ox + t * d[:, 0]) ** 2 + (oy + t * d[:, 1]) ** 2 < q.r ** 2), t, out)
                return out
            c, s = math.cos(q.yaw), math.sin(q.yaw)
            e = np.stack([d[:, 0] * c + d[:, 1] * s, -d[:, 0] * s + d[:, 1] * c, d[:, 2]], 1)
            f = np.array([ox * c + oy * s, -ox * s + oy * c, o[2]])
            low, high = np.array([-q.a, -q.b, z0]), np.array([q.a, q.b, z1])
            t0, t1 = (low - f) / e, (high - f) / e
            near, far = np.fmin(t0, t1).max(1), np.fmax(t0, t1).min(1)
            return np.where((far >= near) & (near > 0), near, miss)

    # ---- the sensors
    def l2(self, parts: int) -> np.ndarray:
        """The points of one part of a turn, in the sensor's frame"""
        sweeps = SWEEPS // parts
        k = np.arange(sweeps * IN_SWEEP)
        around, up = self.phase + 2 * math.pi * PER_TURN * k / (SWEEPS * IN_SWEEP), np.tile(np.linspace(*self.l2_up, IN_SWEEP), sweeps)
        self.phase += 2 * math.pi * PER_TURN * sweeps / SWEEPS
        own = np.c_[np.cos(up) * np.cos(around), np.cos(up) * np.sin(around), np.sin(up)]
        rays = own @ self.l2_turn.T
        r, lost = self.cast(self.at + self.rotation @ self.l2_at, rays @ self.rotation.T)
        r = np.where(self._cart_in_the_way(rays) < r, np.inf, r) + self.g.normal(size=len(r)) * self.n.l2
        if self.n.stray:
            r = np.where(self.g.random(len(r)) < self.n.stray, np.minimum(r, .25 + self.g.exponential(1.0, len(r))), r)
        good = (r > .15) & (r < 15.0) & (self.g.random(len(r)) > np.maximum(self.n.l2_lost, lost))
        return (own[good] * r[good, None]).astype("<f4")

    def _cart_in_the_way(self, rays: np.ndarray) -> np.ndarray:
        best = np.full(len(rays), np.inf)
        for x0, x1, half, z0, z1 in self.own:
            with np.errstate(divide="ignore", invalid="ignore"):
                a, b = (np.array([x0, -half, z0]) - self.l2_at) / rays, (np.array([x1, half, z1]) - self.l2_at) / rays
            low, high = np.fmin(a, b).max(1), np.fmax(a, b).min(1)
            best = np.where((high >= low) & (low > 1e-3), np.minimum(best, low), best)
        return best

    def c1(self) -> np.ndarray:
        """500 ranges round the cart from -180 degrees on; behind it stand the cart's own uprights and what is between them"""
        a = -math.pi + np.arange(500) * math.radians(.72)
        rays = np.c_[np.cos(a), np.sin(a), 0 * a] @ self.c1_turn.T
        r, lost = self.cast(self.at + self.rotation @ self.c1_at, rays @ self.rotation.T)
        r = np.where(self.g.random(500) < lost, np.inf, r)
        with np.errstate(divide="ignore"):
            upright = (self.upright - self.c1_at[0]) / rays[:, 0]
        r = np.where((upright > 0) & (np.abs(upright * rays[:, 1]) < self.own[1][2]), np.minimum(r, upright), r) + self.g.normal(size=500) * self.n.c1
        return np.where(r < np.where(lost > .3, DARK_FAR, 10.0), r, np.inf)

    def tof(self) -> list[list[float]]:
        """[near, far] for the left and the right curb sensor"""
        out = []
        down = np.array(self.tof_down)
        for at, out_by in zip(self.tof_at, self.tof_out):
            rays = np.c_[np.cos(down) * math.cos(out_by), np.cos(down) * math.sin(out_by), -np.sin(down)] @ self.rotation.T
            r, _ = self.cast(self.at + self.rotation @ at, rays)
            low = (self.at + self.rotation @ at)[2] + r * (rays @ [0, 0, 1]) < self.at[2] - .04
            r = np.where(self.g.random(2) < np.where(low, max(self.n.tof_lost, self.scene.dark_below), self.n.tof_lost), np.inf, r + self.g.normal(size=2) * self.n.tof)
            out.append([float(q) if q < self.tof_far else math.inf for q in r])
        return out
