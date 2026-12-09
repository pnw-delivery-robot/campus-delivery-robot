#!/usr/bin/env python3
"""How the campus LOOKS beyond the ground picture: building fronts and tree crowns. Visual only.

Nothing here changes a collision, a height or a trunk: the cart's wheels and its 2D LiDAR meet the same world.
The camera sees a different one, and so does a person looking at the simulator.

  building fronts  one thin textured panel per wall, 3.5 cm outside it, repeating a 3.6 m bay of brick or
                   concrete with windows (worlds_src/assets/facades/*.jpg, baked by tools/blender/make_facades.py).
                   Which kind a building gets: `facade:` in worlds_src/pnw_hammond_extra.yaml, with its source.
                   The window rhythm is generic. Doors written down in pnw_hammond_building_details.yaml get a
                   door bay at their place.
  tree crowns      one of five lumpy shapes per tree (worlds_src/assets/trees/*.obj, made by
                   tools/blender/make_trees.py), scaled to the height and crown width the lidar measured.

`gen_campus.py --plain-looks` gives the old look (flat walls with dark bands, eight-sided crowns).
"""
from __future__ import annotations

import json
import math
import shutil
from pathlib import Path

import campus_buildings as cb
import campus_ground as cg

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "worlds_src/assets"
PROUD = 0.035                    # how far a front panel stands out from its wall, m
DEFAULT_FACADE = "concrete_grey"
# what a wall of each kind looks like from far away: the colour of the block behind the panels
WALL_COLOUR = {"brick_brown": (0.38, 0.23, 0.17), "brick_red": (0.56, 0.31, 0.23), "concrete_cream": (0.78, 0.73, 0.62),
               "concrete_grey": (0.66, 0.65, 0.62), "panel_silver": (0.70, 0.72, 0.74), "garage_brick": (0.40, 0.25, 0.19)}
HI_MARGIN = 45.0                 # trees this close to the route picture get the detailed crown, m
TINTS = {"a": "1 1 1", "b": "0.84 0.96 0.78", "c": "1 0.95 0.72"}        # three greens; SDF colours stop at 1


# ---- building fronts -----------------------------------------------------------------------------------

def facade_of(b: dict) -> str:
    kind = b.get("facade") or DEFAULT_FACADE
    assert kind in WALL_COLOUR, f"{b.get('name')}: unknown facade {kind!r}; known: {sorted(WALL_COLOUR)}"
    return kind


def _ccw(pts: list) -> list:
    pts = pts[:-1] if pts[0] == pts[-1] else list(pts)
    area2 = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1]))
    return pts if area2 > 0 else pts[::-1]


def _runs(a, b, L, nx, ny, z, plan, min_len=0.6):
    """Stretches of the edge a-b that have a wall at height z: [(t0, t1)] in metres from a."""
    if not plan:
        return [(0.0, L)]
    n = max(1, int(L / 0.25))
    solid = [not cb.wall_missing(a[0] + (b[0] - a[0]) * (i + 0.5) / n, a[1] + (b[1] - a[1]) * (i + 0.5) / n, nx, ny, plan, z)
             for i in range(n)]
    out, s0 = [], None
    for i, ok in enumerate(solid + [False]):
        if ok and s0 is None:
            s0 = i
        if not ok and s0 is not None:
            if (i - s0) * L / n >= min_len:
                out.append((s0 * L / n, i * L / n))
            s0 = None
    return out


