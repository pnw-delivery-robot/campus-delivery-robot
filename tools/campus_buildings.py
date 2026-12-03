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
CONCRETE = (0.72, 0.71, 0.68)


def load(path: Path = DETAILS) -> dict:
    """{"buildings": {name: {...}}, "furniture": [...]}; empty when the file does not exist."""
    if not Path(path).exists():
        return {"buildings": {}, "furniture": []}
    d = yaml.safe_load(Path(path).read_text()) or {}
    return {"buildings": d.get("buildings") or {}, "furniture": d.get("furniture") or []}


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


def summary(buildings: list, details: dict, heights: dict) -> list:
    rows = []
    for b in buildings:
        d = details["buildings"].get(b.get("name"))
        if not d:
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
    osm = json.loads((ROOT / "worlds_src/pnw_hammond_osm.json").read_text())
    extra = yaml.safe_load((ROOT / "worlds_src/pnw_hammond_extra.yaml").read_text())
    info = extra.get("building_info", {})
    bl = [dict(b, **info.get(b.get("name"), {})) for b in osm["buildings"]] + extra["buildings"]
    hfile = ROOT / "worlds_src/indiana/building_heights_2018.json"
    measured = {r["name"]: r["lidar_roof_m"] for r in json.loads(hfile.read_text())["buildings"] if r["lidar_roof_m"]}
    dflt = extra["defaults"]
    hs = {b["name"]: measured.get(b["name"]) or (b.get("levels") or dflt["default_levels"]) * b.get("storey_height_m", dflt["storey_height_m"]) + b.get("extra_height_m", 0)
          for b in bl if b.get("name")}
    det = load()
    print(json.dumps({"buildings": summary(bl, det, hs), "placed_furniture": len(det["furniture"]) + sum(len(d.get("furniture") or []) for d in det["buildings"].values())}, indent=1))
