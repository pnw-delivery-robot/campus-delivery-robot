"""Nils K. Nelson Bioscience Innovation Building, the whole building.

Two tiers of silver panels with tall dark windows in three widths over a brick (east) and glass (west) ground
floor, a three-storey glass link with the two main entrances and their canopies, the wall sign, the set-back
penthouse, the brick service yard at the east end and the two stone lions. Where every window is comes from the
outer wall line of the floor plans ("floor plan, exterior only"); heights from the published elevation drawing;
the rest from public photos and the 2023 aerial, looked at, never copied. Simulation only.
"""
import math

import numpy as np

# Plan frame: metres, x east, y north, origin in the middle of the building. Everything in this frame is
# "floor plan, exterior only": the outer wall line and where glazing and doors meet it, nothing of the inside.
X0, X1, Y0, Y1 = -42.61, 42.30, -12.05, 12.06        # upper floors, face of the panels
GX0, GX1, GY = -42.32, 42.12, 11.66                  # ground-floor walls
LX0, LX1, LY = -19.07, -10.05, 10.72                 # the glass link's recess on both long sides, upper floors
GLX0, GLX1 = -18.99, -10.31                          # the same recess on the ground floor
MOD, JOINT, DEPTH = 0.64, 0.06, 0.19                 # panel module, joint between panels, window bays set back
# heights above the ground floor (elevation drawing: levels 14 ft 6 in, 29 ft, 44 ft 6 in, 59 ft 6 in)
BRICK, SEAM, TOP, ROOF, LINK_TOP, PH_TOP = 2.83, 8.75, 14.15, 13.56, 13.75, 18.14
WIN = {2: (4.45, 7.67), 3: (8.90, 12.15)}            # window bands of floors 2 and 3
GWIN = (0.12, 2.20)                                  # windows in the brick
# windows (from, to) along each wall: x on the north and south walls, y on the west and east walls
F2_N = ((-41.41, -40.20), (-39.49, -38.92), (-38.21, -36.99), (-35.65, -35.07), (-33.73, -32.51), (-31.17, -29.31),
        (-28.61, -28.04), (-27.33, -25.47), (-24.13, -23.55), (-22.85, -22.28), (-21.56, -20.36), (-8.77, -7.55),
        (-6.85, -4.99), (-4.28, -3.71), (-3.01, -2.43), (-1.73, -0.51), (0.19, 1.41), (2.11, 2.69), (3.39, 5.25),
        (6.60, 7.17), (7.87, 9.09), (9.79, 10.37), (11.08, 12.29), (13.00, 13.57), (14.27, 15.49), (16.84, 18.69),
        (19.39, 19.97), (20.67, 22.53), (23.24, 23.81), (24.51, 26.38), (27.08, 27.65), (29.00, 30.21),
        (30.91, 31.50), (32.20, 34.05), (35.40, 36.61), (37.32, 38.53), (39.24, 41.09))
F2_S = ((-41.41, -40.20), (-39.49, -38.92), (-38.21, -37.63), (-36.29, -35.71), (-34.37, -32.51), (-31.81, -31.23),
        (-30.53, -29.95), (-29.25, -28.04), (-26.69, -24.83), (-24.13, -23.55), (-22.85, -22.28), (-21.57, -20.35),
        (-8.77, -7.55), (-6.85, -4.99), (-4.28, -3.71), (-3.02, -2.44), (-1.73, -0.51), (0.19, 1.41), (2.11, 2.69),
        (13.00, 13.57), (14.27, 15.49), (16.84, 18.69), (19.39, 19.97), (20.67, 22.53), (23.24, 23.81),
        (24.53, 26.38), (27.08, 27.65), (29.00, 30.21), (30.91, 31.50), (32.20, 34.05), (35.40, 36.61),
        (37.32, 38.53), (39.24, 41.09))
F2_W = ((-10.84, -9.62), (-8.28, -7.71), (-6.99, -5.14), (-4.44, -3.86), (-3.16, -1.95), (-1.25, -0.65), (0.03, 1.26),
        (1.96, 3.82), (4.52, 5.10), (5.80, 7.66), (8.99, 10.23))
F2_E = ((-10.84, -10.26), (-8.92, -8.35), (-1.25, -0.65), (0.04, 1.26), (1.96, 2.54), (3.23, 4.47), (5.80, 6.38),
        (7.71, 9.59), (10.28, 10.86))
F3_N = ((-41.44, -40.86), (-40.16, -39.59), (-38.88, -37.02), (-36.32, -35.74), (-35.04, -34.47), (-33.76, -32.54),
        (-31.84, -29.98), (-29.28, -28.70), (-28.00, -26.14), (-25.44, -24.22), (-23.52, -22.94), (-22.24, -21.66),
        (-20.95, -19.74), (-9.43, -8.86), (-8.16, -6.30), (-5.59, -4.38), (-3.68, -3.10), (-2.40, -1.82),
        (-1.11, -0.54), (0.81, 2.02), (3.37, 3.95), (5.29, 5.86), (6.57, 7.78), (8.49, 9.07), (9.77, 10.98),
        (11.69, 12.26), (12.97, 14.83), (16.17, 16.74), (17.45, 18.67), (20.01, 20.59), (21.29, 21.86),
        (22.57, 23.15), (23.85, 24.43), (25.13, 26.35), (27.05, 28.27), (28.97, 29.55), (30.89, 31.47),
        (32.17, 32.75), (33.45, 34.03), (35.38, 35.95), (36.65, 37.23), (37.93, 38.51), (39.21, 41.07))
F3_S = ((-41.44, -40.86), (-40.16, -38.30), (-36.96, -35.74), (-35.04, -34.47), (-33.76, -33.18), (-31.84, -29.98),
        (-29.28, -28.70), (-28.00, -26.14), (-25.44, -24.22), (-23.52, -22.94), (-22.24, -21.66), (-20.95, -19.74),
        (-9.43, -8.86), (-8.16, -6.30), (-5.59, -4.38), (-3.68, -3.10), (-2.40, -1.82), (-1.11, -0.54), (0.81, 2.66),
        (12.97, 13.55), (14.25, 14.83), (16.17, 16.74), (17.45, 18.67), (20.01, 20.59), (21.29, 21.86),
        (23.21, 23.79), (24.49, 25.07), (25.77, 27.62), (28.97, 29.55), (30.25, 30.83), (32.17, 33.39),
        (34.09, 34.67), (35.38, 35.95), (36.65, 37.23), (37.93, 38.51), (39.21, 41.07))
