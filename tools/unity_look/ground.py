#!/usr/bin/env python3
"""The ground layer of the campus for Unity 6 and the web viewer: lawns, walks, plazas, roads, car parks, curbs
with a chamfered top edge, curb ramps with their tactile warning strips, road paint, trees and grass tufts.

    python tools/unity_look/ground.py --from /tmp/ue --truth unity/com.pnw.campus-sim/Campus --out unity/com.pnw.campus-sim/Campus

writes `campus_ground.glb` and `campus_ground_manifest.json` (the contract: docs/unity/layers.md). Needs numpy,
Pillow, PyYAML, matplotlib's contourpy, pygltflib and shapely >= 2.1 (`pip install "shapely>=2.1" pygltflib`).

Where things are comes from the measured data, never from how they look:
  * raised ground (walks and lawns, 0.15 m) and its curb line: the generator's own collision mesh
    (`--from`/models/pnw_ground/meshes/collision.obj, the same surface as the truth layer's Collision group);
  * the lawn's own surface (turf, 1.5 cm above the walks): the generator's turf mesh and turf.npz;
  * curb ramps and the place of their warning strips: the generator's ramps (truth.json `ground.ramps`), slope
    1:12, strip 0.61 m deep from 5 cm above the foot, as tools/campus_ground.py builds them;
  * street edges with no curb: the generator's grades (truth.json `ground.grades`, from `ground.kerbs`), built
    like a ramp as long as the edge, lawn on top and no warning strip;
  * which raised ground is pavement and which is lawn: the generator's surface maps (`*_surface.png`, written
    by tools/campus_paint.py from the 2023 photo and OpenStreetMap; 7.5 cm along the route, 25 cm elsewhere);
  * concrete pads at road level: worlds_src/pnw_hammond_extra.yaml site patches of that material;
  * walks of brick pavers: worlds_src/pnw_hammond_extra.yaml `ground.pavers` (a walk's name; the kind was seen,
    the bond is a guess), drawn in the plazas' node with their own material, and brick rings laid into a plaza
    (`markings` of kind paver_ring);
  * which streets are jointed concrete: CONCRETE_STREETS below (tools/campus_lidar.py's list and Ontario Avenue),
    drawn in the roads' node with their own material; every other car surface is asphalt;
  * lawn at road level: worlds_src/pnw_hammond_extra.yaml `ground.lawn_at_road_level`;
  * car parks: OpenStreetMap's parking areas (worlds_src/pnw_hammond_osm.json);
  * painted lines: the yellow walking lane (`markings` in pnw_hammond_extra.yaml), a crosswalk wherever an
    OpenStreetMap crossing runs over a car surface (route graph, kind "crossing"), parking-stall lines in every
    car park and 173rd Street's lane lines, centre line and stop bars where the 2023 15 cm photos (worlds_src/
    indiana, CC0) show them: their places only, drawn new;
  * accessible-bay symbols, straight arrows and hatched areas in the car parks: worlds_src/indiana/
    paint_marks_2023.json, read off the 2023 15 cm photo by `--read-marks` and looked at (`markings` kind
    photo_marks lists what was not paint), plus hand-read `markings` (kinds accessible_bay, arrow, hatch: 173rd
    Street's painted medians); places, directions and sizes only, the wheelchair figure and arrows are our own
    drawing, the blue a colour chosen (the winter photo's paint is too pale to read it);
  * yellow kerbs: where the same photo shows yellow paint on the curb line (yellow_kerbs), the curb's face,
    chamfer and top in a yellow concrete material;
  * trees: the generator's trunks (lidar positions and heights, trunk thickness estimated) and crown radii
    (worlds_src/pnw_hammond_trees.json);
  * under buildings: the truth manifest's footprints (the buildings layer's outlines), less courtyards and open
    ground floors, are a plain concrete slab-on-grade, one node a building (`ground_slab_<building id>`), never
    lawn; lawn under an open ground floor is concrete too (`ground_slab_open_floors`).
Every look is new and procedural (tools/unity_look/ground_textures.py). Nothing here gets a collider: ground,
curb and trunk colliders stay the truth layer's. Heights: car surfaces 0 m, walks and curb tops 0.15 m, the lawn
one surface at 0.1575 m (7.5 mm from both the turf at 0.165 m and the walk level it has within 1 m of curbs),
ramps on the collision's 1:12 planes; the check is tests/unity_look_ground_check.py. Simulation only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import shapely
import yaml
from PIL import Image
from shapely import affinity
from shapely.geometry import LineString, MultiLineString, Polygon, box

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / "worlds_src"
sys.path.insert(0, str(HERE))
import ground_textures as gt  # noqa: E402

sys.path.insert(0, str(HERE.parent))
import campus_ground as cg  # noqa: E402
import campus_paint  # noqa: E402

GX0, GY1, GRES, GW, GH = cg.X0, cg.Y1, cg.RES, cg.W, cg.H     # the generator's ground grid (tools/campus_ground.py)
BOX = (GX0, GY1 - GH * GRES, GX0 + GW * GRES, GY1)           # e0, n0, e1, n1 of the generated ground
PLANE = (-500.0, -700.0, 500.0, 700.0)                         # the world's ground plane (campus.sdf model "ground")
ROUTE_MAP = (-150.0, -335.0, -30.0, 35.0)                      # where the 7.5 cm surface map is (tools/campus_surface.py)
CURB_TOP_W = 0.15            # m, the curb's own top (a 6 in curb); the rest of the generator's 0.4 m band is walk
CHAMFER = 0.008              # m, the 45 degree chamfer on the curb's top edge (visual only, within the 0.01 m rule)
PAINT_LIFT = 0.002           # m, paint above the asphalt (cut out of the asphalt, so nothing is coplanar)
STRIP_LIFT = 0.002           # m, the warning strip above the ramp
SLAB_DOWN = 0.006           # m: a building's slab under walk level, so that it and the building's own floor do not flicker
SIMPLIFY = 0.008            # m: the raised ground's outline (the curb line) kept within this of the collision's
LAWN_CELL, LAWN_FINE = 8.0, 4.0  # m, lawn split into cells so vertex colours can carry patches and tree shade
ROAD_CELL = 8.0
WIDTHS = {"footway": 2.0, "sidewalk": 1.8, "crossing": 2.5, "pedestrian": 4.0, "traffic_island": 2.0}


def log(*a):
    print(f"[ground {time.strftime('%H:%M:%S')}]", *a, flush=True)


# ---- inputs ----------------------------------------------------------------------------------------------

def load_obj(path: Path):
    """Vertices (n, 3) and triangles (m, 3) and each triangle's normal index, from the generator's OBJ files."""
    V, F, N = [], [], []
    with open(path) as fh:
        for line in fh:
            if line.startswith("v "):
                V.append(line.split()[1:4])
            elif line.startswith("f "):
                p = [q.split("/") for q in line.split()[1:4]]
                F.append([int(q[0]) - 1 for q in p])
                N.append(int(p[0][2]) - 1 if len(p[0]) > 2 and p[0][2] else -1)
    return np.array(V, float), np.array(F, int), np.array(N, int)


class Inputs:
    def __init__(self, src: Path, truth_dir: Path):
        self.src, self.truth_dir = src, truth_dir
        self.truth = json.loads((src / "truth.json").read_text())
        self.route = json.loads((src / "route.json").read_text())
        self.graph = json.loads((src / "g.geojson").read_text())
        self.extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
        self.osm = json.loads((SRC / "pnw_hammond_osm.json").read_text())
        self.tree_rows = cg.tree_rows(self.extra)    # the lidar's trees with ground.tree_edits applied
        self.manifest = json.loads((truth_dir / "campus_manifest.json").read_text())
        mdir = src / "models" / "pnw_ground"
        self.col = load_obj(mdir / "meshes" / "collision.obj")
        self.turf_obj = load_obj(mdir / "meshes" / "turf.obj")
        self.trunk_obj = load_obj(mdir / "meshes" / "trunks.obj")
        t = np.load(mdir / "turf.npz")
        self.turf_cells = t["cells"].astype(bool)
        assert (float(t["x0"]), float(t["y1"]), float(t["res"])) == (GX0, GY1, GRES)
        self.curb = float(self.truth["ground"]["curb_height_m"])
        self.ramps = self.truth["ground"]["ramps"]
        self.grades = self.truth["ground"].get("grades", [])      # flush street edges: sloping lawn, no strip
        meta = json.loads((SRC / "indiana" / "meta.json").read_text())
        kx, ky = math.cos(math.radians(meta["lat0"])) * 111320, 110574
        self.maps = {}
        for key, name in (("route_img", "route_surface.png"), ("img", "aerial_surface.png")):
            e = campus_paint.aerial_ext(meta) if key == "img" else meta[key]["ext"]
            ext = ((e["xmin"] - meta["lon0"]) * kx, (e["ymin"] - meta["lat0"]) * ky,
                   (e["xmax"] - meta["lon0"]) * kx, (e["ymax"] - meta["lat0"]) * ky)
            self.maps[key] = (np.asarray(Image.open(mdir / "materials" / "textures" / name)), ext)
        V, F, _ = self.turf_obj
        self.turf_u = float(np.median(V[:, 2]))


# ---- geometry helpers ------------------------------------------------------------------------------------

def tri_geom(geom):
    """Constrained Delaunay triangles of a (multi)polygon: (k, 3, 2) array, counter-clockwise seen from above."""
    if geom is None or geom.is_empty:
        return np.zeros((0, 3, 2))
    parts = [g for g in shapely.get_parts(geom) if g.geom_type == "Polygon" and g.area > 1e-8]
    if not parts:
        return np.zeros((0, 3, 2))
    tris = shapely.get_parts(shapely.constrained_delaunay_triangles(np.array(parts, dtype=object)))
    tris = tris[shapely.area(tris) > 1e-9]
    if not len(tris):
        return np.zeros((0, 3, 2))
    T = shapely.get_coordinates(tris).reshape(-1, 4, 2)[:, :3]
    a = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 2, 0] - T[:, 0, 0]) * (T[:, 1, 1] - T[:, 0, 1])
    T[a < 0] = T[a < 0][:, ::-1]
    # slivers less than 0.2 mm high: invisible, and float32 cannot tell which way they face
    longest = np.max([np.linalg.norm(T[:, i] - T[:, j], axis=1) for i, j in ((0, 1), (1, 2), (2, 0))], axis=0)
    return T[np.abs(a) / np.maximum(longest, 1e-12) > 2e-4]


def polys(geom):
    return [g for g in shapely.get_parts(geom) if g.geom_type == "Polygon" and not g.is_empty] if geom is not None else []


def clean(geom, min_area=0.02):
    """Valid polygons only, slivers under min_area m2 dropped."""
    geom = shapely.make_valid(geom)
    keep = [g for g in shapely.get_parts(geom) if g.geom_type == "Polygon" and g.area >= min_area]
    if geom.geom_type == "GeometryCollection":
        for g in shapely.get_parts(geom):
            if g.geom_type == "MultiPolygon":
                keep += [p for p in g.geoms if p.area >= min_area]
    return shapely.union_all(keep) if keep else Polygon()


def cells(geom, size, fine=None, fine_size=None):
    """geom cut into a grid of size-metre cells (and fine_size cells where `fine` covers): a list of pieces."""
    if geom.is_empty:
        return []
    out = []
    e0, n0, e1, n1 = geom.bounds
    block = 64.0
    for be in np.arange(math.floor(e0 / block) * block, e1, block):
        for bn in np.arange(math.floor(n0 / block) * block, n1, block):
            piece = shapely.intersection(geom, box(be, bn, be + block, bn + block))
            if piece.is_empty or piece.area < 1e-6:
                continue
            fine_here = shapely.intersection(fine, box(be, bn, be + block, bn + block)) if fine is not None else None
            grid = []
            for ce in np.arange(be, be + block, size):
                for cn in np.arange(bn, bn + block, size):
                    c = box(ce, cn, ce + size, cn + size)
                    if fine_here is not None and not fine_here.is_empty and fine_here.intersects(c):
                        for fe in np.arange(ce, ce + size, fine_size):
                            for fn in np.arange(cn, cn + size, fine_size):
                                grid.append(box(fe, fn, fe + fine_size, fn + fine_size))
                    else:
                        grid.append(c)
            grid = np.array(grid, dtype=object)
            hit = grid[shapely.intersects(piece, grid)]
            if not len(hit):
                continue
            got = shapely.intersection(piece, hit)
            out += [g for g in got if not g.is_empty and g.area > 1e-6]
    return out


# ---- regions ---------------------------------------------------------------------------------------------

def raised_region(inp: Inputs):
    """The raised ground's tops (walks, lawns, landings) as the collision mesh has them: the flat up-facing
    polygons at the curb height of collision.obj (rebuilt from its triangle fans)."""
    V, F, N = inp.col
    T = V[F]
    g = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    up = g[:, 2] > 0.5 * np.linalg.norm(g, axis=1)
    flat = up & (np.abs(T[:, :, 2] - inp.curb).max(1) < 1e-6)
    groups = {}
    for i in np.nonzero(flat)[0]:
        groups.setdefault(N[i], []).append(i)
    pieces = []
    for ii in groups.values():
        vs = F[ii].ravel()
        pieces.append(Polygon(V[vs.min():vs.max() + 1, :2]))
    R = shapely.union_all(shapely.make_valid(np.array(pieces, dtype=object)))
    return clean(R, 1e-4)


def ramp_geoms(inp: Inputs):
    """Per ramp: (sloped quad, landing quad, warning strip quad, frame) in campus metres. The grades (flush
    street edges) come after the ramps, as the generator lists them (`Ground.slopes`), with no strip."""
    out = []
    for rp in list(inp.ramps) + list(inp.grades):
        grade = rp.get("kind") == "flush_edge"
        (bx, by), (ux, uy), L = rp["bottom"], rp["uphill"], rp["length_m"]
        ws, wr = rp["surface_width_m"], rp["width_m"]
        nx, ny = -uy, ux
        tx, ty = bx + ux * L, by + uy * L
        quad = Polygon([(bx - nx * ws / 2, by - ny * ws / 2), (tx - nx * ws / 2, ty - ny * ws / 2),
                        (tx + nx * ws / 2, ty + ny * ws / 2), (bx + nx * ws / 2, by + ny * ws / 2)])
        lx, ly = tx + ux * 0.8, ty + uy * 0.8
        landing = Polygon([(tx - nx * ws / 2, ty - ny * ws / 2), (lx - nx * ws / 2, ly - ny * ws / 2),
                           (lx + nx * ws / 2, ly + ny * ws / 2), (tx + nx * ws / 2, ty + ny * ws / 2)])
        hw = (wr - 0.6) / 2
        d0, d1 = 0.05, 0.05 + float(inp.extra["ground"].get("warning_strip_depth_m", 0.61))
        strip = Polygon([(bx + ux * d0 - nx * hw, by + uy * d0 - ny * hw), (bx + ux * d1 - nx * hw, by + uy * d1 - ny * hw),
                         (bx + ux * d1 + nx * hw, by + uy * d1 + ny * hw), (bx + ux * d0 + nx * hw, by + uy * d0 + ny * hw)])
        out.append({"quad": quad, "landing": landing, "strip": Polygon() if grade else strip, "b": (bx, by), "u": (ux, uy),
                    "L": L, "kind": rp.get("kind"), "grade": grade})
    return out


def vectorize(mask: np.ndarray, ext, tol: float, min_area: float):
    """A pixel mask (row 0 north) as simplified polygons in campus metres."""
    import contourpy
    from PIL import ImageFilter
    H, W = mask.shape
    e0, n0, e1, n1 = ext
    mx, my = (e1 - e0) / W, (n1 - n0) / H
    # smoothed a little first, so a straight edge drawn as a pixel staircase comes back as one straight line
    soft = Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.9))
    z = np.pad(np.asarray(soft, np.float32)[::-1] / 255.0, 1)   # row 0 south now, padded so rings close
    gen = contourpy.contour_generator(z=z, fill_type=contourpy.FillType.OuterOffset)
    pts_list, offs_list = gen.filled(0.5, 2.0)
    out = []
    for pts, offs in zip(pts_list, offs_list):
        rings = []
        for a, b in zip(offs[:-1], offs[1:]):
            r = pts[a:b] - 1.0                                   # undo the padding: (col, row) of pixel centres
            rings.append(np.c_[e0 + (r[:, 0] + 0.5) * mx, n0 + (r[:, 1] + 0.5) * my])
        if len(rings[0]) < 4:
            continue
        p = Polygon(rings[0], [h for h in rings[1:] if len(h) >= 4])
        p = shapely.make_valid(p.simplify(tol, preserve_topology=True))
        for q in shapely.get_parts(p):
            if q.geom_type == "Polygon" and q.area >= min_area:
                out.append(q)
    return shapely.union_all(out) if out else Polygon()


def surface_class(inp: Inputs, value: int):
    """Where the generator's surface maps say `value` (80 pavement, 240 paving at road level)."""
    sharp, ext_s = inp.maps["route_img"]
    coarse, ext_c = inp.maps["img"]
    rb = box(*ROUTE_MAP)
    a = vectorize(sharp == value, ext_s, 0.04, 0.05)
    b = vectorize(coarse == value, ext_c, 0.10, 0.2)
    return clean(shapely.union(shapely.intersection(a, rb), shapely.difference(b, rb)), 0.05)


def turf_region(inp: Inputs):
    """The turf cells as rectangles (rows merged), then one region."""
    m = inp.turf_cells
    rects, open_ = [], {}
    for r in range(m.shape[0] + 1):
        runs = set()
        if r < m.shape[0]:
            d = np.diff(np.r_[0, m[r].astype(np.int8), 0])
            runs = set(zip(np.nonzero(d == 1)[0].tolist(), np.nonzero(d == -1)[0].tolist()))
        for k in list(open_):
            if k not in runs:
                r0 = open_.pop(k)
                rects.append(box(GX0 + k[0] * GRES, GY1 - r * GRES, GX0 + k[1] * GRES, GY1 - r0 * GRES))
        for k in runs:
            open_.setdefault(k, r)
    return shapely.union_all(np.array(rects, dtype=object))


def walk_segments(inp: Inputs):
    """Straight runs of the route graph's walkway lines, one direction each: (a, b, width, kind, name)."""
    segs = []
    for f in inp.graph["features"]:
        if f["geometry"]["type"] != "MultiLineString":
            continue
        p = f["properties"]
        if p["startid"] > p["endid"] or p["metadata"].get("indoor"):
            continue
        kind = p["metadata"].get("kind") or "footway"
        w = WIDTHS.get(kind, 2.0)
        for line in f["geometry"]["coordinates"]:
            for a, b in zip(line[:-1], line[1:]):
                if math.dist(a, b) > 0.3:
                    segs.append((tuple(a), tuple(b), w, kind, p["metadata"].get("name")))
    return segs


