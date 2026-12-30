"""The campus along the route as a thing to cast rays at and to roll on. SIMULATION ONLY.

Heights, curbs, ramps, buildings, trees and furniture come from the campus model on main (campus.npz, see make_campus.py). What the
model does not have is put on top for each trip: lips, parked cars and what stands on the walk. People move, so they are in people.py.

What it flatters: walls are flat and closed, lawns are flat, there are no bushes, and curb edges follow half-metre cells.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from rays import Mesh

KERB = 0.04                                            # m of height beside the line from which on it is not walk any more
CURB = 0.06                                            # m: neighbouring cells further apart in height than this meet in a vertical face
FINE, ROUND_RAMP = 0.1, 1.0                             # m: size of the cells on a kerb ramp, and how far beyond it they go
LANDING = 0.8                                          # m: the ramp's level top reaches this far under the walk (tools/campus_ground.py)
SLAB = 1.5                                             # m: a lifted slab comes back to the level of the walk over this length
CASTS = 15.0                                           # m, the L2's range on dark things (params/cart.yaml); nothing beyond is looked at

MODEL = Path(__file__).with_name("campus.npz")


def direction(a: float) -> np.ndarray:
    return np.array([math.cos(a), math.sin(a)])


class Line:
    """The route as metres along a line."""

    def __init__(self, points):
        p = np.asarray(points, float)
        self.corners = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        self.length = float(self.corners[-1])
        self.points = p
        s = np.arange(0, self.length, .05)
        self.s = s
        self.xy = np.c_[np.interp(s, self.corners, p[:, 0]), np.interp(s, self.corners, p[:, 1])]
        self.tree = cKDTree(self.xy)

    def at(self, s: float, side: float = 0.0) -> tuple[float, float, float]:
        """-> x, y, heading at metre s, `side` metres to the left; straight on before the start and past the end"""
        k = int(np.clip(np.searchsorted(self.corners, s, side="right") - 1, 0, len(self.points) - 2))
        d = self.points[k + 1] - self.points[k]
        heading = math.atan2(d[1], d[0])
        x, y = self.points[k] + direction(heading) * (s - self.corners[k]) + side * direction(heading + math.pi / 2)
        return float(x), float(y), heading

    def nearest(self, x: float, y: float) -> tuple[float, float]:
        """-> metres along, metres off"""
        d, i = self.tree.query([x, y])
        return float(self.s[i]), float(d)

    def side_of(self, x: float, y: float) -> tuple[float, float]:
        """-> metres along, metres to the left (negative: right)"""
        s, _ = self.nearest(x, y)
        x0, y0, h = self.at(s)
        return s, -(x - x0) * math.sin(h) + (y - y0) * math.cos(h)


# ---- shapes: each returns (vertices, triangles)

def prism(points, z0: float, z1: float):
    """A closed outline pulled up from z0 to z1, with a fan for its top: rough on concave outlines, and only ever seen from below."""
    p = np.asarray(points, float)
    if np.allclose(p[0], p[-1]):
        p = p[:-1]
    n, i = len(p), np.arange(len(p))
    j = (i + 1) % n
    v = np.vstack([np.c_[p, np.full(n, z0)], np.c_[p, np.full(n, z1)]])
    top = np.c_[np.full(n - 2, n), n + i[1:-1], n + i[2:]]
    return v, np.vstack([np.c_[i, j, n + j], np.c_[i, n + j, n + i], top])


def box(x: float, y: float, along: float, across: float, turn: float, z0: float, z1: float):
    a, b = direction(turn) * along / 2, direction(turn + math.pi / 2) * across / 2
    c = np.array([x, y])
    return prism([c - a - b, c + a - b, c + a + b, c - a + b], z0, z1)


def post(x: float, y: float, r: float, z0: float, z1: float, sides: int = 8):
    a = np.arange(sides) * 2 * math.pi / sides
    return prism(np.c_[x + r * np.cos(a), y + r * np.sin(a)], z0, z1)


def ball(x: float, y: float, z: float, r: float, half: float):
    """A tree's crown: 6 by 8 facets are enough for leaves that let half of the rays through."""
    up, round_ = np.linspace(-math.pi / 2, math.pi / 2, 7), np.arange(8) * math.pi / 4
    v = np.array([(x + r * math.cos(u) * math.cos(w), y + r * math.cos(u) * math.sin(w), z + half * math.sin(u)) for u in up for w in round_])
    t = [(a * 8 + b, a * 8 + (b + 1) % 8, a * 8 + 8 + (b + 1) % 8) for a in range(6) for b in range(8)]
    t += [(a * 8 + b, a * 8 + 8 + (b + 1) % 8, a * 8 + 8 + b) for a in range(6) for b in range(8)]
    return v, np.array(t)


