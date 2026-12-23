"""Things on the lawns: the seven red EMERGENCY posts, round concrete bollards and planters, sculptures, planted beds,
the residence plaza's seat walls.

Places are from the 2023 15 cm aerial photo unless a note says the place is a guess; looks are from public
walking-tour frames, looked at only. The sculptures are our own plain stand-ins of the right size and colour, not
copies of the artworks. Not here: the bell tower, the stone lions, the Student Union loop's sculpture, parking paint.
Positions read off a scratch copy of that photo were moved by (+0.5, -0.85) m on 17 Dec 2026: the copy sat 0.5 m west
and 0.85 m north of worlds_src/indiana (found by correlation with it; the 2018 lidar's poles and roofs agree).
Simulation only.
"""
import importlib.util
import math
from pathlib import Path

_s = importlib.util.spec_from_file_location("landmark_between", Path(__file__).with_name("_between.py"))
bt = importlib.util.module_from_spec(_s)
_s.loader.exec_module(bt)

WHITE = (0.92, 0.92, 0.90)
TEAL = (0.05, 0.42, 0.42)
POST, POST_H = 0.24, 2.9
TEAL_R, TEAL_IN, TEAL_OUT = 8.8, 4.2, 8.2             # the dark circle; where each teal piece starts and crests (photo)
TEAL_TABLES = ((110.2, -383.25), (113.5, -385.05), (100.3, -390.25))      # three round tables on it (photo), +/- 0.3 m
# One more emergency post, from a survey note (_between.EMERGENCY has the first six)
MORE_EMERGENCY = [(377.0, -387.0, "on the walk in front of Griffin Hall's east-end porch (street camera, May 2024: "
                   "worlds_src/street_view/entrances_2026-12-09.yaml); not on the photo, a guess, +/- 4 m")]


# The residence plaza's low seat walls (Griffin Hall's courtyard). The octagon is the ground's site patch "residence
# plaza", counter-clockwise from its north corner on the west; a wall stands just inside its edge on every face but the
# north one, and on each diagonal only its 4.85 m nearest the corners: the middle of each diagonal is a way in.
PLAZA = [(284.1, -408.9), (272.55, -420.1), (272.55, -426.7), (284.1, -437.9), (290.7, -437.9), (302.25, -426.7),
         (302.25, -420.1), (290.7, -408.9)]
SEAT_RUNS = ((0, 0.0, 0, 4.85), (0, 11.25, 2, 4.85), (2, 11.25, 4, 4.85), (4, 11.25, 6, 4.85), (6, 11.25, 6, 16.09))
SEAT_IN, SEAT_OUT, SEAT_TOP, CAP = -0.55, -0.15, 0.42, 0.07   # inward offsets of the wall's faces, top above the plaza


def _seat_run(face0, s0, face1, s1):
    """A wall's centre-line corners: from s0 along face0 round the octagon's corners to s1 along face1."""
    def at(f, s):
        p, q = PLAZA[f], PLAZA[(f + 1) % 8]
        L = math.dist(p, q)
        return p[0] + (q[0] - p[0]) * s / L, p[1] + (q[1] - p[1]) * s / L
    pts, faces = [at(face0, s0)], [face0]
    for f in range(face0, face1):
        pts.append(PLAZA[f + 1])
        faces.append(f + 1)
    pts.append(at(face1, s1))
    return pts, faces


def _offset(pts, faces, d):
    """The run moved d to the right (outward, d < 0 inward); corners mitred."""
    def nrm(f):
        p, q = PLAZA[f], PLAZA[(f + 1) % 8]
        L = math.dist(p, q)
        return (q[1] - p[1]) / L, -(q[0] - p[0]) / L
    out = []
    for i, p in enumerate(pts):
        if i in (0, len(pts) - 1):
            n = nrm(faces[0] if i == 0 else faces[-1])
            out.append((p[0] + d * n[0], p[1] + d * n[1]))
            continue
        a, b = nrm(faces[i - 1]), nrm(faces[i])
        k = d / (1.0 + a[0] * b[0] + a[1] * b[1])
        out.append((p[0] + k * (a[0] + b[0]), p[1] + k * (a[1] + b[1])))
    return out


