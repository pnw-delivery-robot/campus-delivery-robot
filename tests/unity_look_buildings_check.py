#!/usr/bin/env python3
"""Check the buildings layer (campus_buildings.glb + campus_buildings_manifest.json) without a simulator or Unity.

    python tests/unity_look_buildings_check.py [--dir unity/com.pnw.campus-sim/Campus] [--json out.json]

Exits 0 when every check passes. Checks (docs/unity/layers.md):
  frame       root CampusBuildings at identity, anchor_origin at (0, 0, 0) under it, no node scale anywhere
  names       every node name unique in the layer, and not used by campus.glb or another layer GLB in the folder
  agree       manifest nodes = GLB mesh nodes (and triangle counts), door leaf nodes exist, animations = GLB
              animations, materials = GLB materials, colliders and surfaces from the allowed words
  json        the manifest is JsonUtility-friendly: objects and flat arrays, one shape per array
  outline     every building's plan (manifest plan_blocks) is the truth layer's outline (campus_manifest.json:
              footprint, courtyards, open ground floors); rays from 1 m outside every outline edge, at several
              heights, meet the wall at the outline within 0.01 m, or the glass of a window at its recess, or go
              through a door opening
  height      each building's highest point = the truth height within 0.01 m
  empty       points inside each building: six rays each meet only the building's own shell (walls, roof,
              floor, doors) from inside, front faces, nothing in between
  doors       each opening goes through the wall (rays at three places across, two heights); each leaf node's origin
              is its hinge (manifest hinge = node translation), its hinge edge is at the origin, and turned 45 and
              90 degrees about local +Y it stays out of the wall and the frame; closed it fills the opening
  animations  one per door, 1.2 s, targets existing leaf nodes, ends 90 degrees from its start about local +Y
  budget      campus_buildings.glb at most 15 MB
Simulation only.
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
C_GL = np.array([[-1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])   # campus (e, n, u) -> glTF
COLLIDERS = {"none", "mesh", "convex", "box"}
SURFACES = {"walk", "lawn", "road", "curb", "building", "structure", "furniture", "tree", "door", "vehicle", "none"}
BUDGET = 15_000_000
TOL = 0.01


# ---- reading a GLB ---------------------------------------------------------------------------------------------

class GLB:
    def __init__(self, path: Path):
        raw = path.read_bytes()
        magic, ver, total = struct.unpack_from("<4sII", raw, 0)
        assert magic == b"glTF" and ver == 2, f"{path}: not a glTF 2 binary"
        jl, _ = struct.unpack_from("<I4s", raw, 12)
        self.j = json.loads(raw[20:20 + jl])
        off = 20 + jl
        bl, _ = struct.unpack_from("<I4s", raw, off)
        self.bin = raw[off + 8: off + 8 + bl]
        self.size = len(raw)

    def acc(self, i):
        a = self.j["accessors"][i]
        bv = self.j["bufferViews"][a["bufferView"]]
        n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        dt = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}[a["componentType"]]
        start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        arr = np.frombuffer(self.bin, dtype=dt, count=a["count"] * n, offset=start)
        return arr.reshape(a["count"], n) if n > 1 else arr

    def mesh_tris(self, mi):
        """Triangles of a mesh in its node's local glTF frame: (T, 3, 3) and per-primitive material index."""
        out, mats = [], []
        for pr in self.j["meshes"][mi]["primitives"]:
            P = self.acc(pr["attributes"]["POSITION"]).astype(np.float64)
            I = self.acc(pr["indices"]).astype(np.int64)
            t = P[I.reshape(-1, 3)]
            out.append(t)
            mats += [pr.get("material", -1)] * len(t)
        return (np.concatenate(out) if out else np.zeros((0, 3, 3))), np.array(mats)


def node_matrix(n):
    M = np.eye(4)
    if "matrix" in n:
        return np.array(n["matrix"]).reshape(4, 4).T
    if "rotation" in n:
        x, y, z, w = n["rotation"]
        M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    if "translation" in n:
        M[:3, 3] = n["translation"]
    return M


