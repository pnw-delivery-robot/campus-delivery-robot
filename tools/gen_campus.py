#!/usr/bin/env python3
"""Generate the PNW Hammond campus world and its walkway route graph from OpenStreetMap data.

    python tools/gen_campus.py                                   # day, no clutter
    python tools/gen_campus.py --lighting dusk --clutter 60 --seed 3
    python tools/gen_campus.py --world /tmp/w.sdf --graph /tmp/g.geojson --map /tmp/m.png

Inputs (committed):
    worlds_src/pnw_hammond_osm.json     OSM extract (ODbL, (c) OpenStreetMap contributors), local metres
    worlds_src/pnw_hammond_extra.yaml   things OSM lacks (Calumet Hall), delivery endpoints
Outputs:
    build/campus/pnw_hammond.sdf                     SDF world, what tools/unity_export.py reads (generated,
                                                     git-ignored; tools/unity_look/build_all.py runs this itself)
    cart_navigation/graphs/pnw_hammond.geojson       Nav2 Route Server graph (committed; ids are stable
                                                     for the same OSM extract)
    docs/img/pnw_hammond_map.png                     top-down map with the SULB -> Calumet Hall route

Frame: x east, y north, metres, origin at the SULB centroid. This is NOT yet the SLAM map frame; the
transform comes from the first real mapping run.

What the world has: the 2023 aerial photo on a two-level ground (car surfaces low, lawns and walkways one
curb higher, curb ramps where a walkway meets a car surface: tools/campus_ground.py), the real trees from
lidar, extruded buildings, optional random street furniture beside walkways (tools/campus_furniture.py: benches, picnic tables, bins,
lamp posts, bollards, bike racks, bicycles, scooters, planters, signs, cones), people
and lighting presets.
Simulation only: the ground is two flat levels, not the real relief; see worlds_src/pnw_hammond_extra.yaml
for where each number comes from.
"""
from __future__ import annotations

import argparse
import heapq
import json
import math
import random
from pathlib import Path

import sys

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_ground as cg  # noqa: E402
import campus_furniture  # noqa: E402
import campus_buildings as cb  # noqa: E402
import campus_paint  # noqa: E402
import campus_join  # noqa: E402 - see above
import campus_ramp_links  # noqa: E402 - the path is set above
import campus_looks  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "worlds_src"

WALK_WIDTH = {"footway": 2.0, "sidewalk": 1.8, "crossing": 2.5, "pedestrian": 4.0, "traffic_island": 2.0,
              "service": 5.0, "steps": 2.0}
GRAPH_KINDS = {"footway", "sidewalk", "crossing", "pedestrian", "traffic_island"}  # no steps, no service roads
LIGHTING = {  # name: (sun diffuse, sun direction, ambient, background)
    "day": ((0.95, 0.95, 0.92), (-0.4, 0.3, -0.85), (0.55, 0.55, 0.55), (0.62, 0.75, 0.9)),
    "overcast": ((0.55, 0.56, 0.58), (-0.1, 0.1, -1.0), (0.6, 0.6, 0.62), (0.7, 0.72, 0.75)),
    "dusk": ((0.85, 0.5, 0.3), (-0.9, 0.1, -0.2), (0.25, 0.22, 0.25), (0.45, 0.35, 0.4)),
    "night": ((0.08, 0.08, 0.12), (-0.2, 0.1, -0.9), (0.06, 0.06, 0.08), (0.02, 0.02, 0.05)),
}


def kind(p: dict) -> str:
    return p["fw"] if p["hw"] == "footway" and p["fw"] else p["hw"]


def seg_len(a, b) -> float:
    return math.hypot(b[0] - a[0], b[1] - a[1])


def box(name, cx, cy, cz, sx, sy, sz, yaw, rgb, collide):
    """One box as <visual> (+ <collision>) elements; many of these share one static link, which keeps the
    physics engine fast (hundreds of separate links made the world crawl)."""
    r, g, b = rgb
    pose = f"<pose>{cx:.2f} {cy:.2f} {cz:.3f} 0 0 {yaw:.4f}</pose>"
    geom = f"<geometry><box><size>{sx:.3f} {sy:.3f} {sz:.3f}</size></box></geometry>"
    col = f'<collision name="{name}_c">{pose}{geom}</collision>' if collide else ""
    return (f'{col}<visual name="{name}">{pose}{geom}<material><ambient>{r} {g} {b} 1</ambient>'
            f"<diffuse>{r} {g} {b} 1</diffuse></material></visual>")


def strip_links(prefix, pts, width, z, thick, rgb, collide=False, skip=None):
    out = []
    for i, (a, b) in enumerate(zip(pts[:-1], pts[1:])):
        L = seg_len(a, b)
        if L < 0.05:
            continue
        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if skip and skip(mx, my):
            continue
        yaw = math.atan2(b[1] - a[1], b[0] - a[0])
        out.append(box(f"{prefix}_{i}", mx, my, z, L + width * 0.5, width, thick, yaw, rgb, collide))
    return out


def polygon_area(pts):
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts[:-1], pts[1:]))) / 2


def building_height(b, defaults):
    levels = b.get("levels") or defaults["default_levels"]
    return b.get("height") or levels * b.get("storey_height_m", defaults["storey_height_m"]) + b.get("extra_height_m", 0)


def building_model(i, b, defaults, plan=None, fronts=False):
    """One solid block of the footprint, or, with a `plan` from campus_buildings, slabs with the open ground
    floor, courtyards and columns that worlds_src/pnw_hammond_building_details.yaml describes.
    fronts: the walls get textured panels from tools/campus_looks.py, so no dark bands here, and the block
    behind the panels takes the colour of its kind of wall."""
    if fronts:
        b = dict(b, windows="none", color=campus_looks.WALL_COLOUR[campus_looks.facade_of(b)])
    levels = b.get("levels") or defaults["default_levels"]
    h = building_height(b, defaults)
    pts = b["pts"][:-1] if b["pts"][0] == b["pts"][-1] else b["pts"]
    if plan:
        windows = window_bands(pts, levels, h, b.get("storey_height_m", defaults["storey_height_m"]),
                               b.get("windows", "bands"), skip=lambda x, y, nx, ny, z: cb.wall_missing(x, y, nx, ny, plan, z))
        return cb.sdf(i, plan, b.get("color") or (0.78, 0.74, 0.68), windows)
    poly = "".join(f"<point>{x:.2f} {y:.2f}</point>" for x, y in pts)
    geom = f"<geometry><polyline>{poly}<height>{h:.1f}</height></polyline></geometry>"
    shade = b.get("color") or (0.78, 0.74, 0.68)
    r, g, bl = shade
    name = (b.get("name") or f"building_{i}").replace("&", "and")
    windows = window_bands(pts, levels, h, b.get("storey_height_m", defaults["storey_height_m"]),
                           b.get("windows", "bands"))
    if fronts:      # seen from above, a roof is not the colour of the walls
        rc = campus_looks.ROOF_COLOUR
        windows += (f'<visual name="roof"><pose>0 0 {h:.2f} 0 0 0</pose><cast_shadows>false</cast_shadows><geometry><polyline>{poly}'
                    f"<height>0.06</height></polyline></geometry><material><ambient>{rc} 1</ambient><diffuse>{rc} 1</diffuse>"
                    "<specular>0.02 0.02 0.02 1</specular></material></visual>")
    return (f'\n    <model name="bldg_{i}"><static>true</static><link name="link">'
            f'<collision name="c">{geom}</collision><visual name="v">{geom}<material><ambient>{r} {g} {bl} 1</ambient>'
            f"<diffuse>{r} {g} {bl} 1</diffuse></material></visual>{windows}</link>"
            f"<!-- {name}{' (approximate)' if b.get('approximate') else ''} --></model>")