def build_regions(inp: Inputs):
    t0 = time.time()
    R0 = raised_region(inp)
    R = clean(R0.simplify(SIMPLIFY, preserve_topology=True), 1e-4) if SIMPLIFY else R0
    log(f"raised ground: {R.area:.0f} m2, outline points {shapely.get_num_coordinates(R0)} -> {shapely.get_num_coordinates(R)}")
    BOXG = box(*BOX)
    ramps = ramp_geoms(inp)
    ramp_pieces, taken = [], Polygon()
    for rp in ramps:
        piece = clean(shapely.difference(shapely.union(rp["quad"], rp["landing"]), shapely.union(R, taken)), 1e-9)
        strip = clean(shapely.intersection(rp["strip"], piece), 1e-9)
        rp["surface"] = clean(shapely.difference(piece, strip), 1e-9)
        rp["strip_v"] = strip
        taken = shapely.union(taken, piece)
        ramp_pieces.append(piece)
    RAMPS = shapely.union_all(np.array(ramp_pieces, dtype=object))
    CAR = clean(shapely.difference(BOXG, shapely.union(R, RAMPS)), 1e-4)
    log(f"ramps {len(ramps)}: {RAMPS.area:.1f} m2; car surfaces {CAR.area:.0f} m2")

    # curb faces: the raised ground's outline wherever a face shows (against a car surface, or beside a ramp
    # below its top), not along the edge of the generated ground
    inner = box(BOX[0] + 1e-3, BOX[1] + 1e-3, BOX[2] - 1e-3, BOX[3] - 1e-3)
    lines = shapely.intersection(R.boundary, inner)
    segs = []
    for ln in shapely.get_parts(shapely.line_merge(lines) if lines.geom_type != "LineString" else lines):
        c = np.asarray(ln.coords)
        segs += list(zip(c[:-1], c[1:]))
    segs = np.array([(a[0], a[1], b[0], b[1]) for a, b in segs if math.dist(a, b) > 1e-4])
    mid = (segs[:, :2] + segs[:, 2:]) / 2
    d = segs[:, 2:] - segs[:, :2]
    L = np.linalg.norm(d, axis=1)
    nrm = np.c_[d[:, 1], -d[:, 0]] / L[:, None]                 # right-hand normal of a -> b
    shapely.prepare(R)
    right_in = shapely.contains_xy(R, mid[:, 0] + nrm[:, 0] * 0.02, mid[:, 1] + nrm[:, 1] * 0.02)
    nrm[right_in] *= -1                                          # now pointing from the raised ground outwards
    out_pt = mid + nrm * 0.05
    rz = ramp_height_at(ramps, out_pt, inp.curb)                 # height of a ramp just outside, nan if none
    visible = ~(np.isfinite(rz) & (rz > inp.curb - 0.01))
    faces = segs[visible]
    face_n = nrm[visible]
    log(f"curb faces: {len(faces)} segments, {L[visible].sum():.0f} m (dropped {np.sum(~visible)} at ramp tops)")
    FL = MultiLineString([[(a, b), (c, e)] for a, b, c, e in faces])
    CHAMF = clean(shapely.intersection(R, FL.buffer(CHAMFER, cap_style="flat", join_style="mitre")), 1e-7)
    BAND = clean(shapely.intersection(R, FL.buffer(CURB_TOP_W, cap_style="flat", join_style="mitre")), 1e-5)
    CURB_TOP = clean(shapely.difference(BAND, CHAMF), 1e-5)

    TURF = turf_region(inp)
    PAV = surface_class(inp, 80)
    log(f"turf {TURF.area:.0f} m2; pavement on the surface maps {PAV.area:.0f} m2  ({time.time() - t0:.1f} s)")
    rest = clean(shapely.difference(R, BAND), 1e-4)
    # the generator's painter puts a 0.4 m concrete band along every car surface (tools/campus_paint.py KERB),
    # except where a site patch is grass; the maps draw it one or two pixels wide, which vectorising can lose
    grass = [Polygon(sp["pts"]) for sp in inp.extra.get("site_patches", []) if sp.get("material", "grass") == "grass"]
    kerb = shapely.intersection(R, shapely.line_merge(FL).buffer(0.4, cap_style="flat", join_style="mitre"))
    if grass:
        kerb = shapely.difference(kerb, shapely.union_all(grass))
    PAV = shapely.union(PAV, kerb)
    # walks where the maps say pavement, but never on the generator's turf (its lawn collision): where the two
    # rasters disagree by a few centimetres, the turf wins
    WALK_ALL = clean(shapely.difference(shapely.intersection(rest, PAV), TURF), 0.02)
    LAWN = clean(shapely.difference(rest, WALK_ALL), 0.02)
    # lawn thinner than 10 cm is where the map's pavement edge and the curb line miss each other by a few
    # centimetres: it goes to the walk (never onto turf)
    thin = clean(shapely.difference(LAWN, LAWN.buffer(-0.05, join_style="mitre").buffer(0.05, join_style="mitre")), 0.0)
    thin = clean(shapely.difference(thin, TURF), 0.0)
    if not thin.is_empty:
        WALK_ALL = clean(shapely.union(WALK_ALL, thin), 0.02)
        LAWN = clean(shapely.difference(rest, WALK_ALL), 0.02)
    # slivers dropped by `clean` would leave holes: give whatever is left of `rest` to the lawn
    left = shapely.difference(rest, shapely.union(WALK_ALL, LAWN))
    if left.area > 0:
        LAWN = clean(shapely.union(LAWN, left), 0.0)
    # buildings stand on a concrete slab, not on lawn: the ground inside each footprint is the building's own slab
    # (one node a building, so the interiors layer can hide it), cut out of the lawn and the walks. Courtyards are
    # open to the sky and keep their ground; open ground floors (outdoors under the building) keep their walks and
    # get a slab only where the lawn was. Footprints are the truth manifest's, the outlines the buildings layer uses.
    SLABS, taken = {}, Polygon()
    OPEN_ALL = Polygon()
    for b in inp.manifest["buildings"]:
        fp = shapely.make_valid(Polygon([(p["e"], p["n"]) for p in b["footprint"]]))
        court = [shapely.make_valid(Polygon([(p["e"], p["n"]) for p in c["outline"]])) for c in b.get("courtyards") or []]
        opens = [shapely.make_valid(Polygon([(p["e"], p["n"]) for p in o["outline"]])) for o in b.get("open_ground_floor") or []]
        fp = clean(shapely.difference(fp, shapely.union_all(court)), 1e-6) if court else fp
        if opens:
            o = clean(shapely.intersection(fp, shapely.union_all(opens)), 1e-6)
            OPEN_ALL = shapely.union(OPEN_ALL, o)
            fp = clean(shapely.difference(fp, o), 1e-6)
        low = [shapely.make_valid(Polygon([(p["e"], p["n"]) for p in o["outline"]])) for o in b.get("low_parts") or []]
        fp = clean(shapely.union_all([fp] + low), 1e-6) if low else fp      # low parts joined outside the outline
        fp = clean(shapely.difference(fp, taken), 1e-6)       # abutting outlines: the first building keeps the overlap
        taken = shapely.union(taken, fp)
        SLABS[b["id"]] = fp
    ENCL = taken
    OPEN_SLAB = clean(shapely.intersection(LAWN, shapely.difference(OPEN_ALL, ENCL)), 1e-6)
    ground = shapely.union(LAWN, WALK_ALL)
    SLABS = {bid: clean(shapely.intersection(ground, fp), 1e-6) for bid, fp in SLABS.items()}
    SLABS = {bid: s for bid, s in SLABS.items() if not s.is_empty}
    LAWN = clean(shapely.difference(LAWN, shapely.union(ENCL, OPEN_SLAB)), 1e-6)
    WALK_ALL = clean(shapely.difference(WALK_ALL, ENCL), 1e-6)
    # scraps of lawn no mower ever sees: a detached piece under 2 m2 with paving along more than half its edge, and a
    # strip under 0.2 m wide between paving and a building (24 Dec 2026: Student Union's south doors opened onto one)
    near = WALK_ALL.buffer(0.02)
    shapely.prepare(near)
    trunks = shapely.multipoints([(r[0], r[1]) for r in inp.tree_rows])       # (a tree in a paved place keeps its pit)
    bits = [q for q in shapely.get_parts(LAWN) if q.area < 2.0 and q.distance(trunks) > 0.5 and q.boundary.intersection(near).length > 0.5 * q.length]
    thin = shapely.difference(LAWN.intersection(ENCL.buffer(0.25)), LAWN.buffer(-0.1).buffer(0.101))
    walls_ = ENCL.buffer(0.02)
    thin = [q for q in shapely.get_parts(thin) if q.area > 0.005 and q.intersects(near) and q.intersects(walls_)]
    if bits or thin:
        scraps = shapely.union_all([q.buffer(0.002) for q in bits + thin]).intersection(LAWN)
        LAWN = clean(shapely.difference(LAWN, scraps), 1e-6)
        WALK_ALL = clean(shapely.difference(shapely.union(WALK_ALL, scraps.buffer(0.001)), shapely.union_all([ENCL, LAWN, CAR])), 1e-6)
        log(f"scraps of lawn in paving, paved: {len(bits)} pieces, {len(thin)} strips, {scraps.area:.1f} m2")
    log(f"building slabs: {len(SLABS)} buildings, {sum(s.area for s in SLABS.values()):.0f} m2; "
        f"lawn under open ground floors {OPEN_SLAB.area:.1f} m2")
    pads_src = [Polygon(sp["pts"]) for sp in inp.extra.get("site_patches", []) if sp.get("material") == "concrete_at_road_level"]
    PADS = clean(shapely.intersection(CAR, shapely.union_all(pads_src)), 0.05) if pads_src else Polygon()
    low_src = [Polygon(lp["pts"]) for lp in inp.extra["ground"].get("lawn_at_road_level") or []]
    LOWL = clean(shapely.intersection(shapely.difference(CAR, PADS), shapely.union_all(low_src)), 0.05) if low_src else Polygon()
    ASPH = clean(shapely.difference(CAR, shapely.union(PADS, LOWL)), 1e-4)
    PARK = shapely.union_all([shapely.make_valid(Polygon(p)) for p in inp.osm["parking"]])
    log(f"walk {WALK_ALL.area:.0f} m2, lawn {LAWN.area:.0f} m2 (+ turf), pads {PADS.area:.0f} m2  ({time.time() - t0:.1f} s)")
    return {"R": R, "R0": R0, "BOX": BOXG, "ramps": ramps, "CAR": CAR, "ASPH": ASPH, "PADS": PADS, "LOWL": LOWL, "PARK": PARK,
            "faces": faces, "face_n": face_n, "CHAMF": CHAMF, "CURB_TOP": CURB_TOP, "TURF": TURF, "PAV": PAV,
            "WALK_ALL": WALK_ALL, "LAWN": LAWN, "SLABS": SLABS, "OPEN_SLAB": OPEN_SLAB}


def ramp_height_at(ramps, pts, curb):
    """Height of the ramp surface (or landing) under each point, nan where no ramp is."""
    out = np.full(len(pts), np.nan)
    for rp in ramps:
        poly = shapely.union(rp["quad"], rp["landing"]).buffer(1e-6)
        inside = shapely.intersects_xy(poly, pts[:, 0], pts[:, 1])
        if not inside.any():
            continue
        (bx, by), (ux, uy), L = rp["b"], rp["u"], rp["L"]
        along = (pts[inside, 0] - bx) * ux + (pts[inside, 1] - by) * uy
        out[inside] = np.fmax(out[inside], np.clip(along / L, 0, 1) * curb)
    return out


# ---- meshes ----------------------------------------------------------------------------------------------

class Part:
    """Triangles in campus coordinates (e, n, u) with normals, UVs and optional vertex colours (RGBA 0..1)."""

    def __init__(self):
        self.P, self.N, self.UV, self.C = [], [], [], []

    def add(self, P, N, UV, C=None):
        P = np.asarray(P, float).reshape(-1, 3)
        if not len(P):
            return
        self.P.append(P)
        self.N.append(np.broadcast_to(np.asarray(N, float), P.shape).copy() if np.ndim(N) == 1 else np.asarray(N, float).reshape(-1, 3))
        self.UV.append(np.asarray(UV, float).reshape(-1, 2))
        self.C.append(None if C is None else np.asarray(C, float).reshape(-1, 4))

    def arrays(self):
        P = np.concatenate(self.P)
        N = np.concatenate(self.N)
        UV = np.concatenate(self.UV)
        C = None
        if any(c is not None for c in self.C):
            C = np.concatenate([c if c is not None else np.ones((len(p), 4)) for c, p in zip(self.C, self.P)])
        return P, N, UV, C

    def __len__(self):
        return sum(len(p) for p in self.P) // 3


def flat(T2, z, uv_fn, col_fn=None, normals="up", nudge=0.0):
    """(k, 3, 2) triangles at height z (a number or a function of (e, n) arrays) -> P, N, UV, C.
    normals: "up" (surfaces that tilt by millimetres at most), "faces" (each triangle's own), or a function of
    (e, n) giving one normal per corner (so neighbouring triangles share corners and weld)."""
    xy = T2.reshape(-1, 2)
    if np.isscalar(z):
        zz = np.full(len(xy), float(z))
    elif nudge:                       # height read a little inside the triangle: a corner on a step (two ramps
        c = T2.mean(1, keepdims=True)  # meeting) gets the height of its own triangle's side
        dv = c - T2
        dl = np.linalg.norm(dv, axis=2, keepdims=True)
        q = (T2 + dv * np.minimum(1.0, nudge / np.maximum(dl, 1e-12))).reshape(-1, 2)
        zz = z(q[:, 0], q[:, 1])
    else:
        zz = z(xy[:, 0], xy[:, 1])
    P = np.c_[xy, zz]
    if callable(normals):
        N = normals(xy[:, 0], xy[:, 1]).reshape(-1, 3, 3).copy()
        T = P.reshape(-1, 3, 3)
        g = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        g /= np.linalg.norm(g, axis=1, keepdims=True) + 1e-15
        wrong = (g * N.mean(1)).sum(1) < 0.2                  # a sliver at a corner: its own normal instead
        N[wrong] = g[wrong][:, None, :]
        N = N.reshape(-1, 3)
    elif normals == "faces":
        T = P.reshape(-1, 3, 3)
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-15
        N = np.repeat(n, 3, axis=0)
    else:
        N = np.array([0.0, 0.0, 1.0])
    return P, N, uv_fn(xy[:, 0], xy[:, 1]), (col_fn(xy[:, 0], xy[:, 1]) if col_fn else None)


def planar_uv(tile, angle=0.0, origin=(0.0, 0.0)):
    ca, sa = math.cos(angle), math.sin(angle)

    def f(e, n):
        de, dn = e - origin[0], n - origin[1]
        return np.c_[(de * ca + dn * sa) / tile, -(-de * sa + dn * ca) / tile]
    return f


class Tint:
    """A colour multiplier sampled from a 1 m raster over the generated ground (bilinear)."""

    def __init__(self, rgb: np.ndarray, e0: float, n1: float, res: float = 1.0):
        self.rgb, self.e0, self.n1, self.res = rgb, e0, n1, res

    def __call__(self, e, n):
        H, W, _ = self.rgb.shape
        x = np.clip((np.asarray(e) - self.e0) / self.res - 0.5, 0, W - 1.001)
        y = np.clip((self.n1 - np.asarray(n)) / self.res - 0.5, 0, H - 1.001)
        x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = (x - x0)[:, None], (y - y0)[:, None]
        c = (self.rgb[y0, x0] * (1 - fx) * (1 - fy) + self.rgb[y0, x0 + 1] * fx * (1 - fy)
             + self.rgb[y0 + 1, x0] * (1 - fx) * fy + self.rgb[y0 + 1, x0 + 1] * fx * fy)
        return np.c_[np.clip(c, 0, 1), np.ones(len(c))]


def lawn_tint(trees, seed):
    """Large patches (drier and lusher lawn, 15-80 m), and darker grass where tree crowns shade it."""
    rng = np.random.default_rng(seed)
    e0, n0, e1, n1 = PLANE
    W, H = int(e1 - e0), int(n1 - n0)
    n = 1024
    a = gt.band_noise(n, 12, 60, rng)
    b = gt.band_noise(n, 6, 30, rng)
    c = gt.band_noise(n, 40, 140, rng)
    big = np.tile(a, (2, 1))[:H, :W]
    dry = np.tile(b, (2, 1))[:H, :W]
    fine = np.tile(c, (2, 1))[:H, :W]
    shade = np.zeros((H, W))
    yy, xx = np.mgrid[0:H, 0:W]
    for x, y, h, cr in trees:
        c0, r0 = int(x - e0), int(n1 - y)
        k = int(cr * 1.6) + 2
        sl = (slice(max(0, r0 - k), min(H, r0 + k + 1)), slice(max(0, c0 - k), min(W, c0 + k + 1)))
        d2 = (xx[sl] + 0.5 + e0 - x) ** 2 + (n1 - yy[sl] - 0.5 - y) ** 2
        shade[sl] += np.exp(-d2 / (0.8 * cr) ** 2)
    shade = np.clip(shade, 0, 1.4)
    bright = 0.85 + 0.10 * big + 0.04 * fine - 0.18 * shade
    rgb = np.stack([bright * (1 + 0.07 * np.clip(dry, 0, 1)), bright * (1 + 0.02 * np.clip(dry, 0, 1)),
                    bright * (1 - 0.05 * np.clip(dry, 0, 1) + 0.04 * np.clip(shade, 0, 1))], -1)
    return Tint(np.clip(rgb, 0, 1), e0, n1)


def road_tint(seed):
    rng = np.random.default_rng(seed)
    e0, n0, e1, n1 = PLANE
    W, H = int(e1 - e0), int(n1 - n0)
    a = np.tile(gt.band_noise(1024, 10, 80, rng), (2, 1))[:H, :W]
    b = np.tile(gt.band_noise(1024, 80, 250, rng), (2, 1))[:H, :W]
    v = 0.88 + 0.10 * a + 0.04 * b
    return Tint(np.repeat(np.clip(v, 0, 1)[..., None], 3, -1), e0, n1)


def triangulate_cells(geom, size, fine=None, fine_size=None):
    out = [tri_geom(g) for g in cells(geom, size, fine, fine_size)]
    out = [t for t in out if len(t)]
    return np.concatenate(out) if out else np.zeros((0, 3, 2))


def walk_pieces(walk, segs):
    """The walk area split among the walkway lines' straight runs, so each run's panels and joints line up with
    it: [(piece, frame origin, angle, kind, walk's name)]. What no run claims comes back as the remainder."""
    order = sorted(range(len(segs)), key=lambda i: (-segs[i][2], -math.dist(segs[i][0], segs[i][1])))
    strips = []
    for i in order:
        a, b, w, kind, name = segs[i]
        L = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        nx, ny = -uy, ux
        hw, ext = w / 2 + 2.5, w / 2                            # walks are often wider than the map says
        p0 = (a[0] - ux * ext, a[1] - uy * ext)
        p1 = (b[0] + ux * ext, b[1] + uy * ext)
        strips.append((Polygon([(p0[0] - nx * hw, p0[1] - ny * hw), (p1[0] - nx * hw, p1[1] - ny * hw),
                                (p1[0] + nx * hw, p1[1] + ny * hw), (p0[0] + nx * hw, p0[1] + ny * hw)]),
                       a, math.atan2(uy, ux), kind, name))
    shapely.prepare(walk)
    tree = shapely.STRtree([s[0] for s in strips])
    out = []
    for k, (poly, a, ang, kind, name) in enumerate(strips):
        piece = shapely.intersection(walk, poly)
        if piece.is_empty or piece.area < 0.01:
            continue
        before = [j for j in tree.query(poly) if j < k]
        if before:
            piece = shapely.difference(piece, shapely.union_all([strips[j][0] for j in before]))
        piece = clean(piece, 0.005)
        if not piece.is_empty:
            out.append((piece, a, ang, kind, name))
    rest = clean(shapely.difference(walk, shapely.union_all([s[0] for s in strips])), 0.005)
    return out, rest