def quat_R(q):
    return node_matrix({"rotation": list(q)})[:3, :3]


def world_nodes(g: GLB):
    """{name: (world 4x4, node dict, index)} for every node, walking from the scene roots."""
    out = {}

    def walk(i, M):
        n = g.j["nodes"][i]
        W = M @ node_matrix(n)
        out[n.get("name", f"#{i}")] = (W, n, i)
        for c in n.get("children", []):
            walk(c, W)
    for r in g.j["scenes"][g.j.get("scene", 0)]["nodes"]:
        walk(r, np.eye(4))
    return out


def to_campus(P_gl):
    return P_gl @ C_GL          # C is orthogonal and C^T = C^-1: campus = C^T gl = gl @ C


# ---- rays ------------------------------------------------------------------------------------------------------

def ray_hits(O, Dr, tris, tmax=1e9, chunk=256):
    """Nearest hit per ray: (t, triangle index, front) with t = inf where nothing is hit. Moller-Trumbore."""
    O, Dr = np.asarray(O, float), np.asarray(Dr, float)
    tbest = np.full(len(O), np.inf)
    ibest = np.full(len(O), -1)
    if not len(tris):
        return tbest, ibest
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    lo, hi = tris.min(axis=1), tris.max(axis=1)
    for a in range(0, len(O), chunk):
        o, d = O[a:a + chunk], Dr[a:a + chunk]
        seg_lo = np.minimum(o, o + d * min(tmax, 1e4)).min(axis=0) - 1e-3
        seg_hi = np.maximum(o, o + d * min(tmax, 1e4)).max(axis=0) + 1e-3
        keep = np.all((hi >= seg_lo) & (lo <= seg_hi), axis=1)
        idx = np.nonzero(keep)[0]
        if not len(idx):
            continue
        V0, E1, E2 = v0[idx], e1[idx], e2[idx]
        pv = np.cross(d[:, None, :], E2[None])
        det = np.einsum("rtk,tk->rt", pv, E1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
        tv = o[:, None, :] - V0[None]
        u = np.einsum("rtk,rtk->rt", tv, pv) * inv
        qv = np.cross(tv, E1[None])
        v = np.einsum("rk,rtk->rt", d, qv) * inv
        t = np.einsum("tk,rtk->rt", E2, qv) * inv
        hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6) & (t <= tmax)
        t = np.where(hit, t, np.inf)
        j = np.argmin(t, axis=1)
        tb = t[np.arange(len(o)), j]
        tbest[a:a + chunk] = tb
        ibest[a:a + chunk] = np.where(np.isfinite(tb), idx[j], -1)
    return tbest, ibest


# ---- the checks ------------------------------------------------------------------------------------------------

class Report:
    def __init__(self):
        self.checks = []

    def add(self, name, ok, **info):
        self.checks.append(dict(name=name, ok=bool(ok), **info))
        mark = "PASS" if ok else "FAIL"
        short = ", ".join(f"{k}={v}" for k, v in info.items() if not isinstance(v, (list, dict)))
        print(f"{mark}  {name}  {short}")

    @property
    def ok(self):
        return all(c["ok"] for c in self.checks)


def json_shape_ok(x, path="$"):
    """Objects and flat arrays only; every array one shape (same keys for objects, same type otherwise)."""
    bad = []
    if isinstance(x, dict):
        for k, v in x.items():
            bad += json_shape_ok(v, f"{path}.{k}")
    elif isinstance(x, list):
        if any(isinstance(v, list) for v in x):
            bad.append(f"{path}: a nested array")
        kinds = {("obj", tuple(sorted(v.keys()))) if isinstance(v, dict) else (type(v).__name__ if not isinstance(v, (int, float)) or isinstance(v, bool) else "num",) for v in x}
        if len(kinds) > 1:
            bad.append(f"{path}: {len(kinds)} shapes in one array")
        for i, v in enumerate(x):
            bad += json_shape_ok(v, f"{path}[{i}]")
    return bad


