#!/usr/bin/env python3
"""Check the ground layer (campus_ground.glb + campus_ground_manifest.json) against the layer contract
(docs/unity/layers.md) and against the truth layer (campus.glb), with no simulator and no Unity.

    python tests/unity_look_ground_check.py --dir unity/com.pnw.campus-sim/Campus --from build/campus [--json out.json]

`--dir` holds the ground layer and the truth layer; `--from` is the generator run the layer was built from (for
its surface maps, which say where the pavement is). Exits 1 if any check fails.

What it checks:
  * frame: one root `CampusGround` at identity, an empty `anchor_origin` at (0, 0, 0) under it, no node with a
    translation, rotation, scale or matrix; every mesh node named `ground_...`, unique here and against the
    node names of campus.glb (and of the other layers' GLBs, if they are there);
  * the manifest: the contract's fields, hides Ground, Curbs and Trees, replaces no collider, every node
    `collider: "none"`, nodes and triangle and instance counts equal to the GLB's, JsonUtility-friendly shapes;
  * glTF: PBR metallic-roughness materials, textures embedded (no URI), samplers that repeat, unit normals,
    triangles wound with their normals, EXT_mesh_gpu_instancing and KHR_mesh_quantization declared where used;
  * real-world texture size: on every surface, UV distance times the material's tile equals the distance in
    metres (edges over 5 cm), so each texture repeats at its true size;
  * heights: every up-facing visual surface against the top of the truth layer's Collision group at sampled
    points (every corner, moved 1 cm into its triangle, and area-weighted random points): within 0.01 m (paint
    and warning strips: 0 to 0.01 m above). Points within 2 cm of a step in the collision (a curb face, or the
    open edge of a ramp or landing), where the top jumps by up to 0.15 m, are counted and reported apart, and
    must stay under 0.5 % of all;
  * surfaces: no walk over the truth's turf (its lawn collision); walks on what the generator's surface maps
    call pavement and lawns on what they call lawn (within 1.5 map pixels, the maps' own precision; area-
    weighted points, the outer 10 m of the generated ground left out); the reverse: sampled turf is covered by
    the lawn visual, sampled raised pavement by a walk, plaza, curb or ramp visual;
  * under buildings (the truth manifest's footprints, less courtyards): no lawn visual and no grass tuft; one node
    `ground_slab_<building id>` a building (category building_slab, its `building_id`), every triangle inside its
    own footprint less courtyards and open ground floors, and covering it (the top visual on 95 % of points 1 cm
    or more inside, and with the curbs, ramps and car surfaces an outline reaches over on 99.9 %); turf and pavement under a building may be covered by its slab (the reverse checks);
  * trees: one trunk and one crown instance at every truth trunk (campus.glb tree_trunks), within 5 cm, trunk
    radius within 1 cm; every solid trunk (collision_tree_trunks) has one; no trunk on paving (the surface maps,
    lawn within 0.3 m) unless worlds_src/pnw_hammond_extra.yaml ground.trees_on_pavement lists it with a source;
  * grass tufts (if any): a single-sided alpha-cut material (cut-off at most 0.5), every normal within 10 degrees
    of up, every card written in both windings, so both sides are lit as the lawn (a double-sided material has the
    renderer reverse the normal on back faces: up became down and the tufts were dark blobs); every blade base of
    every instance over the lawn visual and at its height (within 5 mm);
  * budget: the GLB at most 15 MB.
Simulation only.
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
from shapely.geometry import Polygon

ROOT = Path(__file__).resolve().parents[1]
COMP = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
BUDGET = 15_000_000
TOL = 0.01
CURB_BAND = 0.02
CONTRACT_KEYS = ["schema", "layer", "units", "generator", "generated", "source_commit", "simulation_only",
                 "hides_render_groups", "replaces_collider_groups", "nodes", "doors", "animations", "materials"]
NODE_KEYS = ["name", "category", "render", "collider", "surface", "static"]
# what may be the top visual inside a building outline besides its slab: curbs, ramps and car surfaces the outline
# reaches over (the truth's levels there are not raised ground, so no slab)
KEEP_UNDER_BUILDINGS = {"ground_curbs", "ground_ramps", "ground_warning_domes", "ground_roads", "ground_car_parks",
                        "ground_paint_white", "ground_paint_yellow", "ground_pads"}
SURFACES = {"walk", "lawn", "road", "curb", "building", "structure", "furniture", "tree", "door", "vehicle", "none"}


class Glb:
    def __init__(self, path: Path):
        self.path = path
        self.g = pygltflib.GLTF2.load(str(path))
        self.blob = self.g.binary_blob() or b""

    def acc(self, i):
        a = self.g.accessors[i]
        v = self.g.bufferViews[a.bufferView]
        dt, n = COMP[a.componentType], NCOMP[a.type]
        off, size = (v.byteOffset or 0) + (a.byteOffset or 0), np.dtype(dt).itemsize * n
        if v.byteStride and v.byteStride != size:      # e.g. KHR_mesh_quantization's normals: 3 bytes in 4
            raw = np.frombuffer(self.blob, np.uint8, count=v.byteStride * a.count, offset=off).reshape(a.count, v.byteStride)
            arr = np.ascontiguousarray(raw[:, :size]).view(dt).reshape(a.count, n)
        else:
            arr = np.frombuffer(self.blob, dtype=dt, count=a.count * n, offset=off).reshape(a.count, n)
        if a.normalized and np.dtype(dt).kind == "i":
            return np.maximum(arr.astype(np.float64) / np.iinfo(dt).max, -1.0)
        return arr.astype(np.float64) / np.iinfo(dt).max if a.normalized else arr

    def tris(self, mesh_index):
        """[(P (k, 3, 3) glTF, N (k, 3, 3), UV (k, 3, 2), material index)] per primitive."""
        out = []
        for p in self.g.meshes[mesh_index].primitives:
            I = self.acc(p.indices).reshape(-1).astype(np.int64).reshape(-1, 3)
            P = self.acc(p.attributes.POSITION)
            N = self.acc(p.attributes.NORMAL) if p.attributes.NORMAL is not None else np.zeros_like(P)
            UV = self.acc(p.attributes.TEXCOORD_0) if p.attributes.TEXCOORD_0 is not None else np.zeros((len(P), 2))
            out.append((P[I].astype(float), N[I].astype(float), UV[I].astype(float), p.material))
        return out

    def node_by_name(self):
        return {n.name: (i, n) for i, n in enumerate(self.g.nodes)}


def to_campus(P):
    """glTF (X, Y, Z) -> campus (e, n, u)."""
    return np.stack([-P[..., 0], P[..., 2], P[..., 1]], -1)


class TriIndex:
    """Top surface of a set of triangles seen from above: the highest triangle under each query point."""

    def __init__(self, T, labels, cell=4.0):
        """T: (k, 3, 3) campus triangles; labels: (k,) int. Vertical triangles are left out."""
        e1, e2 = T[:, 1, :2] - T[:, 0, :2], T[:, 2, :2] - T[:, 0, :2]
        area2 = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
        keep = np.abs(area2) > 1e-10
        self.T, self.lab = T[keep], np.asarray(labels)[keep]
        self.cell = cell
        lo, hi = self.T[:, :, :2].min(1), self.T[:, :, :2].max(1)
        big = ((hi - lo) > 60.0).any(1)
        self.big = np.nonzero(big)[0]
        small = np.nonzero(~big)[0]
        self.o = lo[small].min(0) - cell if len(small) else np.zeros(2)
        c0 = np.floor((lo[small] - self.o) / cell).astype(int)
        c1 = np.floor((hi[small] - self.o) / cell).astype(int)
        self.nx = int(c1[:, 0].max()) + 2 if len(small) else 1
        cells, ids = [], []
        span = (c1 - c0 + 1)
        for k in range(len(small)):
            xs = np.arange(c0[k, 0], c1[k, 0] + 1)
            ys = np.arange(c0[k, 1], c1[k, 1] + 1)
            cc = (ys[:, None] * self.nx + xs[None, :]).ravel()
            cells.append(cc)
            ids.append(np.full(len(cc), small[k]))
        if cells:
            cells, ids = np.concatenate(cells), np.concatenate(ids)
            order = np.argsort(cells, kind="stable")
            self.cells, self.ids = cells[order], ids[order]
        else:
            self.cells, self.ids = np.zeros(0, int), np.zeros(0, int)
        del span

    def _test(self, pts, cand_pt, cand_tri):
        T = self.T[cand_tri]
        p = pts[cand_pt]
        a, b, c = T[:, 0, :2], T[:, 1, :2], T[:, 2, :2]
        v0, v1, v2 = b - a, c - a, p - a
        den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
        w1 = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den
        w2 = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
        w0 = 1 - w1 - w2
        eps = -1e-7
        inside = (w0 >= eps) & (w1 >= eps) & (w2 >= eps)
        z = w0 * T[:, 0, 2] + w1 * T[:, 1, 2] + w2 * T[:, 2, 2]
        return inside, z

    def top(self, pts, chunk=20000):
        """(height, label) of the highest triangle under each point; (-inf, -1) where none."""
        pts = np.asarray(pts, float)
        H = np.full(len(pts), -np.inf)
        L = np.full(len(pts), -1)
        for s in range(0, len(pts), chunk):
            P = pts[s:s + chunk]
            idx = np.arange(len(P))
            cand_pt, cand_tri = [], []
            if len(self.cells):
                c = np.floor((P - self.o) / self.cell).astype(int)
                key = c[:, 1] * self.nx + c[:, 0]
                lo = np.searchsorted(self.cells, key, "left")
                hi = np.searchsorted(self.cells, key, "right")
                cnt = hi - lo
                cand_pt.append(np.repeat(idx, cnt))
                starts = np.repeat(lo, cnt)
                offs = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
                cand_tri.append(self.ids[starts + offs])
            for t in self.big:
                cand_pt.append(idx)
                cand_tri.append(np.full(len(idx), t))
            cp, ct = np.concatenate(cand_pt), np.concatenate(cand_tri)
            inside, z = self._test(P, cp, ct)
            cp, ct, z = cp[inside], ct[inside], z[inside]
            order = np.lexsort((z, cp))
            cp, ct, z = cp[order], ct[order], z[order]
            last = np.r_[cp[1:] != cp[:-1], True]
            H[s + cp[last]] = z[last]
            L[s + cp[last]] = self.lab[ct[last]]
        return H, L


def seg_dist(pts, S):
    """Distance from each point to the nearest of the 2D segments S (k, 4), brute force in chunks."""
    out = np.full(len(pts), np.inf)
    a, b = S[:, :2], S[:, 2:]
    d = b - a
    L2 = np.maximum((d ** 2).sum(1), 1e-12)
    for s in range(0, len(pts), 256):
        p = pts[s:s + 256]
        t = np.clip(((p[:, None, :] - a[None]) * d[None]).sum(2) / L2[None], 0, 1)
        q = a[None] + t[..., None] * d[None]
        out[s:s + 256] = np.sqrt(((p[:, None, :] - q) ** 2).sum(2)).min(1)
    return out


def sample_tris(T, n, rng):
    """n area-weighted random points on triangles T (k, 3, 3), with their triangle index."""
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    area = 0.5 * np.linalg.norm(np.cross(e1, e2), axis=1)
    if area.sum() <= 0 or n <= 0:
        return np.zeros((0, 3)), np.zeros(0, int)
    k = rng.choice(len(T), n, p=area / area.sum())
    r1, r2 = rng.random(n), rng.random(n)
    s = np.sqrt(r1)
    P = T[k, 0] * (1 - s)[:, None] + T[k, 1] * (s * (1 - r2))[:, None] + T[k, 2] * (s * r2)[:, None]
    return P, k


class SurfaceMap:
    """The generator's surface maps (tools/campus_paint.py): 0 lawn, 80 pavement, 160 car surface, 240 pad."""

    def __init__(self, src: Path):
        from PIL import Image
        meta = json.loads((ROOT / "worlds_src/indiana/meta.json").read_text())
        kx, ky = math.cos(math.radians(meta["lat0"])) * 111320, 110574
        tex = src / "models/pnw_ground/materials/textures"
        self.maps = []
        for key, name in (("route_img", "route_surface.png"), ("img", "aerial_surface.png")):
            # aerial_surface.png is painted from the 15 cm photo (tools/campus_paint.py aerial_ext)
            e = meta.get("campus_img_15cm", meta["img"])["ext"] if key == "img" else meta[key]["ext"]
            self.maps.append((np.asarray(Image.open(tex / name)), (e["xmin"] - meta["lon0"]) * kx, (e["xmax"] - meta["lon0"]) * kx,
                              (e["ymin"] - meta["lat0"]) * ky, (e["ymax"] - meta["lat0"]) * ky))

    def near(self, pts, value, reach=None):
        """Does the map have `value` within `reach` m of each point (the sharp map where it covers)? reach None:
        1.5 of the map's pixels (0.11 m on the 7.5 cm map, 0.5 m on the 25 x 33 cm one): the map cannot place an
        edge better than that, and the layer's outlines are vectorised from it."""
        pts = np.asarray(pts, float)
        out = np.zeros(len(pts), bool)
        done = np.zeros(len(pts), bool)
        for a, x0, x1, y0, y1 in self.maps:
            h, w = a.shape
            inside = ~done & (pts[:, 0] >= x0) & (pts[:, 0] < x1) & (pts[:, 1] > y0) & (pts[:, 1] <= y1)
            if not inside.any():
                continue
            mx, my = (x1 - x0) / w, (y1 - y0) / h
            r_ = 1.5 * max(mx, my) if reach is None else reach
            u = ((pts[inside, 0] - x0) / mx).astype(int)
            v = ((y1 - pts[inside, 1]) / my).astype(int)
            ru, rv = int(math.ceil(r_ / mx)), int(math.ceil(r_ / my))
            hit = np.zeros(inside.sum(), bool)
            for du in range(-ru, ru + 1):
                for dv in range(-rv, rv + 1):
                    if (du * mx) ** 2 + (dv * my) ** 2 > r_ ** 2 + 1e-9:
                        continue
                    uu, vv = np.clip(u + du, 0, w - 1), np.clip(v + dv, 0, h - 1)
                    hit |= a[vv, uu] == value
            out[inside] = hit
            done |= inside
        return out, done