def thing(kind: str, x: float, y: float, turn: float, z: float) -> list:
    """What stands on a walk or beside it. Sizes are ordinary ones, not measured here."""
    if kind == "chair":
        legs = [post(x + a, y + b, .015, z, z + .45, 5) for a in (-.2, .2) for b in (-.2, .2)]
        return [*legs, box(x, y, .44, .44, turn, z + .42, z + .46), box(*(np.array([x, y]) + .2 * direction(turn)), .04, .44, turn, z + .46, z + .9)]
    if kind == "table":
        return [post(x, y, .06, z, z + .7), post(x, y, .60, z + .70, z + .75, 12)]
    if kind == "scooter":
        front = np.array([x, y]) + .5 * direction(turn)
        return [box(x, y, 1.1, .15, turn, z + .08, z + .16), post(*front, .025, z, z + 1.1, 5), box(*front, .05, .45, turn, z + 1.05, z + 1.1)]
    if kind == "bicycle":
        return [box(x, y, 1.7, .06, turn, z, z + .7), box(x, y, .15, .5, turn, z + .9, z + 1.0)]
    if kind == "barrier":
        return [box(x, y, .4, 6.0, turn, z, z + 1.0)]
    sizes = {"bin": (.55, .55, 1.0), "bag": (.35, .25, .30), "sign": (.60, .60, 1.1), "low box": (.30, .30, .12),
             "slab_bench": (1.8, .5, .45), "bench": (.5, 1.6, .8), "wheel_stop": (.15, 1.8, .12), "picnic_table": (1.8, 1.5, .75), "round_table": (.8, .8, .75)}
    along, across, height = sizes[kind]
    return [box(x, y, along, across, turn, z, z + height)]


@dataclass
class Step:
    """A lip as the ground sees it. The slab beside it is lifted by `height` at the joint and level again SLAB metres on."""
    s: float
    height: float                                      # m; above 0: a step up on the way to Calumet Hall
    skew: float                                        # rad
    left: float                                        # it reaches from `right` to `left` metres beside the line
    right: float
    x: float = 0.0
    y: float = 0.0
    heading: float = 0.0                               # of its normal

    def over(self, x: np.ndarray, y: np.ndarray) -> np.ndarray:
        """How much higher the ground is there."""
        c, q = math.cos(self.heading), math.sin(self.heading)
        along, across = (x - self.x) * c + (y - self.y) * q, -(x - self.x) * q + (y - self.y) * c
        if self.height < 0:
            along = -along
        inside = (along >= 0) & (along < SLAB) & (across <= self.left) & (across >= self.right)
        return np.where(inside, abs(self.height) * (1 - along / SLAB), 0.0)

    def wedge(self, z: float):
        """The lifted slab: a vertical face at the joint and a slope back down"""
        way = 1 if self.height > 0 else -1
        a, b = direction(self.heading) * way * SLAB, direction(self.heading + math.pi / 2)
        c, h = np.array([self.x, self.y]), abs(self.height)
        r, q = c + b * self.right, c + b * self.left
        v = [(*r, z - .01), (*q, z - .01), (*r, z + h), (*q, z + h), (*(r + a), z), (*(q + a), z)]
        return np.array(v), np.array([(0, 1, 3), (0, 3, 2), (2, 3, 5), (2, 5, 4), (0, 2, 4), (1, 5, 3)])


