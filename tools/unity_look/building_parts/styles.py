"""What each building looks like, one entry a building, each choice with the words of our own notes it came from."""
from __future__ import annotations

from building_parts.defaults import D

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
