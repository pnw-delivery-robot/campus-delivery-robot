"""Gene Stratton Porter Hall: two storeys of buff brick with large windows, its lettered entrance canopy, its link.

A former school: tall windows 2.3 m wide every 3 m on both floors. At the south-west a deep concrete canopy on
five round columns carries the name; a lower hall stands at the north-east and a one-storey glazed link runs east
to the parking garage. Heights are from the 2018 lidar, the windows from one public walking-tour frame.
"""
import math

BRICK = "brick_buff"
STONE = "stone_pale"
CONC = "concrete_light"
CANOPY = "concrete_light@0.55,0.56,0.52"    # the canopy: weathered grey concrete, darker than the brick (W 41:50)
PANEL = (0.33, 0.35, 0.36)                # flat grey metal panel of the link's fascia
BLOCKS = (0.30, 0.36, 0.34)               # glass blocks: paler than window glass
ROOF, TOP = 8.5, 9.2                      # main roof, parapet top
NE_ROOF, NE_TOP = 6.98, 7.45              # the north-east hall
LOW = 4.2                                 # canopy, glazed bay, low south bay, all about this high
LINK_TOP = 4.15
MID = 6.14                                # the block between canopy and main wall
W0, W1, U0, U1 = 0.65, 3.3, 4.85, 7.7     # ground-floor and upper windows, sill and head
WIN, PITCH = 2.31, 3.018                  # window width; bay (3.05 on the plan, fitted to the south wall's length)
FASCIA = 3.05                             # underside of the canopy's edge band

# the truth outline, counter-clockwise
O = [(115.11, 81.43), (115.21, 89.23), (121.11, 88.63), (129.61, 87.73), (129.61, 91.43), (121.61, 92.13), (115.21, 92.73),
     (115.31, 105.83), (90.51, 106.03), (90.41, 101.83), (68.21, 102.03), (68.31, 115.73), (58.91, 115.83), (49.41, 115.93),
     (49.21, 91.03), (45.31, 91.03), (45.31, 90.03), (44.21, 90.03), (43.41, 88.83), (43.41, 77.73), (57.31, 77.73),
     (57.31, 78.73), (62.61, 78.63), (62.61, 81.93), (94.41, 81.83), (94.41, 78.53), (106.91, 78.53), (106.91, 80.23),
     (111.41, 80.23), (111.41, 81.43)]
A, B, C, D, D2, E, F, G = (49.14, 81.97), O[23], O[24], (94.41, 80.23), O[27], O[28], O[29], O[0]
H, I, J, K, LP, M, N, Q, R = O[1], O[6], (115.22, 93.3), (90.45, 93.3), O[9], O[10], O[11], O[13], O[14]
GX = 52.8                                 # west face of the glazed bay under the canopy (floor plan, exterior only)
BY = 85.2                                 # south face of the block between canopy and main wall


def facade(kit, m, mat, p0, p1, z0, z1, ops=(), **kw):
    """kit.facade, but window frames are flat bars laid on the glass (2 triangles each, not 12-triangle boxes) and a
    sill is its front and top only. Seen from outside they look the same; the file is much smaller."""
    kit.facade(m, mat, p0, p1, z0, z1, [dict(o, sill=None, head=None) if kit.door_like(o, p0, p1)   # a door: the kit's frame
                                        else dict(o, frame=None, sill=None, head=None) for o in ops], **kw)
    L = math.dist(p0[:2], p1[:2])
    d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)

    def P(s, z, depth):
        return (p0[0] + s * d[0] - depth * d[1], p0[1] + s * d[1] + depth * d[0], z)
    nrm = (d[1], -d[0], 0.0)
    for o in ops:
        s0, s1, a, b = max(0.0, o["s0"]), min(L, o["s1"]), max(z0, o["z0"]), min(z1, o["z1"])
        if s1 - s0 <= 0.02 or b - a <= 0.02:
            continue
        fr, fw, r = o.get("frame", "frame_black"), o.get("fw", 0.05), o.get("recess", 0.12)
        if fr and o.get("fill", "glass") != "hole" and not kit.door_like(o, p0, p1):
            mt, t = kit.mat(fr), r - 0.02
            cols, rows = int(o.get("cols", 1)), int(o.get("rows", 1))
            top = a + (b - a - fw) * (rows - 1) / rows if o.get("transom") and rows > 1 else b   # one light across the top
            bars = [(s0 + (s1 - s0 - fw) * i / cols, a, fw, (b if i in (0, cols) else top) - a) for i in range(cols + 1)]
            bars += [(s0, a + (b - a - fw) * j / rows, s1 - s0, fw) for j in range(rows + 1)]
            for s, z, w, h in bars:
                m.quad(mt, P(s, z, t), P(s + w, z, t), P(s + w, z + h, t), P(s, z + h, t), nrm)
        if o.get("sill"):
            mt, e = kit.mat(o["sill"]), 0.08
            m.quad(mt, P(s0 - e, a - 0.10, -0.06), P(s1 + e, a - 0.10, -0.06), P(s1 + e, a, -0.06), P(s0 - e, a, -0.06), nrm)
            m.quad(mt, P(s0 - e, a, -0.06), P(s1 + e, a, -0.06), P(s1 + e, a, 0.0), P(s0 - e, a, 0.0), (0, 0, 1.0))


