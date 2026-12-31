"""What stands right round the cart, and how far it may go on without touching it. ROS-free, numpy only, tested in test/test_around.py.

The corridor checks (core.corridor_min_distance, sweep3d.sweep_clearance) look straight ahead. This file is for the rest: curves, turning on the spot
and backing. Three parts:
    near_things     one 3D cloud -> what stands over the ground round the cart, and where the ground falls away
    Surroundings    the newest of that, and what the cart has seen but cannot see any more, because it is behind it now. Needs /odom
    time_to_touch   how long the cart can go on at (v, w) before its outline comes to within a margin of one of those points
    slow_down       the share of the speed at which it can still stop in that time
Frames: base_link, x forward, y left, z up from the plane the wheels stand on. All numbers are PROVISIONAL: chosen, not tried on hardware.
"""
from __future__ import annotations

import math

import numpy as np

from cart_perception import core
from cart_perception.sweep3d import RAMP_SLOPE_MAX

CELL, X0, X1, Y1 = 0.10, -0.80, 1.70, 1.25             # m: the grid round the cart
NX, NY = round((X1 - X0) / CELL), round(2 * Y1 / CELL)
FINE = 0.03                                            # m: points closer together than this are passed on as one


def outline_gap(x: np.ndarray, y: np.ndarray, outline) -> np.ndarray:
    """Distance from points to a rectangle (x_min, x_max, half_width). core.outline_gap for whole arrays, but negative inside, so that a point that is
    in already can still come deeper"""
    dx, dy = np.maximum(outline[0] - x, x - outline[1]), np.abs(y) - outline[2]
    return np.hypot(np.maximum(dx, 0.0), np.maximum(dy, 0.0)) + np.minimum(np.maximum(dx, dy), 0.0)