def paver_rings(inp: Inputs, walk):
    """The `paver_ring` markings of pnw_hammond_extra.yaml as areas on the walk: a band `band_m` wide inside a
    circle of `radius_m` and a square standing on a corner (`diamond_m` from its middle to a corner) at its
    centre. Looks only (the plaza's level and surface stay); the joints to the plaza's corners are not drawn."""
    out = []
    for mk in inp.extra.get("markings", []):
        if mk.get("kind") != "paver_ring":
            continue
        (cx, cy), r = mk["centre"], mk["radius_m"]
        c = shapely.Point(cx, cy)
        out.append(shapely.difference(c.buffer(r, 64), c.buffer(r - mk["band_m"], 64)))
        dm = mk.get("diamond_m")
        if dm:
            out.append(Polygon([(cx + dm, cy), (cx, cy + dm), (cx - dm, cy), (cx, cy - dm)]))
    if not out:
        return Polygon()
    return clean(shapely.intersection(shapely.union_all(out), walk), 0.005)


def ladder(frame_a, ang, length, width, line_w, rung_w, rung_step, edge=True):
    """Painted ladder: two lines along the frame and rungs across it (crosswalks, the yellow walking lane)."""
    ca, sa = math.cos(ang), math.sin(ang)

    def rect(u0, u1, v0, v1):
        pts = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        return Polygon([(frame_a[0] + u * ca - v * sa, frame_a[1] + u * sa + v * ca) for u, v in pts])
    out = []
    if edge:
        for s in (-1, 1):
            v = s * (width / 2 - line_w / 2)
            out.append(rect(0, length, v - line_w / 2, v + line_w / 2))
    k = 0
    while k * rung_step + rung_w <= length + 1e-6:
        u0 = k * rung_step
        out.append(rect(u0, u0 + rung_w, -width / 2, width / 2))
        k += 1
    return out


def _box1d(A, n, axis):
    """Moving mean of n pixels along one axis (edges padded by reflection)."""
    pad = [(0, 0), (0, 0)]
    pad[axis] = (n // 2, n - 1 - n // 2)
    c = np.cumsum(np.pad(A, pad, mode="reflect"), axis=axis, dtype=float)
    c = np.concatenate([np.zeros_like(np.take(c, [0], axis=axis)), c], axis=axis)
    return (np.take(c, np.arange(n, c.shape[axis]), axis=axis) - np.take(c, np.arange(0, c.shape[axis] - n), axis=axis)) / n


def _runs(v):
    idx = np.flatnonzero(np.diff(np.r_[0, v.astype(np.int8), 0]))
    return list(zip(idx[::2], idx[1::2] - 1))


def _photo(meta: dict, key: str, box=None):
    """An IndianaMap 2023 photo of worlds_src/indiana (meta.json `key`), or the part of it over box (x0, y0, x1, y1):
    (RGB as float, x0, y1, metres per pixel east, north)."""
    Image.MAX_IMAGE_PIXELS = None
    kx, ky = math.cos(math.radians(meta["lat0"])) * 111320, 110574
    r = meta[key]
    e = r["ext"]
    x0, x1 = (e["xmin"] - meta["lon0"]) * kx, (e["xmax"] - meta["lon0"]) * kx
    y0, y1 = (e["ymin"] - meta["lat0"]) * ky, (e["ymax"] - meta["lat0"]) * ky
    im = Image.open(SRC / "indiana" / r["file"])
    mx, my = (x1 - x0) / im.width, (y1 - y0) / im.height
    if box is not None:
        c0, c1 = max(0, int((box[0] - x0) / mx)), min(im.width, int((box[2] - x0) / mx) + 1)
        r0, r1 = max(0, int((y1 - box[3]) / my)), min(im.height, int((y1 - box[1]) / my) + 1)
        im = im.crop((c0, r0, c1, r1))
        x0, y1 = x0 + c0 * mx, y1 - r0 * my
    return np.asarray(im.convert("RGB")).astype(float), x0, y1, mx, my


def stall_lines(inp: Inputs, reg):
    """Painted parking-stall lines where the 2023 15 cm photo shows them: along the route from its own crop
    (route_ortho_2023_15cm.jpg, x -150 to -30, y -335 to 35), in every other car park from the photo of the whole
    campus (campus_ortho_2023_15cm.jpg, since 17 Dec). Positions only are read from the photo; what is drawn is a
    clean 0.10 m line, white or yellow as the photo's paint (outside the route: a car park's lines together,
    YELLOW_LOT). Returns (white polygons, yellow polygons, count)."""
    meta = json.loads((SRC / "indiana" / "meta.json").read_text())
    park = shapely.intersection(reg["ASPH"], reg["PARK"]).buffer(-0.3)
    ph, x0, y1, mx, my = _photo(meta, "route_img")
    route_box = box(x0, y1 - ph.shape[0] * my, x0 + ph.shape[1] * mx, y1)
    white, yellow, n = _stall_lines_in(ph, x0, y1, mx, my, shapely.intersection(park, route_box))
    if "campus_img_15cm" in meta:
        for g in polys(shapely.difference(park, route_box)):
            if g.area < 150:
                continue
            gx0, gy0, gx1, gy1 = g.bounds
            ph, x0, y1, mx, my = _photo(meta, "campus_img_15cm", (gx0 - 2, gy0 - 2, gx1 + 2, gy1 + 2))
            w_, y_, n_ = _stall_lines_in(ph, x0, y1, mx, my, g, colour="lot")
            white += w_
            yellow += y_
            n += n_
    return white, yellow, n


YELLOW_LOT = 0.965
# The paint's blue over its red and green, against the asphalt beside it, over all of a car park's lines. On the
# winter 2023 photo the paint is pale: the lots seen with yellow lines (173rd and 169th Street lots, research videos
# Jul and Sep 2023) read 0.92 to 0.95, the residence lot and the lot west of Lawshe Hall 1.01 to 1.02 (17 Dec).


def _stall_lines_in(ph: np.ndarray, x0: float, y1: float, mx: float, my: float, park, colour="line"):
    """Stall lines on one photo over the car parks `park` (0.3 m in from their curbs).

    How: bright thin features on the asphalt are averaged along the two axes of the car parks (they are laid out
    on the street grid); runs of 3 to 12 m become candidate lines; candidates with the same middle form a stall
    row whose two ends are the row's median; along each row the lines are the peaks of the mean brightness across
    the row, kept only where a neighbour lies 2.2 to 3.4 m away (a stall's width)."""
    from PIL import ImageDraw
    H, W, _ = ph.shape
    L = ph @ np.array([0.299, 0.587, 0.114])
    C = L - _box1d(_box1d(L, max(3, int(round(1.4 / my))) | 1, 0), max(3, int(round(1.4 / mx))) | 1, 1)
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)

    def px(c):
        return [((x - x0) / mx, (y1 - y) / my) for x, y in c]
    for g in polys(park):
        d.polygon(px(g.exterior.coords), fill=255)
        for h in g.interiors:
            d.polygon(px(h.coords), fill=0)
    inpark = np.asarray(m) > 0
    if not inpark.any():
        return [], [], 0

    def detect(Cm, ip, along_px, res_along):
        Cs = _box1d(Cm, along_px, 1)
        Mk = (Cs > 5.0) & ip
        out = []
        for r in range(Mk.shape[0]):
            for s0, t0 in _runs(Mk[r]):
                if 3.0 <= (t0 - s0 + 1) * res_along <= 12.0:
                    out.append((r, s0, t0))
        return out

    def bands(lines, res_along, res_across):
        if not lines:
            return []
        A = np.array(lines, float)
        cen = (A[:, 1] + A[:, 2]) / 2
        order = np.argsort(cen)
        groups, cur = [], [order[0]]
        for i in order[1:]:
            if (cen[i] - cen[cur[-1]]) * res_along <= 1.5:
                cur.append(i)
            else:
                groups.append(cur)
                cur = [i]
        groups.append(cur)
        out = []
        for g in groups:
            g = sorted(g, key=lambda i: A[i, 0])
            sub = [g[0]]
            for i in g[1:] + [None]:
                if i is None or (A[i, 0] - A[sub[-1], 0]) * res_across > 7.0:
                    if len(sub) >= 4:
                        lens = A[sub, 2] - A[sub, 1]
                        med = np.median(lens)
                        ok = [k for k, ln in zip(sub, lens) if abs(ln - med) <= 0.25 * med]
                        if len(ok) >= 3:
                            out.append([np.median(A[ok, 1]), np.median(A[ok, 2]), A[sub, 0].min(), A[sub, 0].max()])
                    sub = [i] if i is not None else []
                else:
                    sub.append(i)
        # rows split by faint stretches: merge bands that overlap along and nearly touch across; keep the wider
        out.sort(key=lambda b: b[2])
        merged = []
        for b in out:
            for mb in merged:
                ov = min(b[1], mb[1]) - max(b[0], mb[0])
                # the same column of stalls, however far apart the stretches that were found: the peaks below
                # still need a line in the photo across the whole row, so an aisle between gets none
                if ov > 0.5 * min(b[1] - b[0], mb[1] - mb[0]) and b[2] - mb[3] < 60.0 / res_across:
                    if b[1] - b[0] > mb[1] - mb[0]:
                        mb[0], mb[1] = b[0], b[1]
                    mb[2], mb[3] = min(mb[2], b[2]), max(mb[3], b[3])
                    break
            else:
                merged.append(list(b))
        return merged

    def peaks(Cm, ip, band, res_across):
        xs, xe, r0, r1 = band
        r0, r1 = max(1, int(r0) - 12), min(Cm.shape[0] - 2, int(r1) + 12)
        a_, b_ = int(round(xs)), int(round(xe))
        seg, sp = Cm[r0:r1 + 1, a_:b_ + 1], ip[r0:r1 + 1, a_:b_ + 1]
        P = np.where(sp, seg, 0).sum(1) / np.maximum(sp.sum(1), 1)
        full = sp.mean(1) > 0.8
        sep = int(2.1 / res_across)
        cand = sorted([i for i in range(1, len(P) - 1) if P[i] >= P[i - 1] and P[i] >= P[i + 1] and P[i] > 4.5 and full[i]],
                      key=lambda i: -P[i])
        keep = []
        for i in cand:
            if all(abs(i - j) >= sep for j in keep):
                keep.append(i)
        rows = []
        for i in sorted(keep):
            a, b, c = P[i - 1], P[i], P[i + 1]
            den = a - 2 * b + c
            rows.append(r0 + i + (float(np.clip(0.5 * (a - c) / den, -0.5, 0.5)) if den else 0.0))
        return [r for k, r in enumerate(rows) if any(2.2 <= abs(r - q) * res_across <= 3.4 for q in rows[:k] + rows[k + 1:])]

    white, yellow, n = [], [], 0
    lines, delta = [], np.zeros(3)
    off = max(3, int(round(0.6 / min(mx, my))))                 # the asphalt beside a line, either side
    for axis in (1, 0):                                         # 1: lines running east-west; 0: north-south
        Cm, ip, ph_ = (C, inpark, ph) if axis == 1 else (C.T, inpark.T, ph.transpose(1, 0, 2))
        ra, rc = (mx, my) if axis == 1 else (my, mx)
        for band in bands(detect(Cm, ip, max(3, int(round(3.0 / ra))), ra), ra, rc):
            for r in peaks(Cm, ip, band, rc):
                xs, xe = band[0], band[1]
                ri = int(round(r))
                rgb = ph_[ri, int(xs):int(xe) + 1].mean(0)
                side = [ph_[k, int(xs):int(xe) + 1].mean(0) for k in (ri - off, ri + off) if 0 <= k < ph_.shape[0]]
                if side:
                    delta += rgb - np.mean(side, axis=0)
                if axis == 1:
                    a_, b_ = (x0 + (xs + 0.5) * mx, y1 - (r + 0.5) * my), (x0 + (xe + 0.5) * mx, y1 - (r + 0.5) * my)
                else:
                    a_, b_ = (x0 + (r + 0.5) * mx, y1 - (xs + 0.5) * my), (x0 + (r + 0.5) * mx, y1 - (xe + 0.5) * my)
                lines.append((LineString([a_, b_]).buffer(0.05, cap_style="flat"), rgb))
                n += 1
    if colour == "line":                                        # each line as its own pixels look
        for poly, rgb in lines:
            (yellow if (rgb[0] + rgb[1]) / 2 - rgb[2] > 22 else white).append(poly)
    else:                                                       # the whole car park as its lines look together
        rg = (delta[0] + delta[1]) / 2
        (yellow if rg > 0 and delta[2] / rg < YELLOW_LOT else white).extend(poly for poly, _ in lines)
    return white, yellow, n


CONCRETE_STREETS = {"Woodmar Avenue": 9.2, "171st Street": 9.3, "172nd Street": 5.5, "170th Street": 6.0,
                    "Ontario Avenue": 9.3}
# jointed light concrete streets, curb to curb in m: tools/campus_lidar.py CONCRETE_STREETS and the Ontario Avenue
# site patch (pnw_hammond_extra.yaml); concrete seen in Street View May 2024. Every other street, every drive and
# every car park is asphalt. 173rd Street (tertiary) keeps its asphalt where a concrete street meets it.


def concrete_streets(inp: Inputs, road):
    """The concrete streets' part of `road`, cut per stretch of OpenStreetMap line so each piece's panel joints
    run across its stretch: [(piece, frame origin, angle)]. Looks only: the car surface itself is unchanged."""
    keep_asphalt = shapely.union_all([LineString(r_["pts"]).buffer(11.5) for r_ in inp.osm["roads"]
                                      if r_["hw"] == "tertiary"] or [Polygon()])
    claimed, out = Polygon(), []
    for r_ in inp.osm["roads"]:
        w = CONCRETE_STREETS.get(r_["name"])
        if not w:
            continue
        for a, b in zip(r_["pts"][:-1], r_["pts"][1:]):
            L = math.dist(a, b)
            if L < 0.5:
                continue
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            seg = LineString([(a[0] - ux, a[1] - uy), (b[0] + ux, b[1] + uy)])
            strip = seg.buffer(w / 2 + 2.0, cap_style="flat")
            piece = shapely.difference(shapely.intersection(road, strip), shapely.union(claimed, keep_asphalt))
            piece = clean(piece, 0.01)
            if piece.is_empty or piece.area < 0.5:
                continue
            claimed = shapely.union(claimed, piece)
            out.append((piece, tuple(a), math.atan2(uy, ux)))
    return out


STREET_YELLOW, CENTRE_M = 0.93, 1.2
# a street line's blue over its red and green against the asphalt (as YELLOW_LOT): on 173rd Street parts of the
# centre line read 0.77 to 0.88, the lane lines 1.00 to 1.04, but other parts of the centre line as white (17 Dec).
# So a row of runs within CENTRE_M of OpenStreetMap's line (the street's middle, within about 1 m on the photo) is
# the centre line too: yellow between the two directions (US practice; a double yellow seen, research media).


