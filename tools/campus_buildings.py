#!/usr/bin/env python3
"""Building details for the campus world: covered walkways under upper floors, columns, courtyards,
canopies and furniture that stands at a known place.

Input: worlds_src/pnw_hammond_building_details.yaml (every entry carries its source). A building that is not
in that file is built exactly as before: one solid block of its footprint (gen_campus.building_model).

A building with details is built from slabs, bottom to top:
  - `open_ground_floor` areas have no walls up to their `clear_height_m`; the floors above stay.
  - `courtyards` are open to the sky for the whole height.
  - `columns` are added as cylinders or square posts.
Footprints and cut-outs must be rectilinear in the campus frame (edges along x or y). The campus is built on a
north-south grid, so this holds; a cut-out with a slanted edge is refused instead of being built wrong.

    python tools/campus_buildings.py            # print what the details file builds, building by building
"""
from __future__ import annotations

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DETAILS = ROOT / "worlds_src/pnw_hammond_building_details.yaml"
OSM = ROOT / "worlds_src/pnw_hammond_osm.json"
EXTRA = ROOT / "worlds_src/pnw_hammond_extra.yaml"
CONCRETE = (0.72, 0.71, 0.68)


def load_osm(extra: dict | None = None) -> dict:
    """The OpenStreetMap extract with its building outlines moved by `building_moves` (pnw_hammond_extra.yaml):
    OSM's outlines lie about 1.5 m west of the 2018 lidar roofs (docs/reports/2026-12-10-building-offsets/).
    Whatever builds or checks the campus reads the outlines through this. The lidar and photo tracers
    (campus_lidar.py, campus_roads.py) still read OSM's own outlines: they use them only to keep roofs out of
    the ground, grown by 3 m or more, which covers the move."""
    osm = json.loads(OSM.read_text())
    if extra is None:
        extra = yaml.safe_load(EXTRA.read_text())
    move_buildings(osm["buildings"], extra.get("building_moves") or [])
    return osm


def move_buildings(blds: list, moves: list) -> None:
    """Move each named outline by its group's east_m, north_m (in place; `moved_m` says by how much). A group
    with `keep: true` stays where OSM has it. Every OSM building must be in exactly one group once there are
    any moves, so that a building added to the extract is not left behind unnoticed.

    A one-building group that moves apart from neighbours it touches overlaps them. Its `pts` then give the
    moved outline cut back to their walls (`cut_by`, tools/campus_building_fit.py --cut prints them); every
    corner must lie on the moved outline or on a neighbour's, so a changed move makes this fail, not drift."""
    if not moves:
        return
    group = {}
    for g in moves:
        if not g.get("source"):
            raise ValueError(f"building_moves: the group {g.get('buildings')} has no source")
        for n in g.get("buildings") or []:
            if n in group:
                raise ValueError(f"building_moves: {n} is in two groups")
            group[n] = g
    names = {b.get("name") for b in blds}
    if set(group) - names:
        raise ValueError(f"building_moves: no OSM building called {sorted(set(group) - names)}")
    if names - set(group):
        raise ValueError(f"building_moves: OSM buildings in no group: {sorted(n or '(unnamed)' for n in names - set(group))}")
    for b in blds:
        g = group[b.get("name")]
        if g.get("keep"):
            continue
        dx, dy = float(g["east_m"]), float(g["north_m"])
        b["osm_pts"] = b["pts"]
        b["pts"] = [[round(x + dx, 3), round(y + dy, 3)] for x, y in b["pts"]]
        b["moved_m"] = [dx, dy]
    by_name = {b.get("name"): b for b in blds}
    for g in moves:
        if not g.get("pts"):
            continue
        if len(g["buildings"]) != 1 or not g.get("cut_by"):
            raise ValueError(f"building_moves: pts need a group of one building and cut_by ({g['buildings']})")
        b = by_name[g["buildings"][0]]
        on = [ring(b["pts"])] + [ring(by_name[n]["pts"]) for n in g["cut_by"]]
        for x, y in g["pts"]:
            if min(_to_outline(x, y, q) for q in on) > 0.01:
                raise ValueError(f"building_moves: {b['name']}: the corner ({x}, {y}) of pts lies on neither its moved "
                                 f"outline nor {g['cut_by']}: cut it again (tools/campus_building_fit.py --cut)")
        b["cut_pts"] = b["pts"]
        b["pts"] = [[float(x), float(y)] for x, y in g["pts"]]


