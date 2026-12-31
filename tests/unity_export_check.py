#!/usr/bin/env python3
"""Check the Unity export (tools/unity_export.py) without a simulator and without Unity.

    python tests/unity_export_check.py                         # runs the generator for the reference (about 80 s)
    python tests/unity_export_check.py --from build/campus     # reuse a generator run
    python tests/unity_export_check.py --dir /tmp/out --json /tmp/verify.json

campus.glb is read back with pygltflib, a reader that shares no code with the exporter's writer (and, when it
is installed, opened once more with trimesh). What the file says is then compared with what the GENERATOR
says (its SDF world, truth.json, route.json, levels.npz), not with what the exporter's manifest claims.
Exits 1 and prints every failed check unless:
  * the four anchors are exactly 100 m, 100 m and 10 m from the origin, and east, north, up are X = -east,
    Y = up, Z = north, a right-handed set;
  * no node is scaled or turned (1 unit = 1 metre); normals are unit length and agree with the winding;
  * each building's bounding box matches its source outline within 1 cm and its roof area within 0.1 %; its
    height is the generator's; its roof is 0.30 m thick; its walls are 0.30 m thick and stand on the outline;
  * a grid of points inside each building (more than 0.5 m from the walls, between the floor top and the roof
    underside) lies inside no solid (winding numbers about every nearby solid node, taken whole), and from each
    of them the first thing met in six directions is the building's own shell, or the ray leaves through one of
    the building's listed door openings;
  * every door in the manifest is a real opening of its stated size, and nothing else is open;
  * no door is cut from a Street View note (team rule: Street View gives no positions), and every door or
    entrance in worlds_src/street_view/*.yaml is listed under its building's entrances_noted, without coordinates;
  * nothing of the looks (front panels, building details, structures, furniture) lies in a wall, roof or floor
    of a shell or in a shell's empty inside;
  * curb faces are 0.15 m high and stand where the generator's level grid crosses one half; the raised ground
    is 0.15 m up where the grid says raised, and on cells the grid calls car surface it is absent except where
    the generator's own collision mesh has a ramp foot there (a known gap in levels.npz, listed); the collision
    and picture meshes equal the generator's own meshes on every sampled cell;
  * the route in the manifest is the generator's, 325.5 m within 0.1 m;
  * every manifest node is a mesh node of the GLB and the reverse;
  * the manifest and cart.json hold only objects and flat arrays (Unity's JsonUtility), and cart.json repeats
    params/cart.yaml;
  * no file of the private interiors layer is in git (D-026, D-027): no tracked or addable file is named
    campus_interiors*, and none mentions a floor plan sheet number (60NN-NN). `--private-only` runs just this.
Needs: numpy, pyyaml, pillow, pygltflib (pip install pygltflib). Simulation only.
"""
from __future__ import annotations

import argparse
import io
import json
import math
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = ROOT / "unity/com.pnw.campus-sim/Campus"
GROUPS = ["Anchors", "Ground", "Curbs", "Trees", "Buildings", "Structures", "Furniture", "Collision"]
CATEGORIES = {"ground", "route", "curb", "turf", "trunk", "crown", "building_wall", "building_roof", "building_floor",
              "building_detail", "structure", "furniture", "collision"}
SURFACES = {"walk", "lawn", "road", "curb", "building", "structure", "furniture", "tree", "none"}
WALL_T, ROOF_T, CURB = 0.30, 0.30, 0.15          # what the task asks for; the curb is also read from truth.json
ROUTE_M = 325.5                                   # tools/gen_campus.py, SULB to Calumet Hall (route.json says the same)
MAX_MB = 40.0


PRIVATE_NAME = re.compile(r"campus_interiors", re.I)
SHEET_NUMBER = re.compile(rb"(?<![0-9])60[0-9]{2}-[0-9]{2}(?![0-9])")       # Purdue facilities sheet numbers, 60NN-NN


def private_interiors_problems(root: Path = ROOT) -> list:
    """Files git tracks or would add (not ignored) that are, or carry, the private interiors layer (D-026, D-027)."""
    r = subprocess.run(["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True)
    if r.returncode != 0:
        return [f"git ls-files failed: {r.stderr.decode(errors='replace').strip()}"]
    problems = []
    for name in sorted({n for n in r.stdout.decode(errors="replace").split("\0") if n}):
        if PRIVATE_NAME.search(Path(name).name):
            problems.append(f"{name}: an interiors layer file (private repository only)")
            continue
        if SHEET_NUMBER.search(name.encode()):
            problems.append(f"{name}: a floor plan sheet number in its path")
            continue
        path = root / name
        try:
            if not path.is_file() or path.stat().st_size > 20_000_000:
                continue
            data = path.read_bytes()
        except OSError:
            continue
        if b"\0" in data[:8192]:
            continue                                     # binary: GLBs, pictures
        m = SHEET_NUMBER.search(data)
        if m:
            line = data[:m.start()].count(b"\n") + 1
            problems.append(f"{name}:{line}: mentions a floor plan sheet number")
    return problems


def gen_args(work: Path) -> list:
    return [sys.executable, str(ROOT / "tools/gen_campus.py"), "--world", str(work / "campus.sdf"),
            "--graph", str(work / "g.geojson"), "--no-map", "--no-cart", "--truth-json", str(work / "truth.json"),
            "--ground-model-out", str(work / "models"), "--levels-out", str(work / "levels.npz"),
            "--route-json", str(work / "route.json")]


# ---- reading the GLB (pygltflib) ---------------------------------------------------------------------------

_DTYPE = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


class Glb:
    """campus.glb as numpy arrays, in the CAMPUS frame (e, n, u) = (-X, Z, Y) of the file's own coordinates."""

    def __init__(self, path: Path):
        import pygltflib
        self.path = Path(path)
        self.g = g = pygltflib.GLTF2().load(str(path))
        self.blob = g.binary_blob()
        self.nodes = {}            # name -> {"group", "pos_gltf", "P" (v, 3) campus, "N", "UV", "tri" (t, 3), "prims", "mesh": bool}
        self.names = []            # every node name, in file order (to find duplicates)
        self.transformed = []      # nodes with a rotation, a scale or a matrix
        self.root = None
        self.group_order = []
        self.index_types = []      # (node, vertices, componentType)
        scene = g.scenes[g.scene or 0]
        for r in scene.nodes:
            self._walk(r, np.eye(4), None, 0)

    def accessor(self, i) -> np.ndarray:
        a = self.g.accessors[i]
        bv = self.g.bufferViews[a.bufferView]
        dt, nc = np.dtype(_DTYPE[a.componentType]), _NCOMP[a.type]
        off = (bv.byteOffset or 0) + (a.byteOffset or 0)
        if bv.byteStride and bv.byteStride != dt.itemsize * nc:
            raw = np.frombuffer(self.blob, np.uint8, count=bv.byteStride * a.count, offset=off).reshape(a.count, bv.byteStride)
            arr = np.ascontiguousarray(raw[:, :dt.itemsize * nc]).view(dt)
        else:
            arr = np.frombuffer(self.blob, dt, count=a.count * nc, offset=off)
        return arr.reshape(a.count, nc) if nc > 1 else arr

    def _walk(self, i, M, group, depth):
        n = self.g.nodes[i]
        L = np.eye(4)
        if n.matrix:
            L = np.array(n.matrix, dtype=float).reshape(4, 4).T
            self.transformed.append(n.name)
        if n.translation:
            L[:3, 3] = n.translation
        if n.rotation and not np.allclose(n.rotation, [0, 0, 0, 1]):
            self.transformed.append(n.name)
        if n.scale and not np.allclose(n.scale, [1, 1, 1]):
            self.transformed.append(n.name)
        W = M @ L
        self.names.append(n.name)
        if depth == 0:
            self.root = n.name
        elif depth == 1:
            group = n.name
            self.group_order.append(n.name)
        rec = {"group": group, "pos_gltf": W[:3, 3].copy(), "mesh": n.mesh is not None, "depth": depth,
               "extras": n.extras or {}}
        if n.mesh is not None:
            Ps, Ns, UVs, Ts, prims, base = [], [], [], [], [], 0
            for p in self.g.meshes[n.mesh].primitives:
                P = self.accessor(p.attributes.POSITION).astype(np.float64)
                Pw = P @ W[:3, :3].T + W[:3, 3]
                Nn = self.accessor(p.attributes.NORMAL).astype(np.float64) @ W[:3, :3].T if p.attributes.NORMAL is not None else np.zeros_like(Pw)
                UV = self.accessor(p.attributes.TEXCOORD_0).astype(np.float64) if p.attributes.TEXCOORD_0 is not None else np.zeros((len(P), 2))
                idx = self.accessor(p.indices).astype(np.int64).reshape(-1, 3)
                self.index_types.append((n.name, len(P), self.g.accessors[p.indices].componentType, int(idx.max())))
                prims.append({"material": p.material, "tri0": sum(len(t) for t in Ts), "ntri": len(idx), "mode": p.mode})
                Ps.append(Pw)
                Ns.append(Nn)
                UVs.append(UV)
                Ts.append(idx + base)
                base += len(P)
            Pg, Ng = np.concatenate(Ps), np.concatenate(Ns)
            rec.update(P=np.stack([-Pg[:, 0], Pg[:, 2], Pg[:, 1]], axis=1), N=np.stack([-Ng[:, 0], Ng[:, 2], Ng[:, 1]], axis=1),
                       Pg=Pg, Ng=Ng, UV=np.concatenate(UVs), tri=np.concatenate(Ts), prims=prims)
        if n.name in self.nodes:
            rec["duplicate"] = True
        self.nodes[n.name] = rec
        for c in n.children or []:
            self._walk(c, W, group, depth + 1)

    def tris(self, name) -> np.ndarray:
        """(t, 3, 3) triangle corners of a node, campus frame."""
        r = self.nodes[name]
        return r["P"][r["tri"]]

    def mesh_nodes(self) -> list:
        return [k for k, v in self.nodes.items() if v["mesh"]]

    def image_bytes(self, i) -> bytes:
        im = self.g.images[i]
        bv = self.g.bufferViews[im.bufferView]
        return bytes(self.blob[(bv.byteOffset or 0):(bv.byteOffset or 0) + bv.byteLength])


# ---- geometry ----------------------------------------------------------------------------------------------

def ring(pts):
    p = [(float(x), float(y)) for x, y in pts]
    return p[:-1] if len(p) > 1 and p[0] == p[-1] else p


def area(poly) -> float:
    return abs(0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1])))