def street_lines(inp: Inputs, reg, crosswalks):
    """Lane lines and stop bars on the asphalt streets (173rd Street, OpenStreetMap's tertiary road), where the
    2023 photo of the whole campus shows them. Positions only are read from the photo; what is drawn is clean.

    Paint stands out of the asphalt round it (1.5 m mean) by 12 or more; wide bright patches (medians, kerbs,
    crosswalks) are taken out. A thin run along the street, 1.5 m or longer and at least 1 m inside its kerbs,
    is a lane line: a 0.10 m line, or two 0.10 m apart where its row of runs is the centre line (STREET_YELLOW,
    CENTRE_M). Runs of one yellow row closer than 25 m are joined (the solid line, broken on the photo
    by shadows). A thin run across the street, 2 to 12 m, away from the mapped crosswalks, is a stop bar.
    Arrows and words are not drawn. Returns (white polygons, yellow polygons, count)."""
    from scipy import ndimage as ndi
    meta = json.loads((SRC / "indiana" / "meta.json").read_text())
    if "campus_img_15cm" not in meta:
        return [], [], 0
    corr = shapely.union_all([LineString(r_["pts"]).buffer(11.5) for r_ in inp.osm["roads"] if r_["hw"] == "tertiary"]
                             or [Polygon()])
    street = shapely.intersection(shapely.difference(reg["ASPH"], reg["PARK"]), corr)
    centre_line = shapely.union_all([LineString(r_["pts"]) for r_ in inp.osm["roads"] if r_["hw"] == "tertiary"])
    inner = street.buffer(-1.0)
    if inner.is_empty:
        return [], [], 0
    bx0, by0, bx1, by1 = street.bounds
    ph, x0, y1, mx, my = _photo(meta, "campus_img_15cm", (bx0, by0, bx1, by1))
    L = ph @ np.array([0.299, 0.587, 0.114])
    C = L - ndi.uniform_filter(L, size=(int(1.5 / my) | 1, int(1.5 / mx) | 1))
    m = C > 12
    m &= ~ndi.binary_dilation(ndi.binary_opening(m, np.ones((4, 5))), iterations=2)
    m = ndi.binary_closing(m, np.ones((1, 5))) | ndi.binary_closing(m, np.ones((5, 1)))
    lab, _ = ndi.label(m)
    shapely.prepare(inner)
    rows, bars = [], []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        pix = lab[sl] == i
        ys, xs = np.nonzero(pix)
        lx, ly = (sl[1].stop - sl[1].start) * mx, (sl[0].stop - sl[0].start) * my
        cx, cy = x0 + (sl[1].start + xs.mean() + 0.5) * mx, y1 - (sl[0].start + ys.mean() + 0.5) * my
        ea, eb = x0 + sl[1].start * mx, x0 + sl[1].stop * mx
        na, nb = y1 - sl[0].stop * my, y1 - sl[0].start * my
        if lx >= 1.5 and ly <= 0.6 and lx >= 5 * ly:
            if not (shapely.contains_xy(inner, ea, cy) and shapely.contains_xy(inner, eb, cy)):
                continue
            win = (slice(max(0, sl[0].start - 4), sl[0].stop + 4), sl[1])
            d = ph[sl][pix].mean(0) - ph[win][~np.pad(pix, ((sl[0].start - win[0].start, win[0].stop - sl[0].stop),
                                                            (0, 0)))].mean(0)
            rows.append([cy, ea, eb, d * lx])
        elif 2.0 <= ly <= 12.0 and lx <= 0.8:
            bar = LineString([(cx, na), (cx, nb)])
            if shapely.contains_xy(inner, cx, (na + nb) / 2) and not bar.intersects(crosswalks.buffer(1.5)):
                bars.append(bar.buffer(float(np.clip(lx - 0.15, 0.3, 0.6)) / 2, cap_style="flat"))
    rows.sort(key=lambda r: r[0])
    groups = []
    for r in rows:
        if groups and abs(np.median([q[0] for q in groups[-1]]) - r[0]) < 0.3:
            groups[-1].append(r)
        else:
            groups.append([r])
    white, yellow = list(bars), []
    for g in groups:
        runs = sorted((r[1], r[2], r[0]) for r in g)
        mid = shapely.points([((a + b) / 2, y) for a, b, y in runs])
        if float(np.median(shapely.distance(centre_line, mid))) <= CENTRE_M:
            continue                                            # the centre line: read along it, below
        d = np.sum([r[3] for r in g], axis=0)
        rg = (d[0] + d[1]) / 2
        yel = rg > 0 and d[2] / rg < STREET_YELLOW
        for a, b, y in runs:
            for off in ((-0.1, 0.1) if yel else (0.0,)):
                (yellow if yel else white).append(LineString([(a, y + off), (b, y + off)]).buffer(0.05, cap_style="flat"))
    # the centre line: solid and faint, so read along OpenStreetMap's line every 5 m (the brightest thin line
    # within CENTRE_M of it, the photo averaged along the window) and joined across gaps of up to 12 m
    win, step = 5.0, 0.075
    offs = np.arange(-CENTRE_M - 0.6, CENTRE_M + 0.6 + 1e-9, step)
    found = []
    for line in shapely.get_parts(centre_line):
        for t in np.arange(win / 2, line.length - win / 2, win):
            p0, p1 = line.interpolate(t - win / 2), line.interpolate(t + win / 2)
            ux, uy = (p1.x - p0.x) / win, (p1.y - p0.y) / win
            if abs(ux) < 0.9 or not (shapely.contains_xy(inner, p0.x, p0.y) and shapely.contains_xy(inner, p1.x, p1.y)):
                continue                                        # east-west stretches on the asphalt only
            ts = np.arange(0.0, win, 0.3)
            X = p0.x + ux * ts[None, :] - uy * offs[:, None]
            Y = p0.y + uy * ts[None, :] + ux * offs[:, None]
            c, r = ((X - x0) / mx).astype(int), ((y1 - Y) / my).astype(int)
            ok = (c >= 0) & (c < C.shape[1]) & (r >= 0) & (r < C.shape[0])
            prof = np.where(ok, C[np.clip(r, 0, C.shape[0] - 1), np.clip(c, 0, C.shape[1] - 1)], np.nan)
            prof = np.nanmedian(prof, axis=1)
            k = int(np.nanargmax(prof))
            side = int(round(0.6 / step))
            if abs(offs[k]) <= CENTRE_M and prof[k] >= 6 and k - side >= 0 and k + side < len(offs) \
                    and prof[k] - max(prof[k - side], prof[k + side]) >= 5:
                found.append((p0.x, p1.x, (p0.y + p1.y) / 2 + ux * offs[k]))
    found.sort()
    joined, n_centre = [], 0
    for a, b, y in found:
        if joined and a - joined[-1][-1][1] <= 12.0 and abs(y - joined[-1][-1][2]) <= 0.5:
            joined[-1].append((a, b, y))
        else:
            joined.append([(a, b, y)])
    for run in joined:
        if run[-1][1] - run[0][0] < 10.0:
            continue
        ys = np.array([y for _, _, y in run])
        # one window's reading alone moves nothing
        ys = np.array([np.median(ys[max(0, i - 1):i + 2]) for i in range(len(ys))])
        pts = [(run[0][0], ys[0])] + [((a + b) / 2, y) for (a, b, _), y in zip(run, ys)] + [(run[-1][1], ys[-1])]
        for off in (-0.1, 0.1):
            yellow.append(LineString([(x, y + off) for x, y in pts]).buffer(0.05, cap_style="flat", join_style="mitre"))
        n_centre += 1
    out_w = [shapely.intersection(p, street) for p in white]
    out_y = [shapely.intersection(p, street) for p in yellow]
    out_w, out_y = [p for p in out_w if not p.is_empty], [p for p in out_y if not p.is_empty]
    return out_w, out_y, len(rows) + len(bars) + n_centre


# ---- painted marks read off the 2023 photo: accessible bays, arrows, hatched areas ---------------------------
# `python tools/unity_look/ground.py --read-marks --from <run> --truth <dir>` reads them over every car park (and
# hatched areas on 173rd Street too) and writes MARKS_FILE; the build draws what that file lists, minus the
# `not_marks` of the photo_marks entry in pnw_hammond_extra.yaml (things seen on the photo to be no paint: cars).
# Places, directions and sizes only are read; every shape drawn is our own.
MARKS_FILE = "paint_marks_2023.json"      # worlds_src/indiana/
SYMBOL_M = 1.2                            # m: the blue square under the wheelchair symbol (read 1.2 to 1.4, median 1.24)


def _mark_areas(inp: Inputs, reg):
    """Where marks are read: car parks (OpenStreetMap's, 3 m round) and 173rd Street, 0.2 m in from the curbs."""
    corr = shapely.union_all([LineString(r_["pts"]).buffer(11.5) for r_ in inp.osm["roads"] if r_["hw"] == "tertiary"]
                             or [Polygon()])
    park = shapely.intersection(reg["ASPH"], shapely.union(reg["PARK"].buffer(3.0), corr)).buffer(-0.2)
    return [g for g in polys(park) if g.area >= 60], corr


def _ring_stats(L, r, c, mx, my):
    """Brightness round a blob (2.6 m square, its 0.6 m border) and inside (1.1 m square)."""
    def win(h):
        return L[max(0, r - int(h / my)):r + int(h / my) + 1, max(0, c - int(h / mx)):c + int(h / mx) + 1]
    outer, inner = win(1.3), win(0.55)
    k, q = int(0.6 / my), int(0.6 / mx)
    ring = np.concatenate([outer[:k].ravel(), outer[-k:].ravel(), outer[:, :q].ravel(), outer[:, -q:].ravel()])
    big = win(1.6)
    med = np.median(big)
    return (np.percentile(ring, 90) - np.percentile(ring, 10), inner.mean() - np.median(ring), inner.std(),
            float(np.mean(big < med - 30)))


def _stall_head(C, x0, y1, mx, my, x, y):
    """Which way a stall runs from a symbol at (x, y): the grid axis with stall lines 0.8 to 2.2 m either side,
    towards the end those lines run further. Returns the heading in degrees (the figure's up)."""
    def at(X, Y):
        c = np.clip(((X - x0) / mx).astype(int), 0, C.shape[1] - 1)
        r = np.clip(((y1 - Y) / my).astype(int), 0, C.shape[0] - 1)
        return C[r, c]
    best = None
    offs, t = np.arange(0.8, 2.2, 0.05), np.arange(-2.0, 2.01, 0.1)
    for ux, uy in ((1, 0), (0, 1)):
        vx, vy = -uy, ux
        sides = []
        for s in (-1, 1):
            prof = [float(np.mean(at(x + ux * t + vx * s * o, y + uy * t + vy * s * o))) for o in offs]
            k = int(np.argmax(prof))
            sides.append((prof[k], s * offs[k]))
        score = min(sides[0][0], sides[1][0])
        if best is None or score > best[0]:
            best = (score, (ux, uy), sides)
    _, (ux, uy), sides = best
    vx, vy = -uy, ux
    ext = []
    for d in (-1, 1):
        t = np.arange(0, 7.01, 0.1)
        on = np.zeros(len(t), bool)
        for _, o in sides:
            on |= np.convolve(at(x + ux * d * t + vx * o, y + uy * d * t + vy * o) > 8, np.ones(5) / 5, "same") > 0.5
        k = 0
        while k < len(t) and on[k:k + 8].any():
            k += 1
        ext.append(t[min(k, len(t) - 1)])
    s = 1 if ext[1] >= ext[0] else -1
    return float(math.degrees(math.atan2(uy * s, ux * s)))


def _arrows(C, inside, x0, y1, mx, my):
    """Straight arrows along the grid on one photo crop. Candidates: peaks of the correlation (over 0.45) of the
    paint with an arrow 3.0 or 3.6 m long (head 1.2 m wide and 1.1 m long, shaft 0.35 m) pointing east, north,
    west or south. Kept where, at one of four lengths (2.8 to 4.0 m), the shaft, both wings of the head and its tip
    are paint and the asphalt beside the shaft and beyond both ends is not."""
    from scipy import ndimage as ndi
    from scipy.signal import fftconvolve
    from PIL import ImageDraw
    P = np.clip(C, -10, 40)
    Ps = ndi.gaussian_filter(P, 0.7)

    def samp(X, Y):
        return ndi.map_coordinates(Ps, [np.atleast_1d((y1 - Y) / my - 0.5), np.atleast_1d((X - x0) / mx - 0.5)], order=1,
                                   mode="nearest")
    cands = []
    for hd in (0, 90, 180, 270):
        for Lg in (3.0, 3.6):
            R = Lg / 2 + 0.5
            w, h = int(2 * R / mx) | 1, int(2 * R / my) | 1
            im = Image.new("L", (w * 4, h * 4), 0)
            ca, sa = math.cos(math.radians(hd)), math.sin(math.radians(hd))
            q = arrow_shape((0.0, 0.0), hd, Lg, 1.35, 0.5)
            ImageDraw.Draw(im).polygon([((x + R) / mx * 4, (R - y) / my * 4) for x, y in q.exterior.coords], fill=255)
            T = np.asarray(im.resize((w, h), Image.BOX), float) / 255
            T0, n = T - T.mean(), T.size
            num = fftconvolve(P, T0[::-1, ::-1], mode="same")
            s1, s2 = ndi.uniform_filter(P, T.shape) * n, ndi.uniform_filter(P * P, T.shape) * n
            ncc = num / (np.sqrt(np.maximum(s2 - s1 * s1 / n, 1e-6)) * np.sqrt((T0 ** 2).sum()))
            pk = np.argwhere((ncc == ndi.maximum_filter(ncc, size=(int(2 / my), int(2 / mx)))) & (ncc > 0.45) & inside)
            cands += [(float(ncc[r, c]), hd, x0 + (c + 0.5) * mx, y1 - (r + 0.5) * my) for r, c in pk]
    cands.sort(reverse=True)
    out = []
    for _, hd, px_, py_ in cands:
        ca, sa = math.cos(math.radians(hd)), math.sin(math.radians(hd))
        best = None
        for dl in (-0.3, 0.0, 0.3):
            cx, cy = px_ + dl * ca, py_ + dl * sa

            def at(u, v):
                u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float))
                return samp(cx + u * ca - v * sa, cy + u * sa + v * ca)
            for Lg in (2.8, 3.2, 3.6, 4.0):
                hl = 1.1
                us = np.linspace(-Lg / 2 + 0.25, Lg / 2 - hl - 0.1, 6)
                shaft = at(us, 0).mean()
                wings = np.r_[at(Lg / 2 - hl + 0.2, [-0.42, 0.42]), at(Lg / 2 - hl + 0.4, [-0.3, 0.3])].min()
                tip = at(Lg / 2 - 0.25, 0).mean()
                side = np.percentile(np.r_[at(us, 0.75), at(us, -0.75)], 80)
                beyond = np.r_[at(Lg / 2 + 0.45, [-0.2, 0, 0.2]), at(-Lg / 2 - 0.45, [-0.2, 0, 0.2])].max()
                if shaft > 12 and wings > 8 and tip > 10 and side < 6 and beyond < 8:
                    sc = min(shaft, wings, tip) - max(side, beyond)
                    if best is None or sc > best[0]:
                        best = (sc, cx, cy, Lg)
        if best and all(math.hypot(best[1] - a["at"][0], best[2] - a["at"][1]) > 1.5 for a in out):
            out.append({"at": [round(best[1], 2), round(best[2], 2)], "heading_deg": float(hd), "length_m": best[3]})
    return out


def _hatches(ph, C, pm, x0, y1, mx, my, debug=None):
    """Hatched areas on one photo crop: paint left when long straight lines along the grid (stall lines, the areas'
    own outlines) are taken out, edges mostly at 45 degrees to the grid, stripes closer than 1.4 m to each other one
    area with at least three evenly spaced stripes. The area is the stripes' rectangle (or hull), each side moved out
    to the outline painted along it, if there is one within 1.2 m; a rectangle needs such an outline on two sides or
    more (a car or snow has none), any other shape at least three clear, even stripes."""
    from scipy import ndimage as ndi
    gx, gy = ndi.sobel(C, 1) / mx, -ndi.sobel(C, 0) / my
    mag = np.hypot(gx, gy)
    long_ = ndi.binary_opening(pm, np.ones((1, int(1.5 / mx)))) | ndi.binary_opening(pm, np.ones((int(1.5 / my), 1)))
    J = [ndi.gaussian_filter(q, 1.5) for q in (gx * gx, gy * gy, gx * gy)]
    th_px = 0.5 * np.arctan2(2 * J[2], J[0] - J[1])
    dth = np.degrees(th_px) % 90
    stripes = pm & ~ndi.binary_dilation(long_, iterations=1)
    k_ = (int(1.4 / my) | 1, int(1.4 / mx) | 1)
    # closed over 1.4 m, then cut along the grid's long lines again (the outlines between two areas side by side)
    lab, _ = ndi.label(ndi.binary_closing(np.pad(stripes, 10), np.ones(k_))[10:-10, 10:-10] & ~long_, np.ones((3, 3)))
    H, W = C.shape

    def c_at(X, Y):
        c = ((X - x0) / mx).astype(int)
        r = ((y1 - Y) / my).astype(int)
        ok = (c >= 0) & (c < W) & (r >= 0) & (r < H)
        return np.where(ok, C[np.clip(r, 0, H - 1), np.clip(c, 0, W - 1)], 0.0)
    out = []
    for i, sl in enumerate(ndi.find_objects(lab), 1):
        reg_ = lab[sl] == i
        st = stripes[sl] & reg_
        ys, xs = np.nonzero(reg_)
        bw, bh = (np.ptp(xs) + 1) * mx, (np.ptp(ys) + 1) * my
        why = None
        if st.sum() * mx * my < 0.4 or min(bw, bh) < 0.9 or bw * bh < 2.0:
            why = "small"
        m2 = mag[sl][st]
        if why is None and (m2 * (np.abs(dth[sl][st] - 45) < 33)).sum() < 0.5 * m2.sum():
            why = "not diagonal"
        if why is None:
            aa = 2 * th_px[sl][st]
            th = 0.5 * math.atan2(float((m2 * np.sin(aa)).sum()), float((m2 * np.cos(aa)).sum()))
            sy_, sx_ = np.nonzero(st)
            X = x0 + (sl[1].start + sx_ + 0.5) * mx
            Y = y1 - (sl[0].start + sy_ + 0.5) * my
            w_ = X * math.cos(th) + Y * math.sin(th)                # across the stripes
            hist, _ = np.histogram(w_, bins=np.arange(w_.min(), w_.max() + 0.05, 0.05))
            hist = hist - hist.mean()
            ac = np.correlate(hist, hist, "full")[len(hist) - 1:]
            lo, hi = 8, min(len(ac) - 1, 40)
            if hi <= lo or ac[0] <= 0:
                why = "no period"
            else:
                kk = lo + int(np.argmax(ac[lo:hi + 1]))
                spacing, period = kk * 0.05, ac[kk] / ac[0]
                if period < 0.12 or np.ptp(w_) / spacing < 1.8:
                    why = f"weak period {ac[kk] / ac[0]:.2f}, {np.ptp(w_) / spacing:.1f} stripes"
        if why is None:
            ext = (x0 + (sl[1].start - 6) * mx, y1 - (sl[0].stop + 6) * my, x0 + (sl[1].stop + 6) * mx, y1 - (sl[0].start - 6) * my)
            shape = vectorize(ndi.binary_fill_holes(np.pad(reg_, 6)), ext, 0.12, 0.5)
            if shape.is_empty:
                why = "no shape"
        if why is not None:
            if debug is not None:
                debug.append((sl, why))
            continue
        shape = max(polys(shape), key=lambda q: q.area)
        rect, hull = shape.minimum_rotated_rectangle, shape.convex_hull
        is_rect = shape.area > 0.7 * rect.area
        shape = rect if is_rect else hull
        sides = 0
        if is_rect:                                             # each side out to its painted outline
            c = np.asarray(shape.exterior.coords)[:4]
            mid = c.mean(0)
            for k in range(4):
                a_, b_ = c[k], c[(k + 1) % 4]
                d = b_ - a_
                n = np.array([d[1], -d[0]]) / np.linalg.norm(d)
                if np.dot((a_ + b_) / 2 - mid, n) < 0:
                    n = -n
                t = np.linspace(0.1, 0.9, 12)
                best, at = 0.0, None
                for o in np.arange(-0.1, 1.21, 0.05):
                    P = a_ + np.outer(t, d) + n * o
                    v = float(np.mean(c_at(P[:, 0], P[:, 1]) > 8))
                    if v > best + 1e-9:
                        best, at = v, o
                if at is not None and best >= 0.6:
                    sides += 1
                    c[k] = c[k] + n * (at + 0.05)
                    c[(k + 1) % 4] = c[(k + 1) % 4] + n * (at + 0.05)
            shape = Polygon(c)
        # a box needs its painted outline on two sides or more; any other shape clear, even stripes
        if (is_rect and sides < 2) or (not is_rect and (period < 0.25 or np.ptp(w_) / spacing < 2.5)):
            if debug is not None:
                debug.append((sl, f"outline on {sides} sides, period {period:.2f}"))
            continue
        rgbp = ph[sl][st].mean(0)
        around = ph[sl][~ndi.binary_dilation(pm[sl], iterations=2) & reg_]
        dl = rgbp - (around.mean(0) if len(around) else rgbp)
        rg = (dl[0] + dl[1]) / 2
        colour = "blue" if dl[2] - rg > 3 else ("yellow" if rg > 0 and dl[2] / rg < 0.85 else "white")
        out.append({"pts": [[round(float(p[0]), 2), round(float(p[1]), 2)] for p in shape.exterior.coords],
                    "stripe_deg": round((math.degrees(th) + 90.0) % 180, 1), "spacing_m": round(spacing, 2), "colour": colour})
    return out


