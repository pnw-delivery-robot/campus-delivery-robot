"""What stands right round the cart, and how far it may go on without touching it. ROS-free, numpy only, tested in test/test_around.py.

The corridor checks (core.corridor_min_distance, sweep3d.sweep_clearance) look straight ahead. This file is for the rest: curves, turning on the spot
and backing. The parts:
    near_things     one 3D cloud -> what stands over the ground round the cart, and where the ground falls away
    Surroundings    the newest of that, and what the cart has seen but cannot see any more, because it is behind it now. Needs /odom
    Echoes          the same for the ultrasonic sensors that look back, which say how far a thing is and not where
    until_touch     how long the cart can go on at (v, w) before its outline comes to within a margin of one of those points
    slow_down       the share of the speed at which it can still stop in that time
    Guard           all of it together: what is left of a command
Frames: base_link, x forward, y left, z up from the plane the wheels stand on. All numbers are PROVISIONAL: chosen, not tried on hardware.
"""
from __future__ import annotations

import math

import numpy as np

from cart_perception import core
from cart_perception.sweep3d import RAMP_SLOPE_MAX, drop_own_body

CELL, X0, X1, Y1 = 0.10, -1.00, 2.60, 2.60             # m: the grid round the cart
NX, NY = round((X1 - X0) / CELL), round(2 * Y1 / CELL)
FINE = 0.03                                            # m: points closer together than this are passed on as one


def outline_gap(x: np.ndarray, y: np.ndarray, outline) -> np.ndarray:
    """Distance from points to a rectangle (x_min, x_max, half_width). core.outline_gap for whole arrays, but negative inside, so that a point that is
    in already can still come deeper"""
    dx, dy = np.maximum(outline[0] - x, x - outline[1]), np.abs(y) - outline[2]
    return np.hypot(np.maximum(dx, 0.0), np.maximum(dy, 0.0)) + np.minimum(np.maximum(dx, dy), 0.0)


def _level_ground(low: np.ndarray, body, slope: float, rough: float = 0.03) -> np.ndarray:
    """The height of the ground that the cart stands on, in every cell of the grid. Followed outward from the wheels, ring by ring: a cell belongs to it
    if its low points lie within a ramp's slope of the ground next to it, nearer to the cart. Behind a curb or under a table it goes on level. Where the
    lidar's lines leave cells empty the slope counts from the last one that had points: at the top of a ramp the flat ground falls away from a cart that still leans back.

    cart_navigation/local_ground.py does this for the route planner, over 7 x 6 m and three turns of the lidar. Here one turn has to do, on a finer
    grid, and the stop chain must not wait for the planner's package."""
    ring = [_ring(axis, lo, hi) for axis, lo, hi in ((np.arange(NX), body[0] - X0, body[1] - X0), (np.arange(NY), Y1 - body[2], Y1 + body[2]))]
    ring = np.maximum(ring[0][:, None], ring[1][None, :])
    g = np.zeros((NX + 2, NY + 2))                      # with a border, so that every cell has eight neighbours
    done, gap = np.zeros_like(g, bool), np.zeros_like(g)                             # gap: how many empty cells lie before this one
    done[1:-1, 1:-1] = ring == 0
    gap[1:-1, 1:-1] = np.maximum(X0 / CELL + np.arange(NX) + .5, 0)[:, None]         # the nose hangs over: known is only where the wheels stand, from x = 0 back
    around = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    for k in range(1, ring.max() + 1):
        i, j = np.nonzero(ring == k)
        near = np.stack([done[i + 1 + a, j + 1 + b] for a, b in around])
        z = np.stack([g[i + 1 + a, j + 1 + b] for a, b in around])
        expected = (z * near).sum(0) / np.maximum(near.sum(0), 1)
        far = np.where(near, np.stack([gap[i + 1 + a, j + 1 + b] for a, b in around]), np.inf).min(0) + 1
        here, most = low[i, j], slope * CELL * np.minimum(far, 4)
        ground = np.abs(here - expected) <= most + rough
        g[i + 1, j + 1] = np.where(ground, expected + np.clip(here - expected, -most, most), expected)
        gap[i + 1, j + 1] = np.where(ground, 0, far)
        done[i + 1, j + 1] = True
    return g[1:-1, 1:-1]


