"""Millard E. Gyte Science Building with its east annex, both whole buildings.

A two-storey red-brown brick ring round an open courtyard: the solid west block with the two-storey glazed
north-west entrance in its pale stone frame and the rooftop plant, the north wing with its two long window
bands, the brick east wing, and the south wing as one storey over the open floor on two rows of round tiled
columns (kept from the truth layer: outline, courtyard, open floor, columns, 3.0 m clear). Windows in threes in
pale stone frames. The annex: one tall storey with a row of glass-block windows at the ground. North of the
outline: the low block, the link going north, the north-east entrance block. Heights: 2018 lidar. Where windows
and doors are along the outer wall: "floor plan, exterior only". The rest: public photos, the Street View notes
in worlds_src/street_view/gyte.yaml and the 2023 aerial, looked at, never copied. Simulation only.
"""
import math

BRICK, STONE = "brick_red_brown", "stone_pale"
LINK_BRICK = "brick_buff@0.86,0.80,0.74"         # the link going north is of a lighter brick
ROOF_RGB, DUCT_RGB, PLANT_ROOF = (0.72, 0.72, 0.70), (0.74, 0.74, 0.72), (0.40, 0.41, 0.42)
TILE_RGB = (0.52, 0.53, 0.53)                    # small grey mosaic tiles on the columns
BLOCK_RGB = (0.50, 0.56, 0.54)                   # glass block
# heights above the ground at the building
TOP = 8.65                                       # parapet, all round (lidar 8.6 to 8.8)
R_MAIN, R_EAST, R_SOUTH, A_ROOF, A_TOP = 8.3, 8.0, 7.75, 5.0, 5.3
CLEAR, CEIL = 3.05, 3.2                          # under the edge band (the truth layer keeps 3.0 clear), soffit
GR, F1, F2 = (0.25, 1.15), (2.1, 4.2), (5.0, 7.3)   # window rows: at the ground, first and second floor (seen, +/- 0.3)
# "floor plan, exterior only": spans along the walls, campus metres (the sheets laid on the truth outline)
W_GR = ((86.1, 90.45), (97.7, 101.95), (104.3, 108.65), (110.95, 115.3), (117.6, 121.95))
W_F1 = W_GR[1:]
W_F2 = ((91.95, 95.2),) + W_GR[1:]
W_DOOR = (92.05, 95.1)                           # west entrance; its stone frame goes up round the window over it
N_F1 = ((-116.6, -112.2), (-109.9, -105.5), (-103.2, -98.8), (-96.5, -92.1))
N_GR = N_F1[:3]
N_ENT = (-121.4, -118.3)                         # the two-storey glazed north-west entrance
S_GR = ((-126.9, -122.6), (-119.0, -114.7), (-111.4, -105.4), (-102.5, -98.2), (-95.4, -91.1), (-88.3, -85.5))
S_BAND, N_BAND = (-81.0, -23.2), (-70.3, -26.9)  # the long window bands: south wing; north wing, both floors
C_BAND = (-75.2, -32.8)                          # courtyard, north side, both floors
C_GR = ((-68.5, -61.5), (-57.6, -50.6), (-46.6, -39.6))
C_WEST = ((91.9, 93.1), (95.3, 96.4), (98.6, 99.8))
C_DOOR = (101.97, 102.87)                        # a door from the west block into the court ("floor plan, exterior only")
C_EAST = ((90.3, 91.7), (93.2, 97.7))
E_F2 = ((88.25, 91.1), (92.85, 95.7), (97.2, 100.45), (101.8, 103.5), (107.6, 109.2), (110.55, 112.15))
A_GR = ((86.4, 90.8), (94.9, 97.6), (100.1, 104.5), (107.0, 109.7), (112.2, 115.0), (117.4, 120.3), (122.7, 125.5))
A_F1 = ((86.4, 90.8), (93.2, 97.7), (100.1, 104.5))
A_SOUTH = (-16.6, -10.6)
# the truth layer's columns (worlds_src/pnw_hammond_building_details.yaml): round, 0.6 m
COLS_S = dict(n=11, a=(-23.0, 80.25), b=(-79.0, 80.25))
COLS_N = dict(n=8, a=(-34.2, 87.25), b=(-73.4, 87.25))
# rooftop plant on the west block and the parts north of the outline: 2018 lidar over the 2023 aerial
PLANT = (((-120.0, -78.8, 97.7, 107.0), 11.6), ((-98.5, -78.8, 105.0, 116.0), 12.7))
DUCTS = ((-125.4, -84.0, 118.8, 120.4), (-125.4, -123.6, 96.0, 118.8), (-125.4, -81.0, 95.0, 96.6))
UNITS = ((-98.6, 90.6), (-93.6, 90.6), (-88.8, 90.6), (-84.4, 90.6))
LOW = ((-91.5, -73.5, 125.0, 137.2), 2.6)
NOOK = ((-76.0, -73.5, 122.5, 125.0), 2.6)
LINK = ((-73.5, -70.8, 122.5, 139.5), 5.9)
LINK_W = ((124.7, 127.8), (129.9, 133.0), (135.1, 138.1))
NE = ([(-26.0, 122.5), (-22.0, 122.5), (-22.0, 127.0), (-15.2, 127.0), (-15.2, 131.2), (-12.4, 131.2), (-12.4, 134.0),
       (-19.5, 134.0), (-19.5, 131.2), (-21.1, 131.2), (-21.1, 129.0), (-26.0, 129.0)], 5.4)