def read_marks(inp: Inputs, reg) -> dict:
    """Accessible-bay symbols, straight arrows and hatched areas on the 2023 15 cm photo of the whole campus.

    Paint is what stands 9 to 12 (of 255) brighter than the asphalt's 1.5 m mean. A symbol is a filled square blob
    of 0.6 to 2.8 m2, 0.8 to 1.9 m a side, bluish, on plain asphalt (no dark car parts round it). Arrows: _arrows;
    blobs the size of an arrow that are none (turn arrows, words) are left out. Hatched areas: _hatches. The paint's colour is too pale on the winter photo to tell blue from white, so mark_paint
    colours a hatched area by where it is, not by these readings."""
    from scipy import ndimage as ndi
    meta = json.loads((SRC / "indiana" / "meta.json").read_text())
    areas, corr = _mark_areas(inp, reg)
    out = {"symbols": [], "arrows": [], "hatches": []}
    seen = Polygon()
    for g in areas:
        gx0, gy0, gx1, gy1 = g.bounds
        ph, x0, y1, mx, my = _photo(meta, "campus_img_15cm", (gx0 - 3, gy0 - 3, gx1 + 3, gy1 + 3))
        H, W, _ = ph.shape
        from PIL import ImageDraw
        m = Image.new("L", (W, H), 0)
        d = ImageDraw.Draw(m)
        for q in polys(shapely.difference(g, seen)):
            d.polygon([((x - x0) / mx, (y1 - y) / my) for x, y in q.exterior.coords], fill=255)
            for h in q.interiors:
                d.polygon([((x - x0) / mx, (y1 - y) / my) for x, y in h.coords], fill=0)
        seen = shapely.union(seen, g)
        inside = np.asarray(m) > 0
        if not inside.any():
            continue
        L = ph @ np.array([0.299, 0.587, 0.114])
        C = L - ndi.uniform_filter(L, size=(int(1.5 / my) | 1, int(1.5 / mx) | 1))
        on_street = shapely.intersection(g, corr).area > 0.5 * g.area

        def xy(sl, ys, xs):
            return x0 + (sl[1].start + xs + 0.5) * mx, y1 - (sl[0].start + ys + 0.5) * my
        taken = np.zeros_like(inside)
        # symbols
        lab, _ = ndi.label((C > 9) & inside, np.ones((3, 3)))
        for i, sl in enumerate(ndi.find_objects(lab), 1):
            if on_street:
                break
            pix = lab[sl] == i
            a = pix.sum() * mx * my
            ys, xs = np.nonzero(pix)
            bw, bh = (np.ptp(xs) + 1) * mx, (np.ptp(ys) + 1) * my
            if not (0.6 <= a <= 2.8 and 0.8 <= bw <= 1.9 and 0.8 <= bh <= 1.9 and a / (bw * bh) >= 0.5):
                continue
            rgb = ph[sl][pix].mean(0)
            if rgb[2] - (rgb[0] + rgb[1]) / 2 < 3:
                continue
            r, c = int(sl[0].start + ys.mean()), int(sl[1].start + xs.mean())
            spread, con, std, dark = _ring_stats(L, r, c, mx, my)
            if spread < 75 and con > 30 and std < 30 and dark < 0.05:
                X, Y = xy(sl, ys, xs)
                cx, cy = float(X.mean()), float(Y.mean())
                out["symbols"].append({"at": [round(cx, 2), round(cy, 2)], "size_m": round(float(min(max(bw, bh), 1.5)), 2),
                                       "head_deg": round(_stall_head(C, x0, y1, mx, my, cx, cy))})
                taken[sl] |= ndi.binary_dilation(pix, iterations=2)
        # arrows and hatched areas
        pm = ndi.binary_closing((C > 10) & inside, np.ones((3, 3))) & ~taken
        gx, gy = ndi.sobel(C, 1) / mx, -ndi.sobel(C, 0) / my
        mag = np.hypot(gx, gy)
        if not on_street:
            arrows = _arrows(C, inside, x0, y1, mx, my)
            out["arrows"] += arrows
            if arrows:
                from PIL import ImageDraw
                am = Image.new("L", (W, H), 0)
                dr = ImageDraw.Draw(am)
                for ar in arrows:
                    q = arrow_shape(ar["at"], ar["heading_deg"], ar["length_m"] + 0.4, 1.6, 0.8)
                    dr.polygon([((x - x0) / mx, (y1 - y) / my) for x, y in q.exterior.coords], fill=255)
                taken |= np.asarray(am) > 0
        # blobs the size of an arrow that are none (turn arrows, words): not stripes
        lab, _ = ndi.label(pm & ~taken, np.ones((3, 3)))
        for i, sl in enumerate(ndi.find_objects(lab), 1):
            pix = lab[sl] == i
            a = pix.sum() * mx * my
            ys, xs = np.nonzero(pix)
            bw, bh = (np.ptp(xs) + 1) * mx, (np.ptp(ys) + 1) * my
            if 0.5 <= a <= 4.0 and max(bw, bh) <= 4.5 and a / (bw * bh) >= 0.3:
                taken[sl] |= pix
        out["hatches"] += _hatches(ph, C, pm & ~taken, x0, y1, mx, my)
    for k in out:
        out[k].sort(key=lambda r: tuple(r.get("at") or r["pts"][0]))
    return out


def _isa(size):
    """Our own drawing of the wheelchair symbol in a size x size square (u right, v up, origin at its middle), in few
    vertices (an octagon head, straight limbs, the wheel as a 9-sided arc): about 80 triangles."""
    s = size * 0.8

    def P(u, v):
        return ((u - 0.5) * s, (v - 0.5) * s)

    def seg(a, b, w):
        return LineString([P(*a), P(*b)]).buffer(w * s / 2, cap_style="flat", join_style="mitre")
    parts = [shapely.Point(*P(0.55, 0.86)).buffer(0.085 * s, quad_segs=2),
             seg((0.53, 0.76), (0.49, 0.42), 0.10), seg((0.50, 0.62), (0.68, 0.62), 0.07),
             seg((0.44, 0.47), (0.76, 0.47), 0.10), seg((0.72, 0.51), (0.82, 0.20), 0.08), seg((0.78, 0.20), (0.94, 0.20), 0.07)]
    cu, cv = P(0.44, 0.36)
    ang = np.radians(np.linspace(100, 380, 10))                   # the wheel opens up and right
    ro, ri = 0.27 * s, 0.19 * s
    parts.append(Polygon([(cu + ro * math.cos(t), cv + ro * math.sin(t)) for t in ang] +
                         [(cu + ri * math.cos(t), cv + ri * math.sin(t)) for t in ang[::-1]]))
    return shapely.union_all(parts).simplify(0.005)


def arrow_shape(at, heading, length, head_w=1.2, shaft_w=0.35):
    """A straight arrow, our own shape: head head_w wide and 1.1 m long (0.4 of a short arrow), shaft shaft_w."""
    hl = float(min(1.1, 0.4 * length))
    hw, sw = float(head_w), float(shaft_w)
    u0, u1 = -length / 2, length / 2
    pts = [(u0, -sw / 2), (u1 - hl, -sw / 2), (u1 - hl, -hw / 2), (u1, 0.0), (u1 - hl, hw / 2), (u1 - hl, sw / 2), (u0, sw / 2)]
    ca, sa = math.cos(math.radians(heading)), math.sin(math.radians(heading))
    return Polygon([(at[0] + u * ca - v * sa, at[1] + u * sa + v * ca) for u, v in pts])


def hatch_shape(pts, stripe_deg, spacing, line_w=0.10):
    """A hatched area: its outline (a line_w line just inside it) and stripes at stripe_deg, `spacing` apart."""
    poly = shapely.make_valid(Polygon(pts))
    outline = shapely.difference(poly, poly.buffer(-line_w, join_style="mitre"))
    ca, sa = math.cos(math.radians(stripe_deg)), math.sin(math.radians(stripe_deg))
    c = poly.centroid
    R = math.hypot(*(np.subtract(poly.bounds[2:], poly.bounds[:2]))) / 2 + 1
    lines = []
    for k in np.arange(-R, R + 1e-6, spacing):
        ox, oy = c.x - sa * k, c.y + ca * k
        lines.append(LineString([(ox - ca * R, oy - sa * R), (ox + ca * R, oy + sa * R)]))
    stripes = shapely.intersection(MultiLineString(lines).buffer(line_w * 1.4 / 2, cap_style="flat"), poly)
    return clean(shapely.union(outline, stripes), 1e-4)


def mark_paint(inp: Inputs, white_lines=(), yellow_lines=()):
    """The marks of MARKS_FILE (`markings` kind photo_marks names it, with what is not paint) and the hand-read
    `markings` (kind hatch, arrow, accessible_bay): (white, yellow, blue) polygon lists and notes.

    A hatched area within 3 m of an accessible-bay symbol is its access aisle: blue (the aisles look bluish beside
    the blue squares on the photo; the colour is too faint to read as a number). Any other takes the colour of the
    car park's stall lines within 20 m (YELLOW_LOT), white where there are none; a hand-read one says its colour."""
    white, yellow, blue, notes = [], [], [], []
    spec = next((m for m in inp.extra.get("markings", []) if m.get("kind") == "photo_marks"), None)
    doc = {"symbols": [], "arrows": [], "hatches": []}
    if spec:
        doc = json.loads((SRC / "indiana" / spec["file"]).read_text())
        nots = [shapely.Point(p).buffer(float(spec.get("not_within_m", 0.8))) for p in spec.get("not_marks") or []]
        if nots:
            no = shapely.union_all(nots)
            doc["symbols"] = [s for s in doc["symbols"] if not no.contains(shapely.Point(s["at"]))]
            doc["arrows"] = [s for s in doc["arrows"] if not no.contains(shapely.Point(s["at"]))]
            doc["hatches"] = [h for h in doc["hatches"] if not no.contains(Polygon(h["pts"]).representative_point())]
    hand = [m for m in inp.extra.get("markings", []) if m.get("kind") in ("hatch", "arrow", "accessible_bay")]
    for m in hand:
        if m["kind"] == "hatch":
            doc["hatches"].append(m)
        elif m["kind"] == "arrow":
            doc["arrows"] += [{"at": a[:2], "heading_deg": a[2], "length_m": a[3] if len(a) > 3 else m.get("length_m", 3.0),
                               "head_m": m.get("head_m", 0.9)} for a in m["arrows"]]
        else:
            doc["symbols"] += [{"at": a[:2], "head_deg": a[2], "size_m": m.get("size_m", SYMBOL_M)} for a in m["bays"]]
    fig = {}
    for s in doc["symbols"]:
        size = SYMBOL_M
        h = math.radians(s["head_deg"] - 90.0)                       # the figure's up along head_deg
        ca, sa = math.cos(h), math.sin(h)
        if size not in fig:
            fig[size] = _isa(size)
        F = affinity.affine_transform(fig[size], [ca, -sa, sa, ca, s["at"][0], s["at"][1]])
        sq = affinity.affine_transform(box(-size / 2, -size / 2, size / 2, size / 2), [ca, -sa, sa, ca, s["at"][0], s["at"][1]])
        blue.append(shapely.difference(sq, F))
        white.append(F)
    for a in doc["arrows"]:
        white.append(arrow_shape(a["at"], a["heading_deg"], a["length_m"], a.get("head_m", 1.2), a.get("shaft_m", 0.35)))
    sym = shapely.union_all([shapely.Point(s["at"]) for s in doc["symbols"]] or [Polygon()])
    wl = shapely.union_all(list(white_lines) or [Polygon()])
    yl = shapely.union_all(list(yellow_lines) or [Polygon()])
    for hch in doc["hatches"]:
        g = hatch_shape(hch["pts"], hch["stripe_deg"], hch["spacing_m"])
        if hch.get("kind") != "hatch":                           # read off the photo: coloured by where it is
            p_ = Polygon(hch["pts"])
            dw = p_.distance(wl) if not wl.is_empty else 1e9
            dy = p_.distance(yl) if not yl.is_empty else 1e9
            hch["colour"] = ("blue" if not sym.is_empty and p_.distance(sym) <= 3.0 else
                             "yellow" if dy < dw and dy <= 20.0 else "white")
        {"blue": blue, "yellow": yellow}.get(hch.get("colour", "white"), white).append(g)
    notes.append(f"{len(doc['symbols'])} accessible-bay symbols, {len(doc['arrows'])} arrows and {len(doc['hatches'])} hatched "
                 "areas where the 2023 15 cm photo shows them (worlds_src/indiana/" + (spec or {}).get("file", "-") + " and markings)")
    return white, yellow, blue, notes


def yellow_kerbs(reg):
    """Stretches of the curb line painted yellow where the 2023 15 cm photo of the whole campus shows yellow on the
    kerb: along each curb line every 0.2 m, a pixel within 0.5 m of it either way is yellow paint if it is bright
    (over 125 of 255), red and green within 25 of each other and their mean over blue by more than 28; a stretch is
    yellow where most of 1 m is, gaps under 1 m closed, 1.5 m or longer, and its paint's 90th percentile is over
    blue by 36 or more (pale concrete kerbs and spring lawn reach 28 to 34, painted kerbs 39 to 50). Returns a
    MultiLineString along the model's curb line."""
    from shapely.ops import substring
    meta = json.loads((SRC / "indiana" / "meta.json").read_text())
    if "campus_img_15cm" not in meta or not len(reg["faces"]):
        return MultiLineString()
    ph, x0, y1, mx, my = _photo(meta, "campus_img_15cm")
    R = reg["R"]
    shapely.prepare(R)

    def px(X, Y):
        c = np.clip(((X - x0) / mx).astype(int), 0, ph.shape[1] - 1)
        r = np.clip(((y1 - Y) / my).astype(int), 0, ph.shape[0] - 1)
        return ph[r, c]
    merged = shapely.line_merge(MultiLineString([[(a, b), (c, d)] for a, b, c, d in reg["faces"]]))
    step, out = 0.2, []
    for ln in shapely.get_parts(merged):
        if ln.length < 1.5:
            continue
        s_ = np.arange(step / 2, ln.length, step)
        P = shapely.get_coordinates(ln.interpolate(s_))
        Q = shapely.get_coordinates(ln.interpolate(np.minimum(s_ + 0.1, ln.length))) - \
            shapely.get_coordinates(ln.interpolate(np.maximum(s_ - 0.1, 0)))
        Q /= np.linalg.norm(Q, axis=1, keepdims=True) + 1e-9
        nrm = np.c_[Q[:, 1], -Q[:, 0]]
        flag, ymax = np.zeros(len(s_), bool), np.zeros(len(s_))
        for o in np.arange(-0.5, 0.5 + 1e-6, 0.1):
            rgb = px(P[:, 0] + nrm[:, 0] * o, P[:, 1] + nrm[:, 1] * o)
            Lm = rgb @ np.array([0.299, 0.587, 0.114])
            y = (rgb[:, 0] + rgb[:, 1]) / 2 - rgb[:, 2]
            ok = (Lm > 125) & (np.abs(rgb[:, 0] - rgb[:, 1]) < 25) & (y > 28)
            flag |= ok
            ymax = np.maximum(ymax, np.where(ok, y, 0))
        sm = np.convolve(flag.astype(float), np.ones(5) / 5, "same") > 0.5
        runs = []
        for r0, r1 in _runs(sm):
            if runs and (r0 - runs[-1][1]) * step <= 1.0:
                runs[-1] = (runs[-1][0], r1)
            else:
                runs.append((r0, r1))
        for r0, r1 in runs:
            yy = ymax[r0:r1 + 1][ymax[r0:r1 + 1] > 0]
            if (r1 - r0 + 1) * step >= 1.5 and len(yy) and np.percentile(yy, 90) >= 36:
                out.append(substring(ln, max(0.0, s_[r0] - step / 2), min(ln.length, s_[r1] + step / 2)))
    return MultiLineString([np.asarray(g.coords) for g in out if g.geom_type == "LineString"]) if out else MultiLineString()


def paint_regions(inp: Inputs, reg, segs):
    """White crosswalks where a mapped crossing runs over asphalt; the yellow walking lane from the markings; stall
    and street lines, accessible bays, arrows and hatched areas read off the 2023 photo. Returns white, yellow and
    blue paint, none overlapping another."""
    asph = reg["ASPH"]
    # a hand-read hatch that says `on_concrete` crosses a concrete drive at road level (a pad), not asphalt
    conc = [Polygon(m["pts"]) for m in inp.extra.get("markings", []) if m.get("kind") == "hatch" and m.get("on_concrete")]
    if conc:
        asph = shapely.union(asph, shapely.intersection(reg["PADS"], shapely.union_all(conc)))
    white, yellow, notes = [], [], []
    for a, b, w, kind, name in segs:
        if kind != "crossing":
            continue
        line = LineString([a, b])
        for piece in shapely.get_parts(shapely.intersection(line, asph)):
            if piece.geom_type != "LineString" or piece.length < 1.5:
                continue
            c = np.asarray(piece.coords)
            ang = math.atan2(c[-1][1] - c[0][1], c[-1][0] - c[0][0])
            white += ladder(tuple(c[0]), ang, piece.length, w, 0.15, 0.40, 1.0)
            notes.append(f"crosswalk {piece.length:.1f} m at ({c[0][0]:.1f}, {c[0][1]:.1f})" + (f" ({name})" if name else ""))
    for mk in inp.extra.get("markings", []):
        if mk.get("kind") != "ladder_lane":
            continue
        (ax, ay), (bx, by) = mk["from"], mk["to"]
        L = math.dist((ax, ay), (bx, by))
        yellow += ladder((ax, ay), math.atan2(by - ay, bx - ax), L, mk["width_m"], 0.10, 0.10, mk["rung_spacing_m"])
        notes.append(f"yellow walking lane {L:.1f} m: {mk.get('name')}")
    sw, sy, ns = stall_lines(inp, reg)
    white += sw
    yellow += sy
    notes.append(f"{ns} stall lines read off the 2023 15 cm photos")
    mw, my_, blue, mnotes = mark_paint(inp, sw, sy)
    notes += mnotes
    lw, ly, nl = street_lines(inp, reg, shapely.union_all(white) if white else Polygon())
    white += lw
    yellow += ly
    notes.append(f"{nl} lane lines and stop bars on 173rd Street read off the 2023 15 cm photo")
    # marks lie over stall lines where both were read: the marks win (a symbol's square, an aisle's hatching)
    B = clean(shapely.intersection(shapely.union_all(blue), asph), 0.002) if blue else Polygon()
    M = shapely.union_all(mw + my_) if mw or my_ else Polygon()
    W = shapely.union_all(white) if white else Polygon()
    Y = shapely.union_all(yellow) if yellow else Polygon()
    W, Y = shapely.difference(W, shapely.union(B, M)), shapely.difference(Y, shapely.union(B, M))
    if mw:
        W = shapely.union(shapely.difference(W, shapely.union_all(my_) if my_ else Polygon()), shapely.union_all(mw))
    if my_:
        Y = shapely.union(shapely.difference(Y, shapely.union_all(mw) if mw else Polygon()), shapely.union_all(my_))
    W = clean(shapely.intersection(shapely.difference(W, B), asph), 0.002)
    Y = clean(shapely.intersection(shapely.difference(Y, shapely.union(B, W)), asph), 0.002)
    return W, Y, B, notes


# ---- trees -----------------------------------------------------------------------------------------------

