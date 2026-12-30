#!/usr/bin/env python3
"""Check the props layer (tools/unity_look/props.py) without a simulator and without Unity.

    python tests/unity_look_props_check.py                       # the Campus folder next to campus.glb
    python tests/unity_look_props_check.py --dir /tmp/out --truth unity/com.pnw.campus-sim/Campus --from build/campus
    python tests/unity_look_props_check.py --rebuild             # also run the generator again and compare (fixed seed)

campus_props.glb is read with pygltflib (positions, indices, node transforms) by code of its own: nothing is imported
from the generator. The truth layer's ground is read from campus.glb's Collision group (turf, raised ground, road
plane) and sampled by a brute-force triangle search, a different method from the generator's grid. Exits 1 and
prints every failed check unless:
  * frame and anchor: one root node `CampusProps` at identity, an empty `anchor_origin` at (0, 0, 0) under it, no node
    scaled, every other node a mesh node with a unit quaternion that turns about the up axis only;
  * every node name is unique in the layer and in every other layer GLB in the folder, and starts with `props_`;
  * manifest and GLB agree: the same mesh nodes, the layer's own fields (hides and replaces Furniture), colliders
    `box` or `convex` with surface `furniture` or `vehicle`, JsonUtility-friendly (objects and flat arrays only);
  * every prop stands on the truth layer's ground within 0.01 m at its origin, its lowest vertex is at its origin
    height, and every car's footprint corners and wheels are on that same level within 0.01 m;
  * every one of the truth layer's 29 placed furniture items is still there, same kind, same place (+/- 0.3 m);
  * every car is inside a stall of the manifest and inside its rectangle, one car to a stall, and no two cars overlap;
    the stall list is measured: the paint at each stall's two side lines stands out of the asphalt between them in
    the 2023 photo (when the photo is there), and the pitch is 2.5 to 2.9 m;
  * 55 to 75 % of the stalls that can take a car have one; no car in a hatched or off-road stall;
  * no prop's footprint reaches into a building's solid outline (open ground floors and courtyards excepted) or
    crosses the route's centreline;
  * the model sizes are those of their kind, written as "typical, not measured", and the file is at most 8 MB.
Needs numpy, scipy, pygltflib, pillow (the photo check is skipped without the photo). Simulation only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pygltflib
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = ROOT / "unity/com.pnw.campus-sim/Campus"
MAX_MB = 8.0
GROUND_TOL = 0.01
SIZE_LIMITS = {            # kind: (min, max) of (long side, short side, height) in metres, typical for the kind
    "bench": ((1.4, 2.0), (0.45, 0.75), (0.8, 1.0)), "slab_bench": ((1.2, 1.8), (0.4, 0.7), (0.4, 0.6)),
    "round_table": ((1.7, 2.3), (1.7, 2.3), (0.7, 0.85)), "picnic_table": ((1.6, 2.2), (1.4, 1.9), (0.7, 0.85)),
    "bin": ((0.45, 0.8), (0.45, 0.8), (0.8, 1.15)), "bollard": ((0.1, 0.3), (0.1, 0.3), (0.7, 1.1)),
    "sign_post": ((0.04, 0.4), (0.04, 0.4), (1.8, 2.5)), "lamp_post": ((0.3, 1.3), (0.2, 0.6), (3.5, 5.5)),
    "light_pole": ((0.5, 2.6), (0.5, 0.9), (7.0, 11.0)), "planter_round": ((0.8, 1.3), (0.8, 1.3), (0.5, 1.2)),
    "planter_rect": ((1.0, 1.6), (0.5, 0.9), (0.5, 1.2)), "bike_rack": ((1.4, 2.2), (0.5, 1.0), (0.7, 1.0)),
    "wheel_stop": ((1.6, 2.1), (0.1, 0.25), (0.08, 0.18)),
    "car_sedan": ((4.3, 5.1), (1.7, 2.0), (1.35, 1.6)), "car_suv": ((4.3, 5.0), (1.8, 2.1), (1.55, 1.85)),
    "car_pickup": ((4.8, 5.35), (1.85, 2.15), (1.65, 2.0)),
}
CATEGORIES = {"furniture_bench", "furniture_slab_bench", "furniture_round_table", "furniture_picnic_table", "furniture_bin",
              "furniture_bollard", "furniture_sign_post", "furniture_lamp_post", "furniture_light_pole",
              "furniture_planter", "furniture_bike_rack", "furniture_wheel_stop", "vehicle_car"}
FAILS: list = []
NOTES: list = []


def check(ok, msg):
    if not ok:
        FAILS.append(msg)
        print("FAIL", msg)
    return ok


def note(msg):
    NOTES.append(msg)
    print("  ", msg)


# ---------------------------------------------------------------------------------------------------- reading a GLB
def accessor(g, blob, idx):
    a = g.accessors[idx]
    bv = g.bufferViews[a.bufferView]
    comp = {pygltflib.FLOAT: np.float32, pygltflib.UNSIGNED_INT: np.uint32, pygltflib.UNSIGNED_SHORT: np.uint16}[a.componentType]
    n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[a.type]
    off = (bv.byteOffset or 0) + (a.byteOffset or 0)
    arr = np.frombuffer(blob, dtype=comp, count=a.count * n, offset=off)
    return arr.reshape(-1, n) if n > 1 else arr


def read_glb(path: Path):
    g = pygltflib.GLTF2().load(str(path))
    blob = g.binary_blob()
    return g, blob


def mesh_vertices(g, blob, mesh_idx):
    out, tris = [], []
    for p in g.meshes[mesh_idx].primitives:
        out.append(accessor(g, blob, p.attributes.POSITION))
        tris.append(accessor(g, blob, p.indices).reshape(-1, 3))
    return out, tris


def quat_yaw(q):
    """The turn about +Y of a quaternion (x, y, z, w); returns (yaw, off_axis_size)."""
    x, y, z, w = q
    return 2 * math.atan2(y, w), math.hypot(x, z)


# ---------------------------------------------------------------------------------------------------- ground
class GroundRef:
    """Top of turf, raised ground and road plane: every triangle whose box holds the point, then barycentric tests
    (brute force, vectorised: a different method from the generator's grid)."""
    NAMES = ("collision_turf", "collision_raised_ground", "collision_road_plane")

    def __init__(self, glb: Path):
        g, blob = read_glb(glb)
        tri_list = []
        by_name = {n.name: n for n in g.nodes if n.name}
        # with each building's own ground node (the raised ground inside its outline, tools/unity_export.py)
        for nm in self.NAMES + tuple(sorted(n for n in by_name if n.startswith("collision_ground_"))):
            node = by_name[nm]
            assert not node.translation and not node.rotation and not node.scale, nm + " is transformed"
            ps, ts = mesh_vertices(g, blob, node.mesh)
            for P, I in zip(ps, ts):
                tri_list.append(P[I])
        self.T = np.concatenate(tri_list).astype(np.float64)
        self.lo = self.T[:, :, [0, 2]].min(1)
        self.hi = self.T[:, :, [0, 2]].max(1)

    def height(self, X, Z):
        m = (self.lo[:, 0] <= X) & (self.hi[:, 0] >= X) & (self.lo[:, 1] <= Z) & (self.hi[:, 1] >= Z)
        T = self.T[m]
        if not len(T):
            return None
        a, b, c = T[:, 0], T[:, 1], T[:, 2]
        d = (b[:, 2] - c[:, 2]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 2] - c[:, 2])
        ok = np.abs(d) > 1e-12
        d = np.where(ok, d, 1.0)
        l1 = ((b[:, 2] - c[:, 2]) * (X - c[:, 0]) + (c[:, 0] - b[:, 0]) * (Z - c[:, 2])) / d
        l2 = ((c[:, 2] - a[:, 2]) * (X - c[:, 0]) + (a[:, 0] - c[:, 0]) * (Z - c[:, 2])) / d
        l3 = 1 - l1 - l2
        inside = ok & (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9)
        if not inside.any():
            return None
        y = l1 * a[:, 1] + l2 * b[:, 1] + l3 * c[:, 1]
        return float(y[inside].max())