F3_W = ((-10.83, -10.25), (-8.93, -8.34), (-7.65, -6.43), (-5.71, -5.15), (-4.43, -3.24), (-2.50, -1.96),
        (-1.23, -0.03), (0.70, 1.24), (2.62, 3.16), (3.90, 5.72), (6.46, 7.00), (7.74, 8.28), (9.02, 10.84))
F3_E = ((-10.84, -9.62), (-8.93, -8.34), (-1.24, -0.03), (0.68, 1.26), (2.60, 3.18), (3.88, 5.10), (5.80, 6.38),
        (7.72, 8.93), (9.63, 10.23))
G_N = ((-7.62, -6.50), (-5.78, -5.28), (-4.36, -3.25), (-2.54, -2.03), (0.71, 1.22), (1.93, 2.44), (3.16, 3.66),
       (5.18, 5.69), (6.40, 7.52), (8.44, 8.94), (10.87, 11.99), (12.91, 13.42), (14.12, 15.24), (15.95, 16.46),
       (17.17, 17.68))
G_S = ((-6.81, -6.30), (-5.59, -5.08), (-4.36, -3.25), (-2.54, -2.03), (-1.32, -0.81), (0.31, 1.43), (2.13, 2.64),
       (14.31, 15.46), (16.16, 16.66), (17.38, 17.88), (19.40, 20.53), (21.85, 22.96), (24.49, 25.00),
       (25.70, 26.22), (27.74, 28.25), (29.36, 29.87), (30.79, 31.29), (32.01, 32.52), (34.04, 34.54),
       (35.46, 35.97), (36.68, 37.80), (38.71, 39.22), (39.93, 41.05))
# mullions of the glass ground floor west of the link, and of the link (ground floor, upper floors)
M_N = (-41.55, -40.90, -39.62, -38.98, -37.70, -37.06, -36.41, -35.77, -35.13, -33.85, -33.21, -31.93, -31.30, -30.66,
       -29.40, -28.81, -27.45, -26.81, -26.22, -24.97, -24.25, -22.97, -22.38, -21.69, -20.42, -19.77)
M_S = (-41.56, -40.26, -39.62, -38.34, -37.70, -37.06, -35.80, -35.22, -33.85, -33.21, -32.57, -31.30, -30.66, -29.38,
       -28.74, -28.10, -26.81, -26.22, -24.99, -24.25, -23.61, -22.38, -21.69, -21.05, -19.77)
M_W = (-10.97, -9.61, -8.97, -7.62, -7.05, -6.41, -5.13, -4.39, -3.44, -2.58, -1.95, -1.37, 0.00, 0.62, 1.27, 1.91,
       3.19, 3.83, 5.10, 5.75, 6.40, 7.04, 7.68, 8.94, 9.60, 10.88)
M_LINK_G = (-18.56, -16.51, -15.93, -13.87, -13.26, -11.98)
M_LINK_U = (-18.47, -16.45, -15.80, -13.81, -13.17, -11.89)
LINK_DOORS = ((-18.48, -16.59), (-15.85, -13.96))    # two double doors on each side
E_DOORS = ((-3.18, -2.26, 2.15), (5.00, 7.44, 2.30))  # east wall: one single, one double (from, to, height)
W_DOOR = (-4.39, -3.44)
SIGN = (4.25, 12.90)                                 # the wall sign on the south, in the windowless stretch
# penthouse (plan floor 4), set back from the roof edge: east 1.4, north 4.15, south 4.2 m; 27.5 x 15.7 m
PX0, PX1, PY0, PY1 = 13.40, 40.90, -7.75, 7.91
WELL = (29.06, 2.19)                                 # open-topped plant well in its north-east corner, from here
# the service yard and the lions are in the campus frame: read off the 2023 aerial at 15 cm
YARD_N, YARD_GATE, YARD_S, YARD_E = -84.1, -87.75, -99.3, 55.9
LIONS = ((4.3, -120.2), (8.5, -121.7))
LION_BEARING = 200.0

SILVER = (0.74, 0.76, 0.78)
PH_GREY, PH_DARK = (0.33, 0.35, 0.37), (0.16, 0.17, 0.18)
BOLLARD = (0.72, 0.66, 0.36)
GLASS_PALE = (0.40, 0.50, 0.47)                      # the west ground floor reads pale green-grey, not dark


class Frame:
    """Plan frame to campus frame: the upper floors' rectangle laid on the four corners of the truth outline."""

    def __init__(self, b):
        c = np.array([(p["e"], p["n"]) for p in b["footprint"]], float)
        m = c.mean(0)
        pick = {(int(p[0] > m[0]), int(p[1] > m[1])): p for p in c}
        self.sw, self.se, self.ne, self.nw = pick[0, 0], pick[1, 0], pick[1, 1], pick[0, 1]
        self.g = float(b["ground_u"])

    def __call__(self, x, y, z=None):
        u, v = (x - X0) / (X1 - X0), (y - Y0) / (Y1 - Y0)
        p = (1 - u) * (1 - v) * self.sw + u * (1 - v) * self.se + u * v * self.ne + (1 - u) * v * self.nw
        return (float(p[0]), float(p[1])) if z is None else (float(p[0]), float(p[1]), self.g + z)


class Wall:
    """A wall line a -> b in the plan frame, the outside on the right. s is metres of plan from a."""

    def __init__(self, f, a, b):
        self.f, self.a, self.b = f, np.array(a, float), np.array(b, float)
        self.L = float(np.linalg.norm(self.b - self.a))
        self.d = (self.b - self.a) / self.L
        self.n = np.array((self.d[1], -self.d[0]))
        self.i = 0 if abs(self.d[0]) > 0.5 else 1

    def pt(self, s, z, back=0.0):
        p = self.a + s * self.d - back * self.n
        return self.f(p[0], p[1], z)

    def s(self, v):
        """A plan coordinate along the wall (x or y) as a distance from a."""
        return (v - self.a[self.i]) * self.d[self.i]

    def spans(self, pairs):
        return sorted(tuple(sorted((self.s(lo), self.s(hi)))) for lo, hi in pairs)

    def ends(self):
        return self.pt(0, 0)[:2], self.pt(self.L, 0)[:2]

    def k(self):
        """Campus metres per plan metre along this wall."""
        p0, p1 = self.ends()
        return math.dist(p0, p1) / self.L

    def yaw(self):
        p0, p1 = self.ends()
        return math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))


