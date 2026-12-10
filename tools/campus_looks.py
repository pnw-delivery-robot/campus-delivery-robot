#!/usr/bin/env python3
"""How the campus LOOKS beyond the ground picture: building fronts and tree crowns. Visual only.

Nothing here changes a collision, a height or a trunk: the cart's wheels and its 2D LiDAR meet the same world.
The camera sees a different one, and so does a person looking at the simulator.

  building fronts  one thin textured panel per wall, 3.5 cm outside it, repeating a 3.6 m bay of brick,
                   concrete, siding or metal with windows (worlds_src/assets/facades/*.jpg, baked by
                   tools/blender/make_facades.py; eleven kinds since 10 Dec 2026). Which kind a building gets:
                   `facade:` in worlds_src/pnw_hammond_extra.yaml, with its source (`windows: none`: plain walls).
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
               "concrete_grey": (0.66, 0.65, 0.62), "panel_silver": (0.70, 0.72, 0.74), "garage_brick": (0.40, 0.25, 0.19),
               # added 10 Dec 2026 (worlds_src/street_view/fronts_2026-12-10.yaml)
               "brick_buff": (0.73, 0.62, 0.46), "brick_red_ribbon": (0.56, 0.31, 0.23),
               "brick_red_metal": (0.33, 0.38, 0.36), "siding_tan": (0.78, 0.70, 0.54), "metal_tan": (0.72, 0.64, 0.50)}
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


def _plan_walls(plan: dict, z: float) -> list:
    """Walls of a building with open floors or courtyards, at height z: [(a, c)] with the outside to the right
    of a -> c. They are the outer faces of the rectangles it is built from at that height, so the back wall of
    a covered walkway and the walls round a courtyard are walls too, not only the outline."""
    rects = [r for s in plan["slabs"] if s["z0"] - 1e-9 <= z < s["z1"] for r in s["rects"]]

    def solid(x, y):
        return any(r[0] - 1e-6 < x < r[2] + 1e-6 and r[1] - 1e-6 < y < r[3] + 1e-6 for r in rects)
    faces: dict = {}
    for x0, y0, x1, y1 in rects:
        for along_x, const, lo, hi, sign in ((True, y0, x0, x1, -1), (True, y1, x0, x1, 1),
                                             (False, x0, y0, y1, -1), (False, x1, y0, y1, 1)):
            n = max(1, round((hi - lo) / 0.25))
            step = (hi - lo) / n
            for i in range(n):
                t = lo + (i + 0.5) * step
                out = (t, const + sign * 0.05) if along_x else (const + sign * 0.05, t)
                if not solid(*out):
                    faces.setdefault((along_x, round(const, 3), sign), []).append((lo + i * step, lo + (i + 1) * step))
    walls = []
    for (along_x, const, sign), iv in sorted(faces.items()):
        iv.sort()
        merged = [list(iv[0])]
        for t0, t1 in iv[1:]:
            if t0 <= merged[-1][1] + 1e-6:
                merged[-1][1] = max(merged[-1][1], t1)
            else:
                merged.append([t0, t1])
        for t0, t1 in merged:
            if t1 - t0 < 0.6:
                continue
            if along_x:
                walls.append(((t0, const), (t1, const)) if sign < 0 else ((t1, const), (t0, const)))
            else:
                walls.append(((const, t1), (const, t0)) if sign < 0 else ((const, t0), (const, t1)))
    return walls


def facades(buildings: list, plans: dict, defaults: dict, base_z: float, doors: dict, atlas: dict) -> tuple:
    """({kind: Obj}, counts) for every building: panels for each floor of each wall and for the parapet."""
    bay = atlas["bay_m"]
    rows = atlas["rows"]
    eps = 0.0006                                  # keep a hair inside each row of the picture
    meshes: dict = {}
    count = {"walls": 0, "panels": 0, "doors": 0, "doors_without_a_wall": []}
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
        bdoors = {d.get("name", str(k)): d["at"] for k, d in enumerate(doors.get(b.get("name"), []))}
        placed = set()
        for f in range(levels + 1):
            top = f == levels
            z0 = base_z + f * storey
            z1 = h if top else z0 + storey
            row = "parapet" if top else "ground" if f == 0 else "typical"
            walls = _plan_walls(plan, (z0 + z1) / 2) if plan else list(zip(pts, pts[1:] + pts[:1]))
            for a, c in walls:
                L = math.dist(a, c)
                if L < 0.4:
                    continue
                ux, uy = (c[0] - a[0]) / L, (c[1] - a[1]) / L
                nx, ny = uy, -ux                   # the outside is to the right of a -> c
                count["walls"] += f == 0

                def quad(t0, t1, row, u0, u1):
                    v0, v1 = rows[row][0] + eps, rows[row][1] - eps
                    p = lambda t, z: (a[0] + ux * t + nx * PROUD, a[1] + uy * t + ny * PROUD, z)  # noqa: E731
                    mesh.tri([p(t0, z0), p(t1, z0), p(t1, z1), p(t0, z1)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)],
                             (nx, ny, 0.0))
                    count["panels"] += 1

                n = max(1, round(L / bay))
                if not top and (blank or L < 2.4):              # too short for a window: plain wall, not squeezed
                    quad(0.0, L, "blank", 0.0, L / bay)
                    continue
                here = {}
                if f == 0:                                      # a door written down for this wall
                    for name, (dx, dy) in bdoors.items():
                        t = (dx - a[0]) * ux + (dy - a[1]) * uy
                        if abs((dx - a[0]) * nx + (dy - a[1]) * ny) < 1.5 and 0 <= t <= L and name not in placed:
                            here[min(n - 1, int(t / (L / n)))] = name
                if not here:
                    quad(0.0, L, row, 0.0, float(n))
                    continue
                for k in range(n):
                    quad(L * k / n, L * (k + 1) / n, "door" if k in here else row, 0.0, 1.0)
                placed |= set(here.values())
                count["doors"] += len(here)
        count["doors_without_a_wall"] += [f"{b.get('name')}: {n}" for n in bdoors if n not in placed]
        # square piers of a brick building are brick too (round columns stay plain concrete)
        if plan and kind.startswith("brick"):
            v0 = rows["blank"][0] + eps
            for col in plan["columns"]:
                if col["shape"] == "round":
                    continue
                x, y, hs, top_z = col["x"], col["y"], col["size_m"] / 2 + PROUD, col["top_z"]
                v1 = v0 + (rows["blank"][1] - rows["blank"][0] - 2 * eps) * min(1.0, (top_z - base_z) / atlas["storey_m"])
                u1 = col["size_m"] / bay
                for (ax, ay), (bx, by), n in ((( -1, -1), (1, -1), (0.0, -1.0)), ((1, -1), (1, 1), (1.0, 0.0)),
                                             ((1, 1), (-1, 1), (0.0, 1.0)), ((-1, 1), (-1, -1), (-1.0, 0.0))):
                    mesh.tri([(x + ax * hs, y + ay * hs, base_z), (x + bx * hs, y + by * hs, base_z),
                              (x + bx * hs, y + by * hs, top_z), (x + ax * hs, y + ay * hs, top_z)],
                             [(0.0, v0), (u1, v0), (u1, v1), (0.0, v1)], (n[0], n[1], 0.0))
                count["piers"] = count.get("piers", 0) + 1
    return meshes, count


ROOF_COLOUR = "0.30 0.30 0.31"     # a dark flat roof, whatever the walls are made of


def roofs_of_plans(plans: dict) -> "cg.Obj":
    """A thin dark cover on the roof of every building that is built from rectangles (the others get theirs as
    a polyline in the world file): seen from above, a roof is not the colour of the walls."""
    mesh = cg.Obj()
    for p in plans.values():
        top = max(p["slabs"], key=lambda s: s["z1"])
        z = top["z1"] + 0.03
        for x0, y0, x1, y1 in top["rects"]:
            mesh.tri([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 0)] * 4, (0.0, 0.0, 1.0))
    return mesh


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
    roofs = roofs_of_plans(plans)
    if roofs.f:
        roofs.write(out / "meshes" / "roofs.obj", "GENERATED: dark roof covers (tools/campus_looks.py). Looks only.")
        vis.append(f'<visual name="roofs"><cast_shadows>false</cast_shadows><geometry><mesh><uri>meshes/roofs.obj</uri></mesh>'
                   f"</geometry><material><ambient>{ROOF_COLOUR} 1</ambient><diffuse>{ROOF_COLOUR} 1</diffuse>"
                   "<specular>0.02 0.02 0.02 1</specular></material></visual>")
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