def write_ground_model(out: Path, ground, trees, solid_trees, look="clear", roofs=(), walks=(), campus=(), paved=(),
                       open_sky=(), campus_paths=(), patches=(), markings=(), looks=None, turf=None, houses=(), drawn=()):
    """The 2023 IndianaMap aerial photo (CC0) draped over the two ground levels and the curb ramps, the curb
    faces, the warning strips on the ramps and the trees. Visual only; collisions are in the world file.
    look "clear": the photo repainted so that grass, walkways and car surfaces can be told apart
    (tools/campus_paint.py); "photo": the photo as it is.
    looks: None for flat walls and eight-sided tree crowns, or what tools/campus_looks.py needs to add building
    fronts and shaped crowns to this model: {buildings, plans, defaults, details}.
    drawn: `ground.drawn_lawns`, which the turf keeps to."""
    meta = json.loads((SRC / "indiana" / "meta.json").read_text())
    lat0, lon0 = meta["lat0"], meta["lon0"]
    kx, ky = math.cos(math.radians(lat0)) * 111320, 110574

    def extent(e):
        return ((e["xmin"] - lon0) * kx, (e["xmax"] - lon0) * kx, (e["ymin"] - lat0) * ky, (e["ymax"] - lat0) * ky)
    tex = out / "pnw_ground" / "materials" / "textures"
    tex.mkdir(parents=True, exist_ok=True)
    import shutil
    if look == "clear":
        as_lists = lambda polys: [list(map(list, p)) for p in polys]  # noqa: E731
        campus_paint.paint_all(tex, ground.raised, as_lists(roofs), [[w, list(map(list, pts))] for w, pts in walks],
                               as_lists(campus), as_lists(paved), as_lists(open_sky), as_lists(campus_paths),
                               [[m, list(map(list, pts))] for m, pts in patches], campus_paint.ramp_outlines(ground.ramps + ground.flares),
                               list(markings), as_lists(houses), campus_paint.ramp_outlines(ground.grades, foot=0.0, top=0.3),
                               as_lists(ground.low_lawns))
    else:
        (tex / "painted.json").unlink(missing_ok=True)
        shutil.copyfile(SRC / "indiana" / meta["img"]["file"], tex / "aerial.jpg")
    photos = [("ground.obj", extent(campus_paint.aerial_ext(meta) if look == "clear" else meta["img"]["ext"]), True)]
    hi = ""
    if "route_img" in meta:  # sharper strip along the SULB -> Calumet Hall route (0.15 m pixels)
        if look != "clear":
            shutil.copyfile(SRC / "indiana" / meta["route_img"]["file"], tex / "route.jpg")
        photos.append(("route.obj", extent(meta["route_img"]["ext"]), True))
        hi = textured("route_strip", "route.obj", "route.jpg", 0.006)
    cg.write_ground_meshes(ground, trees, out / "pnw_ground" / "meshes", photos, blob_crowns=looks is None)
    if looks is None:
        crowns_sdf = plain("crowns", "crowns.obj", "0.24 0.36 0.19", 0.0)
        for old in (out / "pnw_ground" / "meshes").glob("facade_*.obj"):
            old.unlink()
    else:
        route_box = extent(meta["route_img"]["ext"]) if "route_img" in meta else extent(meta["img"]["ext"])
        crowns_sdf = campus_looks.write_crowns(out / "pnw_ground" / "meshes", trees, ground, route_box)
        crowns_sdf += "\n  " + campus_looks.write_facades(out / "pnw_ground", looks["buildings"], looks["plans"],
                                                          looks["defaults"], ground.curb, looks["details"])
    cg.write_collision_mesh(ground, out / "pnw_ground" / "meshes" / "collision.obj", solid_trees)
    turf_obj = out / "pnw_ground" / "meshes" / "turf.obj"
    turf_obj.unlink(missing_ok=True)
    (out / "pnw_ground" / "turf.npz").unlink(missing_ok=True)
    if turf and look == "clear":          # the lawn as its own collision surface: needs the painter's surface map
        from PIL import Image
        maps = []                         # the sharp one first
        for key, name in (("route_img", "route_surface.png"), ("img", "aerial_surface.png")):
            if key in meta and (tex / name).exists():
                maps.append((np.asarray(Image.open(tex / name)),
                             extent(campus_paint.aerial_ext(meta) if key == "img" else meta[key]["ext"])))

        def surface_at(X, Y):
            res = np.full(X.shape, 255, np.uint8)             # off every map: not lawn
            for a, (x0, x1, y0, y1) in reversed(maps):
                h, w = a.shape
                inside = (X >= x0) & (X < x1) & (Y > y0) & (Y <= y1)
                u = np.clip(((X - x0) / (x1 - x0) * w).astype(int), 0, w - 1)
                v = np.clip(((y1 - Y) / (y1 - y0) * h).astype(int), 0, h - 1)
                res = np.where(inside, a[v, u], res)
            return res
        cells = cg.turf_cells(ground, surface_at, [list(map(tuple, p)) for p in roofs], drawn)
        n = cg.write_turf_mesh(ground, cells, turf_obj, turf["above_walk_m"])
        cg.save_turf_cells(cells, out / "pnw_ground" / "turf.npz")
        print(f"turf: {int(cells.sum()) * cg.RES ** 2:.0f} m2 of lawn, {n} triangles, "
              f"{turf['above_walk_m'] * 100:.1f} cm above the walks", file=sys.stderr)
    (out / "pnw_ground" / "model.config").write_text(
        '<?xml version="1.0"?><model><name>pnw_ground</name><version>2.0</version><sdf version="1.11">model.sdf</sdf>'
        "<description>PNW Hammond campus ground: 2023 IndianaMap orthophoto (Indiana GIO, CC0) on two levels, "
        "curbs, curb ramps and trees (USGS 3DEP lidar, public domain)</description></model>\n")
    (out / "pnw_ground" / "model.sdf").write_text(f"""<?xml version="1.0"?>
<!-- GENERATED by tools/gen_campus.py. Imagery: Indiana Geographic Information Office, 2023 Lake County
     orthophoto (6-inch), CC0, resampled to 0.5 x 0.66 m. Levels and trees: USGS 3DEP lidar 2018. -->
<sdf version="1.11"><model name="pnw_ground"><static>true</static><link name="link">
  {textured("aerial", "ground.obj", "aerial.jpg", 0.003)}{hi}
  {plain("curb_faces", "curbs.obj", "0.74 0.73 0.70", 0.0)}
  {plain("warning_strips", "warning_strips.obj", "0.55 0.2 0.16", 0.0)}
  {plain("trunks", "trunks.obj", "0.33 0.26 0.2", 0.0)}
  {crowns_sdf}
</link></model></sdf>
""")


def textured(name, mesh, image, z):
    return f"""<visual name="{name}"><pose>0 0 {z} 0 0 0</pose>
    <geometry><mesh><uri>meshes/{mesh}</uri></mesh></geometry>
    <material><ambient>1 1 1 1</ambient><diffuse>1 1 1 1</diffuse><specular>0.02 0.02 0.02 1</specular>
      <pbr><metal><albedo_map>materials/textures/{image}</albedo_map><roughness>0.95</roughness><metalness>0</metalness></metal></pbr>
    </material></visual>"""


def plain(name, mesh, rgb, z):
    return (f'<visual name="{name}"><pose>0 0 {z} 0 0 0</pose><geometry><mesh><uri>meshes/{mesh}</uri></mesh></geometry>'
            f"<material><ambient>{rgb} 1</ambient><diffuse>{rgb} 1</diffuse><specular>0.05 0.05 0.05 1</specular>"
            "</material></visual>")


