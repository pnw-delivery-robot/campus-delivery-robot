"""The Classroom Office Building: a three-storey dark brick block with two bands of paired windows, one-storey strips
on its west and east, the green pyramid-roofed entrance pavilion on the east, and the two glazed links (north to
Anderson, south to Potter), each with a hip-roofed entrance block in its middle.

Heights are the 2018 lidar's; where the windows and doors stand on the outer walls is the floor plan's (exterior
only, D-026); what they look like is from PNW's own campus video and Street View, looked at, not copied. Walls stand
on the truth outline, so the pavilion's walls sit 0.6 m inside its eaves. Collision is plain boxes. Simulation only.
"""

import math

BRICK = "brick_red_brown@0.85,0.95,0.95"
PALE = "stone_pale"
GREEN = "roof_green_seam"
SIDE_LIGHT = 0.45  # width of the narrow lights at both ends of a wide upper unit (chosen; their kind is Street View's)
F2, F3 = (6.0, 7.6), (10.6, 12.2)  # sill and head of the two upper window bands
BANDS = ((5.85, 6.0), (10.45, 10.6))  # pale sill courses; over the windows only small pale blocks at the heads
ROOF, PARAPET, STAIR_TOP, LOW = 14.25, 0.6, 17.4, 4.9

# the tall block's walls: 2018 lidar (first returns across each wall, all along it); it is 50.6 m wide, as on the floor
# plan (exterior only). OpenStreetMap has its west face 1.57 m too far out, its east one 0.95 m too far in
XW, XE = -131.56, -80.9
XN = -99.9  # the east wall of the part that reaches north (last roof point -100.0)
STAIR_W, STAIR_E = -125.2, -115.9  # the north-west stair block
XS = -137.45  # the one-storey strip's west wall
# the tall block, counter-clockwise from its south-west corner
T = [
    (XW, 256.09),
    (-90.95, 256.09),
    (-90.95, 253.29),
    (XE, 253.29),
    (XE, 308.29),
    (XN, 308.29),
    (XN, 314.29),
    (STAIR_E, 314.29),
    (STAIR_E, 312.44),
    (STAIR_W, 312.44),
    (STAIR_W, 308.29),
    (XW, 308.29),
]


def units(first, pitch, w, n):
    return [(first + i * pitch, first + i * pitch + w) for i in range(n)]


# upper-floor windows (both floors alike), metres along each wall of T from its first corner
UPPER = {
    0: [(1.04, 2.47), (5.37, 6.8)] + units(7.6, 3.05, 2.24, 11),
    2: [(7.93, 9.36)],
    3: [(1.28, 2.71), (8.21, 9.64)] + units(10.45, 3.16, 2.35, 12) + [(48.37, 49.8), (52.85, 54.28)],
    4: [(0.96, 2.39), (5.28, 6.71)] + units(7.52, 3.05, 2.24, 4),
    6: [(0.85, 3.29), (6.85, 9.6), (12.65, 15.08)],
    8: [(0.7, 2.13)],
    10: [(0.1, 1.45), (4.15, 5.57)],
    11: [(1.02, 2.45), (5.51, 6.94)] + units(7.74, 3.16, 2.35, 12) + [(45.67, 47.1), (50.15, 51.58)],
}