NE_DOORS = ((-25.3, -23.9), (-23.2, -21.7))
NE_LOW = ((-12.4, -6.0, 127.0, 137.5), 2.9)


def rect(x0, x1, y0, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


FRONT = ((0, -1, 0),)                                   # a wall-aligned box's face toward the outside
SILL = ((0, -1, 0), (0, 0, 1), (1, 0, 0), (-1, 0, 0))   # a sill: its front, top and ends


class Wall:
    """An east-west or north-south wall p0 -> p1 (outside on the right), drawn when done() is called."""

    def __init__(self, kit, m, p0, p1, z0, z1, mat=BRICK, zones=()):
        self.kit, self.m, self.p0, self.p1, self.z0, self.z1, self.mat, self.zones = kit, m, p0, p1, z0, z1, mat, list(zones)
        self.L = math.dist(p0, p1)
        self.d = ((p1[0] - p0[0]) / self.L, (p1[1] - p0[1]) / self.L)
        self.n = (self.d[1], -self.d[0])
        self.i = 0 if abs(self.d[0]) > 0.5 else 1
        self.yaw = math.degrees(math.atan2(self.d[1], self.d[0]))
        self.ops = []

    def span(self, a, b):
        return sorted((abs(a - self.p0[self.i]), abs(b - self.p0[self.i])))

    def box(self, mat, s0, s1, z0, z1, o0, o1, faces=FRONT):
        """A box along the wall from s0 to s1, from o0 to o1 out of the wall face (negative: behind it). Only its face
        toward the outside by default: frames and mullions read the same and cost a sixth of the triangles."""
        s, o = (s0 + s1) / 2, (o0 + o1) / 2
        c = (self.p0[0] + s * self.d[0] + o * self.n[0], self.p0[1] + s * self.d[1] + o * self.n[1], (z0 + z1) / 2)
        self.kit.box(self.m, mat, c, (s1 - s0, o1 - o0, z1 - z0), self.yaw, faces=faces)

    def group(self, a, b, z, n=3, pane=None, rail=True):
        """Windows side by side in one pale stone frame with stone mullions (the building's threes)."""
        s0, s1 = self.span(a, b)
        z0, z1 = z
        fw, mw, deep = 0.2, 0.26, 0.15
        self.ops.append(dict(s0=s0, s1=s1, z0=z0, z1=z1, recess=deep, frame=None, **({"glass": pane} if pane else {})))
        self.box(STONE, s0, s0 + fw, z0, z1, -deep, 0.03)
        self.box(STONE, s1 - fw, s1, z0, z1, -deep, 0.03)
        self.box(STONE, s0 + fw, s1 - fw, z1 - fw, z1, -deep, 0.03)
        self.box(STONE, s0 - 0.04, s1 + 0.04, z0, z0 + 0.12, -deep, 0.07, faces=SILL)
        w = (s1 - s0 - 2 * fw - (n - 1) * mw) / n
        for k in range(n):
            u = s0 + fw + k * (w + mw)
            if k:
                self.box(STONE, u - mw, u, z0 + 0.12, z1 - fw, -deep, 0.03)
            if rail:
                self.box("frame_white", u, u + w, (z0 + z1) / 2 - 0.03, (z0 + z1) / 2 + 0.03, -deep, -deep + 0.05)

    def band(self, a, b, z, lights, piers=()):
        """A long strip of dark-framed windows, split by pale stone piers, on a stone sill."""
        s0, s1 = self.span(a, b)
        self.ops.append(dict(s0=s0, s1=s1, z0=z[0], z1=z[1], recess=0.14, frame="frame_dark", fw=0.07, cols=lights))
        self.box(STONE, s0 - 0.1, s1 + 0.1, z[0] - 0.14, z[0], -0.14, 0.06, faces=SILL)
        for p in piers:
            s = abs(p - self.p0[self.i])
            if s0 + 0.4 < s < s1 - 0.4:
                self.box(STONE, s - 0.22, s + 0.22, z[0], z[1], -0.14, 0.04)

    def door(self, a, b, z0, z1, leaves=2, glass=True, stone=False):
        s0, s1 = self.span(a, b)
        kw = dict(cols=leaves, fw=0.08, leaf=True) if glass else dict(fill="door", door="door_grey", cols=leaves)
        self.ops.append(dict(s0=s0, s1=s1, z0=z0, z1=z1, recess=0.14, frame="frame_dark", **kw))
        if stone:
            for u0, u1, v0, v1 in ((s0 - 0.2, s0, z0, z1 + 0.2), (s1, s1 + 0.2, z0, z1 + 0.2), (s0, s1, z1, z1 + 0.2)):
                self.box(STONE, u0, u1, v0, v1, -0.05, 0.04)

    def glazing(self, a, b, z0, z1, cols, rows=1):
        s0, s1 = self.span(a, b)
        self.ops.append(dict(s0=s0, s1=s1, z0=z0, z1=z1, recess=0.12, frame="frame_dark", fw=0.07, cols=cols, rows=rows))

    def done(self, hit=None, hz=None):
        door = [self.kit.door_like(q, self.p0, self.p1) for q in self.ops]       # a door with leaves: the kit's frame
        ops = [q if dr else dict(q, frame=None) for q, dr in zip(self.ops, door)]
        self.kit.facade(self.m, self.mat, self.p0, self.p1, self.z0, self.z1, ops, zones=self.zones)
        for q, dr in zip(self.ops, door):                   # the kit's frames, drawn here as front faces only
            fr = q.get("frame", "frame_black")
            if not fr or q.get("fill") == "hole" or dr:
                continue
            fw, r = q.get("fw", 0.05), q.get("recess", 0.12)
            fd, cols, rows = min(0.06, r), int(q.get("cols", 1)), int(q.get("rows", 1))
            a, b = q["z0"], q["z1"]
            for i in range(cols + 1):
                u = q["s0"] + (q["s1"] - q["s0"] - fw) * i / cols
                self.box(fr, u, u + fw, a, b, -r, -r + fd)
            for j in range(rows + 1):
                v = a + (b - a - fw) * j / rows
                self.box(fr, q["s0"], q["s1"], v, v + fw, -r, -r + fd)
        if hit is not None:
            lo, hi = hz or (self.z0, self.z1)
            self.kit.facade(hit, "steel_grey", self.p0, self.p1, lo, hi)


def coping(kit, m, ring, z, closed=True):
    pts = ring + ring[:1] if closed else ring
    for a, b in zip(pts, pts[1:]):
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        long = 0.36 if abs(b[0] - a[0]) > abs(b[1] - a[1]) else -0.36          # east-west pieces take the corners
        kit.box(m, STONE, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, z + 0.03), (math.dist(a, b) + long, 0.36, 0.1), yaw)