def apart(spans, others):
    """The parts of the spans that none of the others covers."""
    out = []
    for a, b in spans:
        for c, d in sorted(others):
            if d <= a or c >= b:
                continue
            if c - a > 0.01:
                out.append((a, c))
            a = max(a, d)
        if b - a > 0.01:
            out.append((a, b))
    return out


def quad(m, mat, a, b, c, d):
    """A flat face, its corners counter-clockwise seen from outside."""
    a, b, c, d = (np.array(p, float) for p in (a, b, c, d))
    n = np.cross(b - a, d - a)
    m.quad(mat, a, b, c, d, n / np.linalg.norm(n))


def rect(m, mat, w, s0, s1, z0, z1, back=0.0):
    if s1 - s0 > 1e-4 and z1 - z0 > 1e-4:
        quad(m, mat, w.pt(s0, z0, back), w.pt(s1, z0, back), w.pt(s1, z1, back), w.pt(s0, z1, back))


def jamb(m, mat, w, s, z0, z1, b0, b1, right):
    """The side of a recess or a bar at s, between the depths b0 (outer) and b1; right: it faces along the wall."""
    if right:
        quad(m, mat, w.pt(s, z0, b0), w.pt(s, z0, b1), w.pt(s, z1, b1), w.pt(s, z1, b0))
    else:
        quad(m, mat, w.pt(s, z0, b1), w.pt(s, z0, b0), w.pt(s, z1, b0), w.pt(s, z1, b1))


def tier(kit, m, w, s0, s1, z0, z1, bays=(), win=None, trim=(0.0, 0.0), split=None, cap=False):
    """One storey of panels: single panels a module wide at the wall face with a dark joint between neighbours,
    and each window (a span of `bays`) in a bay set back DEPTH with a plain panel under and over it.
    trim: the face stops short of z0 and z1 by this much and a shadow line fills it; split: a level joint;
    cap: close the tops of the panels that stand proud (the coping starts at the bays' depth)."""
    pier, fill, joint, glass = (kit.mat(n) for n in ("nelson_panel", "nelson_panel_back", "nelson_joint", "glass_dark"))
    f0, f1 = z0 + trim[0], z1 - trim[1]
    bays = w.spans(bays)
    phase = (bays[0][0] - JOINT / 2) if bays else s0 + JOINT / 2
    cuts = [f0, f1] if split is None else [f0, split - 0.02, split + 0.02, f1]

    def panel(a, b):
        for za, zb in zip(cuts[::2], cuts[1::2]):
            rect(m, pier, w, a, b, za, zb)

    def face(a, b):
        if b - a < 0.02:
            return
        g = phase + MOD * math.ceil((a + 0.3 - phase) / MOD)
        cur = a
        while g < b - 0.3:
            panel(cur, g - JOINT / 2)
            rect(m, joint, w, g - JOINT / 2 - 0.03, g + JOINT / 2 + 0.03, f0, f1, 0.03)   # it reaches behind the
            # panels' edges: seen at a slant, a strip as wide as the joint left a slit into the building
            cur, g = g + JOINT / 2, g + MOD
        panel(cur, b)
        if split is not None:
            rect(m, joint, w, a, b, split - 0.05, split + 0.05, 0.03)
        rect(m, joint, w, a, b, z0, f0 + (0.03 if f0 > z0 else 0), 0.03)
        rect(m, joint, w, a, b, f1 - (0.03 if z1 > f1 else 0), z1, 0.03)
        if cap:
            quad(m, pier, w.pt(a, z1), w.pt(b, z1), w.pt(b, z1, DEPTH), w.pt(a, z1, DEPTH))
    cur = s0
    for lo, hi in bays:
        a, b = lo - 0.05, hi + 0.05
        face(cur, a)
        jamb(m, pier, w, a, z0, z1, 0.0, DEPTH, True)
        jamb(m, pier, w, b, z0, z1, 0.0, DEPTH, False)
        rect(m, fill, w, a, b, z0, win[0], DEPTH)
        rect(m, fill, w, a, b, win[1], z1, DEPTH)
        n = max(1, round((b - a) / MOD))                               # the infill is single panels too
        for k in range(1, n):
            g = a + (b - a) * k / n
            for za, zb in ((z0, win[0]), (win[1], z1)):
                if zb - za > 0.5:
                    rect(m, joint, w, g - 0.02, g + 0.02, za, zb, DEPTH - 0.004)
        rect(m, fill, w, a, lo, win[0], win[1], DEPTH)
        rect(m, fill, w, hi, b, win[0], win[1], DEPTH)
        rect(m, glass, w, lo, hi, win[0], win[1], DEPTH + 0.04)
        for s, right in ((lo, True), (hi, False)):
            jamb(m, fill, w, s, win[0], win[1], DEPTH, DEPTH + 0.04, right)
        d0, d1 = DEPTH, DEPTH + 0.04                                   # its sill and head: without them a slit under the
        quad(m, fill, w.pt(lo, win[0], d0), w.pt(hi, win[0], d0), w.pt(hi, win[0], d1), w.pt(lo, win[0], d1))   # glass
        quad(m, fill, w.pt(lo, win[1], d1), w.pt(hi, win[1], d1), w.pt(hi, win[1], d0), w.pt(lo, win[1], d0))
        cur = b
    face(cur, s1)


def bar_v(m, mat, w, s, z0, z1, fw=0.06, fd=0.10):
    """An upright frame member standing fd proud of the glass."""
    rect(m, mat, w, s - fw / 2, s + fw / 2, z0, z1, -fd)
    jamb(m, mat, w, s - fw / 2, z0, z1, -fd, 0.0, False)
    jamb(m, mat, w, s + fw / 2, z0, z1, -fd, 0.0, True)


