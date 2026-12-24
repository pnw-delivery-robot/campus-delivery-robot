"""C.H. Lawshe Hall, the whole building.

A three-storey block of cream concrete: two ribbons of deep-set windows with short fins between them, wide plain
bands above and below, over a dark brick ground floor set back under the overhang. A two-storey wing on the west
stands over an open ground floor (the truth layer's, kept clear), with a low canopy on brick piers in front of it.
Two windowless brick stair blocks stand out of the north and south faces, the north one a little higher.
Where every window is: the outer wall line of the floor plans ("floor plan, exterior only"), laid on the truth
outline; heights: the 2018 lidar; looks: public photos and the 2023 aerial, looked at, never copied.
Simulation only.
"""
import math

import numpy as np

# the truth outline, campus metres (the upper floors' face; the 2018 lidar's roof edges agree within 0.7 m)
MAIN = [(-88.8, -186.3), (-88.8, -124.65), (-111.13, -124.65), (-111.13, -127.4), (-118.33, -127.4),
        (-118.33, -183.3), (-111.73, -183.3), (-111.73, -186.3)]
WING = [(-118.33, -139.3), (-121.63, -139.3), (-121.63, -140.7), (-125.83, -140.7), (-125.83, -169.6),
        (-121.73, -169.6), (-121.73, -171.1), (-118.33, -171.1)]
STAIR_N = [(-111.13, -125.65), (-107.63, -125.65), (-107.63, -119.4), (-111.13, -119.4)]
STAIR_S = [(-111.83, -190.7), (-107.43, -190.7), (-107.43, -185.3), (-111.83, -185.3)]
OPEN_X = -121.68                     # the open ground floor's inner edge (truth layer), y -140.75 .. -169.6
OPEN_Y = (-169.6, -140.75)
SB = 1.0                             # ground floor set back under the overhang on the north, east and south
GROUND = [(-89.8, -185.3), (-89.8, -125.65), (-111.13, -125.65), (-111.13, -128.4), (-119.33, -128.4),
          (-119.33, OPEN_Y[1]), (OPEN_X, OPEN_Y[1]), (OPEN_X, OPEN_Y[0]), (-119.33, OPEN_Y[0]), (-119.33, -182.3),
          (-112.73, -182.3), (-112.73, -185.3)]
CANOPY = (-128.2, -125.83, -169.0, -141.0)    # x0, x1, y0, y1: the low roof in front of the wing (lidar, plan)
# heights above the ground (2018 lidar, medians): roof edges 12.9, wing 8.85, stair blocks 13.6 and 13.3,
# the canopy 3.8; the overhang's underside 3.0 (truth layer's clear height); window rows from the photos
SOFFIT, TOP, WING_TOP, STAIR_TOP_N, STAIR_TOP_S, CANOPY_TOP = 3.0, 12.9, 8.85, 13.6, 13.3, 3.8
PARAPET = 0.45
ROWS = {2: (5.1, 6.3), 3: (9.15, 10.35)}
WIN_W, FIN_W, FIN_D = 1.45, 0.24, 0.30
# "floor plan, exterior only": per face (from, to), floor: (first window's start along the face, count, pitch)
FACES = {
    "E": (MAIN[0], MAIN[1], {2: (0.58, 30, 2.025), 3: (0.58, 30, 2.025)}),
    "N": (MAIN[1], (-107.63, -124.65), {2: (0.43, 9, 2.055), 3: (0.43, 9, 2.055)}),
    "S": ((-107.43, -186.3), MAIN[0], {2: (0.10, 9, 2.055), 3: (0.10, 9, 2.055)}),
    "Wn": (MAIN[4], (-118.33, -139.3), {2: (0.05, 6, 2.025), 3: (0.05, 6, 2.025)}),
    "Wmid": ((-118.33, -139.3), (-118.33, -171.1), {3: (0.30, 15, 2.025)}),      # over the wing: floor 3 only
    "Ws": ((-118.33, -171.1), MAIN[5], {2: (0.82, 6, 2.025), 3: (0.90, 6, 2.025)}),
    "wingN1": (WING[0], WING[1], {2: (0.95, 1, 2.0)}),
    "wingN2": (WING[2], WING[3], {2: (1.35, 1, 2.0)}),
    "wingW": (WING[3], WING[4], {2: (0.74, 14, 2.025)}),
    "wingS1": (WING[4], WING[5], {2: (1.30, 1, 2.0)}),
    "wingS2": (WING[6], WING[7], {2: (0.95, 1, 2.0)}),
}
SLOTS = (-125.85, -185.2)                       # narrow windows in the notch walls beside the stair blocks
ENTRY_E = (-163.0, -146.0)                      # east entrance bay: the paved forecourt on the aerial
DOORS_NS = ((-112.6, -111.5), (-107.1, -106.0))  # stair-hall doors either side of each stair block, x