def tree_table(inp: Inputs):
    """Every tree the generator built: trunk centre, ground height, trunk radius and height (its trunks.obj,
    8 quads a tree), with the lidar height and crown radius (worlds_src/pnw_hammond_trees.json)."""
    V, F, _ = inp.trunk_obj
    assert len(V) % 32 == 0, "trunks.obj: expected 8 quads of 4 corners per tree"
    rows = np.array(inp.tree_rows, float)
    out = []
    for k in range(len(V) // 32):
        q = V[32 * k:32 * (k + 1)].reshape(8, 4, 3)
        bottom = q[:, :2].reshape(-1, 3)
        c = bottom[:, :2].mean(0)
        r = float(np.linalg.norm(bottom[:, :2] - c, axis=1).mean())
        z0, top = float(bottom[:, 2].min()), float(q[:, 2:, 2].max())
        j = int(np.argmin(np.hypot(rows[:, 0] - c[0], rows[:, 1] - c[1])))
        if math.hypot(rows[j, 0] - c[0], rows[j, 1] - c[1]) > 0.05:
            raise SystemExit(f"tree at ({c[0]:.2f}, {c[1]:.2f}) has no row in pnw_hammond_trees.json")
        h, cr = float(rows[j, 2]), float(rows[j, 3])
        base = max(1.8, 0.3 * h)                     # tools/campus_ground.py tree_shape: lowest branches
        out.append({"e": float(c[0]), "n": float(c[1]), "u": z0, "r": r, "trunk_h": top - z0, "h": h, "cr": cr,
                    "base": base})
    return out


def icosphere(level=1):
    t = (1 + 5 ** 0.5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
         (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
         (8, 6, 7), (9, 8, 1)]
    V = [np.array(v, float) / np.linalg.norm(v) for v in V]
    for _ in range(level):
        mid, F2 = {}, []
        for a, b, c in F:
            ids = []
            for i, j in ((a, b), (b, c), (c, a)):
                key = (min(i, j), max(i, j))
                if key not in mid:
                    m = V[i] + V[j]
                    V.append(m / np.linalg.norm(m))
                    mid[key] = len(V) - 1
                ids.append(mid[key])
            F2 += [(a, ids[0], ids[2]), (b, ids[1], ids[0]), (c, ids[2], ids[1]), (ids[0], ids[1], ids[2])]
        F = F2
    return np.array(V), np.array(F)


def box_uv(P, N, tile):
    """Per-corner UVs by the face's main axis (box mapping); P, N: (k, 3, 3) and (k, 3)."""
    ax = np.argmax(np.abs(N), axis=1)
    uv = np.empty(P.shape[:2] + (2,))
    for a, (i, j) in enumerate(((2, 1), (0, 2), (0, 1))):
        m = ax == a
        uv[m, :, 0], uv[m, :, 1] = P[m, :, i] / tile, -P[m, :, j] / tile
    return uv


def crown_prototype(seed: int, aspect: float = 2.3):
    """One broadleaf crown in a unit frame (glTF axes: x, z across, radius 1; y up from 0 at the lowest leaves to
    1 at the top): 8-11 overlapping lobes, each a noisy low-poly sphere whose normals bend towards the crown's
    outside (so the crown shades as one mass, not as balls), about 70 alpha-cut leaf cards on and just outside the
    lobes to break the outline, and 3-4 bare limbs. `aspect`: the typical crown height over crown radius, so the
    leaf texture is not stretched once an instance is scaled by (radius, height, radius).
    Returns three Parts: leaves (opaque), cards (alpha-cut), limbs (bark), in glTF axes."""
    rng = np.random.default_rng(seed)
    V0, F0 = icosphere(1)
    leaves, cards, limbs = Part(), Part(), Part()
    k = int(rng.integers(8, 12))
    lobes = [(np.array([0.0, 0.66 + rng.uniform(-0.05, 0.05), 0.0]), rng.uniform(0.5, 0.6), rng.uniform(0.3, 0.36))]
    for i in range(k - 1):
        th = rng.uniform(0, 2 * math.pi)
        rho = 0.5 * math.sqrt(rng.uniform(0.15, 1.0))
        y = rng.uniform(0.32, 0.66)
        rh = rng.uniform(0.36, 0.5)
        rv = rng.uniform(0.24, 0.33)
        c = np.array([rho * math.cos(th), y, rho * math.sin(th)])
        lim = 1.0 - rho                                         # stay inside the crown's radius
        lobes.append((c, min(rh, max(0.25, lim)), min(rv, y - 0.02, 1.0 - y)))
    waves = rng.normal(0, 1, (6, 3))
    phase = rng.uniform(0, 2 * math.pi, 6)
    centre = np.array([0.0, 0.5, 0.0])
    tile_h, tile_v = 0.45, 0.45 / aspect                         # one leaf tile (about 1.6 m) in unit-frame units
    def bend(nrm):                                              # unit-frame normal giving this one in metres
        v = nrm * np.array([1.0, aspect, 1.0])
        return v / np.linalg.norm(v, axis=-1, keepdims=True)
    for c, rh, rv in lobes:
        rh, rv = rh * 0.86, rv * 0.86                            # the inner mass; the cards make the outline
        d = V0 @ waves.T
        bump = 1 + 0.5 * np.sin(d * 3.1 + phase).mean(1)
        P = c + V0 * np.array([rh, rv, rh]) * bump[:, None]
        nl = V0 * np.array([1 / rh, 1 / rv, 1 / rh])
        nl /= np.linalg.norm(nl, axis=1, keepdims=True)
        nc = (P - centre) * np.array([1.0, aspect, 1.0])
        nc /= np.linalg.norm(nc, axis=1, keepdims=True)
        n = bend(0.35 * nl + 0.65 * nc)
        ang = np.arctan2(V0[:, 2], V0[:, 0])                      # wrapped round the lobe, with the seam mended
        U = ang[F0] / (2 * math.pi)
        wrap = (U.max(1) - U.min(1)) > 0.5
        U[wrap] = np.where(U[wrap] < 0, U[wrap] + 1, U[wrap])
        uv = np.stack([U * 2 * math.pi * rh / tile_h, -P[F0][:, :, 1] / tile_v], -1)
        leaves.add(P[F0], n[F0], uv)
    # leaf cards: a shell of leaf clusters over the crown, facing outwards with a random tilt; lit as one mass
    # (normals from the crown's middle), so the outline is leafy and the shading soft
    for i in range(320):
        dvec = rng.normal(0, 1, 3)
        dvec /= np.linalg.norm(dvec)
        if dvec[1] < -0.55 and rng.random() < 0.6:               # fewer under the crown
            continue
        rf = rng.uniform(0.8, 1.02)
        p = centre + dvec * np.array([1.0, 0.5, 1.0]) * rf
        p[1] = min(max(p[1], 0.03), 0.99)
        a = rng.normal(0, 1, 3)                                  # facing anywhere: some always face the eye
        a /= np.linalg.norm(a)
        b = np.cross(a, rng.normal(0, 1, 3))
        b /= np.linalg.norm(b)
        sq = np.array([1.0, 1.0 / aspect, 1.0])                  # square in metres once scaled
        size = rng.uniform(0.11, 0.18)
        av, bv = a * sq * size, b * sq * size
        q = [p - av - bv, p + av - bv, p + av + bv, p - av + bv]
        nn = bend((p - centre) * np.array([1.0, aspect, 1.0]))
        cards.add([q[0], q[1], q[2], q[0], q[2], q[3]], nn, [(0, 1), (1, 1), (1, 0), (0, 1), (1, 0), (0, 0)])
    # limbs from the top of the trunk (below the crown) into the lobes
    for i in range(int(rng.integers(3, 5))):
        th = rng.uniform(0, 2 * math.pi) + i * 2 * math.pi / 4
        a = np.array([0.0, -0.12, 0.0])
        b = np.array([0.42 * math.cos(th), rng.uniform(0.35, 0.5), 0.42 * math.sin(th)])
        ax = (b - a) / np.linalg.norm(b - a)
        u = np.cross(ax, [0.0, 0.0, 1.0] if abs(ax[2]) < 0.9 else [1.0, 0.0, 0.0])
        u /= np.linalg.norm(u)
        w = np.cross(ax, u)
        ring = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, 7)[:-1]]
        r0, r1 = 0.035, 0.012
        for (c0, s0), (c1, s1) in zip(ring, ring[1:] + ring[:1]):
            pa0, pb0 = a + (u * c0 + w * s0) * r0, a + (u * c1 + w * s1) * r0
            pa1, pb1 = b + (u * c0 + w * s0) * r1, b + (u * c1 + w * s1) * r1
            na, nb = u * c0 + w * s0, u * c1 + w * s1
            limbs.add([pa0, pb0, pb1, pa0, pb1, pa1], [na, nb, nb, na, nb, na],
                      [(0, 0), (0.17, 0), (0.17, 1), (0, 0), (0.17, 1), (0, 1)])
    return leaves, cards, limbs


def trunk_prototype(sides=10):
    """A tapered trunk in a unit frame: radius 1 at y = 0, 0.6 at y = 1 (the generator's taper), glTF axes."""
    p = Part()
    ring = [(math.cos(t), math.sin(t)) for t in np.linspace(0, 2 * math.pi, sides + 1)[:-1]]
    for k, ((c0, s0), (c1, s1)) in enumerate(zip(ring, ring[1:] + ring[:1])):
        a0, b0 = np.array([c0, 0, s0]), np.array([c1, 0, s1])
        a1, b1 = np.array([0.6 * c0, 1, 0.6 * s0]), np.array([0.6 * c1, 1, 0.6 * s1])
        na, nb = np.array([c0, 0.25, s0]), np.array([c1, 0.25, s1])
        u0, u1 = 2 * k / sides, 2 * (k + 1) / sides
        p.add([a0, b1, b0, a0, a1, b1], [na, nb, nb, na, na, nb], [(u0, 3), (u1, 0), (u1, 3), (u0, 3), (u0, 0), (u1, 0)])
    return p


TUFT_INSET = 0.06      # m: a tuft strip's line lies this far inside the lawn's edge (its local z = 0)
TUFT_BASE_OUT = 0.035  # m: no blade base further out than this from the strip's line (2.5 cm inside the edge)
TUFT_TEX_W = gt.TUFT_TILE_M   # m of card width one tuft texture covers (it repeats along a card)
TUFT_CUTOFF = 0.4      # alpha cut-off: below glTF's default 0.5, so thin blades survive the coarser mip levels


def tuft_prototype(seed: int, length: float = 1.0):
    """A strip of lawn edge `length` m long along local x (glTF axes), standing on y = 0, the walk on its +z side
    and the lawn's edge at z = TUFT_INSET: a low fringe of cards along the edge and small crossed clumps, every
    blade base on the lawn (z <= TUFT_BASE_OUT), the blades leaning out so their tips reach up to 3 cm over the walk.

    Every card is written twice, once in each winding, both with the normal straight up, for a single-sided
    material: both sides are lit as the lawn under them is. A double-sided material cannot do that: the renderer
    reverses the normal on a back face (glTF 2.0 `doubleSided`; glTFast's shader graphs flip it with Is Front Face,
    three.js does the same), so an up normal became a down normal on every back face, lit like the underside of
    the lawn. That drew the old tufts as dark blobs in Unity and in the web viewer."""
    rng = np.random.default_rng(seed)
    p = Part()
    up = (0.0, 1.0, 0.0)
    tex_w = TUFT_TEX_W

    def card(x0, z0, half, ang, h, lean):
        dx, dz = math.cos(ang) * half, math.sin(ang) * half
        z0 = min(z0, TUFT_BASE_OUT - abs(dz))                       # both base corners on the lawn
        a, b = np.array([x0 - dx, 0.0, z0 - dz]), np.array([x0 + dx, 0.0, z0 + dz])
        top = np.array([rng.normal(0, 0.006), h, lean])
        q = [a, b, b + top, a + top]
        u0 = rng.uniform(0, 1)
        uw = 2 * half / tex_w                                        # blades keep their width in metres
        uv = [(u0, 1.0), (u0 + uw, 1.0), (u0 + uw, 0.0), (u0, 0.0)]
        for order in ((0, 1, 2, 0, 2, 3), (0, 2, 1, 0, 3, 2)):      # front, then back
            p.add([q[i] for i in order], up, [uv[i] for i in order])

    L = float(length)
    nf, nc = max(2, round(4 * L)), max(3, round(6 * L))
    # the fringe: four cards a metre along the edge, overlapping, leaning out by 15 to 30 degrees
    for x0 in np.linspace(-0.375 * L, 0.375 * L, nf) + rng.uniform(-0.04, 0.04, nf) * L:
        h = rng.uniform(0.06, 0.10)
        card(x0, rng.uniform(-0.03, 0.0), rng.uniform(0.15, 0.2) * min(1.0, 1.2 * L), rng.normal(0, 0.08), h,
             h * rng.uniform(0.27, 0.55))
    # clumps: two cards crossing, seen from along the walk too; six a metre
    for x0 in np.linspace(-0.42 * L, 0.42 * L, nc) + rng.uniform(-0.05, 0.05, nc) * L:
        z0 = rng.uniform(-0.05, 0.0)
        a1 = rng.uniform(0, math.pi)
        h = rng.uniform(0.07, 0.12)
        for ang in (a1, a1 + math.pi / 2):
            card(x0, z0, rng.uniform(0.05, 0.08), ang, h * rng.uniform(0.9, 1.1), h * rng.uniform(0.15, 0.4))
    return p


def tuft_bases(proto: Part) -> np.ndarray:
    """The prototype's blade-base corners (local glTF axes, y = 0): what must stand on the lawn."""
    P = proto.arrays()[0]
    return np.unique(np.round(P[np.abs(P[:, 1]) < 1e-9], 6), axis=0)


def quat_rotate(Q, V):
    """Rotate vectors V (k, m, 3) by quaternions Q (k, 4: x, y, z, w)."""
    u, w = Q[:, None, :3], Q[:, None, 3:4]
    return V + 2 * np.cross(u, np.cross(u, V) + w * V)


# ---- glTF ------------------------------------------------------------------------------------------------

def to_gl(P):
    """Campus (e, n, u) -> glTF (X, Y, Z) = (-e, u, n)."""
    P = np.asarray(P, float)
    return np.c_[-P[:, 0], P[:, 2], P[:, 1]]


def srgb_to_linear(c):
    c = np.asarray(c, float) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


class Glb:
    """A small writer over pygltflib: one buffer, embedded images, samplers that repeat."""

    def __init__(self, generator: str, copyright_: str):
        import pygltflib as gl
        self.gl = gl
        self.g = gl.GLTF2(asset=gl.Asset(version="2.0", generator=generator, copyright=copyright_,
                                          extras={"units": "metres", "axes": "X = -east, Y = up, Z = north (right-handed)",
                                                  "simulation_only": True}))
        self.g.scene = 0
        self.g.scenes = [gl.Scene(name="ground", nodes=[])]
        self.g.samplers = [gl.Sampler(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=10497),
                           gl.Sampler(magFilter=9729, minFilter=9987, wrapS=33071, wrapT=33071)]
        self.blob = bytearray()
        self.tex_bytes = {}
        self.stats = {"triangles_stored": 0, "triangles_drawn": 0, "vertices": 0}

    def _view(self, data: bytes, target=None) -> int:
        while len(self.blob) % 4:
            self.blob.append(0)
        v = self.gl.BufferView(buffer=0, byteOffset=len(self.blob), byteLength=len(data))
        if target:
            v.target = target
        self.blob += data
        self.g.bufferViews.append(v)
        return len(self.g.bufferViews) - 1

    def _acc(self, arr, ctype, kind, target=None, normalized=False, bounds=False) -> int:
        arr = np.ascontiguousarray(arr)
        a = self.gl.Accessor(bufferView=self._view(arr.tobytes(), target), componentType=ctype, count=int(len(arr)),
                             type=kind)
        if normalized:
            a.normalized = True
        if bounds:
            a.min = [float(v) for v in arr.min(0)]
            a.max = [float(v) for v in arr.max(0)]
        self.g.accessors.append(a)
        return len(self.g.accessors) - 1

    def _normals(self, q) -> int:
        """Normals as KHR_mesh_quantization's signed bytes (c / 127, padded to 4 bytes a vertex): a third of the
        float bytes, at most 0.5 deg off; glTFast and Blender read them."""
        b = np.zeros((len(q), 4), np.int8)
        b[:, :3] = q
        a = self.gl.Accessor(bufferView=self._view(b.tobytes(), 34962), componentType=5120, normalized=True,
                             count=int(len(q)), type="VEC3")
        self.g.bufferViews[a.bufferView].byteStride = 4
        self.g.accessors.append(a)
        return len(self.g.accessors) - 1

    def texture(self, name: str, data: bytes, mime: str, clamp=False) -> int:
        self.g.images.append(self.gl.Image(name=name, mimeType=mime, bufferView=self._view(data)))
        self.g.textures.append(self.gl.Texture(name=name, sampler=1 if clamp else 0, source=len(self.g.images) - 1))
        self.tex_bytes[name] = len(data)
        return len(self.g.textures) - 1

    def material(self, name, base_tex=None, normal_tex=None, rough=0.9, factor=(1, 1, 1, 1), alpha=None,
                 double=False, normal_scale=1.0, cutoff=0.5) -> int:
        gl = self.gl
        pbr = gl.PbrMetallicRoughness(baseColorFactor=[float(v) for v in factor], metallicFactor=0.0,
                                      roughnessFactor=float(rough))
        if base_tex is not None:
            pbr.baseColorTexture = gl.TextureInfo(index=base_tex)
        m = gl.Material(name=name, pbrMetallicRoughness=pbr, doubleSided=bool(double))
        if normal_tex is not None:
            m.normalTexture = gl.NormalMaterialTexture(index=normal_tex, scale=float(normal_scale))
        if alpha == "MASK":
            m.alphaMode, m.alphaCutoff = "MASK", float(cutoff)
        self.g.materials.append(m)
        return len(self.g.materials) - 1

    def mesh(self, name, prims, gl_axes=False) -> tuple:
        """prims: [(Part, material)]. Welds equal corners; splits into primitives of at most 65,535 vertices
        (16-bit indices). Returns (mesh index, triangles)."""
        out, ntri = [], 0
        for part, mat in prims:
            if not len(part):
                continue
            P, N, UV, C = part.arrays()
            if not gl_axes:
                P, N = to_gl(P), to_gl(N)
            N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-15)
            ntris = len(P) // 3
            step = 21845
            for t0 in range(0, ntris, step):
                sl = slice(3 * t0, 3 * min(ntris, t0 + step))
                cols = [np.round(P[sl], 5), np.clip(np.round(N[sl] * 127.0), -127, 127), np.round(UV[sl], 5)]
                if C is not None:
                    cols.append(np.round(C[sl] * 255))
                rows = np.ascontiguousarray(np.concatenate(cols, 1).astype(np.float32)) + 0.0
                uniq, inv = np.unique(rows.view([("", rows.dtype)] * rows.shape[1]), return_inverse=True)
                Vt = uniq.view(rows.dtype).reshape(-1, rows.shape[1])
                attr = self.gl.Attributes(POSITION=self._acc(Vt[:, 0:3].astype(np.float32), 5126, "VEC3", 34962, bounds=True),
                                          NORMAL=self._normals(Vt[:, 3:6]),
                                          TEXCOORD_0=self._acc(Vt[:, 6:8].astype(np.float32), 5126, "VEC2", 34962))
                if C is not None:
                    attr.COLOR_0 = self._acc(np.clip(Vt[:, 8:12], 0, 255).astype(np.uint8), 5121, "VEC4", 34962, normalized=True)
                idx = self._acc(inv.reshape(-1).astype(np.uint16), 5123, "SCALAR", 34963)
                out.append(self.gl.Primitive(attributes=attr, indices=idx, material=mat, mode=4))
                ntri += len(inv) // 3
                self.stats["vertices"] += len(Vt)
        self.g.meshes.append(self.gl.Mesh(name=name, primitives=out))
        self.stats["triangles_stored"] += ntri
        return len(self.g.meshes) - 1, ntri

    def node(self, name, mesh=None, children=None, instances=None, extras=None) -> int:
        n = self.gl.Node(name=name)
        if mesh is not None:
            n.mesh = mesh
        if children:
            n.children = list(children)
        if extras:
            n.extras = extras
        if instances is not None:
            T, Q, S = instances
            n.extensions = {"EXT_mesh_gpu_instancing": {"attributes": {
                "TRANSLATION": self._acc(T.astype(np.float32), 5126, "VEC3", bounds=True),
                "ROTATION": self._acc(Q.astype(np.float32), 5126, "VEC4"),
                "SCALE": self._acc(S.astype(np.float32), 5126, "VEC3")}}}
        self.g.nodes.append(n)
        return len(self.g.nodes) - 1

    def write(self, path: Path, root: int) -> int:
        gl = self.gl
        self.g.scenes[0].nodes = [root]
        while len(self.blob) % 4:
            self.blob.append(0)
        self.g.buffers = [gl.Buffer(byteLength=len(self.blob))]
        ext = ["KHR_mesh_quantization"] if any(a.componentType == 5120 for a in self.g.accessors) else []
        if any(n.extensions and "EXT_mesh_gpu_instancing" in n.extensions for n in self.g.nodes):
            ext.append("EXT_mesh_gpu_instancing")
        if ext:
            self.g.extensionsUsed = list(ext)
            self.g.extensionsRequired = list(ext)
        self.g.set_binary_blob(bytes(self.blob))
        self.g.save_binary(str(path))
        return path.stat().st_size


