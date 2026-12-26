#!/usr/bin/env python3
"""From every building entrance, can the cart roll on pavement to every other entrance? (no simulator, no Unity)

    python tests/campus_paths_check.py --dir <build>/out --from <build>/work [--json out.json] [--against old.json]

FROZEN: `VERSION` below names the rules. Compare two builds only under the same version; a change of a rule or a
number raises the version and both builds are run again. Reads a finished build only (never the source yaml):
  * entrances: every door of campus_landmarks_manifest.json, and of campus_buildings_manifest.json where the
    landmarks do not stand in for its leaf (those come from worlds_src building details and Street View notes);
  * surfaces: the drawn ground layer (campus_ground.glb: walks, plazas, ramps, roads, car parks, pads, lawns, slabs);
  * heights and obstacles: the colliders (campus.glb Collision and Furniture, campus_buildings.glb and
    campus_landmarks.glb colliders). Parked cars and people are left out (they move);
  * the route graph and the planned route (g.geojson, route.json): checked against the ground, never trusted;
  * the cart: params/cart.yaml (half width, height, caster, motors).

Two classes, never added together:
  FAULTS (the model): door_no_path, door_blocked, gap (a walk stops on grass, paving straight on within 4 m), short_of_wall
    (a walk stops on grass before a building), dead_end (a walk stops on grass, nothing ahead: real or not, look),
    island (paving the cart cannot roll off without grass), link_off_pavement (a route link over grass or
    through something solid).
  REAL (never a fault): lip, curb, slope, door_step, door_above_ground on the links and at the doors, with height and place.
    Real here means "a level change the model holds on purpose", not "measured on site".

Every finding has an id (kind + place in whole metres, or door or link name) and e, n. `--against` keeps the id of an
earlier finding of the same kind within 3 m, and lists which are gone and which are new. Exit 1 if the planned
route has a fault or its two doors are not joined; the campus-wide counts are reported, to fall each round.
Limits: 10 cm cells, so a seam under about 10 cm is not seen; the shape is a disc of the cart's half width, so a
place too tight to turn in can pass. `--selftest` plants five known faults and shows they are found. Simulation only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np
import pygltflib
import yaml
from scipy import ndimage, sparse
from scipy.sparse import csgraph

ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.0"
M = 0.10                    # m a cell (chosen)
C = 2                       # path-search cells are C x C cells
LAWN, ROAD, WALK, PLAZA, PAD, SLAB, RAMP = 1, 2, 3, 4, 5, 6, 7
LAYERS = [("ground_lawn", LAWN), ("ground_lawn_low", LAWN), ("ground_grades", LAWN), ("ground_roads", ROAD),
          ("ground_car_parks", ROAD), ("ground_walks", WALK), ("ground_plazas", PLAZA), ("ground_ramps", RAMP),
          ("ground_warning_domes", RAMP), ("ground_pads", PAD)]
AHEAD = 4.0                 # m: how far past a walk's end to look for paving (chosen)
CORRIDOR = 4.0              # m: a fault this near the planned route counts for it (chosen)
LIP_SEEN = 0.005            # m: a step under this is not listed (ADA 303 allows 6.4 mm vertical)
SLOPE_SEEN = 0.05           # 5 %: ADA 403.3, above it a walk is a ramp
RUN_SEEN = 0.5              # m of a link off the pavement before it counts (chosen)
ISLAND_M2 = 3.0             # smaller paved scraps the cart cannot stand on are left out (chosen)
PAD_M2, PAD_GAP = 10.0, 1.0 # a smaller paved spot farther than this from the network is a furniture pad: listed, not counted
DOOR_UP = 0.6               # m above road level: a door over this is not at the ground (docks, bridges)
COMP = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def cart_limits() -> dict:
    """Half width and height as the params have them; the step and slope it climbs, worked out from them."""
    c = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    mass = c["body"]["mass"] + 2 * (c["wheel"]["mass"] + c["caster"]["wheel_mass"] + c["caster"]["fork_mass"]) + c["mass_budget"]["payload_max"]
    push = 2 * c["drivetrain"]["motor"]["continuous_torque"] / c["wheel"]["radius"]
    return {"half_width_m": c["footprint"]["half_width"], "height_m": c["envelope"]["height"],
            # the 150 mm casters cross 20 mm at 0.6 m/s (CLAUDE.md section 6, simulation); scaled with their radius
            "step_m": round(0.020 * c["caster"]["radius"] / 0.075, 4),
            "slope": round(math.tan(math.asin(min(1.0, push / (mass * 9.81)))), 3)}   # on the motors' continuous torque


class Glb:
    def __init__(self, path: Path):
        self.g = pygltflib.GLTF2.load(str(path))
        self.blob = self.g.binary_blob()
        self.nodes = {n.name: n for n in self.g.nodes if n.mesh is not None}

    def acc(self, i):
        a, dt = self.g.accessors[i], None
        v, dt, k = self.g.bufferViews[a.bufferView], np.dtype(COMP[a.componentType]), NC[a.type]
        o, st = (v.byteOffset or 0) + (a.byteOffset or 0), v.byteStride or dt.itemsize * k
        raw = np.frombuffer(self.blob, dt, (st * (a.count - 1)) // dt.itemsize + k, o)
        return np.lib.stride_tricks.as_strided(raw, (a.count, k), (st, dt.itemsize))

    def tris(self, name):
        """(k, 3, 3) campus triangles (e, n, u) of one node (nodes that turn or scale are never asked for)."""
        n, out = self.nodes[name], []
        t = np.array(n.translation or [0, 0, 0], float)
        for p in self.g.meshes[n.mesh].primitives:
            P = self.acc(p.attributes.POSITION).astype(float) + t
            T = P[self.acc(p.indices).ravel().astype(np.int64)].reshape(-1, 3, 3)
            out.append(np.stack([-T[..., 0], T[..., 2], T[..., 1]], -1))
        return np.concatenate(out) if out else np.zeros((0, 3, 3))


class Grid:
    def __init__(self, x0, y1, w, h):
        self.x0, self.y1, self.w, self.h = x0, y1, w, h

    def px(self, P):
        """cv2 fixed-point pixel coordinates (4 bits), cell centres at whole numbers."""
        return np.round(np.stack([(P[..., 0] - self.x0) / M - .5, (self.y1 - P[..., 1]) / M - .5], -1) * 16).astype(np.int32)

    def rc(self, x, y, k=1):
        return (np.clip(((self.y1 - np.asarray(y)) / (M * k)).astype(int), 0, self.h // k - 1),
                np.clip(((np.asarray(x) - self.x0) / (M * k)).astype(int), 0, self.w // k - 1))

    def xy(self, r, c, k=1):
        return self.x0 + (np.asarray(c) + .5) * M * k, self.y1 - (np.asarray(r) + .5) * M * k


def fill(img, g: Grid, T, value):
    for q in g.px(T):
        cv2.fillConvexPoly(img, q, value, shift=4)


def put_heights(H, g: Grid, T):
    """The highest up-facing collider under 1 m at every cell. Flat triangles from low to high, then the sloping ones."""
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    L = np.linalg.norm(N, axis=1)
    T, N = T[L > 1e-9], N[L > 1e-9] / L[L > 1e-9, None]
    k = (np.abs(N[:, 2]) > .5) & (T[..., 2].max(1) < 1.0)
    T, N = T[k], N[k]
    flat = np.ptp(T[..., 2], axis=1) < .002
    F = T[flat]
    F = F[np.argsort(F[:, 0, 2], kind="stable")]
    for q, z in zip(g.px(F), F[:, :, 2].max(1)):
        cv2.fillConvexPoly(H, q, float(z), shift=4)
    for t, n in zip(T[~flat], N[~flat]):
        q = g.px(t[None])[0]
        lo, hi = np.maximum(q.min(0) // 16 - 1, 0), q.max(0) // 16 + 2
        sub = H[lo[1]:hi[1], lo[0]:hi[0]]
        if not sub.size:
            continue
        m = np.zeros(sub.shape, np.uint8)
        cv2.fillConvexPoly(m, q - lo.astype(np.int32) * 16, 1, shift=4)
        r, c = np.nonzero(m)
        x, y = g.xy(r + lo[1], c + lo[0])
        z = np.clip(t[0, 2] - (n[0] * (x - t[0, 0]) + n[1] * (y - t[0, 1])) / n[2], t[:, 2].min(), t[:, 2].max())
        sub[r, c] = np.maximum(sub[r, c], z)


def put_solids(S, g: Grid, T, top):
    """Whatever solid the cart's body would meet: the colliders cut level at five heights over the raised ground."""
    for z in np.linspace(.35, .15 + top, 5):
        d = T[..., 2] - z
        for t, s in zip(T[(d.min(1) < 0) & (d.max(1) >= 0)], d[(d.min(1) < 0) & (d.max(1) >= 0)]):
            p = [t[a] + (t[b] - t[a]) * (s[a] / (s[a] - s[b])) for a, b in ((0, 1), (1, 2), (2, 0)) if (s[a] < 0) != (s[b] < 0)]
            q = g.px(np.array(p))
            cv2.line(S, q[0].tolist(), q[1].tolist(), 1, 1, shift=4)