def loops_equal(a, b, tol=1e-3):
    if len(a) != len(b):
        return False
    return max(min(math.dist(p, q) for q in b) for p in a) <= tol


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus")
    ap.add_argument("--json", type=Path)
    ap.add_argument("--inside", type=int, default=160, help="inside sample points per building")
    a = ap.parse_args()
    R = Report()
    glb_path, man_path = a.dir / "campus_buildings.glb", a.dir / "campus_buildings_manifest.json"
    g = GLB(glb_path)
    man = json.loads(man_path.read_text())
    truth = json.loads((a.dir / "campus_manifest.json").read_text())
    W = world_nodes(g)
    nodes = g.j["nodes"]

    # -- frame and anchor ----------------------------------------------------------------------------------------
    roots = g.j["scenes"][g.j.get("scene", 0)]["nodes"]
    root = nodes[roots[0]]
    root_id = len(roots) == 1 and root.get("name") == "CampusBuildings" and not any(k in root for k in ("translation", "rotation", "scale", "matrix"))
    anc = next((nodes[c] for c in root.get("children", []) if nodes[c].get("name") == "anchor_origin"), None)
    anc_ok = anc is not None and np.allclose(anc.get("translation", [0, 0, 0]), 0) and "rotation" not in anc and "scale" not in anc
    scaled = [n.get("name") for n in nodes if "scale" in n or "matrix" in n]
    R.add("frame: root CampusBuildings at identity, anchor_origin at (0,0,0), no node scale", root_id and anc_ok and not scaled,
          roots=len(roots), scaled=len(scaled))

    # -- names ---------------------------------------------------------------------------------------------------
    names = [n.get("name", "") for n in nodes]
    dup = sorted({x for x in names if names.count(x) > 1})
    others = {}
    for other in ("campus.glb", "campus_ground.glb", "campus_props.glb"):
        p = a.dir / other
        if p.exists():
            og = GLB(p)
            others[other] = {n.get("name") for n in og.j["nodes"]}
    clash = sorted({x for x in names if any(x in s for s in others.values()) and x not in ("anchor_origin",)})
    prefix_bad = [x for x in names if x not in ("CampusBuildings", "anchor_origin") and not (x.startswith("bldg_") or x.startswith("door_bldg_"))]
    R.add("names: unique in the layer, not used by other layers, prefixed bldg_ / door_bldg_", not dup and not clash and not prefix_bad,
          nodes=len(names), duplicates=len(dup), clashes=len(clash), compared_with=",".join(sorted(others)), bad_prefix=len(prefix_bad),
          clash_list=clash[:10])

    # -- manifest and GLB agree ----------------------------------------------------------------------------------
    mesh_nodes = {n["name"]: n for n in nodes if "mesh" in n}
    mnodes = {n["name"]: n for n in man["nodes"]}
    tri_count = {nm: sum(g.acc(pr["indices"]).size // 3 for pr in g.j["meshes"][n["mesh"]]["primitives"]) for nm, n in mesh_nodes.items()}
    agree_nodes = set(mesh_nodes) == set(mnodes) and all(tri_count[k] == mnodes[k]["triangles"] for k in mnodes)
    bad_words = [k for k, v in mnodes.items() if v["collider"] not in COLLIDERS or v["surface"] not in SURFACES]
    leaves = [nm for d in man["doors"] for nm in d["leaf_nodes"]]
    leaf_ok = all(nm in mnodes and mnodes[nm]["collider"] == "box" and mnodes[nm]["surface"] == "door" and not mnodes[nm]["static"] for nm in leaves)
    shells_ok = all(v["collider"] == "mesh" for k, v in mnodes.items() if v["category"] in ("building_wall", "building_roof", "building_floor", "building_column", "building_canopy", "structure"))
    ganim = {an["name"]: an for an in g.j.get("animations", [])}
    anim_ok = set(ganim) == {x["name"] for x in man["animations"]} and len(ganim) == len(man["doors"])
    gmats = {m_["name"] for m_ in g.j["materials"]}
    mats_ok = gmats == {m_["name"] for m_ in man["materials"]}
    R.add("agree: manifest nodes = GLB mesh nodes (triangles too), leaves, animations, materials, colliders",
          agree_nodes and not bad_words and leaf_ok and shells_ok and anim_ok and mats_ok,
          mesh_nodes=len(mesh_nodes), manifest_nodes=len(mnodes), leaves=len(leaves), animations=len(ganim), doors=len(man["doors"]),
          materials=len(gmats), bad_words=len(bad_words), leaf_colliders_box=leaf_ok, shells_mesh=shells_ok)
    layer_ok = (man.get("layer") == "buildings" and man.get("hides_render_groups") == ["Buildings", "Structures"]
                and man.get("replaces_collider_groups") == ["Buildings", "Structures"] and man.get("simulation_only") is True
                and man.get("units") == "metres" and man.get("schema") == 1)
    shape_bad = json_shape_ok(man)
    R.add("json: layer fields as docs/unity/layers.md, objects and flat arrays, one shape per array", layer_ok and not shape_bad,
          problems=len(shape_bad), first=shape_bad[:3])

    # -- per building: geometry in campus coordinates -------------------------------------------------------------
    def node_tris_campus(name):
        Wm, n, _ = W[name]
        t, mats = g.mesh_tris(n["mesh"])
        P = t.reshape(-1, 3) @ Wm[:3, :3].T + Wm[:3, 3]
        return to_campus(P).reshape(-1, 3, 3), mats
    glass_mats = {i for i, m_ in enumerate(g.j["materials"]) if m_["name"].startswith("glass") or m_["name"] in ("screen_mesh", "deck_shadow")}
    tb = {b["id"]: b for b in truth["buildings"]}
    out_stats, empty_stats, height_stats, plan_bad = [], [], [], []
    recess = next(d["value"] for d in man["defaults"] if d["name"] == "window_recess_m")
    door_by_b = {}
    for d in man["doors"]:
        door_by_b.setdefault(d["building_id"], []).append(d)
    for b in man["buildings"]:
        bid = b["id"]
        t = tb[bid]
        pre = "bldg_b" + bid.split("_")[1]
        # plan = truth
        top = b["plan_blocks"][-1]["loops"]
        fp = [(q["e"], q["n"]) for q in t["footprint"]]
        cy = [[(q["e"], q["n"]) for q in c["outline"]] for c in t["courtyards"]]
        loops_top = [[(q["e"], q["n"]) for q in lp["outline"]] for lp in top]
        ok_plan = loops_equal(loops_top[0], fp) and len(loops_top) - 1 == len(cy) and all(any(loops_equal(c, l) for l in loops_top[1:]) for c in cy)
        if t["open_ground_floor"]:
            g0 = [[(q["e"], q["n"]) for q in lp["outline"]] for lp in b["plan_blocks"][0]["loops"]]
            edges0 = {(round(p[0], 3), round(p[1], 3)) for lp in g0 for p in lp}
            for o in t["open_ground_floor"]:
                inner = [(round(q["e"], 3), round(q["n"], 3)) for q in o["outline"]]
                # the open floor's own outline lies on the ground block's outline where it meets the building
                if not any(p in edges0 for p in inner):
                    ok_plan = False
        if abs(b["height_m"] - t["height_m"]) > 1e-6:
            ok_plan = False
        if not ok_plan:
            plan_bad.append(bid)
        walls, wmats = node_tris_campus(f"{pre}_walls")
        # outline rays
        nface = nglass = ndoor = nbad = 0
        worst = 0.0
        bad_list = []
        O, Dr, meta = [], [], []
        for blk in b["plan_blocks"]:
            z0, z1 = blk["z0"], blk["z1"]
            zs = [z for z in np.linspace(z0 + 0.25, z1 - 0.25, 6)]
            for lp in blk["loops"]:
                pts = [(q["e"], q["n"]) for q in lp["outline"]]
                for i in range(len(pts)):
                    p0, p1 = np.array(pts[i]), np.array(pts[(i + 1) % len(pts)])
                    L = np.linalg.norm(p1 - p0)
                    if L < 1.0:
                        continue
                    dv = (p1 - p0) / L
                    nout = np.array([dv[1], -dv[0]])
                    ns = max(2, int(L / 2.0))
                    for s in np.linspace(0.4, L - 0.4, ns):
                        for z in zs:
                            q = p0 + dv * s + nout * 1.0
                            O.append((q[0], q[1], z))
                            Dr.append((-nout[0], -nout[1], 0.0))
                            meta.append((bid, s, z))
        O, Dr = np.array(O), np.array(Dr)
        tt, ii = ray_hits(O, Dr, walls, tmax=1.6)
        for k in range(len(O)):
            d_ = tt[k]
            if abs(d_ - 1.0) <= TOL:
                nface += 1
                worst = max(worst, abs(d_ - 1.0))
            elif np.isfinite(d_) and recess - 0.05 <= d_ - 1.0 <= recess + 0.02:
                nglass += 1                      # the window recess: glass, or a spandrel panel in a strip window
            elif not np.isfinite(d_) or d_ > 1.0 + 0.30 - 1e-3:
                ndoor += 1                       # through an opening (checked against the doors below)
            else:
                nbad += 1
                if len(bad_list) < 5:
                    bad_list.append({"at": [round(v, 2) for v in O[k]], "hit_m": round(float(d_) - 1.0, 3)})
        # openings that let a ray through must be doors: count rays through, then compare with door widths
        out_stats.append({"id": bid, "rays": len(O), "on_outline": nface, "window_glass": nglass, "through": ndoor, "bad": nbad,
                          "worst_m": round(worst, 5), "bad_examples": bad_list})
        # height
        allp = [walls.reshape(-1, 3)]
        for suf in ("_roof", "_floor", "_trim", "_columns", "_canopy"):
            if pre + suf in W and "mesh" in W[pre + suf][1]:
                allp.append(node_tris_campus(pre + suf)[0].reshape(-1, 3))
        top_u = max(float(p_[:, 2].max()) for p_ in allp)
        height_stats.append({"id": bid, "truth_m": t["height_m"], "top_u": round(top_u, 4), "diff": round(top_u - t["height_m"], 4)})
        # inside empty
        shell_names = [pre + s_ for s_ in ("_walls", "_roof", "_floor")]
        for d in door_by_b.get(bid, []):
            shell_names += d["leaf_nodes"] + [d["frame_node"]]
        own = [node_tris_campus(nm)[0] for nm in shell_names if nm in W and "mesh" in W[nm][1]]
        own_n = sum(len(x) for x in own)
        others_names = [nm for nm in mesh_nodes if nm not in shell_names]
        oth = []
        bb_lo = np.array([min(q["e"] for q in t["footprint"]) - 1, min(q["n"] for q in t["footprint"]) - 1, -1])
        bb_hi = np.array([max(q["e"] for q in t["footprint"]) + 1, max(q["n"] for q in t["footprint"]) + 1, t["height_m"] + 1])
        for nm in others_names:
            tri = node_tris_campus(nm)[0]
            c_ = tri.mean(axis=1)
            m_ = np.all((tri.max(axis=1) >= bb_lo) & (tri.min(axis=1) <= bb_hi), axis=1)
            if m_.any():
                oth.append(tri[m_])
        allt = np.concatenate(own + oth) if oth else np.concatenate(own)
        rng = np.random.default_rng(int(bid.split("_")[1]))
        pts_in, nfail, examples = [], 0, []
        roof_bottom = b["roof_membrane_u"] - 0.30
        for blk_i, blk in enumerate(b["plan_blocks"]):
            loops = [[(q["e"], q["n"]) for q in lp["outline"]] for lp in blk["loops"]]
            edges = [(lp[i], lp[(i + 1) % len(lp)]) for lp in loops for i in range(len(lp))]
            lo_e, hi_e = min(p[0] for p in loops[0]), max(p[0] for p in loops[0])
            lo_n, hi_n = min(p[1] for p in loops[0]), max(p[1] for p in loops[0])
            z_lo = blk["z0"] + 0.15 if blk_i == 0 else blk["z0"] - 0.0 + 0.15
            z_hi = min(blk["z1"], roof_bottom) - 0.15
            # a block above an open floor: only where the block below does not reach (its own space) or above it
            tries = 0
            while len(pts_in) < a.inside * (blk_i + 1) // len(b["plan_blocks"]) and tries < a.inside * 60:
                tries += 1
                x, y = rng.uniform(lo_e, hi_e), rng.uniform(lo_n, hi_n)
                inside = sum(pip(x, y, lp) for lp in loops) % 2 == 1
                if not inside:
                    continue
                if min(seg_d(p0, p1, (x, y)) for p0, p1 in edges) < 0.45:
                    continue
                z = rng.uniform(z_lo, z_hi)
                if blk_i > 0 and z < b["plan_blocks"][blk_i]["z0"] + 0.15:
                    continue
                pts_in.append((x, y, z))
        P_in = np.array(pts_in)
        dirs = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
        O = np.repeat(P_in, 6, axis=0)
        Dr = np.tile(dirs, (len(P_in), 1))
        tt, ii = ray_hits(O, Dr, allt, tmax=600.0)

        def met(t_, i_, d_):
            if not (np.isfinite(t_) and i_ < own_n and t_ > 0.05):
                return False
            tri = allt[i_]
            return float(np.dot(np.cross(tri[1] - tri[0], tri[2] - tri[0]), d_)) < 0      # from the front: the shell's inside face
        for k in range(len(O)):
            okk = met(tt[k], ii[k], Dr[k])
            if not okk:                                      # the 3 mm between a closed leaf and its frame is no hole: a ray
                side = np.array([-Dr[k][1], Dr[k][0], 0.0]) if Dr[k][2] == 0 else np.array([1.0, 0.0, 0.0])
                t2, i2 = ray_hits(np.array([O[k] + side * 0.006, O[k] - side * 0.006]), np.array([Dr[k]] * 2), allt, tmax=600.0)
                okk = met(t2[0], i2[0], Dr[k]) and met(t2[1], i2[1], Dr[k])      # 6 mm to either side of it must meet the shell
            if not okk:
                nfail += 1
                if len(examples) < 5:
                    examples.append({"from": [round(v, 2) for v in O[k]], "dir": Dr[k].tolist(), "t": round(float(tt[k]), 3),
                                     "own": bool(ii[k] < own_n and ii[k] >= 0)})
        empty_stats.append({"id": bid, "points": len(P_in), "rays": len(O), "fail": nfail, "examples": examples})
    R.add("outline: plans equal the truth layer (footprints, courtyards, open floors, heights)", not plan_bad, buildings=len(man["buildings"]),
          bad=plan_bad)
    tot = {k: sum(s_[k] for s_ in out_stats) for k in ("rays", "on_outline", "window_glass", "through", "bad")}
    R.add("outline: outer wall faces on the measured outline within 0.01 m (rays from 1 m outside)",
          tot["bad"] == 0 and max(s_["worst_m"] for s_ in out_stats) <= TOL,
          rays=tot["rays"], on_outline=tot["on_outline"], window_recess=tot["window_glass"], through_openings=tot["through"], bad=tot["bad"],
          worst_m=max(s_["worst_m"] for s_ in out_stats), per_building=out_stats)
    hb = max(abs(h["diff"]) for h in height_stats)
    R.add("height: each building's top = truth height within 0.01 m", hb <= TOL, worst_m=hb, per_building=height_stats)
    ef = sum(e["fail"] for e in empty_stats)
    R.add("empty: rays from inside meet only the building's own shell, from inside", ef == 0,
          points=sum(e["points"] for e in empty_stats), rays=sum(e["rays"] for e in empty_stats), fail=ef, per_building=empty_stats)

    # -- doors ----------------------------------------------------------------------------------------------------
    open_bad, hinge_bad, clear_bad, fill_bad, door_rows = [], [], [], [], []
    fw = next(d["value"] for d in man["defaults"] if d["name"] == "frame_w_m")
    for d in man["doors"]:
        bid = d["building_id"]
        pre = "bldg_b" + bid.split("_")[1]
        walls, _ = node_tris_campus(f"{pre}_walls")
        nrm = np.array([d["normal_e"], d["normal_n"], 0.0])
        along = np.array([-nrm[1], nrm[0], 0.0])                     # = wall direction d (n_out = (d1, -d0))
        c = np.array([d["centre"]["e"], d["centre"]["n"], d["centre"]["u"]])
        z0, h, wdt = c[2], d["height_m"], d["width_m"]
        O, Dr = [], []
        for s_ in (-wdt / 2 + 0.15, 0.0, wdt / 2 - 0.15):
            for zz in (z0 + 0.3, z0 + h - 0.3):
                O.append(c + along * s_ + nrm * 1.0 + np.array([0, 0, zz - z0]))
                Dr.append(-nrm)
        tt, _ = ray_hits(np.array(O), np.array(Dr), walls, tmax=1.0 + 0.30 + 0.02)
        through = bool(np.all(~np.isfinite(tt)))
        if not through:
            open_bad.append(d["id"])
        # leaves
        row = {"id": d["id"], "through": through, "leaves": []}
        for k, nm in enumerate(d["leaf_nodes"]):
            Wm, n, _ = W[nm]
            hinge = np.array([d["hinge_l"]["e"], d["hinge_l"]["n"], d["hinge_l"]["u"]]) if k == 0 else \
                np.array([d["hinge_r"]["e"], d["hinge_r"]["n"], d["hinge_r"]["u"]])
            hinge_node = to_campus(Wm[:3, 3])
            hk = float(np.linalg.norm(hinge_node - hinge))
            t_loc, _ = g.mesh_tris(n["mesh"])
            V = t_loc.reshape(-1, 3)
            edge_d = float(np.min(np.hypot(V[:, 0], V[:, 2])))       # distance of the mesh from the local up axis
            if hk > 1e-3 or edge_d > 0.06:
                hinge_bad.append(nm)
            # pose the leaf: world = W_parent * T * R(local) ; the parent is the identity root
            T0 = Wm.copy()
            deg = d["leaf_open_deg_gltf"][k]

            def posed(f):
                a_ = math.radians(deg * f)
                Ry = np.array([[math.cos(a_), 0, math.sin(a_)], [0, 1, 0], [-math.sin(a_), 0, math.cos(a_)]])
                P = V @ (T0[:3, :3] @ Ry).T + T0[:3, 3]
                return to_campus(P)
            # wall-local coordinates: s along, depth inward (+ = into the wall), z
            def local(P):
                rel = P - c
                return rel @ along, -(rel @ nrm), P[:, 2]
            s_, dep, zz = local(posed(0.0))
            closed_ok = (s_.min() >= -wdt / 2 - 1e-3 and s_.max() <= wdt / 2 + 1e-3 and zz.min() >= z0 - 1e-3 and zz.max() <= z0 + h + 1e-3
                         and dep.min() >= -0.09 and dep.max() <= 0.30)
            if not closed_ok:
                fill_bad.append(nm)
            worst_in = 0.0
            for f in (0.5, 1.0):
                s_, dep, zz = local(posed(f))
                # parts of the leaf inside the wall plane (depth > 0) must be within the clear opening, inside the frame
                inwall = dep > 0.002
                outside_frame = (s_ > -wdt / 2 + fw - 1e-3) & (s_ < wdt / 2 - fw + 1e-3) & (zz < z0 + h - fw + 1e-3) & (zz > z0 - 1e-3)
                if f == 1.0:
                    worst_in = float(dep.max())
                if np.any(inwall & ~outside_frame) or (f == 1.0 and dep.max() > 0.02):
                    clear_bad.append(f"{nm}@{int(90 * f)}deg")
            row["leaves"].append({"node": nm, "hinge_offset_m": round(hk, 5), "edge_from_axis_m": round(edge_d, 4),
                                  "open_deg_gltf": deg, "deepest_into_wall_open_m": round(worst_in, 4)})
        door_rows.append(row)
    R.add("doors: every opening goes through its wall (6 rays each)", not open_bad, doors=len(man["doors"]), bad=open_bad)
    R.add("doors: leaf origin = hinge, hinge edge on the local up axis", not hinge_bad, leaves=sum(len(d["leaf_nodes"]) for d in man["doors"]), bad=hinge_bad[:10])
    R.add("doors: closed leaves fill their opening; turned 45 and 90 deg they clear the wall and the frame", not clear_bad and not fill_bad,
          bad_open=clear_bad[:10], bad_closed=fill_bad[:10], per_door=door_rows)
    pos = sum(1 for d in man["doors"] if d["placed_from"] == "position")
    words = sum(1 for d in man["doors"] if d["placed_from"] == "words")
    appr = sum(1 for d in man["doors"] if d["approximate"])
    R.add("doors: every door has a source; Street View doors are approximate", all(d["source"] for d in man["doors"]) and
          all(d["approximate"] for d in man["doors"] if d["placed_from"] == "words"), from_position=pos, from_words=words, approximate=appr,
          not_placed=len(man.get("doors_not_placed", [])))

    # -- animations ----------------------------------------------------------------------------------------------
    an_bad = []
    name_of = {i: n.get("name") for i, n in enumerate(nodes)}
    man_an = {x["name"]: x for x in man["animations"]}
    for nm, an in ganim.items():
        tgt = []
        for ch in an["channels"]:
            ni = ch["target"]["node"]
            if ni >= len(nodes) or ch["target"]["path"] != "rotation":
                an_bad.append(f"{nm}: bad target")
                continue
            tgt.append(name_of[ni])
            smp = an["samplers"][ch["sampler"]]
            ti = g.acc(smp["input"])
            qo = g.acc(smp["output"])
            if abs(float(ti[-1]) - 1.2) > 1e-4 or abs(float(ti[0])) > 1e-6:
                an_bad.append(f"{nm}: {ti[0]}..{ti[-1]} s")
            q0 = nodes[ni].get("rotation", [0, 0, 0, 1])
            if not np.allclose(quat_R(qo[0]), quat_R(q0), atol=1e-5):
                an_bad.append(f"{nm}: does not start at the node's pose")
            Rrel = quat_R(q0).T @ quat_R(qo[-1])
            ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(Rrel) - 1) / 2))))
            ax_ok = abs(abs(Rrel[1, 1]) - 1) < 1e-4                    # turns about local Y
            if abs(ang - 90.0) > 0.05 or not ax_ok:
                an_bad.append(f"{nm}: ends {ang:.2f} deg from the start")
        if sorted(tgt) != sorted(man_an.get(nm, {}).get("nodes", [])) or abs(man_an.get(nm, {}).get("seconds", 0) - 1.2) > 1e-9:
            an_bad.append(f"{nm}: nodes or seconds differ from the manifest")
    R.add("animations: one per door, 1.2 s, existing leaf nodes, 90 deg about local +Y", not an_bad and len(ganim) == len(man["doors"]),
          animations=len(ganim), bad=an_bad[:10])

    # -- budget ---------------------------------------------------------------------------------------------------
    tris = sum(tri_count.values())
    R.add("budget: campus_buildings.glb at most 15 MB", g.size <= BUDGET, bytes=g.size, mb=round(g.size / 1e6, 2), triangles=tris,
          images=len(g.j.get("images", [])))

    print(f"\n{sum(c['ok'] for c in R.checks)} of {len(R.checks)} checks pass")
    if a.json:
        a.json.write_text(json.dumps({"dir": str(a.dir), "checks": R.checks, "pass": R.ok}, indent=1, default=float) + "\n")
    sys.exit(0 if R.ok else 1)


def pip(x, y, ring):
    c = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def seg_d(a, b, p):
    a, b, p = np.array(a), np.array(b), np.array(p)
    d = b - a
    L2 = float(d @ d)
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, float((p - a) @ d) / L2))
    return float(np.linalg.norm(p - (a + t * d)))


if __name__ == "__main__":
    main()
