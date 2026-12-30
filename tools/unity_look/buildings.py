#!/usr/bin/env python3
"""The buildings layer of the PNW Hammond campus for Unity 6 and the web viewer (D-020, docs/unity/layers.md).

    python tools/unity_look/buildings.py --truth unity/com.pnw.campus-sim/Campus --from build/campus \
        --out unity/com.pnw.campus-sim/Campus

writes campus_buildings.glb and campus_buildings_manifest.json into --out.

WHAT COMES FROM WHERE
  * Every outline, height, storey break, open ground floor and courtyard is the truth layer's: the building
    plans are rebuilt here exactly as tools/unity_export.py builds them (its own functions, imported, run on the
    same generator output --from), and checked against campus_manifest.json (--truth) before anything is drawn.
    Columns, piers, canopies, floor pads and the generator's structures (dock walls, the loading platform, the
    stair at Gyte, the bell tower) are the generator's own shapes, re-dressed.
  * Every look is new: wall materials, storeys, windows, roof edges and doors are chosen from our own notes in
    words: worlds_src/pnw_hammond_extra.yaml (`building_info`: levels, facade kind), worlds_src/street_view/*.yaml
    (per wall: material, storeys seen, window kind) and, when it is there, any worlds_src/street_view/facades_*.yaml
    with per-wall counts (read on every run, so a later survey is picked up by rerunning this).
    STYLES in building_parts/styles.py is that reading, one entry per building, each choice with the words it came from.
  * Window spacing: a count from Street View is used as a count (bays spread evenly between the wall's corners);
    a length never is. A wall without a count gets DEFAULTS["bay_m"] (or its building's default), named in the
    manifest as a default. Where the generator stands columns or piers in front of a wall, the bays follow them.
  * Doors: the positions in worlds_src/pnw_hammond_building_details.yaml (as the truth layer placed them), plus
    every Street View entrance in campus_manifest.json `entrances_noted`, placed from its words on the measured
    wall (building_parts/door_places.py), marked approximate with the words as the source. Each door is an opening through
    the wall, a frame, one or two leaves as separate nodes whose origin is the hinge, and one glTF animation that
    swings the leaves 90 degrees outward in 1.2 s (overhead doors tilt up and out about their head).
  * Shells: 0.30 m walls inside the outline, a floor slab and a roof slab, nothing inside. The roof membrane sits
    one parapet height below the measured roof height; the parapet's coping is at the measured height.
  * Textures: procedural (tools/unity_look/building_textures.py). UVs are metres divided by each material's tile
    size (manifest `materials[].tile_w_m`), so bricks are US modular size on every wall.

Simulation only. Nothing here is measured on site; door places from words are approximate.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/unity_look"))
# The code is in building_parts/; the interiors and the checks import these parts from here, by these names.
from building_parts.gltf import C_GL as C_GL  # noqa: E402 - after the path
from building_parts.gltf import Glb as Glb
from building_parts.gltf import quat_of as quat_of
from building_parts.gltf import rot_about as rot_about
from building_parts.gltf import to_gl as to_gl
from building_parts.layer import Layer  # noqa: E402 - after the path
from building_parts.manifest import layer_manifest  # noqa: E402 - after the path
from building_parts.materials import FRAMES as FRAMES  # noqa: E402 - after the path
from building_parts.materials import Materials as Materials
from building_parts.mesh import Mesh as Mesh  # noqa: E402 - after the path
from building_parts.mesh import box_mesh as box_mesh
from building_parts.mesh import cylinder_mesh as cylinder_mesh
from building_parts.mesh import v3 as v3
from building_parts.plans import building_plans as building_plans  # noqa: E402 - after the path
from building_parts.styles import STYLES as STYLES  # noqa: E402 - after the path
from building_parts.walls import Wall as Wall  # noqa: E402 - after the path
from building_parts.writer import write_glb  # noqa: E402 - after the path


def main(argv: list[str] | None = None) -> None:
    campus = ROOT / "unity/com.pnw.campus-sim/Campus"
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--truth", type=Path, default=campus, help="folder with campus_manifest.json (the truth layer)")
    ap.add_argument("--from", dest="work", type=Path, required=True, help="the campus generator's run (campus.sdf, truth.json, models/)")
    ap.add_argument("--out", type=Path, default=campus)
    ap.add_argument("--quick", action="store_true", help="smaller textures (for a quick look)")
    a = ap.parse_args(argv)
    layer = Layer(a.truth, a.work, quick=a.quick).build()
    glb, size, nodes = write_glb(layer, a.out / "campus_buildings.glb")
    manifest = layer_manifest(layer, nodes, {m["name"] for m in glb.j["materials"]}, size)
    (a.out / "campus_buildings_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    from_position = sum(d["from"] == "position" for d in layer.doors)
    print(json.dumps({"glb_bytes": size, "glb_mb": round(size / 1e6, 2), "triangles": manifest["budget"]["triangles"], "nodes": len(nodes),
                      "doors": len(layer.doors), "doors_from_position": from_position, "doors_from_words": len(layer.doors) - from_position,
                      "not_placed": len(layer.not_placed), "windows": sum(b.windows for b in layer.buildings),
                      "materials": len(glb.j["materials"]), "textures": len(glb.j.get("images", []))}, indent=1))


if __name__ == "__main__":
    main()