def cream(kit):
    return kit.mat("concrete_light@1.1,1.04,0.9")


def wall(kit, m, p0, p1, z0, z1, mat, openings=()):
    if math.dist(p0, p1) > 1e-6:
        kit.facade(m, mat, p0, p1, z0, z1, openings)


def inset(ring, t, keep=()):
    """A counter-clockwise ring moved inward by t, but for the edges `keep`, which stay."""
    out, n = [], len(ring)
    for i in range(n):
        p, a, b = np.array(ring[i]), np.array(ring[i - 1]), np.array(ring[(i + 1) % n])
        d1, d2 = (p - a) / np.linalg.norm(p - a), (b - p) / np.linalg.norm(b - p)
        n1, n2 = np.array((-d1[1], d1[0])), np.array((-d2[1], d2[0]))
        t1, t2, c = (0.0 if (i - 1) % n in keep else t), (0.0 if i in keep else t), float(n1 @ n2)
        k = 1 - c * c                                    # the point t1 in from one edge and t2 in from the other
        out.append(tuple(p + (((t1 - c * t2) * n1 + (t2 - c * t1) * n2) / k if k > 1e-6 else min(t1, t2, key=abs) * n1)))
    return out


def roof_top(kit, m, ring, z_top, z_roof, wall_mat, roof_mat, open_edges=(), t=0.3, cap="concrete_pale"):
    """Coping over the walls of a ring, the parapet's inner face down to the roof, the roof itself. At the edges
    open_edges a higher block stands on the line: no parapet there, and the roof runs up to its wall."""
    inner = inset(ring, t, open_edges)
    n = len(ring)
    for i in range(n):
        j = (i + 1) % n
        if i in open_edges:
            continue
        a, b, c, d = ring[i], ring[j], inner[j], inner[i]
        m.quad(kit.mat(cap), (*a, z_top), (*b, z_top), (*c, z_top), (*d, z_top), (0, 0, 1))
        wall(kit, m, c, d, z_roof, z_top, wall_mat)
    kit.cap(m, roof_mat, inner, z_roof, True)


def ribbon(kit, m, p0, p1, first, count, pitch, z0, z1, fins=True):
    """Window openings and the short fins between them along a face."""
    L = math.dist(p0, p1)
    d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
    nrm = (d[1], -d[0])
    yaw = math.degrees(math.atan2(d[1], d[0]))
    ops = []
    for i in range(count):
        s0 = max(0.08, first + i * pitch)
        s1 = min(L - 0.08, s0 + WIN_W)
        ops.append(dict(s0=s0, s1=s1, z0=z0, z1=z1, recess=0.28, frame="frame_bronze", fw=0.06, reveal=cream(kit)))
        if fins and i < count - 1:
            s = s1 + (pitch - WIN_W) / 2
            if s < L - 0.3:
                c = (p0[0] + s * d[0] + FIN_D / 2 * nrm[0], p0[1] + s * d[1] + FIN_D / 2 * nrm[1])
                kit.box(m, cream(kit), (*c, (z0 - 0.35 + z1 + 0.05) / 2), (FIN_W, FIN_D, z1 - z0 + 0.4), yaw)
    return ops


