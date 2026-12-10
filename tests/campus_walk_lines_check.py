#!/usr/bin/env python3
"""Every walkway line lies in the middle of its walkway, and the committed route graph is the built one.
No simulator.

A walkway line beside its walkway puts the painted walk, its curb ramps and the cart's route beside the real
one: on 8 Dec the route's line was found running along the west edge of the main walk for 180 m. This reads
the 2023 aerial photo (15 cm, the route picture) across every straight walk the photo can measure
(tools/campus_walk_fit.py) and fails when a line is further from the middle of the concrete than allowed.
It also compares cart_navigation/graphs/pnw_hammond.geojson with the graph the build made: the committed
file is what the routing team reads, and it had gone two corrections stale without anyone noticing.

It cannot see a walk under a roof, in deep shadow, rebuilt since 2023 or outside the route picture: those are
listed as "not measured", not passed. Simulation inputs only: says nothing about how the cart drives.

    python tools/unity_look/build_all.py && python tests/campus_walk_lines_check.py [--share <its --work>]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import campus_walk_fit as wf  # noqa: E402

ROUTE_OFF, OTHER_OFF = 0.3, 0.5      # m: how far a line may lie from the middle of its concrete (measured to +/- 0.2 m)
LAWN_UNDER_LINES_M = 5.0             # metres of walkway line on the route picture whose own middle may be painted lawn
INSIDE_UNMARKED_M = 25.0      # metres of line inside solid buildings on links that are not marked indoor (13.5 m on 10 Dec: walks meeting at or ending in doorways, two wall clips)
MIN_MEASURED_ROUTE = 0.75            # share of the route's raised length that the photo must be able to measure


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--share", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    share = wf.find_share(a.share)
    ev, pts, walks, moves = wf.fit(share)
    rows, bad = [], []
    for w in walks:
        f = w["fit"]
        row = {"from": [round(v, 1) for v in pts[w["a"]]], "to": [round(v, 1) for v in pts[w["b"]]],
               "length_m": round(w["length"], 1), "on_route": w["on_route"]}
        if f:
            allowed = ROUTE_OFF if w["on_route"] else OTHER_OFF
            row.update(off_m=round(float(f["off_read"]), 2), width_m=round(f["width"], 2), readings=f["n"],
                       rms_m=round(f["rms"], 2), on_grid=bool(f["on_grid"]), allowed_m=allowed,
                       **{"pass": bool(f["off_read"] <= allowed)})
            if not row["pass"]:
                bad.append(row)
        else:
            row.update(not_measured=w["why"])
        rows.append(row)
    route_len = sum(w["length"] for w in walks if w["on_route"])
    route_fit = sum(w["length"] for w in walks if w["on_route"] and w["fit"])
    built = json.loads((share / "campus/pnw_hammond.geojson").read_text())
    committed = json.loads((ROOT / "cart_navigation/graphs/pnw_hammond.geojson").read_text())
    out = {
        "simulation_only": True,
        "walks_on_the_route_picture": len(rows), "measured": sum(1 for r in rows if "off_m" in r),
        "worst_on_route_m": max((r["off_m"] for r in rows if "off_m" in r and r["on_route"]), default=None),
        "worst_elsewhere_m": max((r["off_m"] for r in rows if "off_m" in r and not r["on_route"]), default=None),
        "lines_off_their_walk": bad,
        "route_walks_measured_share": round(route_fit / route_len, 2) if route_len else 0.0,
        "committed_graph_is_the_built_one": built == committed,
        "walks": sorted(rows, key=lambda r: -r.get("off_m", -1)),
        "meaning": "off_m: distance between a walkway line and the middle of the concrete the 2023 photo shows, "
                   "where the photo was read; not_measured: roof, shadow, a paved place or too little to read",
    }
    # where the model's paths are not paths: a line whose own middle is lawn, or inside a solid building
    import campus_surface
    lines = campus_surface.lines_over_lawn(share, campus_surface.Surface(share))
    sharp_lawn = sum(r["lawn_m"] for r in lines if r["sharp_photo"])
    out["lines_over_lawn"] = {
        "on_the_route_picture_m": sharp_lawn, "allowed_m": LAWN_UNDER_LINES_M, "pass": sharp_lawn <= LAWN_UNDER_LINES_M,
        "whole_campus_m": sum(r["lawn_m"] for r in lines),
        "longest": [{k: r[k] for k in ("from", "to", "lawn_m", "length_m")} for r in lines[:5] if r["lawn_m"] >= 3]}
    indoors = sorted((r for r in lines if r["inside_a_building_m"] >= 3), key=lambda r: -r["inside_a_building_m"])
    marked = campus_surface.indoor_links(share)
    unmarked_m = sum(r["inside_a_building_m"] for r in lines if not r["indoor_link"])
    route = json.loads((share / "campus/route_sulb_calumet.json").read_text())
    on_route = sorted(set(route.get("edge_ids", [])) & set(marked["closed_edges"]))
    out["lines_inside_buildings"] = {
        "whole_campus_m": sum(r["inside_a_building_m"] for r in lines), "stretches": len(indoors),
        "on_links_marked_indoor_m": sum(r["inside_a_building_m"] for r in lines if r["indoor_link"]),
        "on_other_links_m": unmarked_m, "allowed_on_other_links_m": INSIDE_UNMARKED_M,
        "indoor_links": {k: marked[k] for k in ("links", "length_m", "closed_edges")},
        "indoor_links_on_the_route": on_route,
        "pass": unmarked_m <= INSIDE_UNMARKED_M and not on_route,
        "meaning": "walkway lines that cross a building the simulator has as a solid block. Links well inside one "
                   "are marked `indoor` in the route graph and no route is planned over them (the cart never goes "
                   "indoors). What is left on other links is a walk clipping a wall or ending in a doorway",
        "longest": [{k: r[k] for k in ("from", "to", "inside_a_building_m", "length_m", "name", "indoor_link")} for r in indoors[:12]]}
    out["all_pass"] = (not bad and out["committed_graph_is_the_built_one"]
                       and out["route_walks_measured_share"] >= MIN_MEASURED_ROUTE and out["lines_over_lawn"]["pass"]
                       and out["lines_inside_buildings"]["pass"])
    text = json.dumps(out, indent=1)
    print(text)
    if a.out:
        Path(a.out).write_text(text)
    if not out["committed_graph_is_the_built_one"]:
        print("\nthe committed route graph is stale: run `python tools/gen_campus.py` and commit "
              "cart_navigation/graphs/pnw_hammond.geojson and docs/img/pnw_hammond_map.png", file=sys.stderr)
    for r in bad:
        print(f"\nline {r['from']} -> {r['to']} lies {r['off_m']} m from the middle of its walk: "
              "`python tools/campus_walk_fit.py --yaml --look <dir>`", file=sys.stderr)
    return 0 if out["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