def signed_area(poly) -> float:
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(poly, poly[1:] + poly[:1]))


def inside(x, y, poly) -> bool:
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def edge_dist(x, y, poly) -> float:
    best = 1e18
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        L2 = (x1 - x0) ** 2 + (y1 - y0) ** 2 or 1e-18
        t = max(0.0, min(1.0, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / L2))
        best = min(best, math.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)))
    return best


def ray_hits(orig, direc, T, chunk=400):
    """Moeller-Trumbore, rays x triangles. orig, direc (r, 3); T (t, 3, 3). Returns t (r, t): distance along each
    ray to each triangle, inf where it misses. Both faces count."""
    out = np.full((len(orig), len(T)), np.inf)
    if not len(T) or not len(orig):
        return out
    v0, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    for a in range(0, len(orig), chunk):
        o, d = orig[a:a + chunk, None, :], direc[a:a + chunk, None, :]
        h = np.cross(d, e2[None])
        det = np.einsum("tk,rtk->rt", e1, h)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        s = o - v0[None]
        u = np.einsum("rtk,rtk->rt", s, h) * inv
        q = np.cross(s, e1[None])
        v = np.einsum("rtk,rtk->rt", np.broadcast_to(d, q.shape), q) * inv
        t = np.einsum("tk,rtk->rt", e2, q) * inv
        hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-9)
        out[a:a + chunk] = np.where(hit, t, np.inf)
    return out


def winding(points, T, chunk=400) -> np.ndarray:
    """Generalised winding number of each point about the triangles (closed, outward surfaces give 1 inside, 0 outside)."""
    w = np.zeros(len(points))
    if not len(T):
        return w
    for a in range(0, len(points), chunk):
        p = points[a:a + chunk, None, None, :]
        V = T[None] - p                                             # (r, t, 3, 3)
        A, B, C = V[:, :, 0], V[:, :, 1], V[:, :, 2]
        la, lb, lc = np.linalg.norm(A, axis=2), np.linalg.norm(B, axis=2), np.linalg.norm(C, axis=2)
        num = np.einsum("rtk,rtk->rt", A, np.cross(B, C))
        den = la * lb * lc + np.einsum("rtk,rtk->rt", A, B) * lc + np.einsum("rtk,rtk->rt", A, C) * lb + np.einsum("rtk,rtk->rt", B, C) * la
        w[a:a + chunk] = (2.0 * np.arctan2(num, den)).sum(axis=1) / (4.0 * math.pi)
    return w


def tri_normals(T):
    g = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    return g, np.linalg.norm(g, axis=1)


def read_obj_triangles(path: Path) -> np.ndarray:
    """(t, 3, 3) corners of a Wavefront OBJ: "v" lines and "f" lines (v, v/vt, v//vn, v/vt/vn; polygons as fans).
    Written here, not imported from the exporter, so that the generator's own mesh is read independently."""
    V, F = [], []
    with open(path) as fh:
        for line in fh:
            if line.startswith("v "):
                V.append([float(q) for q in line.split()[1:4]])
            elif line.startswith("f "):
                idx = [int(c.split("/")[0]) for c in line.split()[1:]]
                F += [(idx[0], idx[k], idx[k + 1]) for k in range(1, len(idx) - 1)]
    V, F = np.array(V), np.array(F, dtype=np.int64)
    if (F < 1).any():
        raise ValueError(f"{path}: relative or zero OBJ indices are not handled")
    return V[F - 1]


class TopIndex:
    """The highest surface of a triangle set straight above or below a point (u), with a 2 m bucket grid so that
    thousands of points can be looked up in a mesh of a hundred thousand triangles. Triangles wider than 40 m
    (the road-level sheet under everything) are tried for every point."""

    def __init__(self, T, cell=2.0):
        self.T, self.cell = T, cell
        lo, hi = T[:, :, :2].min(axis=1), T[:, :, :2].max(axis=1)
        self.lo, self.hi = lo, hi
        i0, j0 = np.floor(lo / cell).astype(int).T
        i1, j1 = np.floor(hi / cell).astype(int).T
        big = (i1 - i0 > 20) | (j1 - j0 > 20)
        self.big = np.where(big)[0]
        self.buckets = {}
        for t in np.where(~big)[0]:
            for i in range(i0[t], i1[t] + 1):
                for j in range(j0[t], j1[t] + 1):
                    self.buckets.setdefault((i, j), []).append(t)

    def top(self, xy) -> np.ndarray:
        out = np.full(len(xy), np.nan)
        for k, (px, py) in enumerate(np.asarray(xy, dtype=float)):
            cand = np.concatenate([np.array(self.buckets.get((int(np.floor(px / self.cell)), int(np.floor(py / self.cell))), []), dtype=np.int64), self.big])
            if not len(cand):
                continue
            m = cand[(self.lo[cand, 0] <= px) & (self.hi[cand, 0] >= px) & (self.lo[cand, 1] <= py) & (self.hi[cand, 1] >= py)]
            if len(m):
                t = ray_hits(np.array([[px, py, 50.0]]), np.array([[0.0, 0.0, -1.0]]), self.T[m])
                if np.isfinite(t).any():
                    out[k] = 50.0 - float(t.min())
        return out


def generator_ground_meshes(work: Path) -> dict:
    """The generator's own ground meshes, read from its SDF: the raised ground (model ground_levels, collision
    "raised": its upward faces no higher than one curb, i.e. without tree-trunk tops) and the ground picture
    (model pnw_ground, visual "aerial", with its pose). Both in the campus frame."""
    w = ET.parse(work / "campus.sdf").getroot().find("world")
    inc = [i for i in w.findall("include") if (i.findtext("uri") or "").strip() == "model://pnw_ground"]
    if len(inc) != 1:
        raise SystemExit("campus.sdf: expected one <include> of model://pnw_ground")
    off = np.zeros(3)
    if inc[0].find("pose") is not None:
        q = [float(v) for v in inc[0].findtext("pose").split()]
        if any(abs(v) > 1e-12 for v in q[3:]):
            raise NotImplementedError("the ground model is turned")
        off = np.array(q[:3])

    def mesh_of(el, base):
        uri = el.findtext("geometry/mesh/uri").strip()
        if el.find("geometry/mesh/scale") is not None:
            raise NotImplementedError("a scaled ground mesh")
        path = (work / "models" / uri[len("model://"):]) if uri.startswith("model://") else base / uri
        q = [float(v) for v in (el.findtext("pose") or "0 0 0 0 0 0").split()]
        if any(abs(v) > 1e-12 for v in q[3:]):
            raise NotImplementedError(f"{uri}: a turned mesh")
        return read_obj_triangles(path) + np.array(q[:3])
    lvl = [m for m in w.findall("model") if m.get("name") == "ground_levels"]
    raised_el = [c for c in lvl[0].iter("collision") if c.get("name") == "raised"]
    gm = ET.parse(work / "models/pnw_ground/model.sdf").getroot().find("model")
    aerial_el = [v for v in gm.iter("visual") if v.get("name") == "aerial"]
    if len(raised_el) != 1 or len(aerial_el) != 1:
        raise SystemExit("campus.sdf / pnw_ground: expected one collision 'raised' and one visual 'aerial'")
    R = mesh_of(raised_el[0], work)
    return {"raised": R, "aerial": mesh_of(aerial_el[0], work / "models/pnw_ground") + off}


# ---- JSON for Unity's JsonUtility ---------------------------------------------------------------------------

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def jsonutility_problems(doc, where="$") -> list:
    """Objects and flat arrays only: no array inside an array, no null, keys that can be C# field names, and every
    array one kind of thing (numbers, strings, booleans, or objects that all have the same fields)."""
    bad = []
    if isinstance(doc, dict):
        for k, v in doc.items():
            if not _IDENT.match(k):
                bad.append(f"{where}.{k}: the key is not a field name")
            bad += jsonutility_problems(v, f"{where}.{k}")
    elif isinstance(doc, list):
        kinds = set()
        for i, v in enumerate(doc):
            if isinstance(v, list):
                bad.append(f"{where}[{i}]: an array inside an array")
            elif v is None:
                bad.append(f"{where}[{i}]: null in an array")
            kinds.add("object" if isinstance(v, dict) else "bool" if isinstance(v, bool) else "number" if isinstance(v, (int, float)) else type(v).__name__)
        if len(kinds) > 1:
            bad.append(f"{where}: an array of mixed kinds {sorted(kinds)}")
        if kinds == {"object"}:
            keys = {tuple(sorted(v)) for v in doc}
            if len(keys) > 1:
                bad.append(f"{where}: objects with different fields in one array (dynamic keys?)")
            for i, v in enumerate(doc):
                bad += jsonutility_problems(v, f"{where}[{i}]")
    elif doc is None:
        bad.append(f"{where}: null")
    return bad


# ---- the checks --------------------------------------------------------------------------------------------

class Report:
    def __init__(self):
        self.rows = []

    def add(self, name, ok, value, expected, source, detail=None):
        self.rows.append({"check": name, "passed": bool(ok), "value": value, "expected": expected, "source": source,
                          **({"detail": detail} if detail else {})})
        return bool(ok)

    @property
    def failed(self):
        return [r for r in self.rows if not r["passed"]]


