"""Purdue Fitness & Recreation Center, the whole building.

Stepped: a one-storey red-brown brick ring under a deep sloping band of dark grey-green standing-seam metal
(4.1 m), a taller block in the middle (8.4 m), the tall hall on the east (11.8 m, brick below and ribbed metal
above) and a 5.7 m strip with a roofed service bay on the south. Two entrance porches: the west one on two brick
piers with the name board on its band, the north one cut into the corner with one slim post. Heights per part:
2018 lidar; windows and doors on the outer wall: the floor plan ("floor plan, exterior only") laid on the truth
outline; looks: public photos and street-view notes, looked at, never copied. Simulation only.
"""
import math

import numpy as np
import shapely

# the truth outline (counter-clockwise) and the parts inside it, campus metres; parts from the lidar's height
# steps, moved onto the truth outline (geodata: the outline sits about 0.8 m west and 0.7 m north of the photo)
OUT = [(-27.85, -410.7), (-27.85, -429.7), (-36.65, -429.7), (-36.65, -437.7), (-26.35, -437.7), (-26.55, -461.6),
       (-28.45, -461.8), (-28.45, -466.4), (-21.65, -466.4), (-21.75, -484.3), (10.75, -484.1), (10.75, -491.2),
       (19.55, -491.2), (19.55, -487.0), (46.65, -486.7), (46.65, -478.1), (51.95, -478.1), (52.75, -422.4),
       (20.85, -422.0), (21.05, -410.7)]
# the hall's west wall: the 2018 lidar has its roof's edge 32.0 to 32.5 m west of the east one (north and south of the part
# that reaches x 8.6), where the floor plan draws the hall's wall; not on the truth outline's corner 2 m further east
HALL = [(20.9, -478.1), (51.95, -478.1), (52.75, -422.4), (20.85, -422.0), (18.85, -422.0), (18.72, -436.6), (8.6, -436.6),
        (8.6, -462.4), (18.47, -462.4), (18.33, -478.1)]
MID = [(-22.0, -462.4), (8.6, -462.4), (8.6, -436.6), (-22.0, -436.6)]
STRIP = [(10.75, -491.2), (19.55, -491.2), (19.55, -487.0), (46.65, -486.7), (46.65, -478.1), (20.9, -478.1),
         (20.9, -484.1), (10.75, -484.1)]
LOWROOF = OUT[:11] + [(20.9, -484.1), HALL[0], HALL[9], HALL[8], HALL[7], HALL[6], HALL[5], HALL[4]] + OUT[18:]
WELL = (11.9, 14.6, -416.6)               # the light well in the north porch's roof, open to the north edge's band
# heights above the ground (2018 lidar medians per part): low ring 4.1, middle block 8.39, hall 11.76, strip 5.74
LOW, MID_TOP, HALL_TOP, STRIP_TOP = 4.1, 8.39, 11.76, 5.74
BAND = {"low": (2.75, LOW), "mid": (7.0, MID_TOP), "strip": (4.3, STRIP_TOP)}   # where the metal band starts
HALL_BRICK = 5.6                           # the hall: brick below, ribbed metal above
OUT0 = 0.4                                # the band's foot stands this far out of the brick, its top on the wall line
PORCH_W = (-36.65, -33.0, -437.7, -429.7)  # west porch: x out, x of the doors, y south, y north
PORCH_N = (11.4, 21.05, -417.6, -410.7)    # north porch: x west, x east, y of the doors, y out
BAY = (10.75, 19.55, -488.5, -491.2)       # service bay: x west, x east, y of the doors, y out
BLOCK_N = (43.9, 46.9, -416.5, 6.9)        # the block on the hall's north wall: x west, x east, y out (floor plan, exterior
BLOCK_T = 0.25                             # only), its roof (2018 lidar, 41 returns at 6.8 to 7.1 m); its wall, chosen
SOFFIT = 2.75                              # the porches' ceilings: one door and a quarter, the band's foot
# "floor plan, exterior only", moved onto the truth outline (x' = -27.85 + 0.985 (x + 30), y' = y - 0.3)
WIN_N = (9.0, 5.8, 2.7, -0.5, -3.6, -6.8, -9.9, -13.1, -16.2, -19.4, -22.5, -25.7)   # centres, north face
WIN_W = (-413.0, -416.2, -419.4, -422.65, -425.8)                                     # centres, west face
BAYS_W = ((-437.7, -442.6), (-443.2, -448.9), (-449.5, -455.2), (-455.8, -461.5))     # high ribbons between piers
DOORS_E = ((-440.0, -435.5, "roll"), (-446.1, -441.6, "roll"), (-464.4, -459.9, "pair"))  # recessed bays, hall east
UNITS = ((-0.7, -465.0, 3.6, 4.4, 1.6), (5.7, -464.5, 3.0, 3.4, 1.4), (12.2, -465.0, 2.0, 4.0, 1.2))  # on the roof