def seat_walls(kit, m, hit):
    """Concrete seat walls with a slightly wider cap, one quad prism per straight piece; a box collider each."""
    pieces = 0
    for f0, s0, f1, s1 in SEAT_RUNS:
        pts, faces = _seat_run(f0, s0, f1, s1)
        inner, outer = _offset(pts, faces, SEAT_IN), _offset(pts, faces, SEAT_OUT)
        ci, co = _offset(pts, faces, SEAT_IN - 0.04), _offset(pts, faces, SEAT_OUT + 0.04)
        for k in range(len(pts) - 1):
            mid = ((pts[k][0] + pts[k + 1][0]) / 2, (pts[k][1] + pts[k + 1][1]) / 2)
            g = kit.ground(*mid)
            body = [outer[k], outer[k + 1], inner[k + 1], inner[k]]
            top = [co[k], co[k + 1], ci[k + 1], ci[k]]
            kit.prism(m, "concrete_light", body, g - 0.05, g + SEAT_TOP - CAP)
            kit.prism(m, "concrete_pale", top, g + SEAT_TOP - CAP, g + SEAT_TOP)
            kit.prism(hit, "steel_grey", body, g - 0.05, g + SEAT_TOP)
            pieces += 1
    return pieces


# A low white-walled enclosure of two bays east of Griffin Hall's east drive, inside the ground since it reached x 400
ENCLOSURE = ((396.3, -401.9), (6.8, 3.3), 40.0, 1.5)        # centre, size (long, short), yaw, height


def enclosure(kit, m, hit):
    """Two square bays side by side: white walls 0.2 m thick, dark gates along the north-west long side."""
    (cx, cy), (L, W), yaw, h = ENCLOSURE
    g = kit.ground(cx, cy)
    a = math.radians(yaw)
    u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))

    def at(s, t):
        return cx + s * u[0] + t * v[0], cy + s * u[1] + t * v[1]
    white = (0.86, 0.86, 0.84)
    for s, t, ln, along in ((0, -W / 2, L, True), (-L / 2, 0, W, False), (0, 0, W, False), (L / 2, 0, W, False)):
        size = (ln, 0.2, h) if along else (0.2, ln, h)
        kit.box(m, white, (*at(s, t), g + h / 2), size, yaw)
        kit.box(hit, "steel_grey", (*at(s, t), g + h / 2), size, yaw)
    for s in (-L / 4, L / 4):                                   # a gate across each bay's open side
        kit.box(m, (0.12, 0.12, 0.12), (*at(s, W / 2), g + h / 2 - 0.05), (L / 2 - 0.3, 0.08, h - 0.2), yaw)
        kit.box(hit, "steel_grey", (*at(s, W / 2), g + h / 2), (L / 2 - 0.3, 0.1, h), yaw)


def emergency(kit, m, hit, c, g, toward):
    """A red square post, a box stepping out near the top, a stepped head, a short camera arm; EMERGENCY in white."""
    kit.box(m, "emergency_red", (*c, g + POST_H / 2), (POST, POST, POST_H), toward)
    kit.box(m, "emergency_red", (*c, g + POST_H + 0.06), (POST + 0.10, POST + 0.10, 0.12), toward)
    kit.box(m, "emergency_red", (*c, g + POST_H + 0.20), (POST - 0.04, POST - 0.04, 0.16), toward)
    kit.cyl(m, (0.10, 0.20, 0.75), (*c, g + POST_H + 0.28), 0.06, 0.12, 6)
    a = math.radians(toward)
    ux, uy = math.cos(a), math.sin(a)
    kit.box(m, "emergency_red", (c[0] - 0.10 * ux, c[1] - 0.10 * uy, g + 2.25), (POST + 0.20, POST, 0.50), toward)
    kit.box(m, "steel_dark", (c[0] + 0.25 * ux, c[1] + 0.25 * uy, g + POST_H - 0.10), (0.5, 0.05, 0.05), toward)
    kit.box(m, "steel_dark", (c[0] + 0.5 * ux, c[1] + 0.5 * uy, g + POST_H - 0.19), (0.12, 0.10, 0.14), toward)
    for side in (90.0 - toward, 270.0 - toward):                   # the faces along the arm
        bt.board(kit, m, "E\nM\nE\nR\nG\nE\nN\nC\nY", c, side, POST - 0.03, g + 0.55, g + 1.95, WHITE, None,
                 thick=POST, both=False, px_per_m=700, spacing=0.95)
    kit.box(hit, "steel_grey", (*c, g + POST_H / 2), (POST + 0.06, POST + 0.06, POST_H), toward)


def bollard(kit, m, hit, c, g, r=0.17, h=0.85):
    kit.lathe(m, "concrete_pale", (*c, g), [(r, 0.0), (r, h - 0.12), (0.7 * r, h - 0.03), (0.0, h)], 10)
    kit.box(hit, "steel_grey", (*c, g + h / 2), (2 * r, 2 * r, h))


def planter(kit, m, hit, c, g, r=0.70, h=0.55):
    """A round cream concrete bowl with flowers."""
    bowl = [(0.72 * r, 0.0), (r, h - 0.08), (r, h), (r - 0.09, h), (r - 0.09, h - 0.10), (0.0, h - 0.10)]
    kit.lathe(m, "sign_cream", (*c, g), bowl, 12)
    bt.dome(kit, m, "flower_pink", (*c, g + h - 0.10), r - 0.14, 0.34)
    kit.cyl(hit, "steel_grey", (*c, g), r, h, 8)


