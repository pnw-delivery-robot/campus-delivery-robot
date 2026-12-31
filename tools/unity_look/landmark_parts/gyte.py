"""Millard E. Gyte Science Building with its east annex, both whole buildings.

A two-storey red-brown brick ring round an open courtyard: the solid west block with the two-storey glazed
north-west entrance in its pale stone frame and the rooftop plant, the north wing with its two long window
bands, the brick east wing, and the south wing as one storey over the open floor on two rows of round tiled
columns (kept from the truth layer: outline, courtyard, open floor, columns, 3.0 m clear). Windows in threes in
pale stone frames. The annex: one tall storey with a row of glass-block windows at the ground. North of the
outline (its low_parts): low blocks, link, entrance block, loading dock. Heights: 2018 lidar. Where windows
and doors are along the outer wall: "floor plan, exterior only". The rest: public photos, the Street View notes
in worlds_src/street_view/gyte.yaml and the 2023 aerial, looked at, never copied. Simulation only.
"""
import math

import numpy as np

BRICK, STONE = "brick_red_brown", "stone_pale"
LINK_BRICK = "brick_buff@0.86,0.80,0.74"         # the link going north is of a lighter brick
ROOF_RGB, DUCT_RGB, PLANT_ROOF = (0.72, 0.72, 0.70), (0.74, 0.74, 0.72), (0.40, 0.41, 0.42)
TILE_RGB = (0.52, 0.53, 0.53)                    # small grey mosaic tiles on the columns
BLOCK_RGB = (0.50, 0.56, 0.54)                   # glass block
# heights above the ground at the building
TOP = 8.65                                       # parapet, all round (lidar 8.6 to 8.8)
R_MAIN, R_EAST, R_SOUTH, A_ROOF, A_TOP = 8.3, 8.0, 7.75, 5.0, 5.3
XT = -21.15                                      # the tall block's east wall, 0.85 m past the outline (lidar: the edge
                                                 # of its roof 21.0 to 21.3 m west, all the way from y 78 to 122)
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
S_BAND, N_BAND = (-81.0, -23.2), (-69.95, -26.9)  # the long window bands: south wing; north wing, both floors
C_BAND = (-75.2, -32.8)                          # courtyard, north side, both floors
C_GR = ((-68.5, -61.5), (-57.6, -50.6), (-46.6, -39.6))
C_WEST = ((91.9, 93.1), (95.3, 96.4), (98.6, 99.8))
C_WEST2 = ((91.6, 93.2), (95.3, 96.4), (98.6, 99.8))    # the same wall, upper floor
C_SOUTH = (-75.4, -35.0)                         # courtyard, south side: the south wing's upper floor, one long band
C_EAST2 = (98.6, 101.4)                          # courtyard, east side, upper floor only: a third group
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
# the parts outside the outline (`low_parts` of the truth manifest, worlds_src/pnw_hammond_building_details.yaml): their
# roofs (2018 lidar), and whose building they are
LOW, LOWER, LINK, ENTRANCE = 0, 1, 2, 3                 # the building's own list
DOCK, NORTH = 0, 1                                       # the annex's
H_LOW, H_LOWER, H_LINK, H_ENTRANCE, H_DOCK, H_NORTH = 2.6, 1.35, 5.9, 5.55, 5.6, 2.95
UP = 1.55                                                # sills at the raised first floor: 1.7 m over the car surface
LINK_E = ((125.94, 127.09), (129.38, 130.52), (131.13, 132.27), (134.55, 135.7), (136.31, 137.45))
LINK_W = ((124.24, 125.38),) + LINK_E
LINK_Z = (2.95, 4.6)                                     # clear of the low roof on its west side
LINK_SIDE = (124.42, 125.33)                             # the door at the head of the outside stair
LINK_END = (-72.41, -70.89)                              # the double door at its north end
PORCH, H_PORCH = (-70.2, -67.55, 133.35, 138.95), 2.61      # the flat roof east of the link, over the lower entrance (lidar)
LINK_STEPS = (141.9, 144.35)                             # nine risers down to the north from a landing
NE_DOORS = ((-25.09, -23.56), (-22.95, -21.43))
DOCK_DOOR, DOCK_SIDE = (-18.2, -15.86), (-20.39, -19.47)
NORTH_DOOR, NORTH_SIDE = (-10.17, -7.73), (-11.7, -10.79)
E_DOORS = ((-27.8, -25.95), (-25.9, -24.96))             # three leaves in the east wing's end wall
LOBBY_S, LOBBY_SG = ((-81.22, -79.69), (-79.6, -78.07)), ((-82.03, -81.35), (-77.95, -77.29))     # the glass lobby's
LOBBY_E, LOBBY_EG = ((84.05, 85.58),), ((83.32, 83.93), (85.71, 86.32))                         # south and east sides
ROOF_STEP = 88.5                                         # the south wing's roof meets the east wing's (lidar)


# below the ground (`sunken` of the truth manifest gives outlines and depths): retaining walls 0.2 m thick inside the outline
PIT_W, PIT_TOP = 0.2, 0.1                                # and their tops over the ground (lidar: 0.06 to 0.1 m)
CROSS = {"window well along the west block's north wall": (-110.8, -104.2),         # walls across the wells (floor plan)
         "window well along the west block's south wall": (-121.4, -113.5, -90.25)}
# the side of each window well that the building stands on: 0 west, 1 east, 2 south, 3 north
HOUSE = {"window well along the west block's north wall": 2, "window well along the west wall, north of the entrance": 1,
         "window well along the west wall, south of the entrance": 1, "window well along the west block's south wall": 3,
         "window well along the courtyard's north wall": 3, "window well along the courtyard's east wall": 1}