def bar_h(m, mat, w, s0, s1, z, fw=0.06, fd=0.10):
    rect(m, mat, w, s0, s1, z - fw / 2, z + fw / 2, -fd)
    quad(m, mat, w.pt(s0, z + fw / 2, -fd), w.pt(s1, z + fw / 2, -fd), w.pt(s1, z + fw / 2), w.pt(s0, z + fw / 2))
    quad(m, mat, w.pt(s0, z - fw / 2), w.pt(s1, z - fw / 2), w.pt(s1, z - fw / 2, -fd), w.pt(s0, z - fw / 2, -fd))


def curtain(kit, m, w, s0, s1, z0, z1, ups=(), levels=(), fw=0.06, fd=0.10, frame="nelson_frame", glass="glass_dark"):
    """Glass (dark unless told) from s0 to s1 with frame members at the stations `ups` and the heights `levels`."""
    rect(m, kit.mat(glass), w, s0, s1, z0, z1)
    fr = kit.mat(frame)
    for s in (s0 + fw / 2, *ups, s1 - fw / 2):
        bar_v(m, fr, w, s, z0, z1, fw, fd)
    for z in levels:
        bar_h(m, fr, w, s0, s1, z, fw, fd)


def inset(ring, t):
    """A counter-clockwise ring moved inward by t."""
    out, n = [], len(ring)
    for i in range(n):
        p, a, b = np.array(ring[i]), np.array(ring[i - 1]), np.array(ring[(i + 1) % n])
        d1, d2 = (p - a) / np.linalg.norm(p - a), (b - p) / np.linalg.norm(b - p)
        n1, n2 = np.array((-d1[1], d1[0])), np.array((-d2[1], d2[0]))
        out.append(tuple(p + t * (n1 + n2) / (1 + float(n1 @ n2))))
    return out


def _inside(ring, x, y):
    """Even-odd test of a point against a ring."""
    c = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def overhang(outer, inner, tuck):
    """Rectangles covering what lies inside the axis-aligned ring outer and outside inner shrunk by tuck (both in
    the plan frame, counter-clockwise): the underside of an overhang down to just behind the walls below it."""
    inner = inset(inner, tuck)
    xs = sorted({round(p[0], 4) for p in outer + inner})
    ys = sorted({round(p[1], 4) for p in outer + inner})
    out = []
    for y0, y1 in zip(ys, ys[1:]):
        run = None
        for x0, x1 in zip(xs, xs[1:]):
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if _inside(outer, cx, cy) and not _inside(inner, cx, cy):
                run = (run[0], x1) if run else (x0, x1)
                continue
            if run:
                out.append([(run[0], y0), (run[1], y0), (run[1], y1), (run[0], y1)])
            run = None
        if run:
            out.append([(run[0], y0), (run[1], y0), (run[1], y1), (run[0], y1)])
    return out


def parapet(kit, m, f, ring, tops, z_roof, mat, t=0.35):
    """The top of the walls round a plan-frame ring: a coping t wide at tops[i], the inner face down to the roof."""
    inner = inset(ring, t)
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        a, b, c, d = f(*ring[i], tops[i]), f(*ring[j], tops[i]), f(*inner[j], tops[i]), f(*inner[i], tops[i])
        quad(m, mat, a, b, c, d)
        quad(m, mat, f(*inner[j], z_roof), f(*inner[i], z_roof), d, c)


def banded(m, w, s0, s1, z0, z1, light, dark, step=0.3, line=0.05):
    """Horizontally ribbed sheet: light bands with a dark shadow line between them."""
    z = z0
    while z < z1 - 1e-6:
        top = min(z + step - line, z1)
        rect(m, light, w, s0, s1, z, top)
        if top + line <= z1:
            rect(m, dark, w, s0, s1, top, top + line, 0.02)
        z = top + line


def solid(m, mat, P, profile, half):
    """A convex side view [(forward, up), ...], counter-clockwise seen from the left, pulled `half` to both sides."""
    n = len(profile)
    for s in (1, -1):
        pts = [P(x, s * half, z) for x, z in profile]
        for i in range(1, n - 1):
            tri = (pts[0], pts[i], pts[i + 1]) if s > 0 else (pts[0], pts[i + 1], pts[i])
            nn = np.cross(np.array(tri[1]) - tri[0], np.array(tri[2]) - tri[0])
            m.tri(mat, tri, nn / np.linalg.norm(nn), ((0, 0),) * 3)
    for (x0, z0), (x1, z1) in zip(profile, profile[1:] + profile[:1]):
        quad(m, mat, P(x0, half, z0), P(x0, -half, z0), P(x1, -half, z1), P(x1, half, z1))


LION = (   # a SITTING lion, side views (forward, up) in metres above the plinth, half width, offsets to the left;
           # ours, not a cast of theirs
    ([(-0.45, 0.0), (0.15, 0.0), (0.20, 0.35), (0.12, 0.75), (-0.05, 0.95), (-0.30, 0.85), (-0.45, 0.45)], 0.22, (0,)),
    ([(-0.40, 0.0), (0.05, 0.0), (0.05, 0.10), (-0.40, 0.14)], 0.08, (-0.17, 0.17)),                  # hind paws
    ([(0.10, 0.0), (0.32, 0.0), (0.30, 0.08), (0.22, 0.70), (0.08, 0.70)], 0.08, (-0.12, 0.12)),      # front legs
    ([(-0.15, 0.65), (0.22, 0.68), (0.28, 1.00), (0.12, 1.15), (-0.12, 1.08)], 0.26, (0,)),           # mane
    ([(0.15, 0.88), (0.40, 0.88), (0.44, 0.98), (0.40, 1.10), (0.26, 1.20), (0.12, 1.15)], 0.14, (0,)),  # head
    ([(0.38, 0.86), (0.48, 0.88), (0.48, 0.98), (0.40, 1.00)], 0.08, (0,)),                          # muzzle
    ([(0.14, 1.16), (0.22, 1.18), (0.20, 1.27), (0.15, 1.25)], 0.04, (-0.10, 0.10)),                 # ears
    ([(-0.52, 0.0), (-0.44, 0.0), (-0.42, 0.30), (-0.50, 0.30)], 0.04, (0,)))                         # tail