class Campus:
    """The built campus as rasters, with its doors and links. `edit` (selftest) may change them before the checks."""

    def __init__(self, out: Path, work: Path):
        self.cart = cart_limits()
        man = {k: json.loads((out / f"campus{k}_manifest.json").read_text()) for k in ("", "_ground", "_buildings", "_landmarks")}
        self.commit = man["_ground"].get("source_commit")
        ground = Glb(out / "campus_ground.glb")
        base = ground.tris("ground_lawn")
        roads = ground.tris("ground_roads")
        lo = np.minimum(base[..., :2].min((0, 1)), roads[..., :2].min((0, 1)))
        hi = np.maximum(base[..., :2].max((0, 1)), roads[..., :2].max((0, 1)))
        x0, y0, x1, y1 = math.floor(lo[0]), math.floor(lo[1]), math.ceil(hi[0]), math.ceil(hi[1])
        self.g = g = Grid(x0, y1, round((x1 - x0) / M), round((y1 - y0) / M))
        self.cls = np.zeros((g.h, g.w), np.uint8)
        for name, v in LAYERS:
            if name in ground.nodes:
                fill(self.cls, g, ground.tris(name), v)
        for name in ground.nodes:
            if name.startswith("ground_slab_"):
                fill(self.cls, g, ground.tris(name), SLAB)
        # the drawn surfaces meet at curb faces and seams a cell wide: those take the neighbour's class
        near = cv2.dilate(self.cls, np.ones((3, 3), np.uint8))
        self.cls = np.where(self.cls == 0, near, self.cls)
        # colliders: the truth's ground and furniture, then the buildings, then the landmarks that stand in for them
        gone = set(man["_landmarks"]["replaces_nodes"])
        src = [(Glb(out / "campus.glb"), [n["name"] for n in man[""]["nodes"] if n.get("group") in ("Collision", "Furniture") and n["collider"] != "none"]),
               (Glb(out / "campus_buildings.glb"), [n["name"] for n in man["_buildings"]["nodes"] if n["collider"] == "mesh" and n["name"] not in gone]),
               (Glb(out / "campus_landmarks.glb"), [n["name"] for n in man["_landmarks"]["nodes"] if n["collider"] == "mesh"])]
        self.H = np.zeros((g.h, g.w), np.float32)
        self.S = np.zeros((g.h, g.w), np.uint8)
        self.houses = np.zeros((g.h, g.w), np.uint8)
        built = np.zeros((g.h, g.w), np.float32)
        tops = {True: [], False: []}
        for glb, names in src:
            for name in names:
                if name not in glb.nodes:
                    continue
                T = glb.tris(name)
                tops[name.startswith("collision_")].append(T)
                if not name.startswith("collision_") or "trunks" in name:
                    put_solids(self.houses if name.startswith("lmk_houses") else self.S, g, T, self.cart["height_m"])
        self.S |= self.houses
        put_heights(self.H, g, np.concatenate(tops[True]))
        put_heights(built, g, np.concatenate(tops[False]))
        # a landing or step a landmark lays over the lawn is something to roll on, not lawn
        # (up to a step high: more than that is a seat wall or a planter's rim, and stays grass with something solid on it)
        self.cls[(built > self.H + .01) & (built < self.H + .20) & (self.cls == LAWN)] = PAD
        self.H = np.maximum(self.H, built)
        b_name = {b["id"]: b["name"] for b in man[""]["buildings"]}
        self.doors = []
        for d in man["_landmarks"]["doors"] + [d for d in man["_buildings"]["doors"] if not set(d["leaf_nodes"]) <= gone]:
            nx, ny = d["normal_e"], d["normal_n"]
            k = math.hypot(nx, ny) or 1.0
            self.doors.append({"id": d["id"], "building": b_name.get(d["building_id"], d["building_id"]), "e": d["centre"]["e"], "n": d["centre"]["n"],
                               "nx": nx / k, "ny": ny / k, "u": d["centre"]["u"], "width": d["width_m"], "kind": d["kind"]})
        geo = json.loads((work / "g.geojson").read_text())
        self.route = json.loads((work / "route.json").read_text())
        self.links, pairs = [], set()
        for f in geo["features"]:
            if f["geometry"]["type"] != "MultiLineString":
                continue
            p = f["properties"]
            key = (min(p["startid"], p["endid"]), max(p["startid"], p["endid"]), p["metadata"]["length_m"])
            on = p["id"] in self.route["edge_ids"]
            if key in pairs:
                if on:
                    next(l for l in self.links if l["key"] == key)["route"] = True
                continue
            pairs.add(key)
            self.links.append({"key": key, "route": on, "indoor": bool(p["metadata"].get("indoor")), "name": p["metadata"].get("name") or "",
                               "pts": [q for ln in f["geometry"]["coordinates"] for q in ln]})

    # ------------------------------------------------------------------ helpers
    def sample(self, img, x, y):
        r, c = self.g.rc(x, y)
        return img[r, c]

    def leaves(self, img, value=1):
        for d in self.doors:
            w = d["width"] / 2 + .05
            q = self.g.px(np.array([[d["e"] - d["ny"] * w, d["n"] + d["nx"] * w], [d["e"] + d["ny"] * w, d["n"] - d["nx"] * w]]))
            cv2.line(img, q[0].tolist(), q[1].tolist(), value, 2, shift=4)