def jsonutility_ok(obj, path="$"):
    """Objects and flat arrays only, field-name keys, one shape per array (what Unity's JsonUtility can read)."""
    errs = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if not k.replace("_", "").isalnum() or k[0].isdigit():
                errs.append(f"{path}.{k}: not a field name")
            errs += jsonutility_ok(v, f"{path}.{k}")
    elif isinstance(obj, list):
        if any(isinstance(v, list) for v in obj):
            errs.append(f"{path}: nested array")
        kinds = {type(v).__name__ if not isinstance(v, dict) else "obj:" + ",".join(sorted(v)) for v in obj}
        if len(kinds) > 1:
            errs.append(f"{path}: mixed element shapes {sorted(kinds)[:3]}")
        for i, v in enumerate(obj[:50]):
            errs += jsonutility_ok(v, f"{path}[{i}]")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", default=str(ROOT / "unity/com.pnw.campus-sim/Campus"))
    ap.add_argument("--from", dest="src", default=str(ROOT / "build/campus"))
    ap.add_argument("--samples", type=int, default=240000, help="random points over all surfaces (plus every vertex)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--json", default=None)
    ap.add_argument("--debug", default=None, help="write the failing points here (JSON)")
    a = ap.parse_args()
    dbg = {}
    d, src = Path(a.dir), Path(a.src)
    rng = np.random.default_rng(a.seed)
    checks, info = [], {}

    def check(name, ok, detail):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    glb_path, man_path = d / "campus_ground.glb", d / "campus_ground_manifest.json"
    G = Glb(glb_path)
    man = json.loads(man_path.read_text())
    truth = Glb(d / "campus.glb")
    tman = json.loads((d / "campus_manifest.json").read_text())
    g = G.g

    # ---- frame, anchor, names -------------------------------------------------------------------------
    roots = g.scenes[g.scene or 0].nodes
    root = g.nodes[roots[0]] if len(roots) == 1 else None
    moved = [n.name for n in g.nodes if n.translation or n.rotation or n.scale or n.matrix]
    check("one root CampusGround at identity", root is not None and root.name == "CampusGround" and not moved,
          f"roots {[g.nodes[i].name for i in roots]}; nodes with a transform: {moved or 'none'}")
    kids = [g.nodes[i] for i in (root.children or [])] if root else []
    anchors = [n for n in kids if n.name == "anchor_origin"]
    check("anchor_origin under the root at (0, 0, 0), empty", len(anchors) == 1 and anchors[0].mesh is None
          and not anchors[0].children, f"{len(anchors)} anchor(s)")
    mesh_nodes = [n for n in g.nodes if n.mesh is not None]
    names = [n.name for n in mesh_nodes]
    others = set()
    for f in ("campus.glb", "campus_buildings.glb", "campus_props.glb"):
        if (d / f).exists():
            others |= {n.name for n in Glb(d / f).g.nodes if n.name}
    clash = sorted(set(names) & others)
    check("mesh node names: ground_ prefix, unique, none shared with the other layers",
          all(n.startswith("ground_") for n in names) and len(set(names)) == len(names) and not clash,
          f"{len(names)} mesh nodes; shared with other layers: {clash or 'none'}")
    all_children = {c for n in g.nodes for c in (n.children or [])}
    check("every mesh node hangs under the root", all(g.nodes.index(n) in set(root.children or []) for n in mesh_nodes),
          f"{len(all_children)} child links")

    # ---- manifest ---------------------------------------------------------------------------------------
    missing = [k for k in CONTRACT_KEYS if k not in man]
    check("manifest has the contract's fields", not missing and man.get("layer") == "ground" and man.get("schema") == 1
          and man.get("units") == "metres" and man.get("simulation_only") is True, f"missing: {missing or 'none'}")
    check("hides Ground, Curbs, Trees; replaces no collider",
          man.get("hides_render_groups") == ["Ground", "Curbs", "Trees"] and man.get("replaces_collider_groups") == [],
          f"hides {man.get('hides_render_groups')}, replaces {man.get('replaces_collider_groups')}")
    groups = {n["group"] for n in tman["nodes"]}
    check("the hidden groups exist in the truth layer", {"Ground", "Curbs", "Trees"} <= groups, f"truth groups {sorted(groups)}")
    mnodes = {n["name"]: n for n in man["nodes"]}
    bad_nodes = [n["name"] for n in man["nodes"] if any(k not in n for k in NODE_KEYS) or n["collider"] != "none"
                 or n["surface"] not in SURFACES or n["render"] is not True]
    check("every manifest node: contract fields, collider none, a contract surface word", not bad_nodes,
          f"{len(man['nodes'])} nodes; bad: {bad_nodes or 'none'}")
    tri_mis, inst_mis = [], []
    for n in mesh_nodes:
        m = mnodes.get(n.name)
        ntri = sum(len(G.acc(p.indices)) // 3 for p in g.meshes[n.mesh].primitives)
        ext = (n.extensions or {}).get("EXT_mesh_gpu_instancing")
        ninst = g.accessors[ext["attributes"]["TRANSLATION"]].count if ext else 0
        if m is None or m.get("triangles") != ntri:
            tri_mis.append(n.name)
        if m is None or m.get("instances") != ninst:
            inst_mis.append(n.name)
    check("manifest and GLB agree (nodes, triangles, instances)",
          set(mnodes) == set(names) and not tri_mis and not inst_mis,
          f"manifest {len(mnodes)}, GLB {len(names)}; triangle mismatches {tri_mis or 'none'}; instance mismatches {inst_mis or 'none'}")
    ju = jsonutility_ok(man)
    check("manifest is JsonUtility-friendly", not ju, "; ".join(ju[:4]) or "objects and flat arrays, one shape per array")

    # ---- glTF hygiene -----------------------------------------------------------------------------------
    uses_inst = any((n.extensions or {}).get("EXT_mesh_gpu_instancing") for n in g.nodes)
    uses_q = any(ac.componentType in (5120, 5122) and ac.normalized for ac in g.accessors)
    need = (["EXT_mesh_gpu_instancing"] if uses_inst else []) + (["KHR_mesh_quantization"] if uses_q else [])
    check("EXT_mesh_gpu_instancing and KHR_mesh_quantization declared (used and required) where instances and byte normals are",
          all(e in (g.extensionsUsed or []) and e in (g.extensionsRequired or []) for e in need),
          f"used {g.extensionsUsed}, required {g.extensionsRequired}")
    ext_imgs = [im.name for im in g.images if im.uri]
    rep = all(s.wrapS == 10497 and s.wrapT == 10497 for s in [g.samplers[t.sampler] for t in g.textures])
    check("textures embedded, samplers repeat", not ext_imgs and rep and len(g.images) > 0,
          f"{len(g.images)} images, external {ext_imgs or 'none'}, all repeat: {rep}")
    pbr = all(m.pbrMetallicRoughness is not None and (m.pbrMetallicRoughness.metallicFactor or 0) == 0 for m in g.materials)
    check("PBR metallic-roughness materials (metallic 0)", pbr, f"{len(g.materials)} materials")
    worst_n, wrong_wind, total_tris = 0.0, 0, 0
    surf = {}                      # node name -> campus triangles (k, 3, 3), up-facing only
    uvbad, uvn = 0, 0
    tile_of = {m["name"]: m.get("tile_m") for m in man["materials"]}
    for n in mesh_nodes:
        inst = (n.extensions or {}).get("EXT_mesh_gpu_instancing")
        for P, N, UV, mi in G.tris(n.mesh):
            total_tris += len(P)
            worst_n = max(worst_n, float(np.abs(np.linalg.norm(N.reshape(-1, 3), axis=1) - 1).max()))
            geo = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            ok = np.linalg.norm(geo, axis=1) > 2e-6          # triangles over 1 mm2 (float32 cannot orient less)
            dbl = bool(g.materials[mi].doubleSided) or mnodes.get(n.name, {}).get("category") in ("crown", "grass_tuft")
            if not dbl:
                ww = int(((geo[ok] * N[ok].mean(1)).sum(1) < 0).sum())
                wrong_wind += ww
                if ww:
                    info.setdefault("wound_against_normals", {})[n.name] = info.get("wound_against_normals", {}).get(n.name, 0) + ww
                    if a.debug:
                        wb = ok.copy()
                        wb[ok] = (geo[ok] * N[ok].mean(1)).sum(1) < 0
                        dbg.setdefault("winding", []).extend([[n.name] + to_campus(t).round(4).tolist() for t in P[wb][:20]])
            if inst:
                continue
            tile = tile_of.get(g.materials[mi].name)
            if tile:
                for i, j in ((0, 1), (1, 2), (2, 0)):
                    dp = np.linalg.norm(P[:, j] - P[:, i], axis=1)
                    du = np.linalg.norm(UV[:, j] - UV[:, i], axis=1) * tile
                    m = dp > 0.05
                    uvn += int(m.sum())
                    uvbad += int((np.abs(du[m] / dp[m] - 1) > 0.01).sum())
            Tc = to_campus(P)
            up = (geo[:, 1] / np.maximum(np.linalg.norm(geo, axis=1), 1e-15)) > 0.5
            surf.setdefault(n.name, []).append(Tc[up])
    surf = {k: np.concatenate(v) for k, v in surf.items() if sum(len(x) for x in v)}
    # float normals within 0.001 of unit length; signed-byte normals (KHR_mesh_quantization) within their rounding
    # (each component within 0.5 / 127: |n| - 1 under 0.007)
    byte_n = any(g.accessors[p.attributes.NORMAL].componentType == 5120 for n in mesh_nodes for p in g.meshes[n.mesh].primitives)
    n_tol = 0.007 if byte_n else 1e-3
    check("normals unit length, triangles over 1 mm2 wound with their normals (single-sided; crowns' bent foliage normals and "
          "the tufts' up normals left out: the tufts have their own check)", worst_n < n_tol and wrong_wind == 0,
          f"worst |n|-1 = {worst_n:.1e} (< {n_tol:g}{', byte normals' if byte_n else ''}); {wrong_wind} of {total_tris} wound against their normals {info.get('wound_against_normals', '')}")
    check("texture at its true size: UV distance x tile = metres (edges over 5 cm, within 1 %)", uvn > 0 and uvbad <= 0.001 * uvn,
          f"{uvbad} of {uvn} edges off by more than 1 %")

    # ---- the truth layer's collision surface --------------------------------------------------------------
    tn = truth.node_by_name()
    coll_names = ["collision_raised_ground", "collision_turf", "collision_road_plane"]
    TT, TL = [], []
    # each building's own ground node is the raised ground inside its outline (tools/unity_export.py): label 0, as the shared one
    for k, name in [(0, n) for n in sorted(tn) if n.startswith("collision_ground_")] + list(enumerate(coll_names)):
        i, node = tn[name]
        assert not (node.translation or node.rotation or node.scale or node.matrix), name
        for P, N, UV, mi in truth.tris(node.mesh):
            TT.append(to_campus(P))
            TL.append(np.full(len(P), k))
    coll = TriIndex(np.concatenate(TT), np.concatenate(TL))
    cf = np.concatenate([to_campus(P) for P, *_ in truth.tris(tn["collision_curb_faces"][1].mesh)])
    lowest = cf[:, :, 2] < 1e-4
    segs = []
    for t, lo in zip(cf, lowest):
        q = t[lo][:, :2]
        if len(q) == 2 and np.linalg.norm(q[1] - q[0]) > 1e-6:
            segs.append(np.r_[q[0], q[1]])
    curb_segs = np.unique(np.round(np.array(segs), 4), axis=0)
    info["truth_curb_segments"] = int(len(curb_segs))

    # ---- heights ----------------------------------------------------------------------------------------
    lifted = {"ground_paint_white", "ground_paint_yellow", "ground_warning_domes"}
    total_area = sum(float(0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1).sum()) for T in surf.values())
    rows, worst, worst_where, at_curb_total, failed = [], 0.0, None, 0, 0
    sampled = {}
    for name, T in sorted(surf.items()):
        if name == "ground_far":
            continue                                 # outside the generated ground: the truth's road plane only
        area = float(0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1).sum())
        n_rand = int(np.clip(a.samples * area / total_area, 3000, 60000))
        Pr, _ = sample_tris(T, n_rand, rng)
        # every corner, moved 1 cm towards its triangle's middle (a corner on the curb line belongs to both
        # sides; moved in, it is tested on its own side)
        cen = T.mean(1, keepdims=True)
        dv = cen - T
        dl = np.linalg.norm(dv[..., :2], axis=2, keepdims=True)
        V = (T + dv * np.minimum(1.0, 0.01 / np.maximum(dl, 1e-9))).reshape(-1, 3)
        if len(V) > 80000:
            V = V[rng.choice(len(V), 80000, replace=False)]
        P = np.concatenate([Pr, V])
        H, L = coll.top(P[:, :2])
        diff = P[:, 2] - H
        bad = (diff < -1e-6) | (diff > TOL) if name in lifted else np.abs(diff) > TOL
        near_curb = np.zeros(len(P), bool)
        if bad.any():
            # at a step of the collision surface (a curb face, or the edge of a ramp or landing, which the
            # collision leaves open): the top within 2 cm round the point spans more than the tolerance
            q = P[bad, :2]
            ring = np.concatenate([q + CURB_BAND * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(0, 2 * math.pi, 12, endpoint=False)])
            Hr, _ = coll.top(ring)
            Hr = Hr.reshape(12, -1)
            near_curb[bad] = (Hr.max(0) - Hr.min(0) > TOL) | (seg_dist(q, curb_segs) < CURB_BAND)
        real = bad & ~near_curb
        rest = ~near_curb
        if a.debug and real.any():
            dbg.setdefault("height", []).extend([{"node": name, "e": float(p[0]), "n": float(p[1]), "u": float(p[2]), "coll": float(h), "lab": int(l)}
                                                 for p, h, l in zip(P[real], H[real], L[real])])
        w = float(np.abs(diff[rest]).max()) if rest.any() else 0.0
        if w > worst:
            worst = w
            k = int(np.argmax(np.where(rest, np.abs(diff), -1)))
            worst_where = {"node": name, "e": round(float(P[k, 0]), 3), "n": round(float(P[k, 1]), 3),
                           "visual_u": round(float(P[k, 2]), 4), "collision_u": round(float(H[k]), 4)}
        at_curb_total += int((bad & near_curb).sum())
        failed += int(real.sum())
        rows.append({"node": name, "points": int(len(P)), "vertices": int(len(V)), "worst_m": round(w, 5),
                     "mean_abs_m": round(float(np.abs(diff[rest]).mean()), 5) if rest.any() else 0.0,
                     "outside_tolerance": int(real.sum()), "within_2cm_of_curb_line": int((bad & near_curb).sum()),
                     "over": {lab: int(((L == k) & rest).sum()) for k, lab in enumerate(["raised", "turf", "road"])}})
        sampled[name] = (P, H, L, len(Pr))       # the first len(Pr) are the area-weighted points
    info["heights"] = rows
    print("   node                     points  worst m   mean m   off  at-curb  over raised/turf/road")
    for r in rows:
        print(f"   {r['node']:<24}{r['points']:>7}  {r['worst_m']:.4f}  {r['mean_abs_m']:.4f} {r['outside_tolerance']:>5} {r['within_2cm_of_curb_line']:>6}"
              f"   {r['over']['raised']}/{r['over']['turf']}/{r['over']['road']}")
    n_pts = sum(r["points"] for r in rows)
    check("every visual surface within 0.01 m of the truth's collision surface", failed == 0,
          f"{n_pts} points (every vertex and area-weighted random points) on {len(rows)} nodes: worst {worst:.4f} m at "
          f"{worst_where}; {failed} outside; {at_curb_total} more within {CURB_BAND * 100:.0f} cm of a step in the collision "
          f"(a curb face, or the open edge of a ramp or landing) not counted")
    info["worst_height_m"] = round(worst, 5)
    info["worst_height_at"] = worst_where
    info["at_curb_line_points"] = at_curb_total
    check("points at a step of the collision under 0.5 % of all", at_curb_total <= 0.005 * n_pts,
          f"{at_curb_total} of {n_pts} ({100 * at_curb_total / max(n_pts, 1):.3f} %)")

    # ---- what is walk and what is lawn ------------------------------------------------------------------
    sm = SurfaceMap(src)
    walk_nodes = ["ground_walks", "ground_plazas"]
    Pw = np.concatenate([sampled[n][0] for n in walk_nodes if n in sampled])       # every point: the turf test
    Lw = np.concatenate([sampled[n][2] for n in walk_nodes if n in sampled])
    Pwa = np.concatenate([sampled[n][0][:sampled[n][3]] for n in walk_nodes if n in sampled])   # area points: the maps
    lv = np.load(src / "levels.npz")                        # the generated ground (tools/campus_ground.py grid)
    GB = (float(lv["x0"]), float(lv["y1"]) - lv["z_mm"].shape[0] * float(lv["res"]),
          float(lv["x0"]) + lv["z_mm"].shape[1] * float(lv["res"]), float(lv["y1"]))

    def inner(q, m=10.0):                                  # the maps' outer 10 m are left out of the class tests
        return (q[:, 0] > GB[0] + m) & (q[:, 0] < GB[2] - m) & (q[:, 1] > GB[1] + m) & (q[:, 1] < GB[3] - m)
    on_turf = int((Lw == 1).sum())
    check("no walk visual over the truth's lawn collision (turf)", on_turf == 0,
          f"{on_turf} of {len(Pw)} walk and plaza points over collision_turf")
    pav, covered = sm.near(Pwa[:, :2], 80)
    covered &= inner(Pwa)
    off_pav = int((covered & ~pav).sum())
    if a.debug:
        dbg["walk_off_map"] = [[float(x), float(y)] for x, y in Pwa[covered & ~pav, :2][:5000]]
    check("walks and plazas on pavement (generator surface maps, within 1.5 of their pixels; outer 10 m left out)", off_pav <= 0.002 * covered.sum(),
          f"{off_pav} of {int(covered.sum())} points without pavement within 1.5 map pixels")
    Pl, Ll = sampled["ground_lawn"][0], sampled["ground_lawn"][2]
    Pla = Pl[:sampled["ground_lawn"][3]]
    on_road = int((Ll == 2).sum())
    lawnmap, covered = sm.near(Pla[:, :2], 0)
    covered &= inner(Pla)
    off_lawn = int((covered & ~lawnmap).sum())
    if a.debug:
        bad = covered & ~lawnmap
        dbg["lawn_off_map"] = [[float(x), float(y)] for x, y in Pla[bad, :2][:5000]]
        dbg["walk_over_turf"] = [[float(x), float(y)] for x, y in Pw[Lw == 1, :2][:3000]]
    check("lawn visual on lawn: over turf or raised ground, never road; the surface maps say lawn within 1.5 of their pixels",
          on_road == 0 and off_lawn <= 0.002 * covered.sum(),
          f"{len(Pl)} lawn points: {int((Ll == 1).sum())} over turf, {int((Ll == 0).sum())} over raised ground, {on_road} over road; "
          f"{off_lawn} of {int(covered.sum())} not lawn on the maps")
    info["lawn_over_turf_share"] = round(float((Ll == 1).mean()), 4)

    # the reverse: from the truth's side
    vis_names = [n for n in surf if n not in ("ground_far",)]
    VT = np.concatenate([surf[n] for n in vis_names])
    VL = np.concatenate([np.full(len(surf[n]), k) for k, n in enumerate(vis_names)])
    vis = TriIndex(VT, VL)
    i, node = tn["collision_turf"]
    turfT = np.concatenate([to_campus(P) for P, *_ in truth.tris(node.mesh)])
    Pt, _ = sample_tris(turfT, 40000, rng)
    _, lab = vis.top(Pt[:, :2])
    got = np.array([vis_names[k] if k >= 0 else "nothing" for k in lab])
    # the buildings: footprints less courtyards (inside a building), and less open ground floors too (enclosed)
    def poly(pts):
        return shapely.make_valid(Polygon([(p["e"], p["n"]) for p in pts]))
    inside, enclosed = {}, {}
    for b in tman["buildings"]:
        fp = poly(b["footprint"])
        for c in b.get("courtyards") or []:
            fp = shapely.difference(fp, poly(c["outline"]))
        fp = shapely.union_all([fp] + [poly(o["outline"]) for o in b.get("low_parts") or []])   # its low parts outside it
        inside[b["id"]] = fp
        enc = fp
        for o in b.get("open_ground_floor") or []:
            enc = shapely.difference(enc, poly(o["outline"]))
        enclosed[b["id"]] = enc
    IN_B = shapely.union_all(list(inside.values()))
    shapely.prepare(IN_B)
    slab_nodes = {n for n in surf if n.startswith("ground_slab_")}
    under_b = shapely.contains_xy(IN_B, Pt[:, 0], Pt[:, 1])
    ok_t = (got == "ground_lawn") | (under_b & np.isin(got, list(slab_nodes)))
    not_lawn = int((~ok_t).sum())
    kinds = {str(k): int(v) for k, v in zip(*np.unique(got[~ok_t], return_counts=True))}
    check("reverse: the truth's turf is covered by the lawn visual (inside a building outline: by its slab)", not_lawn == 0,
          f"40000 turf points: {not_lawn} under something else {kinds or ''}; "
          f"{int((under_b & np.isin(got, list(slab_nodes))).sum())} under a building's slab")
    i, node = tn["collision_raised_ground"]
    rT = np.concatenate([to_campus(P) for P, *_ in truth.tris(node.mesh)])
    rT = rT[np.abs(rT[:, :, 2] - 0.15).max(1) < 1e-4]
    Pr, _ = sample_tris(rT, 60000, rng)
    pav_strict, cov = sm.near(Pr[:, :2], 80, reach=0.0)
    lawn_near, _ = sm.near(Pr[:, :2], 0)
    # pavement with no lawn within 1.5 map pixels, away from the maps' edges and from steps of the collision
    Hs, _ = coll.top(np.concatenate([Pr[:, :2] + CURB_BAND * np.array([math.cos(t), math.sin(t)]) for t in np.linspace(0, 2 * math.pi, 8, endpoint=False)]))
    Hs = Hs.reshape(8, -1)
    sure = cov & pav_strict & ~lawn_near & inner(Pr) & (Hs.max(0) - Hs.min(0) <= TOL)
    _, lab = vis.top(Pr[sure, :2])
    got = np.array([vis_names[k] if k >= 0 else "nothing" for k in lab])
    hard = {"ground_walks", "ground_plazas", "ground_curbs", "ground_ramps", "ground_warning_domes"}
    # pavement inside a building outline is the building's slab
    under_b = shapely.contains_xy(IN_B, Pr[sure, 0], Pr[sure, 1])
    hard_ok = np.isin(got, list(hard)) | (under_b & np.isin(got, list(slab_nodes)))
    wrong = int((~hard_ok).sum())
    if a.debug:
        dbg["reverse_pavement"] = [[float(x), float(y), str(k)] for (x, y), k in zip(Pr[sure, :2][~hard_ok], got[~hard_ok])]
    kinds = {str(k): int(v) for k, v in zip(*np.unique(got[~hard_ok], return_counts=True))}
    check("reverse: raised pavement (no lawn within 1.5 map pixels) is covered by walk, plaza, curb or ramp, inside a "
          "building outline by its slab (0.1 % allowed: "
          "pavement specks under 2 map pixels are dropped when the maps are vectorised)", wrong <= 0.001 * max(int(sure.sum()), 1),
          f"{int(sure.sum())} points: {wrong} under something else {kinds or ''}")

    # ---- under buildings: a concrete slab, never lawn ---------------------------------------------------
    # points 2 cm or more inside an outline (a corner on the outline belongs to the ground outside it)
    IN_B2 = IN_B.buffer(-0.02)
    shapely.prepare(IN_B2)
    lawn_in, lawn_pts = {}, 0
    for name in [n for n in sampled if mnodes.get(n, {}).get("surface") == "lawn"]:
        P = sampled[name][0]
        k = int(shapely.contains_xy(IN_B2, P[:, 0], P[:, 1]).sum())
        lawn_pts += len(P)
        if k:
            lawn_in[name] = k
    tuft_in = 0
    for n in mesh_nodes:
        ext = (n.extensions or {}).get("EXT_mesh_gpu_instancing")
        if ext and mnodes.get(n.name, {}).get("category") == "grass_tuft":
            T = G.acc(ext["attributes"]["TRANSLATION"]).astype(float)
            tuft_in += int(shapely.contains_xy(IN_B2, -T[:, 0], T[:, 2]).sum())
    if a.debug:
        dbg["lawn_in_building"] = [[float(x), float(y), name] for name in lawn_in for x, y in
                                   sampled[name][0][shapely.contains_xy(IN_B2, sampled[name][0][:, 0], sampled[name][0][:, 1]), :2][:2000]]
    check("no lawn inside a building outline (footprint less courtyards): no lawn point and no grass tuft",
          not lawn_in and tuft_in == 0,
          f"{lawn_pts} lawn points, {sum(lawn_in.values())} inside an outline {lawn_in or ''}; {tuft_in} tufts inside")
    want = {f"ground_slab_{bid}" for bid, g in enclosed.items() if g.area > 1.0}
    meta_bad = [n["name"] for n in man["nodes"] if n["name"].startswith("ground_slab_bldg")
                and (n.get("category") != "building_slab" or n.get("building_id") != n["name"][len("ground_slab_"):]
                     or n.get("building_id") not in enclosed)]
    out_of, rows_b = {}, []
    for name in sorted(slab_nodes):
        bid = mnodes.get(name, {}).get("building_id", "")
        own = enclosed.get(bid, IN_B).buffer(0.02)
        V = surf[name].reshape(-1, 3)
        k = int((~shapely.contains_xy(own, V[:, 0], V[:, 1])).sum())
        if k:
            out_of[name] = k
    cover_bad = {}
    for bid, enc in sorted(enclosed.items()):
        core = enc.buffer(-0.01)
        if core.area < 1.0:
            continue
        e0, n0, e1, n1 = core.bounds
        q = np.c_[rng.uniform(e0, e1, 20000), rng.uniform(n0, n1, 20000)]
        q = q[shapely.contains_xy(core, q[:, 0], q[:, 1])][:4000]
        _, lab = vis.top(q)
        name = f"ground_slab_{bid}"
        top = np.array([vis_names[k] if k >= 0 else "nothing" for k in lab])
        share = float((top == name).mean()) if len(top) else 0.0
        # where an outline reaches over a curb or a car surface (the truth's levels, not raised ground) that stays
        ok = (top == name) | np.isin(top, list(KEEP_UNDER_BUILDINGS))
        rows_b.append({"building_id": bid, "points": int(len(q)), "slab_share": round(share, 4),
                       "slab_or_kept_share": round(float(ok.mean()) if len(top) else 0.0, 4)})
        if share < 0.95 or (len(top) and ok.mean() < 0.999):
            cover_bad[bid] = {str(k): int(v) for k, v in zip(*np.unique(top[top != name], return_counts=True))}
    info["building_slabs"] = rows_b
    check("one slab node a building (ground_slab_<id>, category building_slab, its building_id), inside its own outline "
          "(less courtyards and open ground floors, within 2 cm), the top visual on 95 % of points 1 cm or more inside it "
          "and with the curbs, ramps and car surfaces the outline reaches over on 99.9 %",
          want <= slab_nodes and not meta_bad and not out_of and not cover_bad,
          f"{len(want)} buildings, slab nodes {len(slab_nodes)}; missing {sorted(want - slab_nodes) or 'none'}; "
          f"bad entries {meta_bad or 'none'}; vertices outside {out_of or 'none'}; under-covered {cover_bad or 'none'}; "
          f"lowest share {min((r['slab_share'] for r in rows_b), default=0):.4f}")

    # ---- grass tufts ------------------------------------------------------------------------------------
    for n in [n for n in mesh_nodes if mnodes.get(n.name, {}).get("category") == "grass_tuft"]:
        ext = (n.extensions or {}).get("EXT_mesh_gpu_instancing")
        prims = G.tris(n.mesh)
        mats = [g.materials[mi] for *_, mi in prims]
        P = np.concatenate([p for p, *_ in prims])
        N = np.concatenate([q for _, q, *_ in prims])
        single = all(not m.doubleSided and m.alphaMode == "MASK" and 0 < (m.alphaCutoff if m.alphaCutoff is not None else 0.5) <= 0.5
                     for m in mats)
        min_up = float(N[..., 1].min())
        # both windings: the same three corners once each way (corners put in one order, then the sign of the
        # triangle's own normal against that order's)
        corners = np.round(P, 5)
        canon = np.array([sorted(map(tuple, t)) for t in corners])
        geo = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
        sgn = np.sign((geo * np.cross(canon[:, 1] - canon[:, 0], canon[:, 2] - canon[:, 0])).sum(1)).astype(int)
        seen = {}
        for c, s_ in zip(canon, sgn):
            seen.setdefault(c.tobytes(), set()).add(int(s_))
        one_way = sum(1 for v in seen.values() if v != {-1, 1})
        check("grass tufts lit as the lawn: single-sided alpha-cut material (cut-off at most 0.5), normals within 10 "
              "degrees of up, every card in both windings",
              single and min_up >= math.cos(math.radians(10)) and one_way == 0,
              f"{len(P)} triangles; materials {[(m.name, m.alphaMode, m.alphaCutoff, 'double' if m.doubleSided else 'single') for m in mats]}; "
              f"lowest normal y {min_up:.3f}; {one_way} of {len(seen)} cards written one way only")
        if not ext:
            continue
        T = G.acc(ext["attributes"]["TRANSLATION"]).astype(float)
        Q = G.acc(ext["attributes"]["ROTATION"]).astype(float)
        S = G.acc(ext["attributes"]["SCALE"]).astype(float)
        V = P.reshape(-1, 3)
        base = np.unique(np.round(V[np.abs(V[:, 1]) < 1e-6], 6), axis=0)
        u, w = Q[:, None, :3], Q[:, None, 3:4]
        B = base[None] * S[:, None]
        B = B + 2 * np.cross(u, np.cross(u, B) + w * B) + T[:, None]
        Bc = to_campus(B).reshape(-1, 3)
        z, lab = vis.top(Bc[:, :2])
        lawn_k = vis_names.index("ground_lawn")
        off = int((lab != lawn_k).sum())
        dz = np.abs(z - Bc[:, 2])
        dz[lab != lawn_k] = 0
        what = {str(vis_names[k] if k >= 0 else "nothing"): int(c) for k, c in zip(*np.unique(lab[lab != lawn_k], return_counts=True))}
        check("grass tufts stand on the lawn: every blade base of every instance over the lawn visual, within 5 mm of its height",
              off == 0 and float(dz.max(initial=0)) <= 0.005,
              f"{len(T)} instances x {len(base)} bases: {off} not over the lawn {what or ''}; worst height {float(dz.max(initial=0)):.4f} m")
        info["tufts"] = info.get("tufts", 0) + int(len(T))
        info["tuft_bases_off_lawn"] = info.get("tuft_bases_off_lawn", 0) + off

    # ---- trees ------------------------------------------------------------------------------------------
    def instances(name_prefix):
        out = []
        for n in g.nodes:
            ext = (n.extensions or {}).get("EXT_mesh_gpu_instancing")
            if ext and n.name.startswith(name_prefix):
                T = G.acc(ext["attributes"]["TRANSLATION"]).astype(float)
                S = G.acc(ext["attributes"]["SCALE"]).astype(float)
                out.append((T, S))
        return (np.concatenate([t for t, _ in out]), np.concatenate([s for _, s in out])) if out else (np.zeros((0, 3)), np.zeros((0, 3)))
    trT, trS = instances("ground_tree_trunks")
    crT, crS = instances("ground_tree_crowns")
    i, node = tn["tree_trunks"]
    # the truth's trunks: 8 quads a tree; the lowest corners of each lie on a ring round its trunk
    tri = np.concatenate([to_campus(P) for P, *_ in truth.tris(node.mesh)])
    lowz = tri[:, :, 2].min(1, keepdims=True)
    ring = tri[np.isclose(tri[:, :, 2], lowz)].reshape(-1, 3)
    from collections import defaultdict
    from math import floor
    pts = np.unique(np.round(ring, 4), axis=0)
    # cluster ring corners: corners of one trunk are within 0.8 m of each other, trunks are further apart
    lab = -np.ones(len(pts), int)
    nlab = 0
    cellmap = defaultdict(list)
    for k, p in enumerate(pts):
        cellmap[(floor(p[0]), floor(p[1]))].append(k)
    for k in range(len(pts)):
        if lab[k] >= 0:
            continue
        stack, lab[k] = [k], nlab
        while stack:
            q = stack.pop()
            cx, cy = floor(pts[q, 0]), floor(pts[q, 1])
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    for m in cellmap[(cx + dx, cy + dy)]:
                        if lab[m] < 0 and np.hypot(*(pts[m, :2] - pts[q, :2])) < 0.9:
                            lab[m] = nlab
                            stack.append(m)
        nlab += 1
    centres = np.array([pts[lab == k, :2].mean(0) for k in range(nlab)])
    radii = np.array([np.linalg.norm(pts[lab == k, :2] - centres[k], axis=1).mean() for k in range(nlab)])
    inst_e = np.c_[-trT[:, 0], trT[:, 2]]
    dmin, rerr = [], []
    for c, r in zip(centres, radii):
        dd = np.hypot(*(inst_e - c).T)
        j = int(np.argmin(dd))
        dmin.append(dd[j])
        rerr.append(abs(trS[j, 0] - r))
    dmin, rerr = np.array(dmin), np.array(rerr)
    check("a trunk instance at every truth trunk (within 5 cm, radius within 1 cm)",
          len(trT) == nlab and (dmin < 0.05).all() and (rerr < 0.01).all(),
          f"truth trunks {nlab}, instances {len(trT)}; worst offset {dmin.max():.4f} m, worst radius {rerr.max():.4f} m")
    crown_e = np.c_[-crT[:, 0], crT[:, 2]]
    cd = np.array([np.hypot(*(crown_e - c).T).min() for c in centres])
    check("a crown instance over every truth trunk (within 5 cm)", len(crT) == nlab and (cd < 0.05).all(),
          f"crowns {len(crT)}; worst offset {cd.max():.4f} m")
    # a trunk stands on lawn (within 0.3 m: its own radius), unless a source puts it on paving: a tree well, a planter
    # (pnw_hammond_extra.yaml ground.trees_on_pavement; ground.tree_edits drops or moves the lidar's others)
    import yaml
    listed = np.array([t["at"] for t in yaml.safe_load((ROOT / "worlds_src/pnw_hammond_extra.yaml").read_text())["ground"]
                       .get("trees_on_pavement") or [] if t.get("why")] or np.zeros((0, 2)), float).reshape(-1, 2)
    on_lawn, mapped = sm.near(centres, 0, reach=0.3)
    paved = [c for c, ok, m in zip(centres, on_lawn, mapped) if m and not ok
             and not (len(listed) and np.hypot(*(listed - c).T).min() < 0.5)]
    check("no tree on paving (surface maps) unless ground.trees_on_pavement lists it with its source",
          not paved, f"{len(paved)} trunks on paving, listed {len(listed)}"
          + ("; first " + ", ".join(f"({p[0]:.1f}, {p[1]:.1f})" for p in paved[:6]) if paved else ""))
    i, node = tn["collision_tree_trunks"]
    ct = np.concatenate([to_campus(P) for P, *_ in truth.tris(node.mesh)]).reshape(-1, 3)
    solid = np.unique(np.round(ct[:, :2], 3), axis=0)
    sd = np.array([np.hypot(*(inst_e - p).T).min() for p in solid])
    check("every solid (collision) trunk corner within its trunk's radius + 2 cm of a visual trunk",
          (sd <= radii.max() + 0.02).all(), f"{len(solid)} collision trunk corners, farthest {sd.max():.3f} m from a trunk centre")
    info["trees"] = int(nlab)

    # ---- budget -----------------------------------------------------------------------------------------
    size = glb_path.stat().st_size
    check("budget: campus_ground.glb at most 15 MB", size <= BUDGET, f"{size:,} bytes ({size / 1e6:.2f} MB)")
    info["bytes"] = size
    info["triangles_stored"] = int(total_tris)

    if a.debug:
        Path(a.debug).write_text(json.dumps(dbg))
    ok = all(c["pass"] for c in checks)
    print(f"\n{sum(c['pass'] for c in checks)} of {len(checks)} checks pass. Simulation only.")
    if a.json:
        Path(a.json).write_text(json.dumps({"simulation_only": True, "pass": ok, "checks": checks, "summary": info}, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