def _ring(cells: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """How many cells outside of lo to hi (m from the grid's edge) each one lies"""
    return np.maximum(np.maximum(math.floor(lo / CELL) - cells, cells - math.floor(hi / CELL)), 0)


def near_things(pts: np.ndarray, body, top: float, h_min: float = 0.08, min_points: int = 3, drop: float = 0.07,
                slope: float = RAMP_SLOPE_MAX) -> tuple[np.ndarray, np.ndarray]:
    """One cloud in base_link -> (things (n, 2), drops (m, 2)): places over which something stands, and places where the ground is gone.

    A thing: `min_points` points in one cell more than h_min over the ground there. A drop: nearly all points of a cell more than `drop` under it. The
    place passed on for a drop is moved to the last cell with ground on the way there, because the lidar does not see the foot of a step down."""
    pts = pts[(pts[:, 0] > X0) & (pts[:, 0] < X1) & (np.abs(pts[:, 1]) < Y1) & (pts[:, 2] <= top)]
    pts = drop_own_body(pts, body)
    if not len(pts):
        return np.zeros((0, 2)), np.zeros((0, 2))
    key = np.floor((pts[:, 0] - X0) / CELL).astype(int) * NY + np.floor((pts[:, 1] + Y1) / CELL).astype(int)
    order = np.lexsort((pts[:, 2], key))
    pts, key = pts[order], key[order]
    cells, start, count = np.unique(key, return_index=True, return_counts=True)
    low = np.full(NX * NY, np.nan)
    some = count >= 2
    low[cells[some]] = pts[start[some] + (0.3 * count[some]).astype(int), 2]
    level = _level_ground(low.reshape(NX, NY), body, slope)
    ground = level.ravel()[cells]
    where = np.repeat(np.arange(len(cells)), count)
    high = pts[:, 2] > ground[where] + h_min
    dense = np.bincount(where[high], minlength=len(cells)) >= min_points
    things = pts[high & dense[where], :2]
    nearly_highest = pts[start + (0.8 * (count - 1)).astype(int), 2]
    gone = np.zeros((NX, NY), bool)
    gone.ravel()[cells[(count >= 4) & (nearly_highest < ground - drop)]] = True
    sound = np.isfinite(low.reshape(NX, NY)) & (np.abs(low.reshape(NX, NY) - level) < drop / 2)
    return np.unique(np.round(things / FINE), axis=0) * FINE, _lips(gone, sound, body)


def _lips(gone: np.ndarray, sound: np.ndarray, body) -> np.ndarray:
    """For each cell without ground the last sound one on the way there from the cart, up to five cells before it; without one the cell itself"""
    i, j = np.nonzero(gone)
    x, y = X0 + (i + .5) * CELL, -Y1 + (j + .5) * CELL
    dx, dy = np.clip(x, body[0], body[1]) - x, np.clip(y, -body[2], body[2]) - y      # towards the nearest place of the cart
    far = np.maximum(np.hypot(dx, dy), 1e-9)
    left = np.ones(len(i), bool)
    for step in range(1, 6):
        a, b = x + dx / far * step * CELL, y + dy / far * step * CELL
        m, n = np.clip(((a - X0) / CELL).astype(int), 0, NX - 1), np.clip(((b + Y1) / CELL).astype(int), 0, NY - 1)
        hit = left & (step * CELL < far) & sound[m, n]
        x[hit], y[hit], left[hit] = X0 + (m[hit] + .5) * CELL, -Y1 + (n[hit] + .5) * CELL, False
    return np.unique(np.round(np.stack([x, y], 1), 3), axis=0)


def turned(p: np.ndarray, pose, back: bool = False) -> np.ndarray:
    """(n, 2) points: base_link -> the fixed frame in which the cart stands at pose (x, y, yaw), or back"""
    return np.stack((core.to_base if back else core.to_fixed)(p[:, 0], p[:, 1], pose), 1)


class Surroundings:
    """Points round the cart that count now. Places in the fixed frame of /odom, so they stay where they are while the cart moves.

    Remembered is only what stood still for `still` seconds before it left the view, so that people who walk by leave nothing behind. Still means:
    the lidars found something in the same square of 10 cm all that time. (Not at the same point: from a cart that rolls every turn of the lidar hits
    other points of a thing.) It is forgotten when a lidar looks at the place again and sees nothing there, or when the wheels have rolled `forget_after` metres since (their
    count drifts). It is not forgotten by time: a wall does not walk off."""

    DOUBT, DRIFT = 0.02, 0.04                           # m about a remembered place: the lidar's few points on it, and the wheels' count for each metre since
    PAUSE = 1.5                                         # s that a place may be missed by the lidars in between; the 3D one hits a small thing now and then
    LOOKS = 3                                           # in fewer it is noise
    KINDS = ("thing", "drop")

    REACH = 6.0                                         # m: farther off the 2D lidar's rays lie so far apart that a pole falls between them. The 3D one's grid ends at 2.6 m

    def __init__(self, still: float = 1.0, forget_after: float = 12.0):
        self.still, self.forget_after = still, forget_after
        self.clear()

    def clear(self) -> None:
        self.now_3d = {kind: np.zeros((0, 2)) for kind in self.KINDS}                # of the newest cloud, in the fixed frame
        self.key = np.zeros(0, np.int64)                # sorted: kind and place, in steps of FINE
        self.kept = np.zeros((0, 4))                    # last seen, way at the last look, by the 3D lidar?, did something stand still there?
        self.square = np.zeros(0, np.int64)             # the same for the squares of 10 cm in which something was seen just now
        self.stood = np.zeros((0, 3))                   # first seen, last seen, looks

    @staticmethod
    def _keys(kind: int, p: np.ndarray, size: float = FINE) -> np.ndarray:
        q = np.round(p / size).astype(np.int64) + (1 << 20)
        return (kind << 42) + (q[:, 0] << 21) + q[:, 1]

    @staticmethod
    def _places(key: np.ndarray) -> np.ndarray:
        return (np.stack([key >> 21 & (1 << 21) - 1, key & (1 << 21) - 1], 1) - (1 << 20)) * FINE

    def look(self, kind: str, p: np.ndarray, pose, t: float, from_3d: bool, way: float) -> None:
        """What a lidar saw at time t from pose: p in base_link. way: metres that the wheels have rolled"""
        fixed = turned(p[np.hypot(p[:, 0], p[:, 1]) < self.REACH], pose)
        if from_3d:
            self.now_3d[kind] = fixed
        seen = np.unique(self._keys(self.KINDS.index(kind), fixed))
        self._watch(np.unique(self._squares(seen)), t)
        old, new = _find(self.key, seen)
        self.kept[old, :2], self.kept[old, 2] = (t, way), np.maximum(self.kept[old, 2], from_3d)
        if len(new):
            self._sort(np.concatenate([self.key, new]), np.concatenate([self.kept, np.tile([t, way, from_3d, 0], (len(new), 1))]))
        still = self.square[(self.stood[:, 1] - self.stood[:, 0] >= self.still) & (self.stood[:, 2] >= self.LOOKS)]
        self.kept[np.isin(self._squares(self.key), still), 3] = 1

    def _squares(self, key: np.ndarray) -> np.ndarray:
        """The square of 10 cm in which each place lies"""
        return self._keys(0, self._places(key), CELL) + (key >> 42 << 42)

    def _watch(self, seen: np.ndarray, t: float) -> None:
        """Counts for how long something has been in each square"""
        fresh = t - self.stood[:, 1] <= self.PAUSE
        self.square, self.stood = self.square[fresh], self.stood[fresh]
        old, new = _find(self.square, seen)
        self.stood[old, 1:] = np.stack([np.full(len(old), t), self.stood[old, 2] + 1], 1)
        square = np.concatenate([self.square, new])
        order = np.argsort(square)
        self.square, self.stood = square[order], np.concatenate([self.stood, np.tile([t, t, 1], (len(new), 1))])[order]

    def _sort(self, key: np.ndarray, kept: np.ndarray) -> None:
        self.key, first = np.unique(key, return_index=True)
        self.kept = kept[first]

    def forget(self, pose, t: float, way: float, seen_free) -> None:
        """seen_free(x, y, by_3d) of base_link points -> does that lidar look at the place now, and past it?"""
        p, old, by_3d = turned(self._places(self.key), pose, back=True), t - self.kept[:, 0], self.kept[:, 2] > 0
        gone = (old > np.where(by_3d, self.PAUSE, .5)) & seen_free(p[:, 0], p[:, 1], by_3d)
        gone |= (way - self.kept[:, 1] > self.forget_after) | (old > self.PAUSE) & (self.kept[:, 3] == 0)   # or it moved, or was noise
        self.key, self.kept = self.key[~gone], self.kept[~gone]

    def move(self, old, new) -> None:
        """/odom counts from another place since now: what was at pose `old` is at pose `new`"""
        for kind, p in self.now_3d.items():
            self.now_3d[kind] = turned(turned(p, old, back=True), new)
        kind, p = self.key >> 42, turned(turned(self._places(self.key), old, back=True), new)
        self._sort(self._keys(0, p) + (kind << 42), self.kept)
        self.square, self.stood = self.square[:0], self.stood[:0]

    def empty(self, spot: np.ndarray, radius: float) -> None:
        """Somebody says that nothing stands there: no thing is remembered within `radius` of these places in the fixed frame. An edge stays"""
        stays = (self.key >> 42 != 0) | (_nearest(self._places(self.key), spot) > radius)
        self.key, self.kept = self.key[stays], self.kept[stays]

    def newest(self, kind: str, pose) -> np.ndarray:
        """What the 3D lidar saw in its newest cloud, in base_link of now"""
        return turned(self.now_3d[kind], pose, back=True)

    def remembered(self, kind: str, pose, t: float, way: float) -> tuple[np.ndarray, np.ndarray]:
        """What nobody sees any more, in base_link of now, and the doubt about each place in metres"""
        which = (self.key >> 42 == self.KINDS.index(kind)) & (t - self.kept[:, 0] > .3) & (self.kept[:, 3] > 0)
        return turned(self._places(self.key)[which], pose, back=True), self.DOUBT + self.DRIFT * (way - self.kept[which, 1])


def _find(known: np.ndarray, seen: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Both sorted -> (where in `known` the ones of `seen` are that it holds, the ones that it does not hold)"""
    at = np.searchsorted(known, seen)
    there = at < len(known)
    there[there] = known[at[there]] == seen[there]
    return at[there], seen[~there]


def _nearest(p: np.ndarray, spot: np.ndarray) -> np.ndarray:
    """From each place the distance to the nearest of the spots"""
    return np.hypot(p[:, None, 0] - spot[None, :, 0], p[:, None, 1] - spot[None, :, 1]).min(1) if len(spot) else np.full(len(p), np.inf)


class Echoes:
    """The ultrasonic sensors at the back. They tell how far the nearest thing in their cone is, not where in the cone; so it is taken to stand all
    along that arc, until a later echo from elsewhere shows a part of the arc empty.

    What stands low or hangs high leaves the cone as the cart comes closer. So when the echo of a thing is lost, its place is only free if the
    cart stands where it still heard it, or is farther from it than then. While the echo lasts and comes closer, the rest of the older arcs is free.

    An echo counts when two of a sensor's last three agree, also as the echo of somebody who walks up: rain and other sounds are heard once. No echo
    is not a promise: thin poles, and cloth far to the side, answer badly. So the echoes can stop the cart, and never clear what a lidar saw.
    A sensor that says nothing, or the same number while the cart rolls (ice on it, a broken wire), is no sensor: nobody looks there then. Nor is one that
    has heard nothing at all since it was switched on: "no echo" is also what a covered one may say. A hand in front of it settles that."""

    AGREE, SLACK, STEP = 0.08, 0.05, 0.04               # m
    WALK = 2.5                                          # m/s: so fast may somebody and the cart come together between two sounds
    FRESH = 0.6                                         # s: a sensor that said nothing for longer is taken for broken
    SAME, ROLLED = 0.01, 0.10                           # m: a number that stays the same to `SAME` while the wheels roll `ROLLED` is stuck
    FARTHEST = 1.5                                      # m: a number over this may stay the same, there is only a wall far off

    def __init__(self, mounts: dict[str, tuple[float, float, float]], half_angle: float = math.radians(30), use: float = 0.70, forget_after: float = 1.5):
        self.mounts, self.half_angle, self.use = mounts, half_angle, use             # use: farther than this the ground answers too
        self.forget_after = forget_after
        self.last = {name: [] for name in mounts}       # the newest three (range, time)
        self.track = dict.fromkeys(mounts, math.inf)    # how far off the thing was that it heard last
        self.same = dict.fromkeys(mounts, (math.inf, 0.0))                           # a number, and the way when it was said first
        self.proven: set[str] = set()                   # sensors that have heard something since they were switched on
        self.muted: dict[str, float] = {}               # sensors whose thing a person has declared not to be there -> what they said then
        self.kept = np.zeros((0, 6))                    # x, y in the fixed frame, when heard, way then, how far off it was, which sensor

    def listening(self, t: float) -> bool:
        """Do all sensors that look back say something? False: nobody looks behind the cart"""
        return bool(self.mounts) and all(self._well(name, t) for name in self.mounts)

    def _well(self, name: str, t: float) -> bool:
        return bool(self.last[name]) and t - self.last[name][-1][1] <= self.FRESH and name in self.proven - self.stuck

    @property
    def stuck(self) -> set[str]:
        return {name for name, (far, since) in self.same.items() if far <= self.FARTHEST and self.straight - since > self.ROLLED}

    straight = 0.0                                      # metres rolled at the last echo, turning not counted: along a round thing or a wall a turn changes nothing

    def hear(self, name: str, far: float, pose, t: float, way: float, straight: float) -> None:
        """far: metres, inf for no echo. pose: of the cart in the fixed frame when it was heard. way, straight: metres rolled, with and without turning"""
        if name not in self.mounts:
            return
        self.straight = straight
        if math.isfinite(far):
            self.proven.add(name)
        self.last[name] = [q for q in [*self.last[name][-2:], (far, t)] if t - q[1] <= self.FRESH]
        if not abs(far - self.same[name][0]) <= self.SAME:
            self.same[name] = far, straight
        if name in self.muted and not abs(far - self.muted[name]) <= 0.03:
            del self.muted[name]
        near = self._agreed(name)
        number = list(self.mounts).index(name)
        if name in self.stuck:
            self.kept = self.kept[self.kept[:, 5] != number]
        if pose is None or near is None or name in self.muted or name in self.stuck:
            return
        x, y, yaw = self.mounts[name]
        ear = np.array([x, y])
        if len(self.kept):
            p = turned(self.kept[:, :2], pose, back=True) - ear
            r, off = np.hypot(p[:, 0], p[:, 1]), np.abs(np.angle(np.exp(1j * (np.arctan2(p[:, 1], p[:, 0]) - yaw))))
            empty = (off < self.half_angle + 0.02) & (r > 0.10) & (r < near - self.SLACK)       # closer than 10 cm: it may be too near to be heard
            if near > self.track[name] + self.AGREE:    # it lost the thing that it heard, or never heard one
                own = self.kept[:, 5] == number
                left = (own & (way - self.kept[:, 3] < 0.001)).any()                 # heard from this very spot, and not any more: it went away
                empty = own if left else empty & (r > self.kept[:, 4])
                self.track[name] = math.inf if left else self.track[name]
            self.kept = self.kept[~empty & (way - self.kept[:, 3] < self.forget_after)]
        if near <= self.use:
            self.track[name] = near
            arc = turned(self._arc(name, near), pose)
            heard = np.concatenate([np.c_[arc, np.tile([t, way, near, number], (len(arc), 1))], self.kept])
            self.kept = heard[np.unique(np.round(heard[:, :2] / FINE), axis=0, return_index=True)[1]]        # of each place the newest

    def _agreed(self, name: str) -> float | None:
        """The nearest range that two of the newest three agree on: the same, or closer by no more than somebody who walks up"""
        pairs = [(a, b) for i, a in enumerate(self.last[name]) for b in self.last[name][i + 1:]]
        return min((min(a[0], b[0]) for a, b in pairs if a[0] == b[0] or -self.AGREE <= a[0] - b[0] <= self.AGREE + self.WALK * (b[1] - a[1])), default=None)

    def _arc(self, name: str, near: float) -> np.ndarray:
        x, y, yaw = self.mounts[name]
        a = yaw + np.linspace(-1, 1, 2 * math.ceil(near * self.half_angle / self.STEP) + 1) * self.half_angle
        return np.array([x, y]) + near * np.c_[np.cos(a), np.sin(a)]

    def move(self, old, new) -> None:
        self.kept[:, :2] = turned(turned(self.kept[:, :2], old, back=True), new)

    def empty(self, spot: np.ndarray, radius: float) -> None:
        """Somebody says that nothing stands there. The sensors that hear it count again when they say another number"""
        near = np.unique(self.kept[_nearest(self.kept[:, :2], spot) <= radius, 5]).astype(int)
        self.kept = self.kept[~np.isin(self.kept[:, 5], near)]
        for name in [list(self.mounts)[k] for k in near]:
            if self.last[name] and self.last[name][-1][0] < math.inf:
                self.muted[name] = self.last[name][-1][0]

    def places(self, pose, t: float, only_now: bool = False) -> np.ndarray:
        """Where something may stand, in base_link of now. only_now, and always without /odom: just what is heard at this moment"""
        if pose is not None and not only_now:
            return turned(self.kept[:, :2], pose, back=True)
        near = {name: self._agreed(name) for name in self.mounts if self._well(name, t) and name not in self.muted}
        return np.concatenate([np.zeros((0, 2)), *[self._arc(name, r) for name, r in near.items() if r is not None and r <= self.use]])


def until_touch(p: np.ndarray, v: float, w: float, outline, margin, horizon: float, straight_is_watched: bool,
                room_behind: float = 0.0) -> tuple[float, np.ndarray]:
    """(seconds until the outline, driven at (v, w), comes to within `margin` (one number, or one for each point) of one of the points, and those
    points); inf and none if not within `horizon`. core.time_to_touch is another one: for people who move, and the first contact with one of them.

    Only what the drive brings closer counts: a point that is inside the margin already blocks the way towards it and no other. straight_is_watched:
    what driving straight on would touch as well is left out, because the corridor checks stop for it. room_behind: so much more is kept free behind."""
    corner = math.hypot(max(-outline[0], outline[1]), outline[2])
    speed = abs(v) + abs(w) * corner
    if not len(p) or speed < 1e-6:
        return math.inf, p[:0]
    now = outline_gap(p[:, 0], p[:, 1], outline)
    near = now <= margin + room_behind + speed * horizon
    p, now, margin = p[near], now[near], np.broadcast_to(margin, now.shape)[near]
    if not len(p):
        return math.inf, p[:0]
    longer = (outline[0] - room_behind, *outline[1:])
    t = np.linspace(0.0, horizon, max(2, math.ceil(horizon * speed / 0.012)) + 1)[1:]
    a = w * t
    cx, cy = (v * t, 0.0 * t) if abs(w) < 1e-6 else (v / w * np.sin(a), v / w * (1 - np.cos(a)))
    dx, dy, c, s = p[:, 0] - cx[:, None], p[:, 1] - cy[:, None], np.cos(a)[:, None], np.sin(a)[:, None]
    x, y = dx * c + dy * s, dy * c - dx * s                                         # (time, point): where the points are, seen from the cart then
    gap = outline_gap(x, y, outline)
    closer = min(0.005, 0.2 * speed * horizon)                                      # what counts as closer: a cart that crawls moves less than 5 mm
    touches = (outline_gap(x, y, longer) < margin) & (gap < now - closer) | (gap < 0.01) & (gap < now - closer / 5)
    if straight_is_watched:
        touches &= gap < outline_gap(p[:, 0] - (v * t)[:, None], np.broadcast_to(p[:, 1], gap.shape), outline).min(0) - 0.001
    hit = touches.any(1)
    if not hit.any():
        return math.inf, p[:0]
    first = int(np.argmax(hit))
    return float(t[first] - t[0]), p[touches[first]]                                # the last moment at which it does not touch yet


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
    out stays open. What is only remembered stops the cart too. The way out, should that memory be wrong: let go, then hold the inch button and ask for
    no movement for SAYS_SO seconds. That is a person's word that nothing stands there: the place is forgotten, that one alone, and the next METRES_AFTER go
    at BLIND_SPEED. What a lidar sees now, and an edge, are never overruled."""

    LEAST = 0.15                                        # less of the asked speed than this is a stop
    SHAKE = 0.03                                        # m/s backwards: up to there a thumb may shake on a stick. The room behind grows with it, so a turn on the spot needs none
    FRESH = 0.6                                         # s: what a lidar saw longer ago is not "now". The monitor stops by itself when one goes silent
    SAYS_SO, METRES_AFTER, SPOT, BLIND_SPEED = 3.0, 0.5, 0.35, 0.15     # s, m, m round the place that stopped the cart, m/s

    STILL_THERE = 0.3                                   # m rolled since the stop: farther on, the button is about something else

    def __init__(self, outline, decel: float, react: float, margin: float, back_room: float, resume_after: float, echoes: Echoes | None = None,
                 blind_back: float = 0.20):
        """echoes: the ultrasonic sensors that are on the cart. blind_back: m/s backwards while they are there and one of them says nothing"""
        self.outline, self.decel, self.react, self.margin = outline, 0.6 * decel, react, margin     # softer than a stop
        self.back_room = back_room                      # backing goes by memory and the wheels' count. Not at the sides, or it could not back out of a door
        self.resume_after = resume_after
        self.around, self.raw = Surroundings(), {"thing": np.zeros((0, 2)), "drop": np.zeros((0, 2))}
        self.holds = {way: core.StopHold() for way in ("left", "right", "back", "ahead")}
        self.flat, self.flat_at, self.cloud_at = np.zeros((0, 2)), -math.inf, -math.inf        # the 2D lidar's points; when each lidar looked last
        self.echoes, self.blind_back = echoes or Echoes({}), blind_back
        self.way = 0.0                                  # metres that the wheels have rolled, either way, turning on the spot too
        self.share = 1.0                                # of the asked speed
        self.why = ""                                   # what slows the cart down most, or did when it was stopped: "thing", "edge", "echo", "slowly", "thing-remembered"...
        self.spot = np.zeros((0, 2))                    # the places that nobody sees now and that stopped the cart last, in the fixed frame
        self.stopped_at, self.let_go = -math.inf, False                              # .way at that stop; has the inch button been up since then?
        self.quiet_since, self.slow_until = None, -math.inf                          # since when a person asks for nothing with the inch button held; by .way
        self.straight = 0.0                             # metres that the wheels have rolled, without turning

    # ---- where the cart is
    def rolled(self, v: float, w: float, seconds: float) -> None:
        self.way += (abs(v) + 0.3 * abs(w)) * seconds
        self.straight += abs(v) * seconds

    def move(self, old, new) -> None:
        """/odom starts to count from another place: the cart is still where it was, so what it remembers comes along"""
        self.around.move(old, new)
        self.echoes.move(old, new)
        self.spot = turned(turned(self.spot, old, back=True), new)

    # ---- what the sensors say
    def cloud(self, things: np.ndarray, drops: np.ndarray, pose, t: float) -> None:
        if t < self.cloud_at:                           # it came late: a newer one is here
            return
        self.cloud_at = t
        for kind, p in (("thing", things), ("drop", drops)):
            self.raw[kind] = p
            if pose is not None:
                self.around.look(kind, p, pose, t, True, self.way)

    def scan(self, p: np.ndarray, pose, t: float, seen_free) -> None:
        """p: (n, 2) of the 2D lidar in base_link. For a turn core.turn_touches has judged them already: there they only slow the cart down here.
        seen_free: see Surroundings.forget; None for a scan that was not whole"""
        self.flat, self.flat_at = p, t
        if pose is None:                                # the memory waits until /odom is back
            return
        self.around.look("thing", p, pose, t, False, self.way)
        if seen_free:
            looks = t - self.cloud_at <= self.FRESH     # a 3D lidar that says nothing has not seen that a place is empty
            self.around.forget(pose, t, self.way, lambda x, y, by_3d: seen_free(x, y, by_3d) & (~by_3d | looks))

    def echo(self, name: str, far: float, pose, t: float) -> None:
        """One reading of an ultrasonic sensor"""
        self.echoes.hear(name, far, pose, t, self.way, self.straight)

    # ---- what the cart may do
    def limit(self, v: float, w: float, t: float, pose, inch: bool = False, memory: bool = True, asked: bool = True) -> tuple[float, float, str]:
        """(v, w) as they may go to the motors, and the way that is refused or ''. asked: does whoever drives ask for a movement? The monitor may have
        set v and w to zero itself. memory: False while a person creeps the cart home without a lidar"""
        self._says_so(asked, inch, t)
        way, refused = way_name(v, w), ""
        self.share, spot = self._share(v, w, t, pose, memory) if v or w else (1.0, None)
        for name, hold in self.holds.items():
            hold.update(name == way and self.share < self.LEAST, t, self.resume_after)
        if (v or w) and self.holds[way].stopped:
            if spot is not None and pose is not None and self.share < self.LEAST:
                self.spot, self.stopped_at, self.let_go = turned(spot, pose), self.way, not inch
            refused, self.share = way, 0.0
            if v < 0 and w:                             # straight back may still be free
                share, _ = self._share(v, 0.0, t, pose, memory)
                if share >= self.LEAST:
                    self.share = share
                    return v * share, 0.0, refused
        return v * self.share, w * self.share, refused

    def _says_so(self, asked: bool, inch: bool, t: float) -> None:
        """Does a person say, by pressing the inch button anew and asking for nothing, that the place that stopped the cart is empty? A thumb that stays
        on the button while its owner looks round says nothing. And it is said there, not after driving on"""
        self.let_go |= not inch
        if self.way - self.stopped_at > self.STILL_THERE:
            self.spot = self.spot[:0]
        if asked or not inch or not self.let_go:
            self.quiet_since = None
        elif self.quiet_since is None:
            self.quiet_since = t
        elif t - self.quiet_since >= self.SAYS_SO and len(self.spot):
            self.around.empty(self.spot, self.SPOT)
            self.echoes.empty(self.spot, self.SPOT)
            self.spot, self.slow_until = self.spot[:0], self.way + self.METRES_AFTER

    def _share(self, v: float, w: float, t: float, pose, memory: bool) -> tuple[float, np.ndarray | None]:
        """The share of the speed that is left, and the places that take the most of it if nobody sees them now"""
        speed = abs(v) + abs(w) * math.hypot(max(-self.outline[0], self.outline[1]), self.outline[2])
        horizon = 1.5 * (self.react + speed / (2 * self.decel))
        room_behind = self.back_room * min(1.0, max(0.0, -v / self.SHAKE))
        shares: dict[str, float] = {}
        spots: dict[str, np.ndarray] = {}

        def look(name: str, p: np.ndarray, corridor_watches: bool, doubt=0.0) -> None:
            """corridor_watches: what is straight ahead is not this guard's business"""
            if corridor_watches and not w:
                return
            touch, spots[name] = until_touch(p, v, w, self.outline, np.maximum(self.margin, self.margin - 0.02 + doubt), horizon, corridor_watches, room_behind)
            shares[name] = slow_down(touch, speed, self.react, self.decel)
        old = t - self.cloud_at > self.FRESH
        now = {kind: self.raw[kind][:0] if old else self.raw[kind] if pose is None else self.around.newest(kind, pose) for kind in ("thing", "drop")}
        look("thing", now["thing"], v > 0)
        look("edge", now["drop"], False)
        look("flat", self.flat[:0] if t - self.flat_at > self.FRESH else self.flat, v > 0)
        if v >= 0 and "flat" in shares:                 # forward and on the spot core.turn_touches says when a point of the 2D lidar refuses a turn
            shares["flat"] = max(self.LEAST, shares["flat"])
        look("echo", self.echoes.places(pose, t, only_now=True), False)
        if pose is not None and memory:
            for name, kind, watched in (("thing-remembered", "thing", v > 0), ("edge-remembered", "drop", False)):
                places, doubt = self.around.remembered(kind, pose, t, self.way)
                look(name, places, watched, doubt)
            look("echo-remembered", self.echoes.places(pose, t), False)
        if v < 0 and self.echoes.mounts and not self.echoes.listening(t):
            shares["slowly"] = max(self.LEAST, self.blind_back / abs(v))
        if self.way < self.slow_until:
            shares["slowly"] = min(shares.get("slowly", 1.0), max(self.LEAST, self.BLIND_SPEED / speed))
        least = min(shares, key=lambda name: shares[name], default="")
        if not least or shares[least] >= 1:
            return 1.0, None
        self.why = "thing" if least == "flat" else least
        return shares[least], spots[least] if least in ("thing-remembered", "echo", "echo-remembered") else None
