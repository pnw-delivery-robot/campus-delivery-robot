#!/usr/bin/env python3
"""Takes the piece of the campus model that the exam drives through out of a built campus, once, into campus.npz. SIMULATION ONLY.

    python tools/gen_campus.py --world /tmp/c/w.sdf --graph /tmp/c/g.geojson --no-map --levels-out /tmp/c/levels.npz \\
        --truth-json /tmp/c/truth.json --route-json /tmp/c/route.json
    python exam/make_campus.py /tmp/c

The exam reads campus.npz and never the generator, so a later change of the campus does not change the exam behind anybody's back:
a new campus is a new version of the exam.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
WEST, EAST, SOUTH, NORTH = -140.0, 45.0, -345.0, 65.0        # m, campus frame: the route and everything within lidar range of it


def near(points) -> bool:
    return any(WEST - 30 < x < EAST + 30 and SOUTH - 30 < y < NORTH + 30 for x, y in points)


def inside(x: float, y: float) -> bool:
    return WEST + 5 < x < EAST - 5 and SOUTH + 5 < y < NORTH - 5


def heights() -> dict[str, float]:
    """Building name -> metres to the roof, by the campus generator's own rule."""
    osm = json.loads((ROOT / "worlds_src/pnw_hammond_osm.json").read_text(encoding="utf-8"))
    extra = yaml.safe_load((ROOT / "worlds_src/pnw_hammond_extra.yaml").read_text(encoding="utf-8"))
    out = {}
    for b in [*osm["buildings"], *extra["buildings"]]:
        b = {**b, **extra["building_info"].get(b["name"], {})}
        out[b["name"]] = float(b.get("height") or (b.get("levels") or 3) * b.get("storey_height_m", 4.0))
    return out


def things(built: Path) -> dict:
    """What stands and lies within lidar range of the route"""
    truth, route = (json.loads((built / name).read_text(encoding="utf-8")) for name in ("truth.json", "route.json"))
    roof = heights()
    lots = json.loads((ROOT / "worlds_src/pnw_hammond_osm.json").read_text(encoding="utf-8"))["parking"]
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    return {
        "commit": commit, "route": route["waypoints"], "length_m": route["length_m"],
        "buildings": [{"name": b["name"], "pts": b["pts"], "height": roof[b["name"]]} for b in truth["buildings"] if near(b["pts"])],
        "ground_floor_walls": [w for w in truth["ground_floor_walls"] if near([r[:2] for r in w["rects"]])],
        "roofs": [r for r in truth["roofed_areas"] if near(r["pts"])],
        "walls": [w for w in truth["walls"] if near(w["line"])],
        "platforms": [p for p in truth["raised_ground"] if p["kind"] == "platform" and near(p["pts"])],
        "furniture": [c for c in truth["clutter"] if near([(c["x"], c["y"])])],
        "curb": truth["ground"]["curb_height_m"], "ramps": [r for r in truth["ground"]["ramps"] if inside(*r["bottom"][:2])],
        "parking": [lot for lot in lots if near(lot)],
    }


def main() -> None:
    built = Path(sys.argv[1])
    levels, found = np.load(built / "levels.npz"), things(built)
    x0, y1, res = (float(levels[k]) for k in ("x0", "y1", "res"))
    c0, c1, r0, r1 = (int(round(v / res)) for v in (WEST - x0, EAST - x0, y1 - NORTH, y1 - SOUTH))
    out = Path(__file__).with_name("campus.npz")
    np.savez_compressed(out, z_mm=levels["z_mm"][r0:r1, c0:c1], corner=np.array([WEST, NORTH, res]), things=np.array(json.dumps(found)))
    print(f"{out}: {out.stat().st_size} bytes, from {found['commit'][:7]}, " + ", ".join(f"{len(v)} {k}" for k, v in found.items() if isinstance(v, list)))


if __name__ == "__main__":
    main()
