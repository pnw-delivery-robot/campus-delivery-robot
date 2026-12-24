"""Calumet Hall (opened Aug 2026): three brick storeys in a U that opens north, the glazed entrance
tower in a silver frame at the north end of the east wing, silver corner bays, the plaza's hoops and shades.

Where things are: the slab on the public-domain NAIP 2025 photo (+0.2 E, +0.28 N), which is the truth outline.
Windows and doors on the outer walls: floor plan, exterior only (D-026). Heights and the tower: one public photo of
the opening day, looked at and measured through a camera fitted to 15 plan corners (rms 5 px) with the brick
courses as the scale; docs/reports/2026-12-16-campus-one-to-one/. No picture was copied. Simulation only.
"""
import math

# the truth outline, counter-clockwise from the north-west bay's south-west corner (NAIP 2025 slab, +/- 0.5 m)
RING = [(-126.0, -299.7), (-126.8, -299.7), (-126.8, -313.4), (-127.8, -313.4), (-127.8, -323.7), (-115.2, -323.7),
        (-115.2, -324.3), (-86.5, -324.3), (-86.5, -323.6), (-73.8, -323.6), (-73.8, -312.9), (-74.6, -312.9),
        (-74.6, -291.4), (-85.2, -291.4), (-85.2, -304.7), (-115.6, -304.7), (-115.6, -295.1), (-120.7, -295.1),
        (-120.7, -294.6), (-126.0, -294.6)]
H = 11.65                                # coping top of the wings above the ground, +/- 0.3 m
PARAPET = 0.6
F1, F2, F3 = (0.95, 2.65), (4.60, 6.50), (8.00, 10.05)      # sill and head of each storey's windows
LINE = 7.25                              # the one pale line, between storeys 2 and 3
WIN = 1.22
BAY_TOP, BLOCK_TOP, FRAME_TOP = 12.5, 12.05, 12.9           # silver corner bays, the brick block, the tower's frame
CANOPY, SOFFIT = (3.29, 4.24), 10.24                        # the canopy band; underside of the frame's top
FRAME = (-80.33, -73.0, -296.5, -289.76)                    # west, east, south, north edge of the frame and canopy
GLASS_W, GLASS_S = -79.5, -295.7                            # where the tower's glass ends on the north and east faces
BAND = (6.92, 7.61)                                         # the dark band across the tower's glass at the third floor
DOOR = (-77.14, -75.34)                                     # the sliding door pair in the north face (+/- 0.4 m)
BRICK = "brick_red_brown@1.5,1.5,1.45"         # lighter and more orange than the campus brick
ROOM_GLASS = "glass_dark"                                   # see-through: a solid grey made the hall an empty shell
PALE = (0.74, 0.66, 0.58)
PANEL_BRICK = "brick_red_brown@1.32,1.3,1.26"            # the recessed panels between windows read a shade darker
NOOK = 1.32                                                 # depth of the door nooks at the court's inner corners
NW_PROUD, NW_BOX = 0.4, 2.9                                 # the north-west bay's silver box: metres proud, its underside
WHITE = (0.80, 0.81, 0.82)
SRC_PLAN = "floor plan, exterior only"
FRONT = ((0, -1, 0),)                                       # a box's face toward the outside of its wall
SRC_PHOTO = "opening-day photo (4 Aug 2026), looked at; camera fitted to plan corners, brick courses as the scale"


def inset(ring, d):
    """The counter-clockwise ring moved d metres inward, corners kept square."""
    out, n = [], len(ring)
    for i in range(n):
        a, b, c = ring[i - 1], ring[i], ring[(i + 1) % n]
        u, v = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        lu, lv = math.hypot(*u), math.hypot(*v)
        n1, n2 = (-u[1] / lu, u[0] / lu), (-v[1] / lv, v[0] / lv)
        k = d / (1 + n1[0] * n2[0] + n1[1] * n2[1])
        out.append((b[0] + k * (n1[0] + n2[0]), b[1] + k * (n1[1] + n2[1])))
    return out