# ---------------------------------------------------------------------------------------------------- geometry
def pip(x, y, ring):
    c = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / ((y1 - y0) or 1e-12) + x0:
            c = not c
    return c


def hull_xy(P):
    h = ConvexHull(P[:, :2])
    return P[h.vertices][:, :2]


def sat_overlap(A, B):
    """Depth of overlap of two convex polygons (0 when apart)."""
    best = 1e9
    for poly in (A, B):
        for i in range(len(poly)):
            e = poly[(i + 1) % len(poly)] - poly[i]
            n = np.array([-e[1], e[0]])
            n /= np.linalg.norm(n) or 1
            pa, pb = A @ n, B @ n
            ov = min(pa.max(), pb.max()) - max(pa.min(), pb.min())
            if ov <= 0:
                return 0.0
            best = min(best, ov)
    return best


def seg_hits_poly(poly, a, b):
    P = [tuple(p) for p in poly]
    if pip(*a, P) or pip(*b, P):
        return True

    def ccw(p, q, r):
        return (r[1] - p[1]) * (q[0] - p[0]) > (q[1] - p[1]) * (r[0] - p[0])
    for i in range(len(P)):
        c, d = P[i], P[(i + 1) % len(P)]
        if ccw(a, c, d) != ccw(b, c, d) and ccw(a, b, c) != ccw(a, b, d):
            return True
    return False