def yaw_quat(theta):
    """Quaternion (x, y, z, w) for a turn of theta about glTF +Y."""
    return np.array([0.0, math.sin(theta / 2), 0.0, math.cos(theta / 2)])


# ---- the build -------------------------------------------------------------------------------------------

def vertical_quads(segs, normals, z0, z1, tile):
    """Upright quads on segments (k, 4: e0, n0, e1, n1) facing `normals` (k, 2), from z0 to z1 (numbers or arrays)."""
    a, b = segs[:, :2], segs[:, 2:]
    right = np.c_[b[:, 1] - a[:, 1], -(b[:, 0] - a[:, 0])]
    flip = np.sum(right * normals, 1) < 0
    a2, b2 = np.where(flip[:, None], b, a), np.where(flip[:, None], a, b)
    z0 = np.broadcast_to(np.asarray(z0, float), (len(segs),))
    z1 = np.broadcast_to(np.asarray(z1, float), (len(segs),))
    A0, B0 = np.c_[a2, z0], np.c_[b2, z0]
    A1, B1 = np.c_[a2, z1], np.c_[b2, z1]
    P = np.stack([A0, B0, B1, A0, B1, A1], 1).reshape(-1, 3)
    N = np.repeat(np.c_[normals, np.zeros(len(segs))], 6, axis=0)
    d = b2 - a2
    t = d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-15)
    s = np.repeat(t, 6, axis=0)
    u = (P[:, 0] * s[:, 0] + P[:, 1] * s[:, 1]) / tile
    return P, N, np.c_[u, -P[:, 2] / tile]


def curb_faces(faces, R, top, tile):
    """The curb's upright faces, from the road (0) to `top`, along the visible stretches of the curb line merged
    into polylines: normals smoothed between segments that turn by less than 50 degrees, u along the curb in
    metres, so neighbouring quads share their corners."""
    merged = shapely.line_merge(MultiLineString([[(a, b), (c, d)] for a, b, c, d in faces]))
    shapely.prepare(R)
    P, N, UV = [], [], []
    for ln in shapely.get_parts(merged):
        c = np.asarray(ln.coords)
        if len(c) < 2:
            continue
        d = c[1:] - c[:-1]
        L = np.linalg.norm(d, axis=1)
        keep = np.r_[True, L > 1e-6]
        c = c[keep]
        if len(c) < 2:
            continue
        d = c[1:] - c[:-1]
        L = np.linalg.norm(d, axis=1)
        n = np.c_[d[:, 1], -d[:, 0]] / L[:, None]
        mid = (c[1:] + c[:-1]) / 2
        inn = shapely.contains_xy(R, mid[:, 0] + n[:, 0] * 0.01, mid[:, 1] + n[:, 1] * 0.01)
        n[inn] *= -1
        s = np.r_[0.0, np.cumsum(L)] / tile
        k = len(d)
        for i in range(k):
            ends = []
            for j, other in ((i, i - 1), (i + 1, i + 1)):
                if 0 <= other < k and other != i and float(np.dot(n[i], n[other])) > math.cos(math.radians(50)):
                    v = n[i] + n[other]
                    ends.append(v / np.linalg.norm(v))
                else:
                    ends.append(n[i])
            a, b = c[i], c[i + 1]
            na, nb = ends
            right = np.array([b[1] - a[1], -(b[0] - a[0])])
            if np.dot(right, n[i]) < 0:                       # wind the quad so its front faces the road
                a, b, na, nb, sa, sb = b, a, nb, na, s[i + 1], s[i]
            else:
                sa, sb = s[i], s[i + 1]
            A0, B0, A1, B1 = (a[0], a[1], 0.0), (b[0], b[1], 0.0), (a[0], a[1], top), (b[0], b[1], top)
            P += [A0, B0, B1, A0, B1, A1]
            N += [(na[0], na[1], 0), (nb[0], nb[1], 0), (nb[0], nb[1], 0), (na[0], na[1], 0), (nb[0], nb[1], 0), (na[0], na[1], 0)]
            UV += [(sa, 0.0), (sb, 0.0), (sb, -top / tile), (sa, 0.0), (sb, -top / tile), (sa, -top / tile)]
    return np.array(P), np.array(N), np.array(UV)


def boundary_segments(geom, inside_geom, clip=None):
    """Outline segments of geom (optionally only inside `clip`), each with its normal pointing out of inside_geom."""
    lines = geom.boundary if clip is None else shapely.intersection(geom.boundary, clip)
    segs = []
    for ln in shapely.get_parts(lines):
        if ln.geom_type != "LineString":
            continue
        c = np.asarray(ln.coords)
        segs.append(np.c_[c[:-1], c[1:]])
    if not segs:
        return np.zeros((0, 4)), np.zeros((0, 2))
    S = np.concatenate(segs)
    d = S[:, 2:] - S[:, :2]
    L = np.linalg.norm(d, axis=1)
    S, d, L = S[L > 1e-5], d[L > 1e-5], L[L > 1e-5]
    n = np.c_[d[:, 1], -d[:, 0]] / L[:, None]
    mid = (S[:, :2] + S[:, 2:]) / 2
    shapely.prepare(inside_geom)
    inn = shapely.contains_xy(inside_geom, mid[:, 0] + n[:, 0] * 0.005, mid[:, 1] + n[:, 1] * 0.005)
    n[inn] *= -1
    return S, n


def tuft_places(reg, inp: Inputs, seed: int, zone, lawn_z: float, spacing=1.0, limit=9000):
    """Points TUFT_INSET inside the lawn's edge where it meets a walk or a curb, inside `zone`: (e, n, u, yaw), yaw
    the direction along the edge with the lawn on its left."""
    rng = np.random.default_rng(seed)
    lawnish = reg["LAWN"]
    hard = shapely.union_all([reg["WALK_ALL"], reg["CURB_TOP"], reg["CHAMF"]])
    near = shapely.intersection(lawnish.boundary, zone)
    edge = shapely.intersection(near, shapely.intersection(hard, zone).buffer(0.03))
    if edge.geom_type == "MultiLineString":
        edge = shapely.line_merge(edge)
    shapely.prepare(lawnish)
    out = []
    for ln in shapely.get_parts(edge):
        if ln.geom_type != "LineString" or ln.length < spacing:
            continue
        ds = np.arange(spacing / 2, ln.length - spacing / 2 + 1e-9, spacing)
        if not len(ds):
            continue
        # the strip lies along the chord of the stretch of edge it covers, TUFT_INSET inside both that chord and the
        # edge's own middle (whichever is further in), so a gently curving edge keeps it on the lawn
        p = shapely.get_coordinates(shapely.line_interpolate_point(ln, ds))
        a = shapely.get_coordinates(shapely.line_interpolate_point(ln, ds - spacing / 2))
        b = shapely.get_coordinates(shapely.line_interpolate_point(ln, ds + spacing / 2))
        t = b - a
        t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-12
        nrm = np.c_[-t[:, 1], t[:, 0]]
        left = shapely.contains_xy(lawnish, p[:, 0] + nrm[:, 0] * 0.1, p[:, 1] + nrm[:, 1] * 0.1)
        nrm[~left] *= -1
        t[~left] *= -1                                              # the lawn on the left of the strip
        mid = (a + b) / 2
        deeper = np.maximum(0.0, ((p - mid) * nrm).sum(1))
        pos = mid + nrm * (TUFT_INSET + deeper)[:, None]
        ok = shapely.contains_xy(lawnish, pos[:, 0], pos[:, 1])
        u = np.full(len(pos), lawn_z)
        yaw = np.arctan2(t[:, 1], t[:, 0])
        out.append(np.c_[pos, u, yaw][ok])
    pts = np.concatenate(out) if out else np.zeros((0, 4))
    if len(pts) > limit:
        pts = pts[np.sort(rng.choice(len(pts), limit, replace=False))]
    return pts


def git_sha() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