def offset(ring, t, keep=()):
    """A counter-clockwise ring moved outward by t (mitred corners), but for the edges `keep`, which stay."""
    out, n = [], len(ring)
    for i in range(n):
        p, a, b = np.array(ring[i]), np.array(ring[i - 1]), np.array(ring[(i + 1) % n])
        d1, d2 = (p - a) / np.linalg.norm(p - a), (b - p) / np.linalg.norm(b - p)
        n1, n2 = np.array((d1[1], -d1[0])), np.array((d2[1], -d2[0]))
        t1, t2, c = (0.0 if (i - 1) % n in keep else t), (0.0 if i in keep else t), float(n1 @ n2)
        k = 1 - c * c                                    # the point t1 out of one edge and t2 out of the other
        out.append(tuple(p + (((t1 - c * t2) * n1 + (t2 - c * t1) * n2) / k if k > 1e-6 else min(t1, t2, key=abs) * n1)))
    return out


def band(kit, m, ring, edges, z0, z1, mat, soffit):
    """The sloping metal band over the walls of `edges` of a ring: foot OUT0 out at z0, top on the wall line at z1."""
    lo = offset(ring, OUT0)
    mt, so = kit.mat(mat), kit.mat(soffit)
    tw, th = kit.tile(mt)
    slope = math.hypot(OUT0, z1 - z0)
    for i in edges:
        j = (i + 1) % len(ring)
        a, b, la, lb = ring[i], ring[j], lo[i], lo[j]
        L = math.dist(a, b)
        nx, ny = (b[1] - a[1]) / L, -(b[0] - a[0]) / L
        n = np.array((nx * (z1 - z0), ny * (z1 - z0), OUT0)) / slope
        d = np.array(((b[0] - a[0]) / L, (b[1] - a[1]) / L))
        ua, ub = float((np.array(la) - a) @ d) / tw, float((np.array(lb) - a) @ d) / tw
        m.quad(mt, (*la, z0), (*lb, z0), (*b, z1), (*a, z1), tuple(n),
               [(ua, 0), (ub, 0), (L / tw, slope / th), (0, slope / th)])
        m.quad(so, (*a, z0), (*b, z0), (*lb, z0), (*la, z0), (0, 0, -1))


def lid(kit, m, ring, z, roof, mat, skip=(), t=0.2, drop=0.15):
    """The flat roof of a ring: a narrow top over the walls, their inner face, the roof `drop` lower. At the edges
    `skip` a higher block stands on the line: no top there, and the roof runs up to its wall."""
    inner = offset(ring, -t, skip)
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        if i in skip:
            continue
        m.quad(kit.mat(mat), (*ring[i], z), (*ring[j], z), (*inner[j], z), (*inner[i], z), (0, 0, 1))
        wall(kit, m, inner[j], inner[i], z - drop, z, mat)
    kit.cap(m, roof, inner, z - drop, True)


