#!/usr/bin/env python3
"""How close is the Gazebo campus to the real one? Checks the world's buildings against the public lidar.

    python tools/campus_accuracy.py            # prints a table, writes worlds_src/indiana/building_heights_2018.json

For every building footprint: the roof height the 2018 lidar measured inside it (median and 90th percentile of
the returns more than 2.5 m above the ground), how much of the footprint has a roof under it, and how much roof
there is just outside it (a footprint that is too small or shifted). tools/gen_campus.py uses the measured
height when a building has at least 50 roof returns; buildings newer than the survey keep their estimate.
Needs what tools/campus_lidar.py needs.
"""
import json
import sys
from pathlib import Path

import numpy as np
import yaml
from matplotlib.path import Path as MplPath
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_lidar as cl  # noqa: E402

SRC = cl.SRC


def main():
    import campus_buildings as cb
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    osm = cb.load_osm(extra)                 # the outlines the generator builds
    info, d = extra.get("building_info", {}), extra["defaults"]
    P = cl.load_points()
    roof = (P["hag"] > 2.5) & (P["hag"] < 60) & (P["nr"] == 1)          # single returns: roofs, not branches
    xy, h = np.c_[P["x"][roof], P["y"][roof]], P["hag"][roof]
    lo, hi = (P["x"].min(), P["y"].min()), (P["x"].max(), P["y"].max())
    rows = []
    for b in [dict(b, **info.get(b.get("name"), {})) for b in osm["buildings"]] + extra["buildings"]:
        pts = np.array(b["pts"])
        path = MplPath(pts)
        inside = path.contains_points(xy, radius=-2.0) & path.contains_points(xy, radius=2.0)   # 2 m in from the wall
        near = path.contains_points(xy, radius=5.0) | path.contains_points(xy, radius=-5.0)
        ring = near & ~(path.contains_points(xy, radius=1.5) | path.contains_points(xy, radius=-1.5))
        levels = b.get("levels") or d["default_levels"]
        model = b.get("height") or levels * b.get("storey_height_m", d["storey_height_m"]) + b.get("extra_height_m", 0)
        # share of the footprint with a roof under it, on a 2 m grid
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
        c = pts.mean(0)
        surveyed = bool(lo[0] + 20 < c[0] < hi[0] - 20 and lo[1] + 20 < c[1] < hi[1] - 20)   # inside the tiles we have
        rows.append({"name": b.get("name") or "(unnamed)", "roof_returns": n,
                     "lidar_roof_m": round(float(np.median(h[inside])), 1) if n >= 50 else None,
                     "lidar_top_m": round(float(np.percentile(h[inside], 90)), 1) if n >= 50 else None,
                     "model_before_m": round(float(model), 1), "footprint_with_roof": round(covered, 2),
                     "roof_returns_just_outside": int(ring.sum()),
                     "status": "measured" if n >= 50 else ("built after the 2018 survey" if surveyed else "outside the lidar tiles we have"), "traced": bool(b.get("approximate")) or b in extra["buildings"]})
    out = {"source": "USGS 3DEP lidar IN_Statewide_Opt2_B1_2017 (Lake County 2018), height above the Indiana GIO bare-earth "
                     "model; tools/campus_accuracy.py",
           "note": "roof = median of single returns more than 2.5 m above ground, 2 m inside the footprint. None = fewer "
                   "than 50 such returns: the building is newer than the survey or the footprint is in the wrong place.",
           "buildings": rows}
    (SRC / "indiana" / "building_heights_2018.json").write_text(json.dumps(out, indent=1))
    print("| Building | height before (guess) | lidar roof | lidar top | footprint with a roof under it |")
    print("| --- | --- | --- | --- | --- |")
    for r in rows:
        print(f"| {r['name'][:44]} | {r['model_before_m']} m | {r['lidar_roof_m'] or r['status']}{' m' if r['lidar_roof_m'] else ''} | "
              f"{(str(r['lidar_top_m']) + ' m') if r['lidar_top_m'] else ''} | {r['footprint_with_roof'] * 100:.0f} % |")
    ok = [r for r in rows if r["lidar_roof_m"]]
    err = np.array([r["model_before_m"] - r["lidar_roof_m"] for r in ok])
    print(f"\n{len(ok)} of {len(rows)} buildings measured. Guessed height minus lidar: median {np.median(err):+.1f} m, "
          f"mean absolute {np.abs(err).mean():.1f} m, worst {err[np.abs(err).argmax()]:+.1f} m.")


if __name__ == "__main__":
    main()