def rusty(kit, m, hit, c, g, bearing=20.0):
    """The rusty lattice panel: a frame with a slanted top, criss-cross bars, on an oval concrete foot."""
    ux, uy = bt.along(bearing)
    kit.prism(m, "concrete_pale", bt.oval(c, 0.85, 0.6, bearing), g - 0.02, g + 0.12)
    a, b = (c[0] - 0.6 * ux, c[1] - 0.6 * uy), (c[0] + 0.6 * ux, c[1] + 0.6 * uy)
    za, zb, z0 = g + 3.4, g + 2.7, g + 0.12
    for p, q in (((*a, z0), (*a, za)), ((*b, z0), (*b, zb)), ((*a, za), (*b, zb)), ((*a, z0 + 0.25), (*b, z0 + 0.25))):
        kit.beam(m, "steel_rust", p, q, 0.08)
    for k in range(5):
        z = z0 + 0.25 + k * 0.52
        kit.beam(m, "steel_rust", (*a, z), (*b, min(z + 0.62, zb)), 0.035)
        kit.beam(m, "steel_rust", (*b, z), (*a, min(z + 0.62, za)), 0.035)
    kit.box(hit, "steel_grey", (*c, g + 1.7), (1.3, 0.2, 3.4), bt.yaw(bearing))


def totem(kit, m, hit, c, g):
    """The carved pole: slender, uneven and weathered pale brown, on a round pale pad."""
    kit.cyl(m, "concrete_pale", (*c, g - 0.02), 1.5, 0.10, 16)
    prof = [(0.26, 0.0)]
    for k, r in enumerate((0.24, 0.30, 0.20, 0.27, 0.22, 0.29, 0.19, 0.24, 0.17)):
        prof.append((r, 0.12 + 0.31 * k + 0.12 * (k % 2)))
    kit.lathe(m, (0.30, 0.17, 0.08), (*c, g + 0.08), prof + [(0.12, 2.85), (0.0, 2.92)], 8)
    kit.box(hit, "steel_grey", (*c, g + 1.5), (0.6, 0.6, 3.0))


def flame(kit, m, rgb, base, toward, h, w, lean, twist, seg=5):
    """A curved painted sheet shaped like a flame: from `base` it rises h, bending `lean` metres toward the bearing
    `toward` (degrees from east), widest a third of the way up and pointed at the tip, turning `twist` degrees about
    the upright on its way. Both faces drawn."""
    a = math.radians(toward)
    d = (math.cos(a), math.sin(a))
    mat = kit.mat(rgb)
    rows = []
    for k in range(seg + 1):
        t = k / seg
        cx, cy = base[0] + d[0] * lean * t ** 1.6, base[1] + d[1] * lean * t ** 1.6
        half = w / 2 * math.sin(math.pi * min(1.0, 0.25 + 0.95 * t)) ** 0.8 * (1 - t) ** 0.35 if k < seg else 0.0
        b = a + math.pi / 2 + math.radians(twist) * t
        q = (math.cos(b) * half, math.sin(b) * half)
        rows.append(((cx - q[0], cy - q[1], base[2] + h * t), (cx + q[0], cy + q[1], base[2] + h * t)))
    for (p0, p1), (q0, q1) in zip(rows, rows[1:]):
        n = kit_normal(p0, p1, q1)
        m.quad(mat, p0, p1, q1, q0, n)
        m.quad(mat, p1, p0, q0, q1, tuple(-x for x in n))


def kit_normal(a, b, c):
    ux, uy, uz = (b[i] - a[i] for i in range(3))
    vx, vy, vz = (c[i] - a[i] for i in range(3))
    n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
    L = math.sqrt(sum(x * x for x in n)) or 1.0
    return tuple(x / L for x in n)