def jsonutility_ok(obj, path="manifest"):
    """Objects and flat arrays only: no array inside an array, no dictionary keyed by data."""
    bad = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            bad += jsonutility_ok(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            if isinstance(v, list):
                bad.append(f"{path}[{i}] is an array in an array")
            else:
                bad += jsonutility_ok(v, f"{path}[{i}]")
    return bad


# ---------------------------------------------------------------------------------------------------- main
def run(dir_: Path, truth: Path, ue: Path | None, photo_root: Path, rebuild: bool):
    glb_path, man_path = dir_ / "campus_props.glb", dir_ / "campus_props_manifest.json"
    check(glb_path.exists() and man_path.exists(), f"{dir_}: campus_props.glb and campus_props_manifest.json must exist")
    if FAILS:
        return
    man = json.loads(man_path.read_text())
    g, blob = read_glb(glb_path)
    size_mb = glb_path.stat().st_size / 1e6
    check(size_mb <= MAX_MB, f"campus_props.glb is {size_mb:.2f} MB, budget {MAX_MB} MB")
    print(f"campus_props.glb {size_mb:.2f} MB, {len(g.nodes)} nodes, {len(g.meshes)} meshes")

    # ---- frame, anchor, names
    check(g.asset.extras.get("axes", "").startswith("X = -east") if isinstance(g.asset.extras, dict) else False,
          "asset.extras.axes must say X = -east, Y = up, Z = north")
    roots = [i for i in g.scenes[g.scene].nodes]
    check(len(roots) == 1 and g.nodes[roots[0]].name == "CampusProps", "the scene must hold exactly one root named CampusProps")
    root = g.nodes[roots[0]]
    check(not root.translation and not root.rotation and not root.scale, "CampusProps must be at identity")
    for n in g.nodes:
        check(not n.scale, f"node {n.name} has a scale")
    kids = [g.nodes[i] for i in root.children]
    anchors = [k for k in kids if k.name == "anchor_origin"]
    check(len(anchors) == 1 and anchors[0].mesh is None and list(anchors[0].translation or [0, 0, 0]) == [0, 0, 0],
          "anchor_origin must be one empty node at (0, 0, 0) under the root")
    props = [k for k in kids if k.mesh is not None]
    check(len(props) + 1 == len(kids), "every child of the root but anchor_origin must be a mesh node")
    names = [n.name for n in g.nodes]
    check(len(names) == len(set(names)), "node names are not unique")
    check(all(n.startswith("props_") for n in [k.name for k in props]), "every mesh node name must start with props_")
    others = [p for p in dir_.glob("campus*.glb") if p.name != "campus_props.glb"] + [truth / "campus.glb"]
    clash = []
    for p in set(others):
        if p.exists():
            og = pygltflib.GLTF2().load(str(p))
            clash += sorted(set(n.name for n in og.nodes if n.name) & set(names) - {"anchor_origin"})
    check(not clash, f"node names also used in another layer: {clash[:5]}")
    bad_rot = []
    for k in props:
        yaw, off = quat_yaw(k.rotation or [0, 0, 0, 1])
        if off > 1e-6 or abs(sum(q * q for q in (k.rotation or [0, 0, 0, 1])) - 1) > 1e-6:
            bad_rot.append(k.name)
    check(not bad_rot, f"nodes not turned about the up axis only: {bad_rot[:5]}")

    # ---- manifest and GLB agree
    check(man.get("layer") == "props" and man.get("schema") == 1 and man.get("simulation_only") is True, "manifest header wrong")
    check(man.get("hides_render_groups") == ["Furniture"] and man.get("replaces_collider_groups") == ["Furniture"],
          "the layer must hide and replace exactly the Furniture group")
    check(man.get("units") == "metres", "units must be metres")
    bad = jsonutility_ok(man)
    check(not bad, f"manifest is not JsonUtility-friendly: {bad[:3]}")
    mnodes = {n["name"]: n for n in man["nodes"]}
    check(len(mnodes) == len(man["nodes"]), "manifest node names are not unique")
    check(set(mnodes) == {k.name for k in props}, "manifest nodes and GLB mesh nodes differ: "
          f"{sorted(set(mnodes) ^ {k.name for k in props})[:6]}")
    for nm, n in mnodes.items():
        okc = (n["collider"], n["surface"]) in {("box", "furniture"), ("convex", "vehicle")}
        check(okc and n["render"] is True and n["static"] is True and n["category"] in CATEGORIES,
              f"{nm}: collider/surface/category wrong: {n['collider']}, {n['surface']}, {n['category']}")
        check(n["collider"] == ("convex" if n["kind"].startswith("car_") else "box"), f"{nm}: collider does not suit its kind")
        check(n.get("size_note") == "typical, not measured", f"{nm}: size must be marked typical, not measured")
    for k in man["kinds"]:
        check(k["size_note"] == "typical, not measured", f"kind {k['kind']}: size note")

    # ---- per node: place, ground, footprint
    ground = GroundRef(truth / "campus.glb")
    footprints, worldV = {}, {}
    worst_ground = 0.0
    spreads = {}
    for k in props:
        m = mnodes.get(k.name)
        if m is None:
            continue
        Ps, _ = mesh_vertices(g, blob, k.mesh)
        L = np.vstack(Ps).astype(np.float64)
        yaw, _ = quat_yaw(k.rotation or [0, 0, 0, 1])
        c, s = math.cos(yaw), math.sin(yaw)
        # rotation about +Y by yaw (glTF): x' = c x + s z, z' = -s x + c z
        W = np.stack([c * L[:, 0] + s * L[:, 2], L[:, 1], -s * L[:, 0] + c * L[:, 2]], 1) + np.array(k.translation)
        worldV[k.name] = W
        e, n_, u = -k.translation[0], k.translation[2], k.translation[1]
        # manifest agrees with the node
        check(abs(m["e"] - e) < 0.001 and abs(m["n"] - n_) < 0.001 and abs(m["u"] - u) < 0.0001,
              f"{k.name}: manifest position differs from the node")
        # glTF yaw about +Y equals campus yaw about up (proper rotation)
        check(abs(((math.degrees(yaw) - m["yaw_deg"] + 180) % 360) - 180) < 0.02, f"{k.name}: manifest yaw differs from the node")
        gh = ground.height(k.translation[0], k.translation[2])
        check(gh is not None, f"{k.name}: no truth-layer ground under it")
        if gh is None:
            continue
        d = abs(k.translation[1] - gh)
        worst_ground = max(worst_ground, d)
        check(d <= GROUND_TOL, f"{k.name}: stands {d * 1000:.1f} mm off the truth layer's ground ({u:.3f} vs {gh:.3f})")
        check(abs(L[:, 1].min()) < 0.002, f"{k.name}: its lowest vertex is {L[:, 1].min():.3f} m from its origin height")
        foot = hull_xy(np.stack([-W[:, 0], W[:, 2]], 1))                 # campus (e, n)
        footprints[k.name] = foot
        # footprint corners on the same level (cars: all of them; other kinds: reported)
        spread = 0.0
        for fe, fn in foot:
            h = ground.height(-fe, fn)
            spread = max(spread, 99.0 if h is None else abs(h - k.translation[1]))
        spreads[k.name] = spread
        if m["kind"].startswith("car_"):
            check(spread <= GROUND_TOL, f"{k.name}: a corner of the car is {spread * 1000:.1f} mm off its level")
        # size of the model
        ext = L.max(0) - L.min(0)
        long_, short_ = max(ext[0], ext[2]), min(ext[0], ext[2])
        lim = SIZE_LIMITS[m["kind"]]
        check(lim[0][0] <= long_ <= lim[0][1] and lim[1][0] <= short_ <= lim[1][1] and lim[2][0] <= ext[1] <= lim[2][1],
              f"{k.name} ({m['kind']}): size {long_:.2f} x {short_:.2f} x {ext[1]:.2f} m is not typical")
        check(abs(m["size_z_m"] - ext[1]) < 0.01, f"{k.name}: manifest height differs from the mesh")
    print(f"ground: worst origin offset {worst_ground * 1000:.2f} mm over {len(props)} props "
          f"(budget {GROUND_TOL * 1000:.0f} mm); worst footprint spread of a non-car {max([v for kk, v in spreads.items() if not mnodes[kk]['kind'].startswith('car_')] or [0]) * 1000:.0f} mm")

    # ---- the truth layer's Furniture is all still there
    tg, tblob = read_glb(truth / "campus.glb")
    tnodes = {n.name: n for n in tg.nodes if n.name}
    tf = [n for n in tg.nodes if n.name and n.name.startswith("furniture_placed_")]
    miss = []
    for n in tf:
        kind = n.name[len("furniture_placed_"):].rsplit("_", 1)[0]
        Ps, _ = mesh_vertices(tg, tblob, n.mesh)
        V = np.vstack(Ps)
        ce, cn = -(V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 2].min() + V[:, 2].max()) / 2
        cand = [mm for mm in man["nodes"] if mm["kind"] == kind and math.hypot(mm["e"] - ce, mm["n"] - cn) < 0.3]
        if not cand:
            miss.append(n.name)
    check(len(tf) > 0 and not miss, f"truth Furniture items with no prop of the same kind within 0.3 m: {miss[:6]} ({len(tf)} in the truth layer)")
    print(f"truth Furniture items carried over: {len(tf) - len(miss)} of {len(tf)}")

    # ---- buildings and route
    tm = json.loads((truth / "campus_manifest.json").read_text())
    regions = []
    for b in tm["buildings"]:
        outer = [(p["e"], p["n"]) for p in b["footprint"]]
        holes = [[(p["e"], p["n"]) for p in o["outline"]] for o in (b.get("open_ground_floor") or []) + (b.get("courtyards") or [])]
        regions.append((b["id"], outer, holes))
    route = [(w["e"], w["n"]) for w in tm["route"]["waypoints"]]
    for nm, foot in footprints.items():
        for (e, n_) in list(foot) + [tuple(foot.mean(0))]:
            for bid, outer, holes in regions:
                if pip(e, n_, outer) and not any(pip(e, n_, h) for h in holes):
                    check(False, f"{nm}: inside the outline of {bid} at ({e:.2f}, {n_:.2f})")
        for i in range(len(route) - 1):
            if seg_hits_poly(foot, route[i], route[i + 1]):
                check(False, f"{nm}: its footprint crosses the route's centreline (segment {i})")
    print(f"buildings and route: {len(footprints)} footprints tested against {len(regions)} outlines and {len(route) - 1} route segments")

    # ---- stalls and cars
    stalls = {s["id"]: s for s in man["stalls"]}
    check(len(stalls) == len(man["stalls"]), "stall ids are not unique")
    cars = [mm for mm in man["nodes"] if mm["kind"].startswith("car_")]
    used = {}
    for c in cars:
        st = stalls.get(c["stall"])
        if not check(st is not None, f"{c['name']}: stall {c['stall']} is not in the manifest"):
            continue
        check(c["stall"] not in used, f"{c['name']}: stall {c['stall']} already holds {used.get(c['stall'])}")
        used[c["stall"]] = c["name"]
        check(st["status"] == "filled" and st["car"] == c["name"], f"{c['name']}: stall {c['stall']} says {st['status']}/{st['car']}")
        foot = footprints[c["name"]]
        inside = all(st["e_min"] - 0.02 <= e <= st["e_max"] + 0.02 and st["n_min"] - 0.02 <= n_ <= st["n_max"] + 0.02 for e, n_ in foot)
        check(inside, f"{c['name']}: not inside its stall {c['stall']}")
        check(st["status"] not in ("hatched",) and "not car surface" not in st["status"], f"{c['name']}: stall {c['stall']} cannot hold a car")
        # nose in: the nose points to the head end the stall lists
        yaw = math.radians(c["yaw_deg"])
        check(abs(math.cos(yaw) * st["nose_e"] + math.sin(yaw) * st["nose_n"]) > 0.99, f"{c['name']}: not nose-in")
    for a in range(len(cars)):
        for b in range(a + 1, len(cars)):
            fa, fb = footprints[cars[a]["name"]], footprints[cars[b]["name"]]
            if np.linalg.norm(fa.mean(0) - fb.mean(0)) < 8.0:
                check(sat_overlap(fa, fb) == 0.0, f"cars {cars[a]['name']} and {cars[b]['name']} overlap")
    for sid, st in stalls.items():
        check(st["status"] in ("filled", "empty", "hatched") or "not car surface" in st["status"] or st["status"] in
              ("inside a building outline", "a tree trunk stands in it", "open", "too short for a car") or st["status"].startswith("skipped"),
              f"stall {sid}: unknown status {st['status']}")
        w = (st["n_max"] - st["n_min"]) if abs(st["nose_e"]) > 0.5 else (st["e_max"] - st["e_min"])
        check(2.5 <= w <= 2.9, f"stall {sid}: width {w:.2f} m is not a stall's")
    n_fill = sum(1 for s in stalls.values() if s["status"] == "filled")
    n_empty = sum(1 for s in stalls.values() if s["status"] in ("empty",) or s["status"].startswith("skipped"))
    share = n_fill / max(1, n_fill + n_empty)
    check(0.55 <= share <= 0.75, f"{n_fill} of {n_fill + n_empty} usable stalls filled = {share:.0%}, want about 60 to 70 %")
    check(n_fill == len(cars), f"{len(cars)} car nodes but {n_fill} filled stalls")
    print(f"cars: {len(cars)} in {len(stalls)} measured stalls; {n_fill} of {n_fill + n_empty} usable stalls filled = {share:.0%}; "
          f"{sum(1 for s in stalls.values() if s['status'] == 'hatched')} hatched, "
          f"{sum(1 for s in stalls.values() if 'not car' in s['status'])} off car surface")

    # ---- the stall list against the photo
    try:
        from PIL import Image
        from scipy.ndimage import gaussian_filter
        meta = json.loads((photo_root / "worlds_src/indiana/meta.json").read_text())
        Image.MAX_IMAGE_PIXELS = None
        c0 = math.cos(math.radians(meta["lat0"])) * 111320
        photos = []                     # the route photo, then the whole-campus one (the same 2023 15 cm flight)
        for key in ("route_img", "campus_img_15cm"):
            if key not in meta:
                continue
            r = meta[key]
            e = r["ext"]
            E0, E1 = (e["xmin"] - meta["lon0"]) * c0, (e["xmax"] - meta["lon0"]) * c0
            N0, N1 = (e["ymin"] - meta["lat0"]) * 110574, (e["ymax"] - meta["lat0"]) * 110574
            im = np.asarray(Image.open(photo_root / "worlds_src/indiana" / r["file"]).convert("L")).astype(np.float32)
            photos.append((E0, E1, N0, N1, gaussian_filter(im, 0.6)))
        cur = [photos[0]]

        def val(e_, n_):
            E0, E1, N0, N1, im = cur[0]
            H, Wd = im.shape
            sx, sy = (E1 - E0) / Wd, (N1 - N0) / H
            return im[int(np.clip(round((N1 - n_) / sy - 0.5), 0, H - 1)), int(np.clip(round((e_ - E0) / sx - 0.5), 0, Wd - 1))]
        good = total = 0
        for st in man["stalls"]:
            if st["status"] == "hatched":
                continue
            # a stall is read on the first photo that holds it with a metre to spare (outside, pixels would be clamped)
            cover = [p for p in photos if p[0] + 1 <= st["e_min"] and st["e_max"] <= p[1] - 1 and p[2] + 1 <= st["n_min"]
                     and st["n_max"] <= p[3] - 1]
            if not cover:
                continue
            cur[0] = cover[0]
            horiz = abs(st["nose_e"]) > 0.5            # side lines run east-west when the nose points east or west
            a0, a1 = (st["e_min"] + 0.8, st["e_max"] - 0.8) if horiz else (st["n_min"] + 0.8, st["n_max"] - 0.8)
            ts = np.linspace(a0, a1, 12)
            if horiz:
                line = [max(val(t, st[k] + d) for d in (-0.2, -0.1, 0, 0.1, 0.2)) for k in ("n_min", "n_max") for t in ts]
                mid = [val(t, (st["n_min"] + st["n_max"]) / 2) for t in ts]
            else:
                line = [max(val(st[k] + d, t) for d in (-0.15, 0, 0.15)) for k in ("e_min", "e_max") for t in ts]
                mid = [val((st["e_min"] + st["e_max"]) / 2, t) for t in ts]
            total += 1
            if np.mean(line) - np.mean(mid) >= 6.0:
                good += 1
        check(total > 0 and good / total >= 0.9, f"only {good} of {total} stalls have paint on their side lines in the photo")
        print(f"photo: {good} of {total} stalls have their two side lines on paint (brighter than the asphalt between them)")
    except FileNotFoundError:
        note("the 2023 photo is not in this checkout: stall lines not compared with it")

    # ---- the generator is deterministic
    if rebuild:
        with tempfile.TemporaryDirectory() as td:
            cmd = [sys.executable, str(ROOT / "tools/unity_look/props.py"), "--truth", str(truth), "--from", str(ue), "--out", td]
            subprocess.run(cmd, check=True, capture_output=True)
            a = hashlib.sha256((Path(td) / "campus_props.glb").read_bytes()).hexdigest()
            b = hashlib.sha256(glb_path.read_bytes()).hexdigest()
            m2 = json.loads((Path(td) / "campus_props_manifest.json").read_text())
            same_nodes = [(n["name"], n["e"], n["n"], n["colour"]) for n in m2["nodes"]] == [(n["name"], n["e"], n["n"], n["colour"]) for n in man["nodes"]]
            check(a == b and same_nodes, "running the generator again gives a different layer (seed not fixed?)")
            print(f"rebuild: {'identical' if a == b else 'DIFFERENT'} GLB (sha256 {a[:12]})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(DEFAULT_DIR), help="folder with campus_props.glb and its manifest")
    ap.add_argument("--truth", default=str(DEFAULT_DIR), help="folder with the truth layer (campus.glb, campus_manifest.json)")
    ap.add_argument("--from", dest="ue", default=str(ROOT / "build/campus"), help="generator run, for --rebuild")
    ap.add_argument("--rebuild", action="store_true", help="also run the generator again and compare")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    run(Path(a.dir), Path(a.truth), Path(a.ue), ROOT, a.rebuild)
    if a.json:
        Path(a.json).write_text(json.dumps({"failed": FAILS, "notes": NOTES}, indent=1))
    if FAILS:
        print(f"\n{len(FAILS)} check(s) failed")
        return 1
    print("\nall props checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