class Heights:
    """The model's ground: square cells, smooth where neighbours nearly agree (ramps) and a vertical face where they do not (curbs).

    The model's grid has the kerbs but not the kerb ramps, which lie on top of it as slabs of their own (truth.json). Each ramp is a patch of
    finer cells here.
    """

    def __init__(self, z: np.ndarray, corner, ramps: tuple | list = (), curb: float = 0.0):
        """z: m, rows going south, columns east; corner: x of the west edge, y of the north edge, size of a cell"""
        self.x0, self.y1, self.res = (float(v) for v in corner)
        self.z = z
        pad = np.pad(self.z, 1, "edge")
        rows, cols = self.z.shape
        self.corner_z = np.empty((rows, cols, 2, 2))          # each cell's own height at its NW, NE, SW, SE corners
        for a in (0, 1):
            for b in (0, 1):
                near = np.stack([pad[1 + da:rows + 1 + da, 1 + db:cols + 1 + db] for da in (0, 2 * a - 1) for db in (0, 2 * b - 1)])
                same = np.abs(near - self.z) < CURB
                self.corner_z[:, :, a, b] = (near * same).sum(0) / same.sum(0)
        self.patches: list[tuple[slice, slice, Heights]] = []
        self.patches = [self._patch(r, curb) for r in ramps]
        self.which = np.zeros(self.z.shape, np.int16)         # the patch a cell belongs to, from 1 on
        for i, (r, c, _) in enumerate(self.patches, 1):
            self.which[r, c] = i

    def _patch(self, ramp: dict, curb: float) -> tuple[slice, slice, Heights]:
        """-> the rows and columns of the cells it replaces, and the finer ground there"""
        foot, up = np.array(ramp["bottom"]), np.array(ramp["uphill"])
        side, half = np.array([-up[1], up[0]]), ramp["surface_width_m"] / 2 + ROUND_RAMP
        ends = np.array([foot + a * up + b * side for a in (-ROUND_RAMP, ramp["length_m"] + LANDING + ROUND_RAMP) for b in (-half, half)])
        c0, c1 = np.floor((ends[:, 0].min() - self.x0) / self.res), np.ceil((ends[:, 0].max() - self.x0) / self.res)
        r0, r1 = np.floor((self.y1 - ends[:, 1].max()) / self.res), np.ceil((self.y1 - ends[:, 1].min()) / self.res)
        c0, c1, r0, r1 = int(max(c0, 0)), int(min(c1, self.z.shape[1])), int(max(r0, 0)), int(min(r1, self.z.shape[0]))
        n = round(self.res / FINE)
        r, c = np.mgrid[0:(r1 - r0) * n, 0:(c1 - c0) * n]
        x, y = self.x0 + c0 * self.res + (c + .5) * FINE, self.y1 - r0 * self.res - (r + .5) * FINE
        along, across = (x - foot[0]) * up[0] + (y - foot[1]) * up[1], np.abs((x - foot[0]) * side[0] + (y - foot[1]) * side[1])
        slope, ground = np.clip(along / ramp["length_m"], 0, 1) * curb, self.at(x, y)
        cut = (along > -.5) & (along < ramp["length_m"] + LANDING) & (across < ramp["width_m"] / 2)       # here the kerb is taken out
        on = (along > 0) & (along < ramp["length_m"] + LANDING) & (across < ramp["surface_width_m"] / 2)
        z = np.where(cut, slope, np.where(on, np.maximum(ground, slope), ground))
        return slice(r0, r1), slice(c0, c1), Heights(z, (self.x0 + c0 * self.res, self.y1 - r0 * self.res, FINE))

    def at(self, x, y) -> np.ndarray:
        x, y = np.asarray(x, float), np.asarray(y, float)
        u, v = (x - self.x0) / self.res, (self.y1 - y) / self.res
        c, r = np.minimum(np.maximum(u.astype(int), 0), self.z.shape[1] - 1), np.minimum(np.maximum(v.astype(int), 0), self.z.shape[0] - 1)
        fu, fv, k = np.minimum(np.maximum(u - c, 0), 1), np.minimum(np.maximum(v - r, 0), 1), self.corner_z[r, c]
        north, south = k[..., 0, 0] * (1 - fu) + k[..., 0, 1] * fu, k[..., 1, 0] * (1 - fu) + k[..., 1, 1] * fu
        z = np.asarray(north * (1 - fv) + south * fv)
        which = self.which[r, c] if self.patches else np.zeros(1, int)
        for i in np.unique(which) if which.any() else ():
            if i:
                z = np.where(which == i, self.patches[i - 1][2].at(x, y), z)
        return z

    def mesh(self, keep: np.ndarray):
        """keep: which cells; the others are left out. The ramps' patches come on top, whole."""
        keep = keep.copy()
        for rows, cols, _ in self.patches:
            keep[rows, cols] = False
        r, c = np.nonzero(keep)
        x, y, k = self.x0 + c * self.res, self.y1 - r * self.res, self.corner_z[r, c]
        n, e = len(r), self.res
        v = np.stack([np.c_[x, y, k[:, 0, 0]], np.c_[x + e, y, k[:, 0, 1]], np.c_[x, y - e, k[:, 1, 0]], np.c_[x + e, y - e, k[:, 1, 1]]], 1).reshape(-1, 3)
        q = np.arange(n)[:, None] * 4
        t = [q + [0, 2, 1], q + [1, 2, 3]]
        index = np.full(keep.shape, -1)
        index[r, c] = np.arange(n)
        beyond = np.pad(index, ((0, 1), (0, 1)), constant_values=-1)                # nothing lies past the last row and column
        for (mine, theirs), other in ((((1, 3), (0, 2)), beyond[:-1, 1:]), (((2, 3), (0, 1)), beyond[1:, :-1])):
            m = other[r, c]
            step = np.flatnonzero(m >= 0)
            a, b = step * 4, m[step] * 4
            open_ = np.abs(v[a + mine[0], 2] - v[b + theirs[0], 2]) + np.abs(v[a + mine[1], 2] - v[b + theirs[1], 2]) > 1e-6
            a, b = a[open_], b[open_]
            t += [np.c_[a + mine[0], a + mine[1], b + theirs[0]], np.c_[a + mine[1], b + theirs[1], b + theirs[0]]]
        fine = [p.mesh(np.ones(p.z.shape, bool)) for _, _, p in self.patches]
        return together([(v, np.vstack(t)), *fine])