def clear_of(bad, r):
    """True where a disc of radius r (m) touches nothing in `bad`. Half a cell is given back for the drawing's rounding."""
    return cv2.distanceTransform((bad == 0).astype(np.uint8), cv2.DIST_L2, 5) * M > r - M / 2


def lattice(cost):
    """Eight-neighbour graph over the finite cells of `cost` (metres a metre). (matrix, node number per cell)"""
    ok = np.isfinite(cost)
    num = np.full(cost.shape, -1, np.int32)
    num[ok] = np.arange(ok.sum())
    I, J, W = [], [], []
    h, w = cost.shape
    for dr, dc in ((0, 1), (1, 0), (1, 1), (1, -1)):
        a = (slice(0, h - dr), slice(max(0, -dc), w - max(0, dc)))
        b = (slice(dr, h), slice(max(0, dc), w - max(0, -dc)))
        k = ok[a] & ok[b]
        I.append(num[a][k]); J.append(num[b][k])
        W.append(((cost[a][k] + cost[b][k]) / 2 * math.hypot(dr, dc) * M * C).astype(np.float32))
    n = int(ok.sum())
    return sparse.coo_matrix((np.concatenate(W), (np.concatenate(I), np.concatenate(J))), (n, n)).tocsr(), num


def coarse(mask, how):
    h, w = mask.shape[0] // C * C, mask.shape[1] // C * C
    b = mask[:h, :w].reshape(h // C, C, w // C, C)
    return b.any((1, 3)) if how == "any" else b.all((1, 3))


def finding(kind, e, n, text, **kw):
    return {"id": kw.pop("id", None) or f"{kind}-{round(e)}_{round(n)}", "kind": kind, "e": round(float(e), 1), "n": round(float(n), 1), "text": text, **kw}


# ---------------------------------------------------------------------- the check
def check(k: Campus) -> dict:
    g, cart = k.g, k.cart
    r = cart["half_width_m"]
    paved = k.cls >= ROAD
    walls = k.S.copy()
    solid = walls.copy()
    k.leaves(solid)                                                  # doors shut: no way through a building
    faults, real = [], []

    # where the cart's middle can be: on paving, clear of grass and of everything solid
    can = clear_of(~paved, r) & clear_of(solid, r)
    lab, n = ndimage.label(can, np.ones((3, 3)))
    size = np.bincount(lab.ravel())
    size[0] = 0
    main = int(size.argmax())
    net = lab == main
    # the same, never over a step the cart cannot climb
    step = np.zeros_like(k.cls)
    dz = np.abs(np.diff(k.H, axis=0)) > cart["step_m"]
    step[1:][dz] = 1
    dz = np.abs(np.diff(k.H, axis=1)) > cart["step_m"]
    step[:, 1:][dz] = 1
    lab2, _ = ndimage.label(can & clear_of(step, r), np.ones((3, 3)))

    # ---- doors
    netc = coarse(net, "any")
    solidc = ~coarse(clear_of(walls, r * .8), "any")                 # doors open here: a door behind a door is seen
    shutc = ~coarse(clear_of(solid, r * .8), "any")
    pavec = coarse(paved, "all")
    doors = []
    for d in k.doors:
        row = {"id": d["id"], "building": d["building"], "kind": d["kind"], "e": round(d["e"], 1), "n": round(d["n"], 1), "state": "", "lawn_m": 0.0}
        doors.append(row)
        a = np.arange(r + .1, r + .75, M)                            # the cart in front of the door
        px, py = d["e"] + d["nx"] * a, d["n"] + d["ny"] * a
        on = k.sample(net, px, py)
        row["step_free_part"] = 0
        ground = k.sample(k.H, d["e"] + d["nx"] * np.arange(.15, 1.6, M), d["n"] + d["ny"] * np.arange(.15, 1.6, M))
        if d["u"] > DOOR_UP:
            row["state"] = "above the ground"
            real.append(finding("door_above_ground", d["e"], d["n"], f"{d['building']}: door {d['u']:.2f} m up (a dock, stairs or a bridge)", id=f"door_above_ground-{d['id']}", height_m=round(d["u"], 2)))
            continue
        firm = k.sample(k.cls, d["e"] + d["nx"] * np.arange(.15, 1.6, M), d["n"] + d["ny"] * np.arange(.15, 1.6, M)) >= ROAD
        s = float(np.abs(np.diff(ground))[firm[1:] & firm[:-1]].max(initial=0))
        if s > LIP_SEEN:
            real.append(finding("door_step", d["e"], d["n"], f"{d['building']}: {s * 1000:.0f} mm step within 1.5 m of the door", id=f"door_step-{d['id']}", height_m=round(s, 3)))
        if on.any():
            row["state"] = "reached"
            v = k.sample(lab2, px, py)
            row["step_free_part"] = int(np.bincount(v[v > 0]).argmax()) if (v > 0).any() else 0
            continue
        # not reached: the way out with the least grass, in a 60 m window
        R0, C0 = g.rc(d["e"] + d["nx"] * (r + .15), d["n"] + d["ny"] * (r + .15), C)
        w = int(30 / (M * C))
        r0, c0 = max(0, int(R0) - w), max(0, int(C0) - w)
        win = (slice(r0, int(R0) + w), slice(c0, int(C0) + w))
        best = None
        for shut, blocked in ((True, shutc[win]), (False, solidc[win])):
            blocked = blocked.copy()
            i, j = int(R0) - r0, int(C0) - c0
            blocked[max(0, i - 1):i + 2, max(0, j - 1):j + 2] = False
            cost = np.where(pavec[win], 1.0, 25.0)
            cost[blocked] = np.inf
            G, num = lattice(cost)
            dist, pred = csgraph.dijkstra(G, directed=False, indices=int(num[i, j]), return_predecessors=True)
            goal = np.nonzero(netc[win] & ~blocked)
            dg = dist[num[goal]]
            if len(dg) and np.isfinite(dg.min()):
                at, cells = int(num[goal][dg.argmin()]), []
                back = np.argwhere(num >= 0)
                while at >= 0:
                    cells.append(back[at])
                    at = int(pred[at])
                cells = np.array(cells[::-1])
                grass = ~pavec[win][cells[:, 0], cells[:, 1]]
                best = (shut, cells, grass)
                break
        if best is None:
            row["state"] = "blocked"
            faults.append(finding("door_blocked", d["e"], d["n"], f"{d['building']}: something solid shuts the door in", id=f"door_blocked-{d['id']}"))
            continue
        shut, cells, grass = best
        # a coarse cell is grass if any of it is, so an edge alone is not a strip: read the fine cells along the way
        x, y = g.xy(cells[:, 0] + r0, cells[:, 1] + c0, C)
        lawn = k.sample(k.cls, x, y) < ROAD
        m = float(lawn.sum()) * M * C
        row["lawn_m"] = round(m, 1)
        if not shut:
            row["state"] = "behind another door"
        elif m < .15:
            row["state"] = "narrow"
            faults.append(finding("door_blocked", d["e"], d["n"], f"{d['building']}: paving reaches the door but not {2 * r:.2f} m wide and clear", id=f"door_blocked-{d['id']}"))
        else:
            row["state"] = "no path"
            i = int(np.nonzero(lawn)[0][0])
            faults.append(finding("door_no_path", d["e"], d["n"], f"{d['building']}: {m:.1f} m of grass between the door and the paving, first at ({x[i]:.1f}, {y[i]:.1f})", id=f"door_no_path-{d['id']}", grass_m=round(m, 1)))
    k.door_rows = doors

    # ---- walk ends: a ring round every point on a walk's middle; paving on one side only is the end of a strip
    strip = np.isin(k.cls, (WALK, PLAZA, RAMP, PAD))
    edt = cv2.distanceTransform(strip.astype(np.uint8), cv2.DIST_L2, 5) * M
    ridge = (edt >= cv2.dilate(edt, np.ones((3, 3))) - .02) & (edt > .35) & (edt < 2.5)
    R, Cc = np.nonzero(ridge)
    x, y = g.xy(R, Cc)
    hw = edt[R, Cc]
    ang = np.arange(72) * math.pi / 36
    ring = np.stack([k.sample(k.cls, x + (hw + .7) * math.cos(a), y + (hw + .7) * math.sin(a)) for a in ang], 1)
    wall = np.stack([k.sample(k.S, x + (hw + .7) * math.cos(a), y + (hw + .7) * math.sin(a)) for a in ang], 1)
    on = ring >= ROAD
    arcs = (on & ~np.roll(on, 1, 1)).sum(1)
    share = on.mean(1)
    span = np.degrees(2 * np.arcsin(np.clip(hw / (hw + .7), 0, 1))) / 360
    end = (arcs == 1) & (share < span + .14) & ((ring == 0).sum(1) == 0) & (wall.sum(1) == 0)
    x, y, hw, on = x[end], y[end], hw[end], on[end]
    back = np.arctan2((on * np.sin(ang)).sum(1), (on * np.cos(ang)).sum(1))
    fwd = back + math.pi
    if len(x):
        tip = np.zeros_like(k.cls)
        rr, cc = g.rc(x, y)
        tip[rr, cc] = 1
        cl, nc = ndimage.label(cv2.dilate(tip, np.ones((9, 9), np.uint8)))
        which = cl[rr, cc]
        for c in range(1, nc + 1):
            m = np.nonzero(which == c)[0]
            f = math.atan2(np.sin(fwd[m]).mean(), np.cos(fwd[m]).mean())
            i = m[(x[m] * math.cos(f) + y[m] * math.sin(f)).argmax()]
            t = np.arange(0, hw[i] + .7 + AHEAD, M / 2)
            best, hit = None, ""
            for off in np.radians(np.arange(-30, 31, 5)):
                ex, ey = x[i] + t * math.cos(f + off), y[i] + t * math.sin(f + off)
                s, so = k.sample(k.cls, ex, ey), k.sample(k.S, ex, ey)
                out = np.nonzero(s < ROAD)[0]
                if not len(out):
                    continue
                o = out[0]
                again = np.nonzero((s[o:] >= ROAD) | (so[o:] > 0))[0]
                if len(again):
                    a = again[0]
                    dist = a * M / 2
                    if best is None or dist < best:
                        best, hit = dist, "wall" if (so[o + a] or s[o + a] == SLAB) else "paving"
            e, nn = x[i] + hw[i] * math.cos(f), y[i] + hw[i] * math.sin(f)
            w = 2 * hw[i]
            if best is not None and best <= AHEAD:
                kind = "gap" if hit == "paving" else "short_of_wall"
                txt = f"a {w:.1f} m walk stops {best:.1f} m short of " + ("the paving ahead" if hit == "paving" else "a building")
                faults.append(finding(kind, e, nn, txt, grass_m=round(best, 1)))
            else:
                faults.append(finding("dead_end", e, nn, f"a {w:.1f} m walk ends on grass, nothing within {AHEAD:.0f} m ahead"))

    # ---- paving the cart cannot leave without crossing grass
    pl, pn = ndimage.label(paved & (walls == 0) & (k.cls != SLAB), np.ones((3, 3)))
    area = np.bincount(pl.ravel()) * M * M
    has = np.zeros(pn + 1, bool)
    has[np.unique(pl[net])] = True
    has[0] = False                                                   # building floors and grass
    room = np.zeros(pn + 1, bool)
    room[np.unique(pl[can])] = True
    boxes = ndimage.find_objects(pl)
    fl, _ = ndimage.label(solid == 0)
    outside = fl == np.bincount(fl[net]).argmax()
    pads = []
    for i in range(1, pn + 1):
        if has[i] or area[i] < ISLAND_M2 or not room[i]:
            continue
        rr, cc = np.nonzero(pl[boxes[i - 1]] == i)
        rr, cc = rr + boxes[i - 1][0].start, cc + boxes[i - 1][1].start
        p = 60
        r0, c0 = max(0, rr.min() - p), max(0, cc.min() - p)
        sub = pl[r0:rr.max() + p, c0:cc.max() + p]
        dt = cv2.distanceTransform((~has[sub]).astype(np.uint8), cv2.DIST_L2, 5) * M
        near = dt[rr - r0, cc - c0]
        j = int(near.argmin())
        ex, ey = g.xy(rr[j], cc[j])
        if not (outside[rr, cc]).any():
            continue                                                 # shut in by walls: under a building, not on the way
        if area[i] < PAD_M2 and not (has[sub].any() and near[j] <= PAD_GAP):
            pads.append(finding("pad", ex, ey, f"{area[i]:.0f} m2 pad on a lawn (a bench, table or lamp stands on such pads)", area_m2=round(float(area[i]), 1)))
            continue
        gap = f"{near[j]:.1f} m of grass from the network" if has[sub].any() else "over 6 m from the network"
        faults.append(finding("island", ex, ey, f"{area[i]:.0f} m2 of paving on its own, {gap}", area_m2=round(float(area[i]), 1)))

    # ---- route graph links: do they stay on paving, and what steps and slopes do they cross
    solid_near = ~clear_of(solid, .05)
    things, _ = ndimage.label(solid, np.ones((3, 3)))
    thing_box = ndimage.find_objects(things)

    def beside(e, n):
        """Is it a post no wider than 0.6 m, with room for the cart within 0.8 m of the line?"""
        rr, cc = (int(v) for v in g.rc(e, n))
        q = round(.8 / M)
        win = (slice(max(0, rr - q), rr + q + 1), slice(max(0, cc - q), cc + q + 1))
        i = things[win][solid[win] > 0]
        return bool(net[win].any() and len(i) and all(max(b.stop - b.start for b in thing_box[v - 1]) * M <= .61 for v in np.unique(i)))
    for l in k.links:
        P = np.array(l["pts"], float)
        seg = np.hypot(*np.diff(P, axis=0).T)
        L = float(seg.sum())
        t = np.arange(M / 4, L, M / 2)
        if l["indoor"] or not len(t):
            continue
        s = np.r_[0, np.cumsum(seg)]
        X, Y = np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])
        a, b = sorted([tuple(np.round(P[0]).astype(int)), tuple(np.round(P[-1]).astype(int))])
        name = f"{a[0]}_{a[1]}_{b[0]}_{b[1]}"
        c = k.sample(k.cls, X, Y)
        bad = np.where(k.sample(solid_near, X, Y), 2, np.where(c < ROAD, 1, 0))
        for v, what in ((1, "grass"), (2, "something solid")):
            edge = np.flatnonzero(np.diff(np.r_[0, bad == v, 0]))
            runs = []                                                # runs under 2 m apart are one place
            for i, j in zip(edge[::2], edge[1::2]):
                if not c[i:j].any() or v == 2 and (j * M / 2 < 1 or (len(t) - i) * M / 2 < 1 or beside(X[(i + j) // 2], Y[(i + j) // 2])):
                    continue                                         # off the drawn ground; a line's end at a door's wall; a bollard the cart passes
                if runs and (i - runs[-1][1]) * M / 2 < 2.0:
                    runs[-1] = (runs[-1][0], j, runs[-1][2] + j - i)
                else:
                    runs.append((i, j, j - i))
            for q, (i, j, m) in enumerate(runs):
                if m * M / 2 >= (RUN_SEEN if v == 1 else .1):
                    h = i + int(np.flatnonzero(bad[i:j] == v)[m // 2])
                    faults.append(finding("link_off_pavement", X[h], Y[h], f"{m * M / 2:.1f} m of a route link{' (' + l['name'] + ')' if l['name'] else ''} over {what}",
                                          id=f"link_off_pavement-{name}-{'gs'[v - 1]}{q}", grass_m=round(m * M / 2, 1), on_route=l["route"]))
        h = k.sample(k.H, X, Y).astype(float)
        jump = np.abs(h[2:] - h[:-2])                                # over 10 cm of way
        # a 1:12 ramp rises 8 mm in that length: a step is what is over the slope the motors take
        hot = np.flatnonzero(np.diff(np.r_[0, jump > max(LIP_SEEN, .015), 0]))
        steps = []
        for i, j in zip(hot[::2], hot[1::2]):
            z = float(h[min(j + 2, len(h) - 1)] - h[max(i - 1, 0)])
            if abs(z) > LIP_SEEN and (c[max(0, i - 2):j + 4] >= ROAD).all():   # over grass it is a link fault, not a step
                m = (i + j) // 2 + 1
                steps.append(m)
                kind = "lip" if abs(z) <= .05 else "curb"
                real.append(finding(kind, X[m], Y[m], f"{abs(z) * 1000:.0f} mm step on a route link" + ("" if abs(z) <= cart["step_m"] else ", over what the cart climbs"),
                                    id=f"{kind}-{name}-{len(steps)}", height_m=round(abs(z), 3), on_route=l["route"], climbs=abs(z) <= cart["step_m"]))
        n1 = max(1, int(.6 / (M / 2)))                               # slope over 0.6 m, away from steps
        if len(h) > n1:
            sl = np.abs(h[n1:] - h[:-n1]) / (n1 * M / 2)
            for m in steps:
                sl[max(0, m - n1 - 2):m + 3] = 0
            hot = np.flatnonzero(np.diff(np.r_[0, sl > SLOPE_SEEN, 0]))
            for q, (i, j) in enumerate(zip(hot[::2], hot[1::2])):
                m = (i + j + n1) // 2
                m = min(m, len(X) - 1)
                real.append(finding("slope", X[m], Y[m], f"{sl[i:j].max() * 100:.1f} % over {(j - i + n1) * M / 2:.1f} m on a route link", id=f"slope-{name}-{q}",
                                    slope=round(float(sl[i:j].max()), 3), on_route=l["route"], climbs=bool(sl[i:j].max() <= cart["slope"])))
    # one place, one finding (links meet at their ends)
    def once(rows):
        out = []
        for f in rows:
            if not any(o["kind"] == f["kind"] and f["kind"] not in ("door_step", "door_above_ground", "door_no_path", "door_blocked")
                       and math.hypot(o["e"] - f["e"], o["n"] - f["n"]) < 1.0 for o in out):
                out.append(f)
            elif f.get("on_route"):
                for o in out:
                    if o["kind"] == f["kind"] and math.hypot(o["e"] - f["e"], o["n"] - f["n"]) < 1.0:
                        o["on_route"] = True
        return out
    faults, real = once(faults), once(real)
    for rows in (faults, real, pads):                                # two links between the same corners
        seen = {}
        for f in rows:
            seen[f["id"]] = seen.get(f["id"], 0) + 1
            if seen[f["id"]] > 1:
                f["id"] += f"~{seen[f['id']]}"

    # ---- the planned route and its two doors
    line = np.array(k.route["waypoints"], float)[:, :2]

    # a private house nearer than any campus building: listed apart, no delivery goes there
    to_house, to_campus = (cv2.distanceTransform(1 - m.astype(np.uint8), cv2.DIST_L2, 5) for m in (k.houses > 0, k.cls == SLAB))
    for f in faults + real:
        rr, cc = g.rc(f["e"], f["n"])
        f["area"] = "houses" if to_house[rr, cc] < to_campus[rr, cc] else "campus"

    def off_route(e, n):
        a, b = line[:-1], line[1:]
        ab = b - a
        t = np.clip(((np.array([e, n]) - a) * ab).sum(1) / np.maximum((ab ** 2).sum(1), 1e-9), 0, 1)
        return float(np.hypot(*(a + ab * t[:, None] - [e, n]).T).min())
    ends = []
    for q, building in ((line[0], k.route["from"]), (line[-1], k.route["to"])):
        usable = [(math.hypot(d["e"] - q[0], d["n"] - q[1]), i) for i, d in enumerate(doors)
                  if d["state"] != "above the ground" and d["kind"] != "overhead"]
        ends.append(min(usable)[1])
    for f in faults + real:
        f["route"] = bool(f.get("on_route") or off_route(f["e"], f["n"]) <= CORRIDOR or any(f["id"].endswith("-" + doors[i]["id"]) for i in ends))
        f.pop("on_route", None)
    faults.sort(key=lambda f: (not f["route"], f["area"], f["kind"], -f.get("grass_m", 0), f["id"]))
    real.sort(key=lambda f: (not f["route"], f["area"], f["kind"], -f.get("height_m", 0), f["id"]))

    def pairs(rows):
        n = len(rows)
        ok = sum(d["state"] == "reached" for d in rows)
        part = np.bincount([d["step_free_part"] for d in rows if d["step_free_part"]] or [0])
        return {"doors": n, "reached": ok, "pairs": n * (n - 1) // 2, "pairs_joined_by_pavement": ok * (ok - 1) // 2,
                "pairs_joined_without_a_step": int(sum(p * (p - 1) // 2 for p in part[1:].tolist()))}
    walk_in = [d for d in doors if d["kind"] != "overhead" and d["state"] not in ("above the ground", "behind another door")]
    a, b = (doors[i] for i in ends)
    by = lambda rows: {kk: sum(f["kind"] == kk for f in rows) for kk in sorted({f["kind"] for f in rows})}
    on_campus = lambda rows: [f for f in rows if f["area"] == "campus"]
    rf, rr_ = [f for f in faults if f["route"]], [f for f in real if f["route"]]
    return {"check": "campus_paths", "version": VERSION, "simulation_only": True, "source_commit": k.commit, "cart": cart,
            "headline": {
                "route": {"from": a["id"], "to": b["id"], "joined_by_pavement": a["state"] == b["state"] == "reached",
                          "joined_without_a_step": bool(a["step_free_part"] and a["step_free_part"] == b["step_free_part"]),
                          "faults": len(rf), "real": len(rr_)},
                "all": {"faults": len(on_campus(faults)), "real": len(on_campus(real)), "among_houses": {"faults": len(faults) - len(on_campus(faults)), "real": len(real) - len(on_campus(real))}, **pairs(walk_in)}},
            "fault_counts": {"route": by(rf), "all": by(on_campus(faults))}, "real_counts": {"route": by(rr_), "all": by(on_campus(real))},
            "faults": faults, "real": real, "pads": pads, "doors": doors}


def carry_ids(res, old):
    """Keep an earlier finding's id where the same kind stands within 3 m; list what went and what came."""
    for part in ("faults", "real"):
        left = {f["id"]: f for f in old[part]}
        new = []
        for f in res[part]:
            if f["id"] in left:
                left.pop(f["id"])
                continue
            near = [o for o in left.values() if o["kind"] == f["kind"] and math.hypot(o["e"] - f["e"], o["n"] - f["n"]) <= 3.0]
            if near:
                o = min(near, key=lambda o: (math.hypot(o["e"] - f["e"], o["n"] - f["n"]), o["id"]))
                f["id"] = o["id"]
                left.pop(o["id"])
            else:
                new.append(f["id"])
        res.setdefault("against", {"source_commit": old.get("source_commit"), "version": old["version"]})[part] = {"gone": sorted(left), "new": sorted(new)}


def show(res, rows=40):
    h, c = res["headline"], res["cart"]
    print(f"campus_paths_check v{res['version']} on {str(res['source_commit'])[:7]} (simulation only); cart {2 * c['half_width_m']:.2f} m wide, steps to {c['step_m'] * 1000:.0f} mm, slopes to {c['slope'] * 100:.0f} %")
    r, a = h["route"], h["all"]
    print(f"\n{'':34s}{'MODEL FAULTS':>14s}{'REAL LEVEL CHANGES':>20s}")
    print(f"{'Student Union to Calumet Hall':34s}{r['faults']:14d}{r['real']:20d}   joined by pavement: {r['joined_by_pavement']}, without a step: {r['joined_without_a_step']}")
    print(f"{'whole campus':34s}{a['faults']:14d}{a['real']:20d}   {a['reached']} of {a['doors']} doors reached; door pairs joined {a['pairs_joined_by_pavement']} of {a['pairs']}, without a step {a['pairs_joined_without_a_step']}")
    print(f"{'(private houses beside it)':34s}{a['among_houses']['faults']:14d}{a['among_houses']['real']:20d}")
    for t, key in (("model faults", "fault_counts"), ("real", "real_counts")):
        print(f"{t}: " + ", ".join(f"{k} {res[key]['route'].get(k, 0)}/{v}" for k, v in res[key]["all"].items()) + "  (route/campus)")
    for t, key in (("MODEL FAULTS", "faults"), ("REAL LEVEL CHANGES (never faults)", "real")):
        print(f"\n{t}: the route's, then the rest (first {rows}; all in the JSON)")
        for f in res[key][:rows]:
            print(f"  {'*' if f['route'] else ' '} {f['id'][:58]:58s} ({f['e']:7.1f},{f['n']:7.1f})  {f['text']}")


# ---------------------------------------------------------------------- does the check find what it should
def selftest(k: Campus, res: dict) -> bool:
    """Plant five known faults in the rasters read from the build and look for each."""
    def grass(e0, e1, n0, n1, v=LAWN):
        (r1, r0), (c0, c1) = k.g.rc([e0, e0], [n0, n1])[0], k.g.rc([e0, e1], [n0, n0])[1]
        k.cls[r0:r1 + 1, c0:c1 + 1] = v
    saved = k.cls.copy(), k.S.copy(), k.H.copy(), [dict(l) for l in k.links]
    line = np.array(k.route["waypoints"], float)
    i = int(np.hypot(*np.diff(line, axis=0).T).argmax())
    mid = (line[i] + line[i + 1]) / 2                                # the middle of the route's longest leg
    want = []
    # 1 a 1.5 m strip of grass right across the main walk
    grass(mid[0] - 12, mid[0] + 1.9, mid[1] - .75, mid[1] + .75)
    want.append(("grass across the main walk", ("gap", "link_off_pavement"), mid[0], mid[1], 3))
    # 2 grass before a door that is reached
    d = next(d for d, row in zip(k.doors, res["doors"]) if row["state"] == "reached" and row["building"] == k.route["to"])
    p = (d["e"] + d["nx"] * 2.2, d["n"] + d["ny"] * 2.2)
    grass(p[0] - 2, p[0] + 2, p[1] - 2, p[1] + 2)
    want.append(("grass before a door", ("door_no_path",), d["e"], d["n"], .5))
    # 3 a walk to nowhere and 4 paving on its own, each on a wide lawn
    big = cv2.distanceTransform((k.cls == LAWN).astype(np.uint8), cv2.DIST_L2, 5) * M
    spots = []
    for _ in range(2):
        r, c = np.unravel_index(int(big.argmax()), big.shape)
        spots.append(k.g.xy(r, c))
        big[max(0, r - 400):r + 400, max(0, c - 400):c + 400] = 0
    (e, n), (e2, n2) = spots
    grass(e - .8, e + .8, n - 5, n + 5, WALK)
    want.append(("a walk to nowhere", ("dead_end",), e, n + 5, 1.5))
    grass(e2 - 2.5, e2 + 2.5, n2 - 2.5, n2 + 2.5, PLAZA)
    want.append(("paving on its own", ("island",), e2, n2, 4))
    # 5 a barrier 4 m wide across a route link (the cart may pass a post, so a post is no fault), and a 40 mm lip (which must come out as real, not as a fault)
    q = line[i] + (line[i + 1] - line[i]) * .25
    r, c = k.g.rc(q[0], q[1])
    k.S[r - 2:r + 3, c - 20:c + 21] = 1
    want.append(("a barrier across the main walk", ("link_off_pavement",), q[0], q[1], 1))
    q2 = line[i] + (line[i + 1] - line[i]) * .75
    r, c = k.g.rc(q2[0], q2[1])
    k.H[r - 3:r + 3, c - 20:c + 20] += .04
    got = check(k)
    ok = True
    print("\nselftest: planted faults")
    old = {f["id"] for f in res["faults"]}
    for name, kinds, e, n, tol in want:
        f = next((f for f in got["faults"] if f["kind"] in kinds and math.hypot(f["e"] - e, f["n"] - n) <= tol and f["id"] not in old), None)
        ok &= f is not None
        print(f"  {'found ' if f else 'MISSED'} {name} at ({e:.1f}, {n:.1f}): {f['id'] + ': ' + f['text'] if f else ''}")
    lip = [f for f in got["real"] if f["kind"] == "lip" and math.hypot(f["e"] - q2[0], f["n"] - q2[1]) <= 1]
    wrong = [f for f in got["faults"] if math.hypot(f["e"] - q2[0], f["n"] - q2[1]) <= 1]
    print(f"  {'found ' if lip else 'MISSED'} a 40 mm lip, as real and {'not ' if not wrong else ''}as a fault: {lip[0]['id'] if lip else ''}")
    k.cls, k.S, k.H, k.links = saved
    return ok and bool(lip) and not wrong


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus", help="the built layers")
    ap.add_argument("--from", dest="work", type=Path, default=ROOT / "build/campus", help="the generator's work folder")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--against", type=Path, help="an earlier JSON of the same version: keeps its ids, lists gone and new")
    ap.add_argument("--rows", type=int, default=40)
    ap.add_argument("--selftest", action="store_true", help="also plant five known faults in memory and look for them")
    a = ap.parse_args()
    t = time.time()
    k = Campus(a.dir, a.work)
    res = check(k)
    if a.against:
        old = json.loads(a.against.read_text())
        if old["version"] != VERSION:
            raise SystemExit(f"{a.against} is version {old['version']}, this check is {VERSION}: run the old build again")
        carry_ids(res, old)
    show(res, a.rows)
    if a.against:
        for p in ("faults", "real"):
            print(f"\nagainst {str(old['source_commit'])[:7]}: {p} {len(old[p])} -> {len(res[p])}; gone {len(res['against'][p]['gone'])}, new {len(res['against'][p]['new'])}: {', '.join(res['against'][p]['new'][:12])}")
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(res, indent=1) + "\n")
    good = selftest(k, res) if a.selftest else True
    print(f"\n{time.time() - t:.0f} s", file=sys.stderr)
    h = res["headline"]["route"]
    return 0 if good and h["joined_by_pavement"] and not h["faults"] else 1


if __name__ == "__main__":
    sys.exit(main())