def build(kit):
    b = kit.building("Classroom Office")
    g = b["ground_u"]
    kit.replaces_building(b)
    m, links, hit = kit.mesh(), kit.mesh(), kit.mesh()

    def wins(spans, z0, z1, **kw):
        kw = dict(dict(frame="frame_dark", recess=0.1), **kw)
        return [
            dict(
                s0=a,
                s1=c,
                z0=g + z0,
                z1=g + z1,
                cols=2 if c - a > 1.8 and "cols" not in kw else kw.get("cols", 1),
                **{k: v for k, v in kw.items() if k != "cols"},
            )
            for a, c in spans
        ]

    def zones(*bands):
        return [(g + a, g + c, mat) for a, c, mat in bands]

    def wall(x0, y0, x1, y1, h):
        kit.prism(m, BRICK, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], g - 0.3, g + h, top=PALE)

    # -- the three-storey block ---------------------------------------------------------------------------------
    bands = zones(*[(a, c, PALE) for a, c in BANDS])
    edges = {
        i: dict(openings=wins(s, *F2, frame="frame_white", cols=1) + wins(s, *F3, frame="frame_white", cols=1))
        for i, s in UPPER.items()
    }
    edges[0]["openings"] += wins(units(26.41, 3.05, 1.32, 5), 1.0, 2.6)
    edges[0]["openings"] += [
        dict(s0=s, s1=s + 1.0, z0=g, z1=g + 2.15, fill="door", door="door_grey", frame="frame_grey", recess=0.06)
        for s in (20.43, 23.43)
    ]
    edges[6]["openings"] += wins([(0.87, 3.3), (6.85, 9.6), (12.65, 14.2)], 1.0, 2.8)
    # the ground floor's glass walls stand back under the floor above, two bays of six lights a side (floor plan)
    edges[3]["openings"] += wins([(29.5, 38.1), (38.9, 47.5)], 0.1, 3.0, cols=6, recess=0.9)
    edges[11]["openings"] += wins([(1.0, 6.9)], 0.1, 3.0, cols=4, recess=0.9) + wins([(7.8, 15.75)], 0.1, 3.0, cols=6, recess=0.9)
    kit.shell(
        m,
        None,
        T,
        g - 0.3,
        g + ROOF + PARAPET,
        BRICK,
        edges=edges,
        parapet=PARAPET,
        zones=bands,
        coping="aluminium",
        roof="roof_gravel",
    )
    for i, spans in UPPER.items():  # small pale blocks at both ends of every upper window's head
        (ax, ay), (bx, by) = T[i], T[(i + 1) % len(T)]
        L = math.hypot(bx - ax, by - ay)
        d = ((bx - ax) / L, (by - ay) / L)
        yaw = math.degrees(math.atan2(d[1], d[0]))
        for head in (F2[1], F3[1]):
            for a, c in spans:
                for s_ in (a, c):
                    at = (ax + s_ * d[0] + 0.03 * d[1], ay + s_ * d[1] - 0.03 * d[0], g + head + 0.1)
                    kit.box(m, PALE, at, (0.32, 0.1, 0.22), yaw, faces=[(0, -1, 0), (0, 0, 1), (1, 0, 0), (-1, 0, 0)])
        for z0, z1 in (F2, F3):  # the wide units: three lights, narrow, wide, narrow (Street View); singles one light
            for a, c in spans:
                if c - a <= 1.8:
                    continue
                for s_ in (a + SIDE_LIGHT, c - SIDE_LIGHT):
                    at = (ax + s_ * d[0] - 0.07 * d[1], ay + s_ * d[1] + 0.07 * d[0], g + (z0 + z1) / 2)
                    kit.box(m, "frame_white", at, (0.05, 0.06, z1 - z0), yaw, faces=[(0, -1, 0)])
    stair = [(STAIR_W, 307.7), (STAIR_E, 307.7), (STAIR_E, 312.44), (STAIR_W, 312.44)]
    kit.prism(m, BRICK, stair, g + ROOF, g + STAIR_TOP, top="roof_membrane_dark")
    for x, y in [(-116.0, 270.0 + 3.5 * i) for i in range(5)] + [
        (-90.5, 271.5)
    ]:  # the row of small roof units, and one more
        kit.box(m, "steel_grey", (x, y, g + ROOF + 0.5), (1.0, 1.2, 1.0))
    yard = [(-117.5, 250.0), (-105.5, 250.0), (-105.5, 253.6), (-117.5, 253.6)]  # the walled yard south of the block
    wall(-117.5, 250.0, -105.5, 250.24, 3.1)
    wall(-117.5, 253.36, -105.5, 253.6, 3.1)
    wall(-117.5, 250.0, -117.26, 253.6, 3.1)
    wall(-105.74, 250.0, -105.5, 253.6, 3.1)
    kit.prism(hit, "steel_grey", yard, g - 0.3, g + 3.1)

    # -- one-storey strips ---------------------------------------------------------------------------------------
    low = zones((-0.3, 0.45, PALE), (1.5, 1.62, PALE), (2.7, 2.82, PALE), (LOW - 0.3, LOW, PALE))  # banded piers
    west = [(XS, 256.0), (XW, 256.0), (XW, 292.49), (XS, 292.49)]
    w_ops = wins(units(1.45, 3.15, 2.34, 9) + [(29.81, 31.23), (34.28, 35.7)], 0.9, 3.9, rows=2)
    kit.shell(
        m,
        None,
        west,
        g - 0.3,
        g + LOW,
        BRICK,
        edges={3: dict(openings=w_ops)},
        parapet=0.3,
        zones=low,
        open_edges=(1,),
        coping="aluminium",
    )
    pe, pn, pw, ps = (-67.65, 267.8), (-72.9, 273.05), (-78.15, 267.8), (-72.9, 262.55)  # the pavilion's wall corners
    east = [
        (XE, 253.5),
        (-76.63, 253.5),
        (-76.63, 259.39),
        (-72.83, 259.39),
        (-72.83, 262.62),
        pe,
        (-72.83, 272.98),
        (-72.83, 276.39),
        (-76.63, 276.39),
        (-76.68, 282.54),
        (XE, 282.49),
    ]
    e_edges = {
        3: dict(openings=wins([(0.9, 2.9)], 0.9, 3.9, rows=2)),
        6: dict(openings=wins([(0.5, 2.6)], 0.9, 3.9, rows=2)),
        8: dict(
            openings=[
                dict(
                    s0=0.8,
                    s1=5.9,
                    z0=g,
                    z1=g + 2.7,
                    fill="door",
                    door="glass_dark",
                    frame="frame_dark",
                    cols=4,
                    rows=2,
                    recess=0.9,
                )
            ]
        ),
    }
    kit.shell(
        m,
        None,
        east,
        g - 0.3,
        g + LOW,
        BRICK,
        edges=e_edges,
        parapet=0.3,
        zones=low,
        open_edges=(4, 5, 10),
        coping="aluminium",
    )
    kit.sign(  # a white board of two lines over the doors, about 2.6 by 1 m
        m,
        "CLASSROOM\nOFFICE BUILDING",
        (-76.64, 278.15),
        (-76.66, 280.75),
        g + 2.95,
        g + 3.95,
        rgb=(0.05, 0.05, 0.05),
        back=(0.85, 0.85, 0.82),
        px_per_m=140,
    )

    # -- the entrance pavilion: a square turned 45 degrees, glazed to the east, under a green pyramid ---------
    side = math.dist(ps, pe)
    glass = [dict(s0=0.75, s1=side - 0.75, z0=g + 0.45, z1=g + 4.2, frame="frame_dark", cols=4, rows=2, recess=0.12)]
    pav = zones((-0.3, 0.45, PALE), (4.6, 4.9, PALE), (6.75, 7.0, PALE))
    kit.shell(
        m,
        None,
        [ps, pe, pn, pw],
        g - 0.3,
        g + 7.0,
        BRICK,
        edges={0: dict(openings=glass), 1: dict(openings=glass)},
        zones=pav,
        coping=None,
    )
    kit.hip_roof(
        m, GREEN, (-72.9, 267.8), (side, side), 45.0, g + 7.0, 2.9, overhang=0.42, fascia=0.15, soffit="frame_white"
    )

    # -- the low north-east block and its two walled yards --------------------------------------------------
    ne = [(XN, 308.29), (XE, 308.29), (XE, 314.29), (XN, 314.29)]
    kit.shell(m, None, ne, g - 0.3, g + 5.1, BRICK, parapet=0.3, open_edges=(0, 3), coping="aluminium")
    for x0, y0, x1, y1, h in ((-99.53, 314.29, -90.23, 321.5, 3.5), (-90.23, 314.29, XE, 320.59, 2.3)):
        wall(x0, y1 - 0.24, x1, y1, h)
        wall(x1 - 0.24, y0, x1, y1, h)
        wall(x0, y0, x0 + 0.24, y1, h)
        kit.prism(hit, "steel_grey", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], g - 0.3, g + h)
    kit.box(m, (0.42, 0.5, 0.56), (-95.5, 317.9, g + 1.5), (4.8, 3.8, 3.0))  # the cooling unit in the taller yard

    # -- the links: glazed corridors under green gables, a hip-roofed entrance block in the middle of each ----
    def corridor(ring, eaves, rise, e_spans, w_spans, open_edges, south=None, through=None):
        """A glazed link; e_spans along its east wall from the south end, w_spans along its west wall from the north
        end. through=(y0, y1): an entrance block the link runs through, there the link is cut in two and open to it."""
        (x0, y0), (x1, y1) = ring[0], ring[2]
        if through:
            ta, tb = through
            for ya, yb, oe in ((y0, ta, tuple(open_edges) + (2,)), (tb, y1, tuple(open_edges) + (0,))):
                es = [(a - (ya - y0), c - (ya - y0)) for a, c in e_spans if c - (ya - y0) > 0.3 and a - (ya - y0) < yb - ya - 0.3]
                ws = [(a - (y1 - yb), c - (y1 - yb)) for a, c in w_spans if c - (y1 - yb) > 0.3 and a - (y1 - yb) < yb - ya - 0.3]
                corridor([(x0, ya), (x1, ya), (x1, yb), (x0, yb)], eaves, rise, es, ws, sorted(set(oe)),
                         south if ya == y0 else None)
            return
        cz = zones((-0.3, 0.45, PALE), (1.2, 1.3, PALE), (2.0, 2.1, PALE), (eaves - 0.25, eaves, PALE))
        ed = {1: dict(openings=wins(e_spans, 0.6, eaves - 0.45)), 3: dict(openings=wins(w_spans, 0.6, eaves - 0.45))}
        if south:
            ed[0] = dict(openings=wins(south, 0.0, 2.3, cols=2))
        kit.shell(
            links,
            None,
            ring,
            g - 0.3,
            g + eaves,
            BRICK,
            edges=ed,
            zones=cz,
            open_edges=open_edges,
            coping=None,
            roof="ceiling",
        )
        kit.gable_roof(
            links,
            GREEN,
            ((x0 + x1) / 2, (y0 + y1) / 2),
            (y1 - y0, x1 - x0),
            90.0,
            g + eaves,
            rise,
            overhang=0.3,
            fascia=0.15,
            gable=BRICK,
            soffit="frame_white",
        )
        kit.prism(hit, "steel_grey", ring, g - 0.3, g + eaves + rise)

    def entrance(x0, y0, x1, y1, top, rise, link=None):
        """A hip-roofed entrance block with glazed doors east and west; link=(xa, xb, eaves): the corridor that runs
        through it north and south, an open way in both its walls (the doors open into it, not onto a wall)."""
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        L = y1 - y0
        door = [
            dict(
                s0=L / 2 - 1.0,
                s1=L / 2 + 1.0,
                z0=g,
                z1=g + 2.5,
                fill="door",
                door="glass_dark",
                frame="frame_dark",
                cols=2,
                rows=2,
                recess=0.12,
            )
        ]
        edges = {1: dict(openings=door), 3: dict(openings=door)}
        if link:
            xa, xb, ez = link
            way = [dict(s0=xa - x0, s1=xb - x0, z0=g - 0.3, z1=g + ez, fill="hole", recess=0.24)]
            edges[0] = dict(openings=way)
            edges[2] = dict(openings=[dict(o, s0=x1 - xb, s1=x1 - xa) for o in way])
        kit.shell(
            links,
            None,
            ring,
            g - 0.3,
            g + top,
            BRICK,
            edges=edges,
            zones=zones((-0.3, 0.45, PALE), (top - 0.25, top, PALE)),
            coping=None,
            roof="ceiling",
        )
        kit.hip_roof(
            links,
            GREEN,
            ((x0 + x1) / 2, (y0 + y1) / 2),
            (x1 - x0, y1 - y0),
            0.0,
            g + top,
            rise,
            overhang=0.4,
            fascia=0.15,
            soffit="frame_white",
        )
        kit.prism(hit, "steel_grey", ring, g - 0.3, g + top + rise)

    corridor(
        [(-118.33, 314.29), (-114.33, 314.29), (-114.33, 334.39), (-118.33, 334.39)],
        3.2,
        1.2,
        [(0.71, 1.93), (2.69, 4.98), (8.74, 10.98), (11.74, 13.87), (14.64, 16.77), (17.54, 18.75)],
        [(1.37, 2.59), (3.35, 5.49), (6.25, 8.39), (9.14, 11.38), (15.14, 17.43), (18.19, 19.41)],
        (0, 2),
        through=(319.3, 323.1),
    )
    entrance(-119.53, 319.3, -113.13, 323.1, 4.6, 1.85, link=(-118.33, -114.33, 3.2))
    # beside the north part of the block the link runs on to the stair block's wall
    south_end = [(-118.33, 312.44), (STAIR_E, 312.44), (STAIR_E, 314.29), (-118.33, 314.29)]
    cz = zones((-0.3, 0.45, PALE), (1.2, 1.3, PALE), (2.0, 2.1, PALE), (2.95, 3.2, PALE))
    kit.shell(links, None, south_end, g - 0.3, g + 3.2, BRICK, zones=cz, open_edges=(0, 1, 2), coping=None, roof="ceiling")
    kit.gable_roof(links, GREEN, (-116.33, 313.365), (1.85, 4.0), 90.0, g + 3.2, 1.2, overhang=0.3, fascia=0.15,
                   gable=BRICK, soffit="frame_white")
    kit.prism(hit, "steel_grey", south_end, g - 0.3, g + 4.4)
    corridor(
        [(-81.53, 228.59), (-77.13, 228.59), (-77.13, 239.79), (-81.53, 239.79)],
        3.3,
        1.3,
        [(3.8, 5.33), (6.24, 8.37), (9.29, 11.0)],
        [(0.2, 1.93), (2.85, 4.98), (5.89, 7.42), (8.33, 10.47)],
        (2,),
        south=[(0.48, 2.92)],
    )
    corridor(
        [(-83.83, 244.69), (-79.33, 244.69), (-79.33, 253.4), (-83.83, 253.4)],
        3.3,
        1.3,
        [(0.2, 2.02), (2.93, 5.07), (5.98, 7.05)],
        [(1.27, 2.48), (3.4, 5.53), (6.45, 8.5)],
        (0, 2),
    )
    entrance(-85.03, 239.79, -77.13, 244.69, 4.8, 2.05)

    kit.node("lmk_cob_walls", m, "building", building_id=b["id"])
    kit.node("lmk_cob_links", links, "building", building_id=b["id"])
    kit.prism(hit, "steel_grey", T, g - 0.3, g + ROOF + PARAPET)
    kit.prism(hit, "steel_grey", stair, g + ROOF, g + STAIR_TOP)
    kit.prism(hit, "steel_grey", west, g - 0.3, g + LOW)
    kit.prism(hit, "steel_grey", east, g - 0.3, g + LOW)
    kit.prism(hit, "steel_grey", [ps, pe, pn, pw], g - 0.3, g + 7.0)
    tip = [(-72.83, 261.99), (-67.03, 267.99), (-72.83, 273.49)]  # collision follows the truth outline's tip (the eaves)
    kit.prism(hit, "steel_grey", tip, g - 0.3, g + 7.0)
    kit.prism(hit, "steel_grey", ne, g - 0.3, g + 5.1)
    kit.collider("lmk_cob_collision", hit, building_id=b["id"])

    kit.note("the ground floor's two glass walls: east y 282.8 to 300.8, west y 292.5 to 307.3, two bays each, 0.9 to 1.0 m behind "
             "the face; no windows north of the east one", "floor plan, exterior only", "measured")
    kit.note("their sill 0.1 m and head 3.0 m", "chosen", "guess")
    kit.note(
        "three-storey block: roof 14.25 m, parapet 14.85 m, north-west stair block 17.4 m; one-storey strips "
        "4.9 m, north-east "
        "block 5.1 m, yard walls 3.5 and 2.3 m; pavilion eaves 7.1 m, apex 10.0 m; links: eaves 3.2 to 3.3 "
        "m, ridges 4.4 to 4.6 m, "
        "entrance blocks 4.6 and 4.8 m with apexes 6.6 and 7.0 m; walled yard 3.1 m south of the block; roof units and the "
        "cooling unit in the north yard",
        "2018 lidar (USGS 3DEP), 2023 aerial (Indiana GIO, CC0)",
        "measured",
    )
    kit.note(
        "the three-storey block's walls: west x -131.56, east -80.9, the part that reaches north from -99.9 to -115.9, the "
        "stair block to -125.2; the strip's west wall -137.45. Last roof points: west -131.6, east -80.9 (parapet 15.6 m to "
        "there, bare ground from -80.75), north part -100.0, stair block -125.0 to -115.7, strip -137.5; the links stay on "
        "OpenStreetMap's line (their eaves read 0.7 m, north link, and 1.3 m, south link, further west)",
        "2018 lidar (USGS 3DEP), first returns across each wall in bins of 0.25 m",
        "measured",
    )
    kit.note(
        "where the windows and doors stand along every outer wall: paired units 2.35 m wide on a 3.16 m "
        "pitch with 1.4 m singles "
        "at the ends, both upper floors alike; the windows of the strips, pavilion and links; the main doors "
        "in the east strip",
        "floor plan, exterior only",
        "measured",
    )
    kit.note(
        "window bands: sills 6.0 and 10.6 m on thin pale courses, heads 7.6 and 12.2 m marked by small pale blocks "
        "at each window's ends, no course; dark red-brown brick; large dark windows on the east ground floor north "
        "of the entrance; large "
        "dark windows and a pale base on the strips; green standing-seam roofs; a white name board of two lines "
        "over the main doors",
        "PNW campus video frames and Street View (looked at only), scaled by the lidar heights",
        "seen",
    )
    kit.note(
        "each wide upper window is three lights, a narrow one at each end of a wide middle one; the end singles are one "
        "light; both upper bands alike (east face, Jul 2011)",
        "Street View, looked at only (worlds_src/street_view/pass3_guesses.yaml sv3-22)",
        "seen",
    )
    kit.note(
        "the narrow lights' width (0.45 m); heights of the ground-floor windows and doors, the two grey doors' places on the south wall, doors "
        "on both sides of "
        "each link's entrance block, the pavilion's glazing height and its wall 0.6 m inside the eaves",
        "chosen",
        "guess",
    )