def together(parts: list):
    """Several (vertices, triangles) as one"""
    starts = np.cumsum([0, *(len(v) for v, _ in parts[:-1])])
    return np.vstack([v for v, _ in parts]), np.vstack([t + k for (_, t), k in zip(parts, starts)])


class Campus:
    """One trip's campus: the model, plus this trip's lips, parked cars and things on the walk."""

    def __init__(self, trip: dict, file: Path = MODEL):
        with np.load(file) as f:
            self.model = json.loads(str(f["things"]))
            self.heights = Heights(f["z_mm"] / 1000, f["corner"], self.model["ramps"], self.model["curb"])
        self.line = Line(self.model["route"])
        self.width = float(trip["walk"]["width_m"])
        self.steps = [self._step(q) for q in trip["lips"]]
        rows, cols = self.heights.z.shape
        r, c = np.mgrid[0:rows, 0:cols]
        x, y = self.heights.x0 + (c + .5) * self.heights.res, self.heights.y1 - (r + .5) * self.heights.res
        self.off = self.line.tree.query(np.c_[x.ravel(), y.ravel()])[0].reshape(rows, cols)      # m from the route, per cell
        ground = self.heights.mesh(self.off < 32)
        solid, crowns = self._buildings(), []
        self._furniture(solid, crowns)
        solid += self._cars(trip["cars"])
        self.things = [self._place(q) for q in trip["things"]]
        for q in self.things:
            solid += thing(q["kind"], q["x"], q["y"], q["turn"], q["z"])
        self.solid = Mesh(*together(solid))
        wedges = [s.wedge(float(self.heights.at(s.x, s.y))) for s in self.steps]
        v, t = together([ground, *wedges, *solid, *crowns])
        self.first_crown = len(t) - sum(len(q[1]) for q in crowns)
        self.first_solid = len(ground[1]) + sum(len(q[1]) for q in wedges)
        self.mesh = Mesh(v, t)

    # ---- building it
    def _step(self, q: dict) -> Step:
        half = self.width / 2 + .4
        left, right = {"all": (half, -half), "left": (half, 0.0), "right": (0.0, -half)}[q["side"]]
        x, y, h = self.line.at(q["s"])
        return Step(q["s"], q["height_mm"] / 1000, math.radians(q["skew_deg"]), left, right, x, y, h + math.radians(q["skew_deg"]))

    def _place(self, q: dict) -> dict:
        x, y, h = self.line.at(q["s"], q["side_m"])
        return {**q, "x": x, "y": y, "turn": h + math.radians(q["turn_deg"]), "z": float(self.heights.at(x, y))}

    def _buildings(self) -> list:
        m, out = self.model, []
        open_below = {w["building"]: w["rects"] for w in m["ground_floor_walls"]}
        for b in m["buildings"]:
            rects = open_below.get(b["name"])
            if rects is None:
                out.append(prism(b["pts"], -.5, b["height"]))
                continue
            out.append(prism(b["pts"], 3.0, b["height"]))      # the walls below stand further in: a covered walk runs under it
            out += [prism([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], -.5, 3.0) for x0, y0, x1, y1 in rects]
        for r in m["roofs"]:                                    # the prisms have no floor: this is what the lidar sees from under the roof
            out.append(prism(r["pts"], r["clear_height_m"], r["clear_height_m"] + .02))
        for w in m["walls"]:
            (x0, y0), (x1, y1) = w["line"]
            out.append(box((x0 + x1) / 2, (y0 + y1) / 2, math.hypot(x1 - x0, y1 - y0), w["thickness_m"], math.atan2(y1 - y0, x1 - x0), -.5, w["height_m"] + .15))
        out += [prism(p["pts"], -.5, p["top_m"] + .15) for p in m["platforms"]]
        return out

    def _furniture(self, solid: list, crowns: list) -> None:
        for c in self.model["furniture"]:
            x, y, r = c["x"], c["y"], c["radius"]
            off = self.line.nearest(x, y)[1]
            if off > 45 or off < r + .3:                        # a trunk drawn on the route's line itself would be a mistake of the model
                continue
            z = float(self.heights.at(x, y))
            if c["kind"] == "tree":
                height = 25 * r + 3                             # the export gives the trunk only
                solid.append(post(x, y, r, z - .2, z + height / 2, 7))
                crowns.append(ball(x, y, z + .66 * height, .25 * height, .34 * height))
            elif c["kind"] in ("column", "bell tower"):
                solid.append(post(x, y, r / 1.4, z - .2, 3.0 if c["kind"] == "column" else 20.0))
            elif "yaw" in c:
                solid += thing(c["kind"], x, y, c["yaw"], z)

    def _cars(self, cars: dict) -> list:
        """Parked cars on a grid of stalls in the mapped car parks, 55 % full. `changed` of the stalls are drawn anew for this trip; the rest
        stands as it did when the map was made."""
        usual, new = np.random.default_rng(5001), np.random.default_rng([cars["seed"], 7])
        out = []
        for lot in self.model["parking"]:
            p = np.array(lot)
            for y in np.arange(p[:, 1].min() + 3, p[:, 1].max() - 2, 9.0):
                for x in np.arange(p[:, 0].min() + 2, p[:, 0].max() - 2, 2.7):
                    draw, again = usual.random(5), new.random(6)
                    taken, size, dx, dy, tall = again[1:] if again[0] < cars["changed"] else draw
                    if taken > .55 or not self._stall(x, y):
                        continue
                    cx, cy, z = x + (dx - .5) * .5, y + (dy - .5) * .8, float(self.heights.at(x, y))
                    long, wide, high = 4.2 + .9 * size, 1.75 + .2 * size, 1.4 + .45 * tall
                    out.append(box(cx, cy, wide, long, 0, z + .25, z + .6 * high))
                    out.append(box(cx, cy - .2, .85 * wide, .55 * long, 0, z + .6 * high, z + high))
        return out

    def _stall(self, x: float, y: float) -> bool:
        """A whole car fits there on car surface, off the route"""
        corners = np.array([(x + a, y + b) for a in (-1, 0, 1) for b in (-2.4, 0, 2.4)])
        off = self.line.tree.query([x, y])[0]
        return 4.0 < off < 45 and bool((self.heights.at(corners[:, 0], corners[:, 1]) < .02).all())

    # ---- asking it
    def ground(self, x, y) -> np.ndarray:
        z = self.heights.at(x, y)
        for s in self.steps:
            z = z + s.over(np.asarray(x, float), np.asarray(y, float))
        return z

    def flush(self, s: float) -> float:
        """m from the line to the walk's edge, or to a kerb if one is nearer: what somebody who maps the walk would call walk"""
        x, y, h = self.line.at(s)
        side = np.arange(.05, self.width / 2 + .05, .05)
        z = [self.heights.at(x - way * side * math.sin(h), y + way * side * math.cos(h)) for way in (1, -1)]
        step = np.flatnonzero((np.abs(np.array(z) - self.heights.at(x, y)) > KERB).any(0))
        return float(side[step[0]] - .05) if len(step) else self.width / 2

    def cast(self, origins: np.ndarray, rays: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """-> range (inf: nothing within reach), whether it hit a tree's crown"""
        r, k, _ = self.mesh.cast(origins, rays)
        return np.where(r < CASTS + 5, r, np.inf), k >= self.first_crown

    def free_beside(self, q: dict) -> float:
        """m of walk left on the wider side of a thing on it (0 for a barrier). For the report: could the cart have passed?"""
        along, across = {"barrier": (.4, 6.0), "bicycle": (1.7, .5), "scooter": (1.1, .45), "table": (1.2, 1.2), "low box": (.3, .3), "bag": (.35, .25)}.get(q["kind"], (.55, .55))
        a = math.radians(q["turn_deg"])
        half = (along * abs(math.sin(a)) + across * abs(math.cos(a))) / 2
        return max(0.0, self.width / 2 + abs(q["side_m"]) - half)
