#!/usr/bin/env python3
"""How close is the generated campus to the real one? Checks the buildings against the public lidar.

    python tools/campus_accuracy.py            # prints a table, writes worlds_src/indiana/building_heights_2018.json
    python tools/campus_accuracy.py --compare  # also: the same measurement inside OSM's own (unmoved) outlines

For every building outline, as the generator builds it (OSM's outlines moved onto the lidar roofs by
`building_moves`, D-021, plus building_info and the traced buildings): the roof height the 2018 lidar measured
inside it (median, quartiles and 90th percentile of the non-ground single returns more than 2.5 m above the bare
earth, 2 m in from the walls), how much of the outline has a roof under it, and how much roof there is just
outside it (an outline that is too small or shifted). tools/gen_campus.py uses the measured height
(`lidar_roof_m`) when a building has at least MIN_RETURNS roof returns over at least MIN_COVER of its outline;
buildings newer than the survey, or mostly outside the tiles we have, keep their estimate.
Needs what tools/campus_lidar.py needs.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from matplotlib.path import Path as MplPath

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_lidar as cl  # noqa: E402

SRC = cl.SRC
MIN_RETURNS = 50          # fewer roof returns than this: no height
MIN_COVER = 0.5           # a roof seen over less of the outline than this (2 m cells) is a sliver at a tile edge
GROUND, NOISE = 2, 7      # ASPRS classes in these tiles: 1 unclassified, 2 ground, 7 low noise


def measure(buildings, xy, h, lo, hi):
    rows = []
    for b in buildings:
        pts = np.array(b["pts"])
        path = MplPath(pts)
        inside = path.contains_points(xy, radius=-2.0) & path.contains_points(xy, radius=2.0)   # 2 m in from the wall
        near = path.contains_points(xy, radius=5.0) | path.contains_points(xy, radius=-5.0)
        ring = near & ~(path.contains_points(xy, radius=1.5) | path.contains_points(xy, radius=-1.5))
        # share of the outline with a roof under it, on a 2 m grid
        x0, y0, x1, y1 = pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()
        gx, gy = np.meshgrid(np.arange(x0 + 1, x1, 2.0), np.arange(y0 + 1, y1, 2.0))
        cells = path.contains_points(np.c_[gx.ravel(), gy.ravel()])
        hit = np.zeros(gx.shape, bool)
        if inside.any():
            ci = ((xy[inside, 0] - x0) // 2).astype(int).clip(0, gx.shape[1] - 1)
            ri = ((xy[inside, 1] - y0) // 2).astype(int).clip(0, gx.shape[0] - 1)
            hit[ri, ci] = True
        covered = float((hit.ravel() & cells).sum() / max(cells.sum(), 1))
        n = int(inside.sum())
        q25, q50, q75, q90 = (np.percentile(h[inside], [25, 50, 75, 90]) if n else [None] * 4)
        c = pts.mean(0)
        surveyed = bool(lo[0] + 20 < c[0] < hi[0] - 20 and lo[1] + 20 < c[1] < hi[1] - 20)   # inside the tiles we have
        ok = n >= MIN_RETURNS and covered >= MIN_COVER
        if ok:
            status = "measured"
        elif n >= MIN_RETURNS:
            status = f"at the edge of the lidar tiles: {covered * 100:.0f} % of the roof seen, not used"
        else:
            status = "built after the 2018 survey" if surveyed else "outside the lidar tiles we have"
        r1 = lambda v: round(float(v), 1) if v is not None else None   # noqa: E731
        rows.append({"name": b.get("name") or "(unnamed)", "roof_returns": n,
                     "lidar_roof_m": r1(q50) if ok else None,
                     "lidar_top_m": r1(q90) if ok else None,
                     "roof_q25_m": r1(q25) if n >= MIN_RETURNS else None,
                     "roof_median_m": r1(q50) if n >= MIN_RETURNS else None,
                     "roof_q75_m": r1(q75) if n >= MIN_RETURNS else None,
                     "model_before_m": None, "footprint_with_roof": round(covered, 2),
                     "roof_returns_just_outside": int(ring.sum()), "status": status,
                     "traced": bool(b.get("approximate")) or bool(b.get("_traced"))})
    return rows


def main():
    import campus_buildings as cb
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", action="store_true", help="also measure inside OSM's own outlines (before building_moves)")
    a = ap.parse_args()
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    info, d = extra.get("building_info", {}), extra["defaults"]

    def outlines(ex):
        osm = cb.load_osm(ex)                # the outlines the generator builds
        return [dict(b, **info.get(b.get("name"), {})) for b in osm["buildings"]] + [dict(b, _traced=True) for b in extra["buildings"]]

    blds = outlines(extra)
    P = cl.load_points()
    roof = ((P["hag"] > 2.5) & (P["hag"] < 60) & (P["nr"] == 1)           # single returns: roofs, not branches
            & (P["cls"] != GROUND) & (P["cls"] != NOISE))                    # non-ground, not noise
    xy, h = np.c_[P["x"][roof], P["y"][roof]], P["hag"][roof]
    lo, hi = (P["x"].min(), P["y"].min()), (P["x"].max(), P["y"].max())
    rows = measure(blds, xy, h, lo, hi)
    for r, b in zip(rows, blds):
        levels = b.get("levels") or d["default_levels"]
        model = b.get("height") or levels * b.get("storey_height_m", d["storey_height_m"]) + b.get("extra_height_m", 0)
        r["model_before_m"] = round(float(model), 1)
    out = {"source": "USGS 3DEP lidar IN_Statewide_Opt2_B1_2017 (Lake County 2018), height above the Indiana GIO bare-earth "
                     "model; outlines as the generator builds them (OSM moved onto the lidar roofs by building_moves, D-021; "
                     "building_info; traced buildings); tools/campus_accuracy.py",
           "measured": "2026-12-10, inside the moved outlines",
           "note": f"roof = non-ground (class not 2 or 7) single returns more than 2.5 m above the bare earth, 2 m inside the "
                   f"outline; lidar_roof_m = their median, lidar_top_m = their 90th percentile, roof_q25_m / roof_q75_m = "
                   f"quartiles; footprint_with_roof = share of the outline's 2 m cells with a return. lidar_roof_m is None "
                   f"(the generator keeps its estimate) with fewer than {MIN_RETURNS} returns or a roof seen over less than "
                   f"{MIN_COVER * 100:.0f} % of the outline: newer than the survey, outside the tiles, or a sliver at a tile "
                   f"edge (then roof_median_m still says what the sliver read).",
           "buildings": rows}
    (SRC / "indiana" / "building_heights_2018.json").write_text(json.dumps(out, indent=1) + "\n")
    print("| Building | height before (guess) | lidar roof (median) | quartiles | lidar top (p90) | outline with a roof under it |")
    print("| --- | --- | --- | --- | --- | --- |")
    for r in rows:
        q = f"{r['roof_q25_m']} to {r['roof_q75_m']} m" if r["roof_q25_m"] is not None else ""
        print(f"| {r['name'][:44]} | {r['model_before_m']} m | {(str(r['lidar_roof_m']) + ' m') if r['lidar_roof_m'] else r['status']} | "
              f"{q} | {(str(r['lidar_top_m']) + ' m') if r['lidar_top_m'] else ''} | {r['footprint_with_roof'] * 100:.0f} % |")
    ok = [r for r in rows if r["lidar_roof_m"]]
    err = np.array([r["model_before_m"] - r["lidar_roof_m"] for r in ok])
    print(f"\n{len(ok)} of {len(rows)} buildings measured. Guessed height minus lidar: median {np.median(err):+.1f} m, "
          f"mean absolute {np.abs(err).mean():.1f} m, worst {err[np.abs(err).argmax()]:+.1f} m.")
    if a.compare:
        old = measure(outlines(dict(extra, building_moves=[])), xy, h, lo, hi)
        print("\nInside OSM's own outlines (before building_moves) -> inside the moved ones (median; share of the outline seen):")
        for o, r in zip(old, rows):
            print(f"  {r['name'][:44]:44} {o['roof_returns']:5d} -> {r['roof_returns']:5d} returns, "
                  f"{o['roof_median_m']} -> {r['roof_median_m']} m, cover {o['footprint_with_roof']:.2f} -> {r['footprint_with_roof']:.2f}")


if __name__ == "__main__":
    main()