def _middle_of_nine(a: np.ndarray) -> np.ndarray:
    """The median of each cell and its eight neighbours, of those that are known (not nan)"""
    q = np.pad(a, 1, constant_values=np.nan)
    nine = np.sort(np.stack([q[1 + i:1 + i + a.shape[0], 1 + j:1 + j + a.shape[1]] for i in (-1, 0, 1) for j in (-1, 0, 1)]), axis=0)     # nan last
    known = np.isfinite(nine).sum(0)
    return np.where(known > 0, np.take_along_axis(nine, np.maximum((known - 1) // 2, 0)[None], 0)[0], np.nan)


def near_things(pts: np.ndarray, body, top: float, h_min: float = 0.08, min_points: int = 3, drop: float = 0.08,
                slope: float = RAMP_SLOPE_MAX) -> tuple[np.ndarray, np.ndarray]:
    """One cloud in base_link -> (things (n, 2), drops (m, 2)): places over which something stands, and places where the ground is gone.

    The ground at a cell is the middle of the low points of the nine cells there, but it may differ from the wheels' plane by no more than a ramp
    does from the cart to that cell; so a wall cannot become its own ground. A thing: `min_points` points in one cell more than h_min over that
    ground. A drop: nearly all points of a cell more than `drop` below what a ramp could reach."""
    pts = pts[(pts[:, 0] > X0) & (pts[:, 0] < X1) & (np.abs(pts[:, 1]) < Y1) & (pts[:, 2] <= top)]
    pts = pts[outline_gap(pts[:, 0], pts[:, 1], body) > 0.03]                        # the cart itself
    if not len(pts):
        return np.zeros((0, 2)), np.zeros((0, 2))
    key = np.floor((pts[:, 0] - X0) / CELL).astype(int) * NY + np.floor((pts[:, 1] + Y1) / CELL).astype(int)
    order = np.lexsort((pts[:, 2], key))
    pts, key = pts[order], key[order]
    cells, start, count = np.unique(key, return_index=True, return_counts=True)
    away = outline_gap(X0 + (cells // NY + .5) * CELL, -Y1 + (cells % NY + .5) * CELL, body)
    low = np.full(NX * NY, np.nan)
    some = count >= 2
    low[cells[some]] = pts[start[some] + (0.3 * count[some]).astype(int), 2]
    ground = _middle_of_nine(low.reshape(NX, NY)).ravel()[cells]
    ground = np.clip(np.where(np.isfinite(ground), ground, slope * away), -slope * away, slope * away)
    where = np.repeat(np.arange(len(cells)), count)
    high = pts[:, 2] > ground[where] + h_min
    dense = np.bincount(where[high], minlength=len(cells)) >= min_points
    things = pts[high & dense[where], :2]
    nearly_highest = pts[start + (0.8 * (count - 1)).astype(int), 2]
    gone = (count >= 4) & (nearly_highest < -(drop + slope * away))
    centres = np.stack([X0 + (cells[gone] // NY + .5) * CELL, -Y1 + (cells[gone] % NY + .5) * CELL], 1)
    return np.unique(np.round(things / FINE), axis=0) * FINE, centres


def turned(p: np.ndarray, pose, back: bool = False) -> np.ndarray:
    """(n, 2) points: base_link -> the fixed frame in which the cart stands at pose (x, y, yaw), or back"""
    c, s = math.cos(pose[2]), math.sin(pose[2])
    if back:
        return (p - np.array(pose[:2])) @ np.array([[c, -s], [s, c]])
    return p @ np.array([[c, s], [-s, c]]) + np.array(pose[:2])


class Surroundings:
    """Points round the cart that count now. Places in the fixed frame of /odom, so they stay where they are while the cart moves.

    Remembered is only what stood still for `still` seconds before it left the view, so that people who walk by leave nothing behind. It is
    forgotten when a lidar looks at the place again and sees nothing there, or when the cart has driven `forget_after` metres since (the wheels'
    count drifts). It is not forgotten by time: a wall does not walk off."""

    DOUBT, DRIFT = 0.02, 0.04                           # m about a remembered place: the lidar's few points on it, and the wheels' count for each metre since
    PAUSE = 1.5                                         # s that a place may be missed by the lidars in between; the 3D one hits a small thing now and then

    def __init__(self, reach: float = 1.6, still: float = 1.0, forget_after: float = 6.0):
        self.reach, self.still, self.forget_after = reach, still, forget_after
        self.now_3d = {"thing": np.zeros((0, 2)), "drop": np.zeros((0, 2))}          # of the newest cloud, in the fixed frame
        self.kept: dict[tuple, list] = {}               # (kind, place) -> [first seen, last seen, metres driven at the last look, looks, by the 3D lidar?]
        self.driven, self.last_pose = 0.0, None

    def clear(self) -> None:
        self.__init__(self.reach, self.still, self.forget_after)

    def _moved_to(self, pose) -> None:
        if self.last_pose is not None:
            self.driven += math.dist(pose[:2], self.last_pose[:2])
        self.last_pose = pose

    def look(self, kind: str, p: np.ndarray, pose, t: float, from_3d: bool) -> None:
        """What a lidar saw at time t from pose: p in base_link"""
        self._moved_to(pose)
        fixed = turned(p[np.hypot(p[:, 0], p[:, 1]) < self.reach], pose)
        if from_3d:
            self.now_3d[kind] = fixed
        for place in {(i, j) for i, j in np.round(fixed / FINE).astype(int).tolist()}:
            old = self.kept.get((kind, *place))
            if old is None or t - old[1] > self.PAUSE:  # new, or gone in between: somebody else's foot
                self.kept[(kind, *place)] = [t, t, self.driven, 1, from_3d]
            else:
                old[1:] = [t, self.driven, old[3] + 1, from_3d or old[4]]

    def _rows(self) -> np.ndarray:
        """x, y, first seen, last seen, metres driven then, looks, by 3D"""
        return np.array([(k[1] * FINE, k[2] * FINE, *q) for k, q in self.kept.items()], float).reshape(-1, 7)

    def _still(self, rows: np.ndarray) -> np.ndarray:
        return (rows[:, 3] - rows[:, 2] >= self.still) & (rows[:, 5] >= 3)

    def forget(self, pose, t: float, seen_free) -> None:
        """seen_free(x, y, by_3d) of base_link points -> does that lidar look at the place now, and past it?"""
        rows = self._rows()
        p, old, by_3d = turned(rows[:, :2], pose, back=True), t - rows[:, 3], rows[:, 6] > 0
        gone = (old > np.where(by_3d, self.PAUSE, .5)) & seen_free(p[:, 0], p[:, 1], by_3d)
        gone |= (self.driven - rows[:, 4] > self.forget_after) | (old > self.PAUSE) & ~self._still(rows)     # or it moved, or was noise
        for key in [k for k, away in zip(self.kept, gone) if away]:
            del self.kept[key]

    def newest(self, kind: str, pose) -> np.ndarray:
        """What the 3D lidar saw in its newest cloud, in base_link of now"""
        return turned(self.now_3d[kind], pose, back=True)

    def remembered(self, kind: str, pose, t: float) -> tuple[np.ndarray, np.ndarray]:
        """What nobody sees any more, in base_link of now, and the doubt about each place in metres"""
        rows = self._rows()[[k[0] == kind for k in self.kept]] if self.kept else np.zeros((0, 7))
        rows = rows[(t - rows[:, 3] > .3) & self._still(rows)]
        return turned(rows[:, :2], pose, back=True), self.DOUBT + self.DRIFT * (self.driven - rows[:, 4])


class Echoes:
    """The ultrasonic sensors at the back and the sides. They tell how far the nearest thing in their cone is, not where in the cone; so it is taken
    to stand all along that arc, until a later echo from elsewhere shows a part of the arc empty.

    What stands low or hangs high leaves the cone as the cart comes closer. So when the echo of a thing is lost, its place is only free if the
    cart stands where it still heard it, or is farther from it than then. While the echo lasts and comes closer, the rest of the older arcs is free.

    An echo counts when two of a sensor's last three agree: rain and other sounds are heard once. No echo is not a promise: thin poles, and cloth
    far to the side, answer badly. So the echoes can stop the cart, and never clear what a lidar saw."""

    AGREE, SLACK, STEP = 0.08, 0.05, 0.04               # m
    FRESH = 0.6                                         # s: a sensor that said nothing for longer is taken for broken

    def __init__(self, mounts: dict[str, tuple[float, float, float]], half_angle: float = math.radians(30), use: float = 0.70, forget_after: float = 1.5,
                 forget_s: float = 30.0):
        self.mounts, self.half_angle, self.use = mounts, half_angle, use             # use: farther than this the ground answers too
        self.forget_after, self.forget_s = forget_after, forget_s
        self.last = {name: [] for name in mounts}       # the newest three (range, time)
        self.track = dict.fromkeys(mounts, math.inf)    # how far off the thing was that it heard last
        self.kept = np.zeros((0, 6))                    # x, y in the fixed frame, when heard, metres driven then, how far off it was, which sensor

    def listening(self, t: float) -> bool:
        """Do all sensors that look back say something? False: nobody looks behind the cart"""
        back = [name for name, at in self.mounts.items() if abs(at[2]) > math.radians(135)]
        return bool(back) and all(self.last[name] and t - self.last[name][-1][1] <= self.FRESH for name in back)

    def hear(self, name: str, far: float, pose, t: float, driven: float) -> None:
        """far: metres, inf for no echo. pose: of the cart in the fixed frame when it was heard"""
        if name not in self.mounts:
            return
        heard = self.last[name] = [q for q in [*self.last[name][-2:], (far, t)] if t - q[1] <= self.FRESH]
        if pose is None:
            self.kept = self.kept[:0]                   # without /odom nobody knows where a kept place is now
        if pose is None or len(heard) < 2:
            return
        near = self._agreed(name)
        if near is None:
            return
        x, y, yaw = self.mounts[name]
        ear, number = np.array([x, y]), list(self.mounts).index(name)
        if len(self.kept):
            p = turned(self.kept[:, :2], pose, back=True) - ear
            r, off = np.hypot(p[:, 0], p[:, 1]), np.abs(np.angle(np.exp(1j * (np.arctan2(p[:, 1], p[:, 0]) - yaw))))
            empty = (off < self.half_angle + 0.02) & (r > 0.10) & (r < near - self.SLACK)       # closer than 10 cm: it may be too near to be heard
            if near > self.track[name] + self.AGREE:                                 # it lost the thing that it heard, or never heard one
                own = self.kept[:, 5] == number
                left = (own & (driven - self.kept[:, 3] < 0.005)).any()              # heard from this very spot, and not any more: it went away
                empty = own if left else empty & (r > self.kept[:, 4])
                self.track[name] = math.inf if left else self.track[name]
            self.kept = self.kept[~empty & (t - self.kept[:, 2] < self.forget_s) & (driven - self.kept[:, 3] < self.forget_after)]
        if near <= self.use:
            self.track[name] = near
            arc = turned(self._arc(name, near), pose)
            heard = np.concatenate([np.c_[arc, np.tile([t, driven, near, number], (len(arc), 1))], self.kept])
            self.kept = heard[np.unique(np.round(heard[:, :2] / FINE), axis=0, return_index=True)[1]]        # of each place the newest

    def _agreed(self, name: str) -> float | None:
        """The nearest range that two of the newest three agree on"""
        far = [q[0] for q in self.last[name]]
        return min((min(a, b) for i, a in enumerate(far) for b in far[i + 1:] if a == b or abs(a - b) <= self.AGREE), default=None)

    def _arc(self, name: str, near: float) -> np.ndarray:
        x, y, yaw = self.mounts[name]
        a = yaw + np.linspace(-1, 1, 2 * math.ceil(near * self.half_angle / self.STEP) + 1) * self.half_angle
        return np.array([x, y]) + near * np.c_[np.cos(a), np.sin(a)]

    def places(self, pose, t: float, only_now: bool = False) -> np.ndarray:
        """Where something may stand, in base_link of now. only_now, and always without /odom: just what is heard at this moment"""
        if pose is not None and not only_now:
            return turned(self.kept[:, :2], pose, back=True)
        near = {name: self._agreed(name) for name, q in self.last.items() if q and t - q[-1][1] <= self.FRESH}
        return np.concatenate([np.zeros((0, 2)), *[self._arc(name, r) for name, r in near.items() if r is not None and r <= self.use]])


def time_to_touch(p: np.ndarray, v: float, w: float, outline, margin, horizon: float, straight_is_watched: bool,
                  room_behind: float = 0.0) -> float:
    """Seconds until the outline, driven at (v, w), comes to within `margin` (one number, or one for each point) of one of the points; inf if not
    within `horizon`.

    Only what the drive brings closer counts: a point that is inside the margin already blocks the way towards it and no other. straight_is_watched:
    what driving straight on would touch as well is left out, because the corridor checks stop for it. room_behind: so much more is kept free behind."""
    corner = math.hypot(max(-outline[0], outline[1]), outline[2])
    speed = abs(v) + abs(w) * corner
    if not len(p) or speed < 1e-6:
        return math.inf
    now = outline_gap(p[:, 0], p[:, 1], outline)
    near = now <= margin + room_behind + speed * horizon
    p, now, margin = p[near], now[near], np.broadcast_to(margin, now.shape)[near]
    if not len(p):
        return math.inf
    longer = (outline[0] - room_behind, *outline[1:])
    t = np.linspace(0.0, horizon, max(2, math.ceil(horizon * speed / 0.012)) + 1)[1:]
    a = w * t
    cx, cy = (v * t, 0.0 * t) if abs(w) < 1e-6 else (v / w * np.sin(a), v / w * (1 - np.cos(a)))
    dx, dy, c, s = p[:, 0] - cx[:, None], p[:, 1] - cy[:, None], np.cos(a)[:, None], np.sin(a)[:, None]
    x, y = dx * c + dy * s, dy * c - dx * s                                         # (time, point): where the points are, seen from the cart then
    gap = outline_gap(x, y, outline)
    touches = (outline_gap(x, y, longer) < margin) & (gap < now - 0.005) | (gap < 0.01) & (gap < now - 0.001)
    if straight_is_watched:
        touches &= gap < outline_gap(p[:, 0] - (v * t)[:, None], np.broadcast_to(p[:, 1], gap.shape), outline).min(0) - 0.001
    hit = touches.any(1)
    return float(t[np.argmax(hit)] - t[0]) if hit.any() else math.inf               # the last moment at which it does not touch yet


def slow_down(touch: float, speed: float, wait: float, decel: float) -> float:
    """The share (0 to 1) of the asked speed at which the cart still comes to a stand within `touch` seconds of driving on as asked: it goes on for
    `wait` seconds and then brakes. speed: of its fastest corner, m/s"""
    if touch == math.inf:
        return 1.0
    a = speed / (2 * decel)
    return min(1.0, (math.sqrt(wait * wait + 4 * a * touch) - wait) / (2 * a)) if a > 1e-9 else 1.0


def way_name(v: float, w: float) -> str:
    return "left" if w > 0 else "right" if w < 0 else "back" if v < 0 else "ahead"


class Guard:
    """Slows the cart down as it comes close to something in a curve, on the spot or backwards, and stops it before it touches.

    It only takes speed away. A stop holds for the way that was refused, until that way has been free for `resume_after` seconds; every other way
    out stays open. What is only remembered stops the cart too. The way out, should that memory be wrong: let go, then hold the inch button and
    drive again; then only what the sensors see now counts, at `blind_speed` at most."""

    LEAST = 0.15                                        # less of the asked speed than this is a stop
    SHAKE = 0.03                                        # m/s backwards that is a thumb on a stick, and no backing: a turn on the spot needs no room behind
    FRESH = 0.6                                         # s: what a lidar saw longer ago is not "now". The monitor stops by itself when one goes silent

    def __init__(self, outline, decel: float, react: float, margin: float, back_room: float, resume_after: float, blind_speed: float = 0.15,
                 near: dict | None = None, blind_back: float = 0.30):
        self.outline, self.decel, self.react, self.margin = outline, 0.6 * decel, react, margin     # softer than a stop
        self.back_room = back_room                      # backing goes by memory and the wheels' count. Not at the sides, or it could not back out of a door
        self.resume_after, self.blind_speed = resume_after, blind_speed
        self.around, self.raw = Surroundings(), {"thing": np.zeros((0, 2)), "drop": np.zeros((0, 2))}
        self.holds = {way: core.StopHold() for way in ("left", "right", "back", "ahead")}
        self.flat, self.flat_at, self.cloud_at = np.zeros((0, 2)), -math.inf, -math.inf        # the 2D lidar's points; when each lidar looked last
        self.echoes, self.blind_back = Echoes(near or {}), blind_back                          # m/s backwards while nothing looks there
        self.share, self.drove_at = 1.0, -math.inf      # of the asked speed; when the last command that was not zero came
        self.why = ""                                   # what slows the cart down most, or did when it was stopped: "thing", "edge", "echo", "slowly", "thing-remembered"...
        self.by_memory = self.let_go = self.lifted = False

    # ---- what the sensors say
    def cloud(self, things: np.ndarray, drops: np.ndarray, pose, t: float) -> None:
        self.cloud_at = t
        for kind, p in (("thing", things), ("drop", drops)):
            self.raw[kind] = p
            if pose is not None:
                self.around.look(kind, p, pose, t, True)

    def scan(self, p: np.ndarray, pose, t: float, seen_free) -> None:
        """p: (n, 2) of the 2D lidar in base_link. For a turn core.turn_touches has judged them already: there they only slow the cart down here"""
        self.flat, self.flat_at = p, t
        if pose is None:
            self.around.clear()                         # without /odom nobody knows where a remembered place is now
            return
        self.around.look("thing", p, pose, t, False)
        self.around.forget(pose, t, seen_free)

    def echo(self, name: str, far: float, pose, t: float) -> None:
        """One reading of an ultrasonic sensor"""
        self.echoes.hear(name, far, pose, t, self.around.driven)

    # ---- what the cart may do
    def limit(self, v: float, w: float, t: float, pose, inch: bool = False, memory: bool = True) -> tuple[float, float, str]:
        """(v, w) as they may go to the motors, and the way that is refused or ''. memory: False while a person creeps the cart home without a lidar"""
        self._let_go(v, w, t, inch)
        way, refused = way_name(v, w), ""
        self.share = self._share(v, w, t, pose, memory) if v or w else 1.0
        for name, hold in self.holds.items():
            hold.update(name == way and self.share < self.LEAST, t, self.resume_after)
        if (v or w) and self.holds[way].stopped:
            refused, self.share = way, 0.0
            if v < 0 and w:                             # straight back may still be free
                share = self._share(v, 0.0, t, pose, memory)
                if share >= self.LEAST:
                    self.share = share
                    return v * share, 0.0, refused
        return v * self.share, w * self.share, refused

    def _let_go(self, v: float, w: float, t: float, inch: bool) -> None:
        """Did a person let go after a stop for something remembered, and drive on with the inch button?"""
        if v or w:
            self.lifted = inch and (self.lifted or self.let_go)
            self.let_go, self.drove_at = False, t
        elif t - self.drove_at > 0.5:
            self.let_go, self.by_memory, self.lifted = self.let_go or self.by_memory, False, False

    def _share(self, v: float, w: float, t: float, pose, memory: bool) -> float:
        speed = abs(v) + abs(w) * math.hypot(max(-self.outline[0], self.outline[1]), self.outline[2])
        horizon = 1.5 * (self.react + speed / (2 * self.decel))

        def share(p: np.ndarray, corridor_watches: bool, doubt=0.0) -> float:
            """corridor_watches: what is straight ahead is not this guard's business"""
            if corridor_watches and not w:
                return 1.0
            touch = time_to_touch(p, v, w, self.outline, np.maximum(self.margin, self.margin - 0.02 + doubt), horizon, corridor_watches, self.back_room if v < -self.SHAKE else 0.0)
            return slow_down(touch, speed, self.react, self.decel)
        old = t - self.cloud_at > self.FRESH
        now = {kind: self.raw[kind][:0] if old else self.raw[kind] if pose is None else self.around.newest(kind, pose) for kind in ("thing", "drop")}
        flat = share(self.flat[:0] if t - self.flat_at > self.FRESH else self.flat, v > 0)
        # forward and on the spot core.turn_touches says when a point of the 2D lidar refuses a turn
        shares = {"thing": min(share(now["thing"], v > 0), flat if v < 0 else max(self.LEAST, flat)), "edge": share(now["drop"], False)}
        shares["echo"] = share(self.echoes.places(pose, t, True), False)
        if v < 0 and not self.echoes.listening(t):
            shares["slowly"] = max(self.LEAST, self.blind_back / abs(v))
        if pose is not None and memory:
            if self.lifted:
                shares["slowly"] = self.blind_speed / speed
            else:
                for name, kind, watched in (("thing-remembered", "thing", v > 0), ("edge-remembered", "drop", False)):
                    places, doubt = self.around.remembered(kind, pose, t)
                    shares[name] = share(places, watched, doubt)
                shares["echo-remembered"] = share(self.echoes.places(pose, t), False)
                self.by_memory |= min(shares.values()) < self.LEAST <= min(shares["thing"], shares["edge"], shares["echo"])
        least = min(shares, key=lambda name: shares[name])
        if shares[least] < 1:
            self.why = least
        return min(1.0, shares[least])