LOT = -0.15                                              # the car park's asphalt, a kerb below the ground beside the building
TURN = -0.71                                             # the basement ramp's turn (lidar 0.55 to 0.57 m below its head)
LINK_BASE = (136.65, 137.65)                             # the basement door in the link's east wall
YARD_DOOR = (125.25, 126.2)                              # the door in the low block's west wall, down in the yard
S_DOOR, S_LAND, S_FOOT, S_UP = (-116.3, -114.7), (-116.6, -114.4), -118.65, 1.4     # south door, its landing and steps
COURT_UP, COURT_RAMP, COURT_W = 1.0, (89.4, 101.6), 1.6     # the ramp along the courtyard's west wall: lidar 0.98 to 1.0 m
PLANTERS = (((-131.9, -130.35, 86.1, 91.3), 1.26, 1.1), ((-90.35, -84.1, 72.6, 74.25), 0.95, 0.9))   # rim and soil (lidar)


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

    def door(self, a, b, z0, z1, leaves=2, glass=True, stone=False, recess=0.14):
        s0, s1 = self.span(a, b)
        kw = dict(cols=leaves, fw=0.08, leaf=True) if glass else dict(fill="door", door="door_grey", cols=leaves, leaf=True)
        self.ops.append(dict(s0=s0, s1=s1, z0=z0, z1=z1, recess=recess, frame="frame_dark", **kw))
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
            self.kit.facade(hit, "steel_grey", self.p0, self.p1, lo, hi, [q for q in self.ops if q.get("fill") == "hole"])


def coping(kit, m, ring, z, closed=True, roof=1):
    """The stone on a parapet, from 0.18 m before the wall's face to 0.34 m behind it: over the whole parapet, 0.3 m thick (it ended
    at 0.18 m, and from above a slit 0.12 m wide ran all round the roofs, open down between the parapet's two faces).
    roof: 1 where the roof lies left of the ring, -1 right of it (round a court)."""
    pts = ring + ring[:1] if closed else ring
    for a, b in zip(pts, pts[1:]):
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        long = (0.36 if roof > 0 else 0.68) if abs(b[0] - a[0]) > abs(b[1] - a[1]) else -0.36     # east-west pieces take the corners
        n = roof * 0.08 / math.dist(a, b)
        c = ((a[0] + b[0]) / 2 - (b[1] - a[1]) * n, (a[1] + b[1]) / 2 + (b[0] - a[0]) * n)
        kit.box(m, STONE, (*c, z + 0.03), (math.dist(a, b) + long, 0.52, 0.1), yaw)


def inner_parapet(kit, m, ring, z0, z1, mat):
    """The roof side of a parapet 0.3 m thick: ring counter-clockwise for an outer edge, clockwise round a court."""
    for a, b in zip(ring, ring[1:] + ring[:1]):
        L = math.dist(a, b)
        n = (-(b[1] - a[1]) / L * 0.3, (b[0] - a[0]) / L * 0.3)
        kit.facade(m, mat, (b[0] + n[0], b[1] + n[1]), (a[0] + n[0], a[1] + n[1]), z0, z1)


def joined(p0, p1, others):
    """[(s0, s1, top)]: where the wall p0 -> p1 stands on an edge of one of the others [(ring, top)], in metres along it."""
    L = math.dist(p0, p1)
    d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
    out = []
    for ring, top in others:
        for a, b in zip(ring, ring[1:] + ring[:1]):
            (sa, oa), (sb, ob) = ((x * d[0] + y * d[1], x * d[1] - y * d[0])
                                  for x, y in ((q[0] - p0[0], q[1] - p0[1]) for q in (a, b)))
            lo, hi = max(0.0, min(sa, sb)), min(L, max(sa, sb))
            if abs(oa) < 0.02 and abs(ob) < 0.02 and hi - lo > 0.05:
                out.append((lo, hi, top))
    return out


def open_join(w, others, lo, keep=0.0):
    """Blocks joined side by side are one hollow volume: the wall w has no face where it stands against another block,
    but for its first `keep` metres (a corner that stands)."""
    for s0, s1, top in joined(w.p0, w.p1, others):
        s0 = max(s0, keep)
        w.ops.append(dict(s0=s0, s1=s1, z0=lo, z1=min(top, w.z1), fill="hole", frame=None, recess=0.0))


class Below:
    """What stands in the ground's openings: heights are above the ground g, everything goes into the looks m and the collider hit."""

    def __init__(self, kit, m, hit, g):
        self.kit, self.both, self.g = kit, (m, hit), g

    def block(self, r, z0, z1, mat="concrete_light"):
        for m in self.both:
            self.kit.prism(m, mat, rect(*r), self.g + z0, self.g + z1)

    def rail(self, *pts, z=PIT_TOP):
        for m in self.both:
            self.kit.pipe_rail(m, [(*p[:2], self.g + (p[2] if len(p) > 2 else z)) for p in pts])

    def face(self, p0, p1, z0, z1, mat="concrete_light", draw=None):
        """The building's wall going on below the ground, seen from the right of p0 -> p1."""
        w = Wall(self.kit, self.both[0], p0, p1, self.g + z0, self.g + z1, mat=mat)
        if draw:
            draw(w)
        w.done(self.both[1])


