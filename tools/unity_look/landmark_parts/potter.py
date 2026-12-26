"""Andrey A. Potter Laboratories Building: three storeys of dark brick, off-white panels between brick piers.

East and west walls are three bays of smooth precast panels with rounded lower corners over dark window strips,
between full-height brick piers; the north wall has narrow slit windows in pairs, the south wall is blank. A brick
stair tower stands above the roof at the south-west, a concrete canopy shelters the dock on the south side, a
walled yard closes the south-east corner and a low concrete canopy on brick piers covers the north-east door.
Heights are from the 2018 lidar. The green-roofed link to the north-west lies in another building's outline.
"""
import math

BRICK = "brick_dark_brown"
CONC = "concrete_light"
PANEL = (0.74, 0.72, 0.65)                # smooth off-white precast, flat colour
BOARD = (0.78, 0.74, 0.62)                # the name board
BLUE = (0.03, 0.06, 0.20)
ROOF, PAR = 11.73, 12.6                   # roof; top of the north and south walls
PTOP, PIER = 13.3, 13.7                   # top of the panels; top of the piers between them
STRIPS = ((2.0, 2.6), (5.6, 6.3), (9.45, 10.15))       # window strips; brick below the lowest
TIERS = ((2.6, 5.6), (6.3, 9.45), (10.15, PTOP))       # panel tops are lidar ledges at 5.6, 9.45, 13.3 m
T_ROOF, T_TOP = 14.5, 14.9                # stair tower
SY = 200.2                                # the tall south wall (lidar 199.8..200.0; the outline joins the tower at 200.29)
RECESS = 0.35                             # windows and brick base behind the face of the panels
PW = 0.71                                 # pier width (floor plan, exterior only)

# the truth outline, counter-clockwise
O = [(-71.83, 201.1), (-67.83, 201.1), (-67.83, 198.0), (-53.93, 198.0), (-53.93, 192.5), (-49.13, 192.5), (-49.03, 201.2),
     (-52.73, 201.2), (-52.73, 230.1), (-46.73, 230.1), (-46.73, 236.9), (-52.43, 236.8), (-52.43, 237.6), (-75.93, 237.6),
     (-75.93, 231.3), (-76.03, 229.4), (-77.19, 229.4), (-77.23, 228.59), (-78.53, 228.59), (-78.63, 207.5), (-80.83, 207.5),
     (-80.83, 203.7), (-76.43, 203.7), (-76.43, 199.5), (-73.03, 199.5), (-73.03, 200.29), (-71.83, 200.29)]
# the tall block: south wall, east wall (blank end, then bays), the wall behind the canopy, north, the notch, west bays
M = [(-71.83, SY), (-52.73, SY), (-52.73, 206.32), O[8], O[11], O[12], O[13], O[14], O[15], O[16], O[17], O[18], O[19],
     (-76.43, 207.5), (-76.43, 206.8), (-71.83, 206.8)]
M_TOP = [PAR, PTOP, PAR, PAR, PAR, PAR, PAR, PAR, 13.5, 13.5, 13.5, PAR, PAR, PAR, None, None]
TOWER = [O[23], O[24], O[25], O[26], (-71.83, 206.8), (-76.43, 206.8)]
VEST = [O[21], O[22], (-76.43, 207.5), O[20]]
YARD = [O[4], O[5], O[6], O[7], (-52.73, SY), (-53.93, SY)]
CANOPY = [O[8], O[9], O[10], O[11]]
DOCK = [(-69.5, 196.0), (-60.0, 196.0), (-60.0, SY), (-69.5, SY)]
DOCK_TRUTH = [O[2], O[3], (-53.93, SY), (-67.83, SY)]  # the outline's step south of the tall wall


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
            bars = [(s0 + (s1 - s0 - fw) * i / cols, a, fw, b - a) for i in range(cols + 1)]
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