def coloured(kit, m, hit, c, g):
    """The coloured sculpture: a narrow twisted stem of small folded painted pieces that opens into a bunch of tall
    curved flame shapes, leaning to one side, on a round grey pad with a low square plinth; about 3.4 m high."""
    kit.cyl(m, (0.40, 0.40, 0.38), (*c, g - 0.02), 1.8, 0.10, 16)
    kit.box(m, (0.16, 0.16, 0.16), (*c, g + 0.11), (0.8, 0.8, 0.06), 20.0)
    red, orange, yellow, green = (0.70, 0.06, 0.05), (0.85, 0.35, 0.04), (0.88, 0.70, 0.08), (0.30, 0.55, 0.12)
    blue, purple, pink = (0.08, 0.20, 0.62), (0.36, 0.12, 0.48), (0.80, 0.35, 0.50)
    stem = [yellow, blue, pink, green, orange, purple, blue, yellow, pink, green, orange]
    for k, rgb in enumerate(stem):                    # the stem: a jumble of folded pieces turning round as they rise
        a = 67.0 * k
        r = 0.12 + 0.05 * (k % 3)
        base = (c[0] + r * math.cos(math.radians(a)), c[1] + r * math.sin(math.radians(a)), g + 0.14 + 0.11 * k)
        flame(kit, m, rgb, base, a + 40.0, 0.50, 0.55, 0.22, 110.0, seg=3)
    lean = 20.0                                        # the bunch leans this way (the photo shows one side only)
    top = [(red, 0.0, 2.10, 1.00, 0.55), (purple, 30.0, 2.20, 0.75, 0.30), (blue, -30.0, 2.00, 0.80, 0.25),
           (yellow, 75.0, 1.70, 0.80, 0.10), (orange, -75.0, 1.60, 0.75, 0.10), (green, 145.0, 1.40, 0.70, 0.0),
           (pink, -145.0, 1.30, 0.70, 0.0), (blue, 110.0, 1.10, 0.60, -0.05)]
    for k, (rgb, off, h, w, out) in enumerate(top):    # the flames: from 1.2 m up to tips at 2.3 to 3.4 m
        a = lean + off
        base = (c[0] + 0.15 * math.cos(math.radians(a)), c[1] + 0.15 * math.sin(math.radians(a)), g + 1.20)
        flame(kit, m, rgb, base, a, h, w, 0.25 + out, 60.0 - 16.0 * k)
    kit.cyl(hit, "steel_grey", (*c, g), 0.6, 3.4, 8)


def dark(kit, m, hit, c, g):
    """The dark metal sculpture on Anderson's lawn: three stacked, turned blocks, about 2.5 m high."""
    for k, (s, h) in enumerate(((0.9, 0.9), (0.7, 0.8), (0.5, 0.8))):
        kit.box(m, "steel_dark", (*c, g + sum((0.9, 0.8, 0.8)[:k]) + h / 2), (s, s * 0.6, h), 30.0 * k)
    kit.box(hit, "steel_grey", (*c, g + 1.25), (0.9, 0.9, 2.5))


def teal(kit, m, hit, c, g, centre):
    """One of the teal wave pieces round the circle north of Peregrine Hall: a ribbon lying along a radius, low at
    its inner end, sweeping up to a crest near the rim that ends in a fan of fingers curling outward."""
    a = math.atan2(c[1] - centre[1], c[0] - centre[0])
    ux, uy = math.cos(a), math.sin(a)
    pts = [(TEAL_IN + (TEAL_OUT - TEAL_IN) * math.sin(t * math.pi / 2) ** 1.6, 0.06 + 2.2 * t ** 2.2)
           for t in (k / 6 for k in range(7))]
    P = [(centre[0] + ux * r, centre[1] + uy * r, g + z) for r, z in pts]
    for k, (p, q) in enumerate(zip(P, P[1:])):
        kit.beam(m, TEAL, p, q, 0.95 - 0.07 * k, 0.07)
    top = P[-1]
    for f in (-1, 0, 1):                                # the crest's fingers, curling out over the rim
        tip = (top[0] + ux * 0.55 - f * 0.30 * uy, top[1] + uy * 0.55 + f * 0.30 * ux, top[2] + 0.40 - 0.1 * abs(f))
        kit.beam(m, TEAL, top, tip, 0.14, 0.06)
    mid = (centre[0] + ux * (TEAL_IN + TEAL_OUT) / 2, centre[1] + uy * (TEAL_IN + TEAL_OUT) / 2, g + 1.3)
    kit.box(hit, "steel_grey", mid, (TEAL_OUT - TEAL_IN + 0.6, 0.9, 2.6), math.degrees(a))


def table(kit, m, hit, c, g):
    """A round outdoor table with four round seats on one frame."""
    kit.cyl(m, (0.62, 0.62, 0.60), (*c, g + 0.72), 0.55, 0.05, 12)
    kit.cyl(m, "steel_dark", (*c, g), 0.06, 0.72, 6)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        kit.cyl(m, (0.62, 0.62, 0.60), (c[0] + 0.8 * math.cos(a), c[1] + 0.8 * math.sin(a), g + 0.42), 0.18, 0.04, 8)
        kit.cyl(m, "steel_dark", (c[0] + 0.8 * math.cos(a), c[1] + 0.8 * math.sin(a), g), 0.04, 0.42, 4)
    kit.cyl(hit, "steel_grey", (*c, g), 1.0, 0.75, 8)


