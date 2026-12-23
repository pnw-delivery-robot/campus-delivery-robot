#!/usr/bin/env python3
"""The buildings layer of the PNW Hammond campus for Unity 6 and the web viewer (D-020, docs/unity/layers.md).

    python tools/unity_look/buildings.py --truth unity/com.pnw.campus-sim/Campus --from /tmp/ue \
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
    STYLES below is that reading, one entry per building, each choice with the words it came from.
  * Window spacing: a count from Street View is used as a count (bays spread evenly between the wall's corners);
    a length never is. A wall without a count gets DEFAULTS["bay_m"] (or its building's default), named in the
    manifest as a default. Where the generator stands columns or piers in front of a wall, the bays follow them.
  * Doors: the positions in worlds_src/pnw_hammond_building_details.yaml (as the truth layer placed them), plus
    every Street View entrance in campus_manifest.json `entrances_noted`, placed from its words on the measured
    wall (place_from_words), marked approximate with the words as the source. Each door is an opening through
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
import datetime
import glob
import hashlib
import json
import math
import re
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools/unity_look"))
import unity_export as ue                     # noqa: E402  (read-only use of the truth layer's own geometry code)
import building_textures as bt                # noqa: E402

SRC = ROOT / "worlds_src"
WALL_T = ue.WALL_T                             # 0.30 m, as the truth layer
ROOF_T = ue.ROOF_T                             # 0.30 m
GEN = "tools/unity_look/buildings.py"

# ---- defaults: chosen here, not measured; every one is written into the manifest's "defaults" ---------------
DEFAULTS = {
    "bay_m": (3.0, "m", "window bay width on a wall without a counted number of bays"),
    "end_margin_m": (0.9, "m", "plain wall kept at each end of a wall before the first window bay"),
    "parapet_m": (0.6, "m", "parapet above the roof membrane on buildings taller than 6 m (coping top = measured height)"),
    "parapet_low_m": (0.35, "m", "parapet on buildings 6 m tall or lower"),
    "coping_m": (0.15, "m", "height of the coping cap at the top of the parapet"),
    "coping_lip_m": (0.03, "m", "how far the coping cap stands out from the wall face (visual only, no collider)"),
    "window_recess_m": (0.12, "m", "glass plane behind the wall face"),
    "window_w_m": (1.5, "m", "punched window width"),
    "window_h_m": (1.65, "m", "punched window height"),
    "sill_above_floor_m": (0.9, "m", "window sill above its storey's floor"),
    "sill_project_m": (0.04, "m", "window sill projection from the wall face (visual only)"),
    "frame_w_m": (0.05, "m", "window and door frame member width"),
    "door_single_w_m": (0.914, "m", "single door leaf opening (3 ft)"),
    "door_double_w_m": (1.829, "m", "double door opening (6 ft)"),
    "door_h_m": (2.134, "m", "door leaf height (7 ft)"),
    "door_transom_m": (0.61, "m", "glazed transom over a door where the notes say so"),
    "door_sidelight_m": (0.46, "m", "glazed side light beside a door where the notes say so"),
    "overhead_w_m": (3.048, "m", "overhead (roll-up, dock) door width (10 ft)"),
    "overhead_h_m": (3.048, "m", "overhead door height (10 ft)"),
    "leaf_t_m": (0.045, "m", "door leaf thickness"),
    "door_end_offset_m": (0.3, "m", "'at the end of a wall' = one door width plus this from the corner to the near jamb"),
    "door_gap_m": (0.3, "m", "wall between two door units side by side"),
    "canopy_depth_m": (1.8, "m", "door canopy projection where the notes say a canopy"),
    "porch_depth_m": (2.4, "m", "porch roof projection where the notes say a porch"),
    "canopy_t_m": (0.25, "m", "canopy slab thickness"),
    "garage_bay_m": (6.1, "m", "parking structure bay between brick piers (one 20 ft module)"),
    "door_open_s": (1.2, "s", "door animation length (task)"),
}


def D(k):
    return DEFAULTS[k][0]


# ---- what each building looks like, from our notes --------------------------------------------------------
# Window specs: kind punched | ribbon | strip | group | storefront | garage | none, with sizes (defaults where
# absent). "ground" applies to storey 0, "upper" to the others, "win" to both; a side entry overrides them for
# the walls that face that way. "zones": material by storey ("ground" / "upper" / storey number). "bands":
# horizontal bands (at floor lines, at sills, under the parapet). Every entry names its words in "src".
P = "worlds_src/street_view/"
STYLES = {
    "169th St. Parking Garage": dict(
        wall="brick_red_brown", tint=(0.92, 0.90, 0.92), levels=3, frame="dark", roof="concrete_grey",
        src={"wall": P + "east_south.yaml: dark red brick piers and a red brick beam; tan concrete spandrel panels; open decks",
             "levels": P + "east_south.yaml: 3 parking levels (ground, one covered deck, open roof deck)"},
        win=dict(kind="garage", bay=D("garage_bay_m")), bands=[("floors", "precast_cream", 0.9)],
        edge=dict(mat="metal_ribbed_pale", h=1.1), parapet=1.1,
        note="open decks drawn as recessed openings (screens at ground level, deck shadow above): the shell stays closed like the truth layer's"),
    "Purdue Fitness & Recreation Center": dict(
        wall="brick_red_brown", tint=(1.0, 0.97, 0.96), levels=1, frame="dark",
        src={"wall": P + "pass2_buildings.yaml: red-brown brick wall about one door and a half high, deep dark grey-green standing-seam metal fascia above; tall hall brick lower half, grey-green ribbed metal upper half",
             "levels": P + "pass2_buildings.yaml: 1 storey for the low parts; the model is one 12 m block (the tall hall's height)"},
        zones=[("below", 5.0, "brick_red_brown"), ("above", 5.0, "metal_ribbed_greygreen")],
        win=dict(kind="punched", w=0.9, h=0.9, sill=1.1, lights=1),
        sides={"east": dict(win=dict(kind="none"), src="tall windowless wall")},
        edge=dict(mat="metal_ribbed_greygreen", h=0.3), parapet=0.35),
    "Peregrine Hall": dict(
        wall="siding_tan", levels=4, frame="white", roof="roof_membrane",
        src={"wall": P + "peregrine_path.yaml: projecting bays in red-brown brick on the lower storeys with pale bands and sills; recessed bays and the top storey in tan horizontal siding; single windows",
             "levels": P + "peregrine_path.yaml: 4 storeys"},
        zones=[(0, "brick_red_brown"), (1, "brick_red_brown")], bands=[("floor1", "stone_pale", 0.2)],
        win=dict(kind="punched", w=1.0, h=1.45, lights=1, bay=3.6),
        edge=dict(mat="metal_ribbed_greygreen", h=0.35), parapet=0.5),
    "Griffin Hall": dict(
        wall="siding_tan", levels=4, frame="white",
        src={"wall": P + "peregrine_path.yaml and entrances_2026-12-09.yaml: brick on the lower two storeys of the bays, tan siding above; white-framed windows",
             "levels": P + "entrances_2026-12-09.yaml: 4 storeys"},
        zones=[(0, "brick_red_brown"), (1, "brick_red_brown")], bands=[("floor1", "stone_pale", 0.2)],
        win=dict(kind="punched", w=1.0, h=1.45, lights=1, bay=3.6),
        edge=dict(mat="metal_ribbed_greygreen", h=0.35), parapet=0.5),
    "C.H. Lawshe Hall": dict(
        wall="precast_cream", levels=3, frame="dark",
        src={"wall": P + "route.yaml: upper two storeys pale precast concrete (exposed aggregate) with ribbon windows divided by vertical concrete fins; ground floor red brick, set back",
             "levels": "worlds_src/pnw_hammond_extra.yaml building_info: 3"},
        zones=[(0, "brick_red_brown")],
        ground=dict(kind="none"), upper=dict(kind="ribbon", h=1.5, sill=1.0, pane=1.5, fins=True),
        sides={"west": dict(upper={1: dict(kind="ribbon", h=1.5, sill=1.0, pane=1.5, fins=True), 2: dict(kind="none")},
                            src=P + "pass2_sulb_route.yaml: one storey of windows between fins, a blank concrete band at the top"),
               "south": dict(upper=dict(kind="ribbon", h=1.5, sill=1.0, pane=1.5, fins=True))},
        edge=dict(mat="precast_cream", h=0.2), parapet=0.6),
    "Student Union and Library": dict(
        wall="brick_dark_brown", levels=3, frame="dark",
        src={"wall": "worlds_src/pnw_hammond_extra.yaml facade_source: dark brown brick, a lighter band at the roof edge; " + P + "sulb.yaml: brick piers with dark window strips, light exposed-aggregate panels between, ribbed band at the roof",
             "levels": "worlds_src/pnw_hammond_extra.yaml building_info: open ground floor plus two upper floors"},
        win=dict(kind="none"),
        sides={"north": dict(upper=dict(kind="pierstrip", w=0.7, pier=1.4), panel="precast_pale", ground=dict(kind="storefront", lights=3),
                             src=P + "sulb.yaml north: brick piers full height, a dark window strip each side, exposed-aggregate panels between; "
                                 + P + "facades_2026-12-10.yaml north: dark glass between piers on the recessed ground floor, pale grey panels"),
               "south": dict(upper=dict(kind="strip", w=0.8, bay=3.0), ground=dict(kind="punched", w=0.9, h=0.9, sill=1.2, lights=1, bay=6.0),
                             zones=[("above", 3.45, "precast_pale")],
                             src=P + "pass2_sulb_route.yaml south: brick base, light panels with tall narrow dark window strips above; small square windows at ground level"),
               "west": dict(src=P + "pass2_sulb_route.yaml west: red-brown brick, windowless, full height"),
               "east": dict(src=P + "sulb.yaml east: plain brick, no windows, louvres high up")},
        edge=dict(mat="metal_ribbed_pale", h=1.0), parapet=1.0),
    "Donald S. Powers Computer Education Building": dict(
        wall="brick_red_brown", tint=(1.03, 0.98, 0.95), levels=2, frame="dark",
        src={"wall": P + "entrances_2026-12-09.yaml west: red-brown brick with wide cream concrete bands at first-floor level and under the parapet; ground floor bays with a low strip of dark window; upper floor a strip of dark windows",
             "levels": "worlds_src/pnw_hammond_extra.yaml building_info: two-story (Purdue News 1988)"},
        bands=[("floors", "precast_cream", 0.6), ("parapet", "precast_cream", 0.6)],
        ground=dict(kind="punched", w=3.0, h=0.7, sill=1.6, lights=3, bay=4.5),
        upper=dict(kind="ribbon", h=1.2, sill=0.9, pane=1.5),
        edge=dict(mat="precast_cream", h=0.15), parapet=0.6),
    "Andrey A. Potter Laboratory Building": dict(
        wall="brick_red_brown", tint=(0.97, 0.96, 0.98), levels=3, frame="dark",
        src={"wall": P + "northwest.yaml: red-brown brick; north: three rows of tall narrow windows, each in a pale stone surround, evenly spaced; south almost windowless",
             "levels": P + "northwest.yaml: 3"},
        win=dict(kind="punched", w=0.8, h=1.9, sill=0.8, lights=1, surround="stone_pale"),
        sides={"south": dict(win=dict(kind="none"), src="tall, almost windowless red-brown brick wall"),
               "east": dict(ground=dict(kind="none"), upper=dict(kind="ribbon", h=0.8, sill=1.1, pane=1.2), zones=[("above", 4.2, "metal_ribbed_pale")],
                            src=P + "entrances_2026-12-09.yaml east: brick ground storey, blank; above, pale ribbed panels over one low strip of dark window"),
               "west": dict(upper=dict(kind="ribbon", h=0.8, sill=1.1, pane=1.2), zones=[("above", 4.2, "metal_ribbed_pale")],
                            src=P + "northwest.yaml west: pale ribbed panels with dark window strips between brick piers")},
        edge=dict(mat="stone_pale", h=0.15)),
    "Classroom Office Building": dict(
        wall="brick_red_brown", tint=(1.0, 1.0, 1.0), levels=3, frame="bronze",
        src={"wall": P + "northwest.yaml: red-brown brick with thin pale stone bands; first and second floors each an even row of square windows; ground storey solid brick (south) or banded piers with dark glazing (west)",
             "levels": "worlds_src/pnw_hammond_extra.yaml building_info: three-story (Purdue News 1998)"},
        bands=[("floors", "stone_pale", 0.2), ("sills", "stone_pale", 0.12)],
        ground=dict(kind="none"), upper=dict(kind="punched", w=1.2, h=1.2, sill=1.0, lights=1, bay=2.5),
        sides={"west": dict(ground=dict(kind="storefront", bay=4.0, lights=3), upper=dict(kind="punched", w=1.0, h=1.2, sill=1.0, lights=1, bay=3.0, pair=True),
                            src=P + "pass2_buildings.yaml west: ground storey brick piers with large windows in brown frames, 2 or 3 lights per bay; upper storeys paired square windows"),
               "east": dict(ground=dict(kind="storefront", bay=4.0, lights=3),
                            src=P + "northwest.yaml east: dark glazing at ground level, square windows in groups on the upper two floors")},
        edge=dict(mat="stone_pale", h=0.2)),
    "Edward D. Anderson Building": dict(
        wall="brick_red_brown", tint=(0.95, 0.93, 0.92), levels=3, frame="dark",
        src={"wall": P + "entrances_2026-12-09.yaml west: red-brown brick, pale coping, windows in tall narrow strips with pale panels between the floors",
             "levels": "worlds_src/pnw_hammond_extra.yaml building_info: three-story brick structure (Wikipedia)"},
        win=dict(kind="strip", w=0.9, bay=4.0, spandrel="stone_pale"),
        ground=dict(kind="punched", w=0.8, h=1.0, sill=1.0, lights=1, bay=4.0, pair=True),
        sides={"east": dict(win=dict(kind="none"), src=P + "northwest.yaml east, south part: tall red-brown brick wall, almost blank"),
               "south": dict(win=dict(kind="none"), src=P + "northwest.yaml south: plain brick, blank upper part")},
        edge=dict(mat="stone_pale", h=0.15)),
    "Gene Stratton Porter Hall": dict(
        wall="brick_buff", levels=2, frame="dark",
        src={"wall": P + "east_south.yaml: buff / tan brick, two storeys, dark-framed windows in pairs, one pair per bay on each storey; east end blank",
             "levels": P + "east_south.yaml: 2"},
        win=dict(kind="punched", w=1.0, h=1.5, sill=0.9, lights=1, bay=4.0, pair=True),
        sides={"east": dict(win=dict(kind="none"), src="blank buff brick (end wall)")},
        edge=dict(mat="stone_pale", h=0.15)),
    "Purdue University Police": dict(
        wall="brick_red_brown", tint=(1.04, 0.99, 0.97), levels=1, frame="dark",
        src={"wall": P + "pass2_buildings.yaml: red-brown brick divided into bays by thin pale vertical strips (about 8 bays, west); plain pale coping; windows only at ground level on the west side",
             "levels": P + "pass2_buildings.yaml: 1 tall storey"},
        win=dict(kind="none"),
        sides={"west": dict(win=dict(kind="strip1", w=0.45, h=2.0, sill=0.6, count=8), src="about 8 bays; 7 narrow tall window strips (entrances_noted)"),
               "east": dict(wall="metal_ribbed_pale", src=P + "entrances_2026-12-09.yaml east: pale ribbed metal sheeting")},
        edge=dict(mat="stone_pale", h=0.15), parapet=0.35),
    "University Services": dict(
        wall="metal_ribbed_tan", levels=1, frame="dark",
        src={"wall": P + "pass2_buildings.yaml: tan vertical ribbed metal siding with a deeper band of lighter tan ribbed metal along the top (about a quarter of the wall height), pale concrete base course",
             "levels": P + "pass2_buildings.yaml: 1 tall storey (shed); office end on the south with tall two-pane windows"},
        win=dict(kind="none"), bands=[("base", "concrete_light", 0.6)], zones=[("above", 9.0, "metal_ribbed_pale")],
        sides={"south": dict(win=dict(kind="punched", w=1.0, h=2.2, sill=0.9, lights=2, bay=4.0), src="tall two-pane windows at the office end")},
        edge=dict(mat="metal_ribbed_pale", h=0.3), parapet=0.35),
    **{shed: dict(
        wall="metal_ribbed_tan", tint=(1.06, 1.04, 1.0), levels=1, frame="dark",
        src={"wall": "estimated: walls not seen in any picture we have; ribbed metal like University Services beside it",
             "levels": "worlds_src/pnw_hammond_extra.yaml: one storey, 2018 lidar roof 3.4 to 3.7 m"},
        win=dict(kind="none"), bands=[("base", "concrete_light", 0.3)],
        edge=dict(mat="metal_ribbed_pale", h=0.2), parapet=0.0)
       for shed in ("Storage shed north of the heating plant", "Storage shed west of University Services")},
    # inside the ground since it reached x 400 (18 Dec 2026); the landmarks layer replaces the first
    # (landmark_parts/schneider.py), this is what stands when it is built without it
    "Schneider Avenue Building": dict(
        wall="brick_buff", tint=(0.74, 0.64, 0.58), levels=1, frame="dark",
        src={"wall": "worlds_src/pnw_hammond_extra.yaml: brown-buff brick, seen at low confidence",
             "levels": "worlds_src/pnw_hammond_extra.yaml: one storey above 169th Street, 2018 lidar roof 4.85 to 5.2 m"},
        win=dict(kind="punched", w=1.0, h=1.5, sill=0.9, lights=1, bay=1.2),
        edge=dict(mat="precast_pale", h=0.45), parapet=0.0),
    "Flat-roofed building south of the Schneider Avenue Building": dict(
        wall="brick_buff", tint=(0.74, 0.64, 0.58), levels=1, frame="dark",
        src={"wall": "estimated: walls not seen; follows the Schneider Avenue Building beside it",
             "levels": "worlds_src/pnw_hammond_extra.yaml: one storey, 2018 lidar roof 4.6 m"},
        win=dict(kind="none"), edge=dict(mat="precast_pale", h=0.3), parapet=0.0),
    "Nils K. Nelson Bioscience Innovation Building": dict(
        wall="metal_panel_silver", levels=3, frame="dark",
        src={"wall": "worlds_src/pnw_hammond_extra.yaml building_info: silver aluminium composite panels (stated)",
             "levels": "worlds_src/pnw_hammond_extra.yaml building_info: 3 storeys + mechanical penthouse (stated); windows not seen: default"},
        win=dict(kind="ribbon", h=1.6, sill=0.9, pane=1.5),
        edge=dict(mat="metal_panel_silver", h=0.2)),
    "Calumet Hall": dict(
        wall="brick_red_brown", tint=(1.05, 0.98, 0.94), levels=3, frame="dark",
        src={"wall": "worlds_src/pnw_hammond_extra.yaml: facade brick_red, estimated (not looked at)",
             "levels": "worlds_src/pnw_hammond_extra.yaml: levels 3, storey 3.4 m; windows not seen: default"},
        win=dict(kind="punched", w=1.5, h=1.65, lights=2), bands=[("floors", "stone_pale", 0.2)],
        edge=dict(mat="stone_pale", h=0.15)),
    "Millard E. Gyte Science Building": dict(
        wall="brick_red_brown", tint=(1.0, 0.96, 0.95), levels=2, frame="dark",
        src={"wall": P + "gyte.yaml: red-brown brick; long bands of dark-framed windows divided into groups by light stone piers; light stone bands at the sills; pale coping",
             "levels": "worlds_src/pnw_hammond_extra.yaml: 2 (Street View Jul 2011)"},
        bands=[("sills", "stone_pale", 0.2)],
        ground=dict(kind="none"), upper=dict(kind="ribbon", h=1.4, sill=0.9, pane=1.4, piers="stone_pale"),
        sides={"north": dict(win=dict(kind="ribbon", h=1.4, sill=0.9, pane=1.4, piers="stone_pale"),
                             src=P + "gyte.yaml north: two long bands of dark-framed windows divided into groups by light piers"),
               "west": dict(win=dict(kind="group", n=3, w=0.8, h=1.6, sill=0.9, bay=5.0, surround="stone_pale"),
                            src=P + "entrances_2026-12-09.yaml west: two floors of windows in groups of three inside pale stone frames"),
               "east": dict(win=dict(kind="none"), src=P + "gyte.yaml east: blank brick wall")},
        edge=dict(mat="stone_pale", h=0.15)),
    "Gyte Annex": dict(
        wall="brick_red_brown", tint=(1.0, 0.96, 0.95), levels=1, frame="dark",
        src={"wall": P + "gyte.yaml: brick with a light coping; groups of three tall windows in one light stone frame",
             "levels": P + "gyte.yaml: 1 tall storey over a half-sunk basement"},
        win=dict(kind="group", n=3, w=0.8, h=2.2, sill=1.2, bay=8.0, surround="stone_pale"),
        sides={"north": dict(win=dict(kind="none"), src="lower brick block, no windows seen"),
               "west": dict(win=dict(kind="none"), src="against Gyte")},
        edge=dict(mat="stone_pale", h=0.15), parapet=0.35),
}

FRAMES = {"dark": (0.11, 0.10, 0.09), "bronze": (0.20, 0.15, 0.10), "white": (0.86, 0.86, 0.84), "grey": (0.45, 0.46, 0.47)}


# ---- small geometry ---------------------------------------------------------------------------------------

def v3(x):
    return np.asarray(x, dtype=np.float64)


class Mesh:
    """Triangles per material in the campus frame (e, n, u), each corner with a normal and a UV."""

    def __init__(self):
        self.t = {}                      # material -> [P(3,3), N(3,), UV(3,2)]

    def tri(self, mat, p, n, uv):
        self.t.setdefault(mat, []).append((np.array(p, float), np.array(n, float), np.array(uv, float)))

    def quad(self, mat, p0, p1, p2, p3, n, uv=None):
        """p0..p3 counter-clockwise seen from where n points to."""
        if uv is None:
            uv = [(0, 0)] * 4
        self.tri(mat, (p0, p1, p2), n, (uv[0], uv[1], uv[2]))
        self.tri(mat, (p0, p2, p3), n, (uv[0], uv[2], uv[3]))

    def add(self, other):
        for k, v in other.t.items():
            self.t.setdefault(k, []).extend(v)

    def ntri(self):
        return sum(len(v) for v in self.t.values())

    def soups(self):
        out = {}
        for mat, tris in self.t.items():
            if not tris:
                continue
            P = np.array([t[0] for t in tris])
            N = np.repeat(np.array([t[1] for t in tris])[:, None, :], 3, axis=1)
            UV = np.array([t[2] for t in tris])
            s, _, _ = ue.fix_winding(ue.Soup(P, N, UV))
            out[mat] = s
        return out


def box_mesh(m: Mesh, mat, c, half, R=None, tile=(1.0, 1.0), faces="all", uv_mode="box"):
    """A box centred at c (e, n, u) with half sizes; R a 3x3 rotation (campus). UVs in metres / tile."""
    R = np.eye(3) if R is None else R
    hx, hy, hz = half
    corners = {}
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                corners[(sx, sy, sz)] = v3(c) + R @ v3((sx * hx, sy * hy, sz * hz))
    spec = [((1, 0, 0), [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)], (hy, hz)),
            ((-1, 0, 0), [(-1, 1, -1), (-1, -1, -1), (-1, -1, 1), (-1, 1, 1)], (hy, hz)),
            ((0, 1, 0), [(1, 1, -1), (-1, 1, -1), (-1, 1, 1), (1, 1, 1)], (hx, hz)),
            ((0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)], (hx, hz)),
            ((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)], (hx, hy)),
            ((0, 0, -1), [(-1, 1, -1), (1, 1, -1), (1, -1, -1), (-1, -1, -1)], (hx, hy))]
    for nrm, cs, (a, b) in spec:
        if faces != "all" and nrm not in faces:
            continue
        uvs = [(0, 0), (2 * a / tile[0], 0), (2 * a / tile[0], 2 * b / tile[1]), (0, 2 * b / tile[1])]
        m.quad(mat, *[corners[k] for k in cs], R @ v3(nrm), uvs)


def cylinder_mesh(m: Mesh, mat, c, r, h, seg=16, tile=(1.0, 1.0)):
    c = v3(c)
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        p0 = c + v3((r * math.cos(a0), r * math.sin(a0), -h / 2))
        p1 = c + v3((r * math.cos(a1), r * math.sin(a1), -h / 2))
        p2, p3 = p1 + v3((0, 0, h)), p0 + v3((0, 0, h))
        am = (a0 + a1) / 2
        u0, u1 = r * a0 / tile[0], r * a1 / tile[0]
        m.quad(mat, p0, p1, p2, p3, (math.cos(am), math.sin(am), 0), [(u0, 0), (u1, 0), (u1, h / tile[1]), (u0, h / tile[1])])
        top = c + v3((0, 0, h / 2))
        m.tri(mat, (top, p3, p2), (0, 0, 1), ((0, 0), (0, 0), (0, 0)))


class Wall:
    """One outline edge's wall piece between z0 and z1: outer face on a->b, inner face t inside."""

    def __init__(self, w: dict, z0, z1, perim0, block, bid):
        self.w, self.z0, self.z1, self.perim0, self.block, self.bid = w, z0, z1, perim0, block, bid
        self.a, self.b, self.d, self.L = w["a"], w["b"], w["d"], w["L"]
        self.n_out = w["n_out"]
        self.n_in = (-self.n_out[0], -self.n_out[1])
        plan = w["plan"]
        self.inner = None
        if len(plan) == 4:
            Ma, Mb = plan[3], plan[2]
            sa = (Ma[0] - self.a[0]) * self.d[0] + (Ma[1] - self.a[1]) * self.d[1]
            sb = (Mb[0] - self.a[0]) * self.d[0] + (Mb[1] - self.a[1]) * self.d[1]
            self.inner = (sa, sb)
        self.holes = []          # windows: dict(s0, s1, z0, z1, ...)
        self.doors = []          # openings through: dict(s0, s1, z0, z1, door)
        self.zones = []          # (s0, s1, z0, z1, material, uvmode)
        self.side = side_of(self.n_out)

    def P(self, s, z, depth=0.0):
        return v3((self.a[0] + s * self.d[0] + depth * self.n_in[0], self.a[1] + s * self.d[1] + depth * self.n_in[1], z))

    def mid(self):
        return ((self.a[0] + self.b[0]) / 2, (self.a[1] + self.b[1]) / 2)