def window_bands(pts, levels, height, storey, style="bands", skip=None):
    """Visual-only dark glass bands, one per floor on every wall longer than 6 m (generic: the real window
    layout is not modelled). Slightly outside the wall so they render; no collision, so LiDAR is unchanged."""
    if style == "none":
        return ""
    area2 = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    out_sign = 1 if area2 > 0 else -1   # counter-clockwise: the outside is to the right of each edge
    vis = []
    for k, (a, b) in enumerate(zip(pts, pts[1:] + pts[:1])):
        L = math.dist(a, b)
        if L < 6:
            continue
        yaw = math.atan2(b[1] - a[1], b[0] - a[0])
        nx, ny = math.sin(yaw) * out_sign, -math.cos(yaw) * out_sign
        for f in range(int(levels)):
            z = f * storey + storey * 0.55
            if z + 0.8 > height:
                break
            runs = [(1.0, L - 1.0)]          # where along the edge the band goes
            if skip:                         # leave out the stretches with no wall at this height
                n = max(1, int(L / 0.5))
                solid = [not skip(a[0] + (b[0] - a[0]) * (i + 0.5) / n, a[1] + (b[1] - a[1]) * (i + 0.5) / n, nx, ny, z)
                         for i in range(n)]
                runs, s0 = [], None
                for i, ok in enumerate(solid + [False]):
                    if ok and s0 is None:
                        s0 = i
                    if not ok and s0 is not None:
                        if (i - s0) * L / n >= 4.0:
                            runs.append((s0 * L / n + 1.0, i * L / n - 1.0))
                        s0 = None
            ux, uy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
            for j, (t0, t1) in enumerate(runs):
                mx, my = a[0] + ux * (t0 + t1) / 2 + nx * 0.04, a[1] + uy * (t0 + t1) / 2 + ny * 0.04
                vis.append(f'<visual name="win_{k}_{f}_{j}"><pose>{mx:.2f} {my:.2f} {z:.2f} 0 0 {yaw:.4f}</pose>'
                           f'<geometry><box><size>{t1 - t0:.2f} 0.02 1.5</size></box></geometry>'
                           "<material><ambient>0.12 0.15 0.18 1</ambient><diffuse>0.12 0.15 0.18 1</diffuse>"
                           "<specular>0.6 0.6 0.6 1</specular></material></visual>")
    return "".join(vis)


CLUTTER_LOG: list = []   # where clutter went, for the perception evaluation's ground truth


def pedestrian_model(i, x, y, yaw, rng, z=0.0):
    """A walking person, simplified: two legs (what a 2D LiDAR at knee height sees), torso, head.
    Static; at the tag gazebo-final cart_gazebo/scripts/pedestrians.py moved it with set_pose."""
    shirt = rng.choice(("0.75 0.2 0.2", "0.2 0.35 0.75", "0.2 0.6 0.3", "0.9 0.75 0.2", "0.3 0.3 0.3", "0.85 0.85 0.85"))
    pants = rng.choice(("0.15 0.15 0.2", "0.25 0.3 0.45", "0.35 0.3 0.25"))
    skin = rng.choice(("0.95 0.8 0.65", "0.8 0.6 0.45", "0.55 0.4 0.3", "0.35 0.25 0.2"))

    def part(name, pose, geom, rgb, collide=True):
        c = f'<collision name="{name}_c"><pose>{pose}</pose>{geom}</collision>' if collide else ""
        return (f'{c}<visual name="{name}"><pose>{pose}</pose>{geom}<material><ambient>{rgb} 1</ambient>'
                f"<diffuse>{rgb} 1</diffuse></material></visual>")
    leg = "<geometry><cylinder><radius>0.07</radius><length>0.85</length></cylinder></geometry>"
    body = (part("leg_l", "0 0.1 0.425 0 0 0", leg, pants) + part("leg_r", "0 -0.1 0.425 0 0 0", leg, pants)
            + part("torso", "0 0 1.15 0 0 0", "<geometry><box><size>0.25 0.42 0.6</size></box></geometry>", shirt)
            + part("head", "0 0 1.6 0 0 0", "<geometry><sphere><radius>0.12</radius></sphere></geometry>", skin))
    return (f'\n    <model name="ped_{i}"><static>true</static><pose>{x:.2f} {y:.2f} {z:.3f} 0 0 {yaw:.3f}</pose>'
            f'<link name="link">{body}</link></model>')


def inside(x, y, pts, margin=0.0):
    """Point in polygon, or within `margin` of its edge."""
    c = False
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / ((y1 - y0) or 1e-12) + x0:
            c = not c
    if c or margin <= 0:
        return c
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        L2 = (x1 - x0) ** 2 + (y1 - y0) ** 2 or 1e-12
        t = max(0, min(1, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / L2))
        if math.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)) < margin:
            return True
    return False


def cyl(name, x, y, r, h, rgb, z0=0.0):
    pose = f"<pose>{x:.2f} {y:.2f} {z0 + h / 2:.2f} 0 0 0</pose>"
    geom = f"<geometry><cylinder><radius>{r:.2f}</radius><length>{h}</length></cylinder></geometry>"
    c = " ".join(str(v) for v in rgb)
    return (f'<collision name="{name}_c">{pose}{geom}</collision><visual name="{name}">{pose}{geom}'
            f"<material><ambient>{c} 1</ambient><diffuse>{c} 1</diffuse></material></visual>")


def clutter(rng, paths, nodes, n, buildings=(), ground=None, trees=()):
    """Random street furniture 1.5-3 m beside walkway segments (domain randomization). Trees are not random
    any more: they are the real ones (campus_ground.load_trees)."""
    segs = [(nodes[a], nodes[b]) for p in paths if kind(p) in GRAPH_KINDS for a, b in zip(p["n"][:-1], p["n"][1:])
            if seg_len(nodes[a], nodes[b]) > 3]
    def clear_of_paths(x, y, margin=1.7):
        for p0, p1 in segs_all:
            L2 = (p1[0] - p0[0]) ** 2 + (p1[1] - p0[1]) ** 2 or 1e-9
            t = max(0, min(1, ((x - p0[0]) * (p1[0] - p0[0]) + (y - p0[1]) * (p1[1] - p0[1])) / L2))
            if math.hypot(x - p0[0] - t * (p1[0] - p0[0]), y - p0[1] - t * (p1[1] - p0[1])) < margin:
                return False
        return True

    segs_all = [(nodes[a], nodes[b]) for p in paths for a, b in zip(p["n"][:-1], p["n"][1:])]
    items = []
    k = 0
    for _ in range(n * 20):
        if k >= n:
            break
        a, b = rng.choice(segs)
        t = rng.random()
        x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
        L = seg_len(a, b)
        nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        off = rng.choice((-1, 1)) * rng.uniform(1.6, 3.0)
        x, y = x + nx * off, y + ny * off
        if not clear_of_paths(x, y):  # beside a walkway may be ON another one at junctions
            continue
        if any(inside(x, y, b["pts"], 1.0) for b in buildings):
            continue
        if ground and (ground.is_car(x, y) or ground.height(x, y) < ground.curb - 1e-6):   # not on a road or a ramp
            continue
        if any(math.hypot(x - t[0], y - t[1]) < 1.2 for t in trees):
            continue
        z0 = ground.height(x, y) if ground else 0.0
        k += 1
        yaw = math.atan2(b[1] - a[1], b[0] - a[0])
        what = campus_furniture.pick(rng)
        CLUTTER_LOG.append({"kind": what, "x": round(x, 2), "y": round(y, 2), "yaw": round(yaw, 3),
                            "radius": campus_furniture.CATALOGUE[what]["radius"]})
        items.append(campus_furniture.sdf(what, f"{what}_{k}", x, y, z0, yaw))
    return items


