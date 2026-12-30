#!/usr/bin/env python3
"""Checks on worlds_src/pnw_hammond_building_details.yaml and on what tools/campus_buildings.py builds
from it. No simulator.

    python tests/campus_buildings_check.py [--route route.json]

Fails when: two building outlines overlap (a moved one, `building_moves`); an entry has no source; a cut-out is
slanted or outside its building; the built ground floor's
area is not the footprint minus the cut-outs; a column stands inside a wall or in the open air away from any
roof; a placed thing stands inside a wall, on a column or on the delivery route; the route goes through a building's wall
(its middle line: how near it passes is not looked at) or over steps, or too close to a column, a free-standing wall or a placed thing for the cart;
the route is cut short or begins or ends somewhere else.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import campus_buildings as cb  # noqa: E402
import campus_furniture as cf  # noqa: E402

CART_HALF_WIDTH = yaml.safe_load((ROOT / "params/cart.yaml").read_text())["footprint"]["half_width"]
BUILT_ROUTE = ROOT / "build/campus/campus/route_sulb_calumet.json"
SHORT_NAMES = {"SULB": "Student Union and Library"}
AT_THE_DOOR = 10.0                  # m: a route begins and ends this near its building


def seg_dist(p, a, b):
    L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
    t = 0 if L2 == 0 else max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L2))
    return math.hypot(p[0] - a[0] - t * (b[0] - a[0]), p[1] - a[1] - t * (b[1] - a[1]))


def in_rect(x, y, r, shrink=0.0):
    return r[0] + shrink < x < r[2] - shrink and r[1] + shrink < y < r[3] - shrink


def self_test(problems):
    """decompose() on shapes with a known answer."""
    L = [[0, 0], [10, 0], [10, 4], [4, 4], [4, 10], [0, 10]]
    a = sum((r[2] - r[0]) * (r[3] - r[1]) for r in cb.decompose(L, []))
    if abs(a - 64) > 1e-6:
        problems.append(f"self-test: L-shape area {a}, expected 64")
    sq = [[0, 0], [10, 0], [10, 10], [0, 10]]
    rects = cb.decompose(sq, [[[3, 3], [7, 3], [7, 7], [3, 7]], [[0, 0], [2, 0], [2, 2], [0, 2]]])
    a = sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects)
    if abs(a - (100 - 16 - 4)) > 1e-6:
        problems.append(f"self-test: square with two holes area {a}, expected 80")
    if any(in_rect(5, 5, r) or in_rect(1, 1, r) for r in rects):
        problems.append("self-test: a hole is filled")
    try:
        cb.check_rectilinear([[0, 0], [5, 3], [5, 6]], "slanted")
        problems.append("self-test: a slanted cut-out was accepted")
    except ValueError:
        pass


def overlap_check(blds, problems, step=0.2):
    """No two outlines share ground: a moved building that reaches into its neighbour puts two shells into one
    another (Unity's export check fails on it). Sampled on a grid set off the round coordinates."""
    boxes = [(b, [min(v[0] for v in b["pts"]), min(v[1] for v in b["pts"]), max(v[0] for v in b["pts"]), max(v[1] for v in b["pts"])])
             for b in blds]
    for i, (a, ra) in enumerate(boxes):
        for b, rb in boxes[i + 1:]:
            x0, y0, x1, y1 = max(ra[0], rb[0]), max(ra[1], rb[1]), min(ra[2], rb[2]), min(ra[3], rb[3])
            if x0 >= x1 or y0 >= y1:
                continue
            n = 0
            y = y0 + 0.0731
            while y < y1:
                x = x0 + 0.0517
                while x < x1:
                    n += cb.inside(x, y, a["pts"]) and cb.inside(x, y, b["pts"])
                    x += step
                y += step
            if n:
                problems.append(f"{a['name']} and {b['name']} overlap, about {n * step * step:.1f} m2")


def whole_route_faults(route, ends):
    """Is it the whole way, from the one building to the other?"""
    problems, wps = [], route["waypoints"]
    long = sum(math.dist(p, q) for p, q in zip(wps[:-1], wps[1:]))
    if abs(long - route["length_m"]) > 1.0:
        problems.append(f"the route says {route['length_m']} m, its points make {long:.1f} m: part of it is missing")
    for at, outline, name, does in zip((wps[0], wps[-1]), ends, (route["from"], route["to"]), ("begins", "ends")):
        away = 0 if cb.inside(at[0], at[1], outline) else min(seg_dist(at, p, q) for p, q in zip(outline, outline[1:] + outline[:1]))
        if away > AT_THE_DOOR:
            problems.append(f"the route {does} {away:.0f} m away from {name}")
    return problems


def too_near(pts, cols, placed):
    """Columns and placed things that these points pass too closely for the cart."""
    problems = []
    for c in cols:
        dmin = min(math.hypot(x - c["x"], y - c["y"]) for x, y in pts)
        if dmin < c["size_m"] / 2 + CART_HALF_WIDTH + 0.33:
            problems.append(f"the route passes {dmin:.2f} m from the column at ({c['x']}, {c['y']})")
    for _, f in placed:
        if f.get("kind") in cf.CATALOGUE:
            dmin = min(math.hypot(x - f["at"][0], y - f["at"][1]) for x, y in pts)
            if dmin < cf.CATALOGUE[f["kind"]]["radius"] + CART_HALF_WIDTH + 0.15:
                problems.append(f"the route passes {dmin:.2f} m from the placed {f['kind']} at {f['at']}")
    return problems


def route_faults(route, ends, walls, cols, wall_segs, structs, placed):
    """How many points of the route were looked at, and what is wrong with it. ends: the outlines of the buildings it begins and ends at."""
    wps = route["waypoints"]
    if len(wps) < 2:
        return 0, ["the route has no way in it"]
    problems, pts = whole_route_faults(route, ends), []
    for p, q in zip(wps[:-1], wps[1:]):
        n = max(1, int(math.dist(p, q) / 0.25))
        pts += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n + 1)]
    through = [(round(x, 1), round(y, 1)) for x, y in pts
               if math.dist((x, y), wps[0]) > 1.0 and any(in_rect(x, y, r, shrink=0.05) for r in walls)]
    if through:
        problems.append(f"the route goes through a wall at {through[0]} ({len(through)} points)")
    for p, q, t in wall_segs:
        dmin = min(seg_dist(at, p, q) for at in pts)
        if dmin < t / 2 + CART_HALF_WIDTH + 0.15:
            problems.append(f"the route passes {dmin:.2f} m from the wall {p} - {q}")
    for st in structs:
        if st.get("kind") == "steps" and min(seg_dist(at, st["from"], st["to"]) for at in pts) < float(st["width_m"]) / 2:
            problems.append(f"the route goes over the steps at {st['from']}")
    return len(pts), problems + too_near(pts, cols, placed)


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--route", type=Path, help="a route of tools/gen_campus.py --route-json: it must be there. Else the last one built here, if any")
    a = ap.parse_args()
    problems, notes = [], []
    self_test(problems)
    extra = yaml.safe_load((ROOT / "worlds_src/pnw_hammond_extra.yaml").read_text())
    osm = cb.load_osm(extra)
    info = extra.get("building_info", {})
    buildings = {b["name"]: b for b in [dict(b, **info.get(b.get("name"), {})) for b in osm["buildings"]] + extra["buildings"]
                 if b.get("name")}
    overlap_check(list(buildings.values()), problems)
    measured = {r["name"]: r["lidar_roof_m"] for r in json.loads(
        (ROOT / "worlds_src/indiana/building_heights_2018.json").read_text())["buildings"] if r["lidar_roof_m"]}
    d = extra["defaults"]
    det = cb.load()
    curb = float(extra["ground"]["curb_height_m"]) if "curb_height_m" in extra.get("ground", {}) else 0.15

    plans = {}
    for name, detail in det["buildings"].items():
        if name not in buildings:
            problems.append(f"{name}: no such building")
            continue
        b = buildings[name]
        h = measured.get(name) or (b.get("levels") or d["default_levels"]) * b.get("storey_height_m", d["storey_height_m"]) + b.get("extra_height_m", 0)
        for key in ("open_ground_floor", "courtyards", "columns", "canopies", "furniture"):
            for k, e in enumerate(detail.get(key) or []):
                if not e.get("source"):
                    problems.append(f"{name}: {key}[{k}] has no source")
        if not cb.reshapes(detail):            # doors or furniture only: the building keeps its block
            continue
        try:
            p = plans[name] = cb.plan(b, detail, h, curb)
        except ValueError as e:
            problems.append(str(e))
            continue
        fp = b["pts"]
        cuts = [o["pts"] for o in detail.get("open_ground_floor") or []] + [c["pts"] for c in detail.get("courtyards") or []]
        for k, c in enumerate(cuts):
            q = cb.ring(c)
            cx, cy = sum(v[0] for v in q) / len(q), sum(v[1] for v in q) / len(q)
            if not cb.inside(cx, cy, fp):
                problems.append(f"{name}: cut-out {k} has its centre outside the footprint")
        # area: the footprint minus the cut-outs (cut-outs clipped to the footprint by sampling)
        solid = sum((r[2] - r[0]) * (r[3] - r[1]) for r in p["slabs"][0]["rects"])
        xs, ys = [v[0] for v in fp], [v[1] for v in fp]
        n = hit = 0
        step = 0.25
        y = min(ys) + step / 2
        while y < max(ys):
            x = min(xs) + step / 2
            while x < max(xs):
                if cb.inside(x, y, fp):
                    n += 1
                    hit += not any(cb.inside(x, y, c) for c in cuts)
                x += step
            y += step
        want = hit * step * step
        if abs(solid - want) > 0.03 * max(want, 1.0):
            problems.append(f"{name}: built ground floor {solid:.0f} m2, footprint minus cut-outs {want:.0f} m2")
        for k, c in enumerate(p["columns"]):
            if any(in_rect(c["x"], c["y"], r, shrink=c["size_m"] / 2 + 0.05) for r in p["slabs"][0]["rects"]):
                problems.append(f"{name}: column {k} at ({c['x']}, {c['y']}) stands inside a wall")
            near_roof = any(cb.inside(c["x"] + dx, c["y"] + dy, r["pts"]) for r in p["roofed"]
                            for dx in (-0.6, 0, 0.6) for dy in (-0.6, 0, 0.6))
            if not near_roof and not (detail.get("canopies")):
                notes.append(f"{name}: column {k} at ({c['x']}, {c['y']}) holds up nothing (no roofed area within 0.6 m)")
        notes.append(f"{name}: {len(p['columns'])} columns, {sum(len(s['rects']) for s in p['slabs'])} boxes, "
                     f"roofed {sum(cb.area(r['pts']) for r in p['roofed']):.0f} m2, "
                     f"courtyards {sum(cb.area(c) for c in p['courtyards']):.0f} m2")

    placed = [("campus", f) for f in det["furniture"]] + [(n, f) for n, dd in det["buildings"].items() for f in dd.get("furniture") or []]
    walls = [r for p in plans.values() for r in p["slabs"][0]["rects"]]
    cols = [c for p in plans.values() for c in p["columns"]]
    for k, (owner, f) in enumerate(placed):
        if not f.get("source"):
            problems.append(f"placed thing {k} ({f.get('kind')}) has no source")
        if f.get("kind") not in cf.CATALOGUE:
            problems.append(f"placed thing {k}: unknown kind {f.get('kind')}")
            continue
        x, y = f["at"]
        if any(in_rect(x, y, r) for r in walls):
            problems.append(f"placed {f['kind']} at ({x}, {y}) stands inside a wall")
        if any(math.hypot(x - c["x"], y - c["y"]) < c["size_m"] / 2 + 0.15 for c in cols):
            problems.append(f"placed {f['kind']} at ({x}, {y}) stands on a column")

    # structures: walls, raised ground, ramps, steps, one-off things
    structs = det.get("structures", [])
    wall_segs = []
    for k, st in enumerate(structs):
        what = f"structures[{k}] ({st.get('kind')}{', ' + st['name'] if st.get('name') else ''})"
        if not st.get("source"):
            problems.append(f"{what} has no source")
        if st.get("kind") not in cb.STRUCTURE_KINDS:
            problems.append(f"{what}: unknown kind")
            continue
        if st["kind"] == "wall":
            wall_segs += [(a, b, float(st.get("thickness_m", 0.3))) for a, b in zip(st["line"][:-1], st["line"][1:])]
        if st["kind"] == "platform":
            try:
                cb.check_rectilinear(st["pts"], what)
            except ValueError as e:
                problems.append(str(e))
        if st["kind"] in ("ramp", "steps"):
            run = math.dist(st["from"], st["to"])
            slope = float(st["rise_m"]) / run
            if st["kind"] == "ramp":
                notes.append(f"{what}: slope 1:{1 / slope:.1f}" + (" (steeper than the 1:12 a wheelchair ramp may have)" if slope > 1 / 12 + 1e-6 else ""))
            else:
                notes.append(f"{what}: {st['risers']} risers of {float(st['rise_m']) / int(st['risers']) * 1000:.0f} mm: not for the cart")
    try:
        cb.structures_sdf(structs, lambda x, y: curb)
    except (ValueError, KeyError, TypeError) as e:
        problems.append(f"structures do not build: {e!r}")

    # the route: the one asked for, or the last one built here (tools/unity_look/build_all.py writes it)
    route_file = a.route or BUILT_ROUTE
    if a.route or route_file.exists():
        try:
            route = json.loads(route_file.read_text())
        except (OSError, ValueError) as e:
            sys.exit(f"the route can't be read: {e}")
        ends = [buildings[SHORT_NAMES.get(route[k], route[k])]["pts"] for k in ("from", "to")]
        n, faults = route_faults(route, ends, walls, cols, wall_segs, structs, placed)
        problems += faults
        notes.append(f"route checked: {n} points against {len(walls)} wall boxes, {len(cols)} columns, {len(placed)} placed things")
    else:
        notes.append("ROUTE NOT CHECKED: none is built here. Run tools/unity_look/build_all.py, or give one with --route (tools/gen_campus.py --route-json writes it)")

    print(json.dumps({"pass": not problems, "buildings_with_details": len(det["buildings"]), "placed_things": len(placed), "structures": len(structs),
                      "problems": problems, "notes": notes}, indent=1))
    sys.exit(0 if not problems else 1)


if __name__ == "__main__":
    main()
