"""The Edward D. Anderson Building: a three-storey brick block with tall paired window strips on its west face, a
lower two-storey wing round its north-east corner, the west entrance under a deep concrete canopy on paired piers,
a small canopy in the corner of block and wing, and the screened service yard on the east.

Heights are the 2018 lidar's (block 12.26 m, wing 8.21 m); where windows and doors stand along the outer walls is
the floor plan's (exterior only, D-026); their look is from PNW's campus video and Street View, looked at, not
copied. The green-roofed link to the south is built by cob.py: it stands in the Classroom Office Building's outline.
Collision is plain boxes. Simulation only.
"""
import math

BRICK = "brick_red_brown"
PALE = "precast_pale"
# Both outlines are in the frame of 16 Dec 2026, before the building moved 0.80 m east on its own (18 Dec,
# `building_moves` in worlds_src/pnw_hammond_extra.yaml); build() shifts everything onto the truth outline (_shift)
MAIN0 = [(-128.53, 334.39), (-91.63, 334.39), (-91.53, 386.4), (-128.43, 386.49)]  # counter-clockwise from the south-west


def _on(a, b, x=None, y=None):
    """The point of the line a-b at x (or at y)."""
    if x is None:
        return (a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]), y)
    return (x, a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0]))


# the wing stands against the block: its two corners on the block's east and north walls lie on those walls, so the
# two touch along the join with no sliver between them (the boxes as drawn left up to 3 cm) and are one volume
WING0 = [
    _on(MAIN0[1], MAIN0[2], y=369.29),
    (-69.93, 369.19),
    (-69.93, 394.79),
    (-72.93, 394.79),
    (-72.93, 404.39),
    (-103.83, 404.49),
    _on(MAIN0[2], MAIN0[3], x=-103.83),
    (-91.53, 386.4),
]
MAIN_ROOF, MAIN_TOP, WING_ROOF, WING_TOP = 12.26, 12.9, 8.21, 9.1
GLASS = ((1.0, 3.3), (5.0, 7.3), (9.0, 11.3))  # the three floors' glass in a window strip
PAIRS = (6.35, 12.44, 18.53, 24.62, 30.73, 36.82, 42.91)  # west wall, from its north end: each a pair of 0.9 m strips
DOOR = (44.45, 46.45)  # the west entrance, metres from the north end
CANOPY = (338.4, 346.2, 3.0, 2.9, 3.6)  # south, north, depth, soffit, top


def _seg_dist(p, a, b):
    """Distance from p to the segment a-b."""
    ux, uy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * ux + (p[1] - a[1]) * uy) / (ux * ux + uy * uy)))
    return math.dist(p, (a[0] + t * ux, a[1] + t * uy))


def _shift(b):
    """(dx, dy) that puts MAIN0 and WING0 on the truth outline: the two boxes' extents, then every corner of the truth
    outline must lie on one of their edges (0.15 m), else the outline changed shape and this part must be redrawn."""
    fp = [(p["e"], p["n"]) if isinstance(p, dict) else tuple(p) for p in b["footprint"]]
    ring = MAIN0 + WING0
    mid = [(min(q[i] for q in pts) + max(q[i] for q in pts)) / 2 for pts in (fp, ring) for i in (0, 1)]
    dx, dy = mid[0] - mid[2], mid[1] - mid[3]
    edges = [(r[k], r[(k + 1) % len(r)]) for r in (MAIN0, WING0) for k in range(len(r))]
    for x, y in fp:
        if min(_seg_dist((x - dx, y - dy), a, c) for a, c in edges) > 0.15:
            raise ValueError(f"anderson: the truth outline changed shape at ({x}, {y}); redraw this part")
    return dx, dy