DOOR_M = 0.5    # a walkway node this close to OSM's own wall, or inside OSM's outline, belongs to the building


def follow_buildings(blds: list, nodes: list, which) -> list:
    """Walkway nodes that OpenStreetMap put on a building's wall (where a walk meets its door) or inside it (its
    indoor ways) move with the building (`building_moves`), so that a walk still ends at its door and an indoor
    way stays indoors. `which`: the node indices to consider (OSM's own, not placed by path_corrections).
    Changes `nodes` in place; returns [(index, from, to)]."""
    moved = [b for b in blds if b.get("moved_m")]
    out = []
    for n in sorted(which):
        x, y = nodes[n]
        best = None
        for b in moved:
            d = 0.0 if inside(x, y, b["osm_pts"]) else _to_outline(x, y, ring(b["osm_pts"]))
            if d <= DOOR_M and (best is None or d < best[0]):
                best = (d, b["moved_m"])
        if best:
            to = [round(x + best[1][0], 3), round(y + best[1][1], 3)]
            out.append((n, [x, y], to))
            nodes[n] = to
    return out


def _to_outline(x: float, y: float, q: list) -> float:
    best = 1e9
    for (x0, y0), (x1, y1) in zip(q, q[1:] + q[:1]):
        L2 = (x1 - x0) ** 2 + (y1 - y0) ** 2 or 1e-12
        t = max(0.0, min(1.0, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / L2))
        best = min(best, ((x - x0 - t * (x1 - x0)) ** 2 + (y - y0 - t * (y1 - y0)) ** 2) ** 0.5)
    return best


def load(path: Path = DETAILS) -> dict:
    """{"buildings": {name: {...}}, "furniture": [...], "structures": [...]}; empty when the file does not exist."""
    if not Path(path).exists():
        return {"buildings": {}, "furniture": [], "structures": []}
    d = yaml.safe_load(Path(path).read_text()) or {}
    return {"buildings": d.get("buildings") or {}, "furniture": d.get("furniture") or [],
            "structures": d.get("structures") or []}


def ring(pts: list) -> list:
    """The polygon without a repeated closing point."""
    return pts[:-1] if len(pts) > 1 and pts[0] == pts[-1] else pts


def inside(x: float, y: float, pts: list) -> bool:
    c = False
    p = ring(pts)
    for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / ((y1 - y0) or 1e-12) + x0:
            c = not c
    return c


def area(pts: list) -> float:
    p = ring(pts)
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2


def check_rectilinear(pts: list, what: str, tol: float = 0.05) -> None:
    p = ring(pts)
    for a, b in zip(p, p[1:] + p[:1]):
        if abs(a[0] - b[0]) > tol and abs(a[1] - b[1]) > tol:
            raise ValueError(f"{what}: edge {a} -> {b} is slanted; cut-outs must run along x or y")


def decompose(footprint: list, holes: list) -> list:
    """Rectangles (x0, y0, x1, y1) that cover the footprint minus the holes.
    A grid is laid through every corner; a cell is kept when its centre is in the footprint and in no hole;
    kept cells are merged along x, then rows with the same span are merged along y. A footprint whose walls
    are a few centimetres off the grid (OpenStreetMap ones are) moves by at most that much."""
    polys = [footprint] + list(holes)
    xs = sorted({round(p[0], 2) for poly in polys for p in ring(poly)})
    ys = sorted({round(p[1], 2) for poly in polys for p in ring(poly)})
    rows = []
    for y0, y1 in zip(ys[:-1], ys[1:]):
        cy = (y0 + y1) / 2
        runs, start = [], None
        for x0, x1 in zip(xs[:-1], xs[1:]):
            cx = (x0 + x1) / 2
            keep = inside(cx, cy, footprint) and not any(inside(cx, cy, h) for h in holes)
            if keep and start is None:
                start = x0
            if not keep and start is not None:
                runs.append((start, x0))
                start = None
        if start is not None:
            runs.append((start, xs[-1]))
        rows.append((y0, y1, runs))
    rects, open_ = [], {}        # open_: (x0, x1) -> [y0, y1] of a rectangle still growing upward
    for y0, y1, runs in rows:
        nxt = {}
        for r in runs:
            if r in open_ and abs(open_[r][1] - y0) < 1e-9:
                nxt[r] = [open_.pop(r)[0], y1]
            else:
                nxt[r] = [y0, y1]
        rects += [(r[0], v[0], r[1], v[1]) for r, v in open_.items()]
        open_ = nxt
    rects += [(r[0], v[0], r[1], v[1]) for r, v in open_.items()]
    return [r for r in rects if (r[2] - r[0]) > 0.02 and (r[3] - r[1]) > 0.02]