def side_of(n):
    ang = math.degrees(math.atan2(n[0], n[1])) % 360          # 0 = north, 90 = east
    return ["north", "east", "south", "west"][int(((ang + 45) % 360) // 90)]


COMPASS = {"north": (0, 1), "south": (0, -1), "east": (1, 0), "west": (-1, 0),
           "north-east": (0.7071, 0.7071), "north-west": (-0.7071, 0.7071),
           "south-east": (0.7071, -0.7071), "south-west": (-0.7071, -0.7071)}
CRX = r"(north-east|north-west|south-east|south-west|north|south|east|west)"


# ---- the building plans: exactly the truth layer's ---------------------------------------------------------

def building_plans(work: Path, truth_manifest: dict) -> tuple:
    """[{id, name, model, regions, zb, h, floor_u, details: [Shape], visual_details: [Shape]}], structures, notes"""
    shapes, facts = ue.parse_world(work / "campus.sdf", work / "models")
    truth = json.loads((work / "truth.json").read_text())
    by_model = {}
    for s in shapes:
        by_model.setdefault(s.model, []).append(s)
    models = sorted((m for m in by_model if re.fullmatch(r"bldg_\d+", m)), key=lambda m: int(m[5:]))
    tb_list = truth_manifest["buildings"]
    if len(models) != len(tb_list):
        raise SystemExit(f"{len(models)} buildings in the generator run, {len(tb_list)} in the truth manifest")
    plans = []
    for bi, model in enumerate(models):
        tb = truth["buildings"][bi]
        man = tb_list[bi]
        if man["name"] != tb["name"]:
            raise SystemExit(f"building {bi}: {man['name']} in the manifest, {tb['name']} in truth.json: not the same run")
        ms = by_model[model]
        vis = {s.name: s for s in ms if s.role == "visual"}
        slab_boxes = [s for s in ms if s.role == "visual" and re.fullmatch(r"s\d+_\d+", s.name)]
        if "v" in vis and vis["v"].geom["type"] == "polyline":
            h = vis["v"].geom["height"]
            regions, zb = [ue.PolyRegion(vis["v"].geom["points"])], [0.0, h]
            skip = {"v", "roof"}
        else:
            own = [tb["pts"]] + [r["pts"] for r in truth["roofed_areas"] if r["building"] == tb["name"]] \
                + [c["pts"] for c in truth["courtyards"] if c["building"] == tb["name"]]
            gx = sorted({round(p[0], 2) for poly in own for p in poly})
            gy = sorted({round(p[1], 2) for poly in own for p in poly})

            def snap(v, grid):
                return min(grid, key=lambda q: abs(q - v))
            slabs = {}
            for s in slab_boxes:
                (cx, cy, cz), (sx, sy, sz) = s.T[:3, 3], s.geom["size"]
                k = int(s.name[1:].split("_")[0])
                slabs.setdefault(k, {"rects": [], "z": set()})
                slabs[k]["rects"].append((snap(cx - sx / 2, gx), snap(cy - sy / 2, gy), snap(cx + sx / 2, gx), snap(cy + sy / 2, gy)))
                slabs[k]["z"].add((round(cz - sz / 2, 3), round(cz + sz / 2, 3)))
            regions, zb = [], [0.0]
            for k in sorted(slabs):
                z0, z1 = next(iter(slabs[k]["z"]))
                regions.append(ue.GridRegion.from_rects(gx, gy, slabs[k]["rects"]))
                zb.append(z1)
            h = zb[-1]
            skip = {s.name for s in slab_boxes}
        if abs(h - man["roof_u"]) > 1e-6:
            raise SystemExit(f"{man['name']}: height {h} in the generator run, {man['roof_u']} in the truth manifest")
        top = regions[-1].loops()
        fp = [(p["e"], p["n"]) for p in man["footprint"]]
        if len(top[0]) != len(fp) or max(min(math.dist(q, r) for r in fp) for q in top[0]) > 1e-6:
            raise SystemExit(f"{man['name']}: outline of the generator run is not the truth manifest's footprint")
        block = skip | {"c"} | {n + "_c" for n in skip}
        rest = [s for s in ms if s.name not in block]
        col = {s.sig for s in rest if s.role == "collision"}
        solid = [s for s in rest if s.role == "visual" and s.sig in col]
        visual_only = [s for s in rest if s.role == "visual" and s.sig not in col]
        plans.append({"id": man["id"], "name": man["name"], "model": model, "regions": regions, "zb": zb, "h": h,
                      "floor_u": man["floor_u"], "solid": solid, "visual_only": visual_only, "man": man})
    structures = [s for s in by_model.get("structures", []) if s.role == "visual"]
    return plans, structures


# ---- notes ------------------------------------------------------------------------------------------------

def load_notes() -> dict:
    extra = yaml.safe_load((SRC / "pnw_hammond_extra.yaml").read_text())
    info = dict(extra.get("building_info") or {})
    for b in extra.get("buildings") or []:
        info.setdefault(b["name"], {}).update({k: v for k, v in b.items() if k != "pts"})
    survey = {}
    files = sorted(glob.glob(str(SRC / "street_view" / "facades_*.yaml")))
    for f in files:
        if f.endswith("facades_2026-12-08.yaml"):
            continue                                  # words only, no per-wall counts (already in STYLES)
        try:
            d = yaml.safe_load(Path(f).read_text()) or {}
        except Exception as ex:                       # a file being written right now: skip it this run
            print(f"note: could not read {f}: {ex}", file=sys.stderr)
            continue
        for b in survey_buildings(d):
            survey.setdefault(b["name"], []).append(dict(b, file=str(Path(f).relative_to(ROOT))))
    return {"info": info, "survey": survey, "survey_files": [str(Path(f).relative_to(ROOT)) for f in files]}


def survey_buildings(d) -> list:
    """Per-wall entries of a facades survey file, in whatever of a few shapes it has: [{name, walls: [{...}]}]."""
    bl = d.get("buildings") if isinstance(d, dict) else d
    out = []
    if isinstance(bl, dict):
        bl = [dict(v, name=k) if isinstance(v, dict) else {"name": k} for k, v in bl.items()]
    for b in bl or []:
        if not isinstance(b, dict) or not b.get("name"):
            continue
        walls = b.get("walls") or b.get("facades") or b.get("sides") or []
        if isinstance(walls, dict):
            walls = [dict(v, side=k) if isinstance(v, dict) else {"side": k} for k, v in walls.items()]
        out.append({"name": b["name"], "walls": [w for w in walls if isinstance(w, dict)], "building": b,
                    "storeys": _int_or_none(b.get("storeys"))})
    return out


def _int_or_none(v):
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return int(round(v))
    if isinstance(v, str):
        m = re.search(r"\d+", v)
        if m and not re.search(r"\bnot\b|unclear|unknown", v):
            return int(m.group())
    return None


STOREY_WORDS = [(r"^\s*(?:all|each of|ground to)", "all"), (r"upper|above", "upper"), (r"^\s*ground", 0),
                (r"first floor", 1), (r"second floor", 2), (r"third floor", 3)]


def bays_words(v):
    """(n, exact) from a survey's bays words: 'about 5 in view' -> (5, False): at least 5; '11' -> (11, True);
    'none'/'0' -> (0, True); unreadable -> None."""
    if v is None:
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return int(v), True
    t = str(v).lower()
    if re.match(r"\s*(none|0\b|no )", t):
        return 0, True
    m = re.search(r"\d+", t)
    if not m:
        return None
    exact = not re.search(r"about|in view|hidden|cut|at least|or \d|part|left|right|\bper\b|each|groups?|columns?|fields?", t)
    return int(m.group()), exact


def survey_overrides(entries: list) -> dict:
    """Per side, from facades survey files: {side: {"bays": {storey: (n, exact)}, "none": {storey}, "material": mat or None,
    "words": [...], "roof_edge": words, "src": file}}. storey keys: 0, 1, 2, "upper", "all"."""
    out = {}
    for e in entries or []:
        for w in e["walls"]:
            side_txt = str(w.get("side") or w.get("wall") or w.get("face") or "").lower()
            m = re.match(r"\s*" + CRX, side_txt)
            if not m or "-" in m.group(1):
                continue
            side = m.group(1)
            o = out.setdefault(side, {"bays": {}, "none": set(), "src": e["file"], "words": [], "material": None})
            for win in w.get("windows") or []:
                if not isinstance(win, dict):
                    continue
                lab = str(win.get("storey", "all")).lower()
                key = next((k for rx, k in STOREY_WORDS if re.search(rx, lab)), None)
                if key is None:
                    continue
                kind = str(win.get("kind") or "").lower()
                bw = bays_words(win.get("bays"))
                if kind.startswith("none") or (bw and bw[0] == 0):
                    o["none"].add(key)
                elif bw:
                    o["bays"][key] = bw
                o["words"].append(f"{lab}: {win.get('bays')} ({kind[:40]})")
            mats = {mm for rx, mm in MAT_WORDS if re.search(rx, str(w.get("materials") or w.get("material") or "").lower())}
            mats.discard("concrete_light") if len(mats) > 1 else None
            o["material"] = next(iter(mats)) if len(mats) == 1 else None
            if isinstance(w.get("roof_edge"), str):
                o["roof_edge"] = w["roof_edge"]
    return out


MAT_WORDS = [(r"buff|tan brick", "brick_buff"), (r"dark brown brick|dark red-brown brick", "brick_dark_brown"),
             (r"brick", "brick_red_brown"), (r"aluminium composite|silver", "metal_panel_silver"),
             (r"precast|exposed aggregate|cream concrete|pale concrete", "precast_cream"),
             (r"siding", "siding_tan"), (r"ribbed metal|metal siding|metal sheeting", "metal_ribbed_tan"),
             (r"concrete", "concrete_light")]


def material_from_words(words: str):
    w = (words or "").lower()
    for rx, mat in MAT_WORDS:
        if re.search(rx, w):
            return mat
    return None


# ---- style resolution -----------------------------------------------------------------------------------------

ROOF_DEFAULTS = ["roof_membrane", "roof_gravel", "roof_membrane", "roof_membrane_dark"]


def resolve_style(name: str, notes: dict) -> dict:
    st = json.loads(json.dumps(STYLES[name]))           # deep copy
    if not st.get("roof"):
        k = int(hashlib.md5(name.encode()).hexdigest(), 16) % len(ROOF_DEFAULTS)
        st["roof"] = ROOF_DEFAULTS[k]
        st["roof_src"] = "default, not seen (no note on any roof): picked per building so neighbours differ"
    else:
        st["roof_src"] = "chosen for the kind of building (not seen)"
    info = notes["info"].get(name, {})
    st.setdefault("src", {})
    if info.get("levels") and not st.get("levels"):
        st["levels"] = int(info["levels"])
    st["survey"] = survey_overrides(notes["survey"].get(name))
    for e in notes["survey"].get(name) or []:
        if e.get("storeys"):
            st["levels"] = e["storeys"]
            st["src"]["levels"] = st["src"].get("levels", "") + f" | {e['file']}: {e['storeys']} storeys"
    for side, o in st["survey"].items():
        sd = (st.get("sides") or {}).get(side)
        if o.get("material") and not sd:
            st.setdefault("sides", {}).setdefault(side, {})["wall"] = o["material"]
            st["src"][f"wall_{side}"] = f"{o['src']}: materials words name {o['material']}"
    return st


def wall_spec(st: dict, side: str, storey: int):
    sv = (st.get("survey") or {}).get(side, {})
    nn = sv.get("none") or set()
    if storey in nn or "all" in nn or (storey > 0 and "upper" in nn):
        return dict(kind="none", why=f"{sv['src']}: no windows")
    sd = (st.get("sides") or {}).get(side, {})
    for src in (sd, st):
        if storey == 0 and src.get("ground") is not None:
            return src["ground"]
        if storey > 0 and src.get("upper") is not None:
            u = src["upper"]
            if isinstance(u, dict) and "kind" not in u:
                key = str(storey)
                if key in u:
                    return u[key]
                if storey in u:
                    return u[storey]
                continue
            return u
        if src.get("win") is not None:
            return src["win"]
    return dict(kind="punched")


def wall_material(st: dict, side: str, storey: int, z: float):
    sd = (st.get("sides") or {}).get(side, {})
    base = sd.get("wall") or st["wall"]
    for zs in (sd.get("zones") or []) + (st.get("zones") or []):
        if zs[0] == "below" and z < zs[1]:
            return zs[2]
        if zs[0] == "above" and z >= zs[1]:
            return zs[2]
        if isinstance(zs[0], int) and zs[0] == storey:
            return zs[1]
    return base


# ---- textures and materials -----------------------------------------------------------------------------

class Materials:
    def __init__(self, quick=False):
        self.tex = bt.all_textures(quick)
        self.defs = {}        # name -> dict(tex, rgba, metal, rough, tile, source)

    def get(self, name):
        if name in self.defs:
            return name
        base, _, tint = name.partition("@")
        if base in self.tex:
            t = self.tex[base]
            rgba = [1.0, 1.0, 1.0, 1.0]
            if tint:
                rgba = [float(v) for v in tint.split(",")] + [1.0]
            self.defs[name] = dict(tex=t, rgba=rgba, metal=1.0, rough=1.0, tile=t.tile_m,
                                   source="procedural, tools/unity_look/building_textures.py: " + t.note, size=t.size_note)
            return name
        flat = {"interior": ((0.58, 0.57, 0.54), 0.0, 0.9, "interior wall finish, flat colour (no texture)"),
                "ceiling": ((0.66, 0.66, 0.64), 0.0, 0.9, "ceiling, flat colour"),
                "floor_interior": ((0.62, 0.61, 0.58), 0.0, 0.8, "interior floor, flat colour"),
                "frame_dark": ((*FRAMES["dark"],), 0.4, 0.45, "dark anodised aluminium frame"),
                "frame_bronze": ((*FRAMES["bronze"],), 0.4, 0.45, "dark bronze anodised aluminium frame"),
                "frame_white": ((*FRAMES["white"],), 0.0, 0.5, "white painted frame"),
                "frame_grey": ((*FRAMES["grey"],), 0.3, 0.5, "grey metal frame"),
                "door_dark": ((0.16, 0.15, 0.14), 0.2, 0.55, "dark painted metal door leaf"),
                "door_grey": ((0.50, 0.51, 0.52), 0.2, 0.5, "grey painted metal door leaf"),
                "door_light": ((0.78, 0.77, 0.72), 0.1, 0.55, "light painted metal door leaf"),
                "door_overhead": ((0.62, 0.63, 0.63), 0.3, 0.5, "grey sectional overhead door"),
                "handle": ((0.70, 0.70, 0.68), 0.9, 0.3, "brushed steel handle"),
                "deck_shadow": ((0.13, 0.13, 0.13), 0.0, 0.95, "the dark under a parking deck, flat colour")}
        if name in flat:
            rgb, metal, rough, note = flat[name]
            self.defs[name] = dict(tex=None, rgba=[*rgb, 1.0], metal=metal, rough=rough, tile=None, source="flat PBR colour: " + note, size="")
            return name
        raise KeyError(name)

    def tile(self, name):
        t = self.defs[self.get(name)]["tile"]
        return t if t else (1.0, 1.0)


# ---- doors from words ---------------------------------------------------------------------------------------

BUILDING_ALIASES = [(r"\banderson\b", "Edward D. Anderson Building"), (r"\bpotter\b", "Andrey A. Potter Laboratory Building"),
                    (r"\bclo\b|classroom office", "Classroom Office Building"), (r"garage", "169th St. Parking Garage"),
                    (r"porter hall", "Gene Stratton Porter Hall"), (r"\bpowers\b", "Donald S. Powers Computer Education Building"),
                    (r"\bgyte\b", "Millard E. Gyte Science Building")]


def door_units(e: dict) -> dict:
    """How many door units, how many leaves each, what kind, from the note's kind and leaves words."""
    kind, leaves, where = (e.get("kind") or "").lower(), str(e.get("leaves") or "").lower(), (e.get("where") or "").lower()
    txt = kind + " | " + leaves
    out = {"units": 1, "leaves": 1, "style": "solid", "transom": False, "sidelights": 0, "paint": "door_dark", "is_door": True}
    if re.search(r"not a door|open vehicle lanes", txt):
        out["is_door"] = False
        out["why_not"] = "not a door: open vehicle lanes"
        return out
    if re.search(r"indoor connection|link .* joins", txt + where):
        out["is_door"] = False
        out["why_not"] = "not a door in this wall: a glazed link joins here"
        return out
    if re.search(r"roll-up|overhead|dock door|loading dock|loading entrance", txt):
        out["style"] = "overhead"
    if re.search(r"two double doors|2 pairs|4 leaves|about 4 leaves", txt):
        out["units"], out["leaves"] = 2, 2
    elif re.search(r"\b2 doors\b|1 each \(2 doors\)", txt) or (re.search(r"two doors, one either side", where)):
        out["units"], out["leaves"] = 2, 1
    elif out["style"] == "overhead" and (re.search(r"\b2\b|two|side by side", txt + where)):
        out["units"] = 2
    elif re.search(r"\b2 dark service openings|\b2 large", txt):
        out["units"], out["leaves"] = 2, 2
    elif re.search(r"double|pair|2 leaves|two glass doors|leaves: 2|^2$|at least 2|glass doors", txt) or leaves.strip() == "2":
        out["leaves"] = 2
    if out["style"] == "overhead":
        out["leaves"] = 1
        out["paint"] = "door_overhead"
        return out
    if re.search(r"narrow glass (slot|pane)|glass slot", txt):
        out["style"] = "vision"
    elif re.search(r"glass|glazed", txt) and not re.search(r"without glass|no glass", txt):
        out["style"] = "glass"
    if re.search(r"transom|top lights", txt):
        out["transom"] = True
    if re.search(r"side lights|sidelights|side panel|side glazing|glazed side", txt):
        out["sidelights"] = 2 if re.search(r"side lights|sidelights", txt) else 1
    if re.search(r"light coloured|light-coloured", txt):
        out["paint"] = "door_light"
    elif re.search(r"grey", txt):
        out["paint"] = "door_grey"
    return out


def words_rules(e: dict, self_name: str) -> dict:
    side, where = (e.get("side") or "").lower(), (e.get("where") or "").lower()
    where_c = where.replace("(position left out)", "")
    r = {"facing": None, "part": None, "near": None, "pos": ("middle", None, 0.5), "inner_corner": False, "wing_of": None,
         "upper": False, "canopy": None, "rule": []}
    m = (re.search(r"facing\s+" + CRX, where_c) or re.search(CRX + r"-facing wall", where_c)
         or re.search(r"on the\s+" + CRX + r"\s+side", where_c))
    if m:
        r["facing"] = m.group(1)
        r["rule"].append(f"faces {m.group(1)} ('{m.group(0)}')")
    else:
        m = (re.search(CRX + r"\s+face", side) or re.match(r"\s*" + CRX + r"\s+(?:end|side)\b", side) or re.match(r"\s*" + CRX, side)
             or re.search(CRX, side))
        if m:
            r["facing"] = m.group(1)
            r["rule"].append(f"faces {m.group(1)} (side '{e.get('side')}')")
    txt = side + " | " + where_c
    m = re.search(CRX + r"\s+(?:part|half)\b", side)
    if m:
        r["part"] = m.group(1)
        r["rule"].append(f"the {m.group(0)}")
    m = re.match(r"\s*" + CRX + r"\s+end\b", side) or re.search(CRX + r"\s+end wall", where_c) or \
        re.search(r"(?:one|first) bay in from the\s+" + CRX, where_c)
    if m and not r["part"]:
        r["part"] = m.group(1)
        r["rule"].append(f"'{m.group(0)}': the wall furthest {m.group(1)}")
    r["open_floor"] = bool(re.search(r"open floor|covered floor|(?:end|back wall|end wall) of the walkway", where_c))
    m = re.search(CRX + r"\s+of the (?:overhead |other )?doors", where_c)
    r["of_doors"] = m.group(1) if m else None
    r["piers"] = bool(re.search(r"\bpiers?\b", where_c))
    m = re.search(CRX + r"\s+of the wing", txt)
    if m:
        r["wing_of"] = m.group(1)
        r["rule"].append(f"'{m.group(0)}'")
    m = re.search(r"end of the (?:" + CRX + r"\s+)?(?:north-south\s+)?wing", txt)
    if m and not r["part"]:
        r["part"] = m.group(1) or r["facing"]
        r["rule"].append(f"'{m.group(0)}': the wing's end")
    for rx, bname in BUILDING_ALIASES:
        if bname != self_name and re.search(rx, side) and "link" in side:
            r["near"] = bname
            r["rule"].append(f"the link toward {bname}")
            break
    if re.search(r"inner corner|inside corner|in the recess between", txt):
        r["inner_corner"] = True
        r["rule"].append("at the inner corner")
    if re.search(r"upper level|outside steel stair", txt):
        r["upper"] = True
    if re.search(r"porch", txt):
        r["canopy"] = "porch"
    elif re.search(r"canopy", txt):
        r["canopy"] = "canopy"
    r["back_wall"] = bool(re.search(r"back wall", where_c))
    # position along the wall
    f = r["facing"] or ""
    pos = None
    m = re.search(r"between the first and the second bay counted from the\s+" + CRX + r"\s+end", where_c)
    if m:
        pos = ("bay_boundary", m.group(1), 1)
    m2 = re.search(r"a third of the way from the\s+" + CRX, where_c)
    if not pos and m2:
        pos = ("frac_from", m2.group(1), 1.0 / 3.0)
    m3 = re.search(r"(?:one|first) bay in from the\s+" + CRX + r"|" + CRX + r"most bay|first bay", where_c)
    if not pos and m3:
        d = m3.group(1) or m3.group(2)
        if not d:
            m4 = re.search(r"\b" + CRX + r"\s+end\b|open\s+" + CRX + r"\s+end", where_c)
            d = (m4.group(1) or m4.group(2)) if m4 else None
        pos = ("bay_from", d, 1) if d else ("middle", None, 0.5)
    m5 = re.search(r"a little\s+" + CRX + r"(?:-" + CRX + r")?\s+of the (?:middle|camera)", where_c)
    if not pos and m5:
        pos = ("frac_toward", m5.group(1), 0.6)
    if not pos and re.search(r"\b(?:about the |the )?middle\b|\bcentre\b|middle part", where_c) and not re.search(r"end of the middle", where_c):
        pos = ("middle", None, 0.5)
    m6 = re.search(r"toward the\s+" + CRX + r"\s+end", where_c)
    if not pos and m6:
        pos = ("frac_toward", m6.group(1), 0.8)
    m7 = re.search(r"(?:base of the|corner area|corner of the)\s*" + CRX + r"[- ](?:stair tower|corner)?", where_c) or \
        re.search(CRX + r"\s+(?:stair tower|corner area)", where_c)
    if not pos and m7:
        comp = [c for c in m7.group(1).split("-") if c and c != f.split("-")[0]]
        if comp:
            pos = ("end", comp[0], None)
    m8 = re.search(r"(?:right|left)?\s*\(?" + CRX + r"\)?\s+end\b|close to the\s+" + CRX + r"|beside the\s+" + CRX + r"|at the\s+" + CRX + r"\s+corner|" + CRX + r"\s+corner\b|near the\s+" + CRX + r"\s+end|end of the\s+" + CRX, where_c)
    if not pos and m8:
        d = next(g for g in m8.groups() if g)
        comp = d.split("-")
        dd = comp[-1] if len(comp) > 1 and comp[0] == f else (comp[0] if comp[0] != f else comp[-1])
        pos = ("end", dd, None)
    m9 = re.search(r"\b" + CRX + r"\s+(?:half|part)\b", where_c)
    if not pos and m9:
        pos = ("frac_toward", m9.group(1), 0.75)
    if not pos and r["part"] and r["part"] in ("north", "south", "east", "west"):
        pos = ("part", r["part"], None)
    if not pos and re.search(r"inner corner|inside corner|recess between", where_c):
        pos = ("inner_corner", None, None)
    if re.search(r"more westerly", where_c):
        pos = ("frac_toward", "east", 0.62)
    if re.search(r"more easterly", where_c):
        pos = ("frac_toward", "east", 0.88)
    r["pos"] = pos or ("middle", None, 0.5)
    r["words_had_place"] = pos is not None
    return r


def end_of(wall: Wall, dname: str):
    """Which end of the wall lies toward compass direction dname: 'a' or 'b', or None when the wall runs across it."""
    dv = COMPASS[dname]
    proj = wall.d[0] * dv[0] + wall.d[1] * dv[1]
    if abs(proj) < 0.35:
        return None
    return "b" if proj > 0 else "a"


# ---- the build -------------------------------------------------------------------------------------------------

class Build:
    def __init__(self, truth_dir: Path, work: Path, quick=False):
        self.truth_dir, self.work = truth_dir, work
        self.truth = json.loads((truth_dir / "campus_manifest.json").read_text())
        self.plans, self.structures = building_plans(work, self.truth)
        self.notes = load_notes()
        self.mats = Materials(quick)
        self.nodes = []              # dict(name, category, collider, surface, static, building_id, mesh: Mesh or None, T, children)
        self.doors = []
        self.animations = []
        self.not_placed = []
        self.stats = {}
        self.envelopes = [{"id": p["id"], "zb": p["zb"], "regions": p["regions"]} for p in self.plans]
        self.columns = {p["id"]: [s for s in p["solid"] if re.fullmatch(r"col\d+", s.name)] for p in self.plans}

    # -- helpers -----------------------------------------------------------------------------------------------
    def buried(self, bid, x, y, z) -> bool:
        """Is (x, y, z) inside another building's storey outline (an abutting building)?"""
        for env in self.envelopes:
            if env["id"] == bid:
                continue
            for k, reg in enumerate(env["regions"]):
                if env["zb"][k] - 1e-6 <= z <= env["zb"][k + 1] + 1e-6 and reg.contains(x, y):
                    return True
        return False

    def mat(self, name, tint=None):
        if tint and any(abs(t - 1) > 1e-6 for t in tint):
            return self.mats.get(f"{name}@{tint[0]:.3f},{tint[1]:.3f},{tint[2]:.3f}")
        return self.mats.get(name)

    # -- per building ------------------------------------------------------------------------------------------
    def storeys(self, p, st):
        h, zb, floor_u = p["h"], p["zb"], p["floor_u"]
        parapet = st.get("parapet") or (D("parapet_m") if h > 6.0 else D("parapet_low_m"))
        roof_top = h - parapet
        levels = max(1, int(st.get("levels") or 1))
        if len(zb) > 2:
            b = [floor_u, zb[1] + WALL_T]
            n = max(1, levels - 1)
            step = (roof_top - b[1]) / n
            b += [b[1] + step * (i + 1) for i in range(n)]
        else:
            step = (roof_top - floor_u) / levels
            b = [floor_u + step * i for i in range(levels + 1)]
        return [(b[i], b[i + 1]) for i in range(len(b) - 1)], parapet, roof_top

    def build_building(self, p):
        name, bid = p["name"], p["id"]
        st = resolve_style(name, self.notes)
        storeys, parapet, roof_top = self.storeys(p, st)
        tint = tuple(st.get("tint") or (1, 1, 1))
        info = {"id": bid, "name": name, "style": st, "storeys": storeys, "parapet": parapet, "roof_top": roof_top,
                "windows": 0, "window_walls_counted": 0, "window_walls_default": 0, "defaults": set(), "doors_pos": 0, "doors_words": 0}
        walls_by_block = []
        perim = 0.0
        for k, reg in enumerate(p["regions"]):
            top = k == len(p["regions"]) - 1
            lo = p["floor_u"] if k == 0 else p["zb"][k] + WALL_T
            hi = p["h"] if top else p["zb"][k + 1] + WALL_T
            wk, _ = ue.wall_edges(reg.loops(), WALL_T)
            ws = []
            for w in wk:
                ws.append(Wall(w, lo, hi, perim, k, bid))
                perim += w["L"]
            walls_by_block.append(ws)
        p["walls"] = walls_by_block
        info["walls_by_block"] = walls_by_block
        return st, info

    # -- doors --------------------------------------------------------------------------------------------------
    def door_requests(self, p, st):
        """[(request)] for one building: positioned ones (truth manifest) then words ones."""
        reqs = []
        for d in p["man"]["doors"]:
            kind_e = {"kind": d["kind"], "leaves": "", "where": ""}
            u = door_units(kind_e)
            u["units"] = 1
            if u["style"] == "overhead":
                u["style"] = "solid"
            reqs.append({"from": "position", "name": d["name"], "e": d["e"], "n": d["n"], "normal": (d["normal_e"], d["normal_n"]),
                         "width": d["width_m"], "height": d["height_m"], "units": u, "source": d["source"], "words": d["kind"],
                         "canopy": None})
        for i, e in enumerate(p["man"]["entrances_noted"]):
            fc = re.match(r"\s*" + CRX, (e.get("side") or "").lower())
            reqs.append({"from": "words", "name": f"sv{i:02d}_{(fc.group(1) if fc else 'x').replace('-', '')}", "entrance": e, "units": door_units(e), "rules": words_rules(e, p["name"]),
                         "source": f"{e['source_file']}: {e['side']} | {e['where']} | {e['kind']}"})
        return reqs

    def place_doors(self, p, st, info):
        ground = p["walls"][0]
        placed = []
        for rq in self.door_requests(p, st):
            if rq["from"] == "position":
                best = None
                for w in ground:
                    dist, s, L = ue.seg_dist(w.a, w.b, (rq["e"], rq["n"]))
                    if dist < 0.01 and (w.n_out[0] * rq["normal"][0] + w.n_out[1] * rq["normal"][1]) > 0.9:
                        best = (w, s)
                if not best:
                    self.not_placed.append({"building_id": p["id"], "name": rq["name"], "reason": "no ground-floor wall at the truth layer's door position"})
                    continue
                w, s = best
                opening = dict(s0=s - rq["width"] / 2, s1=s + rq["width"] / 2, z0=p["floor_u"], z1=p["floor_u"] + rq["height"])
                dr = self.make_door_record(p, w, opening, rq, st, approximate=True, unit_index=None)
                placed.append(dr)
                info["doors_pos"] += 1
                continue
            e, u, r = rq["entrance"], rq["units"], rq["rules"]
            if not u["is_door"]:
                self.not_placed.append({"building_id": p["id"], "name": f"{e['side']} | {e['where']}", "reason": u["why_not"]})
                continue
            res = self.place_from_words(p, st, rq, placed)
            if isinstance(res, str):
                self.not_placed.append({"building_id": p["id"], "name": f"{e['side']} | {e['where']}", "reason": res})
                continue
            for dr in res:
                placed.append(dr)
                info["doors_words"] += 1
        return placed

    def unit_size(self, u):
        if u["style"] == "overhead":
            return D("overhead_w_m"), D("overhead_h_m")
        w = D("door_double_w_m") if u["leaves"] == 2 else D("door_single_w_m")
        w += u["sidelights"] * D("door_sidelight_m")
        h = D("door_h_m") + (D("door_transom_m") if u["transom"] else 0.0)
        return w + 2 * D("frame_w_m"), h + D("frame_w_m")

    def place_from_words(self, p, st, rq, placed):
        """Put one Street View entrance on the measured wall its words describe. Returns [door record] or a reason."""
        e, u, r = rq["entrance"], rq["units"], rq["rules"]
        if not r["facing"]:
            return "the words name no side of the building"
        fv = COMPASS[r["facing"]]
        cos_lim = 0.80 if "-" not in r["facing"] else 0.60
        uw, uh = self.unit_size(u)
        total = u["units"] * uw + (u["units"] - 1) * D("door_gap_m")
        sill = p["floor_u"]
        if r["upper"]:
            storeys, _, _ = self.storeys(p, st)
            sill = storeys[1][0] if len(storeys) > 1 else sill
        if sill + uh + 0.15 > p["h"] - ROOF_T:
            return "the building is too low for this door under its roof"
        walls = p["walls"][0] if not r["upper"] else [w for blk in p["walls"] for w in blk if w.z0 <= sill + 0.01 and w.z1 >= sill + uh + 0.1]
        opens = [[(q["e"], q["n"]) for q in o["outline"]] for o in p["man"]["open_ground_floor"]]
        cands = []
        for w in walls:
            if w.n_out[0] * fv[0] + w.n_out[1] * fv[1] < cos_lim or w.inner is None:
                continue
            lo, hi = max(0.0, w.inner[0]) + 0.15, min(w.L, w.inner[1]) - 0.15
            if hi - lo < total:
                continue
            mx, my = w.mid()
            ox, oy = mx + 0.2 * w.n_out[0], my + 0.2 * w.n_out[1]
            if self.buried(p["id"], ox, oy, sill + 1.0):
                continue
            if r.get("open_floor") and opens and not any(ue.point_in_ring(ox, oy, o) for o in opens):
                continue
            cands.append(w)
        if not cands and r.get("open_floor"):
            r = dict(r, open_floor=False)
            rq = dict(rq, rules=r)
            return self.place_from_words(p, st, rq, placed)
        if not cands:
            return f"no plain wall facing {r['facing']} long enough for {total:.2f} m of door"
        chosen, why = None, ""
        if r["near"]:
            other = next(q for q in self.plans if q["name"] == r["near"])
            oring = other["regions"][-1].loops()[0]

            def dist_to(w):
                mx, my = w.mid()
                return min(ue.seg_dist(oring[i], oring[(i + 1) % len(oring)], (mx, my))[0] for i in range(len(oring)))
            chosen = min(cands, key=dist_to)
            why = f"the {r['facing']}-facing wall nearest {r['near']}"
        elif r["wing_of"]:
            allw = [w for w in p["walls"][0] if w.n_out[0] * fv[0] + w.n_out[1] * fv[1] >= cos_lim]
            wing = max(allw, key=lambda w: w.mid()[0] * fv[0] + w.mid()[1] * fv[1])
            dv = COMPASS[r["wing_of"]]
            wm = wing.mid()
            side_c = [w for w in cands if w is not wing and ((w.mid()[0] - wm[0]) * dv[0] + (w.mid()[1] - wm[1]) * dv[1]) > 0]
            if side_c:                       # the bar's side: the walls least far out in the facing direction
                pf = [w.mid()[0] * fv[0] + w.mid()[1] * fv[1] for w in side_c]
                side_c = [w for w, q in zip(side_c, pf) if q <= min(pf) + 6.0]
            if r["inner_corner"]:
                rc = [w for w in side_c if w.L >= 4.0 and (self.reflex_end(p, w, "a") or self.reflex_end(p, w, "b"))]
                if rc:
                    chosen = min(rc, key=lambda w: (w.mid()[0] - wm[0]) * dv[0] + (w.mid()[1] - wm[1]) * dv[1])
                    why = f"the {r['facing']}-facing wall {r['wing_of']} of the wing nearest it with an inner corner"
            if side_c and chosen is None:
                chosen = max(side_c, key=lambda w: w.L)
                why = f"the longest {r['facing']}-facing wall {r['wing_of']} of the wing"
        elif r["part"] and r["part"] in COMPASS:
            dv = COMPASS[r["part"]]
            proj = [w.mid()[0] * dv[0] + w.mid()[1] * dv[1] for w in cands]
            if max(proj) - min(proj) > 2.0:
                chosen = cands[int(np.argmax(proj))]
                why = f"the {r['facing']}-facing wall furthest {r['part']}"
        elif "-" in r["facing"]:
            dv = COMPASS[r["facing"]]
            chosen = max(cands, key=lambda w: w.mid()[0] * dv[0] + w.mid()[1] * dv[1])
            why = f"the wall furthest {r['facing']} that faces that way"
        if chosen is None:
            chosen = max(cands, key=lambda w: w.L)
            why = f"the longest {r['facing']}-facing wall ({chosen.L:.1f} m)"
        w = chosen
        if r.get("open_floor"):
            why += " beside the open floor"
        lo, hi = max(0.0, w.inner[0]) + 0.15, min(w.L, w.inner[1]) - 0.15
        plat = self.platform_at(w)
        if plat and r.get("back_wall") and plat[1] - plat[0] > total + 0.3:
            lo, hi = max(lo, plat[0] + 0.15), min(hi, plat[1] - 0.15)
            why += "; 'the back wall': the stretch behind the generator's loading platform"
        kind, dname, val = r["pos"]
        off = D("door_end_offset_m")
        bay = self.bay_width(p, st, w)
        cols = self.column_lines(p, w)
        how = ""
        s = None

        def from_end(end, dist):
            return lo + dist if end == "a" else hi - dist
        if r.get("of_doors"):
            mine = [q for q in placed if q["wall"] is w]
            end = end_of(w, r["of_doors"])
            if mine and end:
                edge = max(q["s1"] for q in mine) if end == "b" else min(q["s0"] for q in mine)
                s = edge + (D("door_gap_m") + total / 2) * (1 if end == "b" else -1)
                how = f"next to the doors already placed, on their {r['of_doors']} side"
        if s is None and kind == "middle":
            s = (lo + hi) / 2
            how = "the middle of the wall" if r["words_had_place"] else "the words give no place along the wall: its middle (default)"
        elif s is None and kind in ("end", "part", "frac_toward", "frac_from", "bay_from", "bay_boundary"):
            end = end_of(w, dname) if dname else None
            if end is None:
                s = (lo + hi) / 2
                how = f"'{dname}' runs across this wall: its middle"
            elif kind in ("bay_from",) or (kind == "end" and r.get("piers")):
                k = int(val or 1)
                inside = sorted(c for c in cols if lo <= c <= hi)
                if len(inside) >= k + 1:
                    seq = inside if end == "a" else inside[::-1]
                    s = (seq[k - 1] + seq[k]) / 2
                    how = f"bay {k} from the {dname} end, between the generator's piers"
                else:
                    s = from_end(end, bay * (k - 0.5) + D("end_margin_m"))
                    how = f"bay {k} from the {dname} end (bay {bay:.2f} m)"
            elif kind == "end":
                s = from_end(end, uw + off + total / 2)
                how = f"the {dname} end: {uw:.2f} m (one door width) + {off} m from the corner to the near jamb"
            elif kind == "part":
                s = from_end(end, (hi - lo) * 0.25)
                how = f"the {dname} part of the wall (a quarter in from its {dname} end)"
            elif kind == "frac_toward":
                s = lo + (hi - lo) * (val if end == "b" else 1 - val)
                how = f"{val:.2f} of the way toward the {dname} end"
            elif kind == "frac_from":
                s = from_end(end, (hi - lo) * val)
                how = f"a third of the way from the {dname} end"
            else:
                inside = sorted(c for c in cols if lo <= c <= hi)
                k = int(val or 1)
                s = from_end(end, bay * k + D("end_margin_m"))
                how = f"the pier {k} bay from the {dname} end (bay {bay:.2f} m)"
        if s is None:
            s = (lo + hi) / 2
            how = "the middle of the wall"
        if r["inner_corner"] or kind == "inner_corner":
            ends = [endp for endp in ("a", "b") if self.reflex_end(p, w, endp)]
            if ends:
                endp = ends[0]
                if len(ends) == 2 and r["wing_of"]:
                    opp = {"west": "east", "east": "west", "north": "south", "south": "north"}[r["wing_of"]]
                    endp = end_of(w, opp) or endp
                s = lo + uw + off + total / 2 if endp == "a" else hi - uw - off - total / 2
                how = "at the inner corner of the wall: one door width + 0.3 m from it"
        want = s
        # the same door as one placed from a written position?
        for q in placed:
            if q["from"] != "position":
                continue
            same_tag = len(q["name"]) <= 4 and re.search(r"\b" + re.escape(q["name"]) + r"\b", (e.get("kind", "") + " " + e.get("where", "")))
            near = q["wall"] is w and math.dist(self.at(w, s), self.at(w, q["s"])) < 6.0
            if same_tag or near:
                q["source"] += f" | the same door in the Street View notes: {rq['source']}"
                if u["style"] in ("glass", "vision") and q["units"]["style"] == "solid":
                    q["units"] = dict(q["units"], style=u["style"])
                    q["placement"] += f"; look from the Street View words ({u['style']})"
                return f"the same door as '{q['name']}' (placed from the details file's position; " + ("its sign is in the words)" if same_tag else "within 6 m on the same wall)")
        # fit on the plain wall, clear of the doors already there: the free spot nearest the wanted one
        free = [(lo + total / 2, hi - total / 2)]
        for q in placed:
            if q["wall"] is not w:
                continue
            b0, b1 = q["s0"] - D("door_gap_m") - total / 2, q["s1"] + D("door_gap_m") + total / 2
            nxt = []
            for f0, f1 in free:
                if b1 <= f0 or b0 >= f1:
                    nxt.append((f0, f1))
                    continue
                if b0 > f0:
                    nxt.append((f0, b0))
                if b1 < f1:
                    nxt.append((b1, f1))
            free = nxt
        # stretches of wall that abut another building are not free either
        ss = np.arange(lo, hi + 1e-9, 0.25)
        bur = [self.buried(p["id"], *(np.array(self.at(w, x_)) + 0.3 * np.array(w.n_out)), sill + 1.0) for x_ in ss]
        for x_, bb in zip(ss, bur):
            if not bb:
                continue
            b0, b1 = x_ - 0.25 - total / 2, x_ + 0.25 + total / 2
            nxt = []
            for f0, f1 in free:
                if b1 <= f0 or b0 >= f1:
                    nxt.append((f0, f1))
                    continue
                if b0 > f0:
                    nxt.append((f0, b0))
                if b1 < f1:
                    nxt.append((b1, f1))
            free = nxt
        free = [f for f in free if f[1] >= f[0] - 1e-9]
        if not free:
            return "no room left on the wall beside the other doors"
        s = min((min(max(want, f0), f1) for f0, f1 in free), key=lambda x: abs(x - want))
        plat = self.platform_at(w)
        extra = ""
        if plat and plat[0] - 0.05 <= s <= plat[1] + 0.05 and plat[2] > sill + 0.3:
            sill = plat[2]
            extra = "; sill on the generator's loading platform"
        out = []
        x0 = s - total / 2
        for k in range(u["units"]):
            s0 = x0 + k * (uw + D("door_gap_m"))
            opening = dict(s0=s0, s1=s0 + uw, z0=sill, z1=sill + uh)
            rq2 = dict(rq, placement=f"{why}; {how}" + (f"; moved {abs(s - want):.2f} m to fit" if abs(s - want) > 0.01 else "") + extra,
                       shift=abs(s - want))
            out.append(self.make_door_record(p, w, opening, rq2, st, approximate=True, unit_index=(k if u["units"] > 1 else None)))
        return out

    def column_lines(self, p, w):
        """Along-wall positions of the generator's columns and piers standing within 9 m of this wall."""
        out = []
        for c in self.columns.get(p["id"], []):
            rel = (c.T[0, 3] - w.a[0], c.T[1, 3] - w.a[1])
            s_c = rel[0] * w.d[0] + rel[1] * w.d[1]
            out_d = rel[0] * w.n_out[0] + rel[1] * w.n_out[1]
            if -9.0 < out_d < 9.0 and 0.0 <= s_c <= w.L:
                out.append(s_c)
        return sorted(out)

    def platform_at(self, w):
        """A generator platform standing against this wall: (s_lo, s_hi, top_u) or None."""
        for sh in self.structures:
            if not sh.name.startswith("plat") or sh.geom["type"] != "box":
                continue
            (cx, cy, cz), (sx, sy, sz) = sh.T[:3, 3], sh.geom["size"]
            corners = [(cx + a * sx / 2, cy + b * sy / 2) for a in (-1, 1) for b in (-1, 1)]
            outs = [(q[0] - w.a[0]) * w.n_out[0] + (q[1] - w.a[1]) * w.n_out[1] for q in corners]
            ss = [(q[0] - w.a[0]) * w.d[0] + (q[1] - w.a[1]) * w.d[1] for q in corners]
            if min(outs) < 0.6 and max(outs) > 0.3 and max(ss) > 0 and min(ss) < w.L:
                return (max(0.0, min(ss)), min(w.L, max(ss)), cz + sz / 2)
        return None

    def at(self, w, s):
        return (w.a[0] + w.d[0] * s, w.a[1] + w.d[1] * s)

    def reflex_end(self, p, w, endp):
        """Is the outline corner at this end of the wall an inner (reflex) corner?"""
        walls = p["walls"][0]
        if endp == "a":
            prev = next((q for q in walls if q.w["loop"] == w.w["loop"] and math.dist(q.b, w.a) < 1e-6), None)
            if prev is None:
                return False
            return ue._cross(prev.a, w.a, w.b) < -1e-9
        nxt = next((q for q in walls if q.w["loop"] == w.w["loop"] and math.dist(q.a, w.b) < 1e-6), None)
        if nxt is None:
            return False
        return ue._cross(w.a, w.b, nxt.b) < -1e-9

    def bay_width(self, p, st, w):
        sd = (st.get("sides") or {}).get(w.side, {})
        spec = sd.get("ground") or sd.get("win") or st.get("ground") or st.get("win") or {}
        return float(spec.get("bay") or D("bay_m")) if isinstance(spec, dict) else D("bay_m")

    def make_door_record(self, p, w, opening, rq, st, approximate, unit_index):
        u = rq["units"]
        slug = re.sub(r"[^a-z0-9]+", "_", rq["name"].lower()).strip("_")
        did = f"door_{p['id']}_{slug}" + (f"_{'abcd'[unit_index]}" if unit_index is not None else "")
        s = (opening["s0"] + opening["s1"]) / 2
        canopy = rq.get("rules", {}).get("canopy") if rq["from"] == "words" else None
        return {"id": did, "building_id": p["id"], "wall": w, "s": s, "s0": opening["s0"], "s1": opening["s1"],
                "z0": opening["z0"], "z1": opening["z1"], "units": u, "from": rq["from"], "name": rq["name"],
                "source": rq["source"], "placement": rq.get("placement", "the truth layer's opening (position from the details file)"),
                "shift": rq.get("shift", 0.0), "approximate": approximate, "canopy": canopy, "frame": st.get("frame", "dark")}

    # -- windows ------------------------------------------------------------------------------------------------
    def layout_wall(self, p, st, info, w: Wall, storeys, roof_top, door_list):
        """Holes (windows) and material zones for one wall piece."""
        L = w.L
        if w.inner is None or L < 1.2:
            return
        side = w.side
        sd = (st.get("sides") or {}).get(side, {})
        mx, my = w.mid()
        survey = (st.get("survey") or {}).get(side, {})
        margin = D("end_margin_m")
        # columns standing in front of this wall: their along-wall positions are bay lines
        col_s = []
        for c in self.columns.get(p["id"], []):
            cx, cy = c.T[0, 3], c.T[1, 3]
            rel = (cx - w.a[0], cy - w.a[1])
            s_c = rel[0] * w.d[0] + rel[1] * w.d[1]
            out_d = rel[0] * w.n_out[0] + rel[1] * w.n_out[1]
            if -9.0 < out_d < 9.0 and 0.0 <= s_c <= L:
                col_s.append(s_c)
        col_s = sorted(col_s)
        doors_here = list(w.doors)
        for si, (zs, ze) in enumerate(storeys):
            if ze <= w.z0 + 0.3 or zs >= w.z1 - 0.3:
                continue
            spec = dict(wall_spec(st, side, si))
            kind = spec.get("kind", "punched")
            if kind == "none":
                continue
            zlo, zhi = max(zs, w.z0), min(ze, w.z1, roof_top - 0.05)
            if zhi - zlo < 1.2:
                continue
            # how many bays: a count from the notes, else the generator's columns, else the default width
            sb = survey.get("bays", {})
            cnt = sb.get(si) or (sb.get("upper") if si > 0 else None) or sb.get("all")
            count, at_least = None, 0
            if cnt:
                if cnt[1]:
                    count = cnt[0]
                else:
                    at_least = cnt[0]
            if spec.get("count"):
                count = spec["count"]
            bay_default = float(spec.get("bay") or D("bay_m"))
            use_lo, use_hi = max(0.0, w.inner[0]) + margin, min(L, w.inner[1]) - margin
            if use_hi - use_lo < 1.0:
                continue
            if count:
                n = int(count)
                edges = list(np.linspace(use_lo, use_hi, n + 1))
                src = "count"
            elif len(col_s) >= 2 and kind not in ("garage",):
                inside = [c for c in col_s if use_lo - 0.5 <= c <= use_hi + 0.5]
                edges = sorted(set([use_lo] + inside + [use_hi]))
                edges = [e for i, e in enumerate(edges) if i == 0 or e - edges[i - 1] > 1.0]
                fill = []
                for e0, e1 in zip(edges[:-1], edges[1:]):
                    k = max(1, int(round((e1 - e0) / bay_default))) if e1 - e0 > 1.5 * bay_default else 1
                    fill += list(np.linspace(e0, e1, k + 1))[:-1]
                edges = fill + [edges[-1]]
                n = len(edges) - 1
                src = "columns"
            else:
                n = max(1, int(round((use_hi - use_lo) / bay_default)))
                src = "default"
                if at_least and n < at_least and (use_hi - use_lo) / at_least >= 1.2:
                    n = at_least
                    src = "count"                   # "about N in view": at least N bays
                edges = list(np.linspace(use_lo, use_hi, n + 1))
            if src == "count":
                info["window_walls_counted"] += 1
            elif src == "default":
                info["window_walls_default"] += 1
                info["defaults"].add(f"bay {bay_default:.2f} m")
            self.place_windows(p, st, info, w, si, zs, ze, zlo, zhi, spec, edges, doors_here)

    def place_windows(self, p, st, info, w, si, zs, ze, zlo, zhi, spec, edges, doors_here):
        kind = spec.get("kind", "punched")
        glass = "glass_dark"
        recess = D("window_recess_m")
        frame = st.get("frame", "dark")

        def blocked(s0, s1, z0, z1):
            for d in doors_here:
                if s1 > d["s0"] - 0.4 and s0 < d["s1"] + 0.4 and z0 < d["z1"] + 0.6 + (1.2 if d["canopy"] else 0):
                    return True
            for s in (s0, (s0 + s1) / 2, s1):
                x, y = self.at(w, s)
                if self.buried(p["id"], x + 0.25 * w.n_out[0], y + 0.25 * w.n_out[1], (z0 + z1) / 2):
                    return True
            return False

        def add(s0, s1, z0, z1, panes=(1, 1), mat=glass, surround=None, sill=True, spandrels=None, fins=False):
            if s1 - s0 < 0.25 or z1 - z0 < 0.25 or blocked(s0, s1, z0, z1):
                return False
            w.holes.append(dict(s0=s0, s1=s1, z0=z0, z1=z1, panes=panes, mat=mat, depth=recess, frame=frame,
                                surround=surround, sill=sill, spandrels=spandrels or [], fins=fins))
            info["windows"] += 1
            return True

        sill_h = float(spec.get("sill", D("sill_above_floor_m")))
        if kind == "punched":
            ww, wh = float(spec.get("w", D("window_w_m"))), float(spec.get("h", D("window_h_m")))
            z0 = zs + sill_h
            z1 = min(z0 + wh, zhi - 0.3)
            if z0 < zlo + 0.2:
                z0 = zlo + 0.2
            for i in range(len(edges) - 1):
                c, bw = (edges[i] + edges[i + 1]) / 2, edges[i + 1] - edges[i]
                if spec.get("pair"):
                    ww2 = min(ww, bw * 0.32)
                    for cc in (c - ww2 * 0.62, c + ww2 * 0.62):
                        add(cc - ww2 / 2, cc + ww2 / 2, z0, z1, (1, 1), surround=spec.get("surround"))
                else:
                    w_ = min(ww, bw * 0.7)
                    add(c - w_ / 2, c + w_ / 2, z0, z1, (int(spec.get("lights", 2)) if w_ > 1.1 else 1, 1), surround=spec.get("surround"))
        elif kind == "ribbon":
            h = float(spec.get("h", 1.4))
            z0 = max(zs + sill_h, zlo + 0.2)
            z1 = min(z0 + h, zhi - 0.3)
            pane = float(spec.get("pane", 1.5))
            if spec.get("piers"):                          # groups between light piers at the bay lines
                for i in range(len(edges) - 1):
                    s0, s1 = edges[i] + 0.25, edges[i + 1] - 0.25
                    if s1 - s0 > 0.8:
                        add(s0, s1, z0, z1, (max(1, int(round((s1 - s0) / pane))), 1))
                    w.zones.append((edges[i] - 0.25, edges[i] + 0.25, z0 - 0.15, z1 + 0.15, spec["piers"]))
                w.zones.append((edges[-1] - 0.25, edges[-1] + 0.25, z0 - 0.15, z1 + 0.15, spec["piers"]))
            else:
                s0, s1 = edges[0], edges[-1]
                # split the band where doors block it
                cuts = sorted([(d["s0"] - 0.4, d["s1"] + 0.4) for d in doors_here if z0 < d["z1"] + 0.6])
                segs, cur = [], s0
                for c0, c1 in cuts:
                    if c1 <= cur or c0 >= s1:
                        continue
                    if c0 > cur:
                        segs.append((cur, c0))
                    cur = max(cur, c1)
                if cur < s1:
                    segs.append((cur, s1))
                for a0, a1 in segs:
                    # break very long bands every ~12 m with a pier so one hole is not a whole wall
                    nseg = max(1, int(math.ceil((a1 - a0) / 12.0)))
                    bnd = np.linspace(a0, a1, nseg + 1)
                    for j in range(nseg):
                        b0, b1 = bnd[j] + (0.15 if j else 0), bnd[j + 1] - (0.15 if j < nseg - 1 else 0)
                        add(b0, b1, z0, z1, (max(1, int(round((b1 - b0) / pane))), 1), fins=spec.get("fins", False))
        elif kind == "strip":                           # tall narrow strips through every storey above the ground
            pass                                         # handled per wall once, in strip_wall (below)
        elif kind == "strip1":                          # narrow tall windows in one storey, one per bay
            ww, wh = float(spec.get("w", 0.45)), float(spec.get("h", 2.0))
            z0 = zs + sill_h
            z1 = min(z0 + wh, zhi - 0.3)
            for i in range(len(edges) - 1):
                c = (edges[i] + edges[i + 1]) / 2
                add(c - ww / 2, c + ww / 2, z0, z1, (1, 2))
                w.zones.append((edges[i] - 0.12, edges[i] + 0.12, zlo, zhi, "stone_pale"))
            w.zones.append((edges[-1] - 0.12, edges[-1] + 0.12, zlo, zhi, "stone_pale"))
        elif kind == "group":
            n, ww, wh = int(spec.get("n", 3)), float(spec.get("w", 0.8)), float(spec.get("h", 1.6))
            gap = 0.25
            z0 = zs + sill_h
            z1 = min(z0 + wh, zhi - 0.3)
            gw = n * ww + (n - 1) * gap
            for i in range(len(edges) - 1):
                c, bw = (edges[i] + edges[i + 1]) / 2, edges[i + 1] - edges[i]
                if bw < gw + 0.6:
                    continue
                if blocked(c - gw / 2 - 0.2, c + gw / 2 + 0.2, z0, z1):
                    continue
                ok = False
                for j in range(n):
                    s0 = c - gw / 2 + j * (ww + gap)
                    ok |= add(s0, s0 + ww, z0, z1, (1, 2))
                if ok and spec.get("surround"):
                    w.zones.append((c - gw / 2 - 0.2, c + gw / 2 + 0.2, z0 - 0.2, z1 + 0.2, spec["surround"]))
        elif kind == "storefront":
            z0 = zs + 0.45
            z1 = min(zs + 0.45 + 2.6, zhi - 0.35)
            for i in range(len(edges) - 1):
                s0, s1 = edges[i] + 0.35, edges[i + 1] - 0.35
                add(s0, s1, z0, z1, (int(spec.get("lights", 3)), 1), sill=False)
        elif kind == "garage":
            z0 = zs + (0.0 if si == 0 else 1.0) + 0.05
            z1 = ze - (0.95 if si < len(self.storeys(p, st)[0]) - 1 else 0.3)
            if si == 0:
                z0 = max(zlo + 0.15, zs + 0.15)
            pier = 0.9
            for i in range(len(edges) - 1):
                s0, s1 = edges[i] + pier / 2, edges[i + 1] - pier / 2
                add(s0, s1, z0, z1, (1, 1), mat=("screen_mesh" if si != 1 else "deck_shadow"), sill=False)
        elif kind == "pierstrip":                       # SULB north: brick pier strips, a window strip each side
            pass                                         # per wall, in pier_wall

    def strip_wall(self, p, st, info, w, storeys, roof_top, door_list, spec):
        """Tall narrow window strips running through the upper storeys (Anderson, SULB south), one per bay, with
        pale spandrel panels at the floor lines inside the recess."""
        ups = [(zs, ze) for i, (zs, ze) in enumerate(storeys) if i >= 1 or len(storeys) == 1]
        ups = [(max(zs, w.z0), min(ze, w.z1)) for zs, ze in ups if ze > w.z0 + 0.5 and zs < w.z1 - 0.5]
        if not ups:
            return
        z0 = ups[0][0] + 0.8
        z1 = min(ups[-1][1] - 0.5, roof_top - 0.3)
        if z1 - z0 < 1.0:
            return
        L = w.L
        margin = D("end_margin_m")
        use_lo, use_hi = max(0.0, w.inner[0]) + margin, min(L, w.inner[1]) - margin
        bay = float(spec.get("bay") or D("bay_m"))
        survey = (st.get("survey") or {}).get(w.side, {})
        cnt = survey.get("bays", {}).get(1) or survey.get("bays", {}).get("upper") or survey.get("bays", {}).get("all")
        count = cnt[0] if cnt and cnt[1] else None
        n = int(count) if count else max(1, int(round((use_hi - use_lo) / bay)), cnt[0] if cnt else 0)
        if count:
            info["window_walls_counted"] += 1
        else:
            info["window_walls_default"] += 1
            info["defaults"].add(f"strip bay {bay:.2f} m")
        edges = np.linspace(use_lo, use_hi, n + 1)
        ww = float(spec.get("w", 0.9))
        spand = [(zs - 0.45, zs + 0.35) for zs, _ in ups[1:]]
        for i in range(n):
            c = (edges[i] + edges[i + 1]) / 2
            s0, s1 = c - ww / 2, c + ww / 2
            if any(self.buried(p["id"], *(np.array(self.at(w, s)) + 0.25 * np.array(w.n_out)), (z0 + z1) / 2) for s in (s0, s1)):
                continue
            w.holes.append(dict(s0=s0, s1=s1, z0=z0, z1=z1, panes=(1, len(ups)), mat="glass_dark", depth=D("window_recess_m"),
                                frame=st.get("frame", "dark"), surround=None, sill=True,
                                spandrels=[(a, b, spec.get("spandrel", "precast_pale")) for a, b in spand], fins=False))
            info["windows"] += 1

    def pier_wall(self, p, st, info, w, storeys, roof_top, spec, panel):
        """SULB north: brick pier strips at the bay lines (the generator's piers), a dark window strip on each side
        of each pier through the upper storeys, exposed-aggregate panels between."""
        ups = [(max(zs, w.z0), min(ze, w.z1)) for i, (zs, ze) in enumerate(storeys) if i >= 1 and ze > w.z0 + 0.5 and zs < w.z1 - 0.5]
        if not ups:
            return
        z0 = ups[0][0] + 0.6
        z1 = min(ups[-1][1] - 0.6, roof_top - 0.3)
        L = w.L
        col_s = []
        for c in self.columns.get(p["id"], []):
            rel = (c.T[0, 3] - w.a[0], c.T[1, 3] - w.a[1])
            s_c = rel[0] * w.d[0] + rel[1] * w.d[1]
            out_d = rel[0] * w.n_out[0] + rel[1] * w.n_out[1]
            if -1.0 < out_d < 2.0 and 0.0 <= s_c <= L:
                col_s.append(s_c)
        lo, hi = max(0.0, w.inner[0]), min(L, w.inner[1])
        if len(col_s) < 2:
            n = max(1, int(round((hi - lo) / 10.0)))
            col_s = list(np.linspace(lo + 0.6, hi - 0.6, n + 1))
            info["defaults"].add("pier bays 10 m")
        else:
            info["window_walls_counted"] += 1
        pw, ww = float(spec.get("pier", 1.4)), float(spec.get("w", 0.7))
        w.zones.append((lo, hi, ups[0][0], z1 + 0.3, panel))
        for c in sorted(col_s):
            c = min(max(c, lo + pw / 2), hi - pw / 2)
            w.zones.append((c - pw / 2, c + pw / 2, ups[0][0] - 0.01, min(w.z1, roof_top + 0.5), w_material_base(st, w)))
            for s0 in (c - pw / 2 - ww, c + pw / 2):
                if s0 < lo + 0.2 or s0 + ww > hi - 0.2:
                    continue
                w.holes.append(dict(s0=s0, s1=s0 + ww, z0=z0, z1=z1, panes=(1, len(ups)), mat="glass_dark", depth=D("window_recess_m"),
                                    frame=st.get("frame", "dark"), surround=None, sill=False,
                                    spandrels=[(zs - 0.4, zs + 0.3, "precast_pale") for zs, _ in ups[1:]], fins=False))
                info["windows"] += 1

    # -- meshing a wall ------------------------------------------------------------------------------------------
    def mesh_wall(self, p, st, w: Wall, storeys, roof_top, parapet, tint, shell: Mesh, trim: Mesh):
        L, z0, z1 = w.L, w.z0, w.z1
        if w.inner is None:                       # a wall too short for a clean offset: a plain prism (exporter's)
            t = ue.TriList()
            t.prism(w.w["plan"], z0, z1)
            sp = t.soup()
            for P_ in sp.P:
                n = np.cross(P_[1] - P_[0], P_[2] - P_[0])
                n = n / (np.linalg.norm(n) + 1e-12)
                shell.tri(self.mat(st["wall"], tint), P_, n, ((0, 0), (0, 0), (0, 0)))
            return
        top_wall = abs(z1 - p["h"]) < 1e-6
        coping_h = float(st.get("edge", {}).get("h", D("coping_m")))
        edge_mat = st.get("edge", {}).get("mat", "stone_pale")
        bands = []
        if top_wall:
            bands.append((p["h"] - coping_h, p["h"], edge_mat))
        for bname, bmat, bh in st.get("bands", []):
            if bname == "floors":
                for zs, _ in storeys[1:]:
                    bands.append((zs - bh / 2, zs + bh / 2, bmat))
            elif bname == "floor1" and len(storeys) > 2:
                zs = storeys[2][0]
                bands.append((zs - bh / 2, zs + bh / 2, bmat))
            elif bname == "parapet" and top_wall:
                bands.append((roof_top - 0.2, p["h"] - coping_h, bmat))
            elif bname == "base":
                bands.append((p["floor_u"] - 0.2, p["floor_u"] + bh, bmat))
            elif bname == "sills":
                for zs, _ in storeys[1:]:
                    bands.append((zs + D("sill_above_floor_m") - bh, zs + D("sill_above_floor_m"), bmat))
        # breakpoints (doors clipped to this piece: a tall door may run on into the piece above)
        dcl = []
        for d in w.doors:
            a_, b_ = max(d["z0"], z0), min(d["z1"], z1)
            if b_ - a_ > 1e-6:
                dcl.append(dict(s0=d["s0"], s1=d["s1"], z0=a_, z1=b_, head=d["z1"] <= z1 + 1e-6))
        holes = w.holes + dcl
        zcuts = {z0, z1}
        scuts = {0.0, L}
        for h_ in holes:
            zcuts |= {h_["z0"], h_["z1"]}
            scuts |= {h_["s0"], h_["s1"]}
        for b0, b1, _ in bands:
            zcuts |= {min(max(b0, z0), z1), min(max(b1, z0), z1)}
        for zz in st.get("zones", []) + ((st.get("sides") or {}).get(w.side, {}).get("zones") or []):
            if zz[0] in ("below", "above"):
                zcuts.add(min(max(zz[1], z0), z1))
        for zs, ze in storeys:
            zcuts |= {min(max(zs, z0), z1)}
        for zn in w.zones:
            scuts |= {min(max(zn[0], 0.0), L), min(max(zn[1], 0.0), L)}
            zcuts |= {min(max(zn[2], z0), z1), min(max(zn[3], z0), z1)}
        zs_sorted = sorted(zcuts)
        ss_sorted = sorted(scuts)
        n_out3 = v3((w.n_out[0], w.n_out[1], 0.0))
        uvp = self.uv_params(p, st, w, storeys)

        def mat_at(s, z):
            for zn in reversed(w.zones):
                if zn[0] <= s <= zn[1] and zn[2] <= z <= zn[3]:
                    return zn[4]
            for b0, b1, bm in bands:
                if b0 <= z <= b1:
                    return bm
            si = max([i for i, (a, _) in enumerate(storeys) if a <= z + 1e-6] or [0])
            return wall_material(st, w.side, si, z)

        for za, zb_ in zip(zs_sorted[:-1], zs_sorted[1:]):
            if zb_ - za < 1e-6:
                continue
            zm = (za + zb_) / 2
            run = None
            for sa, sb in zip(ss_sorted[:-1], ss_sorted[1:]):
                if sb - sa < 1e-6:
                    continue
                sm = (sa + sb) / 2
                if any(h_["s0"] <= sm <= h_["s1"] and h_["z0"] <= zm <= h_["z1"] for h_ in holes):
                    if run:
                        self.emit_face(shell, w, run, za, zb_, n_out3, uvp, tint)
                    run = None
                    continue
                m = mat_at(sm, zm)
                if run and run[2] == m:
                    run = (run[0], sb, m)
                else:
                    if run:
                        self.emit_face(shell, w, run, za, zb_, n_out3, uvp, tint)
                    run = (sa, sb, m)
            if run:
                self.emit_face(shell, w, run, za, zb_, n_out3, uvp, tint)

        # inner face (holes only where doors go through); above the roof membrane it is the parapet's back
        sa, sb = w.inner
        T = WALL_T
        n_in3 = -n_out3
        izc = sorted({z0, z1} | {d["z1"] for d in dcl} | {d["z0"] for d in dcl} | ({roof_top} if top_wall and z0 < roof_top < z1 else set()))
        iss = sorted({sa, sb} | {d["s0"] for d in dcl} | {d["s1"] for d in dcl})
        for za, zb_ in zip(izc[:-1], izc[1:]):
            zm = (za + zb_) / 2
            for s_a, s_b in zip(iss[:-1], iss[1:]):
                sm = (s_a + s_b) / 2
                if any(d["s0"] <= sm <= d["s1"] and d["z0"] <= zm <= d["z1"] for d in dcl):
                    continue
                parapet_back = top_wall and za >= roof_top - 1e-6
                m = self.mat(st["wall"], tint) if parapet_back else self.mats.get("interior")
                tw, th = self.mats.tile(m)
                pa, pb, pc, pd = w.P(s_b, za, T), w.P(s_a, za, T), w.P(s_a, zb_, T), w.P(s_b, zb_, T)
                uv = [((-s_b) / tw, za / th), ((-s_a) / tw, za / th), ((-s_a) / tw, zb_ / th), ((-s_b) / tw, zb_ / th)]
                shell.quad(m, pa, pb, pc, pd, n_in3, uv)
        # top of the wall: the coping's top (top walls) or a hidden ledge
        plan = w.w["plan"]
        cop = self.mat(edge_mat if top_wall else st["wall"], None if top_wall else tint)
        tw, th = self.mats.tile(cop)
        pieces = [plan]
        for d in dcl:
            if d["head"]:
                continue                       # the door ends in this piece: its top is whole
            nxt = []
            for pc in pieces:
                nxt += [q for q in (ue.clip_convex(pc, w.a, w.d, True, d["s0"]), ue.clip_convex(pc, w.a, w.d, False, d["s1"])) if q]
            pieces = nxt
        for pc in pieces:
            pts = [v3((q[0], q[1], z1)) for q in pc]
            for i in range(1, len(pts) - 1):
                shell.tri(cop, (pts[0], pts[i], pts[i + 1]), (0, 0, 1),
                          tuple(((pt[0]) / tw, (pt[1]) / th) for pt in (pts[0], pts[i], pts[i + 1])))
        # window reveals, glass, frames, sills
        for h_ in w.holes:
            self.mesh_window(st, w, h_, shell, trim, tint)
        # door reveals: jambs and head through the whole wall
        for d in dcl:
            m = self.mat(wall_material(st, w.side, 0, d["z0"] + 1.0), tint)
            tw, th = self.mats.tile(m)
            for s_, nn in ((d["s0"], v3((w.d[0], w.d[1], 0))), (d["s1"], -v3((w.d[0], w.d[1], 0)))):
                a0, a1 = w.P(s_, d["z0"], 0), w.P(s_, d["z0"], T)
                b1, b0 = w.P(s_, d["z1"], T), w.P(s_, d["z1"], 0)
                shell.quad(m, a0, a1, b1, b0, nn, [(0, d["z0"] / th), (T / tw, d["z0"] / th), (T / tw, d["z1"] / th), (0, d["z1"] / th)])
            if d["head"]:
                shell.quad(m, w.P(d["s0"], d["z1"], 0), w.P(d["s1"], d["z1"], 0), w.P(d["s1"], d["z1"], T), w.P(d["s0"], d["z1"], T),
                           (0, 0, -1), [(d["s0"] / tw, 0), (d["s1"] / tw, 0), (d["s1"] / tw, T / th), (d["s0"] / tw, T / th)])
        # coping cap: a lip standing out of the wall face (visual only)
        if top_wall:
            lip = float(st.get("edge", {}).get("lip", D("coping_lip_m")))
            cm = self.mats.get(edge_mat)
            tw, th = self.mats.tile(cm)
            zc0 = p["h"] - coping_h
            a_out = w.P(0, zc0, -lip)
            b_out = w.P(L, zc0, -lip)
            # extend along the wall by the lip at convex corners so neighbouring caps meet
            dd = v3((w.d[0], w.d[1], 0))
            a_out, b_out = a_out - dd * lip, b_out + dd * lip
            a_top, b_top = a_out + v3((0, 0, coping_h)), b_out + v3((0, 0, coping_h))
            trim.quad(cm, a_out, b_out, b_top, a_top, n_out3, [(0, zc0 / th), ((L + 2 * lip) / tw, zc0 / th), ((L + 2 * lip) / tw, p["h"] / th), (0, p["h"] / th)])
            a_in, b_in = w.P(0, p["h"], 0) - dd * lip, w.P(L, p["h"], 0) + dd * lip
            trim.quad(cm, a_top, b_top, b_in, a_in, (0, 0, 1), [(0, 0), (L / tw, 0), (L / tw, lip / th), (0, lip / th)])
            a_bi, b_bi = w.P(0, zc0, 0) - dd * lip, w.P(L, zc0, 0) + dd * lip
            trim.quad(cm, a_bi, b_bi, b_out, a_out, (0, 0, -1), [(0, 0), (L / tw, 0), (L / tw, lip / th), (0, lip / th)])

    def uv_params(self, p, st, w, storeys):
        return {"perim0": w.perim0, "storeys": storeys, "bay": self.bay_width(p, st, w)}

    def emit_face(self, shell, w, run, za, zb_, n_out3, uvp, tint):
        sa, sb, m = run
        mat = self.mat(m, tint if m.startswith("brick") else None)
        tw, th = self.mats.tile(mat)
        if m in ("precast_cream", "precast_pale", "metal_panel_silver"):     # one panel per bay and storey
            tw = uvp["bay"] if m.startswith("precast") else 1.5
            hs = [b - a for a, b in uvp["storeys"]]
            th = (sum(hs) / len(hs)) / (2 if m.startswith("precast") else 3)
            u0 = 0.0
            v0 = uvp["storeys"][0][0]
        else:
            u0 = uvp["perim0"]
            v0 = 0.0
        uv = [((u0 + sa) / tw, (za - v0) / th), ((u0 + sb) / tw, (za - v0) / th), ((u0 + sb) / tw, (zb_ - v0) / th), ((u0 + sa) / tw, (zb_ - v0) / th)]
        shell.quad(mat, w.P(sa, za), w.P(sb, za), w.P(sb, zb_), w.P(sa, zb_), n_out3, uv)

    def mesh_window(self, st, w, h_, shell, trim, tint):
        s0, s1, z0, z1, D_ = h_["s0"], h_["s1"], h_["z0"], h_["z1"], h_["depth"]
        rm = self.mat(wall_material(st, w.side, 0, (z0 + z1) / 2) if not h_.get("surround") else h_["surround"],
                      None if h_.get("surround") else tint)
        if h_["mat"] in ("screen_mesh", "deck_shadow"):
            rm = self.mat(st["wall"], tint)
        tw, th = self.mats.tile(rm)
        dvec = v3((w.d[0], w.d[1], 0))
        n_out3 = v3((w.n_out[0], w.n_out[1], 0))
        # reveals
        shell.quad(rm, w.P(s0, z0, 0), w.P(s0, z0, D_), w.P(s0, z1, D_), w.P(s0, z1, 0), dvec,
                   [(0, z0 / th), (D_ / tw, z0 / th), (D_ / tw, z1 / th), (0, z1 / th)])
        shell.quad(rm, w.P(s1, z0, D_), w.P(s1, z0, 0), w.P(s1, z1, 0), w.P(s1, z1, D_), -dvec,
                   [(0, z0 / th), (D_ / tw, z0 / th), (D_ / tw, z1 / th), (0, z1 / th)])
        shell.quad(rm, w.P(s0, z0, D_), w.P(s0, z0, 0), w.P(s1, z0, 0), w.P(s1, z0, D_), (0, 0, 1),
                   [(s0 / tw, D_ / th), (s0 / tw, 0), (s1 / tw, 0), (s1 / tw, D_ / th)])
        shell.quad(rm, w.P(s0, z1, 0), w.P(s0, z1, D_), w.P(s1, z1, D_), w.P(s1, z1, 0), (0, 0, -1),
                   [(s0 / tw, 0), (s0 / tw, D_ / th), (s1 / tw, D_ / th), (s1 / tw, 0)])
        # glass (or screen / deck shadow), split by spandrel panels; panes get one atlas quadrant each
        gm = self.mats.get(h_["mat"])
        spans = [(z0, z1)]
        spand = sorted([(max(a, z0), min(b, z1), m) for a, b, m in h_["spandrels"] if b > z0 and a < z1])
        if spand:
            spans, cur = [], z0
            for a, b, m in spand:
                if a > cur:
                    spans.append((cur, a))
                sm = self.mats.get(m)
                stw, sth = self.mats.tile(sm)
                shell.quad(sm, w.P(s0, a, D_ - 0.04), w.P(s1, a, D_ - 0.04), w.P(s1, b, D_ - 0.04), w.P(s0, b, D_ - 0.04), n_out3,
                           [(s0 / stw, a / sth), (s1 / stw, a / sth), (s1 / stw, b / sth), (s0 / stw, b / sth)])
                shell.quad(sm, w.P(s0, a, D_), w.P(s1, a, D_), w.P(s1, a, D_ - 0.04), w.P(s0, a, D_ - 0.04), (0, 0, -1))
                shell.quad(sm, w.P(s0, b, D_ - 0.04), w.P(s1, b, D_ - 0.04), w.P(s1, b, D_), w.P(s0, b, D_), (0, 0, 1))
                cur = b
            if cur < z1:
                spans.append((cur, z1))
            # behind the spandrels the glass plane continues: keep the wall closed
            for a, b, m in spand:
                shell.quad(self.mats.get("interior"), w.P(s0, a, D_), w.P(s1, a, D_), w.P(s1, b, D_), w.P(s0, b, D_), n_out3)
        nx, ny = h_["panes"]
        nyy = 1 if spand else ny
        fw = D("frame_w_m")
        fm = self.mats.get("frame_" + h_.get("frame", "dark")) if h_["mat"] == "glass_dark" else None
        for (ga, gb) in spans:
            for ix in range(nx):
                for iy in range(nyy):
                    a0 = s0 + (s1 - s0) * ix / nx
                    a1 = s0 + (s1 - s0) * (ix + 1) / nx
                    b0 = ga + (gb - ga) * iy / nyy
                    b1 = ga + (gb - ga) * (iy + 1) / nyy
                    if h_["mat"] == "glass_dark":
                        k = int(hashlib.md5(f"{w.bid}{a0:.2f}{b0:.2f}".encode()).hexdigest(), 16) % 4
                        qu, qv = (k % 2) * 0.5, (k // 2) * 0.5
                        e_ = 0.01
                        uv = [(qu + e_, qv + 0.5 - e_), (qu + 0.5 - e_, qv + 0.5 - e_), (qu + 0.5 - e_, qv + e_), (qu + e_, qv + e_)]
                    else:
                        gtw, gth = self.mats.tile(gm)
                        uv = [(a0 / gtw, b0 / gth), (a1 / gtw, b0 / gth), (a1 / gtw, b1 / gth), (a0 / gtw, b1 / gth)]
                    shell.quad(gm, w.P(a0, b0, D_), w.P(a1, b0, D_), w.P(a1, b1, D_), w.P(a0, b1, D_), n_out3, uv)
            if fm is None:
                continue
            # frame: a flat ring in front of the glass, and mullions between panes
            dz = D_ - 0.03
            rects = [(s0, s0 + fw, ga, gb), (s1 - fw, s1, ga, gb), (s0, s1, ga, ga + fw), (s0, s1, gb - fw, gb)]
            for ix in range(1, nx):
                c = s0 + (s1 - s0) * ix / nx
                rects.append((c - fw * 0.6, c + fw * 0.6, ga, gb))
            for iy in range(1, nyy):
                c = ga + (gb - ga) * iy / nyy
                rects.append((s0, s1, c - fw * 0.5, c + fw * 0.5))
            for r0, r1, q0, q1 in rects:
                trim.quad(fm, w.P(r0, q0, dz), w.P(r1, q0, dz), w.P(r1, q1, dz), w.P(r0, q1, dz), n_out3)
            if h_.get("fins"):
                for ix in range(0, nx + 1):
                    c = s0 + (s1 - s0) * ix / nx
                    c = min(max(c, s0 + 0.06), s1 - 0.06)
                    fmat = self.mat(wall_material(st, w.side, 1, (z0 + z1) / 2))
                    box_mesh(trim, fmat, (w.P(c, (ga + gb) / 2, 0.03 - 0.0)), (0.06, 0.06, (gb - ga) / 2),
                             R=np.array([[w.d[0], w.n_in[0], 0], [w.d[1], w.n_in[1], 0], [0, 0, 1]]), faces=[(1, 0, 0), (-1, 0, 0), (0, -1, 0)])
        # sill
        if h_.get("sill") and h_["mat"] == "glass_dark":
            sm = self.mats.get("stone_pale")
            pr = D("sill_project_m")
            ext = 0.05
            a, b = s0 - ext, s1 + ext
            zt = z0
            zb2 = z0 - 0.06
            trim.quad(sm, w.P(a, zb2, -pr), w.P(b, zb2, -pr), w.P(b, zt, -pr), w.P(a, zt, -pr), n_out3)
            trim.quad(sm, w.P(a, zt, -pr), w.P(b, zt, -pr), w.P(b, zt, 0), w.P(a, zt, 0), (0, 0, 1))
            trim.quad(sm, w.P(a, zb2, 0), w.P(b, zb2, 0), w.P(b, zb2, -pr), w.P(a, zb2, -pr), (0, 0, -1))

    # -- door geometry ---------------------------------------------------------------------------------------------
    def mesh_door(self, p, st, d):
        """Frame (one node), leaves (one node each, origin at the hinge), canopy (one node) for a placed door."""
        w = d["wall"]
        u = d["units"]
        fw, fd = D("frame_w_m"), 0.10
        frame = Mesh()
        fm = self.mats.get("frame_" + ("dark" if d["frame"] == "white" and u["style"] != "solid" else d["frame"]))
        if u["style"] in ("solid", "vision") and d["frame"] == "white":
            fm = self.mats.get("frame_grey")
        R = np.array([[w.d[0], w.n_in[0], 0], [w.d[1], w.n_in[1], 0], [0, 0, 1]])     # local (s, depth, z) -> campus

        def fbox(s0, s1, z0, z1, dep0=0.0, dep1=fd, mesh=frame, mat=fm):
            c = w.P((s0 + s1) / 2, (z0 + z1) / 2, (dep0 + dep1) / 2)
            box_mesh(mesh, mat, c, ((s1 - s0) / 2, (dep1 - dep0) / 2, (z1 - z0) / 2), R=R)
        s0, s1, z0, z1 = d["s0"], d["s1"], d["z0"], d["z1"]
        fbox(s0, s0 + fw, z0, z1)
        fbox(s1 - fw, s1, z0, z1)
        fbox(s0, s1, z1 - fw, z1)
        # door part, side lights, transom
        if u["style"] == "overhead":
            dp0, dp1, dz1 = s0 + fw, s1 - fw, z1 - fw
        else:
            sl = D("door_sidelight_m") if u["sidelights"] else 0.0
            inner0, inner1 = s0 + fw, s1 - fw
            dp0 = inner0 + (sl if u["sidelights"] >= 1 else 0)
            dp1 = inner1 - (sl if u["sidelights"] >= 2 else 0)
            dz1 = z0 + D("door_h_m") if (u["transom"] or d["from"] == "position") else z1 - fw
            dz1 = min(dz1, z1 - fw)
            gl = self.mats.get("glass_dark")
            if u["sidelights"] >= 1:
                fbox(dp0 - fw, dp0, z0, z1 - fw)
                self.glass_pane(frame, w, inner0, dp0 - fw, z0 + 0.3, dz1, 0.05, gl, both=True)
                fbox(inner0, dp0 - fw, z0, z0 + 0.3)
            if u["sidelights"] >= 2:
                fbox(dp1, dp1 + fw, z0, z1 - fw)
                self.glass_pane(frame, w, dp1 + fw, inner1, z0 + 0.3, dz1, 0.05, gl, both=True)
                fbox(dp1 + fw, inner1, z0, z0 + 0.3)
            if u["leaves"] == 1 and dp1 - dp0 > 1.15:
                extra0 = dp0 + 0.95
                fbox(extra0, extra0 + fw, z0, dz1)
                if u["style"] == "glass":
                    self.glass_pane(frame, w, extra0 + fw, dp1, z0 + 0.3, dz1, 0.05, gl, both=True)
                    fbox(extra0 + fw, dp1, z0, z0 + 0.3)
                else:
                    fbox(extra0 + fw, dp1, z0, dz1, 0.04, 0.09, mat=self.mats.get(u["paint"]))
                dp1 = extra0
            if dz1 < z1 - fw - 0.05:
                fbox(inner0, inner1, dz1, dz1 + fw)
                self.glass_pane(frame, w, inner0, inner1, dz1 + fw, z1 - fw, 0.05, gl, both=True)
        # threshold
        fbox(s0, s1, z0 - 0.002, z0 + 0.012, 0.0, WALL_T, mat=self.mats.get("frame_grey"))
        # leaves
        clear = 0.003
        leaves = []
        nl = u["leaves"]
        lt = D("leaf_t_m")
        if u["style"] == "overhead":
            hz = dz1 - clear
            hinge = w.P((dp0 + dp1) / 2, hz, 0.01)
            leaves.append(("leaf", hinge, (dp0 + clear, dp1 - clear, z0 + 0.01, hz), "head"))
        elif nl == 2:
            mid = (dp0 + dp1) / 2
            leaves.append(("leaf_l", w.P(dp0 + clear, z0, 0.01), (dp0 + clear, mid - clear, z0 + 0.01, dz1 - clear), "s0"))
            leaves.append(("leaf_r", w.P(dp1 - clear, z0, 0.01), (mid + clear, dp1 - clear, z0 + 0.01, dz1 - clear), "s1"))
        else:
            leaves.append(("leaf", w.P(dp0 + clear, z0, 0.01), (dp0 + clear, dp1 - clear, z0 + 0.01, dz1 - clear), "s0"))
        out = []
        for lname, hinge, (a0, a1, b0, b1), hside in leaves:
            lm = Mesh()
            paint = self.mats.get(u["paint"])
            if u["style"] == "glass":
                stile = 0.09
                fr = self.mats.get("frame_" + ("dark" if d["frame"] == "white" else d["frame"]))
                for (r0, r1, q0, q1) in ((a0, a0 + stile, b0, b1), (a1 - stile, a1, b0, b1), (a0, a1, b0, b0 + 0.22), (a0, a1, b1 - stile, b1)):
                    fbox(r0, r1, q0, q1, 0.01, 0.01 + lt, mesh=lm, mat=fr)
                self.glass_pane(lm, w, a0 + stile, a1 - stile, b0 + 0.22, b1 - stile, 0.01 + lt / 2, self.mats.get("glass_dark"), both=True)
                hx = a1 - 0.2 if hside == "s0" else a0 + 0.2
                fbox(hx - 0.02, hx + 0.02, b0 + 0.9, b0 + 1.2, -0.06, 0.01, mesh=lm, mat=self.mats.get("handle"))
            elif u["style"] == "overhead":
                om = self.mats.get("metal_ribbed_pale")
                fbox(a0, a1, b0, b1, 0.01, 0.01 + lt, mesh=lm, mat=om)
            else:
                fbox(a0, a1, b0, b1, 0.01, 0.01 + lt, mesh=lm, mat=paint)
                if u["style"] == "vision":
                    vx = (a0 + a1) / 2
                    self.glass_pane(lm, w, vx - 0.07, vx + 0.07, b0 + 1.0, b1 - 0.25, 0.008, self.mats.get("glass_dark"), both=True)
                hx = a1 - 0.12 if hside == "s0" else a0 + 0.12
                fbox(hx - 0.02, hx + 0.02, b0 + 0.95, b0 + 1.1, -0.05, 0.01, mesh=lm, mat=self.mats.get("handle"))
            # axis and the outward sign
            if hside == "head":
                axis = v3((w.d[0], w.d[1], 0))
                free = w.P((a0 + a1) / 2, b0, 0.01)
            else:
                axis = v3((0, 0, 1))
                free = w.P(a1 if hside == "s0" else a0, (b0 + b1) / 2, 0.01)
            sign = None
            for sg in (1, -1):
                q = rot_about(axis, math.radians(90 * sg)) @ (free - hinge) + hinge
                if (q[0] - hinge[0]) * w.n_out[0] + (q[1] - hinge[1]) * w.n_out[1] > 0.1:
                    sign = sg
            out.append({"name": f"{d['id']}_{lname}", "mesh": lm, "hinge": hinge, "axis": axis, "sign": sign, "rect": (a0, a1, b0, b1),
                        "hside": hside})
        canopy = None
        if d.get("canopy"):
            canopy = Mesh()
            depth = D("porch_depth_m") if d["canopy"] == "porch" else D("canopy_depth_m")
            ct = D("canopy_t_m")
            cz = max(z1 + 0.45, z0 + 2.9)
            # never into another building (or back into this one across a court): shorten it until it is clear
            while depth >= 0.6:
                pts = [w.P(sx, cz, -dd) for sx in np.linspace(s0 - 0.5, s1 + 0.5, 5) for dd in (depth * 0.5, depth + 0.1)]
                if not any(self.buried(p["id"], q[0], q[1], cz) or any(reg.contains(q[0], q[1]) for reg in p["regions"]) for q in pts):
                    break
                depth -= 0.2
            if depth < 0.6:
                d["canopy"] = None
                return frame, out, None
            d["canopy_depth"] = round(depth, 2)
            cm = self.mats.get("concrete_light")
            fbox(s0 - 0.5, s1 + 0.5, cz, cz + ct, -depth, 0.0, mesh=canopy, mat=cm)
            if d["canopy"] == "porch" or "two supports" in d["source"]:
                for sx in (s0 - 0.35, s1 + 0.35):
                    fbox(sx - 0.12, sx + 0.12, z0, cz, -depth + 0.1, -depth + 0.34, mesh=canopy, mat=cm)
            d["canopy_top"] = cz + ct
        return frame, out, canopy

    def glass_pane(self, m, w, s0, s1, z0, z1, depth, gm, both=False):
        n_out3 = v3((w.n_out[0], w.n_out[1], 0))
        uv = [(0.01, 0.49), (0.49, 0.49), (0.49, 0.01), (0.01, 0.01)]
        m.quad(gm, w.P(s0, z0, depth), w.P(s1, z0, depth), w.P(s1, z1, depth), w.P(s0, z1, depth), n_out3, uv)
        if both:
            m.quad(gm, w.P(s1, z0, depth + 0.001), w.P(s0, z0, depth + 0.001), w.P(s0, z1, depth + 0.001), w.P(s1, z1, depth + 0.001), -n_out3, uv)

    # -- roof, floor, soffits, details ----------------------------------------------------------------------------
    def mesh_slabs(self, p, st, roof_top, roof: Mesh, floor: Mesh, shell: Mesh):
        regs = p["regions"]
        rm = self.mats.get(st.get("roof", "roof_membrane"))
        tw, th = self.mats.tile(rm)
        ceil = self.mats.get("ceiling")

        def area_tris(reg):
            if isinstance(reg, ue.PolyRegion):
                ring = reg.ring
                return [(ring[i], ring[j], ring[k]) for i, j, k in reg._tris]
            out = []
            xs, ys = reg.xs, reg.ys
            for j, i in np.argwhere(reg.cover).tolist():
                a, b, c, dd = (xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])
                out += [(a, b, c), (a, c, dd)]
            return out

        def flat(mesh, mat, tris, z, up, tile):
            for a, b, c in tris:
                pts = [v3((q[0], q[1], z)) for q in ((a, b, c) if up else (a, c, b))]
                mesh.tri(mat, pts, (0, 0, 1 if up else -1), tuple((q[0] / tile[0], q[1] / tile[1]) for q in pts))
        top_tris = area_tris(regs[-1])
        flat(roof, rm, top_tris, roof_top, True, (tw, th))
        flat(roof, ceil, top_tris, roof_top - ROOF_T, False, (1, 1))
        # floor slab: top (interior floor), sides (above ground a few mm, below it hidden)
        g = area_tris(regs[0])
        fl = self.mats.get("floor_interior")
        flat(floor, fl, g, p["floor_u"], True, (1, 1))
        flat(floor, fl, g, 0.0, False, (1, 1))
        cm = self.mats.get("concrete_grey")
        for lp in regs[0].loops():
            for a, b in zip(lp, lp[1:] + lp[:1]):
                dd = ue._unit(ue._sub(b, a))
                n = (dd[1], -dd[0], 0)
                floor.quad(cm, v3((a[0], a[1], 0)), v3((b[0], b[1], 0)), v3((b[0], b[1], p["floor_u"])), v3((a[0], a[1], p["floor_u"])), n)
        # soffits over open ground floors (the edge beam is its outer side)
        for k in range(1, len(regs)):
            sof = regs[k].minus(regs[k - 1])
            zlo, zhi = p["zb"][k], p["zb"][k] + WALL_T
            tris = area_tris(sof)
            if not tris:
                continue
            sm = self.mats.get("concrete_light")
            stw, sth = self.mats.tile(sm)
            flat(shell, self.mats.get("ceiling"), tris, zlo, False, (1, 1))
            flat(shell, self.mats.get("floor_interior"), tris, zhi, True, (1, 1))
            for (i0, j0), (i1, j1) in sof._edges():
                a, b = (sof.xs[i0], sof.ys[j0]), (sof.xs[i1], sof.ys[j1])
                dd = ue._unit(ue._sub(b, a))
                n = (dd[1], -dd[0], 0)
                Lr = math.dist(a, b)
                shell.quad(sm, v3((a[0], a[1], zlo)), v3((b[0], b[1], zlo)), v3((b[0], b[1], zhi)), v3((a[0], a[1], zhi)), n,
                           [(0, zlo / sth), (Lr / stw, zlo / sth), (Lr / stw, zhi / sth), (0, zhi / sth)])

    def mesh_details(self, p, st, tint):
        cols, canopies, paving = Mesh(), Mesh(), Mesh()
        for s in p["solid"]:
            T = s.T
            if s.geom["type"] == "box":
                sx, sy, sz = s.geom["size"]
                is_canopy = s.name.startswith("canopy") or sz < 1.0
                bricks = [m for m in [st["wall"]] + [z[-1] for z in st.get("zones", [])] if str(m).startswith("brick")]
                mat = self.mats.get("concrete_light") if is_canopy else self.mat(bricks[0] if bricks else "concrete_light", tint)
                tile = self.mats.tile(mat)
                box_mesh(canopies if is_canopy else cols, mat, T[:3, 3], (sx / 2, sy / 2, sz / 2), R=T[:3, :3], tile=tile)
            elif s.geom["type"] == "cylinder":
                mat = self.mats.get("concrete_light")
                cylinder_mesh(cols, mat, T[:3, 3], s.geom["radius"], s.geom["length"], seg=20, tile=self.mats.tile(mat))
        for s in p["visual_only"]:
            if re.fullmatch(r"floor\d+", s.name):
                pad = ue.clip_pad(s, p["regions"][0], p["model"])
                if pad is None:
                    continue
                pm = self.mats.get("paving")
                tw, th = self.mats.tile(pm)
                for P_ in pad.P:
                    n = np.cross(P_[1] - P_[0], P_[2] - P_[0])
                    if np.linalg.norm(n) < 1e-12:
                        continue
                    n = n / np.linalg.norm(n)
                    paving.tri(pm, P_, n, tuple((q[0] / tw, q[1] / th) for q in P_))
        return cols, canopies, paving

    def mesh_structures(self):
        """{slug: Mesh}: one mesh per structure, so the landmarks layer can stand in for a single one."""
        out = {}
        for s in self.structures:
            if s.geom["type"] != "box":
                continue
            m = out.setdefault(structure_slug(s.name), Mesh())
            sx, sy, sz = s.geom["size"]
            mat = self.mats.get("concrete_light")
            box_mesh(m, mat, s.T[:3, 3], (sx / 2, sy / 2, sz / 2), R=s.T[:3, :3], tile=self.mats.tile(mat))
        return out

    # -- the whole layer --------------------------------------------------------------------------------------------
    def run(self):
        bstats = []
        for p in self.plans:
            st, info = self.build_building(p)
            storeys, parapet, roof_top = info["storeys"], info["parapet"], info["roof_top"]
            tint = tuple(st.get("tint") or (1, 1, 1))
            doors = self.place_doors(p, st, info)
            for d in doors:
                d["wall"].doors.append(d)
                w0 = d["wall"]
                for blk in p["walls"]:
                    for w2 in blk:
                        if w2 is w0 or w2.z1 <= d["z0"] + 1e-6 or w2.z0 >= d["z1"] - 1e-6:
                            continue
                        par = w2.d[0] * w0.d[0] + w2.d[1] * w0.d[1]
                        off_line = (w2.a[0] - w0.a[0]) * w0.n_out[0] + (w2.a[1] - w0.a[1]) * w0.n_out[1]
                        if par < 0.9999 or abs(off_line) > 1e-6:
                            continue
                        off = (w0.a[0] - w2.a[0]) * w2.d[0] + (w0.a[1] - w2.a[1]) * w2.d[1]
                        s0, s1 = d["s0"] + off, d["s1"] + off
                        if w2.inner is None or s0 < max(0.0, w2.inner[0]) or s1 > min(w2.L, w2.inner[1]):
                            continue
                        w2.doors.append(dict(s0=s0, s1=s1, z0=d["z0"], z1=d["z1"], canopy=d["canopy"], part_of=d["id"]))
            for blk in p["walls"]:
                for w in blk:
                    sd = (st.get("sides") or {}).get(w.side, {})
                    spec_u = wall_spec(st, w.side, 1)
                    spec_g = wall_spec(st, w.side, 0)
                    if spec_u.get("kind") == "pierstrip":
                        self.pier_wall(p, st, info, w, storeys, roof_top, spec_u, sd.get("panel", "precast_cream"))
                    if spec_u.get("kind") == "strip" or spec_g.get("kind") == "strip":
                        self.strip_wall(p, st, info, w, storeys, roof_top, doors, spec_u if spec_u.get("kind") == "strip" else spec_g)
                    self.layout_wall(p, st, info, w, storeys, roof_top, doors)
            shell, trim, roof, floor = Mesh(), Mesh(), Mesh(), Mesh()
            for blk in p["walls"]:
                for w in blk:
                    self.mesh_wall(p, st, w, storeys, roof_top, parapet, tint, shell, trim)
            self.mesh_slabs(p, st, roof_top, roof, floor, shell)
            cols, canopies, paving = self.mesh_details(p, st, tint)
            b = p["id"].split("_")[1]
            pre = f"bldg_b{b}"
            self.add_node(f"{pre}_walls", "building_wall", "mesh", "building", p["id"], shell)
            self.add_node(f"{pre}_roof", "building_roof", "mesh", "building", p["id"], roof)
            self.add_node(f"{pre}_floor", "building_floor", "mesh", "building", p["id"], floor)
            self.add_node(f"{pre}_trim", "building_trim", "none", "none", p["id"], trim)
            if cols.ntri():
                self.add_node(f"{pre}_columns", "building_column", "mesh", "structure", p["id"], cols)
            if canopies.ntri():
                self.add_node(f"{pre}_canopy", "building_canopy", "mesh", "structure", p["id"], canopies)
            if paving.ntri():
                self.add_node(f"{pre}_paving", "building_paving", "none", "none", p["id"], paving)
            for d in doors:
                frame, leaves, canopy = self.mesh_door(p, st, d)
                self.add_node(f"{d['id']}_frame", "door_frame", "mesh", "building", p["id"], frame)
                if canopy is not None:
                    self.add_node(f"{d['id']}_canopy", "door_canopy", "mesh", "structure", p["id"], canopy)
                lnames = []
                for lf in leaves:
                    self.add_node(lf["name"], "door_leaf", "box", "door", p["id"], lf["mesh"], hinge=lf)
                    lnames.append(lf["name"])
                d["leaves"] = leaves
                d["leaf_names"] = lnames
                self.doors.append(d)
                self.animations.append({"name": f"{d['id']}_open", "seconds": D("door_open_s"), "nodes": lnames})
            bstats.append(info)
        for slug, sm in self.mesh_structures().items():
            self.add_node(f"bldg_structure_{slug}", "structure", "mesh", "structure", "", sm)
        self.bstats = bstats

    def add_node(self, name, category, collider, surface, bid, mesh, hinge=None):
        if not mesh.ntri():
            return
        self.nodes.append({"name": name, "category": category, "collider": collider, "surface": surface,
                           "static": hinge is None, "building_id": bid, "mesh": mesh, "hinge": hinge})


def rot_about(axis, ang):
    a = v3(axis) / np.linalg.norm(axis)
    c, s = math.cos(ang), math.sin(ang)
    x, y, z = a
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                     [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def structure_slug(shape_name: str) -> str:
    """'thing5_2' -> the name of structures[5] in pnw_hammond_building_details.yaml, as a node name ('bell_tower')."""
    i = int(re.match(r"[a-z]+(\d+)_", shape_name).group(1))
    st = yaml.safe_load((SRC / "pnw_hammond_building_details.yaml").read_text())["structures"]
    words = re.sub(r"[^a-z0-9 ]", " ", re.split(r"[,(]", st[i].get("name", st[i]["kind"]).lower())[0]).split()
    slug = "_".join(words[:4])
    same = [k for k, q in enumerate(st) if "_".join(re.sub(r"[^a-z0-9 ]", " ", re.split(r"[,(]", q.get("name", q["kind"]).lower())[0]).split()[:4]) == slug]
    return slug if len(same) == 1 else f"{slug}_{same.index(i) + 1}"


def w_material_base(st, w):
    sd = (st.get("sides") or {}).get(w.side, {})
    return sd.get("wall") or st["wall"]


# ---- glTF ---------------------------------------------------------------------------------------------------------

C_GL = np.array([[-1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])         # campus (e, n, u) -> glTF (X, Y, Z)


def to_gl(P):
    return np.asarray(P) @ C_GL.T


def quat_of(R):
    """Unit quaternion (x, y, z, w) of a rotation matrix."""
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        w = 0.25 * s
        x, y, z = (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        w, x, y, z = (R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        w, x, y, z = (R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        w, x, y, z = (R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s
    q = np.array([x, y, z, w])
    return q / np.linalg.norm(q)


class Glb(ue.Glb):
    """The truth layer's writer, with PBR texture sets, node rotation and animations. Normals as signed bytes
    (KHR_mesh_quantization, glTFast and Blender read it): a quarter of the bytes, the look the same."""

    normals_int8 = True

    def __init__(self, generator, copyright_):
        super().__init__(generator, copyright_)
        self._pbr = {}

    def pbr_material(self, name, d) -> int:
        if name in self._pbr:
            return self._pbr[name]
        pbr = {"baseColorFactor": [float(v) for v in d["rgba"]], "metallicFactor": float(d["metal"]), "roughnessFactor": float(d["rough"])}
        m = {"name": name, "pbrMetallicRoughness": pbr}
        t = d["tex"]
        if t is not None:
            pbr["baseColorTexture"] = {"index": self.image_bytes(t.name + "_base", t.jpeg("base"))}
            pbr["metallicRoughnessTexture"] = {"index": self.image_bytes(t.name + "_mr", t.jpeg("mr", 80))}
            if not t.name.startswith("glass"):
                m["normalTexture"] = {"index": self.image_bytes(t.name + "_normal", t.jpeg("normal", 85)), "scale": 1.0}
        self.j["materials"].append(m)
        self._pbr[name] = len(self.j["materials"]) - 1
        return self._pbr[name]

    def image_bytes(self, key, data: bytes) -> int:
        if key not in self._img:
            self.j["images"].append({"name": key, "mimeType": "image/jpeg", "bufferView": self._view(data)})
            self.j["textures"].append({"name": key, "sampler": 0, "source": len(self.j["images"]) - 1})
            self._img[key] = len(self.j["textures"]) - 1
        return self._img[key]

    def mesh_local(self, name, prims, T_inv=None):
        """prims: [(Soup in campus coords, material index)]; T_inv maps campus -> node local (for door leaves)."""
        if T_inv is not None:
            R, t = T_inv
            prims = [(ue.Soup(s.P @ R.T + t, s.N @ R.T, s.UV), m) for s, m in prims]
        return self.mesh(name, prims)

    def node_full(self, name, mesh=None, children=None, translation=None, rotation=None, extras=None) -> int:
        i = self.node(name, mesh=mesh, children=children, translation=translation, extras=extras)
        if rotation is not None:
            self.j["nodes"][i]["rotation"] = [float(v) for v in rotation]
        return i

    def animation(self, name, channels):
        """channels: [(node index, times (n,), quaternions (n, 4))]"""
        anim = {"name": name, "samplers": [], "channels": []}
        for ni, times, quats in channels:
            ti = self._accessor(np.asarray(times, np.float32), 5126, "SCALAR", None, bounds=False)
            self.j["accessors"][ti]["min"] = [float(times[0])]
            self.j["accessors"][ti]["max"] = [float(times[-1])]
            qi = self._accessor(np.asarray(quats, np.float32), 5126, "VEC4", None)
            anim["samplers"].append({"input": ti, "output": qi, "interpolation": "LINEAR"})
            anim["channels"].append({"sampler": len(anim["samplers"]) - 1, "target": {"node": ni, "path": "rotation"}})
        self.j.setdefault("animations", []).append(anim)


def write_layer(b: Build, out: Path):
    attribution = ["Building outlines, heights, storeys, open floors, columns and canopies: the truth layer (campus_manifest.json, "
                   "tools/unity_export.py) from OpenStreetMap (ODbL), the 2018 USGS lidar and our notes",
                   "Looks: procedural textures and our own geometry (tools/unity_look); Street View was looked at for counts and kinds "
                   "only (worlds_src/street_view); no Google imagery or geometry is in this file",
                   "Simulation only: nothing here is measured on site"]
    glb = Glb(GEN + " (pnw-delivery-robot)", "; ".join(attribution[:2]))
    children = [glb.node_full("anchor_origin", translation=(0.0, 0.0, 0.0), extras={"e": 0.0, "n": 0.0, "u": 0.0})]
    node_index, man_nodes, tri_total = {}, [], 0
    for nd in b.nodes:
        soups = nd["mesh"].soups()
        prims = []
        for mname, sp in sorted(soups.items()):
            prims.append((sp, glb.pbr_material(mname, b.mats.defs[mname])))
        if nd["hinge"] is not None:
            hg = nd["hinge"]
            hinge_gl = to_gl(hg["hinge"])
            if hg["hside"] == "head":                  # local +Y along the head (the hinge line), +Z outward
                ax_gl = to_gl(hg["axis"])
                out_gl = to_gl(v3((*b_wall_out(hg), 0.0)))
                x_gl = np.cross(ax_gl, out_gl)
                Rb = np.stack([x_gl, ax_gl, out_gl], axis=1)
            else:
                Rb = np.eye(3)
            # local = Rb^T (C p - hinge)
            Rl = Rb.T @ C_GL
            tl = -Rb.T @ hinge_gl
            # glb.mesh() turns campus axes into glTF axes itself (ue.to_gltf = q @ C^T): hand it local @ C
            mi, ntri, _ = glb.mesh(nd["name"], [(ue.Soup((s.P @ Rl.T + tl) @ C_GL, (s.N @ Rl.T) @ C_GL, s.UV), m) for s, m in prims])
            ni = glb.node_full(nd["name"], mesh=mi, translation=hinge_gl, rotation=quat_of(Rb) if hg["hside"] == "head" else None,
                               extras={"category": nd["category"], "hinge": "local origin; opens about local +Y"})
            hg["Rb"] = Rb
        else:
            mi, ntri, _ = glb.mesh(nd["name"], prims)          # campus coordinates: glb.mesh converts
            ni = glb.node_full(nd["name"], mesh=mi, extras={"category": nd["category"]})
        node_index[nd["name"]] = ni
        children.append(ni)
        tri_total += ntri
        man_nodes.append({"name": nd["name"], "category": nd["category"], "render": True, "collider": nd["collider"],
                          "surface": nd["surface"], "static": nd["static"], "building_id": nd["building_id"], "triangles": ntri})
    # animations: each leaf from closed to 90 degrees outward about its local +Y, eased, 1.2 s
    secs = D("door_open_s")
    times = np.linspace(0.0, secs, 9)
    ease = [t * t * (3 - 2 * t) for t in np.linspace(0, 1, 9)]
    for d in b.doors:
        ch = []
        for lf in d["leaves"]:
            Rb = lf["Rb"]
            q = []
            for f in ease:
                ang = math.radians(90.0 * lf["sign"] * f)
                Rl = np.array([[math.cos(ang), 0, math.sin(ang)], [0, 1, 0], [-math.sin(ang), 0, math.cos(ang)]])
                q.append(quat_of(Rb @ Rl))
            # the closed pose is the node's own rotation
            ch.append((node_index[lf["name"]], times, np.array(q)))
            lf["open_deg_gltf"] = 90.0 * lf["sign"] * glsign(lf)
        glb.animation(f"{d['id']}_open", ch)
    root = glb.node_full("CampusBuildings", children=children)
    out.mkdir(parents=True, exist_ok=True)
    size = glb.write(out / "campus_buildings.glb", root)
    return size, tri_total, man_nodes, glb


def b_wall_out(hg):
    return hg["n_out"]


def glsign(lf):
    """Sign of the opening turn about the leaf's local +Y in glTF. For swing leaves local +Y is up: a turn about
    campus +u by +a is a turn about glTF +Y by -a (the frame change C has det +1 but maps (e, n) to (-X, Z))."""
    return 1.0


# ---- main -----------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--truth", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus", help="folder with campus_manifest.json (the truth layer)")
    ap.add_argument("--from", dest="work", type=Path, required=True, help="the campus generator's run (campus.sdf, truth.json, models/)")
    ap.add_argument("--out", type=Path, default=ROOT / "unity/com.pnw.campus-sim/Campus")
    ap.add_argument("--quick", action="store_true", help="smaller textures (for a quick look)")
    a = ap.parse_args(argv)
    b = Build(a.truth, a.work, quick=a.quick)
    b.run()
    for d in b.doors:
        for lf in d["leaves"]:
            lf["n_out"] = d["wall"].n_out
    size, tris, man_nodes, glb = write_layer(b, a.out)
    b.glb_materials = glb.j["materials"]
    manifest = make_manifest(b, man_nodes, size, tris)
    (a.out / "campus_buildings_manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(json.dumps({"glb_bytes": size, "glb_mb": round(size / 1e6, 2), "triangles": tris, "nodes": len(man_nodes),
                      "doors": len(b.doors), "doors_from_position": sum(1 for d in b.doors if d["from"] == "position"),
                      "doors_from_words": sum(1 for d in b.doors if d["from"] == "words"), "not_placed": len(b.not_placed),
                      "windows": sum(i["windows"] for i in b.bstats), "materials": len(glb.j["materials"]),
                      "textures": len(glb.j.get("images", []))}, indent=1))


def make_manifest(b: Build, man_nodes, size, tris):
    try:
        sha = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        sha = "unknown"
    now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def enu(p):
        return {"e": round(float(p[0]), 4), "n": round(float(p[1]), 4), "u": round(float(p[2]), 4)}
    doors = []
    for d in b.doors:
        lv = d["leaves"]
        hl = lv[0]["hinge"]
        hr = lv[1]["hinge"] if len(lv) > 1 else lv[0]["hinge"]
        w = d["wall"]
        c = w.P(d["s"], d["z0"], 0)
        doors.append({"id": d["id"], "building_id": d["building_id"], "leaf_nodes": d["leaf_names"],
                      "hinge_l": enu(hl), "hinge_r": enu(hr), "open_deg": 90, "swing": "up" if d["units"]["style"] == "overhead" else "out",
                      "width_m": round(d["s1"] - d["s0"], 3), "height_m": round(d["z1"] - d["z0"], 3),
                      "approximate": bool(d["approximate"]), "source": d["source"],
                      "placed_from": d["from"], "placement": d["placement"], "shift_m": round(float(d["shift"]), 3),
                      "kind": d["units"]["style"], "leaves": len(lv),
                      "leaf_open_deg_gltf": [round(float(x["open_deg_gltf"]), 1) for x in lv],
                      "centre": enu(c), "normal_e": round(w.n_out[0], 4), "normal_n": round(w.n_out[1], 4), "wall_side": w.side,
                      "frame_node": f"{d['id']}_frame", "canopy_node": f"{d['id']}_canopy" if d.get("canopy") else "",
                      "animation": f"{d['id']}_open"})
    mats = []
    used = {m_["name"] for m_ in b.glb_materials}
    for name, dd in sorted(b.mats.defs.items()):
        if name not in used:
            continue
        t = dd["tile"]
        mats.append({"name": name, "source": dd["source"], "tile_w_m": round(t[0], 4) if t else 0.0, "tile_h_m": round(t[1], 4) if t else 0.0,
                     "tile_note": dd.get("size", "")})
    blds = []
    for info, p in zip(b.bstats, b.plans):
        st = info["style"]
        blocks = []
        for k, reg in enumerate(p["regions"]):
            lo = p["floor_u"] if k == 0 else p["zb"][k] + WALL_T
            hi = p["h"] if k == len(p["regions"]) - 1 else p["zb"][k + 1] + WALL_T
            blocks.append({"z0": round(lo, 4), "z1": round(hi, 4),
                           "loops": [{"outline": [{"e": round(q[0], 4), "n": round(q[1], 4)} for q in lp]} for lp in reg.loops()]})
        counted = info["window_walls_counted"]
        dflt = info["window_walls_default"]
        wsrc = ("counts from the notes on " + str(counted) + " wall pieces" if counted else "") + \
               ((", " if counted else "") + f"default bays on {dflt} wall pieces ({', '.join(sorted(info['defaults']))})" if dflt else "")
        blds.append({"id": p["id"], "name": p["name"], "height_m": round(p["h"], 3), "roof_membrane_u": round(info["roof_top"], 3),
                     "parapet_m": round(info["parapet"], 3), "floor_u": p["floor_u"], "storeys": len(info["storeys"]),
                     "storey_breaks_u": [round(a, 3) for a, _ in info["storeys"]] + [round(info["storeys"][-1][1], 3)],
                     "storeys_source": st["src"].get("levels", ""), "wall_material": st["wall"], "wall_source": st["src"].get("wall", ""),
                     "roof_material": st.get("roof", "roof_membrane"), "roof_source": st.get("roof_src", ""),
                     "roof_edge": st.get("edge", {}).get("mat", "stone_pale"), "windows": info["windows"],
                     "windows_source": wsrc or "no windows (blank walls in the notes)",
                     "doors_from_position": info["doors_pos"], "doors_from_words": info["doors_words"],
                     "survey_files_used": sorted({o["src"] for o in st["survey"].values()}),
                     "survey_words": [f"{side}: {w_}" for side, o in sorted(st["survey"].items()) for w_ in o["words"]],
                     "note": st.get("note", ""), "plan_blocks": blocks})
    return {
        "schema": 1, "layer": "buildings", "units": "metres", "generator": GEN, "generated": now, "source_commit": sha,
        "simulation_only": True,
        "hides_render_groups": ["Buildings", "Structures"], "replaces_collider_groups": ["Buildings", "Structures"],
        "frame": "same as campus.glb: glTF X = -east, Y = up, Z = north; root CampusBuildings at identity; anchor_origin at (0, 0, 0)",
        "nodes": man_nodes, "doors": doors,
        "animations": [{"name": a_["name"], "seconds": a_["seconds"], "nodes": a_["nodes"]} for a_ in b.animations],
        "materials": mats,
        "door_convention": ("Each leaf node's local origin is its hinge. Swing leaves: local +Y is up; the leaf opens outward by "
                            "turning about local +Y by leaf_open_deg_gltf (glTF frame, right-handed; Unity's glTF import mirrors X, "
                            "which flips the sign: use the animation, or measure the sign in Unity once). Overhead leaves (swing 'up'): "
                            "local +Y runs along the door head, the leaf tilts up and out about it, like an up-and-over door."),
        "doors_not_placed": [{"building_id": q["building_id"], "what": q["name"], "reason": q["reason"]} for q in b.not_placed],
        "buildings": blds,
        "defaults": [{"name": k, "value": v[0], "unit": v[1], "note": v[2]} for k, v in DEFAULTS.items()],
        "notes_read": ["worlds_src/pnw_hammond_extra.yaml", "worlds_src/pnw_hammond_building_details.yaml (through the truth manifest)",
                       "worlds_src/street_view/*.yaml (through the truth manifest's entrances_noted and STYLES in " + GEN + ")"] + b.notes["survey_files"],
        "budget": {"glb_bytes": size, "limit_bytes": 15_000_000, "triangles": tris},
        "attribution": ["Outlines, heights, storeys, open floors, columns, canopies: the truth layer (campus_manifest.json)",
                        "Textures and meshes: procedural, " + GEN + " and tools/unity_look/building_textures.py",
                        "Street View: counts and kinds only, as our own words; no Google imagery or geometry",
                        "Simulation only"],
    }


if __name__ == "__main__":
    main()