def facades(buildings: list, plans: dict, defaults: dict, base_z: float, doors: dict, atlas: dict) -> tuple:
    """({kind: Obj}, counts) for every building: panels for each floor of each wall and for the parapet."""
    bay = atlas["bay_m"]
    rows = atlas["rows"]
    eps = 0.0006                                  # keep a hair inside each row of the picture
    meshes: dict = {}
    count = {"walls": 0, "panels": 0, "doors": 0}
    for b in buildings:
        kind = facade_of(b)
        mesh = meshes.setdefault(kind, cg.Obj())
        pts = _ccw(b["pts"])
        h = cg_height(b, defaults)
        plan = plans.get(b.get("name"))
        parapet = atlas["parapet_m"] if h - base_z > 4.5 else 0.4
        # floors: as stated for the building, else as many 3.7 m storeys as fit under its measured roof
        levels = max(1, int(b.get("levels") or round((h - base_z - parapet) / 3.7)))
        storey = (h - base_z - parapet) / levels
        blank = b.get("windows") == "none"
        bdoors = [d["at"] for d in doors.get(b.get("name"), [])]
        for a, c in zip(pts, pts[1:] + pts[:1]):
            L = math.dist(a, c)
            if L < 0.4:
                continue
            ux, uy = (c[0] - a[0]) / L, (c[1] - a[1]) / L
            nx, ny = uy, -ux                       # outside is to the right of a counter-clockwise outline
            count["walls"] += 1

            def quad(t0, t1, z0, z1, row, u0, u1):
                v0, v1 = rows[row][0] + eps, rows[row][1] - eps
                p = lambda t, z: (a[0] + ux * t + nx * PROUD, a[1] + uy * t + ny * PROUD, z)  # noqa: E731
                mesh.tri([p(t0, z0), p(t1, z0), p(t1, z1), p(t0, z1)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], (nx, ny, 0.0))
                count["panels"] += 1

            for f in range(levels + 1):
                top = f == levels
                z0 = base_z + f * storey
                z1 = h if top else z0 + storey
                row = "parapet" if top else "ground" if f == 0 else "typical"
                for t0, t1 in _runs(a, c, L, nx, ny, (z0 + z1) / 2, plan):
                    R = t1 - t0
                    n = max(1, round(R / bay))
                    if not top and (blank or R < 2.4):          # too short for a window: plain wall, not squeezed
                        quad(t0, t1, z0, z1, "blank", 0.0, R / bay)
                        continue
                    here = set()
                    if f == 0:                                  # a door written down for this wall
                        for dx, dy in bdoors:
                            t = (dx - a[0]) * ux + (dy - a[1]) * uy
                            off = abs((dx - a[0]) * nx + (dy - a[1]) * ny)
                            if off < 1.5 and t0 <= t <= t1:
                                here.add(min(n - 1, int((t - t0) / (R / n))))
                    if not here:
                        quad(t0, t1, z0, z1, row, 0.0, float(n))
                        continue
                    for k in range(n):
                        quad(t0 + R * k / n, t0 + R * (k + 1) / n, z0, z1, "door" if k in here else row, 0.0, 1.0)
                    count["doors"] += len(here)
    return meshes, count


def cg_height(b, defaults):
    levels = b.get("levels") or defaults["default_levels"]
    return b.get("height") or levels * b.get("storey_height_m", defaults["storey_height_m"]) + b.get("extra_height_m", 0)


def write_facades(out: Path, buildings, plans, defaults, base_z, details) -> str:
    """Write the panel meshes and their pictures into the ground model; return its <visual> elements."""
    atlas = json.loads((ASSETS / "facades/atlas.json").read_text())
    doors = {name: d.get("doors") or [] for name, d in details.get("buildings", {}).items()}
    meshes, count = facades(buildings, plans, defaults, base_z, doors, atlas)
    (out / "meshes").mkdir(parents=True, exist_ok=True)
    (out / "materials/textures").mkdir(parents=True, exist_ok=True)
    vis = []
    for kind, mesh in sorted(meshes.items()):
        if not mesh.f:
            continue
        mesh.write(out / "meshes" / f"facade_{kind}.obj",
                   "GENERATED: building fronts, one panel per floor of each wall (tools/campus_looks.py). Looks only.")
        shutil.copyfile(ASSETS / "facades" / f"{kind}.jpg", out / "materials/textures" / f"facade_{kind}.jpg")
        vis.append(f"""<visual name="facade_{kind}"><cast_shadows>false</cast_shadows>
    <geometry><mesh><uri>meshes/facade_{kind}.obj</uri></mesh></geometry>
    <material><ambient>1 1 1 1</ambient><diffuse>1 1 1 1</diffuse><specular>0.08 0.08 0.08 1</specular>
      <pbr><metal><albedo_map>materials/textures/facade_{kind}.jpg</albedo_map><roughness>0.8</roughness><metalness>0</metalness></metal></pbr>
    </material></visual>""")
    write_facades.last = count
    return "\n  ".join(vis)


# ---- tree crowns ---------------------------------------------------------------------------------------

def _load_crown(path: Path):
    v, vn, vt, faces = [], [], [], []
    for line in path.read_text().splitlines():
        p = line.split()
        if not p:
            continue
        if p[0] == "v":
            v.append(tuple(float(x) for x in p[1:4]))
        elif p[0] == "vn":
            vn.append(tuple(float(x) for x in p[1:4]))
        elif p[0] == "vt":
            vt.append(tuple(float(x) for x in p[1:3]))
        elif p[0] == "f":
            faces.append([tuple(int(i) - 1 for i in c.split("/")) for c in p[1:4]])
    return v, vn, vt, faces