def sdf_buildings(world: Path) -> list:
    """What the generator's SDF says about each bldg_N: its height, and whether it is one polyline block."""
    w = ET.parse(world).getroot().find("world")
    out = []
    for m in sorted((m for m in w.findall("model") if re.fullmatch(r"bldg_\d+", m.get("name"))), key=lambda m: int(m.get("name")[5:])):
        tops, block, pts = [], False, None
        for v in m.iter("visual"):
            g = v.find("geometry")
            if v.get("name") == "v" and g.find("polyline") is not None:
                block = True
                tops.append(float(g.findtext("polyline/height")))
                pts = [tuple(float(q) for q in p.text.split()) for p in g.findall("polyline/point")]
            elif re.fullmatch(r"s\d+_\d+", v.get("name") or ""):
                z = float(v.findtext("pose").split()[2])
                tops.append(z + float(g.findtext("box/size").split()[2]) / 2)
        out.append({"model": m.get("name"), "height": max(tops), "block": block, "polyline": pts})
    return out


OUTLINE_TOL = 0.05     # m: a ground collision face may reach this far inside a building's outline (the cut's rounding)


def open_ground(rep, G, man, x0, y1, res, H, W):
    """The openings in the ground against the buildings (`sunken`: window wells, stairs down to a door) have no ground
    collision at all, so that nothing hides what the landmark layer builds down there. Returns the level grid's cells they touch."""
    import shapely
    from PIL import Image, ImageDraw
    pits = [shapely.Polygon([(p["e"], p["n"]) for p in o["outline"]]) for b in man["buildings"] for o in b.get("sunken") or []]
    left = {}
    deep = shapely.union_all(pits).buffer(-OUTLINE_TOL)
    shapely.prepare(deep)
    names = [n for n in G.nodes if n in ("collision_raised_ground", "collision_road_plane", "collision_turf") or n.startswith("collision_ground_")]
    for name in names:
        polys = np.asarray(shapely.polygons(G.tris(name)[:, :, :2]))
        left[name] = round(float(sum(shapely.intersection(deep, q).area for q in polys[shapely.intersects(deep, polys)])), 3)
    rep.add("no ground collision over an opening in the ground (`sunken`)", not any(left.values()),
            {k: v for k, v in left.items() if v}, "0 m2", "campus.glb's ground nodes against the manifest's sunken outlines", {"openings": len(pits)})
    cells = Image.new("1", (W, H))
    for q in pits:
        corners = shapely.get_coordinates(q)
        ImageDraw.Draw(cells).polygon([((x - x0) / res, (y1 - y) / res) for x, y in corners], fill=1, outline=1)
    grown = np.array(cells)
    grown[1:] |= grown[:-1].copy()
    grown[:, 1:] |= grown[:, :-1].copy()
    return grown


def ground_under_buildings(rep, G, man, gen_col) -> dict:
    """No ground collision inside a building's enclosed outline (its footprint less its courtyards and open ground
    floor) in the shared ground nodes: there the ground is the building's own node (ground_node), which the interiors
    layer hides under a building it furnishes, so no ground collider passes through a storey below grade. Without the
    interiors nothing changed: the building's node covers its outline at the generator's own heights."""
    import shapely
    from shapely.geometry import Polygon

    def poly(points):
        return shapely.make_valid(Polygon([(p["e"], p["n"]) for p in points]))
    regions, taken = {}, Polygon()
    for b in man["buildings"]:                       # the first of two overlapping outlines keeps the overlap
        g = poly(b["footprint"])
        for o in (b.get("courtyards") or []) + (b.get("open_ground_floor") or []):
            g = shapely.difference(g, poly(o["outline"]))
        g = shapely.union_all([g] + [poly(o["outline"]) for o in b.get("low_parts") or []])     # its low parts outside it
        g = shapely.difference(g, taken)
        taken = shapely.union(taken, g)
        regions[b["id"]] = g
    allr = shapely.union_all(list(regions.values()))
    deep = allr.buffer(-OUTLINE_TOL)
    shapely.prepare(deep)
    inside = {}
    for name in ("collision_raised_ground", "collision_road_plane", "collision_turf", "collision_curb_faces"):
        if name not in G.nodes:
            continue
        T = G.tris(name)
        polys = shapely.polygons(T[:, :, :2])
        flat = np.abs(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 2]) > 1e-9
        hit = flat & shapely.intersects(deep, polys)
        inside[name] = round(float(sum(shapely.intersection(deep, q).area for q in polys[hit])), 3)
        if name == "collision_curb_faces":           # upright faces where the smoothed level field crosses one half:
            foot = T[~flat].mean(axis=1)[:, :2]      # inside the wall at most (the shells' walls stand inside the outline)
            in_wall = allr.buffer(-max(float(b["wall_thickness_m"]) for b in man["buildings"]))
            inside[name] = int(shapely.contains_xy(in_wall, foot[:, 0], foot[:, 1]).sum())
    rep.add("no ground collision inside a building's outline (raised ground, road plane, turf, curb faces)",
            all(v == 0 for v in inside.values()), inside,
            f"0 m2 further than {OUTLINE_TOL} m inside; curb faces: none further in than the wall thickness",
            "campus.glb's shared ground nodes against the manifest's footprints less courtyards and open ground floors")
    rows, bad = {}, []
    rng = np.random.default_rng(1)
    for b in man["buildings"]:
        g, name = regions[b["id"]], b.get("ground_node", "")
        if g.area <= 1e-6:
            continue
        if not name or name not in G.nodes:
            bad.append(f"{b['id']}: no ground node")
            continue
        ent = next((n for n in man["nodes"] if n["name"] == name), {})
        T = G.tris(name)
        polys = shapely.polygons(T[:, :, :2])
        cover = shapely.union_all(polys)
        outside = float(shapely.difference(cover, g.buffer(OUTLINE_TOL)).area)
        bare = float(shapely.difference(g, cover).area)
        x0, y0, x1, y1 = g.bounds
        xy = rng.uniform((x0, y0), (x1, y1), size=(4000, 2))
        xy = xy[shapely.contains_xy(g.buffer(-OUTLINE_TOL), xy[:, 0], xy[:, 1])][:300]
        own, gen = TopIndex(T).top(xy), gen_col.top(xy)
        off = float(np.nanmax(np.abs(own - np.nan_to_num(gen, nan=0.0)))) if len(xy) else 0.0
        rows[b["id"]] = {"node": name, "area_m2": round(g.area, 1), "outside_m2": round(outside, 3), "bare_m2": round(bare, 3),
                         "points": int(len(xy)), "worst_height_off_m": round(off, 5)}
        if (outside > 0.01 or bare > 0.01 or off > 1e-4 or np.isnan(own).any()
                or (ent.get("group"), ent.get("collider"), ent.get("surface"), ent.get("render")) != ("Collision", "mesh", "walk", False)):
            bad.append(b["id"])
    rep.add("each building's own ground node covers its outline, no further, at the generator's heights (walk, collision only)",
            not bad and len(rows) > 0, {"buildings": len(rows), "wrong": bad},
            "every enclosed outline: bare and outside under 0.01 m2, heights = the generator's raised ground (else road level) within 0.1 mm",
            "campus.glb collision_ground_<id>; manifest buildings[].ground_node; generator's collision.obj", rows)
    return {"shared_nodes_inside_outlines": inside, "buildings": rows}