def unit(a, b):
    L = math.dist(a, b)
    return L, ((b[0] - a[0]) / L, (b[1] - a[1]) / L)


def at(a, b, s, out=0.0):
    """The point s metres along the wall a -> b, `out` metres in front of it."""
    _, d = unit(a, b)
    return (a[0] + s * d[0] + out * d[1], a[1] + s * d[1] - out * d[0])


def inset(ring, t):
    """A counter-clockwise ring moved t metres inward, corners kept sharp."""
    out, n = [], len(ring)
    for i in range(n):
        _, d0 = unit(ring[i - 1], ring[i])
        _, d1 = unit(ring[i], ring[(i + 1) % n])
        n0, n1 = (-d0[1], d0[0]), (-d1[1], d1[0])
        k = t / max(0.2, 1 + n0[0] * n1[0] + n0[1] * n1[1])
        out.append((ring[i][0] + k * (n0[0] + n1[0]), ring[i][1] + k * (n0[1] + n1[1])))
    return out


def parapet(kit, m, ring, g, roof, top, mat=BRICK, cap="frame_bronze", t=0.3, skip=()):
    """The inner faces of a parapet t thick, its thin dark coping and the roof inside it."""
    n, inner = len(ring), inset(ring, t)
    for i in range(n):
        j = (i + 1) % n
        if i in skip:
            continue
        facade(kit, m, mat, inner[j], inner[i], g + roof, g + top)
        L, d = unit(ring[i], ring[j])
        c = at(ring[i], ring[j], L / 2, -t / 2)
        kit.box(m, cap, (c[0], c[1], g + top + 0.03), (L + 0.08, t + 0.1, 0.06), math.degrees(math.atan2(d[1], d[0])))
    kit.cap(m, "roof_membrane", ring, g + roof, True)


def win(s0, s1, z0, z1, g, **kw):
    """A school window: two panes across under one undivided transom light, a pale sill."""
    o = dict(s0=s0, s1=s1, z0=g + z0, z1=g + z1, recess=0.14, cols=2, rows=2, transom=True, frame="frame_bronze", sill=STONE)
    o.update(kw)
    return o


def bays(L, n, g, floors=(0, 1), first=0.0, w=WIN, pitch=None, skip=()):
    """n windows in bays `pitch` wide, the first bay starting `first` along the wall; floors 0 ground, 1 upper."""
    pitch = pitch or PITCH
    out = []
    for i in range(n):
        if i in skip:
            continue
        s0 = first + i * pitch + (pitch - w) / 2
        if s0 < 0.1 or s0 + w > L - 0.1:
            continue
        for f in floors:
            out.append(win(s0, s0 + w, (W0, U0)[f], (W1, U1)[f], g))
    return out


def door(s0, s1, g, h=2.15, **kw):
    o = dict(s0=s0, s1=s1, z0=g + 0.02, z1=g + h, fill="door", door="glass_dark", frame="frame_bronze", recess=0.12, cols=2)
    o.update(kw)
    return o


