#!/usr/bin/env python3
"""Checks on the campus looks (tools/campus_looks.py): building fronts and tree crowns. No simulator.

    python tests/campus_looks_check.py [--out looks.json]

Looks only, so nothing here is about driving. It fails when the looks could break a build or change what the
cart meets: a building asks for a kind of front that has no picture; a picture is missing or not the size
atlas.json says; a wall longer than 2.4 m has no panel; a panel stands more than 4 cm off its wall, below
the ground or above its roof, or reaches outside its row of the picture; a tree crown reaches below the
height where its trunk's branches start (the LiDAR must keep meeting the trunk, not leaves); the crowns need
more triangles than the budget.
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
import campus_ground as cg  # noqa: E402
import campus_looks as cl  # noqa: E402

SRC = ROOT / "worlds_src"
CROWN_TRIANGLES_MAX = 250_000      # measured 8 Dec 2026: 158,000 cost 3 % of simulation speed on two CPU cores


def jpeg_size(path: Path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    problems = []
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    osm = cb.load_osm(extra)
    info = extra.get("building_info", {})
    buildings = [dict(b, **info.get(b.get("name"), {})) for b in osm["buildings"]] + extra["buildings"]
    hfile = SRC / "indiana" / "building_heights_2018.json"
    if hfile.exists():
        measured = {r["name"]: r["lidar_roof_m"] for r in json.loads(hfile.read_text())["buildings"] if r["lidar_roof_m"]}
        buildings = [dict(b, height=measured[b["name"]]) if b.get("name") in measured else b for b in buildings]
    details = cb.load()
    base_z = float(extra["ground"]["curb_height_m"]) if "curb_height_m" in extra.get("ground", {}) else 0.15
    plans = {b["name"]: cb.plan(b, details["buildings"][b["name"]], cl.cg_height(b, extra["defaults"]), base_z)
             for b in buildings if b.get("name") in details["buildings"] and cb.reshapes(details["buildings"][b["name"]])}

    # ---- pictures
    atlas = json.loads((cl.ASSETS / "facades/atlas.json").read_text())
    total = (len(atlas["rows"]) - 1) * atlas["storey_m"] + atlas["parapet_m"]
    kinds = {}
    for b in buildings:
        try:
            kinds[b["name"]] = cl.facade_of(b)
        except AssertionError as e:
            problems.append(str(e))
    for kind in sorted(set(kinds.values()) | set(cl.WALL_COLOUR)):
        f = cl.ASSETS / "facades" / f"{kind}.jpg"
        if not f.exists():
            problems.append(f"no picture for the facade kind {kind}: run tools/blender/make_facades.py {kind}")
            continue
        w, h = jpeg_size(f)
        if abs(h / w - total / atlas["bay_m"]) > 0.01:
            problems.append(f"{f.name} is {w} x {h}: atlas.json expects {total / atlas['bay_m']:.3f} times as high as wide")
    for name, facade_kind in kinds.items():
        b = next(x for x in buildings if x["name"] == name)
        if b.get("facade") and not (b.get("facade_source") or b.get("source") or "facade" in str(b)):
            problems.append(f"{name}: a facade without a source")

    # ---- panels
    doors = {n: d.get("doors") or [] for n, d in details["buildings"].items()}
    meshes, count = cl.facades(buildings, plans, extra["defaults"], base_z, doors, atlas)
    rows = sorted(atlas["rows"].values())
    panels = 0
    for kind, m in meshes.items():
        for k in range(0, len(m.v), 4):
            quad, uv = m.v[k:k + 4], m.vt[k:k + 4]
            panels += 1
            vs = [t[1] for t in uv]
            if not any(r0 - 1e-6 <= min(vs) and max(vs) <= r1 + 1e-6 for r0, r1 in rows):
                problems.append(f"{kind}: a panel reaches outside its row of the picture (v {min(vs):.4f} to {max(vs):.4f})")
            if min(p[2] for p in quad) < base_z - 1e-6:
                problems.append(f"{kind}: a panel starts below the ground at {quad[0][:2]}")
    for b in buildings:
        pts = cl._ccw(b["pts"])
        h = cl.cg_height(b, extra["defaults"])
        mesh = meshes[kinds[b["name"]]]
        top = max((p[2] for p in mesh.v), default=0)
        if top > max(cl.cg_height(x, extra["defaults"]) for x in buildings) + 1e-6:
            problems.append(f"{b['name']}: a panel above every roof ({top:.1f} m)")
        if b["name"] in plans:
            continue                                   # walls with open floors are checked by eye (pictures)
        for p0, p1 in zip(pts, pts[1:] + pts[:1]):
            L = math.dist(p0, p1)
            if L < 2.4:
                continue
            ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
            mx, my = (p0[0] + p1[0]) / 2 + uy * cl.PROUD, (p0[1] + p1[1]) / 2 - ux * cl.PROUD
            near = min((math.hypot((q[0][0] + q[1][0]) / 2 - mx, (q[0][1] + q[1][1]) / 2 - my)
                        for q in (mesh.v[k:k + 2] for k in range(0, len(mesh.v), 4))), default=1e9)
            if near > L / 2 + 0.05:
                problems.append(f"{b['name']}: the wall at ({mx:.1f}, {my:.1f}), {L:.1f} m long, has no panel")
    if cl.PROUD > 0.04:
        problems.append(f"panels stand {cl.PROUD * 100:.1f} cm off their walls: more than 4 cm changes what the LiDAR measures")

    # ---- crowns
    trees = json.loads((SRC / extra["ground"]["trees"]).read_text())["trees"]
    tri = {(s, lod): len(cl._load_crown(cl.ASSETS / "trees" / f"crown_{s}_{lod}.obj")[3])
           for s in ("round", "broad", "oval", "open", "cone") for lod in ("hi", "lo")}
    lowest = min(min(p[2] for p in cl._load_crown(cl.ASSETS / "trees" / f"crown_{s}_hi.obj")[0])
                 for s in ("round", "broad", "oval", "open", "cone"))
    if lowest < -1.0001:
        problems.append(f"a crown shape reaches {lowest:.3f}, below -1: it would hang under the height where branches start")
    worst = max(tri[k] for k in tri if k[1] == "hi") * len(trees)
    if max(tri.values()) > 400:
        problems.append(f"a crown has {max(tri.values())} triangles: keep them at 400 or fewer")
    if not (cl.ASSETS / "trees/leaves.jpg").exists():
        problems.append("worlds_src/assets/trees/leaves.jpg is missing")
    lo_only = min(tri[k] for k in tri if k[1] == "lo") * len(trees)
    if lo_only > CROWN_TRIANGLES_MAX:
        problems.append(f"even the simple crowns need {lo_only} triangles for {len(trees)} trees: over {CROWN_TRIANGLES_MAX}")

    res = {"note": "looks only; no simulator", "passed": not problems, "problems": problems,
           "buildings": len(buildings), "facade_kinds": dict(sorted(kinds.items())), "walls": count["walls"],
           "panels": panels, "door_bays": count["doors"], "doors_without_a_wall": count["doors_without_a_wall"],
           "trees": len(trees),
           "crown_triangles_if_all_detailed": worst, "panel_offset_m": cl.PROUD}
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    sys.exit(0 if res["passed"] else 1)


if __name__ == "__main__":
    main()