def window_well(bl, name, r, d, house, gaps=()):
    """A window well: floor, retaining walls and a rail on its three open sides. house: the side of r the building's wall is
    on, 0 west, 1 east, 2 south, 3 north. gaps: stretches along the long side where something else closes it."""
    x0, x1, y0, y1 = r
    w = PIT_W
    bl.block(r, -d - 0.1, -d)
    walls = [(x0, x0 + w, y0, y1), (x1 - w, x1, y0, y1), (x0, x1, y0, y0 + w), (x0, x1, y1 - w, y1)]
    long = (0, 1) if house < 2 else (2, 3)
    for k in range(4):
        if k == house:
            continue
        a = list(walls[k])
        if k not in long:                                # the short ends stand between the long wall and the building
            j = 0 if house < 2 else 2
            a[j], a[j + 1] = (a[j] + w, a[j + 1]) if house in (1, 3) else (a[j], a[j + 1] - w)
        bl.block(a, -d, PIT_TOP)
    for x in CROSS.get(name, ()):
        bl.block((x - w / 2, x + w / 2, y0 + (w if house == 3 else 0), y1 - (w if house == 2 else 0)), -d, 0.0)
    bl.face(*{0: ((x0, y0), (x0, y1)), 1: ((x1, y1), (x1, y0)), 2: ((x1, y0), (x0, y0)), 3: ((x0, y1), (x1, y1))}[house], -d, 0.0)
    h = w / 2
    ring = {0: ((x0, y0 + h), (x1 - h, y0 + h), (x1 - h, y1 - h), (x0, y1 - h)), 1: ((x1, y0 + h), (x0 + h, y0 + h), (x0 + h, y1 - h), (x1, y1 - h)),
            2: ((x0 + h, y0), (x0 + h, y1 - h), (x1 - h, y1 - h), (x1 - h, y0)), 3: ((x0 + h, y1), (x0 + h, y0 + h), (x1 - h, y0 + h), (x1 - h, y1))}[house]
    if gaps:
        (a, c), = gaps                                   # (the wells with a gap run along x)
        bl.rail(ring[0], ring[1], (a, ring[1][1]))
        bl.rail((c, ring[1][1]), ring[2], ring[3])
    else:
        bl.rail(*ring)


def basement_ramp(kit, bl, g, d):
    """North of the building, east of the link: a stair down from the car park and a ramp that turns once, both to the
    basement door in the link's east wall."""
    low = -d - 0.15
    bl.block((-70.2, -67.8, 136.0, 139.5), low, -d)                                  # the landing at the door
    bl.block((-70.2, -68.0, 133.0, 133.05), low, LOT)                                # the top riser, at the asphalt
    bl.block((-70.2, -68.0, 133.05, 133.85), low, -d + (d + LOT) * 7 / 8)            # a step's depth down before the flight (lidar)
    for k in range(1, 8):                                                            # eight risers up to the car park
        y1 = 136.0 - (136.0 - 133.85) * (k - 1) / 7
        bl.block((-70.2, -68.0, y1 - (136.0 - 133.85) / 7, y1), low, -d + (d + LOT) * k / 8)
    for a, c, w, za, zb in (((-66.0, 135.275), (-58.9, 135.275), 1.25, LOT, TURN), ((-58.9, 136.7), (-68.0, 136.7), 1.2, TURN, -d)):
        kit.flight(bl.both, "concrete_light", a, c, w, g + za, g + zb, g + low)
    bl.block((-67.8, -66.0, 134.4, 135.9), low, LOT)                                  # its head, level with the asphalt
    bl.block((-58.9, -57.0, 134.65, 137.3), low, TURN)
    for r in ((-66.0, -56.8, 134.4, 134.65), (-57.0, -56.8, 134.65, 137.3), (-67.8, -56.8, 137.3, 137.5), (-67.8, -58.9, 135.9, 136.1),
              (-68.0, -67.8, 133.0, 136.1), (-68.0, -67.8, 137.3, 139.3), (-70.2, -67.8, 139.3, 139.5)):
        bl.block(r, low, PIT_TOP)
    bl.rail((-66.0, 134.52), (-56.9, 134.52), (-56.9, 137.4), (-67.9, 137.4), (-67.9, 139.4), (-70.15, 139.4))
    bl.rail((-58.9, 136.0), (-67.9, 136.0), (-67.9, 133.05))
    bl.face((-70.2, 133.0), (-70.2, 139.5), -d, 0.9, LINK_BRICK,
            lambda w: w.door(*LINK_BASE, g - d + 0.01, g - d + 2.1, leaves=1, glass=False, stone=True, recess=0.04))      # its leaf before the floor slab's edge


def yard(bl, r, d):
    """The sunken yard west of the low block: a stair down along the west block's wall and a door at its foot."""
    x0, x1, y0, y1 = r
    bl.block(r, -d - 0.1, -d)
    for k in range(1, 15):                                                           # fifteen risers down to the east
        a = x0 + 0.1 + 4.0 * (k - 1) / 14
        bl.block((a, a + 4.0 / 14, y0, 126.3), -d, -d * k / 15)
    bl.block((x0, x0 + 0.1, y0, 126.3), -d, 0.0)
    bl.block((x0, -93.0, 126.3, 126.6), -d, PIT_TOP)
    bl.block((x0, x0 + 0.25, 126.6, y1), -d, PIT_TOP)
    bl.rail((-93.05, 126.45), (x0 + 0.12, 126.45), (x0 + 0.12, y1 - 0.05))
    bl.face((x1, y0), (x0, y0), -d, 0.0)
    bl.face((x0, y1), (x1, y1), -d, -0.3)
    bl.face((x1, y1), (x1, y0), -d, -0.3, draw=lambda w: w.door(*YARD_DOOR, bl.g - d + 0.01, bl.g - d + 2.1, leaves=1, glass=False))


def shaft(bl, r, d):
    """An air shaft beside the lower block: open, a grating's frame round it."""
    x0, x1, y0, y1 = r
    bl.block(r, -d - 0.1, -d)
    for q in ((x0, x0 + PIT_W, y0, y1), (x0 + PIT_W, x1, y0, y0 + PIT_W), (x0 + PIT_W, x1, y1 - PIT_W, y1)):
        bl.block(q, -d, PIT_TOP)
    bl.face((x1, y1), (x1, y0), -d, -0.3)
    bl.rail((x1, y0 + 0.1), (x0 + 0.1, y0 + 0.1), (x0 + 0.1, y1 - 0.1), (x1, y1 - 0.1))