def bed(kit, m, spec, k):
    """A planted bed: a mulch oval and what grows in it. Returns False when its ground is not lawn in the simulator."""
    e, n, a, b, bearing, kind = spec
    ring = bt.oval((e, n), a, b, bearing, 14)
    if not all(bt.turf(kit, *p) for p in ring + [(e, n)]) or bt.route_distance(kit, e, n)[0] < bt.ROUTE_SIDE + a:
        return False
    g = bt.ground(kit, e, n)
    kit.prism(m, "mulch", ring, g - 0.02, g + 0.05)
    ux, uy = bt.along(bearing)
    size = dict(flowers=(0.42, 0.45), shrubs=(0.55, 0.75), grass=(0.3, 0.9))[kind]
    paint = dict(flowers="flower_pink", shrubs="shrub_green", grass=(0.24, 0.31, 0.12))[kind]
    count = max(3, int(a * b * 1.1))
    for i in range(count):                                      # a sunflower spiral keeps the plants evenly spread
        rr, t = math.sqrt((i + 0.5) / count) * 0.82, i * 2.39996 + k
        s, w = a * rr * math.cos(t), b * rr * math.sin(t)
        p = (e + s * ux - w * uy, n + s * uy + w * ux)
        mat = "shrub_green" if kind == "flowers" and i % 3 == 0 else paint
        bt.dome(kit, m, mat, (*p, g + 0.04), size[0] * (0.8 + 0.4 * ((i * 5) % 4) / 3), size[1] * (0.8 + 0.3 * (i % 3) / 2))
    return True


# Planted beds traced from the 15 cm photo (the dark mulch beside the walk between the car parks, where the lawn is
# pale), each an outline (east, north) and the plants a walking-tour frame shows there. They lie level with the lawn
# (no kerb of their own, W 35:10-36:50): the kerbed ones are the car parks' end islands below.
WALK_BEDS = [
    ([(-5.3, -148.75), (-5.9, -149.25), (-5.3, -152.65), (-2.4, -155.45), (-4.1, -157.05), (-4.1, -158.25), (-2.4, -166.05),
      (-0.9, -169.95), (-0.5, -157.05), (-0.8, -153.25), (-1.6, -151.35), (-0.9, -149.45), (-1.6, -148.85)], "flowers"),
    ([(-13.7, -151.35), (-13.7, -158.45), (-12.5, -160.25), (-11.0, -165.45), (-11.0, -167.85), (-11.9, -168.75),
      (-13.7, -168.95), (-13.7, -200.75), (-9.2, -189.25), (-7.1, -181.55), (-7.9, -180.25), (-10.3, -179.15),
      (-11.3, -178.05), (-11.3, -177.35), (-10.3, -176.25), (-8.6, -175.85), (-6.5, -173.75), (-8.4, -163.55),
      (-11.6, -154.55)], "mixed"),
    ([(-3.4, -214.25), (-5.2, -215.15), (-5.2, -220.65), (-2.4, -231.75), (-2.7, -234.05), (-0.9, -234.95), (-0.5, -215.15)],
     "mixed"),
    ([(-13.4, -214.85), (-13.7, -222.65), (-13.1, -223.25), (-11.0, -221.65), (-12.4, -216.05)], "grass"),
    ([(-11.3, -272.75), (-10.7, -273.35), (-10.7, -275.45), (-11.4, -279.95), (-14.0, -286.35), (-13.1, -288.25),
      (-9.9, -286.25), (-9.2, -284.15), (-8.6, -280.65), (-9.1, -278.05), (-8.2, -272.75)], "shrubs"),
    ([(-2.6, -272.75), (-3.8, -287.05), (-4.7, -291.45), (-1.6, -292.25), (-2.4, -295.55), (-3.5, -298.05), (-3.2, -299.75),
      (-1.7, -300.95), (-0.9, -299.25), (-0.8, -295.85), (-0.2, -290.05), (0.1, -284.85), (-1.3, -281.75), (-0.4, -278.05),
      (-0.4, -272.75)], "mixed"),
    ([(-3.1, -313.85), (-5.7, -315.65), (-3.7, -317.75), (-3.4, -320.05), (-1.1, -320.75), (-0.4, -319.85), (-2.0, -316.85),
      (-2.2, -314.65)], "flowers"),
    ([(-12.5, -322.25), (-13.3, -323.45), (-12.8, -328.55), (-12.1, -330.35), (-14.2, -335.05), (-10.1, -338.85),
      (-9.2, -338.85), (-6.9, -337.55), (-6.8, -333.65), (-11.0, -323.15)], "grass"),
    ([(-0.5, -322.55), (-1.7, -325.05), (-3.9, -325.85), (-1.9, -339.75), (0.1, -339.75), (0.1, -323.05)], "lavender"),
]
# Kerbed end islands of the car park south of Nelson, planted (photo: mulch with plants; P 0:00 coneflowers): (east
# from, east to, north from, north to) of the kerb's inside edge, +/- 0.3 m; rounded ends.
ISLAND_BEDS = [((8.8, 19.3, -139.45, -134.15), "flowers"), ((27.9, 38.7, -139.45, -134.15), "flowers"),
               ((46.0, 59.5, -140.45, -133.65), "mixed"), ((49.3, 52.1, -236.35, -140.85), "shrubs"),
               ((47.0, 58.0, -242.35, -236.35), "mixed")]