def column_points(spec: dict) -> list:
    """[(x, y), ...] for one `columns` entry: a `row` (from, to, count; ends included), a `grid` (from, to,
    nx, ny) or a list `at`."""
    if "at" in spec:
        return [tuple(p) for p in spec["at"]]
    if "row" in spec:
        (x0, y0), (x1, y1), n = spec["row"]["from"], spec["row"]["to"], int(spec["row"]["count"])
        if n == 1:
            return [((x0 + x1) / 2, (y0 + y1) / 2)]
        return [(x0 + (x1 - x0) * k / (n - 1), y0 + (y1 - y0) * k / (n - 1)) for k in range(n)]
    if "grid" in spec:
        (x0, y0), (x1, y1) = spec["grid"]["from"], spec["grid"]["to"]
        nx, ny = int(spec["grid"]["nx"]), int(spec["grid"]["ny"])
        return [(x0 + (x1 - x0) * i / max(nx - 1, 1), y0 + (y1 - y0) * j / max(ny - 1, 1))
                for i in range(nx) for j in range(ny)]
    raise ValueError(f"columns entry needs `row`, `grid` or `at`: {spec}")


# What in a details entry changes the building's solid block. An entry with none of these (only `doors`,
# `furniture`, notes) keeps the block as its outline is: plan() would rebuild it from rectangles, which squares a
# slanted or 45-degree corner and moves the outline the landmark parts follow (Potter's did, 18 Dec 2026).
RESHAPES = ("open_ground_floor", "courtyards", "columns", "canopies")


def reshapes(detail: dict) -> bool:
    """Does this building_details entry change the building's block (is it built from plan())?"""
    return any(detail.get(k) for k in RESHAPES)


def plan(b: dict, detail: dict, height: float, ground_z: float = 0.0) -> dict:
    """What gets built for one building: slabs of rectangles, columns, canopies, the roofed areas.
    `height` is the roof's z; clear heights in the file are above the ground under the building (`ground_z`)."""
    fp = b["pts"]
    name = b.get("name", "?")
    opens = detail.get("open_ground_floor") or []
    yards = detail.get("courtyards") or []
    for k, o in enumerate(opens):
        check_rectilinear(o["pts"], f"{name}: open_ground_floor[{k}]")
        if not 1.9 <= float(o["clear_height_m"]) < height - ground_z:
            raise ValueError(f"{name}: open_ground_floor[{k}] clear_height_m {o['clear_height_m']} is not between 1.9 m and the roof ({height} m)")
    for k, c in enumerate(yards):
        check_rectilinear(c["pts"], f"{name}: courtyards[{k}]")
    yard_polys = [c["pts"] for c in yards]
    ceil = lambda o: ground_z + float(o["clear_height_m"])      # noqa: E731
    breaks = sorted({ceil(o) for o in opens})
    slabs, z0 = [], 0.0
    for z1 in breaks + [height]:
        holes = yard_polys + [o["pts"] for o in opens if ceil(o) >= z1 - 1e-9]
        if z1 > z0:
            slabs.append({"z0": z0, "z1": z1, "rects": decompose(fp, holes), "whole_footprint": not holes})
        z0 = z1
    cols = []
    for spec in detail.get("columns") or []:
        shape, size = spec.get("shape", "round"), float(spec.get("size_m", 0.5))
        for x, y in column_points(spec):
            if spec.get("height_m") is not None:
                top = ground_z + float(spec["height_m"])
            else:                          # up to the ceiling it stands under (a column on the edge counts)
                over = [ceil(o) for o in opens if any(inside(x + dx, y + dy, o["pts"])
                                                      for dx in (-0.3, 0.3) for dy in (-0.3, 0.3))]
                top = max(over) if over else (breaks[0] if breaks else ground_z + 3.0)
            cols.append({"x": round(x, 2), "y": round(y, 2), "shape": shape, "size_m": size, "top_z": float(top),
                         "color": spec.get("color")})
    return {"name": name, "ground_z": ground_z, "slabs": slabs, "columns": cols,
            "canopies": detail.get("canopies") or [],
            "roofed": [{"pts": o["pts"], "clear_height_m": float(o["clear_height_m"]), "ceiling_z": ceil(o)} for o in opens],
            "courtyards": yard_polys}