def court_ramp(kit, bl, g, x0):
    """Along the courtyard's west wall: a ramp up to the raised door, its landing and its rails."""
    (a, c), x1 = COURT_RAMP, x0 + COURT_W
    xm = (x0 + x1) / 2
    kit.flight(bl.both, "concrete_light", (xm, c), (xm, a), COURT_W, g + COURT_UP, g, g - 0.1)
    bl.block((x0, x1, c, 104.1), -0.1, COURT_UP)
    e = x1 - 0.06
    bl.rail((e, a, 0.0), (e, c, COURT_UP), (e, 104.04, COURT_UP), (x0 + 0.05, 104.04, COURT_UP))


def south_door(bl):
    """The south door stands at the raised first floor, on a landing across the window well, with steps up from the west."""
    (a, c), z = S_LAND, S_UP
    bl.block((a, c, 73.0, 74.3), -0.2, z)
    bl.block((a, c, 74.3, 75.5), z - 0.2, z)                                         # over the well
    for k in range(1, 8):                                                            # eight risers up to the east
        u = S_FOOT + (a - S_FOOT) * (k - 1) / 7
        bl.block((u, u + (a - S_FOOT) / 7, 73.0, 74.3), -0.2, z * k / 8)
    bl.rail((S_FOOT + 0.1, 73.06, z / 8), (a, 73.06, z), (c - 0.06, 73.06, z), (c - 0.06, 75.45, z))
    bl.rail((S_FOOT + 0.1, 74.24, z / 8), (a, 74.24, z), (a + 0.02, 75.45, z))