def build(kit):
    b = kit.building("Lawshe")
    kit.replaces_building(b)
    g = float(b["ground_u"])
    brick = "brick_dark_brown@1.18,1.02,0.98"
    pale = "concrete_light@1.12,1.1,1.04"
    roof = "roof_membrane@0.9,0.9,0.9"
    upper, ground, stairs, top, hit = (kit.mesh() for _ in range(5))

    # -- the upper floors: cream walls with two window ribbons ----------------------------------------------------
    for key, (p0, p1, floors) in FACES.items():
        z_top = WING_TOP if key.startswith("wing") else TOP
        z_bot = WING_TOP - PARAPET - 0.1 if key == "Wmid" else SOFFIT     # from just under the wing's roof
        ops = []
        for fl, (first, count, pitch) in floors.items():
            ops += ribbon(kit, upper, p0, p1, first, count, pitch, g + ROWS[fl][0], g + ROWS[fl][1])
        wall(kit, upper, p0, p1, g + z_bot, g + z_top, cream(kit), ops)
    for i in (1, 5):                                                     # the wing's two short jogs
        wall(kit, upper, WING[i], WING[i + 1], g + SOFFIT, g + WING_TOP, cream(kit))
    for p0, p1, y in (((-111.13, -124.65), (-111.13, -127.4), SLOTS[0]), ((-111.73, -183.3), (-111.73, -186.3), SLOTS[1])):
        s = abs(y - p0[1])
        ops = [dict(s0=s - 0.3, s1=s + 0.3, z0=g + z0, z1=g + z1, recess=0.2, frame="frame_bronze", fw=0.05)
               for z0, z1 in ROWS.values()]
        wall(kit, upper, p0, p1, g + SOFFIT, g + TOP, cream(kit), ops)
    wall(kit, upper, MAIN[3], MAIN[4], g + SOFFIT, g + TOP, cream(kit))
    wall(kit, upper, MAIN[5], MAIN[6], g + SOFFIT, g + TOP, cream(kit))
    for ring in (MAIN, WING):                                            # the overhang's underside
        kit.cap(upper, "concrete_light@0.95,0.93,0.88", ring, g + SOFFIT, False)
    # where the ground floor stands 1 m out of the upper floors (beside the wing, in the south notch): its own flat roof
    for (xa, ya), (xb, yb) in ((GROUND[4], (MAIN[4][0], WING[0][1])), (GROUND[9], (MAIN[4][0], WING[7][1])),
                               (GROUND[11], MAIN[6])):
        kit.cap(top, roof, [(xa, ya), (xb, ya), (xb, yb), (xa, yb)], g + SOFFIT, True)
    # the top band's drip: a shadow line 0.4 m under the coping all round
    for ring, z, open_i in ((MAIN, TOP, ()), (WING, WING_TOP, (7,))):
        for i in range(len(ring)):
            if i in open_i:
                continue
            a, c = ring[i], ring[(i + 1) % len(ring)]
            L = math.dist(a, c)
            yaw = math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))
            nx, ny = (c[1] - a[1]) / L, -(c[0] - a[0]) / L
            kit.box(upper, "concrete_light@0.75,0.73,0.68", ((a[0] + c[0]) / 2 + 0.01 * nx, (a[1] + c[1]) / 2 + 0.01 * ny,
                                                             g + z - PARAPET - 0.03), (L, 0.02, 0.05), yaw)
    roof_top(kit, top, MAIN, g + TOP, g + TOP - PARAPET, cream(kit), roof)
    roof_top(kit, top, WING, g + WING_TOP, g + WING_TOP - PARAPET, cream(kit), roof, open_edges=(7,))
    for x, y, sx, sy, h in ((-104.4, -146.2, 1.4, 0.9, 0.7), (-107.9, -150.6, 0.8, 0.8, 0.5),
                            (-107.4, -163.0, 0.8, 1.0, 0.5),
                            (-122.2, -146.0, 1.2, 0.8, 0.6)):
        z = g + (WING_TOP if x < -118.33 else TOP) - PARAPET
        kit.box(top, "steel_grey", (x, y, z + h / 2), (sx, sy, h))

    # -- the stair blocks: dark brick, no windows ------------------------------------------------------------------
    # where a stair block stands against the ground floor (its side on the ground floor's edge) the two are one
    # volume: that side is drawn from the overhang's underside up only (the ground floor's collision is an open ring,
    # see below, so the landmark kit's join rule cannot tell this join from the walk under the overhang)
    for ring, h, joined in ((STAIR_N, STAIR_TOP_N, 0), (STAIR_S, STAIR_TOP_S, 2)):
        for i in range(4):
            wall(kit, stairs, ring[i], ring[(i + 1) % 4], g + SOFFIT if i == joined else g - 0.3, g + h, brick)
        roof_top(kit, stairs, ring, g + h, g + h - 0.5, brick, roof, t=0.25)

    # -- the ground floor: dark brick set back under the overhang -------------------------------------------------
    gz0, gz1 = g - 0.3, g + SOFFIT
    gl = dict(recess=0.12, frame="frame_dark", fw=0.06)
    for i, (a, c) in enumerate(zip(GROUND, GROUND[1:] + GROUND[:1])):
        L = math.dist(a, c)
        ops = []
        if i == 0:                                                       # east: the main entrance bay
            s0, s1 = ENTRY_E[0] - a[1], ENTRY_E[1] - a[1]
            ops = [dict(s0=s0 + d - 1.0, s1=s0 + d + 1.0, z0=g, z1=g + 2.45, cols=2, rows=1, leaf=True, **gl) for d in (2.0, 15.0)]
            ops += [dict(s0=s0 + d - 1.0, s1=s0 + d + 1.0, z0=g + 0.9, z1=g + 2.45, cols=2, **gl) for d in (6.5, 10.5)]
            wall(kit, ground, a, (a[0], a[1] + s0), gz0, gz1, brick)
            wall(kit, ground, (a[0], a[1] + s0), (a[0], a[1] + s1), gz0, gz1, pale,
                 [dict(o, s0=o["s0"] - s0, s1=o["s1"] - s0)
                                                                                    for o in ops])
            wall(kit, ground, (a[0], a[1] + s1), c, gz0, gz1, brick)
            continue
        if i == 1:                                                       # north: a door just east of the stair block
            x0, x1 = DOORS_NS[1]
            ops = [dict(s0=a[0] - x1, s1=a[0] - x0, z0=g, z1=g + 2.15, fill="door", door="door_dark", **gl)]
            wall(kit, ground, a, (-107.63, a[1]), gz0, gz1, brick, [o for o in ops if o["s1"] < a[0] + 107.63])
            continue
        if i == 3:                                                       # the notch: a door in the inside corner
            ops = [dict(s0=0.25, s1=1.25, z0=g, z1=g + 2.15, fill="door", door="door_dark", **gl)]
        if i == 6:                                                       # west front, behind the open ground floor
            doors = [dict(s0=s, s1=s + 2.6, z0=g, z1=g + 2.4, cols=2, leaf=True, **gl) for s in (1.0, 5.2)]
            dark = [dict(s0=s, s1=s + 1.0, z0=g + 0.5, z1=g + 2.4, **gl) for s in (1.4, 3.0, 4.6, 6.2, 7.8)]
            m0, m1 = (a[0], a[1] - 10.0), (a[0], a[1] - 19.0)
            wall(kit, ground, a, m0, gz0, gz1, brick)                    # brick at both ends, the pale block between
            wall(kit, ground, m0, m1, gz0, gz1, pale, doors)
            wall(kit, ground, m1, c, gz0, gz1, brick, dark)
            continue
        if i == 10:                                                      # the south notch: a door in the inside corner
            ops = [dict(s0=L - 1.25, s1=L - 0.25, z0=g, z1=g + 2.15, fill="door", door="door_dark", **gl)]
        if i == 11:                                                      # south: a door just east of the stair block
            x0, x1 = DOORS_NS[1]
            wall(kit, ground, a, (-111.83, a[1]), gz0, gz1, brick)
            wall(kit, ground, (-107.43, a[1]), c, gz0, gz1, brick,
                 [dict(s0=x0 + 107.43, s1=x1 + 107.43, z0=g, z1=g + 2.15, fill="door", door="door_dark", **gl)])
            continue
        wall(kit, ground, a, c, gz0, gz1, brick, ops)

    # the ground under the overhang, between the set-back wall and the upper floors' line: a concrete strip (the ground
    # layer's slab under a building goes when its rooms are drawn, which left holes here), 2 cm up
    o = 0.3                                                              # past the upper floors' line: the slab's own edge
    for xa, ya, xb, yb in ((GROUND[0][0], MAIN[0][1] - o, MAIN[0][0] + o, MAIN[1][1] + o),                   # east
                           (STAIR_N[1][0], GROUND[1][1], GROUND[1][0], MAIN[1][1] + o),                      # north
                           (STAIR_S[1][0], MAIN[0][1] - o, GROUND[0][0], GROUND[0][1]),                      # south
                           (GROUND[11][0], MAIN[0][1] - o, STAIR_S[0][0], GROUND[11][1]),
                           (GROUND[4][0], GROUND[3][1], GROUND[3][0], MAIN[3][1] + o),                       # the notches
                           (GROUND[9][0], MAIN[5][1] - o, GROUND[10][0], GROUND[10][1]),
                           (WING[1][0], OPEN_Y[1], GROUND[5][0], WING[0][1] + o),      # beside the wing
                           (WING[6][0], WING[6][1] - o, GROUND[8][0], OPEN_Y[0])):
        kit.cap(ground, pale, [(xa, ya), (xb, ya), (xb, yb), (xa, yb)], g + 0.02, True)

    # -- the low canopy in front of the wing, on brick piers -------------------------------------------------------
    x0, x1, y0, y1 = CANOPY
    cring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    kit.slab(ground, "concrete_light@1.0,0.98,0.92", cring, g + CANOPY_TOP - 0.45, g + CANOPY_TOP,
             soffit="concrete_light@0.95,0.93,0.88")
    piers = [(x0 + 0.3, y) for y in np.linspace(y0 + 0.3, y1 - 0.3, 5)]
    for x, y in piers:
        kit.box(ground, brick, (x, y, (g - 0.3 + g + CANOPY_TOP - 0.45) / 2), (0.55, 0.55, CANOPY_TOP - 0.15))

    kit.node("lmk_lawshe_upper", upper, "building_wall", building_id=b["id"])
    kit.node("lmk_lawshe_ground_floor", ground, "building_wall", building_id=b["id"])
    kit.node("lmk_lawshe_stairs", stairs, "building_wall", building_id=b["id"])
    kit.node("lmk_lawshe_roof", top, "building_roof", building_id=b["id"])

    # -- collision: the truth outline, shut one storey high where the ground floor is set back; the open ground
    # floor stays open (its inner wall and the overhang over it), the canopy's piers -------------------------------
    full = [(-88.8, -186.3), (-88.8, -124.65), (-107.63, -124.65), (-107.63, -119.4), (-111.13, -119.4), (-111.13, -127.4),
            (-118.33, -127.4), (-118.33, -139.3), (-121.63, -139.3), (-121.63, OPEN_Y[1]), (OPEN_X, OPEN_Y[0]),
            (-121.73, OPEN_Y[0]), (-121.73, -171.1), (-118.33, -171.1), (-118.33, -183.3), (-111.73, -183.3),
            (-111.73, -185.3), (-111.83, -185.3), (-111.83, -190.7), (-107.43, -190.7), (-107.43, -186.3)]
    for a, c in zip(full, full[1:] + full[:1]):
        wall(kit, hit, a, c, g - 0.3, g + SOFFIT, "steel_grey")
    for ring, z in ((MAIN, TOP), (WING, WING_TOP)):
        for a, c in zip(ring, ring[1:] + ring[:1]):
            wall(kit, hit, a, c, g + SOFFIT, g + z, "steel_grey")
        kit.cap(hit, "steel_grey", ring, g + z, True)
        kit.cap(hit, "steel_grey", ring, g + SOFFIT, False)
    for ring, h in ((STAIR_N, STAIR_TOP_N), (STAIR_S, STAIR_TOP_S)):
        kit.prism(hit, "steel_grey", ring, g + SOFFIT, g + h)
    for x, y in piers:
        kit.box(hit, "steel_grey", (x, y, g + 1.5), (0.55, 0.55, 3.0))
    kit.slab(hit, "steel_grey", cring, g + CANOPY_TOP - 0.45, g + CANOPY_TOP)
    kit.collider("lmk_lawshe_collision", hit, building_id=b["id"])

    plan = "floor plan, exterior only (floors 1 to 3, laid on the truth outline, stretched 3 % north-south)"
    lidar = "2018 lidar (USGS 3DEP), medians per part"
    photos = ("public photos and videos of the campus (media.md, W 11:40-12:50) and street-view notes "
              "(worlds_src/street_view)")
    kit.note("walls of the upper floors on the truth outline (= the lidar's roof edges within 0.7 m)",
             "truth layer; " + lidar,
             "measured")
    kit.note("roof edge 12.9 m, wing 8.85 m, north stair block 13.6 m, south 13.3 m, canopy in front of the wing 3.8 m "
             "(x -128.2 to -125.8)", lidar, "measured")
    kit.note("windows 1.45 m wide on a 2.03 m module (2.06 on the short faces), where each ribbon starts and how many: "
             "east 30 + 30, north and south 9 + 9, west 6 + 6 beside the wing and 28 over it, wing 14", plan, "measured")
    kit.note("window rows 5.1-6.3 and 9.15-10.35 m, fins 0.24 x 0.30 m, parapet band 0.45 m", photos, "seen")
    kit.note("overhang's underside 3.0 m; open ground floor x -125.9 to -121.7 kept clear", "truth layer", "stated")
    kit.note("ground floor 1.0 m back under the overhang on the north, east and south (the plan of floor 1 shows "
             "almost none: photos win)", photos, "guess")
    kit.note("east entrance: a pale bay as wide as the paved forecourt (y -163 to -146), glass doors at both arms of "
             "the forecourt, two windows between (doors' places a guess); stair-hall doors beside the stair blocks",
             "2023 aerial at 15 cm; " + plan, "seen")
    kit.note("west front behind the open floor: brick ends, a pale block with two glass door pairs, five dark openings "
             "between brick piers; canopy on five brick piers (their places are a guess)", photos + "; " + lidar, "guess")
    kit.note("a concrete strip under the overhang, 2 cm over the walk; the flat roofs where the ground floor stands 1 m "
             "out of the upper floors, beside the wing and in the south notch", "chosen; no photo of either seen", "guess")
    kit.note("collision: the truth outline shut one storey high where the ground floor is set back; the open ground "
             "floor left open", "choice, as _halls.py", "guess")
    kit.note("cream concrete, dark red-brown brick, bronze frames; rooftop units from the aerial", photos, "seen")