def build(kit):
    b = kit.building("Porter")
    fp = [(p["e"], p["n"]) for p in b["footprint"]]
    if len(fp) != len(O) or max(math.dist(p, q) for p, q in zip(fp, O)) > 0.05:
        raise ValueError("porter: the truth outline moved; this part is drawn on the outline of 16 Dec 2026")
    kit.replaces_building(b)
    g = kit.ground(80.0, 76.0)
    bid = b["id"]
    m, hit = kit.mesh(), kit.mesh()

    def wall(a, c, z0, z1, ops=(), mat=BRICK, **kw):
        facade(kit, m, mat, a, c, g + z0, g + z1, ops, **kw)

    # ---- the main block -------------------------------------------------------------------------------------------------
    Ls, _ = unit(A, C)
    f0 = Ls - 15 * PITCH                                   # 15 upper windows, counted from the east end of this wall
    wall(A, C, LOW, TOP, bays(Ls, 15, g, (1,), f0))
    Lg, _ = unit(B, C)
    wall(B, C, 0, LOW, bays(Lg, 10, g, (0,), Lg - 10 * PITCH), s_uv=Ls - Lg)
    wall(C, D, LOW, TOP)                                   # the 1.6 m return of the step: brick (no photo shows it pale)
    Ld, _ = unit(D, E)
    up = [win(s, s + 1.83, U0, U1, g) for s in (Ld - 15.3 + 2.9 * i for i in range(5))]      # floor plan, exterior only
    wall(D, E, LOW, TOP, up)
    wall(D2, E, 0, LOW, [win(1.0, 2.22, W0 + 0.3, W1, g, cols=1), win(2.83, 4.05, W0 + 0.3, W1, g, cols=1)], s_uv=Ld - 4.5)
    wall(E, F, 0, TOP)
    wall(F, G, 0, TOP, [win(0.6, 2.43, W0, W1, g), win(0.6, 2.43, U0, U1, g)])
    wall(G, H, 0, TOP)
    wall(H, I, LINK_TOP, TOP, [dict(s0=0.25, s1=3.25, z0=g + U0, z1=g + U1, recess=0.1, cols=6, rows=6, frame="frame_grey",
                                    fw=0.03, glass=kit.mat(BLOCKS))])
    wall(I, J, 0, TOP)
    wall(J, K, NE_ROOF, TOP)                               # from the lower roof itself: no slit over it
    wall(K, LP, NE_ROOF, TOP)
    Ln, _ = unit(LP, M)                                    # north wall of the middle part, behind the service yard
    north = bays(Ln, 7, g, (1,), Ln - 7 * 3.05 - 0.4, pitch=3.05) + bays(Ln, 4, g, (0,), Ln - 7 * 3.05 - 0.4, pitch=3.05)
    north += [win(Ln - 8.06, Ln - 3.48, W0, W1, g, cols=4),
              dict(s0=Ln - 2.4, s1=Ln - 0.5, z0=g + 0.02, z1=g + 2.15, fill="door", door="door_grey", frame="frame_grey", recess=0.1, cols=2)]
    wall(LP, M, 0, TOP, north)
    Le, _ = unit(M, N)
    east = [win(Le - s1, Le - s0, z0, z1, g) for s0, s1 in ((1.25, 3.07), (4.73, 7.04), (7.77, 10.08), (10.82, 13.13))
            for z0, z1 in ((W0, W1), (U0, U1))]
    wall(M, N, 0, TOP, east)
    Lq, _ = unit(N, Q)
    wall(N, Q, -0.3, TOP, [win(7.8, 10.85, U0, U1, g, cols=3), dict(s0=7.5, s1=11.1, z0=g - 0.3, z1=g + 3.35, fill="hole")])
    Lw, _ = unit(Q, R)
    wall(Q, R, 0, TOP, bays(Lw, 8, g, (0, 1), (Lw - 8 * 3.05) / 2, pitch=3.05))
    r2 = (A[0] + (BY - A[1]) * 0.008, BY)                  # the west wall above the lower block, then above the canopy
    wall(R, r2, MID, TOP, s_uv=Lw)
    wall(r2, A, LOW, TOP, s_uv=Lw + 5.8)
    main = [A, C, D, E, F, G, H, I, J, K, LP, M, N, Q]
    parapet(kit, m, main, g, ROOF, TOP)
    kit.box(m, BRICK, (66.5, 100.95, g + ROOF + 1.2), (2.0, 1.5, 2.4))                 # the brick stack by the wing (lidar 10.9 m)
    kit.box(m, "steel_grey", (67.9, 96.1, g + ROOF + 0.6), (4.4, 1.5, 1.2))            # one roof unit (2023 aerial)

    # ---- the north-east hall, lower ----------------------------------------------------------------------------------
    ne = [K, J, O[7], O[8], LP]
    wall(J, O[7], 0, NE_TOP)
    wall(O[7], O[8], 0, NE_TOP)
    wall(O[8], LP, 0, NE_TOP, [win(1.0, 3.05, U0 - 0.6, U1 - 1.2, g)])
    parapet(kit, m, ne, g, NE_ROOF, NE_TOP, skip={0, 4})

    # ---- the link to the garage: grey panel fascia over glazing ------------------------------------------------------
    link = [H, O[2], O[3], O[4], O[5], I]
    fz = [(g + 2.62, g + LINK_TOP, kit.mat(PANEL))]
    for p, q, has_door in ((H, O[2], False), (O[2], O[3], True), (O[4], O[5], False), (O[5], I, False)):
        L, _ = unit(p, q)
        ops = [dict(s0=0.15, s1=L - 0.15, z0=g + 0.12, z1=g + 2.6, recess=0.1, cols=max(2, round(L / 1.45)), rows=1, frame="frame_bronze")]
        if has_door:
            ops = [dict(ops[0], s1=1.2, cols=1), door(1.3, 3.2, g, h=2.2), dict(ops[0], s0=3.3, cols=max(2, round((L - 3.5) / 1.45)))]
        facade(kit, m, kit.mat(PANEL), p, q, g, g + LINK_TOP, ops, zones=fz)
        for z in (2.62, 3.38):                             # the joints of the two panel rows
            c = at(p, q, L / 2, 0.005)
            kit.box(m, "frame_dark", (c[0], c[1], g + z), (L, 0.01, 0.03), math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
    wall(O[3], O[4], 0, LINK_TOP, mat=kit.mat(PANEL))
    kit.cap(m, "roof_membrane_dark", link, g + LINK_TOP - 0.05, True)

    # ---- the low south bay east of the step, its west end a pale concrete panel ---------------------------------------
    low = [O[25], O[26], D2, D]
    wall(O[24], O[25], 0, LOW, mat=CONC)
    wall(O[25], O[26], 0, LOW, [dict(s0=s, s1=s + 2.72, z0=g + 0.5, z1=g + 3.2, recess=0.12, cols=2, rows=2, frame="frame_bronze")
                               for s in (0.9, 3.97)])
    wall(O[26], D2, 0, LOW)
    kit.cap(m, "roof_membrane", low, g + LOW, True)

    # ---- the entrance: canopy, columns, the lower block, the glazed bay ------------------------------------------------
    sw, se, ge = O[19], O[20], O[21]
    slab = [sw, se, ge, (ge[0], A[1]), A, r2, (O[15][0], BY), O[16], O[17], O[18]]
    kit.open_air(slab)                                     # the walls under it stay
    kit.prism(m, CANOPY, slab, g + 3.75, g + LOW, top="roof_membrane", bottom=CANOPY, sides=False)   # its edges are the bands below
    for p, q in ((O[18], sw), (sw, se), (se, ge), (O[16], O[17]), (O[17], O[18])):         # the deep plain edge band
        L, d = unit(p, q)
        c = at(p, q, L / 2, -0.15)
        kit.box(m, CANOPY, (c[0], c[1], g + (FASCIA + LOW) / 2 + 0.03), (L + 0.3, 0.3, LOW - FASCIA + 0.06), math.degrees(math.atan2(d[1], d[0])))
    # (the first stood 0.9 m in front of the door's middle: moved past the door's north jamb on 25 Dec 2026, chosen)
    for x, y in ((44.15, 89.35), (44.15, 83.2), (50.9, 78.45), (56.6, 78.45), (45.5, 79.8)):
        kit.cyl(m, CANOPY, (x, y, g), 0.3, 3.75, 12)
        # (from under the floor: until 25 Dec 2026 its foot hung 40 mm over it, a step for whoever reads the collision)
        kit.box(hit, "steel_grey", (x, y, g + 1.85), (0.55, 0.55, 3.85))
    kit.sign(m, "G E N E   S T R A T T O N", (sw[0], 86.75), (sw[0], 82.65), g + 3.77, g + 4.04, rgb=(0.03, 0.03, 0.03), proud=0.025)
    kit.sign(m, "P O R T E R   H A L L", (sw[0], 84.95), (sw[0], 80.45), g + 3.28, g + 3.68, rgb=(0.03, 0.03, 0.03), proud=0.025)
    for x, y in ((45.2, 83.0), (47.6, 83.0)):              # two light wells, seen as dark squares on the 2023 aerial
        kit.box(m, CONC, (x, y, g + LOW + 0.12), (1.3, 1.3, 0.24))
        kit.box(m, "glass_dark", (x, y, g + LOW + 0.25), (1.05, 1.05, 0.02))
    mid = [(O[15][0], BY), r2, R, O[15]]                   # the block between canopy and main wall: stone below, brick above
    zs = [(g + LOW, g + MID, BRICK)]
    facade(kit, m, STONE, mid[0], mid[1], g, g + MID, [dict(s0=0.4, s1=1.5, z0=g + 0.3, z1=g + 2.9, recess=0.1, frame="frame_bronze", rows=2)],
               zones=zs)
    facade(kit, m, STONE, mid[3], mid[0], g, g + MID, [door(2.0, 3.9, g), *(dict(s0=s0, s1=s1, z0=g + 0.1, z1=g + 2.15, recess=0.12, frame="frame_bronze")
                                                                           for s0, s1 in ((1.05, 1.95), (3.95, 4.65))),
                                                      dict(s0=1.05, s1=4.65, z0=g + 2.2, z1=g + 2.9, recess=0.12, cols=3, frame="frame_bronze")], zones=zs)
    facade(kit, m, BRICK, mid[2], mid[3], g, g + MID, [dict(s0=0.45, s1=3.4, z0=g + 0.5, z1=g + 2.9, recess=0.12, cols=3, rows=2, frame="frame_bronze")])
    kit.cap(m, "roof_membrane", mid, g + MID, True)
    # these two face the space under the canopy, south and west (until 23 Dec they were drawn facing into the building:
    # from under the canopy one saw through them)
    Lg = math.dist((GX, A[1]), A)
    facade(kit, m, STONE, A, (GX, A[1]), g, g + 3.75, [dict(s0=Lg - 3.35, s1=Lg - 2.3, z0=g + 0.3, z1=g + 2.9, recess=0.1, frame="frame_bronze", rows=2)])
    La = math.dist(A, r2)
    facade(kit, m, STONE, r2, A, g, g + 3.75, [dict(s0=La - 1.2, s1=La - 0.15, z0=g + 0.3, z1=g + 2.9, recess=0.1, frame="frame_bronze", rows=2)])
    for z in (1.0, 2.15):                                  # two carved stone tablets, one above the other (plain here)
        c = at(A, (GX, A[1]), Lg - 1.2, 0.02)
        kit.box(m, "stone_pale@0.86,0.84,0.8", (c[0], c[1], g + z + 0.45), (0.95, 0.04, 0.9))
    bay = [(GX, ge[1]), O[22], B, (GX, A[1])]              # the glazed bay: its west half stands under the canopy
    full = dict(z0=g + 0.15, z1=g + 3.0, recess=0.08, rows=2, frame="frame_bronze")
    head = [(g + 3.1, g + LOW - 0.1, CONC)]
    facade(kit, m, "frame_bronze", bay[0], bay[1], g, g + LOW - 0.1, [dict(s0=0.12, s1=9.69, cols=7, **full)], zones=head)
    facade(kit, m, "frame_bronze", bay[1], bay[2], g, g + LOW - 0.1, [dict(s0=0.12, s1=3.18, cols=2, **full)], zones=head)
    facade(kit, m, "frame_bronze", bay[3], bay[0], g, g + 3.75, [door(1.75, 3.0, g, cols=1), dict(s0=0.15, s1=1.65, cols=1, **full)])
    kit.cap(m, "roof_membrane", [ge, O[22], B, (ge[0], A[1])], g + LOW - 0.1, True)
    kit.cap(m, "paving", [sw, se, ge, (GX, ge[1]), (GX, A[1]), A, r2, (O[15][0], BY), O[16], O[17], O[18]],
            kit.ground(44.6, 85.0) + kit.PAVE_UP, True)       # flush with the walks (Street View Jul 2011)

    # ---- north side: the small entrance and the service yard, both outside the truth outline -----------------------
    vs = [(57.2, 115.85), (57.2, 118.5), (60.9, 118.5), (60.9, 115.82)]
    # vs runs clockwise, so each wall goes from its far corner to have the outside on its right (the openings are symmetric)
    facade(kit, m, BRICK, vs[1], vs[0], g, g + 3.4)
    facade(kit, m, BRICK, vs[2], vs[1], g, g + 3.4, [door(0.9, 2.8, g), dict(s0=0.25, s1=0.8, z0=g + 0.1, z1=g + 2.15, recess=0.1, frame="frame_bronze"),
                                                   dict(s0=2.9, s1=3.45, z0=g + 0.1, z1=g + 2.15, recess=0.1, frame="frame_bronze")])
    facade(kit, m, BRICK, vs[3], vs[2], g, g + 3.4)
    kit.cap(m, "roof_membrane", vs[::-1], g + 3.4, True)
    yard = [((78.0, 102.0), (78.0, 106.6), BRICK), ((78.0, 106.6), (81.8, 106.6), BRICK), ((81.8, 106.5), (86.0, 106.5), "screen_mesh"),
            ((86.0, 106.6), (90.45, 106.6), BRICK)]
    for p, q, mt in yard:
        L, d = unit(p, q)
        c = at(p, q, L / 2)
        t = 0.06 if mt == "screen_mesh" else 0.3
        kit.box(m, mt, (c[0], c[1], g + 1.2), (L, t, 2.4), math.degrees(math.atan2(d[1], d[0])))
        kit.box(hit, "steel_grey", (c[0], c[1], g + 1.2), (L, 0.3, 2.4), math.degrees(math.atan2(d[1], d[0])))
    kit.node("lmk_porter_walls", m, "building", building_id=bid)

    # ---- collision: the plain blocks ----------------------------------------------------------------------------------
    for ring, z0, z1 in ((main, 0, TOP), (ne, 0, NE_TOP), (link, 0, LINK_TOP), (low, 0, LOW), (mid, 0, MID), (bay, 0, LOW),
                         (vs[::-1], 0, 3.4), (slab, FASCIA, LOW)):   # under the canopy it is open: columns only
        kit.prism(hit, "steel_grey", ring, g + z0, g + z1)
    kit.prism(hit, "steel_grey", [(GX, A[1]), A, (A[0], A[1] + 0.3), (GX, A[1] + 0.3)], g, g + 3.75)
    kit.collider("lmk_porter_collision", hit, building_id=bid)
    kit.open_front(bid, slab, "Street View Jul 2011 (worlds_src/street_view/east_south.yaml): a concrete floor under the entrance "
                   "canopy, flush with the walks, round columns at its edge, the walls set back")

    lid = "2018 lidar (USGS 3DEP, public domain), returns per part"
    kit.note("main roof 8.5 m, parapet top 9.2 m; north-east hall roof 7.0, top 7.45 m, south edge y 93.3; link 4.15 m; canopy, "
             "glazed bay and low south bay 4.1..4.2 m; block behind the canopy 6.14 m; north entrance 3.4 m; roof stack 10.9 m", lid, "measured")
    kit.note("upper floor set 1.6 m forward of the south wall east of x 94.4, over a low bay that reaches the outline", lid, "measured")
    kit.note("windows 2.31 m wide in 3.05 m bays, 15 above and 10 below on the south wall, 8 each on the west; the narrower "
             "ones at the east end; doors and glazing under the canopy; glass-block window over the link; north entrance",
             "floor plan, exterior only", "stated")
    kit.note("window heights (0.65..3.3 and 4.85..7.7 m), the pale end panel at the step in the south wall, canopy band 1.15 m "
             "deep, the name in two lines on the west band", "walking-tour frames of 18 Jul 2023, scaled to the lidar height", "seen")
    kit.note("five round columns 0.6 m thick, the fifth inside the corner; pale stone walls and two carved tablets under the "
             "canopy; link fascia of two grey panel rows over full-width glazing, double door", "Street View Jul 2011 in words", "seen")
    kit.note("one window in every bay on both floors of the south wall; each window two panes side by side under one "
             "undivided transom light, on a pale sill (the transom's height is the model's, chosen)",
             "Street View Jul 2011, looked at only (worlds_src/street_view/pass3_guesses.yaml sv3-21)", "seen")
    kit.note("where the five columns stand to the half metre; the link's north face; the service yard's wall lines (lidar "
             "returns at 2..3 m) and its 2.4 m height; the letters' font", "chosen", "guess")