def _box(name, x0, y0, x1, y1, z0, z1, rgb, collide=True) -> str:
    pose = f"<pose>{(x0 + x1) / 2:.2f} {(y0 + y1) / 2:.2f} {(z0 + z1) / 2:.3f} 0 0 0</pose>"
    geom = f"<geometry><box><size>{x1 - x0:.2f} {y1 - y0:.2f} {z1 - z0:.3f}</size></box></geometry>"
    c = f"{rgb[0]} {rgb[1]} {rgb[2]}"
    col = f'<collision name="{name}_c">{pose}{geom}</collision>' if collide else ""
    return (f'{col}<visual name="{name}">{pose}{geom}<material><ambient>{c} 1</ambient><diffuse>{c} 1</diffuse>'
            "</material></visual>")


def sdf(i: int, p: dict, shade, windows: str) -> str:
    """The <model> for a building with details."""
    parts = []
    ground_z = p["ground_z"]
    for s, slab in enumerate(p["slabs"]):
        for k, (x0, y0, x1, y1) in enumerate(slab["rects"]):
            parts.append(_box(f"s{s}_{k}", x0, y0, x1, y1, slab["z0"], slab["z1"], shade))
    for k, c in enumerate(p["columns"]):
        rgb = c["color"] or CONCRETE
        z0, z1 = 0.0, c["top_z"]
        if c["shape"] == "round":
            pose = f"<pose>{c['x']:.2f} {c['y']:.2f} {(z0 + z1) / 2:.3f} 0 0 0</pose>"
            geom = f"<geometry><cylinder><radius>{c['size_m'] / 2:.3f}</radius><length>{z1 - z0:.3f}</length></cylinder></geometry>"
            col = f"{rgb[0]} {rgb[1]} {rgb[2]}"
            parts.append(f'<collision name="col{k}_c">{pose}{geom}</collision><visual name="col{k}">{pose}{geom}'
                         f"<material><ambient>{col} 1</ambient><diffuse>{col} 1</diffuse></material></visual>")
        else:
            h = c["size_m"] / 2
            parts.append(_box(f"col{k}", c["x"] - h, c["y"] - h, c["x"] + h, c["y"] + h, z0, z1, rgb))
    for k, c in enumerate(p["canopies"]):
        q = ring(c["pts"])
        xs, ys = [v[0] for v in q], [v[1] for v in q]
        z = ground_z + float(c["underside_m"])
        parts.append(_box(f"canopy{k}", min(xs), min(ys), max(xs), max(ys), z, z + float(c.get("thickness_m", 0.3)),
                          c.get("color") or shade))
    for k, r in enumerate(p["roofed"]):       # a concrete floor under the roof (the aerial photo shows the roof there)
        q = ring(r["pts"])
        xs, ys = [v[0] for v in q], [v[1] for v in q]
        parts.append(_box(f"floor{k}", min(xs), min(ys), max(xs), max(ys), ground_z + 0.004, ground_z + 0.010,
                          CONCRETE, collide=False))
    name = p["name"].replace("&", "and")
    return (f'\n    <model name="bldg_{i}"><static>true</static><link name="link">{"".join(parts)}{windows}</link>'
            f"<!-- {name}: built from worlds_src/pnw_hammond_building_details.yaml --></model>")


def wall_missing(x: float, y: float, nx: float, ny: float, p: dict, z: float) -> bool:
    """Is there no wall at the point (x, y) of a footprint edge at height z? (nx, ny): the edge's normal.
    True where an open ground floor or a courtyard lies just inside the edge."""
    for s in (0.3, -0.3):                   # the point just inside the footprint, whichever side that is
        qx, qy = x + nx * s, y + ny * s
        if any(inside(qx, qy, r["pts"]) and z < r["ceiling_z"] for r in p["roofed"]):
            return True
        if any(inside(qx, qy, c) for c in p["courtyards"]):
            return True
    return False