def below_ground(kit, b, g, x_court):
    """Everything in the openings of the ground round the building, and the raised doors' ramp and steps beside them."""
    m, hit = kit.mesh(), kit.mesh()
    bl = Below(kit, m, hit, g)
    for q in b["sunken"]:
        E, N = ([p[k] for p in q["outline"]] for k in ("e", "n"))
        r, d, name = (min(E), max(E), min(N), max(N)), q["depth_m"], q["name"]
        if name.startswith("basement door"):
            basement_ramp(kit, bl, g, d)
        elif name.startswith("sunken yard"):
            yard(bl, r, d)
        elif name.startswith("shaft"):
            shaft(bl, r, d)
        else:
            window_well(bl, name, r, d, HOUSE[name], [(S_FOOT, S_LAND[1])] if "south wall" in name else ())
    court_ramp(kit, bl, g, x_court)
    south_door(bl)
    for (x0, x1, y0, y1), rim, soil in PLANTERS:
        for q in ((x0, x1, y0, y0 + 0.2), (x0, x1, y1 - 0.2, y1), (x0, x0 + 0.2, y0 + 0.2, y1 - 0.2), (x1 - 0.2, x1, y0 + 0.2, y1 - 0.2)):
            bl.block(q, -0.2, rim, BRICK)
        bl.block((x0 + 0.2, x1 - 0.2, y0 + 0.2, y1 - 0.2), -0.2, soil, "mulch")
    kit.node("lmk_gyte_below_ground", m, "building_wall", building_id=b["id"])
    kit.collider("lmk_gyte_below_ground_collision", hit, surface="building", building_id=b["id"])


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
    YE, XE, YR = og[2][1], og[3][0], og[4][1]               # the east wing's end wall on the open floor, and its step back
    # the outline above the annex and the open floor
    top_fp = [(XT if abs(x - X1) < 0.01 else x, y) for x, y in fp]
    doors = {d["name"]: d for d in b["doors"]}
    afp = [(p["e"], p["n"]) for p in an["footprint"]]
    AX1, AY0, AY1 = afp[1][0], afp[0][1], afp[2][1]
    own, his = ([[(p["e"], p["n"]) for p in q["outline"]] for q in x["low_parts"]] for x in (b, an))
    tops = [H_LOW, H_LOWER, H_LINK, H_ENTRANCE], [H_DOCK, H_NORTH]
    parts = [(rg, g + h) for rgs, hs in zip((own, his), tops) for rg, h in zip(rgs, hs)]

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
    open_join(w, parts, g)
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
    w.door(*S_DOOR, Z(S_UP + 0.01), Z(S_UP + 2.1), stone=True)
    w.done(hit)
    Wall(kit, walls, (XS, Y0), (XS, YS), g, Z(TOP)).done(hit)
    w = Wall(kit, walls, (XN, YN), (XN, YW), g, Z(TOP))
    open_join(w, parts, g, 0.15)
    w.done(hit)

    # -- north wing, east wing, the courtyard's walls ----------------------------------------------------------
    w = Wall(kit, walls, (X1, YN), (XN, YN), g, Z(TOP))
    piers = [N_BAND[0] + (N_BAND[1] - N_BAND[0]) * k / 8 for k in range(1, 8)]
    for z in (F1, F2):
        w.band(*N_BAND, (Z(z[0]), Z(z[1])), 40, piers)
    w.group(-41.3, -34.0, (Z(GR[0]), Z(GR[1])), n=4)
    open_join(w, parts, g)
    w.done(hit)
    Wall(kit, walls, (XT, YN), (X1, YN), Z(A_ROOF), Z(TOP)).done(hit)           # its corner over the annex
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
    for a, c in C_WEST2:
        w.group(a, c, (Z(F2[0]), Z(F2[1])), n=1)
    w.door(*C_DOOR, Z(COURT_UP + 0.01), Z(COURT_UP + 2.1), leaves=1)           # into the court, at the head of its ramp
    c0, c1 = w.span(*C_DOOR)                     # Street View: a flat dark-edged overhang over it (its top: lidar)
    w.box("concrete_light", c0 - 0.6, c1 + 0.6, Z(3.3), Z(3.5), 0.0, 1.2, faces="all")
    w.box("steel_dark", c0 - 0.6, c1 + 0.6, Z(3.3), Z(3.55), 1.2, 1.26, faces="all")
    w.done(hit)
    w = Wall(kit, walls, (CX1, CY1), (CX1, CY0), g, Z(TOP))                     # courtyard, east side
    for z in (F1, F2):
        w.group(*C_EAST[0], (Z(z[0]), Z(z[1])), n=1)
        w.group(*C_EAST[1], (Z(z[0]), Z(z[1])), n=3)
    w.group(*C_EAST2, (Z(F2[0]), Z(F2[1])), n=2)
    w.done(hit)
    w = Wall(kit, walls, (XT, AY0), (XT, YN), Z(A_ROOF), Z(TOP))                # east wall, over the annex roof
    for a, c in E_F2:
        w.group(a, c, (Z(5.75), Z(F2[1])), n=2 if c - a > 2 else 1)
    w.done(hit)
    # (no wall on the plane between the two solids: the building runs on into its annex, as the floors behind the glass do)
    kit.cap(hit, "steel_grey", rect(X1, XT, AY0, YN), Z(A_ROOF), False)

    # -- south wing: one storey over the open floor -------------------------------------------------------------
    edge = [(Z(CLEAR), Z(3.75), "concrete_light")]
    w = Wall(kit, walls, (XS, YS), (XT, YS), Z(CLEAR), Z(TOP), zones=edge)
    w.band(*S_BAND, (Z(F2[0]), Z(7.0)), 40, [x for x, _ in cols_of(COLS_S)])
    w.done(hit)
    Wall(kit, walls, (XT, YS), (XT, AY0), Z(CLEAR), Z(TOP), zones=edge).done(hit)
    w = Wall(kit, walls, (CX1, CY0), (CX0, CY0), Z(CLEAR), Z(TOP), zones=edge)     # over the courtyard: as the south side
    w.band(*C_SOUTH, (Z(F2[0]), Z(7.0)), 28, [x for x, _ in cols_of(COLS_N)])
    w.done(hit)
    openf = og
    kit.cap(low, white, openf, Z(CEIL), False)
    kit.cap(low, white, rect(X1, XT, YS, AY0), Z(CEIL), False)
    kit.cap(hit, "steel_grey", rect(X1, XT, YS, AY0), Z(CLEAR), False)
    kit.cap(low, "paving", openf, floor_u + kit.PAVE_UP, True)
    kit.cap(hit, "steel_grey", openf, Z(CLEAR), False)
    for x, y in cols_of(COLS_S) + cols_of(COLS_N):
        kit.cyl(low, tile, (x, y, g), 0.3, CEIL, 16)
        kit.cyl(hit, "steel_grey", (x, y, g), 0.3, CLEAR, 8)
    (XL, _), (_, YL) = og[8], og[9]                                             # the glass lobby, door G-3
    Wall(kit, low, (XS, YS), (XS, YL), g, Z(CEIL), mat=STONE).done(hit)
    for p0, p1, leaves, panes in (((XS, YL), (XL, YL), LOBBY_S, LOBBY_SG), ((XL, YL), (XL, CY0), LOBBY_E, LOBBY_EG)):
        w = Wall(kit, low, p0, p1, g, Z(CEIL), mat=STONE)
        for a, c in leaves:
            w.door(a, c, Z(0.02), Z(2.2))
            w.glazing(a, c, Z(2.26), Z(2.9), 2)
        for a, c in panes:
            w.glazing(a, c, Z(0.1), Z(2.9), 1)
        w.done(hit)
    Wall(kit, low, (XL, CY0), (CX0, CY0), g, Z(CEIL), mat=STONE).done(hit)
    w = Wall(kit, low, (XE, YE), (X1, YE), g, Z(CEIL), mat=STONE)               # the east wing's end: doors in stone panels
    for (a, c), k in zip(E_DOORS, (2, 1)):
        w.door(a, c, Z(0.02), Z(2.2), leaves=k)
        w.glazing(a, c, Z(2.26), Z(2.9), k)
    w.done(hit)
    for p0, p1 in (((CX1, CY0), (CX1, YR)), ((CX1, YR), (XE, YR)), ((XE, YR), (XE, YE))):       # it steps back to the west
        Wall(kit, low, p0, p1, g, Z(CEIL), mat=STONE).done(hit)
    Wall(kit, low, (X1, YE), (X1, AY0), g, Z(CEIL)).done(hit)                    # the annex's wall in the east mouth

    # -- roofs and the plant on the west block ------------------------------------------------------------------
    for r, h in ((rect(X0, XS, Y0, YW), R_MAIN), (rect(XS, XN, CY0, YW), R_MAIN), (rect(XN, CX0, CY0, YN), R_MAIN),
                 (rect(CX0, XT, CY1, YN), R_MAIN), (rect(CX1, XT, ROOF_STEP, CY1), R_EAST),
                 (rect(XS, CX1, YS, CY0), R_SOUTH),
                 (rect(CX1, XT, YS, ROOF_STEP), R_SOUTH)):
        kit.cap(roof, roofc, r, Z(h), True)
        kit.cap(hit, "steel_grey", r, Z(h), True)
        r = [(min(x, X1), y) for x, y in r]                                     # its floor: the outline
        kit.cap(hit, "steel_grey", r, floor_u, True)
        kit.cap(hit, "steel_grey", r, floor_u - 0.02, False)                    # (a plate: it closes no solid)
    for r in (rect(CX0, X1, CY1, YN), rect(CX1, X1, AY0, CY1)):                 # beside the annex: closed below, one solid
        kit.cap(hit, "steel_grey", r, g - 0.05, False)                          # with it across the open plane between them
    for p0, p1, lo, hi in (((XS, YS), (XS, CY0), R_SOUTH, R_MAIN), ((XS, CY0), (CX0, CY0), R_SOUTH, R_MAIN),
                           ((CX1, CY0), (CX1, ROOF_STEP), R_SOUTH, R_EAST),            # (open until 25 Dec 2026, beside the court)
                           ((CX1, ROOF_STEP), (XT, ROOF_STEP), R_SOUTH, R_EAST),
                           ((CX1, CY1), (XT, CY1), R_EAST, R_MAIN)):                 # the steps between two roofs' levels
        kit.facade(roof, BRICK, p0, p1, Z(lo), Z(hi))
    court = rect(CX0, CX1, CY0, CY1)
    east = [(XT, YS), (XT, ROOF_STEP), (XT, CY1), (XT, YN)]                     # its east side, from each roof's own level
    k = next(i for i, p in enumerate(top_fp) if p[0] == XT and top_fp[(i + 1) % len(top_fp)][0] == XT)
    ring = top_fp[k + 1:] + top_fp[:k + 1]                                      # the rest, from its end round to its start
    for a, c in zip(ring, ring[1:]):
        L = math.dist(a, c)
        n = np.array((-(c[1] - a[1]), c[0] - a[0])) / L * 0.3
        kit.facade(roof, BRICK, tuple(c + n), tuple(a + n), Z(R_SOUTH), Z(TOP))
    for a, c, h in zip(east, east[1:], (R_SOUTH, R_EAST, R_MAIN)):
        kit.facade(roof, BRICK, (c[0] - 0.3, c[1]), (a[0] - 0.3, a[1]), Z(h), Z(TOP))
    inner_parapet(kit, roof, court[::-1], Z(R_SOUTH), Z(TOP), BRICK)
    coping(kit, roof, top_fp, Z(TOP))
    coping(kit, roof, court, Z(TOP), roof=-1)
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
    w = Wall(kit, am, (AX1, AY1), (X1, AY1), g, Z(A_TOP))
    open_join(w, parts, g)
    w.done(ahit)
    w = Wall(kit, kit.mesh(), (X1, AY1), (X1, YN), g, Z(A_TOP))        # north of the tall block only
    open_join(w, parts, g)
    w.done(ahit)
    ar = rect(X1, AX1, AY0, AY1)
    seen_ = rect(XT, AX1, AY0, AY1)                     # its roof, up to the tall block's wall
    for q in (rect(XT, AX1, AY0, YN), rect(X1, AX1, YN, AY1)):
        kit.cap(am, "roof_membrane_dark", q, Z(A_ROOF), True)
    for a, c in ((seen_[0], seen_[1]), (seen_[1], seen_[2]), (seen_[2], (X1, AY1)), ((X1, AY1), (X1, YN))):
        d_ = (np.array(c) - a) / math.dist(a, c)        # the roof side of its parapet
        n_ = np.array((-d_[1], d_[0])) * 0.3
        kit.facade(am, BRICK, tuple(c + n_), tuple(a + n_), Z(A_ROOF), Z(A_TOP))
    coping(kit, am, [ar[0], ar[1], ar[2], ar[3], (X1, YN)], Z(A_TOP), closed=False)
    kit.cap(ahit, "steel_grey", ar, Z(A_ROOF), True)
    kit.cap(ahit, "steel_grey", ar, an["floor_u"], True)
    for z in (an["floor_u"] - 0.02, g - 0.05):          # the floor a plate, the block closed below it: a solid others join
        kit.cap(ahit, "steel_grey", ar, z, False)
    kit.node("lmk_gyte_annex", am, "building_wall", building_id=an["id"])
    kit.collider("lmk_gyte_annex_collision", ahit, surface="building", building_id=an["id"])

    # -- the parts outside the outline: low blocks, link, entrance; loading dock, low block -----------------
    main = [(fp, Z(TOP)), (afp, Z(A_TOP))]

    def lower(m, solid, ring, h, mat, openings=(), roof_h=None):
        """One part: its walls (none where it stands against a taller block), roof, coping and collision solid.
        openings: (edge index of the ring, what to draw on that wall)."""
        lo = min(kit.ground(x, y) for x, y in ring) - 0.3
        near = main + [q for q in parts if q[0] is not ring]
        kit.cap(m, "roof_membrane", ring, Z(roof_h or h), True)
        kit.cap(solid, "steel_grey", ring, Z(h), True)
        kit.cap(solid, "steel_grey", ring, lo, False)
        if roof_h:
            inner_parapet(kit, m, ring, Z(roof_h), Z(h), mat)
        for k, (p0, p1) in enumerate(zip(ring, ring[1:] + ring[:1])):
            w = Wall(kit, m, p0, p1, lo, Z(h), mat=mat)
            for e, draw in openings:
                if e == k:
                    draw(w)
            open_join(w, near, lo)
            w.done(solid)
            s_ = 0.0                                     # the coping, where no taller block stands against the wall
            for a, c in sorted(q[:2] for q in joined(p0, p1, near) if q[2] > Z(h) - 0.01) + [(w.L, w.L)]:
                if a - s_ > 0.05:
                    coping(kit, m, [(p0[0] + u * w.d[0], p0[1] + u * w.d[1]) for u in (s_, a)], Z(h), closed=False)
                s_ = max(s_, c)

    def windows(spans):
        return lambda w: [w.group(a, c, (Z(LINK_Z[0]), Z(LINK_Z[1])), n=1) for a, c in spans]

    def link_east(w):
        windows(LINK_E)(w)
        w.door(*LINK_SIDE, Z(UP), Z(UP + 2.1), leaves=1, glass=False, stone=True)
        s0, s1 = w.span(133.0, 139.5)                   # below, the wall down to the basement door (basement_ramp)
        w.ops.append(dict(s0=s0, s1=s1, z0=w.z0, z1=Z(0.9), fill="hole", frame=None, recess=0.0))

    def entrance(w):
        for a, c in NE_DOORS:
            w.door(a, c, Z(0.02), Z(2.2))
            w.glazing(a, c, Z(2.3), Z(4.2), 2)

    def shutter(w, span, z0, z1):
        s0, s1 = w.span(*span)
        w.ops.append(dict(s0=s0, s1=s1, z0=z0, z1=z1, fill="door", door="door_overhead", recess=0.15, frame="frame_dark",
                          rows=4, leaf=True, swing="up"))

    def north_end(w):
        shutter(w, NORTH_DOOR, Z(0.02), Z(2.3))
        w.door(*NORTH_SIDE, Z(0.02), Z(2.12), leaves=1, glass=False)

    ex, xhit, ax, axhit = kit.mesh(), kit.mesh(), kit.mesh(), kit.mesh()
    lower(ex, xhit, own[LOW], H_LOW, BRICK)
    lower(ex, xhit, own[LOWER], H_LOWER, BRICK)
    lower(ex, xhit, own[LINK], H_LINK, LINK_BRICK, ((1, link_east), (3, windows(LINK_W)),
                                                    (2, lambda w: w.door(*LINK_END, Z(UP), Z(UP + 2.1)))))
    lower(ex, xhit, own[ENTRANCE], H_ENTRANCE, BRICK, ((4, entrance),), roof_h=5.1)
    dk = UP - 0.15                                       # the dock's sills, at a truck's height
    lower(ax, axhit, his[DOCK], H_DOCK, BRICK,
          ((4, lambda w: shutter(w, DOCK_DOOR, Z(dk), Z(dk + 2.6))),
           (6, lambda w: w.door(*DOCK_SIDE, Z(dk), Z(dk + 2.1), leaves=1, glass=False))))
    lower(ax, axhit, his[NORTH], H_NORTH, BRICK, ((2, north_end),))
    # steps: down north from the link's end door under a flat roof on posts; down from the dock's side door
    (lx0, ly), (lx1, _) = own[LINK][3], own[LINK][2]
    y0, y1 = LINK_STEPS
    n = 9
    for m in (ex, xhit):
        kit.prism(m, "concrete_light", rect(lx0 + 0.1, lx1 - 0.1, ly, y0), g - 0.2, Z(UP))
        for k in range(1, n):
            a = y0 + (y1 - y0) * (k - 1) / (n - 1)
            c = y0 + (y1 - y0) * k / (n - 1)
            kit.prism(m, "concrete_light", rect(lx0 + 0.1, lx1 - 0.1, a, c), g - 0.2, Z(UP * (1 - k / n)))
        kit.prism(m, "roof_membrane", rect(lx0, lx1, ly, y1 + 0.1), Z(H_LINK - 0.3), Z(H_LINK - 0.05))
        for x in (lx0 + 0.15, lx1 - 0.15):
            kit.prism(m, "steel_dark", rect(x - 0.07, x + 0.07, y1 - 0.06, y1 + 0.08), g - 0.2, Z(H_LINK - 0.3))
    for x in (lx0 + 0.15, lx1 - 0.15):
        for h in (0.5, 1.0):
            kit.beam(ex, "steel_dark", (x, ly, Z(UP + h)), (x, y0, Z(UP + h)), 0.045, 0.045)
            kit.beam(ex, "steel_dark", (x, y0, Z(UP + h)), (x, y1, Z(h)), 0.045, 0.045)
    _, px1, py0, py1 = PORCH                           # east of the link: a flat roof against its wall, on two posts
    for m in (ex, xhit):
        kit.prism(m, "roof_membrane", rect(*PORCH), Z(H_PORCH - 0.2), Z(H_PORCH))
        for y in (py0 + 0.1, py1 - 0.1):
            kit.prism(m, "steel_dark", rect(px1 - 0.16, px1 - 0.04, y - 0.06, y + 0.06), g - 0.2, Z(H_PORCH - 0.2))
    kit.open_air(rect(*PORCH))
    (dx0, dy), (dx1, _) = his[DOCK][7], his[DOCK][6]
    for m in (ax, axhit):
        for k in range(7):                               # eight risers; the top tread is the landing at the door
            a, c = dy + (0.3 + 0.27 * k if k else 0.0), dy + 0.3 + 0.27 * (k + 1)
            kit.prism(m, "concrete_light", rect(dx0 + 0.1, dx1 - 0.05, a, c), g - 0.35, Z(dk * (1 - k / 8)))
    kit.node("lmk_gyte_north_parts", ex, "building_wall", building_id=b["id"])
    kit.collider("lmk_gyte_north_parts_collision", xhit, surface="building", building_id=b["id"])
    kit.node("lmk_gyte_annex_north_parts", ax, "building_wall", building_id=an["id"])
    kit.collider("lmk_gyte_annex_north_parts_collision", axhit, surface="building", building_id=an["id"])

    below_ground(kit, b, g, CX0)

    lid, plan = "2018 lidar, heights above the ground", "floor plan, exterior only"
    sv, photos = "worlds_src/street_view/gyte.yaml (Jul 2011, in words)", "public walking-tour video of 2024, in words"
    kit.note("upper floor round the court: the long band on the south wing's north wall (x -75.4 to -35.0), a third group on "
             "the east wall (y 98.6 to 101.4), the west wall's own three places", "floor plan, exterior only", "measured")
    kit.note("the south wing's court band has 28 lights with piers over the columns, as its south side", "chosen", "guess")
    kit.note("a single door from the west block into the court at y 101.97 to 102.87",
             "floor plan, exterior only (door swings on the outer wall)", "measured")
    kit.note("the court door is a single glazed door in a pale frame under a flat dark-edged overhang, reached along the "
             "court's west wall past its three stone-framed windows by a walk with a railing on posts on its court side",
             "Street View Jul 2011, looked at only (worlds_src/street_view/pass3_guesses.yaml sv3-19)", "seen")
    kit.note("outline, courtyard, open floor under the south wing (3.0 m clear), its 11 + 8 round columns and three doors: "
             "kept from the truth layer", "campus_manifest.json; worlds_src/pnw_hammond_building_details.yaml", "stated")
    kit.note("the tall block's east wall at x -21.15, 0.85 m past the truth outline, over the annex roof and the open "
             "floor's "
             "east mouth; the annex roof meets it there",
             "2018 lidar (USGS 3DEP): the last returns at the roof's height lie at x -21.4 to -21.0 (y 78 to 108) and "
             "-20.8 "
             "(y 108 to 122); floor plan, exterior only, has the wall at -21.2", "measured")
    kit.note("parapet 8.65 m all round; roofs 8.3 (west, north), 8.0 (east), 7.75 m (south wing); annex 5.3 m", lid, "measured")
    kit.note("where every window group, the long bands, the two entrances of the west block and the annex's glass-block row "
             "are along the outer walls (laid on the truth outline, +/- 0.5 m)", plan, "measured")
    kit.note("window rows: ground 0.25-1.15, first floor 2.1-4.2, second floor 5.0-7.3 m; north-west entrance glazed to "
             "7.45 m in a stone frame 0.7 m wide; stone frames and mullions of the threes; pale copings", photos, "seen")
    kit.note("lights per band (40), stone piers in the bands (south: over the columns; north and courtyard: eight bays), "
             "sizes of frames and mullions, the upper windows over the annex roof starting at 5.75 m", plan + "; " + sv, "guess")
    kit.note("open floor: flat white soffit 3.2 m, pale edge band, grey tiled columns, glass entrance walls at the west end, "
             "doors in pale stone panels at the east end; south wing: one band of windows over brick", sv, "seen")
    kit.note("the glass lobby at the open floor's west end (door G-3): its south and east walls, their doors and panes", plan,
             "measured")
    kit.note("rooftop plant on the west block: two blocks 41.2 x 9.3 m to 11.6 m and 19.7 x 11.0 m to 12.7 m, the duct loop "
             "(top about 10.3 m), four units; edges from the lidar alone (the aerial's roofs lean about 3 m south)", lid, "measured")
    kit.note("outside the outline: low block 2.6 m, lower block west of it 1.35 m, link 5.9 m, north-east entrance "
             "block 5.1 m with its parapet to 5.55 m, loading dock block 5.6 m, low block 2.95 m; all still on the 2023 "
             "15 cm aerial; the building the link once went on to is gone there",
             lid + "; 2023 aerial", "measured")
    kit.note("their wall lines, the link's windows, the link's side door at the head of the outside stair and its double "
             "door at the north end with nine risers down to the north, the entrance block's two double doors, the dock's "
             "overhead door, its side door with steps, the low block's overhead door and single door, the three leaves in "
             "the east wing's end wall and that wall's line", plan, "measured")
    kit.note("a flat roof over the link's north steps: a strip 2.8 m wide on the 2023 aerial from the link's end to "
             "y 144.5; at the link's own height, as the 2018 lidar has a roof there", "2023 aerial; " + lid, "seen")
    kit.note("the link: lighter brick, window heights 2.95 to 4.6 m; the roof's two posts and the rails; sills of the "
             "raised doors 1.55 m (dock 1.4 m), door heights; kinds of the doors; plain brick on the low blocks",
             photos + "; chosen", "guess")
    kit.note("the flat roof east of the link (x -70.2 to -67.55, y 133.35 to 138.95, top 2.61 m)", lid + " (33 returns, 2.59 to "
             "2.65 m); 2023 aerial", "measured")
    kit.note("that roof is 0.2 m thick, on two posts at its outer corners", "chosen", "guess")
    kit.note("under it the basement door in the link's east wall, a stair of eight risers down to it from the car park and a ramp that "
             "comes down from x -66, turns at x -58 and runs back under the roof: outline", plan, "measured")
    kit.note("their heights: the ramp level with the asphalt at x -66, 0.57 to 0.59 m down at its turn, 1.28 m down at x -67.5; the "
             "landing 1.26 m down", lid, "measured")
    kit.note("the sunken yard's floor 2.7 m down with its stair; window wells 1.75 to 2.05 m down along the west block, 1.4 m along "
             "the courtyard; the shaft 2.55 m down; the planters' rims", lid, "measured")
    kit.note("their outlines and cross walls, the doors down there, the south door with its landing and steps, the courtyard ramp", plan, "measured")
    kit.note("the courtyard ramp's rise of 1.0 m to its landing and the south landing 1.4 m up; both start from the model's one ground "
             "level, though the real courtyard lies 0.6 m higher than the north side", lid, "measured")
    kit.note("numbers of risers and heights of the doors below ground, a pipe rail on every open edge (one was seen on the "
             "west side), walls 0.2 m thick, the wells' walls plain concrete, the overhang 1.2 m deep", "chosen", "guess")
    kit.note("Gyte Building on the glass of the north-west entrance; colours of brick, stone, roof and glass block",
             photos, "seen")
