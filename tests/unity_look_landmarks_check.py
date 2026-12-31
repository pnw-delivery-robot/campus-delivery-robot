#!/usr/bin/env python3
"""Check the landmarks layer (tools/unity_look/landmarks.py) without a simulator and without Unity.

    python tests/unity_look_landmarks_check.py                          # the Campus folder next to campus.glb
    python tests/unity_look_landmarks_check.py --dir /tmp/out --truth /tmp/out

campus_landmarks.glb is read with pygltflib by code of its own. Exits 1 and prints every failed check unless:
  * frame: one root node `CampusLandmarks` at identity, an empty `anchor_origin` at (0, 0, 0), no node scaled,
    every other node a mesh node with no rotation (a moving part only moves its own origin, the pivot) except door
    leaves, which turn in their own frame;
  * every node name starts with `lmk_` and is unique in this layer and in every other layer GLB in the folder;
  * manifest and GLB agree on the nodes; the manifest is JsonUtility-friendly (objects and flat arrays only);
  * every name in `replaces_nodes` is a node of the buildings or props layer;
  * a building the layer stands in for keeps its size and place: its collision walls, 0.5 to 2.5 m up, pass within
    0.5 m of every metre of the truth layer's outline (open ground floors and doorways excepted), its top reaches
    the wall height within 0.3 m, and what it adds (towers, canopies, entrance bays) stays within 5 m of the
    outline's box;
  * every opening in the ground beside a building (`sunken`) has a collision floor under all of it;
  * nothing of the layer, seen or collision, stands in the delivery route's corridor (0.45 m either side of the
    centreline, from 5 cm to 2.2 m over the waypoints' level): the cart must still get through;
  * every motion names a node that exists and is not static, with a unit axis and a period over 0.2 s;
  * doors: every door's leaves are door_leaf nodes (box collider, not static) whose origin is the manifest's hinge
    (1 cm); the door stands within 5 m of its building's outline (as what a part adds), faces out of it, and the
    collision walls have a gap there: lines straight through the doorway (1.5 m out to 0.6 m in, 0.3 m up to 0.1 m
    under the leaves' top or under 2.45 m if that is higher, for Unity's walk-around camera, which rises by its step
    offset as it moves; in the middle and 0.15 m inside each side) meet no collision triangle but the leaves';
  * doors: nothing drawn stands in a doorway: the same three lines, 1.0 and 1.8 m up, from 0.6 m out to 1.5 m in,
    meet no drawn triangle of the layer but door leaves (a wall of another block, a corridor running past the
    door, a column: seen from inside or out, the door is lined over);
  * every part writes at least one note, each with a source and a confidence measured | stated | seen | guess;
  * nothing flickers: no two drawn faces of the look layers in the folder (all of them, this one included) that differ
    in node or material lie on one plane facing the same way over more than 0.5 m2 a pair (unity_look_flicker.py);
  * roofs: from above, straight down and at a slant, nobody sees in between two roof pieces or the unlit inner face of a
    parapet or roof (unity_look_roof_gaps.py, its limits);
  * nothing hangs in the air: every drawn piece touches something that reaches the ground (unity_look_floating.py);
  * the file is at most 15 MB.
Needs numpy, scipy, shapely, pygltflib. Simulation only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import pygltflib
import shapely
from scipy.spatial import cKDTree

import unity_look_flicker
import unity_look_floating
import unity_look_roof_gaps

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = ROOT / "unity/com.pnw.campus-sim/Campus"
MAX_BYTES = 15_000_000
WALK_HEAD = 2.45                # head room of a doorway's collision gap (landmark_kit.WALK_HEAD)
CONFIDENCE = {"measured", "stated", "seen", "guess"}
CORRIDOR_HALF, CLEAR_LO, CLEAR_HI = 0.45, 0.05, 2.2
DOOR_OUT, DOOR_IN = 1.5, 1.5    # a doorway kept free of drawn walls and piers, metres out (a landing, IBC 1010.1.6: 44 in at
#                                 least, 60 in at an accessible door; Griffin had a pier 1.1 m in front of one) and in


def glb_meshes(path: Path):
    """{node name: (translation, rotation, scale, (N, 3) vertices in campus e, n, u or None)}, root name, children."""
    g = pygltflib.GLTF2().load(str(path))
    blob = g.binary_blob()

    def acc(i):
        a = g.accessors[i]
        bv = g.bufferViews[a.bufferView]
        n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a.type]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16}[a.componentType]
        off = (bv.byteOffset or 0) + (a.byteOffset or 0)
        return np.frombuffer(blob, dtype=dt, count=a.count * n, offset=off).reshape(a.count, n)

    out = {}
    root = g.nodes[g.scenes[g.scene or 0].nodes[0]]
    for ci in root.children or []:
        nd = g.nodes[ci]
        t = np.array(nd.translation or (0, 0, 0), float)
        R = quat_matrix(nd.rotation) if nd.rotation else np.eye(3)
        tris = []
        if nd.mesh is not None:
            for pr in g.meshes[nd.mesh].primitives:
                P = acc(pr.attributes.POSITION).astype(float) @ R.T + t
                idx = acc(pr.indices).reshape(-1)
                tris.append(P[idx].reshape(-1, 3, 3))
        T = np.concatenate(tris) if tris else None
        if T is not None:                       # glTF X = -east, Y = up, Z = north
            T = np.stack([-T[..., 0], T[..., 2], T[..., 1]], axis=-1)
        out[nd.name] = (nd.translation, nd.rotation, nd.scale, T)
    return out, root, g


def quat_matrix(q):
    x, y, z, w = (float(v) for v in q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def segment_hits(T, a, b):
    """How many triangles of T (N, 3, 3) the segment a -> b crosses (Moller-Trumbore, both faces)."""
    if T is None or not len(T):
        return 0
    d = b - a
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    pv = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, pv)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    tv = a - T[:, 0]
    u = np.einsum("ij,ij->i", tv, pv) * inv
    qv = np.cross(tv, e1)
    v = (qv @ d) * inv
    t = np.einsum("ij,ij->i", e2, qv) * inv
    return int((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1)).sum())


def other_names(folder: Path):
    names = {}
    for p in folder.glob("campus*.glb"):
        if p.name == "campus_landmarks.glb":
            continue
        g = pygltflib.GLTF2().load(str(p))
        for nd in g.nodes:
            if nd.name and nd.name != "anchor_origin":
                names[nd.name] = p.name
    return names


def flat_ok(v, depth=0):
    """JsonUtility: objects of fields; arrays of numbers, strings or objects, never arrays of arrays."""
    if isinstance(v, dict):
        return all(flat_ok(x, depth + 1) for x in v.values())
    if isinstance(v, list):
        return not any(isinstance(x, list) for x in v) and all(flat_ok(x, depth + 1) for x in v)
    return True


def enclosed(T, pts, z):
    """Which plan points, at height z, lie inside the solid the triangles T (n, 3, 3) bound: the winding count up a
    vertical ray (faces above, +1 facing up, -1 down, by the corner order) and down one are both positive."""
    T = np.asarray(T, float)
    nz = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    k = np.abs(nz[:, 2]) > 1e-9 * np.maximum(np.linalg.norm(nz, axis=1), 1e-12)
    F, sg = T[k], np.sign(nz[k, 2])
    out = np.zeros(len(pts), bool)
    for i, (x, y) in enumerate(np.asarray(pts, float)):
        a, b, c = F[:, 0], F[:, 1], F[:, 2]
        det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
        ok = np.abs(det) > 1e-12
        u = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (y - a[:, 1]) * (c[:, 0] - a[:, 0])) / np.where(ok, det, 1.0)
        v = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])) / np.where(ok, det, 1.0)
        hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1)
        zz = a[:, 2] + u * (b[:, 2] - a[:, 2]) + v * (c[:, 2] - a[:, 2])
        up = float((sg * (hit & (zz > z))).sum())
        dn = float((-sg * (hit & (zz < z))).sum())
        out[i] = up > 0.5 and dn > 0.5
    return out


def sample_triangles(T, step=0.12):
    """Points on every triangle, no further than `step` apart."""
    pts = [T.reshape(-1, 3)]
    for tri in T:
        e = max(np.linalg.norm(tri[1] - tri[0]), np.linalg.norm(tri[2] - tri[1]), np.linalg.norm(tri[0] - tri[2]))
        k = int(math.ceil(e / step))
        if k < 2:
            continue
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1))
        m = (i + j) <= k
        a, b = i[m] / k, j[m] / k
        pts.append(tri[0] + a[:, None] * (tri[1] - tri[0]) + b[:, None] * (tri[2] - tri[0]))
    return np.concatenate(pts)


def near_ring(q, ring, tol):
    """Is point q inside the polygon `ring` or within tol of its edge?"""
    x, y, inside = q[0], q[1], False
    for (x0, y0), (x1, y1) in zip(ring, np.vstack([ring[1:], ring[:1]])):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
        d = np.array([x1 - x0, y1 - y0])
        t = np.clip(((x - x0) * d[0] + (y - y0) * d[1]) / max(float(d @ d), 1e-12), 0, 1)
        if np.hypot(x - x0 - t * d[0], y - y0 - t * d[1]) < tol:
            return True
    return inside


def near_line(P, ring):
    """How far each point stands from a closed line."""
    a, d = ring[:-1], ring[1:] - ring[:-1]
    s = np.clip(np.einsum("pij,ij->pi", P[:, None] - a[None], d) / np.maximum((d * d).sum(1), 1e-12), 0, 1)
    return np.linalg.norm(P[:, None] - a[None] - s[..., None] * d[None], axis=2).min(1)


def corridor_hits(P, route):
    """Points of P inside the route's clear corridor."""
    hits = []
    for a, b in zip(route, route[1:]):
        a2, b2 = np.array(a[:2]), np.array(b[:2])
        d = b2 - a2
        L2 = float(d @ d) or 1e-9
        t = np.clip(((P[:, :2] - a2) @ d) / L2, 0, 1)
        q = a2 + t[:, None] * d
        dist = np.linalg.norm(P[:, :2] - q, axis=1)
        u = a[2] + t * (b[2] - a[2])
        m = (dist < CORRIDOR_HALF) & (P[:, 2] > u + CLEAR_LO) & (P[:, 2] < u + CLEAR_HI)
        if m.any():
            hits.append(P[m])
    return np.concatenate(hits) if hits else np.zeros((0, 3))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    ap.add_argument("--truth", type=Path, default=None, help="folder of campus_manifest.json and the other layers")
    a = ap.parse_args()
    truth_dir = a.truth or a.dir
    fails, rows = [], []

    def check(ok, what, **info):
        rows.append(("PASS" if ok else "FAIL", what, info))
        if not ok:
            fails.append(what)

    glb, man_p = a.dir / "campus_landmarks.glb", a.dir / "campus_landmarks_manifest.json"
    man = json.loads(man_p.read_text())
    truth = json.loads((truth_dir / "campus_manifest.json").read_text())
    nodes, root, g = glb_meshes(glb)

    ident = (not root.translation or np.allclose(root.translation, 0)) and (not root.rotation or np.allclose(root.rotation, (0, 0, 0, 1))) \
        and (not root.scale or np.allclose(root.scale, 1))
    anchor = nodes.get("anchor_origin")
    check(root.name == "CampusLandmarks" and ident and anchor is not None and (not anchor[0] or np.allclose(anchor[0], 0))
          and anchor[3] is None, "frame: root CampusLandmarks at identity, empty anchor_origin at (0, 0, 0)")
    leafs = {n for n in (x["name"] for x in man["nodes"] if x["category"] == "door_leaf")}
    bad = [n for n, (t, r, s, T) in nodes.items() if n != "anchor_origin" and ((s and not np.allclose(s, 1)) or T is None
           or (r and not np.allclose(r, (0, 0, 0, 1)) and n not in leafs))]
    check(not bad, "frame: every node a mesh node, not scaled, not turned (door leaves excepted)", bad=bad[:5])

    others = other_names(truth_dir) | (other_names(a.dir) if a.dir != truth_dir else {})
    mesh_nodes = [n for n in nodes if n != "anchor_origin"]
    clash = [n for n in mesh_nodes if not n.startswith("lmk_") or n in others]
    check(not clash, "names: lmk_ prefix, unique across the layers in the folder", nodes=len(mesh_nodes), bad=clash[:5])

    mn = {n["name"]: n for n in man["nodes"]}
    check(set(mn) == set(mesh_nodes), "manifest: the same nodes as the GLB",
          only_manifest=sorted(set(mn) - set(mesh_nodes))[:5], only_glb=sorted(set(mesh_nodes) - set(mn))[:5])
    check(man.get("layer") == "landmarks" and man.get("units") == "metres" and man.get("schema") == 1 and flat_ok(man),
          "manifest: layer fields, objects and flat arrays only")

    known = {}
    for layer in ("buildings", "props"):
        p = truth_dir / f"campus_{layer}_manifest.json"
        if p.exists():
            known.update({q["name"]: q for q in json.loads(p.read_text())["nodes"]})
    missing = [n for n in man.get("replaces_nodes", []) if n not in known]
    check(not missing, "replaces: every replaced node is in the buildings or props layer",
          replaced=len(man.get("replaces_nodes", [])), missing=missing[:5])

    # nothing of a building's walls (a window, a pale band) floats over it: no seen wall face starts more than 1.5 m over
    # the highest point of its roof (a stair tower's top may stand a little over the main roof)
    floating = []
    for n, q in mn.items():
        roof = n.rsplit("_", 1)[0] + "_roof"
        if q.get("category") != "building_wall" or not q.get("render", True) or roof not in nodes or n not in nodes:
            continue
        top = float(nodes[roof][3][:, :, 2].max())
        z0 = nodes[n][3][:, :, 2].min(1)
        if (z0 > top + 1.5).any():
            floating.append((n, f"{int((z0 > top + 1.5).sum())} faces start above {top + 1.5:.1f} m, the highest at {float(z0.max()):.1f} m"))
    check(not floating, "buildings: no wall, window or band floats above its building's roof", bad=floating[:5])

    # a building the layer stands in for keeps its place and size: its collision runs along the whole truth outline,
    # reaches the wall height, and what it adds (towers, canopies, an entrance bay) stays close to the building
    by_id = {b["id"]: b for b in truth["buildings"]}
    replaced_ids = {known[n].get("building_id") for n in man.get("replaces_nodes", []) if n in known} - {"", None}
    worst = []
    for bid in sorted(replaced_ids):
        b = by_id[bid]
        fp = np.array([(p["e"], p["n"]) for p in b["footprint"]])
        cols = [nodes[n][3] for n, q in mn.items() if q.get("building_id") == bid and q.get("collider") != "none" and n in nodes]
        if not cols:
            worst.append((b["name"], "no collision node"))
            continue
        T = np.concatenate(cols)
        g0 = b["ground_u"]
        P = sample_triangles(T, 0.25)
        wall = P[(P[:, 2] > g0 + 0.5) & (P[:, 2] < g0 + min(2.5, b["height_m"] - 0.3))]
        # under deep eaves the outline is the roofs' drip line and the walls stand inside it: the layer says where
        eaves = next((q for q in man.get("eaves") or [] if q["building_id"] == bid), None)
        line = np.array([(p["e"], p["n"]) for p in eaves["walls"]]) if eaves else fp
        # a porch or an arcade that is open at the ground (kit.open_front): the walls stand behind it, all the way round
        fronts = [q for q in man.get("open_fronts") or [] if q["building_id"] == bid]
        if fronts and not eaves:
            cut = shapely.Polygon(fp).buffer(0).difference(shapely.union_all(
                [shapely.Polygon([(p["e"], p["n"]) for p in q["outline"]]).buffer(0.02, join_style="mitre") for q in fronts]))
            cut = max(getattr(cut, "geoms", [cut]), key=lambda q: q.area)
            if cut.area < 0.8 * shapely.Polygon(fp).area or not all(q.get("why") for q in fronts):
                worst.append((b["name"], "open fronts take more than a fifth of the outline, or say no reason"))
            line = np.array(cut.exterior.coords)[:-1]
        if eaves:
            d_in = near_line(line, np.vstack([fp, fp[:1]]))
            if not eaves["most_m"] <= 2.0 or d_in.max() > 4.0:
                worst.append((b["name"], f"eaves {eaves['most_m']} m deep, a wall corner {d_in.max():.2f} m off the outline"))
        ring = np.vstack([line, line[:1]])
        probes = np.concatenate([a + (bb - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(bb - a)) + 1))[:, None]
                                 for a, bb in zip(ring[:-1], ring[1:]) if np.linalg.norm(bb - a) > 1e-6])
        opens = [np.array([(p["e"], p["n"]) for p in o["outline"]]) for o in b.get("open_ground_floor") or []]
        if opens:                               # an open ground floor has columns, not a wall, along the outline
            probes = probes[[not any(near_ring(q, o, 0.6) for o in opens) for q in probes]]
        for dr in man.get("doors", []):         # nor has a doorway (its leaves may stand back in a recess)
            if dr["building_id"] == bid and len(probes):
                c, nrm = np.array([dr["centre"]["e"], dr["centre"]["n"]]), np.array([dr["normal_e"], dr["normal_n"]])
                rel = probes - c
                probes = probes[(np.abs(rel @ np.array([-nrm[1], nrm[0]])) > dr["width_m"] / 2 + 0.3) | (np.abs(rel @ nrm) > 2.0)]
        gap = 99.0
        miss = len(probes)
        if len(wall):
            d, _ = cKDTree(wall[:, :2]).query(probes)
            # an outline point inside the collision solid (the landmark's envelope reaches past it) is walled off too
            # (or within 5 cm of it: two joined blocks drawn a few millimetres apart leave a hairline between them)
            if len(probes):
                enc = np.zeros(len(probes), bool)
                for off in ((0, 0), (0.05, 0), (-0.05, 0), (0, 0.05), (0, -0.05)):
                    enc |= enclosed(T, probes + np.array(off), g0 + 1.0)
                d = np.where(enc, 0.0, d)
            gap, miss = float(d.max()) if len(d) else 0.0, int((d > 0.5).sum())
        V = T.reshape(-1, 3)
        own = np.vstack([fp] + [[(p["e"], p["n"]) for p in o["outline"]] for o in b.get("low_parts") or []])   # with its
        out = max(float((own.min(0) - V[:, :2].min(0)).max()), float((V[:, :2].max(0) - own.max(0)).max()), 0.0)   # low parts
        top = float(V[:, 2].max()) - g0
        if miss or out > 5.0 or top < b["height_m"] - 0.3:
            worst.append((b["name"], f"{miss} of {len(probes)} outline points with no wall within 0.5 m (worst {gap:.2f} m), "
                                     f"{out:.1f} m outside the outline, top {top:.2f} m against {b['height_m']}"))
    holes = {}
    for b in truth["buildings"]:
        floors = [t[:, :2] for n, q in mn.items() if q.get("building_id") == b["id"] and q.get("collider") != "none" and n in nodes
                  for t in nodes[n][3] if t[:, 2].max() < b["ground_u"] + 0.2]
        for o in b.get("sunken") or []:
            pit = shapely.Polygon([(p["e"], p["n"]) for p in o["outline"]]).buffer(-0.02)
            near = [q for q in shapely.make_valid(shapely.polygons(np.array(floors))) if q.intersects(pit)] if floors else []
            open_m2 = pit.difference(shapely.union_all(near)).area
            if open_m2 > 0.05:
                holes[f"{b['name']}: {o['name']}"] = round(open_m2, 2)
    check(not holes, "openings: a floor, a wall or a step to stand on under every opening in the ground (`sunken`)", open_m2=holes)
    check(not worst, "buildings: a replaced building's collision walls follow its whole outline, or the walls its eaves stand over (0.5 m, or enclose it), reach its height "
          "(0.3 m), and add nothing more than 5 m outside it and its low_parts", buildings=len(replaced_ids), bad=worst[:5])

    route = [(w["e"], w["n"], w["u"]) for w in truth["route"]["waypoints"]]
    rx, ry = np.array([p[0] for p in route]), np.array([p[1] for p in route])
    blocked = []
    for n, (_, _, _, T) in nodes.items():
        if T is None:
            continue
        c = T.reshape(-1, 3)
        if c[:, 0].max() < rx.min() - 3 or c[:, 0].min() > rx.max() + 3 or c[:, 1].max() < ry.min() - 3 or c[:, 1].min() > ry.max() + 3:
            continue
        h = corridor_hits(sample_triangles(T), route)
        if len(h):
            blocked.append((n, len(h), [round(float(v), 2) for v in h[0]]))
    check(not blocked, "route: nothing stands in the cart's corridor along the delivery route",
          half_width_m=CORRIDOR_HALF, clear_to_m=CLEAR_HI, bad=blocked[:5])

    badm = []
    for m in man.get("motions", []):
        ax = np.array([m["axis_e"], m["axis_n"], m["axis_u"]])
        q = mn.get(m["node"])
        if q is None or q["static"] or abs(np.linalg.norm(ax) - 1) > 1e-3 or m["seconds"] <= 0.2 or m["kind"] not in ("swing", "spin"):
            badm.append(m["node"])
    check(not badm, "motions: existing moving nodes, unit axes, sane periods", motions=len(man.get("motions", [])), bad=badm)

    # doors: leaves where the manifest says, in their building, and a way through the collision walls
    leaf_T = {n: nodes[n][3] for n in leafs if n in nodes}
    walls = np.concatenate([nodes[n][3] for n, q in mn.items() if q.get("collider") != "none" and n not in leafs
                            and n in nodes and nodes[n][3] is not None])
    lo_w, hi_w = walls.min(axis=1), walls.max(axis=1)
    badd, shut = [], []
    for dr in man.get("doors", []):
        hs = [np.array([dr[k]["e"], dr[k]["n"], dr[k]["u"]]) for k in ("hinge_l", "hinge_r")]
        for i, ln in enumerate(dr["leaf_nodes"]):
            q, nd = mn.get(ln), nodes.get(ln)
            h = hs[1] if ln.endswith("_r") else hs[0]
            org = None if nd is None else np.array([-nd[0][0], nd[0][2], nd[0][1]]) if nd[0] else np.zeros(3)
            if q is None or nd is None or q["category"] != "door_leaf" or q["collider"] != "box" or q["static"] \
                    or np.linalg.norm(org - h) > 0.01:
                badd.append((dr["id"], ln, "leaf missing, not a box-collider door_leaf, static, or not on its hinge"))
        b = by_id.get(dr["building_id"])
        c = np.array([dr["centre"]["e"], dr["centre"]["n"], dr["centre"]["u"]])
        nrm = np.array([dr["normal_e"], dr["normal_n"], 0.0])
        rings = [] if b is None else [np.array([(p["e"], p["n"]) for p in o]) for o in
                                      [b["footprint"]] + [q["outline"] for q in b.get("low_parts") or []]]
        if not any(near_ring(c, r, 5.0) for r in rings):
            badd.append((dr["id"], "", "not within 5 m of its building's outline"))
            continue
        if any(near_ring(c + 3.0 * nrm, r, 0.0) for r in rings) and not any(near_ring(c - 3.0 * nrm, r, 0.0) for r in rings):
            badd.append((dr["id"], "", "its normal points into the building"))
        along = np.array([-nrm[1], nrm[0], 0.0])
        w, top = dr["width_m"], dr["height_m"]
        near = np.all((hi_w[:, :2] > c[:2] - w - 2.5) & (lo_w[:, :2] < c[:2] + w + 2.5), axis=1)
        T = walls[near]
        hits = 0
        for s in (0.0, -(w / 2 - 0.15), w / 2 - 0.15):
            for z in sorted({0.3, min(1.0, top - 0.1), top - 0.1, WALK_HEAD - 0.1}):
                p = c + s * along + np.array([0, 0, z])
                hits += segment_hits(T, p + 1.5 * nrm, p - 0.6 * nrm)
        if hits:
            shut.append((dr["id"], hits))
    check(not badd and not shut, "doors: leaves on their hinges, in their building, and a gap in the collision walls",
          doors=len(man.get("doors", [])), leaves=len(leaf_T), bad=badd[:4], shut=shut[:6])

    # doors: nothing drawn stands in a doorway: a wall of another block, a corridor or a column right behind or in
    # front of the leaves shuts the door for anyone who sees it, whatever the collision walls say
    drawn = np.concatenate([nodes[n][3] for n, q in mn.items() if q.get("render", True) and q["category"] != "door_leaf"
                            and q.get("collider") == "none" and n in nodes and nodes[n][3] is not None])
    lo_d, hi_d = drawn.min(axis=1), drawn.max(axis=1)
    lined = []
    for dr in man.get("doors", []):
        c = np.array([dr["centre"]["e"], dr["centre"]["n"], dr["centre"]["u"]])
        nrm = np.array([dr["normal_e"], dr["normal_n"], 0.0])
        along = np.array([-nrm[1], nrm[0], 0.0])
        w, top = dr["width_m"], dr["height_m"]
        near = np.all((hi_d[:, :2] > c[:2] - DOOR_IN - w) & (lo_d[:, :2] < c[:2] + DOOR_IN + w), axis=1)
        T = drawn[near]
        hits = []
        for s in (0.0, -(w / 2 - 0.15), w / 2 - 0.15):
            for z in sorted({1.0, min(1.8, top - 0.2)}):
                p = c + s * along + np.array([0, 0, z])
                k = segment_hits(T, p + DOOR_OUT * nrm, p - DOOR_IN * nrm)
                if k:
                    hits.append((round(s, 2), z, k))
        if hits:
            lined.append((dr["id"], hits[0]))
    check(not lined, f"doors: nothing drawn in a doorway, {DOOR_OUT} m out to {DOOR_IN} m in, at 1.0 and 1.8 m",
          doors=len(man.get("doors", [])), bad=lined[:8], blocked=len(lined))

    noted = {n["part"] for n in man.get("notes", []) if n.get("source") and n.get("confidence") in CONFIDENCE}
    badn = [n for n in man.get("notes", []) if not n.get("source") or n.get("confidence") not in CONFIDENCE]
    check(set(man.get("parts", [])) <= noted and not badn, "notes: every part says where its sizes come from",
          parts=len(man.get("parts", [])), unnoted=sorted(set(man.get("parts", [])) - noted))

    both = unity_look_flicker.pairs(a.dir, truth_dir)
    bad = [p for p in both if p[0] > unity_look_flicker.MIN_AREA]
    check(not bad, f"flicker: no two drawn faces on one plane over {unity_look_flicker.MIN_AREA} m2 a pair, look layers",
          pairs=len(bad), m2=round(sum(p[0] for p in both), 1), bad=[(round(p[0], 2), *p[1:]) for p in bad[:5]])

    bad = unity_look_roof_gaps.faults({n: v[3] for n, v in nodes.items() if v[3] is not None}, man)
    check(not bad, "roofs: no gap between two roof pieces and no inner face seen from above", spots=len(bad), bad=bad[:8])

    unity_look_floating.selftest()
    bad = unity_look_floating.faults({n: v[3] for n, v in nodes.items() if v[3] is not None}, man,
                                     unity_look_floating.standing(truth_dir, glb_meshes))
    check(not bad, f"floating: every drawn piece holds, within {unity_look_floating.TOUCH} m, to something that "
          "reaches the ground",
          pieces=len(bad), m2=round(sum(p[0] for p in bad), 2), bad=[(p[0], *p[2], p[4][:2]) for p in bad[:8]])

    size = glb.stat().st_size
    check(size <= MAX_BYTES, "budget: campus_landmarks.glb at most 15 MB", mb=round(size / 1e6, 2),
          triangles=sum(int(n.get("triangles", 0)) for n in man["nodes"]))

    for st, what, info in rows:
        print(f"{st}  {what}  " + ", ".join(f"{k}={v}" for k, v in info.items()))
    print(f"\n{len(rows) - len(fails)} of {len(rows)} checks pass")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