def lion(kit, m, hit, at, bearing, g):
    """A sitting stone lion, 1.27 m tall, on a two-step plinth 0.85 m high, 0.7 m wide at the top."""
    yaw = 90.0 - bearing
    a = math.radians(yaw)
    fwd, left = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a)))
    t = 0.85                                                           # top of the plinth

    def P(x, y, z):
        q = np.array(at) + x * fwd + y * left
        return (q[0], q[1], g + z)
    stone, plinth = kit.mat("stone_lion"), "concrete_pale"
    kit.box(m, plinth, P(0, 0, 0.175), (1.15, 0.90, 0.35), yaw)
    kit.box(m, plinth, P(0, 0, 0.60), (1.00, 0.70, 0.50), yaw)
    kit.box(hit, "steel_grey", P(0, 0, t / 2), (1.15, 0.90, t), yaw)
    kit.box(hit, "steel_grey", P(-0.05, 0, t + 0.64), (1.0, 0.6, 1.28), yaw)
    for profile, half, offsets in LION:
        for dy in offsets:
            solid(m, stone, lambda x, y, z, dy=dy: P(x, y + dy, t + z), profile, half)


def build(kit):
    b = kit.building("Nelson")
    kit.replaces_building(b)
    f = Frame(b)
    g = f.g
    for name, rgb, metal, rough, note in (
            ("nelson_panel", SILVER, 0.5, 0.4, "silver metal wall panel"),
            ("nelson_panel_back", (0.58, 0.60, 0.625), 0.5, 0.45, "silver panel in a window bay, paler"),
            ("nelson_joint", (0.14, 0.15, 0.16), 0.3, 0.6, "shadow in the joint between two panels"),
            ("nelson_frame", (0.035, 0.037, 0.04), 0.4, 0.45, "dark anodised curtain-wall frame"),
            ("nelson_soffit", (0.17, 0.18, 0.19), 0.2, 0.6, "dark soffit under the upper floors and the canopies"),
            ("nelson_penthouse", PH_GREY, 0.5, 0.5, "grey ribbed metal of the penthouse"),
            ("nelson_penthouse_line", PH_DARK, 0.4, 0.6, "shadow between the ribs of the penthouse"),
            ("nelson_bollard", BOLLARD, 0.0, 0.6, "pale yellow bollard sleeve"),
            ("nelson_glass_pale", GLASS_PALE, 0.1, 0.18, "pale grey-green glass of the ground floor west of the link")):
        kit.mats.defs[name] = dict(tex=None, rgba=[*rgb, 1.0], metal=metal, rough=rough, tile=None, size="",
                                   source="flat PBR colour: " + note)
    panels, ground, link, roof, hit = (kit.mesh() for _ in range(5))

    # -- the two tiers of panels -----------------------------------------------------------------------------
    walls = {"S1": ((X0, Y0), (LX0, Y0)), "S2": ((LX1, Y0), (X1, Y0)), "E": ((X1, Y0), (X1, Y1)),
             "N2": ((X1, Y1), (LX1, Y1)), "N1": ((LX0, Y1), (X0, Y1)), "W": ((X0, Y1), (X0, Y0))}
    bays = {2: {"S": F2_S, "N": F2_N, "E": F2_E, "W": F2_W}, 3: {"S": F3_S, "N": F3_N, "E": F3_E, "W": F3_W}}
    for key, (p0, p1) in walls.items():
        w = Wall(f, p0, p1)
        lo, hi = sorted((p0[w.i], p1[w.i]))
        for floor, (z0, z1), trim in ((2, (BRICK, SEAM), (0.0, 0.03)), (3, (SEAM, TOP), (0.03, 0.0))):
            mine = [q for q in bays[floor][key[0]] if lo < q[0] < hi]
            split = WIN[2][0] if floor == 2 else WIN[3][1]
            tier(kit, panels, w, 0.0, w.L, z0, z1, mine, WIN[floor], trim, split, floor == 3)
        # where a bay of one storey ends at a flush panel of the other: its sill or soffit, or one looks in over the panel
        two, three = ([(s0 - 0.05, s1 + 0.05) for s0, s1 in w.spans(q for q in bays[f_][key[0]] if lo < q[0] < hi)] for f_ in (2, 3))
        for z, part in ((BRICK, apart(two, [])), (SEAM, apart(three, two))):
            for s0, s1 in part:
                quad(panels, kit.mat("nelson_panel"), w.pt(s0, z), w.pt(s1, z), w.pt(s1, z, DEPTH), w.pt(s0, z, DEPTH))
        for s0, s1 in apart(two, three):
            quad(panels, kit.mat("nelson_panel"), w.pt(s0, SEAM, DEPTH), w.pt(s1, SEAM, DEPTH), w.pt(s1, SEAM), w.pt(s0, SEAM))
        kit.facade(hit, "steel_grey", *w.ends(), g + BRICK, g + TOP)
    for (xa, xb), sy in (((LX0, LX1), -1), ((LX1, LX0), 1)):          # the sides of the link's recess, upper floors
        for p0, p1 in (((xa, sy * Y1), (xa, sy * LY)), ((xb, sy * LY), (xb, sy * Y1))):
            w = Wall(f, p0, p1)
            tier(kit, panels, w, 0.0, w.L, BRICK, SEAM, trim=(0.0, 0.03), split=WIN[2][0])
            tier(kit, panels, w, 0.0, w.L, SEAM, TOP, trim=(0.03, 0.0), split=WIN[3][1], cap=True)
            kit.facade(hit, "steel_grey", *w.ends(), g + BRICK, g + TOP)
    cut_s = (4.25 + 0.1, 12.90 - 0.1)
    ws = Wall(f, (X0, Y0), (X1, Y0))
    black = (0.02, 0.02, 0.02)
    lines = (("PURDUE", 9.70, 12.05), ("U   N   I   V   E   R   S   I   T   Y", 8.98, 9.68), ("NORTHWEST", 7.20, 8.78))
    for text, z0, z1 in lines:
        kit.sign(panels, text, ws.pt(ws.s(SIGN[0]), 0, -0.05)[:2], ws.pt(ws.s(SIGN[1]), 0, -0.05)[:2], g + z0, g + z1,
                 rgb=black, proud=0.0, px_per_m=110)
    for z in (9.72, 8.92):                                             # the two rules round the middle line
        size = ((cut_s[1] - cut_s[0]) * ws.k(), 0.05, 0.05)
        kit.box(panels, "sign_black", ws.pt(ws.s(sum(cut_s) / 2), z, -0.03), size, ws.yaw())

    # -- ground floor: glass west of the link, brick east of it --------------------------------------------------
    brick = "brick_red_brown"
    soffit = [(X0, Y0), (LX0, Y0), (LX0, -LY), (LX1, -LY), (LX1, Y0), (X1, Y0),
              (X1, Y1), (LX1, Y1), (LX1, LY), (LX0, LY), (LX0, Y1), (X0, Y1)]
    # the soffit is seen only where the upper floors overhang the ground-floor walls: a strip round the building,
    # tucked 0.05 m in behind the ground-floor wall line, never a plate across the inside (its stairs and rooms)
    for cell in overhang(soffit, [(GX0, -GY), (GLX0, -GY), (GLX0, -LY), (GLX1, -LY), (GLX1, -GY), (GX1, -GY),
                                  (GX1, GY), (GLX1, GY), (GLX1, LY), (GLX0, LY), (GLX0, GY), (GX0, GY)], 0.05):
        kit.cap(ground, "nelson_soffit", [f(*p) for p in cell], g + BRICK, up=False)
    kit.cap(hit, "steel_grey", [f(*p) for p in soffit], g + BRICK, up=False)
    # the ground floor's collision runs on the truth outline (the upper floors' face): it shuts the 0.3 to 0.4 m
    # set-back under the overhang and the two 1.3 m deep entrance recesses of the link, one storey high (as _halls.py)
    box4 = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
    for p0, p1 in zip(box4, box4[1:] + box4[:1]):
        kit.facade(hit, "steel_grey", f(*p0), f(*p1), g - 0.2, g + BRICK)
    for sy in (-1, 1):
        lid = [f(LX0, sy * LY), f(LX1, sy * LY), f(LX1, sy * Y1), f(LX0, sy * Y1)]
        kit.cap(hit, "steel_grey", lid, g + BRICK, up=False)
        mouth = [f(GLX0, sy * LY), f(GLX1, sy * LY), f(GLX1, sy * (Y1 + 0.05)), f(GLX0, sy * (Y1 + 0.05))]
        kit.cap(ground, "concrete_light", mouth, max(kit.ground(*np.mean(np.array(mouth), axis=0)), g) + 0.02, True)   # recess floor
    lv = (0.06, BRICK - 0.10)
    for p0, p1, ups in (((GX0, -GY), (GLX0, -GY), M_S), ((GLX0, GY), (GX0, GY), M_N), ((GX0, GY), (GX0, -GY), M_W)):
        w = Wall(f, p0, p1)
        st = sorted(w.s(v) for v in ups)
        if p0[0] != p1[0]:
            curtain(kit, ground, w, 0.0, w.L, -0.2, BRICK, st, lv, fd=0.08, glass="nelson_glass_pale")
            continue
        a, c = sorted(w.s(v) for v in W_DOOR)                          # the west wall's single glass door, between two
        for s0, s1 in ((0.0, a), (c, w.L)):                            # mullions: a leaf that opens (kit.door)
            curtain(kit, ground, w, s0, s1, -0.2, BRICK, [s for s in st if s0 + 0.01 < s < s1 - 0.01], lv, fd=0.08,
                    glass="nelson_glass_pale")
        curtain(kit, ground, w, a, c, 2.25, BRICK, (), lv[1:], fd=0.08, glass="nelson_glass_pale")
        bar_h(ground, kit.mat("nelson_frame"), w, a, c, 2.25, fd=0.08)
        kit.door(ground, w.pt(0, 0)[:2], w.pt(w.L, 0)[:2], a * w.k(), c * w.k(), g + 0.02, g + 2.22,
                 depth=-0.02, frame="nelson_frame", leaves=1)
    for sy in (-1, 1):                                                 # the link's recess on the ground floor
        ends = ((GLX0, sy * GY), (GLX0, sy * LY)) if sy < 0 else ((GLX0, sy * LY), (GLX0, sy * GY))
        w = Wall(f, *ends)                                             # its west side is glass ...
        curtain(kit, ground, w, 0.0, w.L, -0.2, BRICK, (), lv, fd=0.08, glass="nelson_glass_pale")
        ends = ((GLX1, sy * LY), (GLX1, sy * GY)) if sy < 0 else ((GLX1, sy * GY), (GLX1, sy * LY))
        w = Wall(f, *ends)                                             # ... its east side brick
        kit.facade(ground, brick, *w.ends(), g - 0.2, g + BRICK)

    def openings(w, spans, z0, z1, **kw):
        return [dict(s0=a * w.k(), s1=c * w.k(), z0=g + z0, z1=g + z1, recess=0.12, fw=0.05, frame="nelson_frame", **kw)
                for a, c in w.spans(spans)]
    for p0, p1, wins in (((GLX1, -GY), (GX1, -GY), G_S), ((GX1, GY), (GLX1, GY), G_N)):
        w = Wall(f, p0, p1)
        kit.facade(ground, brick, *w.ends(), g - 0.2, g + BRICK, openings(w, wins, *GWIN))
    w = Wall(f, (GX1, -GY), (GX1, GY))
    doors = [q for lo, hi, top in E_DOORS
             for q in openings(w, [(lo, hi)], 0.0, top, fill="door", cols=1 if hi - lo < 1.5 else 2)]
    kit.facade(ground, brick, *w.ends(), g - 0.2, g + BRICK, doors)

    # -- the glass link, its doors and canopies --------------------------------------------------------------
    fr = kit.mat("nelson_frame")
    for sy in (-1, 1):
        lo = Wall(f, (GLX0, sy * LY), (GLX1, sy * LY)) if sy < 0 else Wall(f, (GLX1, sy * LY), (GLX0, sy * LY))
        up = Wall(f, (LX0, sy * LY), (LX1, sy * LY)) if sy < 0 else Wall(f, (LX1, sy * LY), (LX0, sy * LY))
        st = sorted(lo.s(v) for v in M_LINK_G)
        cut = [0.0] + [x for sp in lo.spans(LINK_DOORS) for x in sp] + [lo.L]
        for s0, s1 in zip(cut[0::2], cut[1::2]):                       # glass to the floor between the doors
            curtain(kit, link, lo, s0, s1, -0.2, 2.50, [s for s in st if s0 + 0.01 < s < s1 - 0.01], (), 0.07, 0.12)
        curtain(kit, link, lo, 0.0, lo.L, 2.50, BRICK, st, (2.50,), 0.07, 0.12)
        curtain(kit, link, up, 0.0, up.L, BRICK, LINK_TOP, sorted(up.s(v) for v in M_LINK_U),
                (4.42, 7.30, 8.84, 11.80, LINK_TOP - 0.05), 0.07, 0.12)
        rect(link, fr, up, 0.0, up.L, LINK_TOP, LINK_TOP + 0.10, -0.12)
        z = LINK_TOP + 0.10
        quad(link, fr, up.pt(0, z, -0.12), up.pt(up.L, z, -0.12), up.pt(up.L, z, DEPTH), up.pt(0, z, DEPTH))
        kit.facade(hit, "steel_grey", *up.ends(), g + BRICK, g + LINK_TOP)
        for a, c in lo.spans(LINK_DOORS):                              # double glass doors that open (kit.door)
            kit.door(link, lo.pt(0, 0)[:2], lo.pt(lo.L, 0)[:2], a * lo.k(), c * lo.k(), g + 0.02, g + 2.46, depth=-0.02,
                     frame="nelson_frame", leaves=2)
        # the canopy: a thin flat roof over the doors, the building's name in raised letters on its front edge
        out = 2.2
        y0, y1 = sy * LY, sy * (LY + out)
        ring = [f(LX0, y0), f(LX1, y0), f(LX1, y1), f(LX0, y1)]
        kit.slab(link, "aluminium", ring, g + 3.30, g + 3.50, soffit="nelson_soffit")
        e0, e1 = (f(LX0 + 0.35, y1), f(LX1 - 0.35, y1)) if sy < 0 else (f(LX1 - 0.35, y1), f(LX0 + 0.35, y1))
        kit.sign(link, "NILS K. NELSON BIOSCIENCE INNOVATION BUILDING", e0, e1, g + 3.50, g + 3.84, rgb=(0.72, 0.73, 0.74),
                 proud=-0.03, px_per_m=120)

    # -- roof, parapet, penthouse ------------------------------------------------------------------------------
    white = "roof_membrane@1.22,1.22,1.22"
    kit.cap(roof, white, [f(*p) for p in inset(soffit, DEPTH + 0.2)], g + ROOF + 0.04, True)
    kit.cap(hit, "steel_grey", [f(*p) for p in soffit], g + TOP, True)
    tops = [LINK_TOP + 0.10 if (abs(abs(p[1]) - LY) < 1e-6 and abs(abs(q[1]) - LY) < 1e-6) else TOP
            for p, q in zip(soffit, soffit[1:] + soffit[:1])]
    parapet(kit, roof, f, inset(soffit, DEPTH), tops, ROOF + 0.04, kit.mat("nelson_panel_back"), 0.25)
    for p, q, r, z in zip(soffit[-1:] + soffit[:-1], soffit, soffit[1:] + soffit[:1], tops):
        u, v = np.sign(np.subtract(q, p)), np.sign(np.subtract(r, q))
        if u[0] * v[1] - u[1] * v[0] < 0:       # an inner corner: past the ends of both walls' panel tops, open to the ground
            c = [np.add(q, k) for k in ((0, 0), -DEPTH * v, DEPTH * (u - v), DEPTH * u)]
            kit.cap(roof, "nelson_panel", [f(*e) for e in c], g + z, True)
    ph, line = kit.mat("nelson_penthouse"), kit.mat("nelson_penthouse_line")
    box = [(PX0, PY0), (PX1, PY0), (PX1, PY1), (PX0, PY1)]
    for p0, p1 in zip(box, box[1:] + box[:1]):
        w = Wall(f, p0, p1)
        banded(roof, w, 0.0, w.L, ROOF, PH_TOP - 0.25, ph, line)
        rect(roof, line, w, 0.0, w.L, PH_TOP - 0.25, PH_TOP, -0.03)
        for s in np.arange(3.9, w.L - 1.0, 3.9):                       # upright joints of the sheets
            rect(roof, line, w, s - 0.03, s + 0.03, ROOF, PH_TOP - 0.25, -0.01)
        kit.facade(hit, "steel_grey", *w.ends(), g + ROOF, g + PH_TOP)
    lid = [(PX0, PY0), (PX1, PY0), (PX1, WELL[1]), (WELL[0], WELL[1]), (WELL[0], PY1), (PX0, PY1)]
    kit.cap(roof, white, [f(*p) for p in lid], g + PH_TOP, True)     # at the walls' top: they have no inner face
    for x0, y0, x1, y1 in ((PX1 - 0.15, WELL[1], PX1, PY1), (WELL[0], PY1 - 0.15, PX1 - 0.15, PY1)):  # the well's wall tops
        kit.cap(roof, line, [f(x0, y0), f(x1, y0), f(x1, y1), f(x0, y1)], g + PH_TOP, True)
    kit.cap(hit, "steel_grey", [f(*p) for p in box], g + PH_TOP, True)
    for p0, p1, back in (((WELL[0], PY1), (WELL[0], WELL[1]), 0.0), ((WELL[0], WELL[1]), (PX1, WELL[1]), 0.0),
                         ((PX1, WELL[1]), (PX1, PY1), -0.15), ((PX1, PY1), (WELL[0], PY1), -0.15)):   # the well's faces
        w = Wall(f, p1, p0)
        rect(roof, line, w, 0.0, w.L, ROOF, PH_TOP, back)
    kit.box(roof, "steel_grey", f(35.7, 5.05, ROOF + 2.5), (2.6, 4.8, 5.0))        # cooling towers in the well
    for x in (35.7,):
        for y in (3.85, 6.25):
            kit.cyl(roof, "nelson_penthouse_line", f(x, y, ROOF + 5.0), 0.95, 0.35, 16)

    kit.node("lmk_nelson_panels", panels, "building_wall", building_id=b["id"])
    kit.node("lmk_nelson_ground_floor", ground, "building_wall", building_id=b["id"])
    kit.node("lmk_nelson_link", link, "building_wall", building_id=b["id"])
    kit.node("lmk_nelson_roof", roof, "building_roof", building_id=b["id"])
    kit.collider("lmk_nelson_collision", hit, building_id=b["id"])

    # -- the service yard at the east end: brick screen walls, a slatted gate line, bollards -----------------------
    yard, yhit = kit.mesh(), kit.mesh()
    bx = f(GX1, 0)[0]
    h = BRICK + 0.02
    for x0, x1, y0, y1 in ((bx, YARD_E + 0.15, YARD_N - 0.15, YARD_N + 0.15),
                           (YARD_E - 0.15, YARD_E + 0.15, YARD_GATE, YARD_N - 0.15),
                           (bx, YARD_E + 0.3, YARD_S - 0.15, YARD_S + 0.15)):
        ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        kit.prism(yard, brick, ring, g - 0.2, g + h, top="concrete_pale")
        kit.prism(yhit, "steel_grey", ring, g - 0.2, g + h)
    gate = [(bx + 0.5, YARD_GATE - 0.03), (YARD_E - 0.15, YARD_GATE - 0.03), (YARD_E - 0.15, YARD_GATE + 0.03),
            (bx + 0.5, YARD_GATE + 0.03)]
    kit.prism(yard, "nelson_frame", gate, g + 0.08, g + 2.1)
    kit.prism(yhit, "steel_grey", gate, g, g + 2.1)
    for x in np.linspace(bx + 0.5, YARD_E - 0.2, 5):
        kit.cyl(yard, "steel_grey", (x, YARD_GATE - 0.08, g), 0.05, 2.25, 8)
    for x, y in ((YARD_E + 0.75, YARD_S + 0.6), (YARD_E + 0.75, YARD_S - 0.7), (YARD_E + 0.6, YARD_GATE - 0.5)):
        gz = kit.ground(x, y)                                 # on the service drive, a kerb under the building's ground
        kit.lathe(yard, "nelson_bollard", (x, y, gz), [(0.11, 0.0), (0.11, 1.0), (0.08, 1.08), (0.0, 1.1)], 12)
        kit.box(yhit, "steel_grey", (x, y, gz + 0.55), (0.22, 0.22, 1.1))
    kit.node("lmk_nelson_yard", yard, "landmark")
    kit.collider("lmk_nelson_yard_collision", yhit)

    # -- the two lions south of the wall sign, a low bench between their plinths ---------------------------------
    lions, lhit = kit.mesh(), kit.mesh()
    for at in LIONS:
        lion(kit, lions, lhit, at, LION_BEARING, kit.ground(*at))
    p, q = np.array(LIONS[0]), np.array(LIONS[1])
    mid, span = (p + q) / 2, float(np.linalg.norm(q - p))
    yaw = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    for m_, mat in ((lions, "concrete_pale"), (lhit, "steel_grey")):
        kit.box(m_, mat, (*mid, kit.ground(*mid) + 0.24), (span - 1.1, 0.75, 0.48), yaw)
    kit.node("lmk_nelson_lions", lions, "landmark")
    kit.collider("lmk_nelson_lions_collision", lhit, surface="furniture")

    plan = "floor plan, exterior only"
    drawing = "published elevation drawing (ArchDaily 959092), levels read, looked at only"
    photos = ("public photos of autumn 2020 and video stills of 2023 (docs/reports/2026-12-16-campus-one-to-one/), "
              "looked at only")
    aerial = "2023 aerial at 15 cm"
    kit.note("outline 84.9 x 24.1 m laid on the truth outline's four corners; ground floor 0.3 to 0.4 m inside it",
             plan, "measured")
    kit.note("collision: the ground floor on the truth outline, shutting its set-back and the link's two 1.3 m entrance "
             "recesses one storey high, so LiDAR sees those walls up to 1.3 m early", "choice, as _halls.py", "guess")
    kit.note("every window of floors 2 and 3 (0.58, 1.22 and 1.86 m wide on a 0.64 m panel module, bays 0.19 m deep), "
             "the brick windows, the link's and the glass ground floor's mullions, all doors", plan, "measured")
    kit.note("floors 4.42 and 8.84 m, roof 13.56 m, penthouse top 18.14 m", drawing, "stated")
    kit.note("brick to 2.83 m, panel seam 8.75 m, parapet 14.15 m, window bands 4.45-7.67 and 8.90-12.15 m, "
             "link top 13.75 m, canopy 3.3 m, penthouse set back 1.4 m east and about 4.2 m north and south",
             drawing + "; frontal photo agrees", "seen")
    kit.note("wall sign: three lines, black, 8.65 m wide, 7.2 to 12.05 m up; lettering is Pillow's plain font, not the "
             "university's wordmark", photos, "seen")
    kit.note("ground floor west of the link: pale green-grey glass between dark mullions, not dark", photos, "seen")
    kit.note("canopy 2.2 m deep with the name in raised letters; link glass grid heights 7.3 and 11.8 m; "
             "door height 2.5 m", photos, "seen")
    kit.note("penthouse well and cooling towers in its north-east corner; roof white",
             aerial + "; floor plan, exterior only (floor 4 outline)", "seen")
    kit.note("service yard: walls at n -84.1 and -99.3 out to e 55.9, gate line at n -87.75", aerial, "measured")
    kit.note("yard wall height 2.85 m, gate 2.1 m of dark slats, three bollards (their places are not known)",
             photos, "guess")
    kit.note("lions at (4.3, -120.2) and (8.5, -121.7), facing about 200 degrees, bench between",
             aerial + "; " + photos, "seen")
    kit.note("the lions sit upright on narrow two-step plinths (17 Dec, the parking video's south-west frame)",
             photos, "seen")
    kit.note("lion and plinth sizes (plinth 1.15 x 0.9 m, 0.85 m high, 0.7 m wide at the top; lion 1.27 m tall), "
             "colours of panels, brick, glass",
             photos, "guess")