PLANT = {"flowers": ((0.30, 0.11, 0.17), 0.85, 0.70), "grass": ((0.21, 0.26, 0.09), 0.55, 0.95),
         "lavender": ((0.30, 0.25, 0.45), 0.70, 0.55), "shrubs": ("shrub_green", 0.75, 0.80)}
MIX = {"flowers": ("flowers", "flowers", "grass"), "grass": ("grass",), "shrubs": ("shrubs", "shrubs", "grass"),
       "mixed": ("flowers", "grass", "flowers", "lavender"), "lavender": ("lavender", "lavender", "flowers")}


def inside(p, ring):
    x, y = p
    c = False
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def pill(box, inset=0.35, k=5):
    """A rounded-ended island outline inside its kerb."""
    e0, e1, n0, n1 = box[0] + inset, box[1] - inset, box[2] + inset, box[3] - inset
    if e1 - e0 >= n1 - n0:
        r, cy = (n1 - n0) / 2, (n0 + n1) / 2
        right = [(e1 - r + r * math.cos(a), cy + r * math.sin(a)) for a in (math.pi * (j / k - 0.5) for j in range(k + 1))]
        left = [(e0 + r + r * math.cos(a), cy + r * math.sin(a)) for a in (math.pi * (j / k + 0.5) for j in range(k + 1))]
        return right + left
    r, cx = (e1 - e0) / 2, (e0 + e1) / 2
    top = [(cx + r * math.cos(a), n1 - r + r * math.sin(a)) for a in (math.pi * j / k for j in range(k + 1))]
    bot = [(cx + r * math.cos(a), n0 + r + r * math.sin(a)) for a in (math.pi + math.pi * j / k for j in range(k + 1))]
    return top + bot