def wall(kit, m, p0, p1, z0, z1, mat, openings=()):
    if math.dist(p0, p1) > 1e-6 and z1 > z0:
        kit.facade(m, mat, p0, p1, z0, z1, openings)


def build(kit):
    b = kit.building("Fitness")
    kit.replaces_building(b)
    g = float(b["ground_u"])
    brick = "brick_red_brown@1.22,1.06,1.0"
    metal = "metal_ribbed_greygreen@1.8,1.5,1.65"          # the low band: neutral warm grey (2023 aerial, W 16:50 frame)
    hall_metal = "metal_ribbed_greygreen@1.2,1.05,1.2"    # the hall's upper wall: darker, grey
    white = "concrete_light@1.2,1.2,1.16"
    low_roof, seam_roof = "roof_membrane@0.6,0.58,0.54", "metal_ribbed_pale@0.95,0.95,0.93"
    gl = dict(recess=0.15, frame="frame_dark", fw=0.06)
    walls, metalm, porch, top, hit = (kit.mesh() for _ in range(5))

    # -- the one-storey ring: brick to the band's foot, small dark windows ----------------------------------------
    zb = g + BAND["low"][0]
    for i in list(range(10)) + [18, 19]:
        a, c = OUT[i], OUT[(i + 1) % len(OUT)]
        L = math.dist(a, c)
        ops = []
        if i == 0:
            ops = [dict(s0=a[1] - y - 0.3, s1=a[1] - y + 0.3, z0=g + 1.3, z1=g + 2.2, **gl) for y in WIN_W]
        if i == 4:
            ops = [dict(s0=max(0.3, a[1] - y0 + 0.3), s1=a[1] - y1 - 0.3, z0=g + 1.75, z1=g + 2.5, cols=4, **gl)
                   for y0, y1 in BAYS_W]
            for y in (-442.9, -449.2, -455.5):                           # brick piers between the ribbons
                kit.box(walls, brick, (a[0] + 0.15 + (y - a[1]) * (c[0] - a[0]) / (c[1] - a[1]), y, (g - 0.3 + zb) / 2),
                        (0.3, 0.6, zb - g + 0.3))
        if i == 19:                                                      # north face west of the porch
            wall(kit, walls, (PORCH_N[0], a[1]), c, g - 0.3, zb, brick,
                 [dict(s0=PORCH_N[0] - x - 0.3, s1=PORCH_N[0] - x + 0.3, z0=g + 1.3, z1=g + 2.2, **gl) for x in WIN_N])
            continue
        if i == 1:                                                       # the west porch's north wall
            wall(kit, walls, a, (PORCH_W[1], a[1]), g - 0.3, zb, brick)
            wall(kit, porch, (PORCH_W[1], a[1]), c, g - 0.3, zb, brick)
            continue
        if i == 2:                                                       # the porch's open front: two piers
            for y0, y1 in ((a[1] - 0.6, a[1]), (c[1], c[1] + 0.6)):
                wall(kit, porch, (a[0], y1), (a[0], y0), g - 0.3, zb, brick)
            continue
        if i == 3:
            wall(kit, porch, a, (PORCH_W[1], a[1]), g - 0.3, zb, brick)
            wall(kit, walls, (PORCH_W[1], a[1]), c, g - 0.3, zb, brick)
            continue
        if i == 18:                                                      # the north porch's east wall, then the block
            wall(kit, walls, a, (21.0, PORCH_N[2]), g - 0.3, zb, brick)
            wall(kit, porch, (21.0, PORCH_N[2]), c, g - 0.3, zb, brick)
            continue
        wall(kit, walls, a, c, g - 0.3, zb, brick, ops)
    band(kit, metalm, OUT, list(range(10)) + [18, 19], zb, g + LOW, metal, white)

    # -- the west porch: open to the west, piers at its corners, doors at its back, the name board ----------------
    xo, xd, ys, yn = PORCH_W
    wall(kit, porch, (xo, yn - 0.6), (xd, yn - 0.6), g - 0.3, g + SOFFIT, brick)     # the side walls' inner faces
    wall(kit, porch, (xd, ys + 0.6), (xo, ys + 0.6), g - 0.3, g + SOFFIT, brick)
    doors = [dict(s0=1.5, s1=5.3, z0=g, z1=g + 2.35, cols=4, leaf=True, reach=4.5, **gl), dict(s0=0.8, s1=1.4, z0=g, z1=g + 2.35, **gl),
             dict(s0=5.4, s1=6.0, z0=g, z1=g + 2.35, **gl)]
    wall(kit, porch, (xd, yn - 0.6), (xd, ys + 0.6), g - 0.3, g + SOFFIT, brick, doors)
    kit.cap(porch, white, [(xo, ys), (xd, ys), (xd, yn), (xo, yn)], g + SOFFIT, False)
    for d in (1.0, 2.6):                                                 # ceiling lights
        kit.box(porch, "lamp_glass", (xo + d, (ys + yn) / 2, g + SOFFIT - 0.02), (0.4, 0.4, 0.03))
    navy, cream = (0.02, 0.035, 0.10), (0.82, 0.79, 0.70)
    x = xo - OUT0 - 0.06
    p0, p1 = (x, (ys + yn) / 2 + 1.8), (x, (ys + yn) / 2 - 1.8)
    kit.sign(porch, "FITNESS &\nRECREATION\nCENTER", p0, p1, g + SOFFIT + 0.08, g + LOW - 0.2, rgb=navy, back=cream,
             proud=0.0, px_per_m=110)
    kit.sign(porch, "PURDUE UNIVERSITY NORTHWEST", p0, p1, g + LOW - 0.2, g + LOW - 0.02, rgb=cream, back=navy,
             proud=0.0, px_per_m=110)
    kit.box(porch, "frame_black", (x + 0.06, (ys + yn) / 2, g + (SOFFIT + LOW) / 2 - 0.05),
            (0.08, 3.7, LOW - SOFFIT - 0.05))

    # -- the north porch: cut into the corner, one slim post, a light well in its roof ---------------------------
    xw, xe, yd, yo = PORCH_N
    wall(kit, porch, (xw, yd), (xw, yo), g - 0.3, g + SOFFIT, brick)       # the block's face toward the porch
    wall(kit, porch, (xe - 0.3, yo), (xe - 0.3, yd), g - 0.3, g + SOFFIT, brick)
    doors = [dict(s0=xe - 0.3 - 19.1, s1=xe - 0.3 - 16.4, z0=g, z1=g + 2.35, cols=2, leaf=True, reach=7.5, **gl),
             dict(s0=xe - 0.3 - 16.3, s1=xe - 0.3 - 15.7, z0=g, z1=g + 2.35, **gl)]
    wall(kit, porch, (xe - 0.3, yd), (xw, yd), g - 0.3, g + SOFFIT, brick, doors)
    for ring in ([(xw, yd), (WELL[0], yd), (WELL[0], yo), (xw, yo)], [(WELL[1], yd), (xe, yd), (xe, yo), (WELL[1], yo)],
                 [(WELL[0], yd), (WELL[1], yd), (WELL[1], WELL[2]), (WELL[0], WELL[2])]):
        kit.cap(porch, white, ring, g + SOFFIT, False)
    x0, x1, yw = WELL                                                    # the well's four sides, seen from inside it
    for p, q in (((x0, yw), (x0, yo)), ((x1, yo), (x1, yw)), ((x1, yw), (x0, yw)), ((x0, yo), (x1, yo))):
        wall(kit, porch, p, q, g + SOFFIT, g + LOW, white)
    kit.cyl(porch, "steel_dark", (16.0, yo - 0.25, g), 0.06, SOFFIT, 10)

    # -- the service bay on the south: roofed recess between two brick piers, two pairs of glazed doors ----------
    bx0, bx1, byd, byo = BAY
    zs = g + BAND["strip"][0]
    wall(kit, walls, (bx0, -484.1), (bx0, byo), g - 0.3, zs, brick)
    wall(kit, walls, (bx1, byo), (bx1, -487.0), g - 0.3, zs, brick)
    wall(kit, walls, (bx0, byo), (bx0 + 1.8, byo), g - 0.3, zs, brick)
    wall(kit, walls, (bx1 - 0.9, byo), (bx1, byo), g - 0.3, zs, brick)
    wall(kit, walls, (bx0 + 1.8, byo), (bx1 - 0.9, byo), g + 3.3, zs, brick)
    wall(kit, porch, (bx0 + 1.8, byo), (bx0 + 1.8, byd), g - 0.3, g + 3.3, brick)
    wall(kit, porch, (bx1 - 0.9, byd), (bx1 - 0.9, byo), g - 0.3, g + 3.3, brick)
    doors = [dict(s0=s, s1=s + 1.5, z0=g, z1=g + 2.35, cols=2, leaf=True, reach=3.2, **gl) for s in (2.9, 4.5)]
    wall(kit, porch, (bx0 + 1.8, byd), (bx1 - 0.9, byd), g - 0.3, g + 3.3, brick, doors)
    kit.cap(porch, white, [(bx0 + 1.8, byo), (bx1 - 0.9, byo), (bx1 - 0.9, byd), (bx0 + 1.8, byd)], g + 3.3, False)

    # -- the south-east strip --------------------------------------------------------------------------------------
    wall(kit, walls, STRIP[2], STRIP[3], g - 0.3, zs, brick)
    wall(kit, walls, STRIP[3], STRIP[4], g - 0.3, zs, brick,
         [dict(s0=3.4, s1=4.5, z0=g, z1=g + 2.3, leaf=True, **gl), dict(s0=4.55, s1=5.0, z0=g, z1=g + 2.3, **gl)])
    wall(kit, walls, STRIP[5], STRIP[6], g + LOW - 0.17, zs, brick)
    wall(kit, walls, STRIP[6], STRIP[7], g + LOW - 0.17, zs, brick)
    band(kit, metalm, STRIP, (0, 1, 2, 3, 5, 6, 7), zs, g + STRIP_TOP, metal, white)

    # -- the middle block over the low roofs ----------------------------------------------------------------------
    zm = g + BAND["mid"][0]
    for i in (0, 2, 3):
        wall(kit, walls, MID[i], MID[(i + 1) % 4], g + LOW - 0.17, zm, brick)
    band(kit, metalm, MID, (0, 2, 3), zm, g + MID_TOP, metal, white)

    # -- the hall: brick below with pilasters, ribbed metal above, its doors on the east ----------------------------
    zh = g + HALL_BRICK
    base = {i: g + LOW - 0.17 for i in range(3, len(HALL))} | {0: g + STRIP_TOP - 0.2, 6: g + MID_TOP - 0.2}
    for i in range(len(HALL)):
        a, c = HALL[i], HALL[(i + 1) % len(HALL)]
        z0 = base.get(i, g - 0.3)
        if i == 0:                                                       # south: full height east of the strip
            wall(kit, walls, (STRIP[3][0], a[1]), c, g - 0.3, zh, brick)
            z0 = g + STRIP_TOP - 0.2                                     # from just under the strip's roof
        ops = []
        if i == 1:
            for y0, y1, kind in DOORS_E:
                s0 = (y0 - a[1]) * math.dist(a, c) / (c[1] - a[1])
                s1 = (y1 - a[1]) * math.dist(a, c) / (c[1] - a[1])
                mid = (s0 + s1) / 2
                w, h = (3.2, 3.4) if kind == "roll" else (1.8, 2.2)
                ops.append(dict(s0=mid - w / 2, s1=mid + w / 2, z0=g, z1=g + h, fill="door", door="door_dark",
                                recess=0.45, frame="frame_dark", fw=0.08, cols=1 if kind == "roll" else 2))
        if i == 2:                                                       # door K-1 at the north-east, x 39.0
            ops.append(dict(s0=a[0] - 39.9, s1=a[0] - 38.1, z0=g, z1=g + 2.3, fill="door", door="glass_dark",
                            recess=0.15, frame="frame_dark", fw=0.06, cols=2))
            ops.append(dict(s0=a[0] - BLOCK_N[1] + BLOCK_T, s1=a[0] - BLOCK_N[0] - BLOCK_T, z0=g - 0.3, z1=zh,
                            fill="hole"))                                # open into the block that stands in front of it
        if z0 < zh:
            wall(kit, walls, a if i else (STRIP[3][0], a[1]), c, z0, zh, brick, ops)
        if i in (0, 1, 2):
            L = math.dist(a, c)
            yaw = math.degrees(math.atan2(c[1] - a[1], c[0] - a[0]))
            nx, ny = (c[1] - a[1]) / L, -(c[0] - a[0]) / L
            for s in np.arange(3.0, L - 1.0, 6.2):                       # brick pilasters
                if any(o["s0"] - 0.5 < s < o["s1"] + 0.5 for o in ops):
                    continue
                if i == 0 and a[0] + s * (c[0] - a[0]) / L < STRIP[3][0] + 0.5:
                    continue
                p = (a[0] + s * (c[0] - a[0]) / L + 0.12 * nx, a[1] + s * (c[1] - a[1]) / L + 0.12 * ny)
                kit.box(walls, brick, (*p, (g - 0.3 + zh) / 2), (0.6, 0.24, zh - g + 0.3), yaw)
    # -- the block on the hall's north wall (outside the truth outline): a plain brick box with a flat roof ---------
    sx0, sx1, sy, sh_ = BLOCK_N
    n0 = lambda x: HALL[2][1] + (x - HALL[2][0]) * (HALL[3][1] - HALL[2][1]) / (HALL[3][0] - HALL[2][0])   # the hall's face
    block = [(sx0, n0(sx0)), (sx1, n0(sx1)), (sx1, sy), (sx0, sy)]
    for i in (1, 2, 3):
        wall(kit, walls, block[i], block[(i + 1) % 4], g - 0.3, g + sh_, brick)
    # its flat part up to the hall's face, no slit
    over = [(x, y - (0.2 if i < 2 else 0.0)) for i, (x, y) in enumerate(block)]
    lid(kit, top, over, g + sh_, low_roof, metal, skip=(0,))
    hi = offset(HALL, 0.15)
    for i in range(len(HALL)):
        j = (i + 1) % len(HALL)
        z0 = max(zh, base.get(i, zh))
        wall(kit, metalm, hi[i], hi[j], z0, g + HALL_TOP, hall_metal)
        if z0 == zh:                                                     # the drip under the metal
            metalm.quad(kit.mat("frame_dark"), (*HALL[i], zh), (*HALL[j], zh), (*hi[j], zh), (*hi[i], zh), (0, 0, -1))
    lid(kit, top, hi, g + HALL_TOP, seam_roof, hall_metal)
    lid(kit, top, MID, g + MID_TOP, seam_roof, metal, skip=(1,))
    lid(kit, top, STRIP, g + STRIP_TOP, low_roof, metal, skip=(4,))
    notch = [(WELL[1], -410.7), (WELL[1], WELL[2]), (WELL[0], WELL[2]), (WELL[0], -410.7)]
    lid(kit, top, LOWROOF + notch, g + LOW, low_roof, metal, skip=tuple(range(11, 19)))
    for x, y, sx, sy, h in UNITS:
        kit.box(top, "metal_ribbed_pale", (x, y, g + LOW + (h - 0.15) / 2), 
                (sx, sy, h + 0.15))      # on the roof, 0.15 m under the edge

    floor = "concrete_light@1.05,1.05,1.02"                               # the porches' and the bay's floors
    for ring in ([(xo, ys + 0.6), (xd, ys + 0.6), (xd, yn - 0.6), (xo, yn - 0.6)],
                 [(xw, yd), (xe - 0.3, yd), (xe - 0.3, yo), (xw, yo)],
                 [(bx0 + 1.8, byo), (bx1 - 0.9, byo), (bx1 - 0.9, byd), (bx0 + 1.8, byd)]):
        kit.cap(porch, floor, ring, max(kit.ground(*np.mean(ring, axis=0)), g) + 0.02, True)
    kit.node("lmk_fitness_walls", walls, "building_wall", building_id=b["id"])
    kit.node("lmk_fitness_metal", metalm, "building_wall", building_id=b["id"])
    kit.node("lmk_fitness_porches", porch, "building_wall", building_id=b["id"])
    kit.node("lmk_fitness_roof", top, "building_roof", building_id=b["id"])

    # -- collision: the truth outline one storey high, open at the porches and the bay, the taller parts ----------
    # side of OUT -> the porch's front corners in its direction, its back corners, its ceiling
    fronts = {2: ((xo, yn - 0.6), (xo, ys + 0.6), (xd, ys + 0.6), (xd, yn - 0.6), SOFFIT),
              19: ((xe - 0.3, yo), (xw, yo), (xw, yd), (xe - 0.3, yd), SOFFIT),
              11: ((bx0 + 1.8, byo), (bx1 - 0.9, byo), (bx1 - 0.9, byd), (bx0 + 1.8, byd), 3.3)}
    for i, (a, c) in enumerate(zip(OUT, OUT[1:] + OUT[:1])):
        if i == 17:                                                      # the hall's north wall goes round the block
            ring = [a, block[1], block[2], block[3], block[0], c]
            for q0, q1 in zip(ring, ring[1:]):
                wall(kit, hit, q0, q1, g - 0.3, g + (LOW if a in (q0, q1) or c in (q0, q1) else sh_), "steel_grey")
            continue
        if i in fronts:                                                  # a porch: open to its doors, up to its ceiling
            p0, p1, q1, q0, zp = fronts[i]
            wall(kit, hit, a, p0, g - 0.3, g + LOW, "steel_grey")
            wall(kit, hit, p0, p1, g + zp, g + LOW, "steel_grey")
            wall(kit, hit, p1, c, g - 0.3, g + LOW, "steel_grey")
            for q, r in ((p0, q0), (q0, q1), (q1, p1)):
                wall(kit, hit, q, r, g - 0.3, g + zp, "steel_grey")
            kit.cap(hit, "steel_grey", [p0, p1, q1, q0], g + zp, False)
            kit.open_air([p0, p1, q1, q0])
            kit.open_front(b["id"], [p0, p1, q1, q0],
                           "public photos and video frames and the floor plan (exterior only): an open "
                           "porch, its doors set back; until 25 Dec 2026 a collision wall shut it")
            continue
        wall(kit, hit, a, c, g - 0.3, g + LOW, "steel_grey")
    kit.box(hit, "steel_grey", (16.0, yo - 0.25, g + SOFFIT / 2), (0.12, 0.12, SOFFIT + 0.1))       # the north porch's post
    # one hollow volume: the low roof's level only where the low roof is, so the taller parts are open down to the floor
    tall = shapely.union_all([shapely.Polygon(q) for q in (HALL, MID, STRIP)])
    for q in shapely.get_parts(shapely.Polygon(OUT).difference(tall.buffer(1e-3, join_style="mitre"))):
        if q.area > 0.05:
            kit.cap(hit, "steel_grey", list(q.exterior.coords)[:-1], g + LOW, True)
    # the block a solid of its own up to the hall's ring
    for z, up in ((g + sh_, True), (g - 0.3, False)):
        kit.cap(hit, "steel_grey", block, z, up)
    for ring, z1 in ((HALL, g + HALL_TOP), (MID, g + MID_TOP), (STRIP, g + STRIP_TOP)):
        for q0, q1 in zip(ring, ring[1:] + ring[:1]):
            wall(kit, hit, q0, q1, g + LOW, z1, "steel_grey")
        kit.cap(hit, "steel_grey", ring, z1, True)
    kit.collider("lmk_fitness_collision", hit, building_id=b["id"])

    lidar = "2018 lidar (USGS 3DEP, all depths), medians per part (research geodata section 2)"
    plan = "floor plan, exterior only (ground floor, laid on the truth outline)"
    sv = "street-view notes (worlds_src/street_view/pass2_buildings.yaml, facades_2026-12-10.yaml)"
    photos = "public photos and videos (media.md: P 0:20, W 16:50-17:50, W 32:30)"
    kit.note("walls on the truth outline; the parts inside it (hall, middle block, strip) from the lidar's height steps, "
             "moved 0.8 m west and 0.7 m north with the outline", "truth layer; " + lidar, "measured")
    kit.note("roofs: low ring 4.1 m, middle block 8.39, hall 11.76, south-east strip and service bay 5.74", lidar,
             "measured")
    kit.note("the hall's west wall, x 18.3 to 18.9 (its parapet's returns lie at x 19.0 to 20.0 in the lidar's frame, "
             "whose "
             "east parapet is at 53.8 and the outline's at 52.7; the plan's wall there)", lidar + "; floor plan, "
             "exterior only",
             "measured")
    kit.note("light well in the north porch's roof (x 11.9 to 14.6)", lidar + "; 2023 aerial", "seen")
    kit.note("windows: 12 on the north face, 5 on the west, four high ribbons between brick piers on the west strip; the "
             "hall's three recessed door bays on the east", plan, "measured")
    kit.note("door K-1, double glass doors at x 39 in the hall's north wall: the plan's ground floor has a small vestibule "
             "there (x 37.3..40.6, 5 m out of the truth outline, not built); its canopy not drawn",
             "floor plan, exterior only (outline); Street View in words (worlds_src/street_view/, door tag K-1)", "seen")
    kit.note("brick to 2.75 m under a 1.35 m sloping band that stands 0.4 m out at its foot; hall brick to 5.6 m; window "
             "and door heights", photos + "; " + sv, "guess")
    kit.note("porches: west one 8 m wide on two brick piers, doors 3.6 m back, name board on its band; north one cut into "
             "the corner with one post; service bay between piers 1.8 and 0.9 m wide, doors 2.7 m back", sv + "; " + photos,
             "seen")
    kit.note("hall pilasters every 6.2 m; rooftop units' sizes", sv + "; 2023 aerial", "guess")
    kit.note("the block on the hall's north wall, x 43.9 to 46.9, out to y -416.5 (3.0 x 5.8 m), outside the truth outline",
             "floor plan, exterior only; its roof shows on the 2023 aerial and in the 2018 lidar at the same place", "measured")
    kit.note("that block's roof 6.9 m", "2018 lidar (USGS 3DEP, tiles lidar_edge), median of the returns on it", "measured")
    kit.note("that block's brick, its flat roof's edge, no window or outer door in it (the plan draws none)",
             "chosen; no photo of it seen", "guess")
    kit.note("collision: the truth outline one storey high, open at the two porches and the service bay",
             "choice, as _halls.py",
             "guess")
    kit.note("red-brown brick, grey metal (roofs grey on the aerial and the W frame, not green), white soffits; board cream with navy letters in Pillow's plain font, "
             "not the university's lettering", photos, "seen")