# ---- structures that are not buildings: walls, raised ground, ramps, steps, one-off things -------------------
#   - kind: wall      line: [[x, y], ...]  height_m  thickness_m (0.3)
#   - kind: platform  pts: rectilinear polygon  top_m (above the ground under it): raised ground one can stand on
#   - kind: ramp      from: [x, y] (bottom)  to: [x, y] (top)  width_m  rise_m
#   - kind: steps     from: [x, y] (bottom)  to: [x, y] (top)  width_m  rise_m  risers
#   - kind: thing     at: [x, y]  yaw_deg  parts: [["box", x, y, z, sx, sy, sz] | ["cyl", x, y, z, r, h], ...]
# All stand on the ground as it is (the campus ground has two flat levels); a platform, ramp or flight of steps
# adds height on top of it. Sunken ground cannot be made this way.
STRUCTURE_KINDS = ("wall", "platform", "ramp", "steps", "thing")


def _obox(name, cx, cy, cz, sx, sy, sz, yaw, rgb, pitch=0.0, collide=True) -> str:
    pose = f"<pose>{cx:.3f} {cy:.3f} {cz:.3f} 0 {pitch:.4f} {yaw:.4f}</pose>"
    geom = f"<geometry><box><size>{sx:.3f} {sy:.3f} {sz:.3f}</size></box></geometry>"
    c = f"{rgb[0]} {rgb[1]} {rgb[2]}"
    col = f'<collision name="{name}_c">{pose}{geom}</collision>' if collide else ""
    return (f'{col}<visual name="{name}">{pose}{geom}<material><ambient>{c} 1</ambient><diffuse>{c} 1</diffuse>'
            "</material></visual>")


def platform_top(structures: list, x: float, y: float) -> float:
    """Height that platforms add at (x, y): the highest platform the point stands on, else 0."""
    return max([float(st["top_m"]) for st in structures if st.get("kind") == "platform" and inside(x, y, st["pts"])],
               default=0.0)