def build(kit):
    b = kit.building("Anderson")
    g = b["ground_u"]
    dx, dy = _shift(b)
    MAIN = [(x + dx, y + dy) for x, y in MAIN0]
    WING = [(x + dx, y + dy) for x, y in WING0]
    kit.replaces_building(b)
    m, hit = kit.mesh(), kit.mesh()

    def strip(s, floors=(0, 1, 2), w=0.9):
        """One tall window strip: glass on each floor, a pale panel between floors."""
        out = [
            dict(s0=s, s1=s + w, z0=g + GLASS[i][0], z1=g + GLASS[i][1], frame="frame_white", fw=0.07, rows=2, recess=0.12)
            for i in floors
        ]
        out += [
            dict(
                s0=s,
                s1=s + w,
                z0=g + GLASS[i][1],
                z1=g + GLASS[i + 1][0],
                fill="blank",
                blank=PALE,
                frame=None,
                recess=0.06,
            )
            for i in floors
            if i + 1 in floors
        ]
        return out

    # -- the three-storey block ---------------------------------------------------------------------------------
    west = []
    for s in PAIRS:
        west += strip(s) + (strip(s + 1.52) if s + 2.42 < DOOR[0] else strip(s + 1.52, floors=(1, 2)))
    west.append(
        dict(
            s0=DOOR[0],
            s1=DOOR[1],
            z0=g,
            z1=g + 2.45,
            fill="door",
            door="glass_dark",
            frame="frame_dark",
            cols=2,
            rows=2,
            recess=0.5,
        )
    )
    west.append(
        dict(s0=1.25, s1=3.25, z0=g, z1=g + 2.3, fill="door", door="glass_dark", frame="frame_dark", cols=2, recess=0.6)
    )
    south = []
    for s in (13.23, 16.6, 20.24, 21.96, 25.32, 28.7, 32.05):
        south += strip(s, floors=(1, 2))
    east = [
        dict(s0=12.07, s1=14.81, z0=g, z1=g + 2.4, fill="door", door="door_grey", frame="frame_grey", cols=2, recess=0.1)
    ]
    top = [(g + MAIN_TOP - 0.3, g + MAIN_TOP, PALE)]
    kit.shell(
        m,
        None,
        MAIN,
        g - 0.3,
        g + MAIN_TOP,
        BRICK,
        edges={0: dict(openings=south), 1: dict(openings=east), 3: dict(openings=west)},
        parapet=MAIN_TOP - MAIN_ROOF,
        zones=top,
        coping="aluminium",
        roof="roof_membrane_dark",
    )
    # the roof unit the lidar shows
    kit.box(m, "steel_grey", (-105.5 + dx, 368.5 + dy, g + MAIN_ROOF + 0.95), (2.5, 2.5, 1.9))

    # -- the lower wing -----------------------------------------------------------------------------------------
    def pair(s, z0, z1):
        return [
            dict(s0=a, s1=a + 0.9, z0=g + z0, z1=g + z1, frame="frame_dark", rows=2, recess=0.12) for a in (s, s + 1.52)
        ]

    north = []
    for s in (2.69, 10.32, 17.93, 25.55):
        north += pair(s, 1.0, 3.0) + pair(s, 4.8, 6.8)
    e2 = [
        dict(s0=s, s1=s + 0.9, z0=g + 5.2, z1=g + 6.6, frame="frame_dark", recess=0.12)
        for s in (4.27, 8.23, 12.19, 16.15, 20.11)
    ]
    s_w = [
        dict(s0=3.7, s1=5.23, z0=g, z1=g + 2.3, fill="door", door="door_dark", frame="frame_dark", recess=0.1),
        dict(s0=8.27, s1=11.01, z0=g, z1=g + 2.6, fill="door", door="door_dark", frame="frame_dark", recess=0.15),
    ]
    kit.shell(
        m,
        None,
        WING,
        g - 0.3,
        g + WING_TOP,
        BRICK,
        edges={0: dict(openings=s_w), 1: dict(openings=e2), 4: dict(openings=north)},
        parapet=WING_TOP - WING_ROOF,
        zones=[(g + WING_TOP - 0.7, g + WING_TOP, "brick_dark_brown")],
        open_edges=(6, 7),
        coping="aluminium",
        roof="roof_membrane_dark",
    )
    for x, y in ((-102.0, 400.0), (-97.5, 394.0), (-92.0, 394.0), (-80.0, 394.0), (-76.0, 394.0), (-83.0, 375.0)):
        # roof units, places from the aerial
        kit.box(m, "steel_grey", (x + dx, y + dy, g + WING_ROOF + 0.4), (1.2, 1.6, 0.8))

    # -- the west entrance: a deep ribbed concrete canopy on a pair of slim piers at each end -------------------
    y0, y1, deep, soffit, ctop = CANOPY
    y0, y1 = y0 + dy, y1 + dy
    xw = MAIN[0][0]
    kit.box(m, PALE, (xw - deep / 2, (y0 + y1) / 2, g + (soffit + ctop) / 2), (deep, y1 - y0, ctop - soffit))
    for k in range(14):  # the fascia's ribs
        y = y0 + 0.3 + (y1 - y0 - 0.6) * k / 13
        kit.box(m, "concrete_pale", (xw - deep - 0.03, y, g + (soffit + ctop) / 2), (0.06, 0.2, ctop - soffit - 0.12))
    for y in (y0 + 0.48, y1 - 0.48):  # at each end a brick pier with a pale column let into its face
        kit.box(m, BRICK, (xw - deep + 0.4, y, g + soffit / 2 - 0.15), (0.6, 0.95, soffit + 0.3))
        kit.box(m, "stone_pale", (xw - deep + 0.1, y, g + soffit / 2 - 0.15), (0.06, 0.36, soffit + 0.3))
        kit.box(hit, "steel_grey", (xw - deep + 0.4, y, g + soffit / 2), (0.6, 0.95, soffit))
    kit.box(m, "concrete_pale", (xw - 0.62, 384.2 + dy, g + 2.55), (1.56, 3.2, 0.14))  # the north door's thin slab

    # -- the corner canopy and the east service yard ----------------------------------------------------------
    kit.box(m, "concrete_pale", (-87.95 + dx, 366.3 + dy, g + 2.85), (6.9, 5.8, 0.3))
    for x in (-91.0, -84.9):
        kit.cyl(m, "steel_dark", (x + dx, 363.8 + dy, g), 0.08, 2.7, 10)
    screen = "metal_ribbed_greygreen@0.5,0.5,0.5"
    for x0, yy0, x1, yy1, h in (
        (-66.1, 370.0, -65.9, 394.5, 3.3),
        (-69.93, 370.0, -65.9, 370.2, 3.3),
        (-69.93, 394.3, -65.9, 394.5, 3.3),
    ):
        x0, x1, yy0, yy1 = x0 + dx, x1 + dx, yy0 + dy, yy1 + dy
        kit.prism(m, screen, [(x0, yy0), (x1, yy0), (x1, yy1), (x0, yy1)], g - 0.2, g + h)
    kit.box(m, "frame_dark", (-67.9 + dx, 388.75 + dy, g + 3.45), (4.3, 11.7, 0.3))  # the flat canopy over its north half
    kit.box(m, (0.6, 0.62, 0.63), (-67.6 + dx, 376.0 + dy, g + 1.0), (2.2, 4.0, 2.0))  # plant in the open half
    yard = ((-69.93, 370.0), (-65.9, 370.0), (-65.9, 394.5), (-69.93, 394.5))
    kit.prism(hit, "steel_grey", [(x + dx, y + dy) for x, y in yard],
               g - 0.3, g + 3.6)

    kit.node("lmk_anderson_walls", m, "building", building_id=b["id"])
    kit.prism(hit, "steel_grey", MAIN, g - 0.3, g + MAIN_TOP)
    kit.prism(hit, "steel_grey", WING, g - 0.3, g + WING_TOP)
    kit.collider("lmk_anderson_collision", hit, building_id=b["id"])

    kit.note(
        "main block roof 12.26 m, parapet 12.9 m; north-east wing roof 8.21 m, parapet about 9.1 m; west "
        "canopy top 3.6 m; corner "
        "canopy 3.0 m; service yard screens about 3.3 to 3.6 m; one roof unit",
        "2018 lidar (USGS 3DEP), research/geodata.md",
        "measured",
    )
    kit.note(
        "west wall: seven pairs of 0.9 m window strips on a 6.09 m pitch, the entrance doors 44.5 to 46.5 m "
        "from the north end; "
        "south wall: seven single strips on the upper floors; wing: four pairs on the north, five small "
        "windows on the east, two "
        "doors on the south; one door on the main block's east wall",
        "floor plan, exterior only",
        "measured",
    )
    kit.note(
        "strips run the height of the wall in pale frames with pale panels between the floors; canopy 3.0 x 7.8 m "
        "with a deep ribbed pale fascia on a brick pier at each end, 0.95 m wide with a pale column in its face; "
        "dark band at the top of the wing; dark ribbed screens and a flat dark canopy in the yard; places of the "
        "wing's roof units",
        "PNW campus video frames, Street View and the 2023 aerial (looked at only)",
        "seen",
    )
    kit.note(
        "glass heights of each floor, the north door on the west wall (Street View 2011, within 1.5 m) and "
        "its slab, the corner "
        "canopy's posts, what kind of doors the wing's south openings are, the yard's plant",
        "chosen",
        "guess",
    )