def crown_shape(aspect: float, pick: int) -> str:
    """Which shape suits a crown that is `aspect` times as tall as it is wide."""
    if aspect > 2.1:
        return "cone"
    if aspect > 1.45:
        return ("oval", "oval", "cone")[pick % 3]
    if aspect < 0.85:
        return ("broad", "broad", "open")[pick % 3]
    return ("round", "open", "round", "broad", "oval")[pick % 5]


def write_crowns(out_dir: Path, trees, ground, hi_box) -> str:
    """Tree crowns as three meshes (three greens); returns the <visual> elements. trees: (x, y, height, crown radius)."""
    shapes = {(s, lod): _load_crown(ASSETS / "trees" / f"crown_{s}_{lod}.obj")
              for s in ("round", "broad", "oval", "open", "cone") for lod in ("hi", "lo")}
    out = {k: {"v": [], "vt": [], "vn": [], "f": []} for k in TINTS}
    n_hi = 0
    for i, (x, y, h, cr) in enumerate(trees):
        _, base = cg.tree_shape(h)
        z0 = ground.height(x, y)
        cz, rz = z0 + (h + base) / 2, (h - base) / 2
        key = (i * 2654435761) & 0xFFFF                     # the same tree gets the same crown on every build
        near = hi_box[0] - HI_MARGIN <= x <= hi_box[1] + HI_MARGIN and hi_box[2] - HI_MARGIN <= y <= hi_box[3] + HI_MARGIN
        n_hi += near
        v, vn, vt, faces = shapes[(crown_shape(rz / max(cr, 0.3), key), "hi" if near else "lo")]
        yaw = (key % 360) * math.pi / 180
        c, s = math.cos(yaw), math.sin(yaw)
        sx = cr * (0.94 + 0.12 * ((key >> 4) % 10) / 9)
        m = out["abc"[(key >> 8) % 3]]
        b0, b1 = len(m["v"]), len(m["vt"])
        for px, py, pz in v:
            m["v"].append((x + sx * (c * px - s * py), y + sx * (s * px + c * py), cz + rz * pz))
        for qx, qy, qz in vn:                               # normals of a squashed shape: scale by the inverse
            ax, ay, az = (c * qx - s * qy) / sx, (s * qx + c * qy) / sx, qz / rz
            L = math.sqrt(ax * ax + ay * ay + az * az) or 1.0
            m["vn"].append((ax / L, ay / L, az / L))
        m["vt"].extend(vt)
        for tri in faces:
            m["f"].append("f " + " ".join(f"{b0 + a + 1}/{b1 + t + 1}/{b0 + n + 1}" for a, t, n in tri))
    (out_dir.parent / "materials/textures").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ASSETS / "trees/leaves.jpg", out_dir.parent / "materials/textures/leaves.jpg")
    vis = []
    for k, m in out.items():
        with open(out_dir / f"crowns_{k}.obj", "w") as fh:
            fh.write("# GENERATED: tree crowns (height and width from lidar, shape from worlds_src/assets/trees). Looks only.\n")
            fh.writelines(f"v {a:.3f} {b:.3f} {c_:.3f}\n" for a, b, c_ in m["v"])
            fh.writelines(f"vt {a:.4f} {b:.4f}\n" for a, b in m["vt"])
            fh.writelines(f"vn {a:.3f} {b:.3f} {c_:.3f}\n" for a, b, c_ in m["vn"])
            fh.write("\n".join(m["f"]) + "\n")
        vis.append(f"""<visual name="crowns_{k}"><geometry><mesh><uri>meshes/crowns_{k}.obj</uri></mesh></geometry>
    <material><ambient>{TINTS[k]} 1</ambient><diffuse>{TINTS[k]} 1</diffuse><specular>0.02 0.02 0.02 1</specular>
      <pbr><metal><albedo_map>materials/textures/leaves.jpg</albedo_map><roughness>0.95</roughness><metalness>0</metalness></metal></pbr>
    </material></visual>""")
    write_crowns.last = {"trees": len(trees), "detailed": int(n_hi), "triangles": sum(len(m["f"]) for m in out.values())}
    return "\n  ".join(vis)
