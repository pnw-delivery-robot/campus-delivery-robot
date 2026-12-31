"""Finds edges between slabs ahead of the cart in the 3D lidar's clouds. numpy only, no ROS.

One turn of the lidar cannot show an edge of 2 cm: a single point is off by about as much. But a few seconds of turns lay hundreds of points on
the ground on each side of an edge, and their average is good to a millimetre or two. What is looked for is a jump in height across a straight
line, not a height: a tilted lidar, a nodding cart, a ramp and a slab that slopes bend the ground, but none of them makes it jump.

In: one turn at a time, in base_link, with the time of each point, and where the wheels say the cart was.
Out: edges in the wheels' frame (odom): a line, how high the step is (above 0: up for a cart that comes this way) and from where to where it reaches.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from cart_navigation.sunken import BEFORE, BEHIND, SURE, beside_things, rise_behind

NEAR, FAR, SIDE = 0.25, 5.5, 1.65                      # m in front of the drive axle and to each side: the ground that is looked at
FLAT, DEEP = 0.10, 0.40                                # m over and under the ground's plane: a point farther off is not ground
KEEP = 26                                              # turns that are remembered, about 5 s
AFTER = 3                                              # a look at the edges once in so many turns
U, V = 0.05, 0.30                                      # m: how finely it is binned along the way and across
GROUP = 4                                              # turns that are piled up together
REACH = 7                                              # bins on each side of a line that are compared: 0.35 m
BESIDE = 3                                             # strips beside an edge, as far as they are in view, that must be level to call it an end
ANGLES = np.radians(np.arange(-60, 61, 5))             # how an edge can lie to the cart's heading
DEEP_ENOUGH = 0.018                                    # m: behind a step down of this and more it is asked whether the ground rises again
MISSED = 5                                             # looks that should have shown an edge and did not, after which it is gone
JUMPED = 0.5                                           # m between two turns: the wheels' program began anew
WOBBLY = 1.3                                           # times the usual roughness: such a turn is left out
ENOUGH = 18                                            # points on each side of the line in one strip


@dataclass
class Edge:
    x: float                                           # m in odom, a point on it: the middle of what was seen
    y: float
    normal: float                                      # rad in odom, across the edge, the way the cart comes
    height: float                                      # m
    left: float                                        # m it reaches along itself from (x, y), to the left of the normal
    right: float                                       # ... and to the right (below 0)
    sure: float                                        # height over its own uncertainty
    level_left: bool = False                           # the ground beyond its left end was seen and has no step there
    level_right: bool = False
    seen: int = 1                                      # looks that found it
    rises: float = 0.0                                 # m that the ground comes up again within 3 m behind a step down: a sunken slab, a gutter
    rose: int = 0                                      # looks that said so, less those that didn't, 4 at most. It counts from 2
    missed: int = 0                                    # looks in a row that should have and did not


PLACE = np.arange(-REACH, REACH) + .5                  # of the bins round a line, in bins
SIDES = np.sign(PLACE) / 2 * (np.abs(PLACE) > 1)       # the two bins at the line don't count: the edge is not that sharp in the data
FITS = np.stack([np.abs(SIDES) * 2, PLACE * np.abs(SIDES) * 2, SIDES])                        # level, slope, jump


class SlabEdges:
    def __init__(self, least: float = 0.012, sure: float = 6.0):
        """least: m, lower edges are not told; sure: how many times its uncertainty a jump has to be"""
        self.least, self.sure = least, sure
        self.turns: list[np.ndarray] = []              # x, y in odom, height over the plane, and whether it stands up
        self.poses: list[tuple[float, float, float]] = []
        self.rough: list[float] = []                   # m, how far a turn's ground lies off its plane, as a rule
        self.count = 0
        self.known: list[Edge] = []
        self.at: tuple[float, float, float] | None = None

    def add(self, p: np.ndarray, pose: tuple[float, float, float]) -> bool:
        """p: (n, 3) in base_link as it was at `pose`. -> True when the edges were looked for anew"""
        before, self.at = self.at, pose
        if before and math.dist(before[:2], pose[:2]) > JUMPED:
            self.turns, self.poses, self.rough, self.known = [], [], [], []
        self.count += 1
        turn, rough = self._flatten(p, pose)
        usual = float(np.median(self.rough)) if len(self.rough) >= 5 else math.inf
        self.rough = [*self.rough, rough][-KEEP:]
        if rough < WOBBLY * usual:                     # the cart tipped over an edge while the lidar turned: the turn's parts don't fit each other
            self.turns, self.poses = [*self.turns, turn][-KEEP:], [*self.poses, pose][-KEEP:]
        if self.count % AFTER or not self.turns:
            return False
        self._remember(self._look(pose), pose)
        for e in self.edges:
            if e.height < -DEEP_ENOUGH and (e.x - pose[0]) * math.cos(e.normal) + (e.y - pose[1]) * math.sin(e.normal) > NEAR:
                self._ask_behind(e)
        return True

    def _ask_behind(self, e: Edge) -> None:
        """How far does the ground come up again behind this step down?"""
        q = np.vstack(self.turns)
        group = np.repeat([(len(self.turns) - 1 - k) // GROUP for k in range(len(self.turns))], [len(t) for t in self.turns])
        c, s = math.cos(e.normal), math.sin(e.normal)
        u, v = (q[:, 0] - e.x) * c + (q[:, 1] - e.y) * s, -(q[:, 0] - e.x) * s + (q[:, 1] - e.y) * c
        there = (v > e.right) & (v < e.left) & (u > -BEFORE) & (u < BEHIND)
        u, v, q, group = u[there], v[there], q[there], group[there]
        ground = (q[:, 3] == 0) & ~beside_things(u, v, (q[:, 3] > 0) & (q[:, 2] > 0))
        rise, sure = rise_behind(u[ground], v[ground], q[ground, 2], group[ground])
        if sure > SURE:
            e.rises, e.rose = (e.rises + rise) / 2 if e.rose else rise, min(e.rose + 1, 4)
        else:
            e.rose = max(e.rose - 1, 0)

    @staticmethod
    def _flatten(p: np.ndarray, pose) -> tuple[np.ndarray, float]:
        """The ground in front with this turn's own tilt taken out, in odom; and how far off the plane its points lie"""
        p = p[(p[:, 0] > NEAR) & (p[:, 0] < FAR) & (np.abs(p[:, 1]) < SIDE) & (np.abs(p[:, 2]) < 1.2)]
        a = np.c_[np.ones(len(p)), p[:, :2]]
        plane = _plane(a, p[:, 2], np.abs(p[:, 2]) < .16)
        if plane is None:
            return np.empty((0, 4)), math.inf
        h = p[:, 2] - a @ plane
        c, s = math.cos(pose[2]), math.sin(pose[2])
        up = np.abs(h) > FLAT                          # a thing, or ground that bends away from the plane: cells with such points tell nothing
        keep = h > -DEEP
        return np.c_[pose[0] + c * p[:, 0] - s * p[:, 1], pose[1] + s * p[:, 0] + c * p[:, 1], h, up][keep], float(np.median(np.abs(h[~up])))

    def _look(self, pose) -> list[Edge]:
        q = np.vstack(self.turns)
        if len(q) < 500:
            return []
        c, s = math.cos(pose[2]), math.sin(pose[2])
        x, y = (q[:, 0] - pose[0]) * c + (q[:, 1] - pose[1]) * s, -(q[:, 0] - pose[0]) * s + (q[:, 1] - pose[1]) * c
        near = (x > -.4) & (x < FAR) & (np.abs(y) < SIDE)
        if not near.any():
            return []
        x, y, h, up = x[near], y[near], q[near, 2], q[near, 3] > 0
        # from where to where ahead of the cart each group of turns saw the ground, the newest first
        moved = [(o[0] - pose[0]) * c + (o[1] - pose[1]) * s for o in self.poses][::-1]
        group = np.repeat([(len(self.turns) - 1 - k) // GROUP for k in range(len(self.turns))], [len(t) for t in self.turns])[near]
        parts = [moved[k:k + GROUP] for k in range(0, len(moved), GROUP)][:group.max() + 1]
        saw = np.array([(NEAR + max(q), FAR + min(q)) for q in parts])
        noise = max(.002, 1.48 * float(np.median(np.abs(h[~up]))))
        found = []
        for a in ANGLES[::2]:                          # every other angle first, the ones between only next to a find
            found += self._across(x, y, h, up, group, saw, a, noise)
        hits = {q[1] for q in found}
        for a in ANGLES[1::2]:
            if any(abs(a - q) < 1.5 * (ANGLES[1] - ANGLES[0]) for q in hits):
                found += self._across(x, y, h, up, group, saw, a, noise)
        out: list[Edge] = []
        for z, a, u, j, v0, v1, *level in sorted(found, reverse=True):
            mid = (v0 + v1) / 2                        # in the frame turned by a: u along the normal, v across
            px, py = u * math.cos(a) - mid * math.sin(a), u * math.sin(a) + mid * math.cos(a)
            if all(abs((px - e.x) * math.cos(e.normal) + (py - e.y) * math.sin(e.normal)) > .5 for e in out):
                out.append(Edge(px, py, a, j, (v1 - v0) / 2, (v0 - v1) / 2, z, *level))
        return [Edge(pose[0] + c * e.x - s * e.y, pose[1] + s * e.x + c * e.y, pose[2] + e.normal, e.height, e.left, e.right, e.sure, e.level_left, e.level_right)
                for e in out]

    def _across(self, x, y, h, up, group, saw, a: float, noise: float) -> list[tuple]:
        """Jumps along lines whose normal is turned by `a` from the cart's heading: (sureness, a, u, height, from v, to v)"""
        u, v = x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a)
        nu, nv = round((FAR + .4) / U), round(2 * SIDE / V)
        i, k = np.floor((u + .4) / U).astype(int), np.floor((v + SIDE) / V).astype(int)
        ok = (i >= 0) & (i < nu) & (k >= 0) & (k < nv)
        key, g, ng = i * nv + k, ok & ~up, len(saw)
        # Each group of turns is judged for itself, by its own level and slope: two turns that see different parts of a bent walk are not flattened
        # alike. And only where it saw the ground on both sides of the line.
        pile = key + group * nu * nv
        n = np.bincount(pile[g], minlength=ng * nu * nv).reshape(ng, nu, nv).astype(float)
        total = np.bincount(pile[g], h[g], minlength=ng * nu * nv).reshape(ng, nu, nv)
        stands = np.bincount(key[ok & up], minlength=nu * nv).reshape(nu, nv) > 2
        starts = np.arange(nu - 2 * REACH + 1) * U - .4                                # m ahead: where the ground on a line's near side begins
        roll = np.lib.stride_tricks.sliding_window_view
        c, t = (roll(np.where(stands, 0, z), 2 * REACH, axis=1) for z in (n, total))   # (groups, lines, strips, bins)
        c = c * ((starts > saw[:, :1]) & (starts + 2 * REACH * U < saw[:, 1:]))[..., None, None]
        s00, s01, s02, s11, s12, s22 = (c @ (FITS[i] * FITS[j]) for i, j in ((0, 0), (0, 1), (0, 2), (1, 1), (1, 2), (2, 2)))
        t = t * (c > 0)
        z0, z1, z2 = (t @ f for f in FITS)
        with np.errstate(invalid="ignore", divide="ignore"):
            det = s00 * s11 - s01 ** 2                 # level and slope are taken out of the jump's own equation
            a0, a1 = (s02 * s11 - s12 * s01) / det, (s12 * s00 - s02 * s01) / det
            worth = np.where((det > 1e-6) & (np.minimum(c[..., :REACH].sum(-1), c[..., REACH:].sum(-1)) >= 4), s22 - a0 * s02 - a1 * s12, 0.0)
            piece = np.where(worth > 1e-6, z2 - a0 * z0 - a1 * z1, 0.0)
            know = np.where(worth > 1e-6, worth, 0.0).sum(0)
            jump = np.where(know > 0, piece.sum(0) / know, 0.0)
        near, off = ((c * (worth > 1e-6)[..., None])[..., q].sum(0) for q in (slice(None, REACH), slice(REACH, None)))
        good = (np.minimum(near.sum(-1), off.sum(-1)) > ENOUGH) & ~roll(stands, 2 * REACH, axis=0).any(-1)
        jump, spread = np.where(good, jump, 0.0), np.where(good, noise ** 2 / np.maximum(know, 1e-9), np.inf)
        return self._runs(jump, spread, good, a)

    def _runs(self, jump: np.ndarray, spread: np.ndarray, good: np.ndarray, a: float) -> list[tuple]:
        """The surest line for every run of strips that lie side by side and jump alike"""
        out, nv, w = [], jump.shape[1], 1 / spread
        for lo in range(nv - 1):
            weight, part = np.cumsum(w[:, lo:], 1), np.logical_and.accumulate(good[:, lo:], 1)
            least, most = np.minimum.accumulate(jump[:, lo:], 1), np.maximum.accumulate(jump[:, lo:], 1)
            j = np.cumsum(jump[:, lo:] * w[:, lo:], 1) / np.maximum(weight, 1e-9)
            alike = np.where(j > 0, least, -most) > .4 * np.abs(j)
            sure = np.where(part & alike & (np.abs(j) > self.least), np.abs(j) * np.sqrt(weight), 0.0)
            best = sure.argmax(0)
            for more in range(1, nv - lo):             # one strip alone is no edge
                b, hi = int(best[more]), lo + more + 1
                if sure[b, more] <= self.sure:
                    continue
                tall = float(j[b, more])
                level = good[b] & (np.abs(jump[b]) < .35 * abs(tall))                  # but for the strip in which it ends
                left, right = level[hi + 1:hi + 1 + BESIDE], level[max(lo - 1 - BESIDE, 0):max(lo - 1, 0)]
                out.append((float(sure[b, more]), float(a), (b + REACH) * U - .4, tall, lo * V - SIDE, hi * V - SIDE,
                            len(left) > 0 and bool(left.all()), len(right) > 0 and bool(right.all())))
        return out

    def _remember(self, new: list[Edge], pose) -> None:
        """An edge has to be found at the same place in three looks before it is told, in two when it is plain, and stays until it lies behind the cart"""
        for e in new:
            old = next((q for q in self.known if _same(q, e)), None)
            if old is None:
                self.known.append(e)
                continue
            k = old.sure / (old.sure + e.sure)         # looks share most of their turns, so this is a smoothing and not an average of many
            old.height, old.normal = k * old.height + (1 - k) * e.height, old.normal + (1 - k) * _turn(e.normal, old.normal)
            old.x, old.y = k * old.x + (1 - k) * e.x, k * old.y + (1 - k) * e.y
            wider = e.sure > .7 * old.sure             # seen well enough to say how far it reaches
            if wider:
                old.left, old.right, old.level_left, old.level_right = e.left, e.right, e.level_left, e.level_right
            old.sure, old.seen, old.missed = max(old.sure, e.sure), old.seen + 1, -1
        for q in self.known:
            q.missed += self._could_see(q, pose)       # ground that is seen well and shows no edge has none, or no longer
        c, s = math.cos(pose[2]), math.sin(pose[2])
        self.known = [q for q in self.known if (q.x - pose[0]) * c + (q.y - pose[1]) * s > -1.5 and q.missed < MISSED]

    def _could_see(self, e: Edge, pose) -> bool:
        """Did the last turns lay enough points on both sides of it to find it again?"""
        c, s = math.cos(e.normal), math.sin(e.normal)
        ahead = (e.x - pose[0]) * math.cos(pose[2]) + (e.y - pose[1]) * math.sin(pose[2])
        if not 1.1 < ahead < 4.0:                      # nearer, the turns that saw both sides are too few
            return False
        q = np.vstack(self.turns[-2 * GROUP:])
        u, v = (q[:, 0] - e.x) * c + (q[:, 1] - e.y) * s, -(q[:, 0] - e.x) * s + (q[:, 1] - e.y) * c
        there = (q[:, 3] == 0) & (v > e.right) & (v < e.left) & (np.abs(u) < REACH * U)
        strips = max(1, round((e.left - e.right) / V))
        return min(np.sum(there & (u < -U)), np.sum(there & (u > U))) > ENOUGH / 3 * strips

    @property
    def edges(self) -> list[Edge]:
        return [q for q in self.known if q.sure > 1.8 * self.sure and q.seen >= (2 if q.sure > 3 * self.sure else 3)]


def _plane(a: np.ndarray, z: np.ndarray, use: np.ndarray) -> np.ndarray | None:
    """The plane through most of the points; None when there are too few"""
    plane = None
    for width in (.08, .05, .04):
        if use.sum() < 50:
            return None
        plane = np.linalg.lstsq(a[use], z[use], rcond=None)[0]
        with np.errstate(invalid="ignore"):
            use = np.abs(z - a @ plane) < width
    return plane


def _turn(a: float, b: float) -> float:
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def _same(a: Edge, b: Edge) -> bool:
    apart = abs((b.x - a.x) * math.cos(a.normal) + (b.y - a.y) * math.sin(a.normal))
    return apart < .20 and abs(_turn(a.normal, b.normal)) < math.radians(30) and a.height * b.height > 0 and math.hypot(b.x - a.x, b.y - a.y) < 1.5
