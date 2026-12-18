#!/usr/bin/env python3
"""Write a SYNTHETIC interiors layer for testing Unity's loader: one made-up box room, no plan data.

    python tests/unity_interiors_fixture.py --truth build/campus/unity --out /tmp/scratch/Campus

The real interiors layer is built from Purdue's facilities floor plans in the team's private repository and is
never in this one (D-026, D-027). This writes campus_interiors.glb and campus_interiors_manifest.json with the
same schema (docs/unity/layers.md, "interiors (optional, private)") holding one invented room: a floor slab, one
interior wall with a door opening, one door leaf, one table, a ceiling and one ceiling light, placed in the middle
of a real hollow building's outline from campus_manifest.json (the public truth layer; nothing else is read). Its
see_through_materials names the buildings layer's "glass_dark", so the windows turn see-through.

Put the two files in a SCRATCH copy of the Unity package's Campus/ folder only. The output may not be inside this
repository (.gitignore and tests/unity_export_check.py refuse campus_interiors* files anyway). Simulation only.
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/unity_look"))
import buildings as bld          # noqa: E402
import unity_export as ue        # noqa: E402

GEN = "tests/unity_interiors_fixture.py (synthetic test room, no plan data)"
PREFIX = "interiors_fixture_"
ROOM_E, ROOM_N = 5.0, 4.0                     # the room's size, metres (invented)
CEILING = 2.8


def inside(x, y, ring) -> bool:
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def edge_distance(x, y, ring) -> float:
    best = math.inf
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        dx, dy = x2 - x1, y2 - y1
        t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy or 1.0)))
        best = min(best, math.hypot(x - x1 - t * dx, y - y1 - t * dy))
    return best


def pick_building(truth: dict):
    """The hollow building whose ground floor has the point furthest from every wall (and that point)."""
    best = None
    for b in truth["buildings"]:
        if not b.get("interior_empty") or b.get("height_m", 0) < CEILING + 1.0 or not b.get("footprint"):
            continue
        ring = [(p["e"], p["n"]) for p in b["footprint"]]
        holes = [[(p["e"], p["n"]) for p in c["outline"]] for c in (b.get("courtyards") or []) + (b.get("open_ground_floor") or [])
                 if c and len(c.get("outline") or []) >= 3]
        es, ns = [p[0] for p in ring], [p[1] for p in ring]
        for e in np.arange(min(es) + 0.25, max(es), 0.5):
            for n in np.arange(min(ns) + 0.25, max(ns), 0.5):
                if not inside(e, n, ring) or any(inside(e, n, h) for h in holes):
                    continue
                d = min([edge_distance(e, n, ring)] + [edge_distance(e, n, h) for h in holes])
                if best is None or d > best[0]:
                    best = (d, b, float(e), float(n))
    if best is None or best[0] < math.hypot(ROOM_E, ROOM_N) / 2 + 0.5:
        raise SystemExit("no hollow building has room for the test room")
    return best[1], best[2], best[3]


def box(centre, size) -> ue.Soup:
    s = ue.box_soup(size)
    return ue.Soup(s.P + np.asarray(centre, float), s.N, s.UV)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--truth", type=Path, required=True, help="folder with campus_manifest.json (the public truth layer)")
    ap.add_argument("--out", type=Path, required=True, help="a scratch copy of the package's Campus/ folder (never this repo)")
    a = ap.parse_args()
    out = a.out.resolve()
    if out == ROOT or ROOT in out.parents:
        raise SystemExit(f"--out {out} is inside this repository: write the test room to a scratch copy only (D-026, D-027)")

    truth = json.loads((a.truth / "campus_manifest.json").read_text())
    b, ce, cn = pick_building(truth)
    u0 = float(b.get("floor_u", 0.0))
    bid = b["id"]

    glb = bld.Glb(GEN, "Synthetic test geometry, invented; not from any floor plan; simulation only")
    paint = glb.pbr_material("interior_fixture_paint", {"rgba": [0.86, 0.85, 0.80, 1.0], "metal": 0.0, "rough": 0.85, "tex": None})
    wood = glb.pbr_material("interior_fixture_wood", {"rgba": [0.55, 0.38, 0.22, 1.0], "metal": 0.0, "rough": 0.6, "tex": None})
    lamp = glb.pbr_material("interior_fixture_lamp", {"rgba": [0.95, 0.95, 0.92, 1.0], "metal": 0.0, "rough": 0.4, "tex": None})

    hinge = (ce + 0.5, cn + 1.0, u0 + 0.05)
    wall_n, wall_t, wall_h = cn + 1.0, 0.12, CEILING - 0.05
    # name, category, collider, surface, static, soups (campus frame), material, pivot
    spec = [
        ("slab", "floor_slab", "mesh", "walk", True, [box((ce, cn, u0 + 0.025), (ROOM_E, ROOM_N, 0.05))], paint, None),
        ("wall", "interior_wall", "mesh", "building", True,
         [box((ce - 1.0, wall_n, u0 + 0.05 + wall_h / 2), (3.0, wall_t, wall_h)),
          box((ce + 1.95, wall_n, u0 + 0.05 + wall_h / 2), (1.1, wall_t, wall_h))], paint, None),
        ("door_leaf_l", "interior_door", "convex", "door", False, [box((hinge[0] + 0.45, hinge[1], hinge[2] + 1.05), (0.9, 0.04, 2.1))], wood, hinge),
        ("table", "furniture", "box", "furniture", True, [box((ce, cn - 0.2, u0 + 0.05 + 0.375), (1.6, 0.8, 0.75))], wood, None),
        ("ceiling", "ceiling", "none", "none", True, [box((ce, cn, u0 + CEILING + 0.01), (ROOM_E, ROOM_N, 0.02))], paint, None),
        ("light", "light_fixture", "none", "none", True, [box((ce, cn, u0 + CEILING - 0.015), (0.6, 0.6, 0.03))], lamp, None),
    ]
    children = [glb.node_full("anchor_origin", translation=(0.0, 0.0, 0.0), extras={"e": 0.0, "n": 0.0, "u": 0.0})]
    nodes = []
    for name, category, collider, surface, static, soups, mat, pivot in spec:
        full = PREFIX + name
        soup = ue.Soup.join(soups)
        pv = np.asarray(pivot or (0.0, 0.0, 0.0), float)
        mi, nt, _ = glb.mesh(full, [(ue.Soup(soup.P - pv, soup.N, soup.UV), mat)])
        children.append(glb.node_full(full, mesh=mi, translation=bld.to_gl(pv) if pivot else None, extras={"category": category}))
        nodes.append({"name": full, "category": category, "render": True, "collider": collider, "surface": surface, "static": static,
                      "building_id": bid, "storey": 0, "triangles": nt, "bottom_u": round(float(soup.P[..., 2].min()), 3),
                      "top_u": round(float(soup.P[..., 2].max()), 3)})
    root = glb.node_full("CampusInteriors", children=children)
    out.mkdir(parents=True, exist_ok=True)
    size = glb.write(out / "campus_interiors.glb", root)
    man = {"schema": 1, "layer": "interiors", "units": "metres", "generator": GEN,
           "generated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "source_commit": "synthetic",
           "simulation_only": True, "synthetic": True, "hides_render_groups": [], "replaces_collider_groups": [], "replaces_nodes": [],
           "see_through_materials": ["glass_dark"], "nodes": nodes,
           "doors": [{"id": PREFIX + "door", "building_id": bid, "leaf_nodes": [PREFIX + "door_leaf_l"],
                      "hinge_l": {"e": round(hinge[0], 4), "n": round(hinge[1], 4), "u": round(hinge[2], 4)},
                      "open_deg": 90, "swing": "in", "width_m": 0.9, "height_m": 2.1, "normal_e": 0.0, "normal_n": 1.0,
                      "approximate": True, "source": "synthetic test room"}],
           "animations": [], "motions": [],
           "materials": [{"name": n, "source": "flat colour, invented"} for n in ("interior_fixture_paint", "interior_fixture_wood", "interior_fixture_lamp")]}
    (out / "campus_interiors_manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(json.dumps({"glb": str(out / "campus_interiors.glb"), "bytes": size, "building_id": bid, "room_centre_en": [round(ce, 2), round(cn, 2)],
                      "floor_u": u0, "nodes": len(nodes)}, indent=1))


if __name__ == "__main__":
    main()