def build(src: Path, truth_dir: Path, out_dir: Path, seed: int = 0, tufts: bool = True, crowns: int = 8) -> dict:
    t0 = time.time()
    inp = Inputs(src, truth_dir)
    reg = build_regions(inp)
    segs = walk_segments(inp)
    trees = tree_table(inp)
    curb, turf_u = inp.curb, inp.turf_u
    log(f"{len(segs)} walkway runs, {len(trees)} trees; textures ...")
    tex = gt.make_all(seed)
    glb = Glb("tools/unity_look/ground.py", "PNW campus delivery robot team; procedural textures and shapes, no imagery")
    T = {}
    mats_used = []
    for name, t in tex.items():
        alb = gt.encode(t["albedo"], "png" if t["alpha"] else "jpeg", 85)
        T[name] = {"albedo": glb.texture(f"ground_{name}_albedo", alb, "image/png" if t["alpha"] else "image/jpeg"),
                   "normal": None, "tile": t["tile_m"]}
        if t.get("normal") is not None:
            nm = t["normal"]
            if nm.width > 512:                                   # normal detail at 8 mm a pixel is plenty
                nm = nm.resize((512, nm.height * 512 // nm.width), Image.LANCZOS)
            T[name]["normal"] = glb.texture(f"ground_{name}_normal", gt.encode(nm, "jpeg", 88), "image/jpeg")
    white_lin = float(srgb_to_linear(238))
    yellow = srgb_to_linear((232, 184, 40)) / white_lin
    blue = srgb_to_linear((40, 92, 170)) / white_lin           # accessible-bay blue: a guess, close to US practice

    def mat(name, tname, rough, factor=(1, 1, 1, 1), alpha=None, double=False, normal_scale=1.0, cutoff=0.5):
        mats_used.append({"name": name, "source": f"procedural, tools/unity_look/ground_textures.py ({tname})",
                          "tile_m": float(T[tname]["tile"]), "pixels": int(tex[tname]["albedo"].width)})
        return glb.material(name, T[tname]["albedo"], T[tname]["normal"], rough, factor, alpha, double, normal_scale, cutoff)

    M = {"grass": mat("ground_grass", "grass", 0.93),
         "walk": mat("ground_walk_concrete", "walk", 0.86),
         "plaza": mat("ground_plaza_concrete", "plaza", 0.82),
         "pavers": mat("ground_brick_pavers", "pavers", 0.9),
         "ring": mat("ground_brick_ring", "pavers", 0.9, (0.86, 0.6, 0.5, 1)),     # red-brown brick: a guess
         "pad": mat("ground_pad_concrete", "plaza", 0.84, (0.93, 0.93, 0.93, 1)),
         "slab": mat("ground_building_slab", "plaza", 0.88, (0.78, 0.78, 0.77, 1)),   # plain grey concrete: chosen
         "road": mat("ground_asphalt_road", "asphalt", 0.9, (0.82, 0.82, 0.84, 1)),
         "street": mat("ground_concrete_street", "street", 0.85),
         "park": mat("ground_asphalt_car_park", "asphalt", 0.92),
         "curb": mat("ground_curb_concrete", "curb", 0.8),
         "curb_yellow": mat("ground_curb_yellow", "curb", 0.7, (float(yellow[0]), float(yellow[1]), float(yellow[2]), 1.0)),
         "domes": mat("ground_warning_domes", "domes", 0.72),
         "white": mat("ground_paint_white", "paint", 0.62),
         "yellow": mat("ground_paint_yellow", "paint", 0.62, (float(yellow[0]), float(yellow[1]), float(yellow[2]), 1.0)),
         "blue": mat("ground_paint_blue", "paint", 0.62, (float(blue[0]), float(blue[1]), float(blue[2]), 1.0)),
         "bark": mat("ground_bark", "bark", 0.95),
         "leaves": mat("ground_leaves", "leaves", 0.85, (0.72, 0.75, 0.72, 1)),   # the crown's shaded inside
         "cards": mat("ground_leaf_cards", "leaf_card", 0.85, alpha="MASK", double=True)}
    tile = {k: T[k]["tile"] for k in T}
    nodes, notes = [], []

    def add_node(name, category, surface, prims, instances=None, gl_axes=False, extra=None):
        mi, ntri = glb.mesh(name, prims, gl_axes=gl_axes)
        ni = glb.node(name, mesh=mi, instances=instances)
        count = 0 if instances is None else len(instances[0])
        glb.stats["triangles_drawn"] += ntri * max(1, count)
        nodes.append({"index": ni, "name": name, "category": category, "render": True, "collider": "none",
                      "surface": surface, "static": True, "triangles": int(ntri), "instances": int(count),
                      # every node has the same keys (JsonUtility): the building a slab lies under, or ""
                      "building_id": (extra or {}).get("building_id", "")})
        log(f"  {name}: {ntri} triangles" + (f" x {count} instances" if count else ""))

    # lawns: turf (the lawn's own surface), lawn at walk level (along curbs), the edge skirts
    tr = [(t["e"], t["n"], t["h"], t["cr"]) for t in trees]
    tint_l = lawn_tint(tr, seed + 11)
    shade_zone = shapely.union_all([shapely.Point(t["e"], t["n"]).buffer(t["cr"] + 1.0, 8) for t in trees])
    uv_g = planar_uv(tile["grass"])
    # The lawn is one surface halfway between the generator's two lawn levels (turf 1.5 cm above the walks, and
    # walk level within 1 m of curbs and ramps): 7.5 mm from either, inside the 0.01 m rule, with no staircase
    # along the turf's 0.5 m cells. Walk, plaza and curb-top corners on the lawn's edge take the lawn's height,
    # so nothing has a gap; the walks tilt by at most 7.5 mm towards their edges.
    lawn_z = (curb + turf_u) / 2
    shapely.prepare(reg["LAWN"])

    def edge_z(base):
        def f(e, n):
            z = base(e, n) if callable(base) else np.full(len(e), float(base))
            return np.where(shapely.dwithin(reg["LAWN"], shapely.points(e, n), 1e-6), lawn_z, z)
        return f
    lawn = Part()
    lawn.add(*flat(triangulate_cells(reg["LAWN"], LAWN_CELL, shade_zone, LAWN_FINE), lawn_z, uv_g, tint_l))
    S, n = boundary_segments(reg["R"], reg["R"], clip=shapely.difference(box(*BOX).buffer(0.01), box(*BOX).buffer(-0.01)))
    if len(S):
        P, N, UV = vertical_quads(S, n, 0.0, lawn_z, tile["grass"])
        lawn.add(P, N, UV, tint_l(P[:, 0], P[:, 1]))
    add_node("ground_lawn", "lawn", "lawn", [(lawn, M["grass"])])

    # the slab-on-grade under each building (plain concrete, no lawn): SLAB_DOWN under walk level, so that it does not
    # flicker with the building's own floor and door sills there, or the lawn's height where the generator's turf reaches
    # in under the outline (its raster edge), so it stays within the 0.01 m rule; the step is under the walls. One node
    # a building (`building_id`): the interiors layer hides the slab of a building it furnishes, so its own lowest
    # floor is the floor (docs/unity/layers.md).
    shapely.prepare(reg["TURF"])

    def slab_part(geom, z):
        on_turf = clean(shapely.intersection(geom, reg["TURF"]), 1e-6)
        off = clean(shapely.difference(geom, on_turf), 1e-6)
        part = Part()
        part.add(*flat(triangulate_cells(off, LAWN_CELL), z, uv_s))
        if not on_turf.is_empty:
            part.add(*flat(tri_geom(on_turf), lawn_z, uv_s))
        return part
    uv_s = planar_uv(tile["plaza"])
    slab_area = 0.0
    for bid, geom in sorted(reg["SLABS"].items()):
        add_node(f"ground_slab_{bid}", "building_slab", "building", [(slab_part(geom, curb - SLAB_DOWN), M["slab"])],
                 extra={"building_id": bid})
        slab_area += geom.area
    if not reg["OPEN_SLAB"].is_empty:
        add_node("ground_slab_open_floors", "open_floor_slab", "walk",
                 [(slab_part(reg["OPEN_SLAB"], edge_z(curb)), M["slab"])])
    notes.append(f"building slabs: the ground inside {len(reg['SLABS'])} building outlines ({slab_area:.0f} m2, courtyards "
                 f"and open ground floors left out) is plain concrete (ground_slab_<building id>), not lawn; "
                 f"{reg['OPEN_SLAB'].area:.1f} m2 of lawn under open ground floors is concrete too (ground_slab_open_floors)")
    far = Part()
    far.add(*flat(tri_geom(shapely.difference(box(*PLANE), box(*BOX))), 0.0, uv_g,
                  lambda e, n: np.c_[np.full((len(e), 3), 0.84), np.ones(len(e))]))
    add_node("ground_far", "ground_far", "none", [(far, M["grass"])])

    # walks along their runs, plazas and what no run claims
    pieces, rest = walk_pieces(reg["WALK_ALL"], segs)
    walks, plazas, pavers, rings = Part(), Part(), Part(), Part()
    paver_walks = {pv["walk"] for pv in inp.extra["ground"].get("pavers") or []}   # walks seen to be brick pavers
    RING = paver_rings(inp, reg["WALK_ALL"])                     # brick bands laid into a plaza: cut out of it
    for piece, a, ang, kind, name in pieces:
        if not RING.is_empty:
            piece = clean(shapely.difference(piece, RING), 0.005)
        if name in paver_walks:
            pavers.add(*flat(tri_geom(piece), edge_z(curb), planar_uv(tile["pavers"], ang, a)))
        elif kind == "pedestrian":
            plazas.add(*flat(tri_geom(piece), edge_z(curb), planar_uv(tile["plaza"], ang, a)))
        else:
            walks.add(*flat(tri_geom(piece), edge_z(curb), planar_uv(tile["walk"], ang, a)))
    if not RING.is_empty:
        rest = clean(shapely.difference(rest, RING), 0.005)
        rings.add(*flat(tri_geom(RING), edge_z(curb), planar_uv(tile["pavers"])))
        notes.append(f"brick paver rings laid into plazas (markings kind paver_ring): {RING.area:.1f} m2")
    plazas.add(*flat(tri_geom(rest), edge_z(curb), planar_uv(tile["plaza"])))
    add_node("ground_walks", "walk", "walk", [(walks, M["walk"])])
    add_node("ground_plazas", "plaza", "walk", [(plazas, M["plaza"])] + ([(pavers, M["pavers"])] if len(pavers) else [])
             + ([(rings, M["ring"])] if len(rings) else []))

    # curb ramps and warning strips
    ramps, strips, grades = Part(), Part(), Part()
    rshapes = [shapely.union(rp["quad"], rp["landing"]) for rp in reg["ramps"]]
    rtree = shapely.STRtree(rshapes)

    def zr(e, n, lift=0.0):                                    # the highest ramp surface there (as the collision)
        z = ramp_height_at(reg["ramps"], np.c_[e, n], curb)
        if np.isnan(z).any():
            raise SystemExit(f"{int(np.isnan(z).sum())} ramp corners outside every ramp")
        return z + lift
    n_overlap = 0
    for k, rp in enumerate(reg["ramps"]):
        (bx, by), (ux, uy) = rp["b"], rp["u"]
        ang = math.atan2(uy, ux)
        others = [j for j in rtree.query(rshapes[k]) if j != k]
        over = shapely.intersection(rshapes[k], shapely.union_all([rshapes[j] for j in others])) if others else Polygon()
        if over.area > 1e-6:
            # where two ramps cross, the collision is the higher of the two: a crease where both slope, a step at
            # the edge of one. Cut along every outline of the other (steps fall on triangle edges, and `nudge`
            # gives each side its own height) and into 0.15 m cells (a crease costs at most 6 mm)
            n_overlap += 1
            cutters = [g for j in others for g in (reg["ramps"][j]["quad"], reg["ramps"][j]["landing"])]

            def split(geom):
                parts = polys(geom)
                for c in cutters:
                    parts = [q for p_ in parts for q in polys(shapely.intersection(p_, c)) + polys(shapely.difference(p_, c))]
                return [q for q in parts if q.area > 1e-9]
            tri = lambda g_: np.concatenate([triangulate_cells(q, 0.15) for q in split(g_)] or [np.zeros((0, 3, 2))])  # noqa: E731
        else:
            tri = tri_geom
        if rp["grade"]:
            # lawn graded down to the street; where the surface maps have pavement on it (a walk meeting the
            # street), walk
            paved = clean(shapely.intersection(rp["surface"], reg["PAV"]), 1e-6)
            grades.add(*flat(tri(clean(shapely.difference(rp["surface"], paved), 1e-6)), zr, uv_g, tint_l,
                             normals="faces", nudge=1e-3))
            ramps.add(*flat(tri(paved), zr, planar_uv(tile["walk"], ang, (bx, by)), normals="faces", nudge=1e-3))
            continue
        surf_t, strip_t = tri(rp["surface"]), tri(rp["strip_v"])
        ramps.add(*flat(surf_t, zr, planar_uv(tile["walk"], ang, (bx, by)), normals="faces", nudge=1e-3))
        strips.add(*flat(strip_t, lambda e, n: zr(e, n, STRIP_LIFT), planar_uv(tile["domes"], ang, (bx, by)), normals="faces",
                         nudge=1e-3))
    if n_overlap:
        notes.append(f"{n_overlap} curb ramps overlap another; there the surface follows the higher of the two, as the collision does")
    add_node("ground_ramps", "curb_ramp", "walk", [(ramps, M["walk"])])
    add_node("ground_warning_domes", "warning_strip", "walk", [(strips, M["domes"])])
    n_grades = sum(1 for rp in reg["ramps"] if rp["grade"])
    if n_grades:
        add_node("ground_grades", "lawn_grade", "lawn", [(grades, M["grass"])])
        notes.append(f"{n_grades} street edges with no curb (truth.json ground.grades): lawn sloping from the street up "
                     "to the raised level, as the collision; no warning strip")

    # asphalt, pads and paint
    white, yel, blu, pnotes = paint_regions(inp, reg, segs)
    notes += pnotes
    paint = shapely.union_all([white, yel, blu])
    asph = clean(shapely.difference(reg["ASPH"], paint), 1e-4)
    park = clean(shapely.intersection(asph, reg["PARK"]), 1e-3)
    road = clean(shapely.difference(asph, reg["PARK"]), 1e-4)
    tint_r = road_tint(seed + 12)
    roads, parks, pads, concs = Part(), Part(), Part(), Part()
    cpieces = concrete_streets(inp, road)
    for piece, a, ang in cpieces:
        concs.add(*flat(triangulate_cells(piece, ROAD_CELL), 0.0, planar_uv(tile["street"], ang, a), tint_r))
    if cpieces:
        road = clean(shapely.difference(road, shapely.union_all([p for p, _, _ in cpieces])), 1e-4)
        notes.append(f"concrete streets: {sum(p.area for p, _, _ in cpieces):.0f} m2 ({', '.join(CONCRETE_STREETS)})")
    uv_a = planar_uv(tile["asphalt"])
    roads.add(*flat(triangulate_cells(road, ROAD_CELL), 0.0, uv_a, tint_r))
    parks.add(*flat(triangulate_cells(park, ROAD_CELL), 0.0, uv_a, tint_r))
    pads.add(*flat(tri_geom(clean(shapely.difference(reg["PADS"], paint), 1e-4)), 0.0, planar_uv(tile["plaza"])))
    add_node("ground_roads", "road", "road", [(roads, M["road"])] + ([(concs, M["street"])] if len(concs) else []))
    add_node("ground_car_parks", "car_park", "road", [(parks, M["park"])])
    add_node("ground_pads", "pad", "road", [(pads, M["pad"])])
    if not reg["LOWL"].is_empty:                               # lawn as low as the car surface beside it
        low = Part()
        low.add(*flat(tri_geom(reg["LOWL"]), 0.0, uv_g, tint_l))
        add_node("ground_lawn_low", "lawn_low", "lawn", [(low, M["grass"])])
        notes.append(f"lawn at road level (ground.lawn_at_road_level): {reg['LOWL'].area:.0f} m2")
    pw, py, pb = Part(), Part(), Part()
    pw.add(*flat(tri_geom(white), PAINT_LIFT, planar_uv(tile["paint"])))
    py.add(*flat(tri_geom(yel), PAINT_LIFT, planar_uv(tile["paint"])))
    pb.add(*flat(tri_geom(blu), PAINT_LIFT, planar_uv(tile["paint"])))
    # the blue of the accessible bays rides in the white paint's node (the ground check knows the paint nodes)
    add_node("ground_paint_white", "paint", "road", [(pw, M["white"])] + ([(pb, M["blue"])] if len(pb) else []))
    add_node("ground_paint_yellow", "paint", "road", [(py, M["yellow"])])

    # curbs: faces up to the chamfer, the chamfer, the curb's top; yellow where the photo shows the kerb painted
    cb, cy_ = Part(), Part()
    YK = yellow_kerbs(reg)
    fmid = (reg["faces"][:, :2] + reg["faces"][:, 2:]) / 2
    on_y = shapely.dwithin(YK, shapely.points(fmid), 0.02) if not YK.is_empty else np.zeros(len(fmid), bool)
    cb.add(*curb_faces(reg["faces"][~on_y], reg["R"], curb - CHAMFER, tile["curb"]))
    YB = Polygon()
    if on_y.any():
        cy_.add(*curb_faces(reg["faces"][on_y], reg["R"], curb - CHAMFER, tile["curb"]))
        YB = shapely.union_all([LineString(f.reshape(2, 2)).buffer(CURB_TOP_W + 0.05, cap_style="flat") for f in reg["faces"][on_y]])
        notes.append(f"yellow kerbs where the 2023 photo shows yellow on the kerb: {YK.length:.0f} m along the curb line, "
                     f"{int(on_y.sum())} curb face segments (face, chamfer and top)")
    lines = shapely.linestrings(reg["faces"].reshape(-1, 2, 2))
    ftree = shapely.STRtree(lines)

    def chamfer_z(e, n):
        pts = shapely.points(e, n)
        idx = ftree.nearest(pts)
        d = shapely.distance(pts, lines[idx])
        return curb - CHAMFER + np.minimum(d, CHAMFER)

    def chamfer_n(e, n):                                          # 45 degrees, towards the nearest face
        idx = ftree.nearest(shapely.points(e, n))
        fn = reg["face_n"][idx]
        v = np.c_[fn, np.ones(len(fn))]
        return v / np.linalg.norm(v, axis=1, keepdims=True)
    for part, keep in ((cb, False), (cy_, True)):
        if keep and YB.is_empty:
            continue
        ch = clean(shapely.intersection(reg["CHAMF"], YB) if keep else shapely.difference(reg["CHAMF"], YB), 1e-9)
        top = clean(shapely.intersection(reg["CURB_TOP"], YB) if keep else shapely.difference(reg["CURB_TOP"], YB), 1e-9)
        part.add(*flat(tri_geom(ch), edge_z(chamfer_z), planar_uv(tile["curb"]), normals=chamfer_n))
        part.add(*flat(tri_geom(top), edge_z(curb), planar_uv(tile["curb"])))
    add_node("ground_curbs", "curb", "curb", [(cb, M["curb"])] + ([(cy_, M["curb_yellow"])] if len(cy_) else []))

    # trees: one trunk shape and `crowns` crown shapes, placed at every measured tree (EXT_mesh_gpu_instancing)
    rng = np.random.default_rng(seed + 21)
    yaw = rng.uniform(0, 2 * math.pi, len(trees))
    tT = np.array([(-t["e"], t["u"] - 0.02, t["n"]) for t in trees])
    tS = np.array([(t["r"], t["trunk_h"] + 0.02, t["r"]) for t in trees])
    tQ = np.array([yaw_quat(a) for a in yaw])
    add_node("ground_tree_trunks", "trunk", "tree", [(trunk_prototype(), M["bark"])], instances=(tT, tQ, tS), gl_axes=True)
    proto = rng.integers(0, crowns, len(trees))
    sx = rng.uniform(0.93, 1.07, len(trees))
    for k in range(crowns):
        sel = np.nonzero(proto == k)[0]
        if not len(sel):
            continue
        lv, cd, lm = crown_prototype(seed * 100 + k)
        cT = np.array([(-trees[i]["e"], trees[i]["u"] + trees[i]["base"], trees[i]["n"]) for i in sel])
        cS = np.array([(trees[i]["cr"] * sx[i], trees[i]["h"] - trees[i]["base"], trees[i]["cr"] * (2 - sx[i])) for i in sel])
        cQ = np.array([yaw_quat(yaw[i] + 1.3) for i in sel])
        add_node(f"ground_tree_crowns_{k}", "crown", "tree", [(lv, M["leaves"]), (cd, M["cards"]), (lm, M["bark"])],
                 instances=(cT, cQ, cS), gl_axes=True)

    # grass tufts along the lawn's edge near the route (EXT_mesh_gpu_instancing; glTFast makes one object each)
    n_tufts = 0
    if tufts:
        wp = [(w["e"], w["n"]) for w in inp.manifest["route"]["waypoints"]]
        zone = LineString(wp).buffer(30.0)
        pts = tuft_places(reg, inp, seed + 31, zone, lawn_z)
        proto = tuft_prototype(seed + 41)

        def strips(pts, proto):
            # yaw_quat turns about glTF +Y, whose X is -east: the strip's local x lies along the campus direction
            # `yaw` after a turn of yaw + pi (not -yaw, which mirrors it and laid the strips across 45-degree edges),
            # and its local +z then points to the right of it, out of the lawn
            q = np.array([yaw_quat(y + math.pi) for y in pts[:, 3]]).reshape(-1, 4)
            s = np.c_[rng.uniform(0.9, 1.1, len(pts)), rng.uniform(0.8, 1.25, len(pts)), np.ones(len(pts))]
            tt = np.c_[-pts[:, 0], pts[:, 2], pts[:, 1]]
            # a strip whose blade bases would leave the lawn (round a corner, at the end of an edge) is left out
            base = quat_rotate(q, tuft_bases(proto)[None] * s[:, None]) + tt[:, None]
            on = shapely.contains_xy(reg["LAWN"], -base[..., 0].ravel(), base[..., 2].ravel()).reshape(base.shape[:2]).all(1)
            return tt[on], q[on], s[on], on
        if len(pts):
            tt, q, s, on = strips(pts, proto)
            # where a 1 m strip had to be left out (a bend, a corner) or the edge runs on past the last one, 0.5 m
            # strips fill in: one at every 0.5 m place no kept 1 m strip covers
            kept = shapely.union_all([LineString([(e - 0.5 * math.cos(y), n - 0.5 * math.sin(y)), (e + 0.5 * math.cos(y), n + 0.5 * math.sin(y))])
                                      for e, n, _, y in pts[on]])
            hp = tuft_places(reg, inp, seed + 32, zone, lawn_z, spacing=0.5)
            hp = hp[~shapely.dwithin(kept, shapely.points(hp[:, 0], hp[:, 1]), 0.1)] if len(hp) else hp
            proto_h = tuft_prototype(seed + 42, 0.5)
            th, qh, sh, onh = strips(hp, proto_h) if len(hp) else (None, None, None, np.zeros(0, bool))
            covered = int(on.sum()) + 0.5 * int(onh.sum())
            notes.append(f"grass tufts: {int(on.sum())} strips of 1 m and {int(onh.sum())} of 0.5 m along the lawn's edge "
                         f"within 30 m of the route ({covered:.0f} m); {int((~on).sum())} 1 m places and {int((~onh).sum())} "
                         f"0.5 m places left out where a blade base would stand off the lawn")
            # the material's colour is the lawn's own tint where the strips stand, so a tuft matches the grass
            at = pts[on] if on.any() else (hp[onh] if onh.any() else pts)
            tint = np.median(tint_l(at[:, 0], at[:, 1])[:, :3], 0)
            mt = mat("ground_tufts", "tuft", 0.93, (float(tint[0]), float(tint[1]), float(tint[2]), 1.0), alpha="MASK",
                     cutoff=TUFT_CUTOFF)
            if on.any():
                add_node("ground_tufts", "grass_tuft", "lawn", [(proto, mt)], instances=(tt, q, s), gl_axes=True)
            if onh.any():
                add_node("ground_tufts_short", "grass_tuft", "lawn", [(proto_h, mt)], instances=(th, qh, sh), gl_axes=True)
            n_tufts = int(on.sum()) + int(onh.sum())

    anchor = glb.node("anchor_origin")
    root = glb.node("CampusGround", children=[anchor] + [n["index"] for n in nodes],
                    extras={"layer": "ground", "simulation_only": True})
    out_dir.mkdir(parents=True, exist_ok=True)
    glb_path = out_dir / "campus_ground.glb"
    size = glb.write(glb_path, root)
    log(f"wrote {glb_path} ({size / 1e6:.2f} MB, {glb.stats['triangles_stored']} triangles stored, "
        f"{glb.stats['triangles_drawn']} drawn with instances)")
    manifest = {
        "schema": 1, "layer": "ground", "units": "metres", "generator": "tools/unity_look/ground.py",
        "generated": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source_commit": git_sha(),
        "simulation_only": True,
        "hides_render_groups": ["Ground", "Curbs", "Trees"],
        "replaces_collider_groups": [],
        "nodes": [{k: v for k, v in n.items() if k != "index"} for n in nodes],
        "doors": [], "animations": [],
        "materials": mats_used,
        "textures": [{"name": k, "bytes": int(v)} for k, v in glb.tex_bytes.items()],
        "extensions_required": ["EXT_mesh_gpu_instancing"],
        "inputs": {"generator_run": str(src), "truth_layer": "campus.glb, campus_manifest.json",
                   "truth_generated": inp.manifest.get("generated", "")},
        "counts": {"trees": len(trees), "curb_ramps": len(reg["ramps"]) - n_grades, "flush_edges": n_grades, "tufts": int(n_tufts),
                   "triangles_stored": int(glb.stats["triangles_stored"]), "triangles_drawn": int(glb.stats["triangles_drawn"]),
                   "bytes": int(size)},
        "notes": notes + [
            "Positions, outlines, curb lines, levels and trunk positions come from the generator run and the truth "
            "layer; the looks are new and procedural. No collider anywhere: the truth layer's Collision group stays.",
            "The lawn is one surface at 0.1575 m, halfway between the generator's turf (0.165 m) and its walk level "
            "(0.15 m: lawn within 1 m of curbs and ramps), so it is 7.5 mm from either; walks, "
            "plazas and curb tops at 0.15 m (their corners on the lawn's edge at 0.1575 m, no gaps); car surfaces at "
            "0 m; ramps 1:12 as the collision; paint and warning strips 2 mm up, cut out of what they lie on.",
            "The curb line is the collision's, simplified within 8 mm.",
            "Curb faces stop 8 mm short of the top, where a 45-degree chamfer meets the 0.15 m curb top."],
    }
    (out_dir / "campus_ground_manifest.json").write_text(json.dumps(manifest, indent=1))
    log(f"done in {time.time() - t0:.0f} s")
    return manifest


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from", dest="src", required=True, help="a finished campus generator run (tools/gen_campus.py with explicit outputs)")
    ap.add_argument("--truth", required=True, help="folder with campus.glb and campus_manifest.json (the truth layer)")
    ap.add_argument("--out", help="output folder (not with --read-marks)")
    ap.add_argument("--read-marks", action="store_true",
                    help=f"read the car parks' painted marks off the 2023 photo into worlds_src/indiana/{MARKS_FILE} and stop")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--no-tufts", action="store_true")
    ap.add_argument("--crowns", type=int, default=8, help="how many crown shapes the trees share")
    a = ap.parse_args()
    if a.read_marks:
        inp = Inputs(Path(a.src), Path(a.truth))
        marks = read_marks(inp, build_regions(inp))
        (SRC / "indiana" / MARKS_FILE).write_text(json.dumps(marks, indent=0) + "\n")
        print({k: len(v) for k, v in marks.items()})
        return
    if not a.out:
        ap.error("--out is needed")
    m = build(Path(a.src), Path(a.truth), Path(a.out), a.seed, not a.no_tufts, a.crowns)
    print(json.dumps(m["counts"], indent=1))


if __name__ == "__main__":
    main()