def planted(kit, m, ring, kind, ok):
    """A mulch bed on `ring`, kept to where ok(e, n) (the simulator's lawn or island), as strips 0.6 m deep, and
    the plants over it. Returns the mulch's area (m2)."""
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    if min(bt.route_distance(kit, *p)[0] for p in ring) < bt.ROUTE_SIDE + 1.0:
        return 0.0
    mul, area, dx, dy, strips = kit.mat("mulch"), 0.0, 0.25, 0.6, []
    y = min(ys)
    while y < max(ys):
        run = None
        x = min(xs)
        while x <= max(xs) + dx:
            c = (x + dx / 2, y + dy / 2)
            good = x <= max(xs) and inside(c, ring) and ok(*c)
            if good and run is None:
                run = x
            elif not good and run is not None:
                g = bt.ground(kit, (run + x) / 2, c[1]) + 0.03
                strips.append(((run, y, g), (x, y, g), (x, y + dy, g), (run, y + dy, g)))
                area += (x - run) * dy
                run = None
            x += dx
        y += dy
    # the plants: an uneven cover over the bed, a grid of 0.8 m whose corners inside the bed (0.3 m in from its edge)
    # stand at a plant height and whose corners outside lie on the mulch, so the cover slopes down to its edge
    s = 0.8
    nx, ny = int((max(xs) - min(xs)) / s) + 2, int((max(ys) - min(ys)) / s) + 2
    z, live = {}, {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            x, y = min(xs) - s / 2 + i * s, min(ys) - s / 2 + j * s
            q = [(x, y), (x + 0.3, y), (x - 0.3, y), (x, y + 0.3), (x, y - 0.3)]
            live[i, j] = all(inside(c, ring) and ok(*c) for c in q)
            g = bt.ground(kit, x, y)
            g = g if g > 0.1 else None                                 # no cover over a road or car surface
            kind_ = MIX[kind][int((y - min(ys)) / 4.5 + (x - min(xs)) / 6.0) % len(MIX[kind])]
            wob = 0.5 + 0.25 * math.sin(1.7 * i + 0.9 * j) + 0.25 * math.sin(0.6 * i - 1.3 * j)   # fixed, 0 to 1
            z[i, j] = (g, PLANT[kind_][2] * (0.65 + 0.45 * wob) if live[i, j] else 0.03, kind_)
    if not any(live.values()):                     # too narrow here for plants: no bare mulch either
        return 0.0
    for q in strips:
        m.quad(mul, *q, (0, 0, 1))
    for i in range(nx):
        for j in range(ny):
            c4 = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if not any(live[c] for c in c4) or any(z[c][0] is None for c in c4):
                continue
            pts = [(min(xs) - s / 2 + a * s, min(ys) - s / 2 + b * s, z[a, b][0] + z[a, b][1]) for a, b in c4]
            mat = kit.mat(PLANT[max((z[c] for c in c4), key=lambda v: v[1])[2]][0])
            for tri in ((pts[0], pts[1], pts[2]), (pts[0], pts[2], pts[3])):
                u = [tri[1][k] - tri[0][k] for k in range(3)]
                v = [tri[2][k] - tri[0][k] for k in range(3)]
                n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                L = math.sqrt(sum(a * a for a in n)) or 1.0
                m.tri(mat, tri, tuple(a / L for a in n), ((0, 0),) * 3)
    return area


def build(kit):
    put = bt.Placer(kit)
    m, hit, green = kit.mesh(), kit.mesh(), kit.mesh()
    for i, (e, n, why) in enumerate(bt.EMERGENCY + MORE_EMERGENCY):
        c = put.put("emergency post", e, n, 0.15, paving=(i == 3), reach=(15.0 if "+/- 15" in why else 3.2))
        if c:
            toward = bt.toward_paving(kit, *c)
            emergency(kit, m, hit, c, bt.ground(kit, *c), 0.0 if toward is None else toward)
    e, n = bt.BOLLARD_MOUTH
    for k in range(4):
        c = put.put("bollard", e, n - 2.1 + 1.4 * k, 0.17, paving=True)
        if c:
            bollard(kit, m, hit, c, bt.ground(kit, *c))
    for e, n in bt.PLANTERS:
        c = put.put("planter", e, n, 0.7, paving=True)
        if c:
            planter(kit, m, hit, c, bt.ground(kit, *c))
    for what, fn, (e, n), r in (("rusty lattice sculpture", rusty, bt.RUSTY, 0.85), ("totem", totem, bt.TOTEM, 1.5),
                                ("coloured sculpture", coloured, bt.COLOURED, 1.8),
                                ("dark sculpture", dark, bt.ANDERSON_DARK, 0.6)):
        c = put.put(what, e, n, r)
        if c:
            fn(kit, m, hit, c, bt.ground(kit, *c))
    centre, spots = bt.TEAL_CIRCLE
    ring = bt.oval(centre, TEAL_R, TEAL_R, 0.0, 24)
    if all(bt.turf(kit, *p) for p in ring):             # the dark rubber circle under them
        kit.prism(green, (0.06, 0.055, 0.05), ring, bt.ground(kit, *centre) - 0.02, bt.ground(kit, *centre) + 0.03)
    for e, n in TEAL_TABLES:
        c = put.put("round table", e, n, 1.0, paving=True)
        if c:
            table(kit, m, hit, c, bt.ground(kit, *c) + 0.03)
    for e, n in spots:
        c = put.put("teal sculpture", e, n, 0.5)
        if c:
            teal(kit, m, hit, c, bt.ground(kit, *c), centre)
    traced = [r for r, _ in WALK_BEDS]                  # an older oval inside a traced bed gives way to it
    built = [bed(kit, green, spec, k) for k, spec in enumerate(bt.BEDS)
             if not any(inside(spec[:2], r) or min(math.dist(spec[:2], p) for p in r) < 2.0 for r in traced)]
    walk_area = [planted(kit, green, r, kind, lambda e, n: bt.turf(kit, e, n)) for r, kind in WALK_BEDS]
    isl_area = [planted(kit, green, pill(box), kind, lambda e, n: bt.ground(kit, e, n) > 0.14) for box, kind in ISLAND_BEDS]
    walls, wall_hit = kit.mesh(), kit.mesh()
    pieces = seat_walls(kit, walls, wall_hit)
    enclosure(kit, walls, wall_hit)
    kit.node("lmk_campus_items_seat_walls", walls, "landmark")
    kit.collider("lmk_campus_items_seat_walls_collision", wall_hit, surface="structure")
    kit.node("lmk_campus_items_things", m, "landmark")
    kit.node("lmk_campus_items_planting", green, "planting")
    kit.collider("lmk_campus_items_collision", hit, surface="furniture")
    put.note("emergency posts, bollards, planters and sculptures")
    photo = "2023 15 cm aerial photo (Indiana GIO, CC0)"
    posts = bt.EMERGENCY + MORE_EMERGENCY
    kit.note("seven red emergency posts: " + "; ".join(f"({e:.0f}, {n:.0f}) {why}" for e, n, why in posts),
             "campus-one-to-one media notes, places 4-19; " + photo, "seen")
    kit.note(f"emergency post: red square post {POST} m by {POST_H} m, stepped head, short camera arm, white EMERGENCY "
             "down two faces; sizes against people in the frames, +/- 20 %; the blue lamp on top is a guess",
             bt.TOUR, "seen")
    kit.note("four round concrete bollards with domed tops across the Woodmar mouth of the paver walk, 0.34 m across, "
             "0.85 m high, 1.4 m apart: they stand on the paving (seen); the exact spots are under trees on the photo",
             bt.TOUR + " (W 7:40); survey note (2011)", "guess")
    kit.note("round cream concrete planters 1.4 m across: six round Lawshe's east sign bed, four on the 169th Street "
             "entrance island; each is a pale disc on the photo, +/- 0.4 m; height 0.55 m is a guess", photo, "measured")
    kit.note("sculptures: where each stands (its pad and shadow), +/- 0.7 m; the totem's height 2.5 to 3 m from its 3 m "
             "shadow and frame W 7:20 against its 3 m pad",
             photo, "measured")
    kit.note("sculptures' heights against people in the frames, +/- 25 %: rusty lattice 3.4 m, coloured 3.4 m, Anderson's "
             "dark piece 2.5 m, Peregrine's five teal pieces 2.3 m", bt.TOUR, "guess")
    kit.note("Peregrine's circle: dark rubber disc 17.6 m across (+/- 0.6), five teal pieces each about 4 m long lying "
             "along a radius, from 4.2 m out to a crest at 8.2 m (their shadows fall outward from there), three round "
             "tables with four seats", photo, "measured")
    kit.note("sculptures' shapes: plain stand-ins of the right size, colour and kind (lattice panel with a slanted top; "
             "carved pole; a twisted stem of small coloured pieces opening into eight tall curved flames, leaning one way "
             "(W 41:30-41:40: one side seen, so the lean's bearing is a guess); stacked dark blocks; teal waves rising "
             "to a curled crest). "
             "Which way each faces is a guess. "
             "They are not copies of the artworks", bt.TOUR, "guess")
    kit.note(f"residence plaza seat walls ({pieces} straight pieces): on every face of the octagon but the north one, "
             "and on each diagonal only the 4.85 m nearest its corners (the middle 6.4 m of each is a way in); the wall "
             "0.40 m thick, its outer face 0.15 m inside the plaza's edge (the ground's site patch), 0.42 m high with a "
             "0.07 m cap 0.04 m proud each side. Where: 2018 lidar returns 0.3 to 0.45 m above the plaza (median "
             "0.35 to 0.40, upper quartile 0.40 to 0.44) on those stretches, 0.15 to 0.6 m inside the edge, and none "
             "on the north face or the diagonals' middles; the photo shows the walls as a light band with its shadow "
             "there, broken where the walks and the south-east pad leave", "2018 lidar (USGS 3DEP); " + photo, "measured")
    kit.note("residence plaza seat walls: cast concrete with a smoother pale cap; thickness 0.40 m and the cap's size",
             "public video of the residences (26 Sep 2023), looked at only; typical seat wall", "guess")
    kit.note("white-walled enclosure of two bays east of Griffin Hall's east drive: where and how big (6.8 by 3.3 m, "
             "turned 40 degrees), +/- 0.5 m; 1.5 m high (2018 lidar returns 1.45 to 1.6 m)", "2018 lidar (USGS 3DEP); "
             + photo, "measured")
    kit.note("what that enclosure is (bins, probably), its gates and white walls", photo + ", looked at", "guess")
    kit.note(f"beds along the walk between the car parks: {sum(1 for a in walk_area if a)} of {len(WALK_BEDS)} built, "
             f"{sum(walk_area):.0f} m2: outlines traced from the dark mulch beside the walk (+/- 0.5 m), drawn smaller "
             "where the simulator's lawn is narrower; level with the lawn, no kerb and no collision (soft plants)",
             photo, "measured")
    kit.note(f"planted end islands of the car park south of Nelson: {sum(1 for a in isl_area if a)} of {len(ISLAND_BEDS)}"
             f" built, {sum(isl_area):.0f} m2 inside the islands' kerbs (the kerb and its collision are the ground's)",
             photo + "; P 0:00 (coneflowers on the island at the lot's north edge)", "measured")
    kit.note("plants: a mass over each bed, in drifts of one kind each: pink coneflower 0.7 m, ornamental grass 0.95 m, "
             "lavender 0.55 m, shrubs 0.8 m (+/- 12 %); which plant goes where follows the frames along the walk "
             "(grasses and coneflowers on mulch, lavender toward 173rd Street), drift by drift a guess",
             "W 35:10-36:50 (18 Jul 2023), looked at only",
             "guess")
    kit.note(f"other planted beds (_between.BEDS): {sum(built)} of {len(built)} built (mulch oval with flowers, clipped "
             f"shrubs or tall grass); {len(bt.BEDS) - len(built)} that lie in a traced bed above give way to it; a bed is "
             "left out when the simulator's ground under it is not lawn", photo + "; W 15:10-15:40, 36:10-36:50", "seen")