def structures_sdf(structures: list, ground_height) -> tuple:
    """(SDF of one static model, [known obstacles for the truth file], [wall lines]). ground_height(x, y) -> z."""
    import math
    parts, obstacles, walls = [], [], []
    for i, st in enumerate(structures):
        kind = st.get("kind")
        if kind not in STRUCTURE_KINDS:
            raise ValueError(f"structures[{i}]: unknown kind {kind!r}")
        rgb = st.get("color") or CONCRETE
        if kind == "wall":
            h, t = float(st["height_m"]), float(st.get("thickness_m", 0.3))
            for k, (a, b) in enumerate(zip(st["line"][:-1], st["line"][1:])):
                L = math.dist(a, b)
                z0 = min(ground_height(*a), ground_height(*b))
                top = max(ground_height(*a), ground_height(*b)) + h
                parts.append(_obox(f"wall{i}_{k}", (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (z0 + top) / 2, L + t, t, top - z0,
                                   math.atan2(b[1] - a[1], b[0] - a[0]), rgb))
            walls.append({"line": st["line"], "thickness_m": t, "height_m": h})
        elif kind == "platform":
            check_rectilinear(st["pts"], f"structures[{i}] platform")
            q = ring(st["pts"])
            z0 = min(ground_height(x, y) for x, y in q)
            top = max(ground_height(x, y) for x, y in q) + float(st["top_m"])
            for k, (x0, y0, x1, y1) in enumerate(decompose(st["pts"], [])):
                parts.append(_box(f"plat{i}_{k}", x0, y0, x1, y1, z0, top, rgb))
        elif kind in ("ramp", "steps"):
            a, b, w, rise = st["from"], st["to"], float(st["width_m"]), float(st["rise_m"])
            run = math.dist(a, b)
            yaw = math.atan2(b[1] - a[1], b[0] - a[0])
            ux, uy = (b[0] - a[0]) / run, (b[1] - a[1]) / run
            z0 = ground_height(*a)
            if kind == "ramp":
                th, t = math.atan2(rise, run), 0.25
                mx, my, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z0 + rise / 2       # middle of the top surface
                cx, cy, cz = mx + ux * math.sin(th) * t / 2, my + uy * math.sin(th) * t / 2, mz - math.cos(th) * t / 2
                parts.append(_obox(f"ramp{i}", cx, cy, cz, math.hypot(run, rise), w, t, yaw, rgb, pitch=-th))
            else:
                n = int(st["risers"])
                for k in range(n):                       # solid stair: tread k runs from its riser to the top end
                    d0 = run * k / n
                    parts.append(_obox(f"step{i}_{k}", a[0] + ux * (d0 + run) / 2, a[1] + uy * (d0 + run) / 2,
                                       z0 + rise * (k + 0.5) / n, run - d0, w, rise / n, yaw, rgb))
        else:
            x, y = st["at"]
            yaw = math.radians(st.get("yaw_deg", 0.0))
            z0 = ground_height(x, y)
            c, s_ = math.cos(yaw), math.sin(yaw)
            rmax = 0.0
            for k, p in enumerate(st["parts"]):
                px, py = x + p[1] * c - p[2] * s_, y + p[1] * s_ + p[2] * c
                if p[0] == "box":
                    parts.append(_obox(f"thing{i}_{k}", px, py, z0 + p[3], p[4], p[5], p[6], yaw, rgb))
                    rmax = max(rmax, math.hypot(p[1], p[2]) + math.hypot(p[4], p[5]) / 2)
                else:
                    pose = f"<pose>{px:.3f} {py:.3f} {z0 + p[3]:.3f} 0 0 0</pose>"
                    geom = f"<geometry><cylinder><radius>{p[4]:.3f}</radius><length>{p[5]:.3f}</length></cylinder></geometry>"
                    col = f"{rgb[0]} {rgb[1]} {rgb[2]}"
                    parts.append(f'<collision name="thing{i}_{k}_c">{pose}{geom}</collision><visual name="thing{i}_{k}">{pose}{geom}'
                                 f"<material><ambient>{col} 1</ambient><diffuse>{col} 1</diffuse></material></visual>")
                    rmax = max(rmax, math.hypot(p[1], p[2]) + p[4])
            obstacles.append({"kind": st.get("name", "thing"), "x": round(x, 2), "y": round(y, 2), "radius": round(rmax, 2)})
    if not parts:
        return "", obstacles, walls
    return (f'\n    <model name="structures"><static>true</static><link name="link">{"".join(parts)}</link>'
            "<!-- walls, raised ground, ramps, steps and one-off things from worlds_src/pnw_hammond_building_details.yaml --></model>",
            obstacles, walls)


def summary(buildings: list, details: dict, heights: dict) -> list:
    rows = []
    for b in buildings:
        d = details["buildings"].get(b.get("name"))
        if not d or not reshapes(d):
            continue
        p = plan(b, d, heights[b["name"]], 0.15)
        solid = sum((r[2] - r[0]) * (r[3] - r[1]) for r in p["slabs"][0]["rects"])
        rows.append({"building": b["name"], "footprint_m2": round(area(b["pts"])),
                     "solid_ground_floor_m2": round(solid),
                     "roofed_open_m2": round(sum(area(r["pts"]) for r in p["roofed"])),
                     "courtyard_m2": round(sum(area(c) for c in p["courtyards"])),
                     "columns": len(p["columns"]), "boxes": sum(len(s["rects"]) for s in p["slabs"])})
    return rows


if __name__ == "__main__":
    extra = yaml.safe_load(EXTRA.read_text())
    osm = load_osm(extra)
    info = extra.get("building_info", {})
    bl = [dict(b, **info.get(b.get("name"), {})) for b in osm["buildings"]] + extra["buildings"]
    hfile = ROOT / "worlds_src/indiana/building_heights_2018.json"
    measured = {r["name"]: r["lidar_roof_m"] for r in json.loads(hfile.read_text())["buildings"] if r["lidar_roof_m"]}
    dflt = extra["defaults"]
    hs = {b["name"]: measured.get(b["name"]) or (b.get("levels") or dflt["default_levels"]) * b.get("storey_height_m", dflt["storey_height_m"]) + b.get("extra_height_m", 0)
          for b in bl if b.get("name")}
    det = load()
    print(json.dumps({"buildings": summary(bl, det, hs), "placed_furniture": len(det["furniture"]) + sum(len(d.get("furniture") or []) for d in det["buildings"].values())}, indent=1))