def inner_parapet(kit, m, ring, z0, z1, mat):
    """The roof side of a parapet 0.3 m thick: ring counter-clockwise for an outer edge, clockwise round a court."""
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        n = (-(b[1] - a[1]) / L * 0.3, (b[0] - a[0]) / L * 0.3)
        kit.facade(m, mat, (b[0] + n[0], b[1] + n[1]), (a[0] + n[0], a[1] + n[1]), z0, z1)


def block(kit, m, hit, r, lo, top, mat, cap=True):
    """A plain flat-roofed part: brick to its top, a pale coping."""
    ring = rect(*r) if len(r) == 4 and not isinstance(r[0], tuple) else list(r)
    kit.prism(m, mat, ring, lo, top, top="roof_membrane")
    if cap:
        coping(kit, m, ring, top)
    if hit is not None:
        kit.prism(hit, "steel_grey", ring, lo, top)


def build(kit):
    b, an = kit.building("Gyte Science"), kit.building("Gyte Annex")
    kit.replaces_building(b)
    kit.replaces_building(an)
    g = float(b["ground_u"])
    fp = [(p["e"], p["n"]) for p in b["footprint"]]
    (X0, Y0), (XS, _), (_, YS), (X1, _), (_, YN), (XN, _), (_, YW), _ = fp       # see the truth outline
    cy = [(p["e"], p["n"]) for p in b["courtyards"][0]["outline"]]
    CX0, CX1 = min(p[0] for p in cy), max(p[0] for p in cy)
    CY0, CY1 = min(p[1] for p in cy), max(p[1] for p in cy)
    og = [(p["e"], p["n"]) for p in b["open_ground_floor"][0]["outline"]]
    YE = og[2][1]                                           # the east wing's end wall on the open floor
    doors = {d["name"]: d for d in b["doors"]}
    afp = [(p["e"], p["n"]) for p in an["footprint"]]
    AX1, AY0, AY1 = afp[1][0], afp[0][1], afp[2][1]

    def Z(h):
        return g + h
    roofc, duct, tile, white = kit.mat(ROOF_RGB), kit.mat(DUCT_RGB), kit.mat(TILE_RGB), kit.mat((0.80, 0.79, 0.76))
    blockglass = "gyte_glass_block"
    kit.mats.defs[blockglass] = dict(tex=None, rgba=[*BLOCK_RGB, 1.0], metal=0.0, rough=0.25, tile=None, size="",
                                     source="flat PBR colour: glass block")
    walls, low, roof, hit = kit.mesh(), kit.mesh(), kit.mesh(), kit.mesh()
    floor_u = b["floor_u"]

    def cols_of(c):
        return [(c["a"][0] + (c["b"][0] - c["a"][0]) * i / (c["n"] - 1), c["a"][1]) for i in range(c["n"])]

    # -- west block ------------------------------------------------------------------------------------------
    w = Wall(kit, walls, (X0, YW), (X0, Y0), g, Z(TOP))                         # west side
    for s, z in ((W_GR, GR), (W_F1, F1), (W_F2, F2)):
        for a, c in s:
            w.group(a, c, (Z(z[0]), Z(z[1])))
    w.door(*W_DOOR, Z(0.02), Z(2.6), leaves=4)
    s0, s1 = w.span(*W_DOOR)
    for u in (s0 - 0.75, s1 + 0.3):                                             # its stone frame, two storeys high
        w.box(STONE, u, u + 0.45, g, Z(F2[1]), -0.05, 0.15, faces="all")
    w.box(STONE, s0 - 0.3, s1 + 0.3, Z(2.6), Z(F2[0]), -0.05, 0.06, faces="all")
    w.box(STONE, s0 - 0.75, s1 + 0.75, Z(F2[1]), Z(F2[1] + 0.3), -0.05, 0.15, faces="all")
    w.done(hit)
    w = Wall(kit, walls, (XN, YW), (X0, YW), g, Z(TOP))                         # north side
    for s, z in ((N_GR, GR), (N_F1, F1), (N_F1, F2)):
        for a, c in s:
            w.group(a, c, (Z(z[0]), Z(z[1])))
    s0, s1 = w.span(*N_ENT)
    et = 7.45
    w.ops.append(dict(s0=s0, s1=s1, z0=Z(0.02), z1=Z(2.2), recess=0.2, frame="frame_dark", fw=0.09, cols=3, leaf=True))
    w.ops.append(dict(s0=s0, s1=s1, z0=Z(2.2), z1=Z(et), recess=0.2, frame="frame_dark", fw=0.09, cols=3, rows=3))
    for u in (s0 - 0.7, s1):
        w.box(STONE, u, u + 0.7, g, Z(et), -0.2, 0.15, faces="all")
    w.box(STONE, s0 - 0.7, s1 + 0.7, Z(et), Z(et + 0.6), -0.2, 0.15, faces="all")
    p = [(w.p0[0] + s * w.d[0] - 0.17 * w.n[0], w.p0[1] + s * w.d[1] - 0.17 * w.n[1]) for s in (s0 + 0.5, s1 - 0.5)]
    kit.sign(walls, "Gyte Building", p[0], p[1], Z(2.7), Z(3.0), rgb=(0.75, 0.75, 0.75), proud=0.0)
    w.done(hit)
    w = Wall(kit, walls, (X0, Y0), (XS, Y0), g, Z(TOP))                         # south side: low windows only
    for a, c in S_GR:
        w.group(a, c, (Z(GR[0]), Z(GR[1])), n=3 if c - a < 5 else 4)
    w.done(hit)
    Wall(kit, walls, (XS, Y0), (XS, YS), g, Z(TOP)).done(hit)
    Wall(kit, walls, (XN, YN), (XN, YW), g, Z(TOP)).done(hit)

    # -- north wing, east wing, the courtyard's walls ----------------------------------------------------------
    w = Wall(kit, walls, (X1, YN), (XN, YN), g, Z(TOP))
    piers = [N_BAND[0] + (N_BAND[1] - N_BAND[0]) * k / 8 for k in range(1, 8)]
    for z in (F1, F2):
        w.band(*N_BAND, (Z(z[0]), Z(z[1])), 40, piers)
    w.group(-41.3, -34.0, (Z(GR[0]), Z(GR[1])), n=4)
    w.door(-70.5, -69.5, Z(1.7), Z(3.85), leaves=1, glass=False, stone=True)     # at the head of the outside stair
    w.done(hit)
    w = Wall(kit, walls, (CX0, CY1), (CX1, CY1), g, Z(TOP))                     # courtyard, north side
    piers = [C_BAND[0] + (C_BAND[1] - C_BAND[0]) * k / 8 for k in range(1, 8)]
    for z in (F1, F2):
        w.band(*C_BAND, (Z(z[0]), Z(z[1])), 40, piers)
    for a, c in C_GR:
        w.group(a, c, (Z(GR[0]), Z(GR[1])), n=4)
    w.done(hit)
    w = Wall(kit, walls, (CX0, CY0), (CX0, CY1), g, Z(TOP))                     # courtyard, west side
    for a, c in C_WEST:
        w.group(a, c, (Z(F1[0]), Z(F1[1])), n=1)
    w.door(*C_DOOR, Z(0.01), Z(2.15), leaves=1)                                # into the court (floor plan)
    c0, c1 = w.span(*C_DOOR)                     # Street View: a flat dark-edged overhang over it, a railing to it
    w.box("concrete_light", c0 - 0.6, c1 + 0.6, Z(2.55), Z(2.75), 0.0, 1.2, faces="all")
    w.box("steel_dark", c0 - 0.6, c1 + 0.6, Z(2.55), Z(2.8), 1.2, 1.26, faces="all")
    r0, r1, out = 1.0, c0 - 0.3, 1.4
    pt = lambda s_: (CX0 + out, CY0 + s_)
    for z in (0.55, 1.05):
        kit.beam(walls, "steel_dark", (*pt(r0), Z(z)), (*pt(r1), Z(z)), 0.045, 0.045)
    k = max(2, round((r1 - r0) / 1.5))
    for i in range(k + 1):
        p = pt(r0 + (r1 - r0) * i / k)
        kit.beam(walls, "steel_dark", (*p, Z(0.0)), (*p, Z(1.05)), 0.045, 0.045)
    w.done(hit)
    w = Wall(kit, walls, (CX1, CY1), (CX1, CY0), g, Z(TOP))                     # courtyard, east side
    for z in (F1, F2):
        w.group(*C_EAST[0], (Z(z[0]), Z(z[1])), n=1)
        w.group(*C_EAST[1], (Z(z[0]), Z(z[1])), n=3)
    w.done(hit)
    w = Wall(kit, walls, (X1, AY0), (X1, YN), Z(A_TOP), Z(TOP))                 # east wall, over the annex roof
    for a, c in E_F2:
        w.group(a, c, (Z(5.75), Z(F2[1])), n=2 if c - a > 2 else 1)
    w.done(hit, (g, Z(TOP)))

    # -- south wing: one storey over the open floor -------------------------------------------------------------
    edge = [(Z(CLEAR), Z(3.75), "concrete_light")]
    w = Wall(kit, walls, (XS, YS), (X1, YS), Z(CLEAR), Z(TOP), zones=edge)
    w.band(*S_BAND, (Z(F2[0]), Z(7.0)), 40, [x for x, _ in cols_of(COLS_S)])
    w.done(hit)
    Wall(kit, walls, (X1, YS), (X1, AY0), Z(CLEAR), Z(TOP), zones=edge).done(hit)
    Wall(kit, walls, (CX1, CY0), (CX0, CY0), Z(CLEAR), Z(TOP), zones=edge).done(hit)
    openf = [(XS, YS), (X1, YS), (X1, YE), (CX1, YE), (CX1, CY0), (XS, CY0)]
    kit.cap(low, white, openf, Z(CEIL), False)
    kit.cap(low, "paving", openf, floor_u, True)
    kit.cap(hit, "steel_grey", openf, Z(CLEAR), False)
    for x, y in cols_of(COLS_S) + cols_of(COLS_N):
        kit.cyl(low, tile, (x, y, g), 0.3, CEIL, 16)
        kit.cyl(hit, "steel_grey", (x, y, g), 0.3, CLEAR, 8)
    dw, dg, de = doors["west end"], doors["G-3"], doors["east end"]
    w = Wall(kit, low, (XS, YS), (XS, CY0), g, Z(CEIL), mat=STONE)              # the west block's glass entrance wall
    w.glazing(YS + 1.2, dw["n"] - 0.95, Z(0.1), Z(2.9), 4)
    w.door(dw["n"] - 0.9, dw["n"] + 0.9, Z(0.02), Z(2.2))
    w.glazing(dw["n"] - 0.9, dw["n"] + 0.9, Z(2.26), Z(2.9), 2)
    w.glazing(dw["n"] + 0.95, CY0 - 1.2, Z(0.1), Z(2.9), 4)
    w.done(hit)
    w = Wall(kit, low, (XS, CY0), (CX0, CY0), g, Z(CEIL), mat=STONE)            # the glass lobby, door G-3
    w.glazing(XS + 0.5, dg["e"] - 0.95, Z(0.1), Z(2.9), 2)
    w.door(dg["e"] - 0.9, dg["e"] + 0.9, Z(0.02), Z(2.2))
    w.glazing(dg["e"] - 0.9, dg["e"] + 0.9, Z(2.26), Z(2.9), 2)
    w.glazing(dg["e"] + 0.95, CX0 - 0.5, Z(0.1), Z(2.9), 2)
    w.done(hit)
    w = Wall(kit, low, (CX1, YE), (X1, YE), g, Z(CEIL), mat=STONE)              # the east wing's end: doors in stone panels
    w.glazing(de["e"] - 1.6, de["e"] - 0.95, Z(0.1), Z(2.9), 1)
    w.door(de["e"] - 0.9, de["e"] + 0.9, Z(0.02), Z(2.2))
    w.glazing(de["e"] - 0.9, de["e"] + 0.9, Z(2.26), Z(2.9), 2)
    w.glazing(de["e"] + 0.95, de["e"] + 1.6, Z(0.1), Z(2.9), 1)
    w.done(hit)
    Wall(kit, low, (CX1, CY0), (CX1, YE), g, Z(CEIL), mat=STONE).done(hit)
    Wall(kit, low, (X1, YE), (X1, AY0), g, Z(CEIL)).done(hit)                    # the annex's wall in the east mouth

    # -- roofs and the plant on the west block ------------------------------------------------------------------
    for r, h in ((rect(X0, XS, Y0, YW), R_MAIN), (rect(XS, XN, CY0, YW), R_MAIN), (rect(XN, CX0, CY0, YN), R_MAIN),
                 (rect(CX0, X1, CY1, YN), R_MAIN), (rect(CX1, X1, YE, CY1), R_EAST), (rect(XS, CX1, YS, CY0), R_SOUTH),
                 (rect(CX1, X1, YS, YE), R_SOUTH)):
        kit.cap(roof, roofc, r, Z(h), True)
        kit.cap(hit, "steel_grey", r, Z(h), True)
        kit.cap(hit, "steel_grey", r, floor_u, True)
    court = rect(CX0, CX1, CY0, CY1)
    inner_parapet(kit, roof, fp, Z(R_SOUTH), Z(TOP), BRICK)
    inner_parapet(kit, roof, court[::-1], Z(R_SOUTH), Z(TOP), BRICK)
    coping(kit, roof, fp, Z(TOP))
    coping(kit, roof, court, Z(TOP))
    for (x0, x1, y0, y1), top in PLANT:
        kit.shell(roof, None, rect(x0, x1, y0, y1), Z(R_MAIN), Z(top), "metal_ribbed_pale", roof=kit.mat(PLANT_ROOF), coping=None)
    for x0, x1, y0, y1 in DUCTS:
        kit.box(roof, duct, ((x0 + x1) / 2, (y0 + y1) / 2, Z(9.75)), (x1 - x0, y1 - y0, 1.1))
        for k in range(1, 4):                                                  # on short legs
            cx = x0 + (x1 - x0) * k / 4 if x1 - x0 > y1 - y0 else (x0 + x1) / 2
            cyy = (y0 + y1) / 2 if x1 - x0 > y1 - y0 else y0 + (y1 - y0) * k / 4
            kit.box(roof, "steel_grey", (cx, cyy, Z(R_MAIN + 0.45)), (0.2, 0.2, 0.9))
    for x, y in UNITS:
        kit.box(roof, duct, (x + 1.3, y + 1.6, Z(R_MAIN + 0.9)), (2.6, 3.2, 1.8))
    kit.node("lmk_gyte_walls", walls, "building_wall", building_id=b["id"])
    kit.node("lmk_gyte_open_floor", low, "building_wall", building_id=b["id"])
    kit.node("lmk_gyte_roof", roof, "building_roof", building_id=b["id"])
    kit.collider("lmk_gyte_collision", hit, surface="building", building_id=b["id"])

    # -- the annex ----------------------------------------------------------------------------------------------
    am, ahit = kit.mesh(), kit.mesh()
    w = Wall(kit, am, (AX1, AY0), (AX1, AY1), g, Z(A_TOP))                      # east side
    for a, c in A_GR:
        w.group(a, c, (Z(GR[0]), Z(GR[1])), n=3 if c - a > 4 else 2, pane=blockglass, rail=False)
    for a, c in A_F1:
        w.group(a, c, (Z(F1[0]), Z(F1[1])))
    w.done(ahit)
    w = Wall(kit, am, (X1, AY0), (AX1, AY0), g, Z(A_TOP))                       # south side
    w.group(*A_SOUTH, (Z(F1[0]), Z(F1[1])), n=3)
    w.group(*A_SOUTH, (Z(GR[0]), Z(GR[1])), n=3, pane=blockglass, rail=False)
    w.done(ahit)
    Wall(kit, am, (AX1, AY1), (X1, AY1), g, Z(A_TOP)).done(ahit)
    kit.facade(ahit, "steel_grey", (X1, AY1), (X1, AY0), g, Z(A_TOP))
    ar = rect(X1, AX1, AY0, AY1)
    kit.cap(am, "roof_membrane_dark", ar, Z(A_ROOF), True)
    inner_parapet(kit, am, ar, Z(A_ROOF), Z(A_TOP), BRICK)
    coping(kit, am, [ar[0], ar[1], ar[2], ar[3]], Z(A_TOP), closed=False)
    kit.cap(ahit, "steel_grey", ar, Z(A_ROOF), True)
    kit.cap(ahit, "steel_grey", ar, an["floor_u"], True)
    kit.node("lmk_gyte_annex", am, "building_wall", building_id=an["id"])
    kit.collider("lmk_gyte_annex_collision", ahit, surface="building", building_id=an["id"])

    # -- north of the outline: low block and yard wall, the link, the north-east entrance block -------------------
    ex, xhit = kit.mesh(), kit.mesh()
    for (r, h), mat in ((LOW, BRICK), (NOOK, BRICK), (NE_LOW, BRICK)):
        lo = min(kit.ground(x, y) for x, y in rect(*r)) - 0.3
        block(kit, ex, xhit, r, lo, Z(h), mat)
    r, h = LINK
    lo = min(kit.ground(x, y) for x, y in rect(*r)) - 0.3
    kit.cap(ex, "roof_membrane", rect(*r), Z(h), True)
    coping(kit, ex, rect(*r), Z(h))
    for p0, p1, spans in (((r[0], r[3]), (r[0], r[2]), LINK_W), ((r[1], r[2]), (r[1], r[3]), LINK_W), ((r[1], r[3]), (r[0], r[3]), ())):
        w = Wall(kit, ex, p0, p1, lo, Z(h), mat=LINK_BRICK)
        for a, c in spans:
            w.group(a, c, (Z(3.2), Z(5.0)), n=2)
        w.done(xhit)
    ring, h = NE
    lo = min(kit.ground(x, y) for x, y in ring) - 0.3
    kit.cap(ex, "roof_membrane", ring, Z(h), True)
    coping(kit, ex, ring[2:] + ring[:1], Z(h), closed=False)
    kit.prism(xhit, "steel_grey", ring, lo, Z(h))
    for i in range(2, len(ring)):
        p0, p1 = ring[i], ring[(i + 1) % len(ring)]
        w = Wall(kit, ex, p0, p1, lo, Z(h))
        if i == 10:                                                             # its north face: two double doors
            for a, c in NE_DOORS:
                w.door(a, c, Z(0.02), Z(2.2))
                w.glazing(a, c, Z(2.3), Z(4.2), 2)
        w.done()
    kit.node("lmk_gyte_north_parts", ex, "building_wall")
    kit.collider("lmk_gyte_north_parts_collision", xhit)

    lid, plan = "2018 lidar, heights above the ground", "floor plan, exterior only"
    sv, photos = "worlds_src/street_view/gyte.yaml (Jul 2011, in words)", "public walking-tour video of 2024, in words"
    kit.note("a single door from the west block into the court at y 101.97 to 102.87",
             "floor plan, exterior only (door swings on the outer wall)", "measured")
    kit.note("the court door is a single glazed door in a pale frame under a flat dark-edged overhang, reached along the "
             "court's west wall past its three stone-framed windows by a walk with a railing on posts on its court side",
             "Street View Jul 2011, looked at only (worlds_src/street_view/pass3_guesses.yaml sv3-19)", "seen")
    kit.note("the overhang's size (0.6 m past the door each side, 1.2 m deep, at 2.55 m), the railing 1.4 m out from 1 m north "
             "of the court's south-west corner to 0.3 m short of the door, and the walk kept at court level (it may stand higher)", "chosen", "guess")
    kit.note("outline, courtyard, open floor under the south wing (3.0 m clear), its 11 + 8 round columns and three doors: "
             "kept from the truth layer", "campus_manifest.json; worlds_src/pnw_hammond_building_details.yaml", "stated")
    kit.note("parapet 8.65 m all round; roofs 8.3 (west, north), 8.0 (east), 7.75 m (south wing); annex 5.3 m", lid, "measured")
    kit.note("where every window group, the long bands, the two entrances of the west block and the annex's glass-block row "
             "are along the outer walls (laid on the truth outline, +/- 0.5 m)", plan, "measured")
    kit.note("window rows: ground 0.25-1.15, first floor 2.1-4.2, second floor 5.0-7.3 m; north-west entrance glazed to "
             "7.45 m in a stone frame 0.7 m wide; stone frames and mullions of the threes; pale copings", photos, "seen")
    kit.note("lights per band (40), stone piers in the bands (south: over the columns; north and courtyard: eight bays), "
             "sizes of frames and mullions, the upper windows over the annex roof starting at 5.75 m", plan + "; " + sv, "guess")
    kit.note("open floor: flat white soffit 3.2 m, pale edge band, grey tiled columns, glass entrance walls at the west end, "
             "doors in pale stone panels at the east end; south wing: one band of windows over brick", sv, "seen")
    kit.note("rooftop plant on the west block: two blocks 41.2 x 9.3 m to 11.6 m and 19.7 x 11.0 m to 12.7 m, the duct loop "
             "(top about 10.3 m), four units; edges from the lidar alone (the aerial's roofs lean about 3 m south)", lid, "measured")
    kit.note("north of the outline: low block to 2.6 m, link 2.7 x 17 m to 5.9 m (it goes on to a "
             "building the truth layer does not have), north-east entrance block 5.4 m, low block 2.9 m",
             lid + "; " + plan, "measured")
    kit.note("link: lighter brick and three windows a side; entrance block: two double doors with glazing over them; what "
             "the low blocks look like (plain brick: every wall in the frames there is brick)", photos + "; " + plan, "guess")
    kit.note("Gyte Building on the glass of the north-west entrance; colours of brick, stone, roof and glass block",
             photos, "seen")