class Wall:
    """One straight piece of the outline: openings by a coordinate along it, extra mullions, and the wall itself."""

    def __init__(self, kit, m, a, b, g):
        self.kit, self.m, self.a, self.b, self.g = kit, m, a, b, g
        self.L = math.dist(a, b)
        self.d = ((b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L)
        self.n = (self.d[1], -self.d[0])
        self.ops, self.bars = [], []

    def s(self, v):
        """Metres along the wall of the east (or north) coordinate v."""
        return abs(v - (self.a[0] if abs(self.d[0]) > 0.5 else self.a[1]))

    def P(self, s, z, depth=0.0):
        return (self.a[0] + s * self.d[0] - depth * self.n[0], self.a[1] + s * self.d[1] - depth * self.n[1], self.g + z)

    def glass(self, s0, s1, z0, z1, cols=1, rows=1, recess=0.15, frame="frame_black", split=None, fw=0.05, pane="glass_dark",
              door=None):
        """door: a glazed door with leaves that open ('out' or 'in'): the kit draws its frame and leaves."""
        s0, s1 = min(s0, s1), max(s0, s1)
        q = dict(s0=s0, s1=s1, z0=self.g + z0, z1=self.g + z1, cols=cols, rows=rows, recess=recess, frame=None, fw=fw,
                 glass=pane, bars=frame)
        if door:
            q.update(frame=frame, bars=None, leaf=True, swing=door)
        self.ops.append(q)
        if split:                                           # one upright off the middle: a wide and a narrow light
            self.bars.append((s0 + split * (s1 - s0), z0, z1, recess, frame))

    def blank(self, s0, s1, z0, z1, recess=0.05, fill="blank", mat=None):
        q = dict(s0=min(s0, s1), s1=max(s0, s1), z0=self.g + z0, z1=self.g + z1, fill=fill, recess=recess, frame=None)
        if mat:
            q.update(door=mat, blank=mat, frame="frame_black" if fill == "door" else None)
        self.ops.append(q)

    def column(self, v, floors=(1, 2, 3), w=WIN):
        """A window above a window at coordinate v, the upper two joined by recessed brick panels."""
        s0, s1 = self.s(v) - w / 2, self.s(v) + w / 2
        if 1 in floors:
            self.glass(s0, s1, *F1, split=0.62, pane=ROOM_GLASS)
        if 2 in floors:
            self.blank(s0, s1, F2[0] - 0.6, F2[0], mat=PANEL_BRICK)
            self.glass(s0, s1, *F2, split=0.62, pane=ROOM_GLASS)
            self.blank(s0, s1, F2[1], F3[0], mat=PANEL_BRICK)
            self.glass(s0, s1, *F3, split=0.62, pane=ROOM_GLASS)

    def door(self, v0, v1, top=2.2, mat="door_dark"):
        self.blank(self.s(v0), self.s(v1), 0.02, top, recess=0.1, fill="door", mat=mat)

    def build(self, mat, top=H, zones=(), line=True):
        k, g = self.kit, self.g
        k.facade(self.m, mat, self.a, self.b, g, g + top, self.ops, zones=[(g + z0, g + z1, mm) for z0, z1, mm in zones])
        yaw = math.degrees(math.atan2(self.d[1], self.d[0]))
        self.frames()
        if line:                                            # the pale line runs on, 2 cm proud of the brick
            k.box(self.m, PALE, self.P(self.L / 2, LINE, -0.005), (self.L + 0.02, 0.03, 0.055), yaw)

    def frames(self):
        k, yaw = self.kit, math.degrees(math.atan2(self.d[1], self.d[0]))
        for s, z0, z1, r, fr in self.bars:
            k.box(self.m, fr, self.P(s, (z0 + z1) / 2, r - 0.03), (0.05, 0.06, z1 - z0), yaw, faces=FRONT)
        for q in self.ops:                                  # frames and mullions: their front faces only (the kit's are
            if not q.get("bars"):                           # whole boxes, six times the triangles for the same look)
                continue
            fw, fd, a, b = q["fw"], min(0.06, q["recess"]), q["z0"] - self.g, q["z1"] - self.g
            for i in range(q["cols"] + 1):
                sm = q["s0"] + fw / 2 + (q["s1"] - q["s0"] - fw) * i / q["cols"]
                k.box(self.m, q["bars"], self.P(sm, (a + b) / 2, q["recess"] - fd / 2), (fw, fd, b - a), yaw, faces=FRONT)
            for j in range(q["rows"] + 1):
                zm = a + fw / 2 + (b - a - fw) * j / q["rows"]
                k.box(self.m, q["bars"], self.P((q["s0"] + q["s1"]) / 2, zm, q["recess"] - fd / 2), (q["s1"] - q["s0"], fd, fw), yaw,
                      faces=FRONT)


def build(kit):
    b = kit.building("Calumet")
    kit.replaces_building(b)
    g = float(b.get("ground_u", 0.15))
    true = [(p["e"], p["n"]) for p in b["footprint"]]
    ring = [min(true, key=lambda t: math.dist(t, p)) if min(math.dist(t, p) for t in true) < 0.6 else p for p in RING]
    m, tower, roof, hit = kit.mesh(), kit.mesh(), kit.mesh(), kit.mesh()
    silver = "calumet_panel"
    kit.mats.defs[silver] = dict(tex=kit.mats.tex["metal_panel_silver"], rgba=[1.08, 1.08, 1.08, 1.0], metal=1.0, rough=1.0,
                                 tile=(1.15, 2.7), size="one tile = one upright panel, 1.15 x 2.7 m",
                                 source="procedural, tools/unity_look/building_textures.py: aluminium composite panel")
    upper = [(CANOPY[0], 20.0, silver)]                     # brick ground storey, silver above

    def wall(i, a=None, c=None):
        """Edge i of the outline, or the part of it between two coordinates."""
        p, q = ring[i], ring[(i + 1) % len(ring)]
        if a is not None:
            ax = 0 if abs(q[0] - p[0]) > abs(q[1] - p[1]) else 1
            p, q = tuple(a if j == ax else p[j] for j in (0, 1)), tuple(c if j == ax else p[j] for j in (0, 1))
        return Wall(kit, m, p, q, g)

    def tower_glass(w, s0, s1, cols):
        """The tower's curtain wall above the canopy: a low and a tall row of lights each storey, a dark band between."""
        for z0, z1 in ((CANOPY[1], 4.95), (4.95, BAND[0]), (BAND[1], 8.3), (8.3, SOFFIT - 0.03)):
            w.glass(s0, s1, z0, z1, cols=cols, recess=0.08)
        w.blank(s0, s1, *BAND, recess=0.06, mat=(0.035, 0.035, 0.04))

    # -- west side: the north-west bay's step, the west wall, the south-west bay (not seen finished: as the east side)
    wall(0).build(silver, zones=[(0, CANOPY[0], BRICK)], line=False)
    w = wall(1)
    for y in (-300.86, -303.75, -306.6, -309.44):
        w.column(y, (2, 3))
    w.column(-312.29)
    w.door(-304.26, -303.19)
    w.door(-310.0, -308.93)
    w.build(BRICK)
    wall(2).build(silver, line=False)
    w = wall(3)
    w.glass(w.s(-316.39), w.s(-315.17), F1[0], F3[1], rows=5)
    w.glass(w.s(-323.58), w.s(-320.66), 0.3, 10.3, cols=3, rows=6, recess=0.06)
    w.build(silver, line=False)
    w = wall(4, ring[4][0], -123.3)
    w.glass(0.12, w.L, 0.3, 10.3, cols=4, rows=6, recess=0.06)
    w.build(silver, line=False)
    w = wall(4, -123.3, ring[5][0])
    for x in (-119.02, -116.38):
        w.glass(w.s(x) - WIN / 2, w.s(x) + WIN / 2, F1[0], F3[1], rows=5)
    w.build(BRICK)
    wall(5).build(BRICK)
    # -- south wall, eight columns; the south-east bay with two slots and the glazed corner
    w = wall(6)
    for x in (-113.09, -109.43, -105.98, -102.52, -99.07, -95.61, -92.16, -88.5):
        w.column(x)
    w.build(BRICK)
    wall(7).build(BRICK)
    w = wall(8, ring[8][0], -78.3)
    for x in (-85.01, -82.37):
        w.glass(w.s(x) - WIN / 2, w.s(x) + WIN / 2, F1[0], F3[1], rows=5)
    w.build(BRICK)
    w = wall(8, -78.3, ring[9][0])
    w.glass(0.0, w.L - 0.12, 0.3, 10.3, cols=4, rows=6, recess=0.06)
    w.build(silver, line=False)
    w = wall(9)
    w.glass(0.12, w.s(-320.6), 0.3, 10.3, cols=3, rows=6, recess=0.06)
    w.door(-319.91, -319.0)
    w.glass(w.s(-316.1), w.s(-314.88), F1[0], F3[1], rows=5)
    w.build(silver, line=False)
    wall(10).build(silver, line=False)
    # -- east wall: six columns, then the tower's fin and glass
    w = wall(11, ring[11][1], FRAME[2])
    for y in (-312.2, -309.36, -306.51, -303.57, -300.72, -297.88):
        w.column(y, (1, 2, 3) if y in (-309.36, -306.51, -297.88) else (2, 3))
    w.build(BRICK)
    wall(11, FRAME[2], GLASS_S).build(BRICK, zones=upper, line=False)
    w = wall(11, GLASS_S, ring[12][1])
    w.glass(0.0, w.L - 0.1, 0.05, 3.0, cols=4, rows=2, recess=0.08)
    tower_glass(w, 0.0, w.L - 0.1, 4)
    w.build(silver, line=False)
    w = wall(12, ring[12][0], GLASS_W)
    w.glass(0.1, w.s(DOOR[1]), 0.05, 3.0, cols=1, rows=2, recess=0.08)
    w.glass(w.s(DOOR[1]), w.s(DOOR[0]), 0.05, 2.35, cols=2, recess=0.08, frame="aluminium", fw=0.07, door="in")  # route end
    w.glass(w.s(DOOR[1]), w.s(DOOR[0]), 2.35, 3.0, recess=0.08)
    w.glass(w.s(DOOR[0]), w.L, 0.05, 3.0, cols=2, rows=2, recess=0.08)
    tower_glass(w, 0.1, w.L, 5)
    w.build(silver, line=False)
    wall(12, GLASS_W, FRAME[0]).build(BRICK, zones=upper, line=False)
    wall(12, FRAME[0], ring[13][0]).build(BRICK)
    # -- the court: east wing's west face (glazed ground storey), the south wall with a door nook at each end
    w = wall(13)
    w.glass(w.s(-292.61), w.s(-296.68), 0.1, 2.9, cols=3, rows=2, recess=0.1)
    w.glass(w.s(-298.3), w.s(-301.35), 0.1, 2.9, cols=2, rows=2, recess=0.1)
    w.glass(w.s(-301.4), w.s(-302.31), 0.05, 2.3, recess=0.1, frame="aluminium", door="out")
    for y in (-293.22, -296.07, -298.91, -301.76, -304.0):
        w.column(y, (2, 3), w=WIN if y > -304 else 1.0)
    w.build(BRICK)
    y, top = ring[14][1], H - 0.75
    for xa, xb, x in ((ring[14][0], -88.02, -87.31), (-113.42, ring[15][0], -114.13)):
        back = Wall(kit, m, (xa, y - NOOK), (xb, y - NOOK), g)
        back.door(x + 0.46, x - 0.46, mat="glass_dark")
        for z in (F2, F3):
            back.glass(back.s(x) - 0.5, back.s(x) + 0.5, *z, pane=ROOM_GLASS)
        back.build(BRICK, top=top, line=False)
        kit.facade(m, BRICK, (xa, y), (xa, y - NOOK), g, g + top)
        kit.facade(m, BRICK, (xb, y - NOOK), (xb, y), g, g + top)
        kit.facade(m, BRICK, (xa, y), (xb, y), g + top, g + H)
        kit.cap(m, WHITE, [(xa, y), (xb, y), (xb, y - NOOK), (xa, y - NOOK)], g + top, up=False)
    w = wall(14, -88.02, -113.42)
    for x in (-89.85, -93.51, -97.17, -100.83, -104.28, -107.94, -111.6):
        w.column(x)
    w.build(BRICK)
    w = wall(15)
    for y in (-304.0, -300.89, -297.44):
        w.column(y, (2, 3), w=WIN if y > -304 else 1.0)
    w.build(BRICK)
    wall(16).build(BRICK)
    # -- north-west bay: silver over a brick ground storey, glass on storeys 2 and 3
    low = [(0, NW_BOX, BRICK)]
    wall(17).build(silver, zones=low, line=False)
    w = wall(18)
    w.glass(w.s(-123.71), w.s(-124.77), 0.05, 2.3, recess=0.1, frame="aluminium", door="out")
    w.build(BRICK, top=NW_BOX, line=False)
    (x1, y1), (x0, _) = ring[18], ring[19]                  # the box stands 0.4 m proud of the door below it
    box = [(x0, y1), (x0, y1 + NW_PROUD), (x1, y1 + NW_PROUD), (x1, y1)]
    kit.cap(m, WHITE, box, g + NW_BOX, up=False)
    for i, (p, q) in enumerate(zip(box[::-1], box[::-1][1:])):
        w = Wall(kit, m, p, q, g)
        if i == 1:
            w.glass(w.s(-122.4), w.s(-125.5), 3.7, 9.75, cols=3, rows=4, recess=0.06)
        kit.facade(m, silver, p, q, g + NW_BOX, g + H - 0.02, w.ops)
        w.frames()
    w = wall(19)
    w.glass(w.s(-294.77), w.s(-297.44), 3.7, 9.75, cols=2, rows=4, recess=0.06)
    w.build(silver, zones=low, line=False)

    # -- roof, parapet, coping; the plain collision shell
    white_roof = "roof_membrane@1.12,1.12,1.12"
    kit.cap(m, white_roof, ring, g + H - PARAPET)
    kit.cap(hit, "steel_grey", ring, g + H - PARAPET)
    inner, outer = inset(ring, 0.3), inset(ring, -0.07)     # the parapet's inner face; the coping's outer edge
    z0, z1, cop = g + H - 0.24, g + H + 0.02, kit.mat(WHITE)
    for i, (p, q) in enumerate(zip(ring, ring[1:] + ring[:1])):
        j = (i + 1) % len(ring)
        n = ((q[1] - p[1]) / math.dist(p, q), -(q[0] - p[0]) / math.dist(p, q), 0)
        kit.facade(m, WHITE, inner[j], inner[i], g + H - PARAPET, z1)
        kit.facade(hit, "steel_grey", p, q, g, g + H)
        m.quad(cop, (*outer[i], z1), (*outer[j], z1), (*inner[j], z1), (*inner[i], z1), (0, 0, 1))
        m.quad(cop, (*outer[i], z0), (*outer[j], z0), (*outer[j], z1), (*outer[i], z1), n)
        m.quad(cop, (*p, z0), (*q, z0), (*outer[j], z0), (*outer[i], z0), (0, 0, -1))

    def raised(mesh, mat, box, top, cap=WHITE):
        """A part that stands higher than the wings: its walls from the coping up, its own roof and edge."""
        x0, x1, y0, y1 = box
        r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        kit.prism(mesh, mat, r, g + H - 0.02, g + top, top=white_roof, sides=True)
        kit.prism(mesh, cap, [(x0 - 0.04, y0 - 0.04), (x1 + 0.04, y0 - 0.04), (x1 + 0.04, y1 + 0.04), (x0 - 0.04, y1 + 0.04)],
                  g + top - 0.2, g + top + 0.02, top=white_roof)
        kit.prism(hit, "steel_grey", r, g + H - 0.02, g + top)
    raised(m, silver, (-78.3, ring[9][0], ring[9][1], ring[10][1]), BAY_TOP)            # south-east bay
    raised(m, silver, (ring[4][0], -123.3, ring[4][1], ring[3][1]), BAY_TOP)            # south-west bay
    raised(m, silver, (ring[19][0], ring[18][0], ring[0][1], ring[19][1] + NW_PROUD), BAY_TOP)     # north-west bay
    raised(m, BRICK, (ring[13][0], FRAME[0], FRAME[2], ring[13][1]), BLOCK_TOP)         # brick block beside the tower
    kit.node("lmk_calumet_walls", m, "building", building_id=b["id"])

    # -- the entrance tower's frame: canopy band, two fins, the top, all standing 1.6 m proud of the glass
    fw, fe, fs, fn = FRAME
    wn, we = ring[12][1], ring[12][0]                       # the north and east wall lines
    ell = [(fw, wn), (fw, fn), (fe, fn), (fe, fs), (we, fs), (we, wn)]
    for mesh, mat, soffit in ((tower, silver, WHITE), (hit, "steel_grey", "steel_grey")):
        kit.prism(mesh, mat, ell, g + CANOPY[0], g + CANOPY[1], top=mat, bottom=soffit)
        kit.prism(mesh, mat, ell, g + SOFFIT, g + FRAME_TOP, top=mat, bottom=soffit)
        kit.prism(mesh, mat, [(fw, wn), (fw, fn), (GLASS_W, fn), (GLASS_W, wn)], g + CANOPY[1], g + SOFFIT)
        kit.prism(mesh, mat, [(we, fs), (fe, fs), (fe, GLASS_S), (we, GLASS_S)], g + CANOPY[1], g + SOFFIT)
        kit.prism(mesh, mat, [(fw, fs), (we, fs), (we, wn), (fw, wn)], g + H - 0.02, g + FRAME_TOP, top=white_roof if mesh is tower else mat)
    kit.sign(tower, "CALUMET HALL", (DOOR[1] - 0.05, fn - 0.12), (DOOR[0] - 0.55, fn - 0.12), g + CANOPY[1], g + CANOPY[1] + 0.3,
             rgb=(0.78, 0.78, 0.78), proud=0.0, px_per_m=260)
    kit.node("lmk_calumet_tower", tower, "building", building_id=b["id"])

    # -- on the roof: the stair's block (its place a guess) and the low screen seen over the court's south wall
    ox, oy = -90.8, -313.3
    ell4 = [(ox + x, oy + y) for x, y in ((-6.01, -6.22), (5.30, -6.22), (5.30, 7.12), (-2.46, 7.12), (-2.46, 3.56), (-6.01, 3.56))]
    kit.prism(roof, "metal_ribbed_pale", ell4, g + H - PARAPET, g + 14.2, top=white_roof)
    kit.prism(hit, "steel_grey", ell4, g + H - PARAPET, g + 14.2)
    kit.prism(roof, WHITE, [(-108.6, -312.2), (-98.6, -312.2), (-98.6, -306.2), (-108.6, -306.2)], g + H - PARAPET, g + 12.8, top=white_roof)
    kit.node("lmk_calumet_roof", roof, "building", building_id=b["id"])
    kit.collider("lmk_calumet_collision", hit, building_id=b["id"])

    # -- plaza: five bike hoops north of the court, three dark shades on posts east of the east wall
    plaza = kit.mesh()
    for i in range(5):
        x, y = -96.9 + 0.9 * i, -287.3
        z = kit.ground(x, y)
        for dy in (-0.3, 0.3):
            kit.cyl(plaza, "steel_dark", (x, y + dy, z), 0.025, 0.82, 8)
        kit.beam(plaza, "steel_dark", (x, y - 0.32, z + 0.82), (x, y + 0.32, z + 0.82), 0.05)
    for y in (-297.0, -304.0, -311.0):
        x = -67.5
        z = kit.ground(x, y)
        kit.cyl(plaza, "steel_dark", (x, y, z), 0.07, 3.0, 10)
        c = [(x - 2.1, y - 2.1, z + 2.55), (x + 2.1, y - 2.1, z + 3.15), (x + 2.1, y + 2.1, z + 2.55), (x - 2.1, y + 2.1, z + 3.15)]
        top = (x, y, z + 3.0)
        for p, q in zip(c, c[1:] + c[:1]):                  # a four-point fabric shade, two corners high, two low
            for tri, nz in (((p, q, top), 1), ((q, p, top), -1)):
                plaza.tri(kit.mat((0.05, 0.05, 0.055)), tri, (0, 0, nz), ((0, 0),) * 3)
        for tx, ty in ((x + 1.0, y),):                      # a round table and four chairs under each shade (sizes chosen)
            tz = kit.ground(tx, ty)
            kit.cyl(plaza, "steel_dark", (tx, ty, tz), 0.04, 0.72, 8)
            kit.cyl(plaza, "steel_dark", (tx, ty, tz + 0.72), 0.45, 0.04, 14)
            for k in range(4):
                a = math.radians(90 * k + 45)
                cx, cy = tx + 0.72 * math.cos(a), ty + 0.72 * math.sin(a)
                kit.box(plaza, "steel_dark", (cx, cy, tz + 0.44), (0.4, 0.4, 0.04), math.degrees(a))
                kit.box(plaza, "steel_dark", (cx + 0.19 * math.cos(a), cy + 0.19 * math.sin(a), tz + 0.68),
                        (0.03, 0.4, 0.42), math.degrees(a))
                for dx, dy in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
                    kit.cyl(plaza, "steel_dark", (cx + 0.16 * dx, cy + 0.16 * dy, tz), 0.015, 0.43, 6)
    kit.node("lmk_calumet_plaza", plaza, "furniture")

    kit.note("outline: the foundation slab on the NAIP 2025 photo, +0.2 E +0.28 N, +/- 0.5 m; the floor plan fits it (IoU 0.97)",
             "USDA NAIP 2025 (public domain), research/geodata.md 1.4", "measured")
    kit.note("windows and doors on the outer walls, by storey; the 2 m door nooks at the court's two inner corners; "
             "the tower's glass (4.9 m north, 4.3 m east) and its frame 1.6 m proud; the roof block's 11.3 x 13.3 m L", SRC_PLAN, "stated")
    kit.note("coping 11.65 m (+/- 0.3): 172 brick courses of 67.7 mm from ground to coping on the east wall, and the fitted camera "
             "gives the same; storeys 12 ft apart above a taller ground storey; windows 1.9 to 2.05 m high; pale line 7.25 m",
             SRC_PHOTO, "measured")
    kit.note("tower: canopy 3.29 to 4.24 m, glass to 10.2 m, frame top 12.9 m; brick block 12.05 m; silver corner bays 12.5 m; "
             "the ground-storey glass stands in the wall line, under the canopy, not at its front edge", SRC_PHOTO, "measured")
    kit.note("main entrance: a sliding door pair in the tower's NORTH face, centre (-76.2, -291.4), +/- 0.4 m along the wall", SRC_PHOTO, "seen")
    kit.note("west and south sides (no finished photo): cladding as on the east side; the plan gives their openings", "mirrored from the east side", "guess")
    kit.note("roof block's place (east of the roof well, hidden in the photo), its height 14.2 m and cladding; the 1.2 m screen's depth",
             "research/geodata.md 3 in words, and the photo for the screen's west end", "guess")
    kit.note("bike hoops (+/- 3 m) and three shades on posts east of the east wall (+/- 4 m, sizes chosen), a round table 0.9 m "
             "across with four chairs under each (opening-day photo shows tables there; sizes and places chosen): no collider",
             SRC_PHOTO, "guess")