def yaw(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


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


def parapets(kit, m, ring, tops, g, roof, mat=BRICK, cap=CONC, t=0.45, roofing="roof_gravel"):
    """Inner faces and tops of the walls above the roof (tops[i]: top of the wall ring[i] -> ring[i+1], None: no wall)."""
    n, inner = len(ring), inset(ring, t)
    for i in range(n):
        j = (i + 1) % n
        if tops[i] is not None:
            facade(kit, m, mat, inner[j], inner[i], g + roof, g + tops[i])
            z = g + tops[i]
            m.quad(kit.mat(cap), (*ring[i], z), (*ring[j], z), (*inner[j], z), (*inner[i], z), (0, 0, 1))
        lo, hi = sorted((tops[i - 1] or roof, tops[i] or roof))
        if hi - lo > 0.01:                                 # the end of the higher wall where two heights meet
            facade(kit, m, mat, ring[i], inner[i], g + lo, g + hi)
            facade(kit, m, mat, inner[i], ring[i], g + lo, g + hi)
    kit.cap(m, roofing, ring, g + roof, True)


def tub(kit, m, a, b, s0, s1, z0, z1, r=0.32, out=0.08, back=RECESS):
    """A precast panel on the wall a -> b: a slab with its two lower corners cut off (they are rounded), all faces."""
    mat = kit.mat(PANEL)
    poly = [(s0 + r, z0), (s1 - r, z0), (s1 - 0.25 * r, z0 + 0.25 * r), (s1, z0 + r), (s1, z1), (s0, z1), (s0, z0 + r),
            (s0 + 0.25 * r, z0 + 0.25 * r)]
    _, d = unit(a, b)
    nrm = (d[1], -d[0], 0)

    def P(q, depth):
        x, y = at(a, b, q[0], depth)
        return (x, y, q[1])
    for i in range(1, len(poly) - 1):
        m.tri(mat, (P(poly[0], out), P(poly[i], out), P(poly[i + 1], out)), nrm, [(0, 0)] * 3)
        m.tri(mat, (P(poly[0], -back), P(poly[i + 1], -back), P(poly[i], -back)), (-nrm[0], -nrm[1], 0), [(0, 0)] * 3)
    for p, q in zip(poly, poly[1:] + poly[:1]):
        ds, dz = q[0] - p[0], q[1] - p[1]
        k = math.hypot(ds, dz)
        e = (dz / k * d[0], dz / k * d[1], -ds / k)        # outward in the plane of the wall
        m.quad(mat, P(p, -back), P(q, -back), P(q, out), P(p, out), e)


def bay_wall(kit, m, a, b, g, piers):
    """A panelled side: recessed brick wall with window strips, panels in tiers, brick piers. piers: [(s0, s1)]."""
    L, _ = unit(a, b)
    ra, rb = at(a, b, 0, -RECESS), at(a, b, L, -RECESS)
    bays = [(p[1], q[0]) for p, q in zip(piers, piers[1:])]
    ops = [dict(s0=s0 + 0.02, s1=s1 - 0.02, z0=g + z0, z1=g + z1, recess=0.08, cols=5, frame="frame_dark", fw=0.04)
           for s0, s1 in bays for z0, z1 in STRIPS]
    facade(kit, m, BRICK, ra, rb, g, g + PAR, ops)
    for s0, s1 in piers:
        c = at(a, b, (s0 + s1) / 2, -0.21)
        kit.box(m, BRICK, (c[0], c[1], g + PIER / 2), (s1 - s0, 0.48, PIER), yaw(a, b))
    for s0, s1 in bays:
        for z0, z1 in TIERS:
            tub(kit, m, a, b, s0 + 0.03, s1 - 0.03, g + z0, g + z1)


def build(kit):
    b = kit.building("Potter")
    fp = [(p["e"], p["n"]) for p in b["footprint"]]
    if len(fp) != len(O) or max(math.dist(p, q) for p, q in zip(fp, O)) > 0.05:
        raise ValueError("potter: the truth outline moved; this part is drawn on the outline of 16 Dec 2026")
    kit.replaces_building(b)
    g = kit.ground(-62.0, 190.0)
    bid = b["id"]
    m, hit = kit.mesh(), kit.mesh()

    def wall(a, c, z0, z1, ops=(), mat=BRICK, **kw):
        facade(kit, m, mat, a, c, g + z0, g + z1, ops, **kw)

    def small(s0, s1, z0, z1, **kw):
        o = dict(s0=s0, s1=s1, z0=g + z0, z1=g + z1, recess=0.15, frame="stone_pale", fw=0.12)
        o.update(kw)
        return o

    def door(s0, s1, h=2.15, kind="door_grey", **kw):
        o = dict(s0=s0, s1=s1, z0=g + 0.02, z1=g + h, fill="door", door=kind, frame="frame_grey", recess=0.1)
        o.update(kw)
        return o

    # ---- the tall block ---------------------------------------------------------------------------------------------
    Ls, _ = unit(M[0], M[1])
    south = [small(0.9, 1.5, 8.8, 10.0), small(2.1, 2.7, 8.8, 10.0),                    # two small windows high by the tower
             small(2.1, 2.7, 4.95, 5.85),                                               # a third under them (Street View)
             small(Ls - 1.3, Ls - 0.8, PAR - 1.5, PAR - 1.1, fill="blank", blank="aluminium", fw=0.06),  # vent, east end
             door(9.6, 11.45, h=2.4, cols=2), door(5.2, 6.2)]   # the dock door: floor plan, exterior only
    s0 = -70.31 - M[0][0], -71.82 - M[0][0]                # upstairs the Powers link's double doors open through this wall
    south.append(dict(s0=min(s0), s1=max(s0), z0=g + 3.97, z1=g + 6.17, fill="hole"))
    wall(M[0], M[1], 0, PAR, south)
    wall(M[1], M[2], 0, PTOP)
    Le, _ = unit(M[2], M[3])
    bay_wall(kit, m, M[2], M[3], g, [(0.0, PW), (7.62, 8.33), (15.24, 15.94), (22.86, Le)])
    wall(M[3], M[4], 0, PAR, [door(0.5, 2.4, kind="glass_dark", frame="frame_dark", cols=2)])
    wall(M[4], M[5], 0, PAR)
    Ln, _ = unit(M[5], M[6])
    slits = [small(Ln - c - 0.2, Ln - c + 0.2, f + 0.9, f + 2.7, fw=0.1) for c in (2.53, 4.25, 8.98, 10.70, 15.43, 17.15)
             for f in (0.0, 3.85, 7.7)]
    slits.append(small(Ln - 6.25, Ln - 5.75, PAR - 1.3, PAR - 0.95, fill="blank", blank="aluminium", fw=0.06))   # vent
    wall(M[5], M[6], 0, PAR, slits)
    # the link to COB: its double doors at the ground floor, y 230.46 to 232.03 (floor plan, exterior only: a wall stood across)
    for i, y0, y1 in ((6, 231.32, 232.03), (7, 230.46, 231.28)):
        L, _ = unit(M[i], M[i + 1])
        t = sorted((M[i][1] - y) / (M[i][1] - M[i + 1][1]) * L for y in (y0, y1))
        wall(M[i], M[i + 1], 0, PAR, [dict(s0=t[0], s1=t[1], z0=g + 0.02, z1=g + 2.17, fill="hole")])
    for i in (8, 9, 10):
        wall(M[i], M[i + 1], 0, 13.5)
    Lw, _ = unit(M[11], M[12])
    bay_wall(kit, m, M[11], M[12], g, [(0.0, 0.5), (6.33, 7.03), (13.94, 14.65), (Lw - 0.5, Lw)])
    wall(M[12], M[13], 0, PAR)
    wall(M[13], M[14], 0, PAR)
    parapets(kit, m, M, M_TOP, g, ROOF)
    kit.box(m, "steel_dark", (-59.6, 227.4, g + ROOF + 0.5), (2.6, 1.6, 1.0))           # the mast's cabin (2023 aerial)
    kit.cyl(m, "steel_grey", (-59.6, 227.4, g + ROOF + 1.0), 0.05, 5.4, 6)              # mast to 18.1 m (lidar)
    kit.box(m, "aluminium", (-57.4, 229.4, g + ROOF + 0.45), (1.0, 1.6, 0.9))           # one white roof unit (2023 aerial)

    # ---- the stair tower ----------------------------------------------------------------------------------------------
    for i in (0, 1, 2):
        wall(TOWER[i], TOWER[i + 1], 0, T_TOP)
    wall(TOWER[3], TOWER[4], ROOF, T_TOP)
    wall(TOWER[4], TOWER[5], ROOF, T_TOP)
    wall(TOWER[5], TOWER[0], 0, T_TOP)
    parapets(kit, m, TOWER, [T_TOP] * 6, g, T_ROOF, t=0.3, cap="frame_dark", roofing="roof_membrane_dark")
    for x, y in ((-75.6, 200.3), (-72.6, 201.0), (-75.6, 203.1)):                      # aerials on the tower, to 17.8 m (lidar)
        kit.cyl(m, "steel_grey", (x, y, g + T_ROOF), 0.03, 3.3, 5)
    kit.beam(m, "steel_grey", (-75.6, 200.3, g + 17.5), (-72.6, 201.0, g + 17.5), 0.04)

    # ---- the low glazed entrance in the corner by the tower -----------------------------------------------------------
    vz = [(g + 2.35, g + 2.7, "frame_bronze")]
    glass = dict(z0=g + 0.1, z1=g + 2.3, recess=0.06, frame="frame_bronze")
    facade(kit, m, "frame_bronze", VEST[0], VEST[1], g, g + 2.7, [dict(s0=0.1, s1=1.25, **glass), door(1.3, 3.1, kind="glass_dark",
               frame="frame_bronze", cols=2), dict(s0=3.15, s1=4.3, **glass)], zones=vz)
    facade(kit, m, "frame_bronze", VEST[3], VEST[0], g, g + 2.7, [dict(s0=0.1, s1=3.7, cols=3, **glass)], zones=vz)
    facade(kit, m, "frame_bronze", M[12], VEST[3], g, g + 2.7, [dict(s0=0.1, s1=2.1, cols=2, **glass)], zones=vz)
    kit.cap(m, "roof_membrane_dark", VEST, g + 2.7, True)

    # ---- the dock canopy: a concrete slab on a brick side wall and a pier ------------------------------------------------
    kit.prism(m, CONC, DOCK, g + 4.2, g + 4.7, top="roof_membrane")
    kit.box(m, BRICK, (-69.35, (196.3 + SY) / 2, g + 2.1), (0.3, SY - 196.3, 4.2))
    kit.box(m, BRICK, (-60.3, 196.35, g + 2.1), (0.5, 0.5, 4.2))
    # ---- the walled yard at the south-east corner, open to the sky; a screen wall for the bins west of it ---------------
    yz = [(g + 3.35, g + 3.6, CONC)]
    yin = inset(YARD, 0.3)
    for i in range(len(YARD)):
        p, q = YARD[i], YARD[(i + 1) % len(YARD)]
        if i == 3:                                         # the tall block's own east wall
            continue
        L, _ = unit(p, q)
        ops = [door(L - 2.0, L - 1.0)] if i == 0 else []
        facade(kit, m, BRICK, p, q, g, g + 3.6, ops, zones=yz)
        ip, iq = yin[(i + 1) % len(YARD)], yin[i]          # the inner face, with the door's way through it
        Li, di = unit(ip, iq)
        inner = []
        for o in ops:
            _, d = unit(p, q)
            for k in ("s0", "s1"):
                x, y = p[0] + o[k] * d[0], p[1] + o[k] * d[1]
                inner.append((x - ip[0]) * di[0] + (y - ip[1]) * di[1])
        ways = [dict(s0=min(inner[j:j + 2]), s1=max(inner[j:j + 2]), z0=g + 0.02, z1=ops[j // 2]["z1"], fill="hole", recess=0.2)
                for j in range(0, len(inner), 2)]
        facade(kit, m, BRICK, ip, iq, g, g + 3.6, ways)
        m.quad(kit.mat(CONC), (*p, g + 3.6), (*q, g + 3.6), (*yin[(i + 1) % len(YARD)], g + 3.6), (*yin[i], g + 3.6), (0, 0, 1))
    for x in (-51.6, -49.6):                               # yellow posts by the yard door
        kit.cyl(m, (0.75, 0.6, 0.05), (x, 192.1, g), 0.08, 1.1, 8)
    screen = [((-56.95, 197.3), (6.1, 0.3)), ((-59.85, 195.3), (0.3, 4.0))]
    for c, size in screen:
        kit.box(m, BRICK, (c[0], c[1], g + 1.67), (size[0], size[1], 3.35))
        kit.box(m, CONC, (c[0], c[1], g + 3.47), (size[0] + 0.04, size[1] + 0.04, 0.25))
        kit.box(hit, "steel_grey", (c[0], c[1], g + 1.8), (size[0], size[1], 3.6))

    # ---- the north-east canopy: weathered concrete band on brick, a closed part and an open porch ---------------------
    kit.prism(m, CONC, CANOPY, g + 2.25, g + 3.1, top="roof_membrane", sides=False)
    for p, q in zip(CANOPY[:3], CANOPY[1:]):
        L, _ = unit(p, q)
        wall(p, q, 2.25, 3.1, mat=CONC)
        for k in range(1, int(L / 2.27) + 1):              # joints between the band's panels
            c = at(p, q, min(L - 0.02, k * 2.27), 0.004)
            kit.box(m, "concrete_dark", (c[0], c[1], g + 2.675), (0.03, 0.012, 0.85), yaw(p, q))
    room = [(-52.6, 232.7), (-46.95, 232.7), (-46.95, 236.7), (-52.45, 236.7)]
    facade(kit, m, BRICK, room[0], room[1], g, g + 2.25)
    facade(kit, m, BRICK, room[1], room[2], g, g + 2.25, [dict(s0=1.05, s1=2.95, z0=g + 0.03, z1=g + 2.2, fill="blank", recess=0.08,
                                                          blank=kit.mat((0.80, 0.80, 0.77)), frame=None)])
    facade(kit, m, BRICK, room[2], room[3], g, g + 2.25)
    kit.box(m, BRICK, (-47.25, 230.4, g + 1.125), (0.6, 0.6, 2.25))
    x0 = M[3][0] + 0.05                                    # the name board on the wall above the canopy
    kit.box(m, BOARD, (x0, 233.7, g + 4.9), (0.08, 2.9, 1.7))
    kit.box(m, BLUE, (x0 + 0.02, 233.7, g + 5.63), (0.08, 2.9, 0.2))
    for text, z0, z1 in (("ANDREY A.", 5.2, 5.45), ("POTTER", 4.72, 5.14), ("BUILDING", 4.35, 4.6)):
        kit.sign(m, text, (x0 + 0.04, 232.5), (x0 + 0.04, 234.9), g + z0, g + z1, rgb=(0.04, 0.05, 0.12), proud=0.012)
    kit.node("lmk_potter_walls", m, "building", building_id=bid)

    # ---- collision: plain blocks on the truth outline, open where it is open: the dock under its canopy and the porch under
    # the north-east canopy (both shut until 25 Dec 2026), which the truth outline counts as building
    porch = [CANOPY[0], CANOPY[1], (CANOPY[1][0], room[1][1]), (CANOPY[0][0], room[0][1])]
    kit.open_air(porch)
    kit.open_front(bid, porch, "this part's note: a brick pier under a concrete canopy, an open porch beside a closed room")
    kit.open_front(bid, DOCK_TRUTH,
                   "this part's note: the dock, a slab on a brick side wall and a pier, a screen wall beside it")
    kit.box(hit, "steel_grey", (-47.25, 230.4, g + 1.125), (0.6, 0.6, 2.25))
    for ring, z0, z1 in ((M, 0, PTOP), (TOWER, 0, T_TOP), (VEST, 0, 2.7), (YARD, 0, 3.6), (CANOPY, 2.25, 3.1),
                         ([(CANOPY[0][0], room[0][1]), room[1], room[2], CANOPY[3]], 0, 2.25),
                         ([O[26], O[0], O[1], (-67.83, SY), (-71.83, SY)], 0, 4.7), (DOCK, 4.2, 4.7)):
        kit.prism(hit, "steel_grey", ring, g + z0, g + z1)
    kit.box(hit, "steel_grey", (-69.35, (196.3 + SY) / 2, g + 2.1), (0.3, SY - 196.3, 4.2))
    kit.box(hit, "steel_grey", (-60.3, 196.35, g + 2.1), (0.5, 0.5, 4.2))
    kit.collider("lmk_potter_collision", hit, building_id=bid)

    lid = "2018 lidar (USGS 3DEP, public domain), returns per part"
    kit.note("roof 11.73 m; north and south wall tops 12.6 m; panel tiers end at 5.6, 9.45 and 13.3 m (three ledges on the west "
             "side), piers 13.7 m; stair tower roof 14.5, top 14.9 m, aerials to 17.8 m; roof mast to 18.1 m; dock canopy top "
             "4.7 m over x -69.5..-60; yard walls 3.3..3.9 m; north-east canopy top 3.1 m; glazed entrance 2.7 m", lid, "measured")
    kit.note("the tall south wall stands at y 199.8..200.0 in the lidar; drawn at 200.2 where the outline meets the tower. The "
             "outline's step to y 198.0 is the dock, not a wall", lid, "measured")
    kit.note("three bays 6.9 m wide between piers 0.71 m wide on the east and west walls; slit windows 0.4 m wide in pairs on "
             "the north wall; where the dock door and the north-east door are", "floor plan, exterior only", "stated")
    kit.note("the dock's door under the canopy is a double swing door (x -61.3, 1.8 m wide), not a roll-up; the plan's "
             "double door by the tower (x -70.1) opens into the Powers building's connecting block, not outdoors",
             "floor plan, exterior only (door swings on the outer wall)", "measured")
    kit.note("panels 3.0..3.15 m tall with rounded lower corners over window strips 0.6..0.7 m tall, brick base 2.0 m; the two "
             "small windows high on the south wall; yard door, yellow posts, pale coping; the north-east canopy's band 0.85 m "
             "deep in panels on brick, its white panel; the name board with a blue top stripe",
             "walking-tour frames of 18 Jul 2023, scaled to the lidar heights", "seen")
    kit.note("north wall: three pairs of single-pane windows in pale frames on each of the three floors (agrees with the "
             "plan) and one small vent high up between the middle and west pairs; south wall: a third small window under "
             "the two high ones, just over the dock canopy's west end, and a small vent high at the east end; the east "
             "side's panels show vertical joints (not drawn)",
             "Street View Jul 2011, looked at only (worlds_src/street_view/pass3_guesses.yaml sv3-23, sv3-24, sv3-25)", "seen")
    kit.note("the vents' and the third window's places and sizes; slit windows 1.8 m tall; the screen wall for the bins "
             "west of the yard (vans stood in front of it in Jul 2011); depth of the window strips behind the panels (0.35 m); "
             "lights per strip (trees in front); what stands under the north part of the north-east canopy; the glazed "
             "entrance's door", "chosen", "guess")
