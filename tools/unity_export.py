#!/usr/bin/env python3
"""Export the PNW Hammond campus to Unity at exactly 1:1 scale (1 unit = 1 metre, no scale factors).

    python tools/unity_export.py                     # runs tools/gen_campus.py into a temp folder, then exports
    python tools/unity_export.py --from build/campus  # reuse a generator run (see GEN_ARGS below for its command)
    python tools/unity_export.py --out /tmp/out --crowns none

The campus generator (tools/gen_campus.py, worlds_src/) stays the source of truth. This tool reads what it
writes: the SDF world (models, links, visual and collision poses; box, cylinder, sphere, plane, polyline and
mesh geometry; colours and albedo maps), the OBJ meshes and textures of the ground model, truth.json,
route.json and levels.npz. It writes into --out (default unity/com.pnw.campus-sim/Campus/):

    campus.glb              glTF 2.0 binary, textures embedded
    campus_manifest.json    what every node is, the buildings, their doors, the route (Unity JsonUtility
                            friendly: objects and flat arrays only)
    cart.json               the cart's numbers from params/cart.yaml

FRAMES. Campus frame (the generator's): e east, n north, u up, metres, origin at the SULB centroid.
glTF: X = -e, Y = u, Z = n (right-handed; a rotation, so winding and normals carry over). A standard glTF
import into Unity negates X, which gives Unity X = east, Y = up, Z = north. The four anchor nodes let a
Unity script check this.

HOLLOW BUILDINGS. Gazebo has every building as a solid block. Here each of them is a shell: walls WALL_T
thick on the inside of the outline, a roof slab ROOF_T thick with its top at the building height, a floor
slab from u = 0 up to FLOOR_ABOVE_GROUND above the local ground, and nothing inside. How:
  * the outline is the SDF polyline (14 buildings) or the union of the SDF slab boxes (the 3 buildings with an
    open ground floor or a courtyard, snapped to the corner coordinates in truth.json because the SDF rounds
    box centres to 1 cm);
  * every outline edge gets its own wall prism, mitred at both ends with its neighbours (the inward offset of
    the outline, edge by edge). Inner corners, courtyards and the back wall of a covered walkway are outline
    edges like any other, so concave footprints and holes need no special case;
  * where a clean inward offset fails (an edge too short to survive it, or two walls closer than twice the
    wall thickness) the prisms of the edges involved overlap or shrink to a triangle: the walls are then the
    union of those prisms, still WALL_T thick wherever there is room, and the building is listed with
    "offset_clean": false in the manifest;
  * above an open ground floor the upper storeys are closed underneath by a soffit slab WALL_T thick whose
    underside is at the clear height the generator used.
The 169th St. Parking Garage is a shell like the others. The Street View notes say it is an open parking
structure (decks, open sides with grilles, stair towers); none of that has a measured height or place, so none
of it is built: the manifest says so in the building's "source_notes".

LOOKS THAT ONLY WORKED BECAUSE GAZEBO'S BLOCKS WERE SOLID. The generator's building fronts are thin panels
standing a few centimetres off each wall, and its floor pads under open ground floors are boxes at the floor's
height. Inside a solid block a stray piece was hidden; inside a hollow shell it is not. So:
  * front panels are clipped to open air (clip_to_open_air): whatever part of a panel lies inside any
    building's storey outline is dropped. That is the part buried in the wall of a building that abuts this
    one, and the part of a ground-floor back wall's panel that runs up past the open floor's ceiling into the
    storey above;
  * a floor pad is cut back to the open floor (clip_pad): the generator draws it as the bounding box of the open
    area, which at Gyte runs 1.5 m x 10.5 m into the east wing at the shell floor's own height.

DOORS. Cut only where a door position with coordinates and a source is written down in
worlds_src/pnw_hammond_building_details.yaml (`doors` with `at`) or worlds_src/pnw_hammond_extra.yaml
(`endpoints.*.door`). Street View notes (worlds_src/street_view/*.yaml) never give a position or a length (team
rule, street-view-survey skill), so no door is cut from them, even where a note's words carry a coordinate. They
go into the manifest per building as "entrances_noted": wall side, where along it in words (any coordinate in
the words left out), kind, imagery date and source file, for a person to place later from a measured source.

Dependencies: numpy, pyyaml, pillow. Simulation only: nothing here is measured on site.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

# The code is in tools/truth_layer/; other tools and checks import its parts from here, by these names.
from geo2d import point_in_ring as point_in_ring
from truth_layer.buildings import FLOOR_ABOVE_GROUND as FLOOR_ABOVE_GROUND
from truth_layer.doors import DOOR_H as DOOR_H, DOOR_SNAP as DOOR_SNAP, DOOR_W as DOOR_W, collect_doors as collect_doors, collect_entrances_noted as collect_entrances_noted, collect_low_parts as collect_low_parts, place_doors as place_doors
from truth_layer.geometry import cross, sub, unit
from truth_layer.geometry import area2d as area2d, clean_ring as clean_ring, clip_convex as clip_convex, seg_dist as seg_dist, triangulate as triangulate
from truth_layer.gltf import Glb as Glb, normals_int8 as normals_int8, to_gltf as to_gltf
from truth_layer.ground_cut import cut_ground_under_buildings as cut_ground_under_buildings, enclosed_regions as enclosed_regions
from truth_layer.panels import clip_pad as clip_pad, clip_to_open_air as clip_to_open_air, cut_facade_doors as cut_facade_doors
from truth_layer.sdf import Shape as Shape, parse_world as parse_world, shape_soup as shape_soup
from truth_layer.shells import ROOF_T as ROOF_T, WALL_T as WALL_T, GridRegion as GridRegion, PolyRegion as PolyRegion, build_walls as build_walls, wall_edges as wall_edges
from truth_layer.soup import Soup as Soup, TriList as TriList, box_soup as box_soup, fix_winding as fix_winding, flat_normals as flat_normals
from truth_layer.export import export

_cross, _sub, _unit = cross, sub, unit      # the names tools/unity_look/ uses
ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "unity/com.pnw.campus-sim/Campus"


def gen_args(work: Path) -> list:
    """The generator's command. Explicit output paths always: its defaults overwrite tracked files."""
    return [sys.executable, str(ROOT / "tools/gen_campus.py"), "--world", str(work / "campus.sdf"),
            "--graph", str(work / "g.geojson"), "--no-map", "--no-cart", "--truth-json", str(work / "truth.json"),
            "--ground-model-out", str(work / "models"), "--levels-out", str(work / "levels.npz"),
            "--route-json", str(work / "route.json")]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--from", dest="work", default=None,
                    help="folder of a finished tools/gen_campus.py run (campus.sdf, truth.json, route.json, levels.npz, models/); "
                         "default: run the generator into a temp folder (about 80 s)")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--crowns", choices=["full", "none"], default="full",
                    help="none: leave the tree crowns out (the heaviest group that nothing drives on); trunks stay")
    ap.add_argument("--door-snap-m", type=float, default=DOOR_SNAP, help="how far a written door position may be from its wall")
    ap.add_argument("--keep-door-panels", action="store_true", help="do not open the building-front panels at the doors")
    a = ap.parse_args()
    tmp = None
    if a.work:
        work = Path(a.work)
    else:
        tmp = tempfile.TemporaryDirectory(prefix="unity_export_")
        work = Path(tmp.name)
        r = subprocess.run(gen_args(work), capture_output=True, text=True, check=False)
        if r.returncode != 0:
            sys.stderr.write(r.stdout + r.stderr)
            raise SystemExit("tools/gen_campus.py failed")
    for need in ("campus.sdf", "truth.json", "route.json", "levels.npz", "models/pnw_ground/model.sdf"):
        if not (work / need).exists():
            raise SystemExit(f"{work / need} is missing: run the generator with\n  " + " ".join(gen_args(work)[1:]))
    print(json.dumps(export(work, Path(a.out), a.crowns, a.door_snap_m, a.keep_door_panels), indent=1))
    if tmp:
        tmp.cleanup()


if __name__ == "__main__":
    main()