def correct_paths(corrections, paths, nodes):
    """Put walkway lines where the walkways are (pnw_hammond_extra.yaml `path_corrections`). OpenStreetMap's
    lines are drawn by hand and lie up to a few metres off. The first two kinds leave the graph's edges as they are:
      move: [x, y], to: [x, y]                  the node within 1 m of `move` goes to `to`;
      between: [[x, y], [x, y]], via: [[x, y]]  extra corners on the segment that joins those two nodes;
      drop_end: [x, y]                          the line that ends at that node loses its last stretch (nothing to drive on)."""
    used = {n for p in paths for n in p["n"]}

    def node_at(q):
        best = min(used, key=lambda n: math.dist(nodes[n], q))
        if math.dist(nodes[best], q) > 1.0:
            raise SystemExit(f"path_corrections: no walkway node within 1 m of {q}")
        return best
    for pc in corrections:
        if "drop_end" in pc:
            n = node_at(pc["drop_end"])
            line = next((p["n"] for p in paths if n in (p["n"][0], p["n"][-1]) and len(p["n"]) > 2), None)
            if line is None:
                raise SystemExit(f"path_corrections: no walkway line ends at {pc['drop_end']}")
            line.remove(n)
            continue
        if "move" in pc:
            nodes[node_at(pc["move"])] = [float(pc["to"][0]), float(pc["to"][1])]
            continue
        a, b = node_at(pc["between"][0]), node_at(pc["between"][1])
        done = False
        for p in paths:
            for k, (u, v) in enumerate(zip(p["n"][:-1], p["n"][1:])):
                if {u, v} == {a, b}:
                    via = pc["via"] if u == a else pc["via"][::-1]
                    ids = list(range(len(nodes), len(nodes) + len(via)))
                    nodes.extend([float(q[0]), float(q[1])] for q in via)
                    p["n"][k + 1:k + 1] = ids
                    done = True
                    break
        if not done:
            raise SystemExit(f"path_corrections: no walkway segment between {pc['between']}")


def build_graph(paths, nodes):
    """Walkway graph: graph nodes at path ends and junctions, one edge per direction between them."""
    walk = [p for p in paths if kind(p) in GRAPH_KINDS]
    use = {}
    for p in walk:
        for k, n in enumerate(p["n"]):
            use[n] = use.get(n, 0) + (2 if k in (0, len(p["n"]) - 1) else 1)
    junction = {n for n, c in use.items() if c >= 2}
    edges = []  # (a, b, polyline, meta)
    for p in sorted(walk, key=lambda p: p["id"]):
        cur = [p["n"][0]]
        for n in p["n"][1:]:
            cur.append(n)
            if n in junction or n == p["n"][-1]:
                pts = [nodes[k] for k in cur]
                L = sum(seg_len(a, b) for a, b in zip(pts[:-1], pts[1:]))
                if L > 0.3:
                    edges.append((cur[0], n, pts, {"osm_way": p["id"], "kind": kind(p), "length_m": round(L, 2),
                                                   "surface": p.get("surface"), "name": p.get("name")}))
                cur = [n]
    return edges


INDOOR_AT_LEAST_M = 3.0      # a link with this much of its line well inside a solid building is an indoor link
INDOOR_FROM_WALL_M = 1.5     # "well inside": further than this from the outline. A walk that only clips a wall
#                              is a line or an outline in the wrong place, not an indoor way


def indoor_metres(pts, footprints, open_areas, step=0.25) -> float:
    """Metres of a polyline well inside a building footprint and not under an open ground floor or in a courtyard."""
    def from_wall(x, y, f):
        best = 1e9
        for (x0, y0), (x1, y1) in zip(f, f[1:] + f[:1]):
            L2 = (x1 - x0) ** 2 + (y1 - y0) ** 2 or 1e-12
            t = max(0.0, min(1.0, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / L2))
            best = min(best, math.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)))
        return best

    total = 0.0
    for p, q in zip(pts[:-1], pts[1:]):
        L = seg_len(p, q)
        n = max(1, int(round(L / step)))
        for k in range(n):
            t = (k + 0.5) / n
            x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            if (any(inside(x, y, f) and from_wall(x, y, f) >= INDOOR_FROM_WALL_M for f in footprints)
                    and not any(cb.inside(x, y, o) for o in open_areas)):
                total += L / n
    return total


def _seg_dist(p, a, b) -> float:
    L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 or 1e-12
    t = max(0.0, min(1.0, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L2))
    return math.hypot(p[0] - a[0] - t * (b[0] - a[0]), p[1] - a[1] - t * (b[1] - a[1]))


# A link is also indoor when its line goes in through one wall of a solid building and out through another,
# however little of it is well inside. Found 9 Dec (Street View pw-05): the walk to Gene Stratton Porter Hall's
# glass link door runs on through the one-storey link between the two wings, 3.5 m inside the outline and never
# more than 1.7 m from a wall, so the rule above missed it. What tells a walk through a building from one that
# clips a corner or runs just inside a wall (an outline or a line a little off) is the building on both sides
# of the stretch: through a building, the outline reaches far beyond the line on either side (8.5 m at Gene
# Stratton Porter); clipping it does not, on one side (0.26 m at most, on 10 Dec). The bar is INDOOR_FROM_WALL_M.
# Not decided by geometry: a crossing that OpenStreetMap splits at a node inside a building (two walks meeting
# the indoor way at a door on each side of a corridor). Its two links each only end inside, exactly like walks
# that meet a path in front of a door where the outline is a little long (Powers' corridor end, 10 Dec). Those
# are listed by hand, with their source, as `indoor_links` in worlds_src/pnw_hammond_extra.yaml.
def through_walls(pts, buildings, open_areas, step=0.25) -> list:
    """Names of the solid buildings a polyline enters through one wall and leaves through another, with the
    outline more than INDOOR_FROM_WALL_M beyond the stretch inside on both sides."""
    s = []
    for p, q in zip(pts[:-1], pts[1:]):
        n = max(1, int(round(seg_len(p, q) / step)))
        s += [(p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n) for k in range(n)]
    s.append((pts[-1][0], pts[-1][1]))
    out = []
    for b in buildings:
        f = cb.ring(b["pts"])
        edges = list(zip(f, f[1:] + f[:1]))
        ins = [inside(x, y, b["pts"]) and not any(cb.inside(x, y, o) for o in open_areas) for x, y in s]
        k = 0
        while k < len(s):
            if not ins[k]:
                k += 1
                continue
            j = k
            while j + 1 < len(s) and ins[j + 1]:
                j += 1
            if k > 0 and j < len(s) - 1:                  # outside at both ends of the stretch
                ent = ((s[k - 1][0] + s[k][0]) / 2, (s[k - 1][1] + s[k][1]) / 2)
                ext = ((s[j][0] + s[j + 1][0]) / 2, (s[j][1] + s[j + 1][1]) / 2)
                ea = min(range(len(f)), key=lambda i: _seg_dist(ent, *edges[i]))
                ec = min(range(len(f)), key=lambda i: _seg_dist(ext, *edges[i]))
                # in and out through the outline (not along an open area's edge), and not the same wall twice
                walls = _seg_dist(ent, *edges[ea]) <= step and _seg_dist(ext, *edges[ec]) <= step
                if walls and ea != ec:
                    line = s[k - 1:j + 2]
                    reach = lambda v: min(_seg_dist(v, a, c) for a, c in zip(line[:-1], line[1:]))  # noqa: E731
                    side1 = [f[(ea + 1 + i) % len(f)] for i in range((ec - ea) % len(f))]   # entry to exit
                    side2 = [f[(ec + 1 + i) % len(f)] for i in range((ea - ec) % len(f))]   # exit back to entry
                    if min(max(map(reach, side1)), max(map(reach, side2))) > INDOOR_FROM_WALL_M:
                        out.append(b.get("name") or "a building")
            k = j + 1
    return out


def listed_indoor(entries, edges) -> dict:
    """`indoor_links` of worlds_src/pnw_hammond_extra.yaml: {edge index: entry}. Each `at` must lie within 1 m of
    exactly one link's line, so a moved line or a stale entry stops the build instead of closing the wrong link."""
    out = {}
    for e in entries or []:
        near = [i for i, (_, _, pts, _) in enumerate(edges)
                if min(_seg_dist(e["at"], a, c) for a, c in zip(pts[:-1], pts[1:])) <= 1.0]
        if len(near) != 1:
            raise SystemExit(f"indoor_links: {e['at']} ({e.get('name')}) is within 1 m of {len(near)} links, not one")
        out[near[0]] = e
    return out