def check(dirp: Path, work: Path) -> dict:
    rep = Report()
    glb_path, man_path, cart_path = dirp / "campus.glb", dirp / "campus_manifest.json", dirp / "cart.json"
    size_mb = glb_path.stat().st_size / 1e6
    G = Glb(glb_path)
    man = json.loads(man_path.read_text())
    cart = json.loads(cart_path.read_text())
    truth = json.loads((work / "truth.json").read_text())
    route = json.loads((work / "route.json").read_text())
    lv = np.load(work / "levels.npz")
    sdfb = sdf_buildings(work / "campus.sdf")
    curb = float(truth["ground"]["curb_height_m"])
    summary = {"glb_mb": round(size_mb, 2)}

    # ---- the file --------------------------------------------------------------------------------------------
    rep.add("file size under the limit", size_mb <= MAX_MB, round(size_mb, 2), f"<= {MAX_MB} MB", "campus.glb on disk")
    rep.add("glTF version", G.g.asset.version == "2.0", G.g.asset.version, "2.0", "campus.glb asset")
    rep.add("root node", G.root == "PnwHammondCampus", G.root, "PnwHammondCampus", "campus.glb scene")
    rep.add("groups under the root", G.group_order == GROUPS, G.group_order, GROUPS, "campus.glb scene graph")
    dup = sorted({n for n in G.names if G.names.count(n) > 1})
    rep.add("node names are unique", not dup, len(G.names) - len(set(G.names)), 0, "campus.glb nodes", dup[:10])
    moving = [n for n in G.transformed]
    shifted = [k for k, v in G.nodes.items() if v["group"] != "Anchors" and np.abs(v["pos_gltf"]).max() > 0]
    rep.add("no node is scaled, turned or moved (anchors aside)", not moving and not shifted, len(moving) + len(shifted), 0,
            "campus.glb node transforms: 1 unit = 1 metre", (moving + shifted)[:10])
    bad_idx = [t for t in G.index_types if (t[2] == 5123 and t[1] > 65535) or (t[2] == 5125 and t[1] <= 65535) or t[3] >= t[1]
               or t[2] not in (5123, 5125)]
    rep.add("indices: 32-bit only where a primitive has more than 65535 vertices", not bad_idx,
            {"uint32": sum(1 for t in G.index_types if t[2] == 5125), "uint16": sum(1 for t in G.index_types if t[2] == 5123)},
            "uint32 exactly when needed", "campus.glb accessors", bad_idx[:5])
    imgs = G.g.images or []
    from PIL import Image
    sizes, emb = [], True
    for i, im in enumerate(imgs):
        emb &= im.bufferView is not None and not im.uri
        if im.bufferView is not None:
            with Image.open(io.BytesIO(G.image_bytes(i))) as pic:
                sizes.append([im.name, pic.size[0], pic.size[1]])
    rep.add("textures are embedded and decode", emb and len(sizes) == len(imgs) and len(imgs) > 0, len(sizes), "all, at least one",
            "campus.glb images (decoded with Pillow)", sizes)
    summary["textures"] = sizes
    try:
        import trimesh
        sc = trimesh.load(str(glb_path), process=False)
        ntri = int(sum(len(m.faces) for m in sc.geometry.values()))
        mine = int(sum(len(G.nodes[n]["tri"]) for n in G.mesh_nodes()))
        rep.add("a second reader (trimesh) opens the file and counts the same triangles", ntri == mine, ntri, mine, "trimesh.load")
    except ImportError:
        summary["trimesh"] = "not installed: second reader skipped"

    # ---- anchors and axes -------------------------------------------------------------------------------------
    need = {"anchor_origin": (0, 0, 0), "anchor_east_100": (100, 0, 0), "anchor_north_100": (0, 100, 0), "anchor_up_10": (0, 0, 10)}
    have = {k: G.nodes[k]["pos_gltf"] for k in need if k in G.nodes}
    if rep.add("the four anchors exist and are empty", set(have) == set(need) and not any(G.nodes[k]["mesh"] for k in have),
               sorted(have), sorted(need), "campus.glb Anchors"):
        o = have["anchor_origin"]
        E, Nn, U = have["anchor_east_100"] - o, have["anchor_north_100"] - o, have["anchor_up_10"] - o
        rep.add("anchor_origin is at the origin", float(np.abs(o).max()) == 0.0, o.tolist(), [0, 0, 0], "campus.glb")
        for nm, v, d in (("east", E, 100.0), ("north", Nn, 100.0), ("up", U, 10.0)):
            rep.add(f"anchor {nm}: distance from the origin", float(np.linalg.norm(v)) == d, float(np.linalg.norm(v)), d, "campus.glb node translations")
        rep.add("glTF axes: east is -X, up is +Y, north is +Z", bool(np.array_equal(E, [-100, 0, 0]) and np.array_equal(U, [0, 10, 0]) and np.array_equal(Nn, [0, 0, 100])),
                {"east": E.tolist(), "north": Nn.tolist(), "up": U.tolist()}, {"east": [-100, 0, 0], "north": [0, 0, 100], "up": [0, 10, 0]}, "campus.glb anchors")
        rep.add("east, north, up is a right-handed set in the file", float(np.cross(E, Nn) @ U) > 0, float(np.cross(E, Nn) @ U), "> 0", "(east x north) . up from the anchors")
        flipped = lambda v: [float(-v[0]), float(v[1]), float(v[2])]          # noqa: E731  what a glTF importer does for Unity
        rep.add("after a standard glTF import (X negated) Unity would show X = east, Y = up, Z = north",
                flipped(E) == [100.0, 0.0, 0.0] and flipped(U) == [0.0, 10.0, 0.0] and flipped(Nn) == [0.0, 0.0, 100.0],
                {"east": flipped(E), "up": flipped(U), "north": flipped(Nn)}, "east +X, up +Y, north +Z",
                "arithmetic on the anchors; NOT run in Unity")
    man_anchor = {a["name"]: (a["e"], a["n"], a["u"]) for a in man.get("anchors", [])}
    rep.add("manifest anchors are the GLB's", man_anchor == {k: tuple(float(x) for x in v) for k, v in need.items()}, man_anchor, need, "campus_manifest.json")

    # ---- normals and winding ------------------------------------------------------------------------------------
    worst_len, against, total, by_node = 0.0, 0, 0, {}
    for name in G.mesh_nodes():
        r = G.nodes[name]
        T = r["Pg"][r["tri"]]                                         # in the file's own (glTF) coordinates
        worst_len = max(worst_len, float(np.abs(np.linalg.norm(r["Ng"], axis=1) - 1.0).max()))
        g, L = tri_normals(T)
        bad = int(((np.einsum("ij,ij->i", g, r["Ng"][r["tri"]].sum(axis=1)) <= 0) | (L <= 0)).sum())
        if bad:
            by_node[name] = bad
        against += bad
        total += len(T)
    rep.add("normals are unit length", worst_len < 1e-3, worst_len, "< 0.001 off", "campus.glb NORMAL accessors")
    rep.add("every triangle is counter-clockwise seen from the side its normals point to (glTF space)", against == 0, against, 0,
            f"campus.glb, {total} triangles", by_node)
    summary["triangles"] = total

    # ---- manifest <-> GLB -----------------------------------------------------------------------------------------
    mesh_nodes = set(G.mesh_nodes())
    mnodes = {n["name"]: n for n in man["nodes"]}
    rep.add("every manifest node is a mesh node of the GLB", set(mnodes) <= mesh_nodes, sorted(set(mnodes) - mesh_nodes)[:10], [], "campus_manifest.json nodes")
    rep.add("every mesh node of the GLB is in the manifest", mesh_nodes <= set(mnodes), sorted(mesh_nodes - set(mnodes))[:10], [], "campus.glb nodes")
    rep.add("manifest node names are unique", len(mnodes) == len(man["nodes"]), len(man["nodes"]) - len(mnodes), 0, "campus_manifest.json nodes")
    wrong = [n["name"] for n in man["nodes"] if n["category"] not in CATEGORIES or n["collider"] not in ("mesh", "none")
             or n["surface"] not in SURFACES or not isinstance(n["render"], bool)
             or (n["name"] in G.nodes and G.nodes[n["name"]]["group"] != n.get("group", G.nodes[n["name"]]["group"]))]
    rep.add("manifest nodes use the agreed categories, colliders and surfaces", not wrong, wrong[:10], [], "campus_manifest.json nodes")
    bad_json = jsonutility_problems(man)
    rep.add("campus_manifest.json: objects and flat arrays only (JsonUtility)", not bad_json, len(bad_json), 0, "campus_manifest.json", bad_json[:10])
    rep.add("manifest header", man.get("schema") == 1 and man.get("units") == "metres" and man.get("generator") == "tools/unity_export.py"
            and re.fullmatch(r"[0-9a-f]{40}", man.get("source_commit", "")) is not None,
            {k: man.get(k) for k in ("schema", "units", "generator", "source_commit")}, "schema 1, metres, a commit", "campus_manifest.json")
    w = ET.parse(work / "campus.sdf").getroot().find("world/spherical_coordinates")
    rep.add("origin latitude and longitude are the generator's", man["origin"]["lat"] == float(w.findtext("latitude_deg")) and man["origin"]["lon"] == float(w.findtext("longitude_deg")),
            [man["origin"]["lat"], man["origin"]["lon"]], [float(w.findtext("latitude_deg")), float(w.findtext("longitude_deg"))], "SDF spherical_coordinates")
    counts = {g: {"nodes": 0, "triangles": 0} for g in GROUPS}
    for name in G.mesh_nodes():
        counts[G.nodes[name]["group"]]["nodes"] += 1
        counts[G.nodes[name]["group"]]["triangles"] += len(G.nodes[name]["tri"])
    counts["Anchors"]["nodes"] = sum(1 for v in G.nodes.values() if v["group"] == "Anchors" and v["depth"] == 2)
    summary["groups"] = counts

    # ---- buildings -------------------------------------------------------------------------------------------------
    rep.add("17 buildings, in the generator's order, with its names", [b["name"] for b in man["buildings"]] == [b["name"] for b in truth["buildings"]]
            and len(man["buildings"]) == len(sdfb), len(man["buildings"]), len(truth["buildings"]), "truth.json buildings, SDF bldg_* models")
    # every triangle of the file with its node, for "what does a ray meet first"
    allT, owner, names = [], [], G.mesh_nodes()
    for k, name in enumerate(names):
        T = G.tris(name)
        allT.append(T)
        owner.append(np.full(len(T), k))
    allT, owner = np.concatenate(allT), np.concatenate(owner)
    lo_all, hi_all = allT.min(axis=1), allT.max(axis=1)
    solid_groups = {"Buildings", "Structures", "Furniture"}
    brows, worst = [], {"bbox": 0.0, "area": 0.0, "height": 0.0, "roof_t": 0.0, "wall_t": 0.0, "wall_at": 0.0}
    n_inside = n_inside_bad = n_rays = n_rays_bad = n_wall_rays = n_rays_door = n_wall_skipped = 0
    for bi, (b, tb, sb) in enumerate(zip(man["buildings"], truth["buildings"], sdfb)):
        src = ring(tb["pts"])
        yards = [ring(c["pts"]) for c in truth["courtyards"] if c["building"] == tb["name"]]
        roofed = [(ring(r["pts"]), curb + float(r["clear_height_m"])) for r in truth["roofed_areas"] if r["building"] == tb["name"]]
        wn, rn, fn = b["wall_node"], b["roof_node"], b["floor_node"]
        if not all(k in G.nodes and G.nodes[k]["mesh"] for k in (wn, rn, fn)):
            rep.add(f"{b['id']}: wall, roof and floor nodes exist", False, [wn, rn, fn], "three mesh nodes", "campus.glb")
            continue
        shell = np.concatenate([G.nodes[k]["P"] for k in (wn, rn, fn)])
        h = sb["height"]
        # bounding box against the source outline
        sx, sy = [p[0] for p in src], [p[1] for p in src]
        dev = max(abs(shell[:, 0].min() - min(sx)), abs(shell[:, 0].max() - max(sx)), abs(shell[:, 1].min() - min(sy)), abs(shell[:, 1].max() - max(sy)))
        dz = max(abs(shell[:, 2].min() - 0.0), abs(shell[:, 2].max() - h))
        # roof: thickness, top area
        RT = G.tris(rn)
        g, L = tri_normals(RT)
        top = (g[:, 2] > 0.999 * L) & (np.abs(RT[:, :, 2] - h).max(axis=1) < 1e-4)
        roof_area = float(0.5 * L[top].sum())
        want_area = area(src) - sum(area(c) for c in yards)
        roof_t = float(G.nodes[rn]["P"][:, 2].max() - G.nodes[rn]["P"][:, 2].min())
        vol = float(np.einsum("ij,ij->i", RT[:, 0], np.cross(RT[:, 1], RT[:, 2])).sum() / 6.0)
        floor_top = float(G.nodes[fn]["P"][:, 2].max())
        # walls: thickness and place, by rays through the middle of every outline edge of 2 m or more
        WT = G.tris(wn)
        sgn = 1.0 if signed_area(src) > 0 else -1.0
        orig, direc, kind = [], [], []
        plan_like = not sb["block"]
        for a, c in zip(src, src[1:] + src[:1]):
            Lh = math.dist(a, c)
            if Lh < 2.0:
                continue
            ux, uy = (c[0] - a[0]) / Lh, (c[1] - a[1]) / Lh
            nx, ny = uy * sgn, -ux * sgn                                  # outward
            for f in (0.5,) if Lh < 6 else (0.25, 0.5, 0.75):
                mx, my = a[0] + (c[0] - a[0]) * f, a[1] + (c[1] - a[1]) * f
                for z, tag in ((h - ROOF_T - 1.0, "high"), (floor_top + 2.6, "low")):
                    orig.append((mx + nx, my + ny, z))
                    direc.append((-nx, -ny, 0.0))
                    kind.append(tag)
        thick, place = [], []
        # A ray square to a wall reads its thickness only where no other wall meets it within WALL_T: closer to a
        # corner it runs into the mitre (or along the wall that meets it) and reads the corner, not the wall
        # (Gyte at (-22, 88.75), 0.25 m from the ground floor's corner (-22, 88.5), read 0.25 m). So samples within
        # WALL_T + 5 cm of a corner of the outline, a courtyard or an open-floor outline are not used; they are
        # counted in "wall_rays_skipped" (with the open-floor ones below).
        corners = [q for poly in [src] + yards + [r[0] for r in roofed] for q in poly]
        near_corner = [min(math.dist((o[0] + d[0], o[1] + d[1]), q) for q in corners) < WALL_T + 0.05 for o, d in zip(orig, direc)]   # o + d: the point on the edge
        # Below an open ground floor's ceiling the outline is not a wall (Lawshe's west covered walk is open at
        # both ends: the "low" rays at its two 4.2 m end edges ran the length of the walk and met nothing). No
        # "low" sample where the edge point is in or on an open-floor outline; the "high" ones above it stay.
        open_floor = [((o[0] + d[0], o[1] + d[1]), k) for o, d, k in zip(orig, direc, kind)]
        near_corner = [f or (k == "low" and any(inside(q[0], q[1], r[0]) or edge_dist(q[0], q[1], r[0]) < 0.05 for r in roofed))
                       for f, (q, k) in zip(near_corner, open_floor)]
        n_skipped = sum(near_corner)
        orig = [o for o, f in zip(orig, near_corner) if not f]
        direc = [d for d, f in zip(direc, near_corner) if not f]
        kind = [k for k, f in zip(kind, near_corner) if not f]
        if orig:
            t = np.sort(ray_hits(np.array(orig), np.array(direc), WT), axis=1)
            for row, tag in zip(t, kind):
                hits = [float(v) for v in row[:8] if np.isfinite(v)]
                uniq = [v for k, v in enumerate(hits) if k == 0 or v - hits[k - 1] > 1e-6]
                if len(uniq) >= 2:
                    thick.append(uniq[1] - uniq[0])
                    if tag == "high":
                        place.append(abs(uniq[0] - 1.0))
                else:
                    thick.append(float("nan"))
        n_wall_rays += len(thick)
        wall_dev = max((abs(v - WALL_T) if v == v else 9.9 for v in thick), default=9.9)
        place_dev = max(place, default=9.9)
        place_tol = 0.11 if plan_like and any(abs(a[0] - c[0]) > 1e-9 and abs(a[1] - c[1]) > 1e-9 for a, c in zip(src, src[1:] + src[:1])) else 0.011

        # inside: a grid of points, more than 0.5 m from every wall, between the floor top and the roof underside
        step = max(1.5, math.sqrt(area(src) / 500.0))
        margin = WALL_T + 0.5
        xs = np.arange(min(sx) + step / 2, max(sx), step)
        ys = np.arange(min(sy) + step / 2, max(sy), step)
        heights = [floor_top + 0.3, floor_top + 1.2, (floor_top + h - ROOF_T) / 2, h - ROOF_T - 0.3]
        P = []
        for x in xs:
            for y in ys:
                if not inside(x, y, src) or edge_dist(x, y, src) <= margin:
                    continue
                if any(inside(x, y, c) or edge_dist(x, y, c) <= margin for c in yards):
                    continue
                near_open = max([cz for poly, cz in roofed if inside(x, y, poly) or edge_dist(x, y, poly) <= margin], default=None)
                for z in heights:
                    if near_open is not None and z <= near_open + WALL_T + 0.5:
                        continue                              # under or beside an open ground floor: outside the shell down here
                    P.append((x, y, z))
        P = np.array(P).reshape(-1, 3)
        blo, bhi = shell.min(axis=0), shell.max(axis=0)
        near = np.all(hi_all >= blo - 1e-6, axis=1) & np.all(lo_all <= bhi + 1e-6, axis=1)
        nT, nO = allT[near], owner[near]
        # Winding numbers only mean "inside" for closed surfaces, so every solid node that comes near the building
        # is taken WHOLE. Taking its triangles one by one at the bounding box (as this check first did) cut
        # Porter Hall's closed shell open where it meets the garage, and the open piece gave every point in the
        # garage a winding number of about -0.0002: "2000 of 2000 inside a solid" with nothing there.
        solid_near = sorted({int(k) for k in np.unique(nO) if G.nodes[names[k]]["group"] in solid_groups and not names[k].startswith("facade_")})
        Tsolid = np.concatenate([G.tris(names[k]) for k in solid_near]) if solid_near else np.zeros((0, 3, 3))
        wnum = winding(P, Tsolid)
        in_solid = int((np.abs(wnum) > 1e-6).sum())
        own = {names.index(k) for k in (wn, rn, fn)}
        rays_bad, first_other, rays_door = 0, {}, 0
        up_dev = down_dev = 0.0

        def out_through_a_door(p, dvec, tmax):
            """Does the ray from p leave through one of this building's door openings (as the manifest gives them:
            centre on the wall's outer face, outward normal, width, sill, height), meeting nothing before the
            opening? Then not meeting the shell first is what a door is for. Whether each door really is an
            opening of that size is the doors check below."""
            for d in b["doors"]:
                nrm = np.array([d["normal_e"], d["normal_n"]])
                dn = dvec[0] * nrm[0] + dvec[1] * nrm[1]
                if dn <= 1e-9:
                    continue
                c = np.array([d["e"], d["n"]])
                t_out = float((c - p[:2]) @ nrm) / dn                  # where the ray meets the outer face
                t_in = t_out - WALL_T / dn                             # and the inner face
                if t_in <= 0 or tmax < t_in - 1e-6 or not d["sill_u"] <= p[2] <= d["sill_u"] + d["height_m"]:
                    continue
                tang = np.array([-nrm[1], nrm[0]])
                if all(abs(float((p[:2] + np.array(dvec[:2]) * tt - c) @ tang)) <= d["width_m"] / 2 for tt in (t_in, t_out)):
                    return True
            return False
        for dvec in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            t = ray_hits(P, np.tile(np.array(dvec, dtype=float), (len(P), 1)), nT)
            j = t.argmin(axis=1)
            tm = t[np.arange(len(P)), j]
            who = nO[j]
            ok = np.isfinite(tm) & np.isin(who, list(own))
            if dvec == (0, 0, 1):
                ok &= np.abs(P[:, 2] + tm - (h - ROOF_T)) < 1e-3
                up_dev = float(np.abs(P[:, 2] + tm - (h - ROOF_T))[np.isfinite(tm)].max()) if len(P) else 0.0
            if dvec[2] == 0:
                ok &= tm >= 0.5 - 1e-6
                # A ray that leaves through a door opening listed in the manifest is not a hole in the shell. This
                # check used to count those as failures (SULB 36, Gyte 34 + 14 that then met a picnic table in the
                # open floor outside); the opening itself is tested by the doors check.
                for i in np.where(~ok)[0]:
                    if out_through_a_door(P[i], dvec, tm[i]):
                        ok[i] = True
                        rays_door += 1
            rays_bad += int((~ok).sum())
            for k in who[~ok & np.isfinite(tm)]:
                first_other[names[k]] = first_other.get(names[k], 0) + 1
        # positive control: the middle of the wall behind each sampled edge IS inside a solid
        ctrl = np.array([(o[0] + d[0] * (1.0 + WALL_T / 2), o[1] + d[1] * (1.0 + WALL_T / 2), o[2]) for o, d, k in zip(orig, direc, kind) if k == "high"]).reshape(-1, 3)
        cw = winding(ctrl, Tsolid) if len(ctrl) else np.zeros(0)
        ctrl_ok = bool(len(cw) and (cw > 0.999).mean() >= 0.95)
        n_inside += len(P)
        n_inside_bad += in_solid
        n_rays += 6 * len(P)
        n_rays_bad += rays_bad
        n_rays_door += rays_door
        n_wall_skipped += n_skipped
        row = {"id": b["id"], "name": tb["name"], "bbox_dev_m": round(dev, 4), "z_dev_m": round(dz, 5),
               "source_area_m2": round(want_area, 2), "roof_area_m2": round(roof_area, 2),
               "area_dev_pct": round(100 * abs(roof_area - want_area) / want_area, 4),
               "roof_volume_over_thickness_m2": round(vol / ROOF_T, 2),
               "height_m": round(float(shell[:, 2].max()), 4), "sdf_height_m": h, "roof_thickness_m": round(roof_t, 5),
               "floor_top_u": round(floor_top, 4), "wall_rays": len(thick), "wall_rays_skipped": n_skipped,
               "wall_thickness_min_m": round(min((v for v in thick if v == v), default=float("nan")), 5),
               "wall_thickness_max_m": round(max((v for v in thick if v == v), default=float("nan")), 5),
               "wall_off_outline_max_m": round(place_dev, 4), "wall_off_outline_tol_m": place_tol,
               "inside_points": int(len(P)), "inside_points_in_a_solid": in_solid, "rays": 6 * int(len(P)), "rays_not_meeting_own_shell_first": rays_bad,
               "rays_out_through_a_door": rays_door,
               "first_met_instead": first_other, "wall_core_is_solid": ctrl_ok, "doors": len(b["doors"])}
        brows.append(row)
        ok = (dev <= 0.01 and dz <= 1e-4 and row["area_dev_pct"] <= 0.1 and abs(vol / ROOF_T - want_area) / want_area <= 0.001
              and abs(roof_t - ROOF_T) <= 1e-4 and wall_dev <= 1e-3 and place_dev <= place_tol and len(P) >= 20 and in_solid == 0
              and rays_bad == 0 and ctrl_ok and abs(b["height_m"] - h) < 1e-9 and abs(b["floor_u"] - floor_top) < 1e-4
              and b["wall_thickness_m"] == WALL_T and b["interior_empty"] is True)
        rep.add(f"{b['id']} {tb['name']}: box, area, height, roof and walls 0.30 m, empty inside", ok,
                {k: row[k] for k in ("bbox_dev_m", "area_dev_pct", "height_m", "roof_thickness_m", "wall_thickness_min_m", "wall_thickness_max_m",
                                     "wall_off_outline_max_m", "inside_points", "inside_points_in_a_solid", "rays_not_meeting_own_shell_first")},
                f"box <= 0.01 m, area <= 0.1 %, height {h}, roof {ROOF_T}, walls {WALL_T} +/- 0.001, on the outline within {place_tol} m, nothing inside",
                "truth.json outline, SDF height; campus.glb read by ray casting and winding numbers", first_other or None)
        worst["bbox"] = max(worst["bbox"], dev)
        worst["area"] = max(worst["area"], row["area_dev_pct"])
        worst["height"] = max(worst["height"], abs(float(shell[:, 2].max()) - h))
        worst["roof_t"] = max(worst["roof_t"], abs(roof_t - ROOF_T))
        worst["wall_t"] = max(worst["wall_t"], wall_dev)
        if place_tol < 0.1:
            worst["wall_at"] = max(worst["wall_at"], place_dev)
    summary["buildings"] = brows
    summary["buildings_worst"] = {"bbox_dev_m": round(worst["bbox"], 4), "area_dev_pct": round(worst["area"], 4), "height_dev_m": round(worst["height"], 6),
                                  "roof_thickness_dev_m": round(worst["roof_t"], 6), "wall_thickness_dev_m": round(worst["wall_t"], 6),
                                  "wall_off_outline_m_exact_outlines": round(worst["wall_at"], 4),
                                  "wall_rays": n_wall_rays, "inside_points": n_inside, "inside_points_in_a_solid": n_inside_bad,
                                  "rays": n_rays, "rays_not_meeting_own_shell_first": n_rays_bad,
                                  "rays_out_through_a_door": n_rays_door, "wall_rays_skipped": n_wall_skipped}

    # ---- doors -----------------------------------------------------------------------------------------------------
    drows, doors_ok = [], True
    for b in man["buildings"]:
        if b["wall_node"] not in G.nodes:
            continue
        WT = G.tris(b["wall_node"])
        FT = np.concatenate([G.tris(n) for n in names if n.startswith("facade_")] or [np.zeros((0, 3, 3))])
        for d in b["doors"]:
            c, n = np.array([d["e"], d["n"]]), np.array([d["normal_e"], d["normal_n"]])
            tdir = np.array([-n[1], n[0]])
            hw, z0, z1 = d["width_m"] / 2, d["sill_u"], d["sill_u"] + d["height_m"]

            def through(off, z, T):                       # does a ray from 1 m outside pass the wall line untouched?
                o = np.array([[*(c + n * 1.0 + tdir * off), z]])
                t = ray_hits(o, np.array([[-n[0], -n[1], 0.0]]), T)
                return not (t < 1.0 + WALL_T + 0.05).any()
            open_ = all(through(off, z, WT) for off in (-(hw - 0.02), 0.0, hw - 0.02) for z in (z0 + 0.02, (z0 + z1) / 2, z1 - 0.02))
            framed = not any(through(off, z, WT) for off, z in ((-(hw + 0.02), (z0 + z1) / 2), (hw + 0.02, (z0 + z1) / 2), (0.0, z1 + 0.02)))
            panel = all(through(off, z, FT) for off in (-(hw - 0.05), 0.0, hw - 0.05) for z in (z0 + 0.05, (z0 + z1) / 2, z1 - 0.05))
            src_ok = bool(d.get("source")) and "worlds_src/" in d["source"]
            drows.append({"building": b["id"], "name": d["name"], "e": d["e"], "n": d["n"], "open": open_, "wall_all_round": framed,
                          "front_panel_open": panel, "has_source": src_ok, "snap_m": d["snap_m"], "shift_m": d["shift_m"]})
            doors_ok &= open_ and framed and panel and src_ok
    with_door = sum(1 for b in man["buildings"] if b["doors"])
    rep.add("every door in the manifest is an opening of its stated size with a source", doors_ok, len(drows), "all open, framed, sourced",
            "campus.glb walls and front panels, rays 2 cm inside and outside each opening", [r for r in drows if not (r["open"] and r["wall_all_round"] and r["front_panel_open"] and r["has_source"])])
    summary["doors"] = {"cut": len(drows), "buildings_with_a_door": with_door, "not_cut": len(man.get("doors_not_cut", [])), "rows": drows}

    # ---- Street View: never a door position (team rule), every entrance listed, no coordinates -----------------------
    sv_count = {}
    for f in sorted((ROOT / "worlds_src/street_view").glob("*.yaml")):
        doc = yaml.safe_load(f.read_text()) or {}

        def walk(node, bname):
            if isinstance(node, dict):
                for key, v in node.items():
                    if key in ("doors", "entrances") and isinstance(v, list):
                        sv_count[bname] = sv_count.get(bname, 0) + sum(1 for d in v if isinstance(d, dict))
                    else:
                        walk(v, bname)
            elif isinstance(node, list):
                for v in node:
                    walk(v, bname)
        for bb in (doc.get("buildings") or []) if isinstance(doc, dict) else []:
            if isinstance(bb, dict):
                walk(bb, bb.get("name"))
    noted = {b["name"]: b.get("entrances_noted", []) for b in man["buildings"]}
    allowed_door_files = ("worlds_src/pnw_hammond_building_details.yaml", "worlds_src/pnw_hammond_extra.yaml")
    sv_doors = [f"{b['id']} {d['name']}" for b in man["buildings"] for d in b["doors"]
                if "street_view" in d["source"] or not d["source"].startswith(allowed_door_files)]
    coord = re.compile(r"\[\s*-?\d+(?:\.\d+)?\s*,\s*-?\d|\b[xy]\s*(?:=|about)\s*-?\d|\babout\s+[xy]\s+-?\d")
    with_coord = [f"{bn}: {e.get('where', '')[:60]}" for bn, es in noted.items() for e in es
                  if coord.search(json.dumps(e)) or not str(e.get("source_file", "")).startswith("worlds_src/street_view/")]
    count_off = {bn: [len(noted.get(bn, [])), c] for bn, c in sv_count.items() if len(noted.get(bn, [])) != c}
    count_off.update({bn: [len(es), 0] for bn, es in noted.items() if es and bn not in sv_count})
    rep.add("no door is cut from a Street View note; every door or entrance in the notes is listed per building, without coordinates",
            not sv_doors and not with_coord and not count_off,
            {"doors_from_street_view": len(sv_doors), "entrances_noted": sum(len(v) for v in noted.values()),
             "in_the_notes": sum(sv_count.values()), "with_a_coordinate": len(with_coord), "buildings_where_counts_differ": len(count_off)},
            "0 doors; as many listed as the notes hold; no coordinate",
            "worlds_src/street_view/*.yaml (doors and entrances lists, counted here); campus_manifest.json buildings[].doors and entrances_noted",
            {"doors": sv_doors, "with_coordinate": with_coord[:10], "counts": count_off} if (sv_doors or with_coord or count_off) else None)
    summary["entrances_noted"] = {"total": sum(len(v) for v in noted.values()), "by_building": {bn: len(v) for bn, v in noted.items() if v}}

    # ---- the looks stay outside the shells ------------------------------------------------------------------------------
    # The generator's fronts and floor pads were made for solid blocks, where a piece inside the block is hidden.
    # In a hollow shell nothing of the looks may lie inside a wall, roof or floor (winding number about a shell) or
    # in the empty inside (all six axis rays from it meet that building's shell). A panel standing proud of its
    # wall is outside and fine. Front panels: 4 points on each triangle; building details, structures and
    # furniture: 4 points on each triangle moved 1 mm into the thing itself.
    bary = np.array([[1 / 3, 1 / 3, 1 / 3], [0.8, 0.1, 0.1], [0.1, 0.8, 0.1], [0.1, 0.1, 0.8]])
    shell_names = {b["id"]: [b[k] for k in ("wall_node", "roof_node", "floor_node")] for b in man["buildings"]}
    look_nodes = [n for n in names if n.startswith("facade_")
                  or (G.nodes[n]["group"] == "Buildings" and re.fullmatch(r"bldg_\d+_details(_visual)?", n))
                  or G.nodes[n]["group"] in ("Structures", "Furniture")]
    pts_l, who_l = [], []
    for n in look_nodes:
        T = G.tris(n)
        S = np.einsum("sk,tkd->tsd", bary, T)
        if not n.startswith("facade_"):
            g, L = tri_normals(T)
            S = S - (g / np.maximum(L, 1e-12)[:, None])[:, None, :] * 0.001
        pts_l.append(S.reshape(-1, 3))
        who_l += [n] * (len(T) * len(bary))
    LP, who_l = np.concatenate(pts_l), np.array(who_l)
    bad_in, bad_enc = {}, {}
    for bid, sn in shell_names.items():
        if not all(k in G.nodes for k in sn):
            continue
        ST = np.concatenate([G.tris(k) for k in sn])
        lo, hi = ST.reshape(-1, 3).min(axis=0) - 0.05, ST.reshape(-1, 3).max(axis=0) + 0.05
        m = np.where(np.all((LP >= lo) & (LP <= hi), axis=1))[0]
        if not len(m):
            continue
        wv = winding(LP[m], ST)
        ins = np.abs(wv) > 0.5
        for k in m[ins]:
            bad_in.setdefault(f"{who_l[k]} in {bid}", 0)
            bad_in[f"{who_l[k]} in {bid}"] += 1
        rest = m[~ins]
        enclosed = np.ones(len(rest), bool)
        for dvec in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            if not enclosed.any():
                break
            idx = np.where(enclosed)[0]
            t = ray_hits(LP[rest[idx]], np.tile(np.array(dvec, dtype=float), (len(idx), 1)), ST)
            enclosed[idx] = np.isfinite(t).any(axis=1)
        for k in rest[enclosed]:
            bad_enc.setdefault(f"{who_l[k]} inside {bid}", 0)
            bad_enc[f"{who_l[k]} inside {bid}"] += 1
    rep.add("front panels, building details, structures and furniture lie outside every shell (not in a wall, roof or floor, not in the empty inside)",
            not bad_in and not bad_enc, {"points": int(len(LP)), "in_a_wall_roof_or_floor": sum(bad_in.values()), "in_the_empty_inside": sum(bad_enc.values())},
            "0 and 0", "campus.glb facade_* panels, bldg_*_details(_visual), Structures, Furniture against every building's walls, roof and floor",
            {**bad_in, **bad_enc} or None)

    # ---- curbs and levels --------------------------------------------------------------------------------------------
    raised, zmm = lv["raised"].astype(np.float64), lv["z_mm"].astype(np.float64)
    x0, y1, res = float(lv["x0"]), float(lv["y1"]), float(lv["res"])
    H, W = raised.shape
    CT = G.tris("curb_faces")
    cz = CT[:, :, 2]
    levels_ok = bool(np.all((np.abs(cz) < 1e-4) | (np.abs(cz - curb) < 1e-4)))
    rise = cz.max(axis=1) - cz.min(axis=1)
    g, L = tri_normals(CT)
    vertical = bool((np.abs(g[:, 2]) < 1e-6 * L).all())
    rep.add("curb faces: vertical, from u = 0 up to exactly the curb height", levels_ok and vertical and bool(np.all(np.abs(rise - curb) < 1e-4)),
            {"triangles": len(CT), "rise_min_m": float(rise.min()), "rise_max_m": float(rise.max())}, f"{curb} m", "truth.json ground.curb_height_m; campus.glb curb_faces")

    def raised_at(x, y):                                   # the generator's smoothed field between cell centres
        fx, fy = (x - x0) / res - 0.5, (y1 - y) / res - 0.5
        c0, r0 = np.clip(np.floor(fx).astype(int), 0, W - 2), np.clip(np.floor(fy).astype(int), 0, H - 2)
        ax, ay = fx - c0, fy - r0
        return (raised[r0, c0] * (1 - ax) * (1 - ay) + raised[r0, c0 + 1] * ax * (1 - ay) + raised[r0 + 1, c0] * (1 - ax) * ay + raised[r0 + 1, c0 + 1] * ax * ay)
    low = CT[np.abs(CT[:, :, 2]) < 1e-4][:, :2]            # the foot of every curb face: its corners at road level
    f_at = raised_at(low[:, 0], low[:, 1])
    off_half = float(np.abs(f_at - 0.5).max())
    rep.add("curb faces stand where the generator's level field crosses one half", off_half < 0.02, round(off_half, 4), "< 0.02 (field runs 0 to 1)",
            "levels.npz raised (tools/campus_ground.py cuts its meshes there); campus.glb curb_faces corners", {"corners": int(len(low))})
    rng = np.random.default_rng(0)
    core = np.ones((H, W), bool)
    core[[0, -1], :] = core[:, [0, -1]] = False
    core &= ~open_ground(rep, G, man, x0, y1, res, H, W)
    hi_cells = np.argwhere(core & (raised >= 0.999) & (zmm == round(curb * 1000)))
    lo_cells = np.argwhere(core & (raised <= 0.001) & (zmm == 0))
    pick = lambda cells, n: cells[rng.choice(len(cells), size=min(n, len(cells)), replace=False)]      # noqa: E731
    hi_p, lo_p = pick(hi_cells, 1500), pick(lo_cells, 1500)
    hi_xy = np.stack([x0 + (hi_p[:, 1] + 0.5) * res, y1 - (hi_p[:, 0] + 0.5) * res], axis=1)
    lo_xy = np.stack([x0 + (lo_p[:, 1] + 0.5) * res, y1 - (lo_p[:, 0] + 0.5) * res], axis=1)
    # the raised ground is the shared node outside the buildings and each building's own node inside its outline
    ground_nodes = [b["ground_node"] for b in man["buildings"] if b.get("ground_node")]
    glb_col = TopIndex(np.concatenate([G.tris("collision_raised_ground")] + [G.tris(n) for n in ground_nodes if n in G.nodes]))
    glb_aer = TopIndex(G.tris("ground_aerial"))
    gen = generator_ground_meshes(work)
    g_r, L_r = tri_normals(gen["raised"])
    gen_col = TopIndex(gen["raised"][(g_r[:, 2] > 0.5 * L_r) & (gen["raised"][:, :, 2].max(axis=1) <= curb + 1e-3)])
    gen_aer = TopIndex(gen["aerial"])
    col_hi, col_lo, vis_hi, vis_lo = glb_col.top(hi_xy), glb_col.top(lo_xy), glb_aer.top(hi_xy), glb_aer.top(lo_xy)
    gcol_hi, gcol_lo, gvis_hi, gvis_lo = gen_col.top(hi_xy), gen_col.top(lo_xy), gen_aer.top(hi_xy), gen_aer.top(lo_xy)

    def same(a, b):                                        # equal heights, or no surface in both
        return (np.isnan(a) & np.isnan(b)) | (np.abs(np.nan_to_num(a, nan=1e9) - np.nan_to_num(b, nan=-1e9)) < 1e-4)
    # KNOWN GAP, NOT THE EXPORT: levels.npz says "car surface, 0 m" on a few cells where the generator's OWN
    # collision mesh has the foot of a curb ramp a few centimetres up (tools/campus_ground.py lowers the level
    # grid along a ramp with min(), so a cell that was already at road level stays at 0; and the ramp's surface
    # is built 0.4 m wider each side than the cut it records). This check used to fail on them. The test is now:
    # raised ground on a car cell is allowed only where the generator's own mesh has the same surface, and those
    # cells are listed (summary.levels.known_gap_ramp_feet), not hidden.
    odd = ~np.isnan(col_lo)
    explained = odd & same(col_lo, gcol_lo)
    ramps = truth["ground"].get("ramps", [])

    def nearest_ramp(x, y):
        best = None
        for rp in ramps:
            (bx, by), (ux, uy) = rp["bottom"], rp["uphill"]
            dx, dy = x - bx, y - by
            d = math.hypot(dx, dy)
            if best is None or d < best[0]:
                best = (d, rp, dx * ux + dy * uy, -dx * uy + dy * ux)
        return best
    gap_rows = []
    for k in np.where(odd)[0]:
        x, y = (float(v) for v in lo_xy[k])
        nr = nearest_ramp(x, y)
        gap_rows.append({"e": round(x, 2), "n": round(y, 2), "levels_npz_u": float(zmm[lo_p[k][0], lo_p[k][1]]) / 1000,
                         "levels_npz_raised": round(float(raised[lo_p[k][0], lo_p[k][1]]), 3),
                         "export_collision_u": round(float(col_lo[k]), 4), "generator_collision_u": round(float(gcol_lo[k]), 4),
                         "export_picture_u": round(float(vis_lo[k]), 4), "generator_picture_u": round(float(gvis_lo[k]), 4),
                         "ramp_bottom": nr[1]["bottom"] if nr else None, "ramp_width_m": nr[1]["width_m"] if nr else None,
                         "ramp_surface_width_m": nr[1].get("surface_width_m") if nr else None,
                         "along_m": round(nr[2], 2) if nr else None, "across_m": round(nr[3], 2) if nr else None})
    col_same = int(same(col_hi, gcol_hi).sum() + same(col_lo, gcol_lo).sum())
    rise_col = bool(np.all(np.abs(col_hi - curb) < 1e-4)) and bool((explained == odd).all()) and col_same == len(hi_p) + len(lo_p)
    rep.add("raised ground (collision): 0.15 m up where the generator says raised; on car cells only where the generator's own mesh has a ramp foot",
            rise_col,
            {"raised_cells": int(len(hi_p)), "at_curb_height": int((np.abs(col_hi - curb) < 1e-4).sum()), "car_cells": int(len(lo_p)),
             "car_cells_with_raised_ground": int(odd.sum()), "of_these_the_generators_own_ramp": int(explained.sum()),
             "cells_where_export_equals_generator_mesh": col_same},
            "all at 0.15; on car cells none, or the generator's own ramp surface (known gap, listed); export = generator mesh on every cell",
            "levels.npz (raised >= 0.999 and z = 150 mm; raised <= 0.001 and z = 0), 1500 cells each, seed 0; campus.glb collision_raised_ground; "
            "generator's models/pnw_ground/meshes/collision.obj (read by this check)", gap_rows or None)
    # The picture is drawn over the same ground, so on those ramp feet it slopes too: it is compared with the
    # generator's own picture mesh on every sampled cell, and only the cells away from ramp feet must be flat.
    vis_step = float(np.nanmedian(vis_hi) - np.nanmedian(vis_lo))
    vis_same = int(same(vis_hi, gvis_hi).sum() + same(vis_lo, gvis_lo).sum())
    flat_lo = np.abs(vis_lo - np.nanmedian(vis_lo)) < 1e-4
    rise_vis = bool(np.all(np.abs(vis_hi - np.nanmedian(vis_hi)) < 1e-4) and np.all(flat_lo | explained) and abs(vis_step - curb) < 1e-4
                    and vis_same == len(hi_p) + len(lo_p))
    rep.add("ground picture mesh: the same step between the two levels, and the generator's own picture on every sampled cell", rise_vis,
            {"step_m": round(vis_step, 5), "raised_u": round(float(np.nanmedian(vis_hi)), 4), "road_u": round(float(np.nanmedian(vis_lo)), 4),
             "road_cells_not_flat": int((~flat_lo).sum()), "of_these_on_a_ramp_foot": int((~flat_lo & explained).sum()),
             "cells_where_export_equals_generator_picture": vis_same},
            f"{curb} m step; flat except on the listed ramp feet; equal to the generator's picture on all {len(hi_p) + len(lo_p)} cells",
            "the same cells; campus.glb ground_aerial; generator's pnw_ground visual 'aerial' (meshes/ground.obj with its pose)")
    summary["ground_under_buildings"] = ground_under_buildings(rep, G, man, gen_col)
    turf = G.nodes["collision_turf"]["P"][:, 2] if "collision_turf" in G.nodes else np.zeros(1)
    summary["levels"] = {"curb_height_m": curb, "curb_face_rise_m": [float(rise.min()), float(rise.max())], "curb_corners_off_half_max": round(off_half, 4),
                         "ground_picture_step_m": round(vis_step, 5), "ground_picture_raised_u": round(float(np.nanmedian(vis_hi)), 4),
                         "ground_picture_road_u": round(float(np.nanmedian(vis_lo)), 4),
                         "turf_u": [round(float(turf.min()), 4), round(float(turf.max()), 4)],
                         "sampled_cells": int(len(hi_p) + len(lo_p)), "export_equals_generator_collision_cells": col_same,
                         "export_equals_generator_picture_cells": vis_same, "known_gap_ramp_feet": gap_rows}

    # ---- route ---------------------------------------------------------------------------------------------------------
    wp = [(q["e"], q["n"]) for q in man["route"]["waypoints"]]
    length = sum(math.dist(a, c) for a, c in zip(wp[:-1], wp[1:]))
    rep.add("route length is the generator's", abs(length - ROUTE_M) <= 0.1 and abs(route["length_m"] - ROUTE_M) <= 0.1 and abs(man["route"]["length_m"] - route["length_m"]) < 1e-9,
            {"from_manifest_waypoints_m": round(length, 3), "manifest_length_m": man["route"]["length_m"], "route_json_m": route["length_m"]}, f"{ROUTE_M} m within 0.1 m",
            "route.json from tools/gen_campus.py --route-json")
    rep.add("route waypoints are the generator's", [list(q) for q in wp] == [[float(x), float(y)] for x, y in route["waypoints"]], len(wp), len(route["waypoints"]), "route.json")
    zc = [float(zmm[int((y1 - y) / res), int((x - x0) / res)]) / 1000 for x, y in wp]
    rep.add("route waypoint heights are the generator's level grid", [q["u"] for q in man["route"]["waypoints"]] == [round(z, 3) for z in zc], [q["u"] for q in man["route"]["waypoints"]], zc, "levels.npz z_mm")
    summary["route"] = {"length_m": round(length, 3), "waypoints": len(wp)}

    # ---- cart.json -------------------------------------------------------------------------------------------------------
    p = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    bad_cart = jsonutility_problems(cart)
    rep.add("cart.json: objects and flat arrays only (JsonUtility)", not bad_cart, len(bad_cart), 0, "cart.json", bad_cart[:10])
    s = p["sensors"]
    same = (cart["envelope"] == p["envelope"] and cart["mass_budget"] == p["mass_budget"] and cart["mass"]["body"] == p["body"]["mass"]
            and cart["wheel"]["radius"] == p["wheel"]["radius"] and cart["drivetrain"]["track_width"] == p["drivetrain"]["track_width"]
            and all(cart["drivetrain"][k] == p["drivetrain"][k] for k in ("max_speed", "service_speed", "max_accel", "max_decel"))
            and all(cart["sensors"]["camera"][k] == s["camera"][k] for k in ("pose", "rate", "width", "height", "hfov_deg"))
            and all(cart["sensors"]["lidar"][k] == s["lidar"][k] for k in ("pose", "fov_deg", "rate", "samples", "range_min", "range_max"))
            and all(cart["sensors"]["lidar3d"][k] == s["lidar3d"][k] for k in ("pose", "elevation_min_deg", "spokes_per_s", "rev_per_s", "points_per_s", "range_min", "range_max"))
            # what the Unity cart's physical drive reads (CartAgent, CartRunningGear): tyres, casters, motor, body
            and all(cart["wheel"][k] == p["wheel"][k] for k in ("radius", "width", "mass", "friction"))
            and all(cart["caster"][k] == p["caster"][k] for k in ("pin_x", "pin_y", "radius", "width", "trail", "wheel_mass", "fork_mass", "friction"))
            and cart["drivetrain"]["motor"] == p["drivetrain"]["motor"] and cart.get("body") == p["body"]
            and cart["footprint"] == p["footprint"] and cart.get("anti_tip") == p.get("anti_tip"))
    rep.add("cart.json repeats params/cart.yaml (envelope, mass, wheel, caster, track, speeds, motor, body, footprint, anti-tip wheels, camera, lidar, lidar3d)", same,
            {"envelope": cart["envelope"], "track_width": cart["drivetrain"]["track_width"], "wheel_radius": cart["wheel"]["radius"], "max_speed": cart["drivetrain"]["max_speed"]},
            "equal to the YAML", "params/cart.yaml")

    private = private_interiors_problems()
    rep.add("no private interiors file or floor plan sheet number in git (D-026, D-027)", not private, len(private), 0,
            "git ls-files --cached --others --exclude-standard", private[:20])

    return {"passed": not rep.failed, "simulation_only": True, "checked": {"dir": str(dirp), "reference": "tools/gen_campus.py outputs",
            "manifest_generated": man.get("generated"), "source_commit": man.get("source_commit")},
            "failed": [r["check"] for r in rep.failed], "summary": summary, "checks": rep.rows}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", default=str(DEFAULT_DIR), help="folder with campus.glb, campus_manifest.json, cart.json")
    ap.add_argument("--from", dest="work", default=None, help="folder of a finished tools/gen_campus.py run; default: run it now")
    ap.add_argument("--json", default=None, help="write the result here")
    ap.add_argument("--private-only", action="store_true", help="only check that no private interiors data is in git (seconds)")
    a = ap.parse_args()
    if a.private_only:
        private = private_interiors_problems()
        print(json.dumps({"passed": not private, "private_interiors_problems": private}, indent=1))
        if private:
            raise SystemExit(1)
        return
    tmp = None
    if a.work:
        work = Path(a.work)
    else:
        tmp = tempfile.TemporaryDirectory(prefix="unity_export_check_")
        work = Path(tmp.name)
        r = subprocess.run(gen_args(work), capture_output=True, text=True)
        if r.returncode != 0:
            sys.stderr.write(r.stdout + r.stderr)
            raise SystemExit("tools/gen_campus.py failed")
    res = check(Path(a.dir), work)
    if a.json:
        Path(a.json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.json).write_text(json.dumps(res, indent=1, default=float) + "\n")
    s = res["summary"]
    print(json.dumps({"passed": res["passed"], "checks": len(res["checks"]), "failed": res["failed"], "glb_mb": s["glb_mb"],
                      "triangles": s.get("triangles"), "buildings_worst": s.get("buildings_worst"),
                      "doors": {k: v for k, v in s.get("doors", {}).items() if k != "rows"}, "levels": s.get("levels"), "route": s.get("route")},
                     indent=1, default=float))
    if tmp:
        tmp.cleanup()
    if not res["passed"]:
        print("\nUNITY EXPORT CHECK FAILED:", file=sys.stderr)
        for r in res["checks"]:
            if not r["passed"]:
                print(f"  FAIL {r['check']}: got {json.dumps(r['value'], default=float)[:300]}, expected {json.dumps(r['expected'], default=float)[:200]}"
                      + (f" | {json.dumps(r['detail'], default=float)[:400]}" if r.get("detail") else ""), file=sys.stderr)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