def dijkstra(adj, s, t):
    dist, prev, pq = {s: 0.0}, {}, [(0.0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == t:
            break
        if d > dist.get(u, 1e18):
            continue
        for v, w, e in adj.get(u, []):
            if d + w < dist.get(v, 1e18):
                dist[v], prev[v] = d + w, (u, e)
                heapq.heappush(pq, (d + w, v))
    if t not in dist:
        return None, []
    path, u = [], t
    while u != s:
        u, e = prev[u]
        path.append(e)
    return dist[t], path[::-1]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--world", default=str(ROOT / "build/campus/pnw_hammond.sdf"))
    ap.add_argument("--graph", default=str(ROOT / "cart_navigation/graphs/pnw_hammond.geojson"))
    ap.add_argument("--map", default=str(ROOT / "docs/img/pnw_hammond_map.png"))
    ap.add_argument("--no-map", action="store_true", help="skip the PNG map")
    ap.add_argument("--lighting", choices=list(LIGHTING), default="day")
    ap.add_argument("--clutter", type=int, default=0, help="random benches/bins/poles/trees beside walkways")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--sensors", action="store_true", help="add the Sensors and IMU systems")
    ap.add_argument("--rtf", type=float, default=1.0)
    ap.add_argument("--no-cart", action="store_true")
    ap.add_argument("--route-json", default=None, help="also write the SULB -> Calumet Hall waypoints here")
    ap.add_argument("--pedestrians", type=int, default=0, help="people models (ped_0..), standing (truth.json has their starts)")
    ap.add_argument("--model", default="cart", help="model:// name of the cart to include")
    ap.add_argument("--truth-json", default=None, help="write clutter, building and pedestrian start positions here")
    ap.add_argument("--ground", choices=["photo", "drawn"], default="photo",
                    help="photo: 2023 IndianaMap aerial photo on the ground (CC0); drawn: grey strips from OSM")
    ap.add_argument("--ground-look", choices=["clear", "photo"], default="clear",
                    help="clear: the photo repainted, grass green, walkways light, car surfaces dark "
                         "(tools/campus_paint.py); photo: the aerial photo as it is. Looks only: no height changes")
    ap.add_argument("--ground-model-out", default=None,
                    help="write the pnw_ground model (photo on the ground levels, curbs, trees) here; must be on "
                         "GZ_SIM_RESOURCE_PATH")
    ap.add_argument("--collision-detector", choices=["fcl", "bullet", "ode", "dart"], default=None,
                    help="DART collision detector for this world (default: whatever gz-physics picks, fcl)")
    ap.add_argument("--details", default=str(cb.DETAILS), help="building details file")
    ap.add_argument("--no-turf", action="store_true",
                    help="lawn and walks as one surface, as before 9 Dec: the cart drives on grass as on concrete")
    ap.add_argument("--plain-looks", action="store_true",
                    help="flat walls with dark bands, eight-sided tree crowns and no sky: the look before 8 Dec 2026 "
                         "(tools/campus_looks.py; collisions, heights and trunks are the same either way)")
    ap.add_argument("--no-details", action="store_true",
                    help="every building as one solid block and no placed furniture (the campus before "
                         "worlds_src/pnw_hammond_building_details.yaml)")
    ap.add_argument("--spawn-at", type=float, default=3.0, help="where the cart starts: metres along the route")
    ap.add_argument("--levels-out", default=None, help="write the surface height grid (.npz) the campus tools and checks read")
    ap.add_argument("--tree-collision-range", type=float, default=25.0,
                    help="trees within this many metres of a walkway get a solid trunk; the rest are visual")
    a = ap.parse_args()
    rng = random.Random(a.seed)

    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    osm = cb.load_osm(extra)                 # building outlines moved onto the 2018 lidar (`building_moves`)
    nodes = osm["nodes"]
    paths = osm["paths"]
    info = extra.get("building_info", {})
    buildings = [dict(b, **info.get(b.get("name"), {})) for b in osm["buildings"]] + extra["buildings"]
    hfile = SRC / "indiana" / "building_heights_2018.json"       # roof heights measured by lidar (tools/campus_accuracy.py)
    if hfile.exists():
        measured = {r["name"]: r["lidar_roof_m"] for r in json.loads(hfile.read_text())["buildings"] if r["lidar_roof_m"]}
        buildings = [dict(b, height=measured[b["name"]]) if b.get("name") in measured else b for b in buildings]
    nodes = [list(n) for n in nodes]
    osm_nodes = [list(n) for n in nodes]
    correct_paths(extra.get("path_corrections", []), paths, nodes)
    # doors and indoor ways move with their building; a node path_corrections placed is where the photo has it
    walk_nodes = {n for p in paths if kind(p) in GRAPH_KINDS for n in p["n"]}
    cb.follow_buildings(osm["buildings"], nodes,
                        {n for n in walk_nodes if n < len(osm_nodes) and nodes[n] == osm_nodes[n]})
    # `graph_paths`: walks and crossings for the route graph alone; the ground is not drawn from them
    for only, eps in ((False, extra.get("extra_paths", [])), (True, extra.get("graph_paths", []))):
        for ep in eps:
            ids = []
            for q in ep["pts"]:
                nodes.append([float(q[0]), float(q[1])])
                ids.append(len(nodes) - 1)
            for end in (0, -1):  # join an end to the nearest walkway segment within 3 m (split that way there)
                q = nodes[ids[end]]
                best = None
                for p in paths:
                    if kind(p) not in GRAPH_KINDS:
                        continue
                    for k, (u, v) in enumerate(zip(p["n"][:-1], p["n"][1:])):
                        a_, b_ = nodes[u], nodes[v]
                        L2 = (b_[0] - a_[0]) ** 2 + (b_[1] - a_[1]) ** 2 or 1e-9
                        t = max(0.0, min(1.0, ((q[0] - a_[0]) * (b_[0] - a_[0]) + (q[1] - a_[1]) * (b_[1] - a_[1])) / L2))
                        pr = [a_[0] + t * (b_[0] - a_[0]), a_[1] + t * (b_[1] - a_[1])]
                        d = math.dist(q, pr)
                        if d < 3.0 and (best is None or d < best[0]):
                            best = (d, p, k, t, pr)
                if best:
                    _, p, k, t, pr = best
                    if t <= 0.0 or t >= 1.0:
                        ids[end] = p["n"][k] if t <= 0.0 else p["n"][k + 1]
                    else:
                        nodes[ids[end]] = pr
                        p["n"].insert(k + 1, ids[end])
            paths.append({"id": 10_000_000 + len(paths), "graph_only": only, "hw": "footway", "fw": "crossing" if ep.get("kind") == "crossing" else None, "name": ep["name"],
                          "surface": None, "n": ids})
    crossed, joined = campus_join.join_lines([p for p in paths if kind(p) in GRAPH_KINDS], nodes,
                                             lambda q: any(inside(q[0], q[1], b["pts"]) for b in buildings))
    print(f"walkway lines joined: {crossed} where they cross, {joined} loose ends")

    details = {"buildings": {}, "furniture": [], "structures": []} if a.no_details else cb.load(Path(a.details))

    # --- route graph ----------------------------------------------------------------------
    walk_lines = [(kind(p), WALK_WIDTH.get(kind(p), 2.0), [nodes[n] for n in p["n"]])
                  for p in paths if kind(p) in GRAPH_KINDS and not p.get("graph_only")]
    ground = cg.build(extra, walk_lines, buildings)
    # the lines are the walks' middles; the graph's links go up the curb ramps beside them
    edges, graph_nodes = campus_ramp_links.lead(build_graph(paths, nodes), nodes, ground.ramps, lambda x, y: ground.height(x, y) < ground.curb / 2)
    # Links that run through a building the cart cannot enter. OpenStreetMap maps PNW's indoor ways (Peregrine
    # Path north of the Student Union) as footways through the buildings. Jih, 9 Dec 2026: the cart never goes
    # indoors. Such a link keeps its id and gets `indoor: true`; no route is planned over it.
    # Also closed: a link that goes in through one wall and out through another (through_walls()), and the links
    # listed in pnw_hammond_extra.yaml `indoor_links`. `indoor_why` says which.
    open_areas = [o["pts"] for d in details["buildings"].values()
                  for o in (d.get("open_ground_floor") or []) + (d.get("courtyards") or [])]
    listed = listed_indoor(extra.get("indoor_links"), edges)
    for i, (_, _, pts, meta) in enumerate(edges):
        m = indoor_metres(pts, [b["pts"] for b in buildings], open_areas)
        through = through_walls(pts, buildings, open_areas)
        if m >= INDOOR_AT_LEAST_M:
            why = "well inside a building"
        elif through:
            why = "through " + ", ".join(sorted(set(through)))
        elif i in listed:
            why = "listed: " + listed[i]["name"]
        else:
            continue
        meta["indoor"], meta["indoor_m"], meta["indoor_why"] = True, round(m, 1), why
    gnodes = sorted({e[0] for e in edges} | {e[1] for e in edges})
    nid = {n: i for i, n in enumerate(gnodes)}

    def nearest_node(poly):
        best = None
        for n in gnodes:
            x, y = graph_nodes[n]
            d = min(seg_point_dist(a, b, (x, y)) for a, b in zip(poly[:-1], poly[1:]))
            if best is None or d < best[0]:
                best = (d, n)
        return best

    def seg_point_dist(a, b, p):
        L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
        t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L2))
        return math.hypot(p[0] - a[0] - t * (b[0] - a[0]), p[1] - a[1] - t * (b[1] - a[1]))

    endpoints = {}
    for label, spec in extra["endpoints"].items():
        b = next(b for b in buildings if b.get("name") == spec["building"])
        poly = [spec["door"], spec["door"]] if spec.get("door") else b["pts"]
        d, n = nearest_node(poly)
        endpoints[label] = {"node": nid[n], "osm_node_index": n, "door_gap_m": round(d, 1)}

    feats = []
    for n in gnodes:
        props = {"id": nid[n], "frame": "map"}
        names = [k for k, v in endpoints.items() if v["osm_node_index"] == n]
        if names:
            props["metadata"] = {"name": names[0]}
        feats.append({"type": "Feature", "properties": props,
                      "geometry": {"type": "Point", "coordinates": [round(c, 2) for c in graph_nodes[n]]}})
    eid = len(gnodes)
    adj = {}
    edge_rows = []
    for a_, b_, pts, meta in edges:
        for s, t, poly in ((a_, b_, pts), (b_, a_, pts[::-1])):
            feats.append({"type": "Feature",
                          "properties": {"id": eid, "startid": nid[s], "endid": nid[t], "metadata": meta},
                          "geometry": {"type": "MultiLineString",
                                       "coordinates": [[[round(x, 2), round(y, 2)] for x, y in poly]]}})
            if not meta.get("indoor"):                      # the planner leaves indoor links out
                adj.setdefault(nid[s], []).append((nid[t], meta["length_m"], (eid, poly, meta)))
            edge_rows.append(eid)
            eid += 1
    assert eid < 65536, "edge ids must fit nav2_msgs/EdgeCost uint16"
    graph = {"type": "FeatureCollection", "name": "pnw_hammond_walkways",
             "crs": {"type": "name", "properties": {"name": "urn:ogc:def:crs:EPSG::3857"}},
             "comment": ("Generated by tools/gen_campus.py from OpenStreetMap data (c) OpenStreetMap contributors, "
                         f"ODbL 1.0, snapshot {osm['osm_base']}. Local campus frame (x east, y north, m, origin SULB "
                         "centroid). Unsurveyed: see goal RG-R1. Edges with metadata indoor: true run through a "
                         "building (PNW's indoor ways): the cart never goes indoors, close them in the route server."),
             "features": feats}
    Path(a.graph).parent.mkdir(parents=True, exist_ok=True)
    Path(a.graph).write_text(json.dumps(graph, indent=1))

    s, t = endpoints["SULB"]["node"], endpoints["Calumet Hall"]["node"]
    length, route = dijkstra(adj, s, t)
    crossings = sum(1 for _, _, m in route if m["kind"] == "crossing")

    # --- world ----------------------------------------------------------------------------
    sun, sdir, amb, bg = LIGHTING[a.lighting]
    links = []
    photo = a.ground == "photo"
    graph_lines = [[nodes[n] for n in p["n"]] for p in paths if p.get("graph_only")]
    rich = photo and not a.plain_looks           # building fronts, shaped tree crowns, a sky (looks only)
    unknown = set(details["buildings"]) - {b.get("name") for b in buildings}
    assert not unknown, f"building details for buildings that do not exist: {sorted(unknown)}"
    plans = {b["name"]: cb.plan(b, details["buildings"][b["name"]], building_height(b, extra["defaults"]), ground.curb)
             for b in buildings if b.get("name") in details["buildings"] and cb.reshapes(details["buildings"][b["name"]])}
    yards = [c for p in plans.values() for c in p["courtyards"]]

    def in_building(x, y, pts, margin=0.0):      # a courtyard is not inside its building: its trees stay
        return inside(x, y, pts, margin) and not any(cb.inside(x, y, c) for c in yards)
    trees = cg.load_trees(extra, walk_lines, buildings, ground, in_building, graph_lines)
    solid_trees = [t for t in trees if t[4] <= a.tree_collision_range]
    for x, y, h, _, _ in solid_trees:      # known static obstacles for the perception evaluation
        CLUTTER_LOG.append({"kind": "tree", "x": x, "y": y, "radius": round(cg.tree_shape(h)[0], 2)})
    # the lawn as its own collision surface with rolling resistance on it, so that a cart that leaves the path
    # struggles (`ground.turf`)
    turf = None if a.no_turf else dict(cg.TURF, **{k: v for k, v in (extra.get("ground", {}).get("turf") or {}).items()
                                                   if k in cg.TURF})
    if photo and a.ground_model_out:
        write_ground_model(Path(a.ground_model_out), ground, [t[:4] for t in trees], [t[:4] for t in solid_trees],
                           a.ground_look, [b["pts"] for b in buildings] + [b["pts"] for b in osm["buildings"]],
                           [(w, pts) for k, w, pts in walk_lines],
                           campus=[b["pts"] for b in buildings] + list(osm.get("parking", [])),
                           paved=[r["pts"] for p in plans.values() for r in p["roofed"]]
                           + [c["pts"] for d in details["buildings"].values() for c in d.get("canopies") or []],
                           open_sky=yards, campus_paths=[pts for k, w, pts in walk_lines if k != "sidewalk"],
                           patches=[(campus_paint.patch_material(sp), sp["pts"]) for sp in extra.get("site_patches", [])
                                    if sp.get("picture") is not False],
                           markings=extra.get("markings", []), houses=[b["pts"] for b in extra.get("house_blocks", [])],
                           looks={"buildings": buildings, "plans": plans, "defaults": extra["defaults"],
                                  "details": details} if rich else None, turf=turf,
                           drawn=extra["ground"].get("drawn_lawns") or [])
    if a.levels_out:
        cg.save_levels(ground, Path(a.levels_out))
    for i, p in enumerate([p for p in paths if not p.get('graph_only')] if not photo else []):
        k = kind(p)
        pts = [nodes[n] for n in p["n"]]
        rgb = (0.3, 0.3, 0.32) if k == "service" else (0.72, 0.71, 0.68)
        links += strip_links(f"walk{i}", pts, WALK_WIDTH.get(k, 2.0), ground.curb + 0.004 + 0.001 * (i % 3), 0.002, rgb)
    PATCH = {"grass": "0.30 0.33 0.23", "concrete": "0.72 0.71 0.68", "asphalt": "0.25 0.25 0.27",
             "concrete_at_road_level": "0.66 0.65 0.63"}
    for i, sp in enumerate(extra.get("site_patches", [])):
        if sp.get("visual") is False:            # the photo already shows it; the patch only corrects the levels
            continue
        if photo and a.ground_look == "clear":   # painted into the ground picture, in the same colours as the rest
            continue
        if sp.get("picture") is False:           # levels only: the photo decides how it looks
            continue
        pk = sp["pts"][:-1] if sp["pts"][0] == sp["pts"][-1] else sp["pts"]
        cx = sum(p[0] for p in pk) / len(pk)
        cy = sum(p[1] for p in pk) / len(pk)
        poly = "".join(f"<point>{x - cx:.2f} {y - cy:.2f}</point>" for x, y in pk)
        c = PATCH.get(sp.get("material", "grass"), PATCH["grass"])
        links.append(f'<visual name="patch{i}"><pose>{cx:.2f} {cy:.2f} {ground.height(cx, cy) + 0.008 + 0.002 * i:.3f} 0 0 0</pose>'
                     f"<geometry><polyline>{poly}<height>0.002</height></polyline></geometry>"
                     f"<material><ambient>{c} 1</ambient><diffuse>{c} 1</diffuse></material></visual>")
    furniture = clutter(rng, paths, nodes, a.clutter, buildings, ground, solid_trees) if a.clutter else []
    placed = list(details["furniture"]) + [f for d in details["buildings"].values() for f in d.get("furniture") or []]
    for k, f in enumerate(placed):               # furniture that stands at a known place
        x, y = f["at"]
        yaw = math.radians(f.get("yaw_deg", 0.0))
        CLUTTER_LOG.append({"kind": f["kind"], "x": round(x, 2), "y": round(y, 2), "yaw": round(yaw, 3),
                            "radius": campus_furniture.CATALOGUE[f["kind"]]["radius"], "placed": True})
        furniture.append(campus_furniture.sdf(f["kind"], f"placed_{f['kind']}_{k}", x, y,
                                              ground.height(x, y) + cb.platform_top(details["structures"], x, y), yaw))
    for p in plans.values():                     # columns are known static obstacles too
        for c in p["columns"]:
            CLUTTER_LOG.append({"kind": "column", "x": c["x"], "y": c["y"], "radius": round(c["size_m"] * 0.71, 2)})
    peds = ""
    ped_starts = []
    if a.pedestrians:
        prng = random.Random(a.seed + 1000)
        walk_edges = [e for e in edges if e[3]["length_m"] > 5]
        for i in range(a.pedestrians):
            a_, b_, pts, _ = prng.choice(walk_edges)
            p0, p1 = pts[0], pts[1]
            yaw = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
            ped_starts.append([round(p0[0], 2), round(p0[1], 2)])
            peds += pedestrian_model(i, p0[0], p0[1], yaw, prng, ground.height(p0[0], p0[1]))
    bmodels = "".join(building_model(i, b, extra["defaults"], plans.get(b.get("name")), fronts=rich)
                      for i, b in enumerate(buildings))
    structs_sdf, struct_things, wall_lines = cb.structures_sdf(details["structures"], ground.height)
    CLUTTER_LOG.extend(struct_things)
    # spawn 3 m along the route (the SULB node touches the building wall), facing along it
    route_pts = [q for _, poly, _ in route for q in poly] or [nodes[endpoints["SULB"]["osm_node_index"]]] * 2
    acc, spawn, yaw0 = 0.0, route_pts[0], 0.0
    for p0, p1 in zip(route_pts[:-1], route_pts[1:]):
        L = seg_len(p0, p1)
        yaw0 = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        if acc + L >= a.spawn_at:
            f = (a.spawn_at - acc) / L
            spawn = (p0[0] + f * (p1[0] - p0[0]), p0[1] + f * (p1[1] - p0[1]))
            break
        acc += L
    sensors = ("\n    <plugin filename=\"gz-sim-sensors-system\" name=\"gz::sim::systems::Sensors\"><render_engine>ogre2</render_engine></plugin>"
               "\n    <plugin filename=\"gz-sim-imu-system\" name=\"gz::sim::systems::Imu\"/>"
               "\n    <plugin filename=\"gz-sim-navsat-system\" name=\"gz::sim::systems::NavSat\"/>") if a.sensors else ""
    cart = "" if a.no_cart else (f'\n    <include><uri>model://{a.model}</uri><name>cart</name>'
                                 f"<pose>{spawn[0]:.2f} {spawn[1]:.2f} {ground.height(*spawn) + 0.02:.3f} 0 0 {yaw0:.3f}</pose></include>")
    # photo mode: one collision mesh inside the pnw_ground model (fast); drawn mode: boxes (slow, self-contained)
    levels_sdf = ('<collision name="raised"><geometry><mesh><uri>model://pnw_ground/meshes/collision.obj</uri></mesh>'
                  f"</geometry>{cg.FRICTION}</collision>") if photo else cg.collision_sdf(ground, visuals=True)
    drag = ""
    if photo and turf and a.ground_look == "clear":
        levels_sdf += "\n      " + cg.turf_sdf()
        if turf["crr"] > 0 and not a.no_cart:     # rolling resistance on the same cells (Unity: LawnDrag.cs)
            drag = "\n    " + cg.turf_plugin_sdf(turf["crr"], turf["crr_per_mps"])
    detector = f"<dart><collision_detector>{a.collision_detector}</collision_detector></dart>" if a.collision_detector else ""
    sky = "<sky></sky>" if rich and a.lighting == "day" else ""      # a sky with clouds instead of one flat colour
    gps_lat0, gps_lon0 = osm["origin_latlon"]      # the campus frame origin: what the simulated GPS reports at (0, 0)
    world = f"""<?xml version="1.0"?>
<!-- GENERATED by tools/gen_campus.py (lighting={a.lighting}, clutter={a.clutter}, seed={a.seed}). Do not edit.
     Map data (c) OpenStreetMap contributors, ODbL 1.0 (snapshot {osm['osm_base']}). Calumet Hall footprint is a guess.
     Ground levels, curb ramps and trees: tools/campus_ground.py (USGS 3DEP lidar 2018, public domain). Simulation only. -->
<sdf version="1.11">
  <world name="pnw_hammond">
    <physics name="1ms" type="ignored"><max_step_size>0.001</max_step_size><real_time_factor>{a.rtf}</real_time_factor>{detector}</physics>
    <spherical_coordinates><surface_model>EARTH_WGS84</surface_model><world_frame_orientation>ENU</world_frame_orientation>
      <latitude_deg>{gps_lat0}</latitude_deg><longitude_deg>{gps_lon0}</longitude_deg><elevation>180</elevation><heading_deg>0</heading_deg></spherical_coordinates>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>{sensors}{drag}
    <scene><ambient>{amb[0]} {amb[1]} {amb[2]} 1</ambient><background>{bg[0]} {bg[1]} {bg[2]} 1</background><shadows>true</shadows>{sky}</scene>
    <light type="directional" name="sun"><cast_shadows>true</cast_shadows><pose>0 0 50 0 0 0</pose>
      <diffuse>{sun[0]} {sun[1]} {sun[2]} 1</diffuse><specular>0.2 0.2 0.2 1</specular>
      <direction>{sdir[0]} {sdir[1]} {sdir[2]}</direction></light>
    <model name="ground"><static>true</static><link name="link">
      <collision name="c"><geometry><plane><normal>0 0 1</normal><size>1000 1400</size></plane></geometry>
        <surface><friction><ode><mu>0.9</mu><mu2>0.9</mu2></ode></friction></surface></collision>
      <visual name="v"><geometry><plane><normal>0 0 1</normal><size>1000 1400</size></plane></geometry>
        <material><ambient>0.32 0.45 0.25 1</ambient><diffuse>0.32 0.45 0.25 1</diffuse></material></visual>
    </link></model>
    {'<include><uri>model://pnw_ground</uri><name>aerial_photo</name></include>' if photo else ''}
    <model name="surfaces"><static>true</static><link name="link">{''.join(links)}</link></model>
    <model name="ground_levels"><static>true</static><link name="link">{levels_sdf}</link></model>
    <model name="furniture"><static>true</static><link name="link">{''.join(furniture)}</link></model>{bmodels}{structs_sdf}{peds}{cart}
  </world>
</sdf>
"""
    Path(a.world).parent.mkdir(parents=True, exist_ok=True)
    Path(a.world).write_text(world)

    if a.truth_json:
        Path(a.truth_json).parent.mkdir(parents=True, exist_ok=True)
        Path(a.truth_json).write_text(json.dumps({
            "note": "ground truth for perception evaluation (simulation only)", "frame": "map (campus frame)",
            "clutter": CLUTTER_LOG, "pedestrian_starts": ped_starts,
            "ground": {"curb_height_m": ground.curb, "ramps": ground.ramps, "flares": ground.flares, "grades": ground.grades},
            "buildings": [{"name": b.get("name"), "pts": b["pts"]} for b in buildings],
            # buildings with details: the walls that really stand at ground level, the roofed open areas
            # (no sky above: no GPS there on the real cart) and the courtyards
            "ground_floor_walls": [{"building": n, "rects": [list(r) for r in p["slabs"][0]["rects"]]} for n, p in plans.items()],
            "roofed_areas": [{"building": n, "pts": r["pts"], "clear_height_m": r["clear_height_m"]}
                             for n, p in plans.items() for r in p["roofed"]],
            "courtyards": [{"building": n, "pts": c} for n, p in plans.items() for c in p["courtyards"]],
            "walls": wall_lines,
            "raised_ground": [{"kind": st["kind"], **{k: st[k] for k in ("pts", "top_m", "from", "to", "width_m", "rise_m", "risers") if k in st}}
                              for st in details["structures"] if st.get("kind") in ("platform", "ramp", "steps")]}))

    if a.route_json:
        wps = []
        for _, poly, _ in route:
            for q in poly:
                if not wps or seg_len(wps[-1], q) > 0.05:
                    wps.append([round(q[0], 2), round(q[1], 2)])
        Path(a.route_json).write_text(json.dumps({"from": "SULB", "to": "Calumet Hall", "length_m": round(length, 1),
                                                  "edge_ids": [e[0] for e in route], "waypoints": wps}))

    # --- map ------------------------------------------------------------------------------
    if a.map and not a.no_map:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(8, 11))
        if photo:
            from PIL import Image as PILImage
            meta = json.loads((SRC / "indiana" / "meta.json").read_text())
            kx, ky = math.cos(math.radians(meta["lat0"])) * 111320, 110574
            e = meta["img"]["ext"]
            ext = [(e["xmin"] - meta["lon0"]) * kx, (e["xmax"] - meta["lon0"]) * kx,
                   (e["ymin"] - meta["lat0"]) * ky, (e["ymax"] - meta["lat0"]) * ky]
            ax.imshow(PILImage.open(SRC / "indiana" / meta["img"]["file"]), extent=ext, zorder=0, alpha=0.85)
        for pk in ([] if photo else osm["parking"]):
            ax.fill(*zip(*pk), color="#d9d9d9", lw=0)
        for r in osm["roads"]:
            if not photo:
                ax.plot(*zip(*r["pts"]), color="#9a9a9a", lw=6, solid_capstyle="round", zorder=1)
        for p in paths:
            k = kind(p)
            ax.plot(*zip(*[nodes[n] for n in p["n"]]), color="#bdbdbd" if k == "service" else "#6c757d",
                    lw=1.2 if k != "crossing" else 2.2, zorder=2, ls="-" if k != "crossing" else ":")
        for _, _, pts, meta in edges:                 # indoor links: mapped, never driven
            if meta.get("indoor"):
                ax.plot(*zip(*pts), color="#7b2cbf", lw=1.6, ls=(0, (2, 2)), zorder=3.4)
        for b in buildings:
            ax.fill(*zip(*b["pts"]), color="#f4a261" if b.get("approximate") else "#c9b79c",
                    ec="#7a6a55", lw=0.8, zorder=3, alpha=0.55 if photo else 1.0)
            cx = sum(p[0] for p in b["pts"]) / len(b["pts"])
            cy = sum(p[1] for p in b["pts"]) / len(b["pts"])
            short = (b.get("name") or "").replace("Building", "").replace("Laboratory", "Lab")
            ax.text(cx, cy, short[:28] + (" (approx.)" if b.get("approximate") else ""), fontsize=6,
                    ha="center", va="center", zorder=5)
        for p in plans.values():                 # roofed open ground floors, courtyards, columns
            for r in p["roofed"]:
                ax.fill(*zip(*r["pts"]), color="#8ecae6", ec="#219ebc", lw=0.6, zorder=3.5, alpha=0.8)
            for c in p["courtyards"]:
                ax.fill(*zip(*c), color="#b7e4c7", ec="#52b788", lw=0.6, zorder=3.5, alpha=0.9)
            if p["columns"]:
                ax.plot([c["x"] for c in p["columns"]], [c["y"] for c in p["columns"]], ".", color="#023047", ms=1.6, zorder=3.6)
        for _, poly, _ in route:
            ax.plot(*zip(*poly), color="#e63946", lw=3.2, zorder=4)
        for label, ep in endpoints.items():
            x, y = graph_nodes[ep["osm_node_index"]]
            ax.plot(x, y, "o", color="#1d3557", ms=7, zorder=6)
            ax.annotate(label, (x, y), xytext=(6, 6), textcoords="offset points", fontsize=8, weight="bold", zorder=6)
        ax.set_aspect("equal")
        ax.set_xlim(cg.X0, cg.X0 + cg.W * cg.RES)
        ax.set_ylim(cg.Y1 - cg.H * cg.RES, cg.Y1)
        ax.set_xlabel("x east (m)")
        ax.set_ylabel("y north (m)")
        ax.set_title(f"PNW Hammond walkways: SULB to Calumet Hall, {length:.1f} m (red)\n"
                     "Map data (c) OpenStreetMap contributors (ODbL); aerial: Indiana GIO 2023 (CC0). Calumet Hall traced, +/-5 m.",
                     fontsize=9)
        ax.grid(alpha=0.2)
        fig.tight_layout()
        Path(a.map).parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(a.map, dpi=130)

    print(json.dumps({
        "world": a.world, "graph": a.graph, "graph_nodes": len(gnodes), "graph_edges_directed": len(edge_rows),
        "buildings": len(buildings), "clutter": a.clutter,
        "ground": {"curb_height_m": ground.curb, "car_surface_share": round(float(ground.car.mean()), 3),
                   "raised_boxes": len(cg.rectangles(~ground.car)), "curb_ramps": len(ground.ramps), "flush_edges": len(ground.grades),
                   "trees": len(trees), "trees_with_solid_trunk": len(solid_trees)}, "pedestrians": a.pedestrians,
        "endpoints": {k: {"node": v["node"], "door_gap_m": v["door_gap_m"]} for k, v in endpoints.items()},
        "route_sulb_to_calumet_m": round(length, 1) if length else None,
        "route_edges": len(route), "route_street_crossings": crossings,
        "route_edge_ids": [e[0] for e in route],
    }, indent=1))


if __name__ == "__main__":
    main()
