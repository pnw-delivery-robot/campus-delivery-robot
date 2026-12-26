"""The 169th St. Parking Garage: an open parking structure one can see into, with three brick stair towers.

Four parking levels (ground, two covered decks, the roof deck) and a raised ramp up the middle of the roof. Outside,
from the ground up: open bays with black mesh between brick piers, a tan concrete spandrel, the open second level, a
brick beam, silver perforated screens. Heights are the 2018 lidar's and one public photo's (the designer's project
page, looked at, not copied). Inside, the decks are flat plates: the real ramps of the middle bays are not built.
Collision is a closed box and three tower boxes: the cart never drives in. Simulation only.
"""

import io
import math

import numpy as np
from PIL import Image, ImageDraw

LX, LY = 70.3, 86.15  # the truth outline is this rectangle, turned 0.49 degrees
SPANDREL, BEAM, SCREEN = (2.5, 4.2), (5.9, 7.9), (7.9, 11.7)
DECKS = (3.3, 6.5, 9.6)  # deck tops; floor to floor about 3.2 m
RAMP = (18.0, 53.0, 11.7, 86.0)  # the raised middle of the roof: u0, u1, v0 (its high south end), v1
RAMP_TOP = 12.9
# the open stair from the roof deck to the top of the raised middle, in its south-west corner, a switchback in the open air
# (2018 lidar and 2023 aerial; its walls' lines "floor plan, exterior only"). m along u and v:
STAIR = dict(u=(18.02, 19.88, 20.10, 21.95), v=(11.7, 17.70), foot=13.45, far=16.06, wall=0.22, risers=(10, 9), going=0.28)
APRON = 2.0  # m, the slope from the drive (road level) up to the lanes (walk level); its length is chosen
BRICK = "brick_red_brown@0.8,0.66,0.64"
TAN = "precast_cream@1.0,0.9,0.7"
GREEN = "roof_green_seam"
TOWERS = {  # u0, v0, u1, v1, top of wall, roof rise
    "nw": (-0.3, 80.95, 6.9, 87.15, 15.1, 1.45),
    "ne": (63.4, 80.95, 70.6, 87.15, 15.1, 2.0),
    "sw": (0.0, 0.0, 8.6, 12.4, 15.3, 2.3),
}
GUARD, RAIL = 1.07, 0.90  # m over the floor or a flight's nosings (IBC 1013.2, 1012.2)
CAR_RGB = ((0.45, 0.05, 0.04), (0.55, 0.56, 0.58), (0.04, 0.07, 0.2), (0.75, 0.75, 0.73), (0.08, 0.08, 0.09), (0.3, 0.32, 0.34))
# parked cars, chosen: level (0 the ground, 3 the roof deck), row of stalls (the order of `rows`), stall from the south, colour
CARS = [
    (3, 0, 10, 1), (3, 0, 19, 3), (3, 1, 14, 2), (3, 2, 16, 4), (3, 2, 25, 0), (3, 3, 3, 3), (3, 3, 18, 5), (3, 1, 6, 0),
    (0, 0, 22, 4), (0, 0, 20, 3), (0, 0, 15, 0), (0, 1, 23, 1), (0, 1, 21, 5), (0, 1, 18, 3), (0, 1, 12, 2),
    (0, 2, 27, 5), (0, 2, 24, 1), (0, 2, 19, 4), (0, 3, 23, 3), (0, 3, 22, 2), (0, 3, 17, 0), (0, 3, 11, 1),
    (1, 0, 21, 2), (1, 1, 22, 3), (1, 2, 26, 0), (1, 3, 20, 4), (2, 0, 23, 1), (2, 1, 20, 5), (2, 2, 27, 3), (2, 3, 21, 2),
]
# a car's cross-sections, nose to tail: along it, half width, lower and upper edge (m), its cabin's foot on the two in
# the middle; the cabin's roof: along, half width, height; its bumpers' edge: along, height (all chosen)
CAR_BODY = ((2.3, 0.78, 0.30, 0.68), (2.05, 0.88, 0.22, 0.80), (1.0, 0.90, 0.20, 0.92),
            (-1.75, 0.90, 0.20, 0.98), (-2.3, 0.80, 0.32, 0.92))
CAR_ROOF = ((0.25, 0.64, 1.44), (-1.1, 0.64, 1.44))
CAR_BUMPER = ((2.38, 0.50), (-2.38, 0.56))


def lattice_png(px=256, cells=4, line=7) -> bytes:
    """A black diamond lattice on nothing (alpha mask): the mesh grilles of the ground-level bays. Our own drawing."""
    im = Image.new("RGBA", (px, px), (10, 10, 10, 0))
    d = ImageDraw.Draw(im)
    step = px // cells
    for k in range(-cells, 2 * cells + 1):
        d.line([(k * step, 0), (k * step + px, px)], fill=(10, 10, 10, 255), width=line)
        d.line([(k * step, 0), (k * step - px, px)], fill=(10, 10, 10, 255), width=line)
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()


def ribs_png(px=48, ribs=3) -> bytes:
    """Silver screen with horizontal ribs: a light band and a shadow line per rib, one tile = 1 m. Our own drawing."""
    im = Image.new("RGB", (px, px), (188, 192, 194))
    d = ImageDraw.Draw(im)
    step = px // ribs
    for k in range(ribs):
        y = k * step
        d.rectangle([0, y, px, y + 2], fill=(118, 122, 126))
        d.rectangle([0, y + 3, px, y + 4], fill=(214, 217, 219))
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True)
    return b.getvalue()


def roof_stair(kit, m, box, P, zr):
    """The switchback up to the raised middle: a floor and its walls, two solid flights with the landing between them, rails
    and guards. zr(v): the height of the raised middle at v. Returns the hole it leaves in that deck: from u0 to u3 and
    v0 to
    v2, less the top landing from u1 on, south of v1: (u0, u1, v1, u3, v2)."""
    S, t = STAIR, STAIR["wall"]
    (ua, ub, uc, ud), (v0, v1) = S["u"], S["v"]
    lo, (n1, n2), go, conc = DECKS[2], S["risers"], S["going"], "concrete_light"
    va = S["foot"] + (n1 - 1) * go                          # the first flight's top riser; the second one goes up from it
    vt = va - (n2 - 1) * go                                 # and its top riser, at the raised deck
    top = zr(vt)
    rise = (top - lo) / (n1 + n2)
    zl = lo + n1 * rise                                     # the landing
    box(m, conc, RAMP[0], v0, ud + t, v1 + t, lo - 0.3, lo)                       # the floor, over the ramp below
    for k in range(1, n1):                                                       # up to the north, in the west lane
        v = S["foot"] + (k - 1) * go
        box(m, conc, ua, v, ub, v + go, lo, lo + k * rise)
    box(m, conc, ua, va, ud, v1, lo, zl)
    for k in range(1, n2):                                                       # and back south in the east one
        v = va - (k - 1) * go
        box(m, conc, uc, v - go, ud, v, lo, zl + k * rise)
    # under the top landing, which is the deck itself
    box(m, conc, uc, v0, ud + t, vt, lo, top - 0.01)
    # walls: north and east up to a guard over the deck; the west one stands 1.3 m over the roof deck beside the first
    # flight and goes up at the landing; the one between the flights is the second flight's guard
    hi = zr(v1) + GUARD + 0.15
    box(m, conc, ua - t, v1, ud + t, v1 + t, lo, hi)
    box(m, conc, ud, vt, ud + t, v1, lo, hi)
    box(m, conc, ua - t, S["foot"] - 0.2, ua, va, lo, lo + 1.3)
    box(m, conc, ua - t, va, ua, v1, lo, zl + GUARD + 0.1)
    nose = lambda v: min(top, zl + (va - v) / go * rise + rise)  # noqa: E731    the second flight's nosing line
    q = [(v0, lo), (S["far"], lo), (S["far"], nose(S["far"]) + GUARD), (vt, top + GUARD), (v0, top + GUARD)]
    mt = kit.mat(conc)
    for u, sgn in ((ub, -1), (uc, 1)):                       # its two faces, its top and its end
        d = np.subtract(P(u + sgn, 0.0), P(u, 0.0))
        for a, b, c in ((0, 1, 2), (0, 2, 3), (0, 3, 4)):
            pts = [P(u, *q[i]) for i in (a, b, c)]
            m.tri(mt, pts if sgn > 0 else pts[::-1], (d[0], d[1], 0), ((0, 0),) * 3)
    along = np.subtract(P(0.0, 1.0), P(0.0, 0.0))
    for a, b in ((1, 2), (2, 3), (3, 4)):
        e = [P(ub, *q[a]), P(uc, *q[a]), P(uc, *q[b]), P(ub, *q[b])]
        n = np.cross(np.subtract(e[1], e[0]), np.subtract(e[2], e[1]))
        out = (along[0], along[1], 0) if a == 1 else (0, 0, 1)
        if n @ np.array(out, float) < 0:
            e, n = e[::-1], -n
        m.quad(mt, *e, n / np.linalg.norm(n))
    steel, rw, slope = "steel_grey", 0.042, rise / go
    # handrails: on both sides of each flight, 0.3 m on past its top riser and one tread past its foot
    for u in (ua + 0.09, ub - 0.09):
        p = [(S["foot"] - go, lo + RAIL), (S["foot"], lo + rise + RAIL), (va, zl + RAIL), (va + 0.305, zl + RAIL)]
        for a, b in zip(p, p[1:]):
            kit.beam(m, steel, P(u, *a), P(u, *b), rw)
        side = -1 if u < ub - 0.5 else 1
        for v, z in ((S["foot"], lo + rise + RAIL), (va, zl + RAIL)):            # held by the wall beside it
            kit.beam(m, steel, P(u, v, z - 0.02), P(u + side * 0.1, v, z - 0.02), 0.02)
    for u in (uc + 0.09, ud - 0.09):
        p = [(va + go, zl + RAIL), (va, zl + rise + RAIL), (vt, top + RAIL), (vt - 0.305, top + RAIL)]
        for a, b in zip(p, p[1:]):
            kit.beam(m, steel, P(u, *a), P(u, *b), rw)
        side = -1 if u < uc + 0.5 else 1
        for v, z in ((va, zl + rise + RAIL), (vt + 0.05, top - 0.05 * slope + RAIL)):
            kit.beam(m, steel, P(u, v, z - 0.02), P(u + side * 0.1, v, z - 0.02), 0.02)
    # a steel guard on the low west wall where the first flight has climbed past it
    base, n_ = lo + 1.3, 4
    g0 = S["foot"] + (1.3 - GUARD) / slope
    at = [(v, lo + rise + (v - S["foot"]) * slope + GUARD) for v in np.linspace(g0 + 0.15, va - 0.03, n_)]
    for v, z in at:
        kit.beam(m, steel, P(ua - t / 2, v, base), P(ua - t / 2, v, z), 0.04)
    for f in (1.0, 0.66, 0.33):
        a, b = at[0], at[-1]
        kit.beam(m, steel, P(ua - t / 2, a[0], base + f * (a[1] - base)),
                 P(ua - t / 2, b[0], base + f * (b[1] - base)), 0.035)
    return ua - t, uc, vt, ud + t, v1 + t


def build(kit):
    b = kit.building("Parking Garage")
    f = [(p["e"], p["n"]) for p in b["footprint"]]
    sw, se = min(f, key=lambda p: p[0] + p[1]), max(f, key=lambda p: p[0] - p[1])
    a = math.atan2(se[1] - sw[1], se[0] - sw[0])
    yaw = math.degrees(a)
    ex, ey = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
    g = b["ground_u"]

    def P(u, v, z=None):
        x, y = sw[0] + u * ex[0] + v * ey[0], sw[1] + u * ex[1] + v * ey[1]
        return (x, y) if z is None else (x, y, g + z)

    def box(m, mat, u0, v0, u1, v1, z0, z1, faces="all"):
        kit.box(
            m, mat, P((u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2), (abs(u1 - u0), abs(v1 - v0), z1 - z0), yaw, faces=faces
        )

    kit.mats.defs["garage_grille"] = dict(
        tex=None,
        png=lattice_png(),
        rgba=[1, 1, 1, 1],
        metal=0.3,
        rough=0.6,
        tile=None,
        mask=True,
        size="one tile = 1.2 m",
        source="black mesh grille drawn by garage.py",
    )
    kit.mats.defs["garage_screen"] = dict(
        tex=None,
        png=ribs_png(),
        rgba=[1, 1, 1, 1],
        metal=0.6,
        rough=0.4,
        tile=None,
        size="one tile = 1 m, three ribs",
        source="ribbed silver screen drawn by garage.py",
    )
    kit.replaces_building(b)
    m, deck, hit = kit.mesh(), kit.mesh(), kit.mesh()

    def face(p0, p1, n_bays, lanes=(), screens=None, pier=0.38, lights=False):
        """One side of the garage between two towers or corners: bays, piers, bands. p0 -> p1, outside on the right."""
        L = math.dist(p0, p1)
        d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
        n = (d[1], -d[0])

        def strip(mat, s0, s1, z0, z1, t, out=0.0, faces="all"):
            c = ((s0 + s1) / 2, t / 2 - out)  # along, inward
            u, v = p0[0] + c[0] * d[0] - c[1] * n[0], p0[1] + c[0] * d[1] - c[1] * n[1]
            kit.box(
                m,
                mat,
                P(u, v, (z0 + z1) / 2),
                (s1 - s0, t, z1 - z0),
                yaw + math.degrees(math.atan2(d[1], d[0])),
                faces=faces,
            )

        w, ws = L / n_bays, L / (screens or n_bays)
        nw = (n[0] * ex[0] + n[1] * ey[0], n[0] * ex[1] + n[1] * ey[1], 0)
        for i in range(screens or n_bays):  # the silver screens, their posts and top rail
            strip("garage_screen", i * ws + 0.1, (i + 1) * ws - 0.1, SCREEN[0], SCREEN[1], 0.05, out=-0.1)
            strip("steel_silver", i * ws + 0.1, (i + 1) * ws - 0.1, SCREEN[1] - 0.08, SCREEN[1], 0.12, out=-0.06)
            strip("steel_silver", i * ws - 0.1, i * ws + 0.1, SCREEN[0], SCREEN[1] + 0.05, 0.2, out=-0.02)
        strip("steel_silver", L - 0.1, L + 0.1, SCREEN[0], SCREEN[1] + 0.05, 0.2, out=-0.02)
        for i in range(n_bays):
            s0, s1 = i * w, (i + 1) * w
            strip(TAN, s0, s1, *SPANDREL, 0.2)
            strip(BRICK, s0, s1, *BEAM, 0.32)
            if lights:  # round fittings under the deck above the open level, in a row per bay (P 0:45-0:48)
                lamp = kit.mat((0.95, 0.93, 0.82))
                for k in range(3):
                    sk = s0 + w * (k + 0.5) / 3
                    q = (p0[0] + sk * d[0] - 1.0 * n[0], p0[1] + sk * d[1] - 1.0 * n[1])
                    kit.cyl(m, lamp, P(*q, DECKS[1] - 0.3 - 0.16), 0.16, 0.16, 8)
            if i in lanes:
                continue
            strip("concrete_light", s0, s1, -0.32, 0.3, 0.2)    # 2 cm under the deck slab beside it
            q = [(p0[0] + s * d[0] - 0.08 * n[0], p0[1] + s * d[1] - 0.08 * n[1]) for s in (s0, s1)]
            m.quad(
                "garage_grille",
                P(*q[0], 0.3),
                P(*q[1], 0.3),
                P(*q[1], SPANDREL[0]),
                P(*q[0], SPANDREL[0]),
                nw,
                [(0, 0), (w / 1.2, 0), (w / 1.2, 1.83), (0, 1.83)],
            )
        for i in range(n_bays + 1):
            s = min(max(i * w, pier), L - pier)
            strip(BRICK, s - pier, s + pier, -0.3, BEAM[1], 0.5, out=0.14)
            if 0 < i < n_bays and w > 5:  # the column behind the pier, up to the roof deck
                strip("concrete_light", s - 0.3, s + 0.3, 0.0, DECKS[2] - 0.3, 0.6, out=-0.5)

    t = TOWERS
    face((t["ne"][0], LY), (t["nw"][2], LY), 6, lanes=(2, 3), lights=True)  # north, the car lanes in the two middle bays
    face((LX, 0.0), (LX, t["ne"][1]), 26, screens=13, pier=0.3)  # east: narrow bays, a screen over every two
    face((t["sw"][2], 0.0), (LX, 0.0), 7)  # south
    face((0.0, t["nw"][1]), (0.0, t["sw"][3]), 22, screens=11, pier=0.3)  # west

    # decks: the side bays are flat plates; the two middle bays ramp up one level from north to south on every level
    u0, u1, v0, v1 = RAMP
    levels = (0.0, *DECKS)

    def plate(pts, top):
        kit.slab(deck, "concrete_light", [P(*q) for q in pts], g + top - 0.3, g + top, soffit="concrete_grey")

    def ramp(lo, hi):
        """The middle bays from lo at the north end (v1) to hi at the south end (v0), 0.3 m thick, guard walls."""
        k = (hi - lo) / (v1 - v0)
        sl = np.array([0, k, 1.0]) / math.hypot(k, 1.0)
        up = (ey[0] * sl[1], ey[1] * sl[1], sl[2])
        for dz, mat, n in ((0.0, "concrete_light", up), (-0.3, "concrete_grey", tuple(-c for c in up))):
            q = [P(u0, v0, hi + dz), P(u1, v0, hi + dz), P(u1, v1, lo + dz), P(u0, v1, lo + dz)]
            deck.quad(kit.mat(mat), *(q if dz == 0 else q[::-1]), n)
        for u, sgn in ((u0, -1), (u1, 1)):
            q = [P(u, v0, hi - 0.3), P(u, v1, lo - 0.3), P(u, v1, lo), P(u, v0, hi)]
            deck.quad(kit.mat("concrete_grey"), *(q if sgn > 0 else q[::-1]), (sgn * ex[0], sgn * ex[1], 0))
            kit.beam(deck, "concrete_light", P(u, v0 + 6, hi - 6 * k + 0.5), P(u, v1 - 6, lo + 6 * k + 0.5), 0.2, 1.0)

    for top in DECKS:
        # the decks stop at the stair towers' walls: the towers are hollow, nothing runs across a stair shaft
        (swu, swv), (nwu, nwv), (neu, nev) = t["sw"][2:4], (t["nw"][2], t["nw"][1]), t["ne"][:2]
        plate([(swu, 0.3), (u0, 0.3), (u0, LY - 0.3), (nwu, LY - 0.3), (nwu, nwv), (0.3, nwv), (0.3, swv), (swu, swv)], top)
        plate([(u1, 0.3), (LX - 0.3, 0.3), (LX - 0.3, nev), (neu, nev), (neu, LY - 0.3), (u1, LY - 0.3)], top)
        plate([(u0, 0.3), (u1, 0.3), (u1, v0), (u0, v0)], top)
    for lo, hi in zip(levels, levels[1:]):
        ramp(lo, hi)
    for u in (RAMP[0], RAMP[1]):
        for k in range(1, 13):
            v = 80.95 * k / 13
            box(deck, "concrete_light", u - 0.3, v - 0.3, u + 0.3, v + 0.3, 0.0, DECKS[2] - 0.3)
    zr = lambda v: DECKS[2] + (RAMP_TOP - DECKS[2]) * (v1 - v) / (v1 - v0)  # noqa: E731
    slope = np.array([0, (RAMP_TOP - DECKS[2]) / (v1 - v0), 1.0])
    slope /= np.linalg.norm(slope)
    nrm = np.array([ey[0] * slope[1], ey[1] * slope[1], slope[2]])
    h0, hu, hv, h1, hn = roof_stair(kit, deck, box, P, zr)
    for ua, ub, va, vb in ((u0, u1, hn, v1), (h1, u1, v0, hn), (hu, h1, v0, hv)):     # the raised middle round the stair
        deck.quad(
            kit.mat("concrete_light"),
            *(P(u, v, zr(v)) for u, v in ((ua, va), (ub, va), (ub, vb), (ua, vb))),
            nrm,
            [((u - u0) / 2, (v - v0) / 2) for u, v in ((ua, va), (ub, va), (ub, vb), (ua, vb))],
        )
    for u, s, va in ((u0, -1, hn), (u1, 1, v0)):  # the dark under the ramp, and its guard walls
        tri = (P(u, va, DECKS[2]), P(u, v1, DECKS[2]), P(u, va, zr(va) - 0.3))
        deck.tri(kit.mat("deck_shadow"), tri, (s * ex[0], s * ex[1], 0), ((0, 0),) * 3)
        kit.beam(deck, "concrete_light", P(u, va, zr(va) + 0.4), P(u, v1 - 6, zr(v1 - 6) + 0.4), 0.22, 1.4)
    deck.quad(
        kit.mat("deck_shadow"),
        P(h1, v0, DECKS[2]),
        P(u1, v0, DECKS[2]),
        P(u1, v0, RAMP_TOP - 0.3),
        P(h1, v0, RAMP_TOP - 0.3),
        (-ey[0], -ey[1], 0),
    )
    # the stair's south wall goes down to the deck
    box(deck, "concrete_light", h0, v0 - 0.22, h1, v0, DECKS[2], RAMP_TOP + 1.1)
    box(deck, "concrete_light", h1, v0 - 0.22, u1 + 0.11, v0, RAMP_TOP - 0.3, RAMP_TOP + 1.1)

    # roof deck paint: stalls 2.7 m wide beside four aisles (the 2023 aerial shows the four rows of arrows), and lamp poles
    white = kit.mat((0.8, 0.8, 0.78))
    rows = [
        (0.7, 5.9, 14, 79, None),
        (12.0, 17.6, 14, 79, None),
        (LX - 5.9, LX - 0.7, 2, 79, None),
        (LX - 17.6, LX - 12.0, 14, 79, None),
        (u0 + 0.5, u0 + 5.7, STAIR["v"][1] + 1.0, v1 - 8, zr),
        (u1 - 5.7, u1 - 0.5, v0 + 2, v1 - 8, zr),
        (30.0, 41.0, v0 + 8, v1 - 14, zr),
    ]
    # the levels below: the same four rows, under the decks (the first level is what one sees through the car lanes)
    stalls = [(ua, ub, va, vb, zf, DECKS[2]) for ua, ub, va, vb, zf in rows]
    stalls += [(ua, ub, va, vb, None, top) for top in levels[:3] for ua, ub, va, vb, _ in rows[:4]]
    # and the ramps between them, as the raised middle is on the roof
    slopes = [lambda v, lo=lo, hi=hi: lo + (hi - lo) * (v1 - v) / (v1 - v0) for lo, hi in zip(levels, levels[1:])]
    stalls += [(ua, ub, va, vb, zf, None) for zf in slopes for ua, ub, va, vb, _ in rows[4:]]
    for ua, ub, va, vb, zf, top in stalls:
        for k in range(int((vb - va) / 2.7) + 1):
            v = va + 2.7 * k
            z = (zf(v) if zf else top) + 0.012
            deck.quad(white, P(ua, v - 0.06, z), P(ub, v - 0.06, z), P(ub, v + 0.06, z), P(ua, v + 0.06, z), (0, 0, 1))
    lane_w, lane_e = (rows[4][1] + rows[6][0]) / 2, (rows[5][0] + rows[6][1]) / 2     # up on the west side, down on the east
    for zf in slopes:
        for ue, way in ((lane_w, -1), (lane_e, 1)):
            for v in (24.0, 44.0, 64.0):
                q = [(-0.09, -1.2), (0.09, -1.2), (0.09, 0.3), (-0.09, 0.3)]
                deck.quad(white, *(P(ue + way * a, v + way * c, zf(v + way * c) + 0.015) for a, c in q), (0, 0, 1))
                deck.tri(white, tuple(P(ue + way * a, v + way * c, zf(v + way * c) + 0.015) for a, c in ((-0.35, 0.3), (0.35, 0.3), (0, 1.2))),
                         (0, 0, 1), ((0, 0),) * 3)
    for top in levels[:3]:                                     # their aisles' arrows, and tubes of light under the deck above
        for ue, way in (((5.9 + 12.0) / 2, 1), (LX - (5.9 + 12.0) / 2, -1)):
            for v in (24.0, 44.0, 64.0):
                z = top + 0.012
                q = [(-0.09, -1.2), (0.09, -1.2), (0.09, 0.3), (-0.09, 0.3)]
                deck.quad(white, *(P(ue + way * a, v + way * c, z) for a, c in q), (0, 0, 1))
                deck.tri(white, tuple(P(ue + way * a, v + way * c, z) for a, c in ((-0.35, 0.3), (0.35, 0.3), (0, 1.2))),
                         (0, 0, 1), ((0, 0),) * 3)
        above = levels[levels.index(top) + 1] - 0.3
        for u in (3.3, 14.8, LX - 14.8, LX - 3.3):
            for v in range(18, 79, 10):
                box(deck, kit.mat((0.95, 0.93, 0.82)), u - 0.08, v - 0.6, u + 0.08, v + 0.6, above - 0.09, above)
    for u in (u0 - 0.5, u1 + 0.5):
        for v in (22.0, 46.0, 70.0):
            kit.cyl(deck, "steel_grey", P(u, v, DECKS[2]), 0.09, 7.5, 8)
            box(deck, "steel_grey", u - 0.9, v - 0.15, u + 0.9, v + 0.15, DECKS[2] + 7.4, DECKS[2] + 7.55)

    def car(rgb, u, v, z, way, along="u"):
        """A parked car of flat faces, nose towards `way` along u (or v), its wheels on z(offset along it)."""
        def at(a, w, h):
            a, w = a * way, w * way
            return P(u + a, v + w, z(a) + h) if along == "u" else P(u - w, v + a, z(a) + h)

        def put(mat, *q):                                      # a face looking away from the car's middle
            loc = np.array(q, float)
            n = np.cross(loc[1] - loc[0], loc[2] - loc[0])
            if n @ (loc.mean(0) - (0, 0, 0.6)) < 0:
                q = q[::-1]
            q = [np.array(at(*x)) for x in q]
            n = np.cross(q[1] - q[0], q[2] - q[0])
            n = n / np.linalg.norm(n)
            if len(q) == 3:
                deck.tri(mat, tuple(q), n, ((0, 0),) * 3)
            else:
                deck.quad(mat, *q, n)

        def on(q, s, t, out):
            """A point of the face q (four corners round it), s across and t up it, `out` proud of it."""
            q = np.array(q, float)
            n = np.cross(q[1] - q[0], q[3] - q[0])
            n *= (1 if n @ (q.mean(0) - (0, 0, 0.6)) > 0 else -1) / np.linalg.norm(n)
            return tuple((1 - t) * ((1 - s) * q[0] + s * q[1]) + t * ((1 - s) * q[3] + s * q[2]) + out * n)
        # (the windows as dark as the tyres: glass_dark turns see-through with the interiors, and a car is an empty shell)
        paint, black = kit.mat(rgb), kit.mat((0.08, 0.08, 0.09))
        for k, ((a, w, lo, hi), (a2, w2, lo2, hi2)) in enumerate(zip(CAR_BODY, CAR_BODY[1:])):
            if k != 2:                                         # (the cabin stands on the third)
                put(paint, (a, w, hi), (a2, w2, hi2), (a2, -w2, hi2), (a, -w, hi))
            for s in (1, -1):
                put(paint, (a, s * w, lo), (a2, s * w2, lo2), (a2, s * w2, hi2), (a, s * w, hi))
        for (a, w, lo, hi), (ab, hb), lens in ((CAR_BODY[0], CAR_BUMPER[0], "lamp_glass"),
                                           (CAR_BODY[-1], CAR_BUMPER[1], "emergency_red")):
            end = [(ab, -w, hb), (ab, w, hb), (a, w, hi), (a, -w, hi)]
            put(paint, *end)                                   # nose or tail, the bumper under it, its two ends, two lamps
            put(black, (a, -w, lo), (a, w, lo), (ab, w, hb), (ab, -w, hb))
            for s in (1, -1):
                put(black, (a, s * w, lo), (ab, s * w, hb), (a, s * w, hi))
            for s0, s1 in ((0.03, 0.25), (0.75, 0.97)):
                put(kit.mat(lens), *(on(end, s, t, 0.006) for s, t in ((s0, 0.25), (s1, 0.25), (s1, 0.85), (s0, 0.85))))
        (af, wf, _, hf), (ar, wr, _, hr) = CAR_BODY[2:4]
        (a1, w1, h1_), (a2, w2, h2_) = CAR_ROOF
        put(paint, (a1, w1, h1_), (a2, w2, h2_), (a2, -w2, h2_), (a1, -w1, h1_))
        put(black, (af, wf, hf), (a1, w1, h1_), (a1, -w1, h1_), (af, -wf, hf))
        put(black, (ar, wr, hr), (a2, w2, h2_), (a2, -w2, h2_), (ar, -wr, hr))
        for s in (1, -1):
            side = [(af, s * wf, hf), (ar, s * wr, hr), (a2, s * w2, h2_), (a1, s * w1, h1_)]
            put(paint, *side)          # its windows in one, the pillars and the roof's edge round them
            put(black, *(on(side, p, q, 0.006) for p, q in ((0.07, 0.06), (0.95, 0.06), (0.92, 0.88), (0.06, 0.88))))
            for c in (1.42, -1.42):                            # a wheel: a flat octagon a little proud of the body
                o = [(c + 0.32 * math.cos(math.radians(45 * i + 22.5)), s * 0.925,
                      0.30 + 0.32 * math.sin(math.radians(45 * i + 22.5))) for i in range(8)]
                for i in ((0, 1, 2, 3), (0, 3, 4, 7), (4, 5, 6, 7)):
                    put(black, *[o[k] for k in i])

    for lv, row, k, c in CARS:
        ua, ub, va, _, _ = rows[row]
        car(CAR_RGB[c], (ua + ub) / 2, va + 2.7 * (k + 0.5), lambda a, lv=lv: levels[lv], 1 if (lv + row + k) % 3 else -1)
    fall = DECKS[0] / (v1 - v0)
    for u, v, c in ((lane_w, 77.0, 5), (lane_e, 70.0, 1)):         # and two driving on the first ramp, seen through the lanes
        car(CAR_RGB[c], u, v, lambda a, v=v: fall * (v1 - v - (a if u < 35 else -a)), 1 if u < 35 else -1, along="v")

    # the car lanes of the north face: yellow kerb islands, posts, clearance bars, the way-out arm, the name board
    w = (t["ne"][0] - t["nw"][2]) / 6
    yellow, mid = kit.mat((0.75, 0.55, 0.03)), t["nw"][2] + 3 * w
    # the drive outside is at road level (since 23 Dec), the garage's floor at walk level: a short apron up to the lanes,
    # and what stands on the drive reaches down to it
    low = -g
    ends = [(mid - w, 0.0), (mid + w, 0.0), (mid + w, APRON), (mid - w, APRON)]
    q = [P(u, LY + v, low * v / APRON) for u, v in ends]
    for mm in (m, hit):
        mm.quad(kit.mat("concrete_light"), *q, np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[1])) / (2 * w * APRON))
    for u in (mid - w * 0.5, mid + w * 0.5):
        box(m, yellow, u - 0.45, LY - 4.0, u + 0.45, LY + 0.4, low, 0.2)
        kit.cyl(m, yellow, P(u, LY + 0.1, 0.2), 0.09, 0.95, 10)
    for u in (mid - w, mid, mid + w):
        for s in (-0.6, 0.6):
            kit.cyl(m, yellow, P(u + s, LY + 0.45, low), 0.09, 1.1 - low, 10)
    for u in (mid - w * 0.75, mid + w * 0.25, mid + w * 0.75):
        box(m, yellow, u - 1.6, LY - 0.35, u + 1.6, LY - 0.25, 2.5 - 0.42, 2.5 - 0.28)
        for s in (-1.4, 1.4):                                  # on two chains off the band over the lane
            kit.beam(m, "steel_dark", P(u + s, LY - 0.3, 2.21), P(u + s, LY - 0.19, SPANDREL[0] + 0.02), 0.03)
    box(m, "steel_grey", mid - w * 0.5 - 0.2, LY - 1.6, mid - w * 0.5 + 0.2, LY - 1.2, 0.2, 1.3)
    box(m, kit.mat((0.8, 0.8, 0.78)), mid - w * 0.5 - 3.2, LY - 1.45, mid - w * 0.5 - 0.2, LY - 1.35, 0.95, 1.05)
    kit.sign(
        m,
        "169TH STREET\nPARKING\nGARAGE",
        P(mid + 1.0, LY + 0.15),
        P(mid - 1.0, LY + 0.15),
        g + 6.25,
        g + 7.6,
        rgb=(0.05, 0.04, 0.03),
        back=(0.62, 0.55, 0.38),
        px_per_m=160,
    )

    # the banks the garage stands on (2018 lidar: its floor is 0.6 to 0.9 m above the walks round it): mulch along the
    # north face between the towers and the lanes, grass along the east and west faces; low concrete walls at the ends
    def poly(ms, mat, pts, out=(0, 0, 1)):
        """A flat face, turned so that its normal points along `out`."""
        a, b, c = (np.array(p, float) for p in pts[:3])
        n = np.cross(b - a, c - a)
        if n @ np.array(out, float) < 0:
            pts, n = pts[::-1], -n
        for mm in ms:
            if len(pts) == 4:
                mm.quad(kit.mat(mat), *pts, n / np.linalg.norm(n))
            else:
                mm.tri(kit.mat(mat), pts, n / np.linalg.norm(n), ((0, 0),) * 3)

    def across(u0_, v0_, u1_, v1_, h, t=0.25):
        """A low concrete wall from the face (u0_, v0_; h + 0.15 high) to a bank's foot (u1_, v1_; 0.15 high)."""
        ends = [np.array(P(u0_, v0_)), np.array(P(u1_, v1_))]
        d = (ends[1] - ends[0]) / np.linalg.norm(ends[1] - ends[0])
        side, tops = np.array((-d[1], d[0])), (g + h + 0.15, g + 0.15)
        for sgn in (-1, 1):
            o = sgn * side * t / 2
            q = [(*(ends[0] + o), g - 0.1), (*(ends[1] + o), g - 0.1), (*(ends[1] + o), tops[1]), (*(ends[0] + o), tops[0])]
            poly((m,), "concrete_light", q, (*(sgn * side), 0))
        q = [(*(ends[k] + sgn * side * t / 2), tops[k]) for k, sgn in ((0, -1), (1, -1), (1, 1), (0, 1))]
        poly((m,), "concrete_light", q)

    nb, hb = 3.0, 0.75
    for ua, ub in ((t["nw"][2], mid - w), (mid + w, t["ne"][0])):
        poly((m, hit), "mulch", [P(ua, LY, hb), P(ua, LY + nb, 0.0), P(ub, LY + nb, 0.0), P(ub, LY, hb)])
        for u in (ua, ub):
            across(u, LY, u, LY + nb, hb)
    lawn = (0.075, 0.15, 0.04)

    def side_bank(uf, sgn, va, vb, depth, h, wall_north):
        """A grass bank along a long face at u = uf, out to uf + sgn * depth; it runs out at its ends, or meets a wall."""
        uo, hip = uf + sgn * depth, depth
        vn = vb if wall_north else vb - hip
        poly((m, hit), lawn, [P(uf, va + hip, h), P(uo, va + hip, 0.0), P(uo, vn, 0.0), P(uf, vn, h)])
        poly((m, hit), lawn, [P(uf, va + hip, h), P(uo, va + hip, 0.0), P(uf, va, 0.0)])
        if wall_north:
            across(uf, vb + 0.12, uo, vb + 0.12, h)
        else:
            poly((m, hit), lawn, [P(uf, vn, h), P(uo, vn, 0.0), P(uf, vb, 0.0)])

    side_bank(LX, 1, 0.0, t["ne"][1], 5.0, 0.8, True)  # east: a gentle bank to the walk, a wall at the tower
    side_bank(0.0, -1, t["sw"][3], t["nw"][1], 3.5, 0.6, False)  # west

    # stair towers: brick, paired windows on four levels, pale sill bands, green hipped roofs
    win = dict(frame="frame_dark", cols=2, rows=2, recess=0.1, sill="stone_pale")
    levels = (1.3, 5.1, 8.6, 12.1)  # sills; the windows are 1.95 m high
    for name, (ua, va, ub, vb, top, rise) in t.items():
        ring = [P(ua, va), P(ub, va), P(ub, vb), P(ua, vb)]
        wu, wv = ub - ua, vb - va
        edges = {}
        outer = {"nw": 2, "ne": 2, "sw": 0}[name]  # the face with the paired windows: north, north, south
        side = {"nw": 3, "ne": 1, "sw": 3}[name]  # the face to the street beside it
        back = {"nw": 0, "ne": 0, "sw": 1}[name]  # the face to the roof deck
        L = wu
        ops = []
        for i, z in enumerate(levels):
            for c in (0.34, 0.69):
                if i == 0 and (c > 0.5) == (name != "nw"):  # the glass door: where the floor plan has it (exterior only)
                    ops.append(
                        dict(
                            s0=L * c - 0.95,
                            s1=L * c + 0.95,
                            z0=g,
                            z1=g + 3.25,
                            fill="door",
                            door="glass_dark",
                            frame="frame_dark",
                            cols=2,
                            rows=2,
                            recess=0.1,
                        )
                    )
                else:
                    ops.append(dict(s0=L * c - 0.95, s1=L * c + 0.95, z0=g + z, z1=g + z + 1.95, **win))
        edges[outer] = dict(openings=ops)
        Ls = wv
        if name == "sw":  # the tall glass wall of the south-west tower's west face
            edges[side] = dict(
                openings=[
                    dict(
                        s0=Ls / 2 - 1.7,
                        s1=Ls / 2 + 1.7,
                        z0=g + 0.4,
                        z1=g + 14.3,
                        frame="frame_dark",
                        cols=3,
                        rows=8,
                        recess=0.1,
                    )
                ]
            )
        else:
            edges[side] = dict(
                openings=[
                    dict(
                        s0=Ls / 2 - 0.38,
                        s1=Ls / 2 + 0.38,
                        z0=g + z,
                        z1=g + z + 1.95,
                        frame="frame_dark",
                        rows=2,
                        recess=0.1,
                        sill="stone_pale",
                    )
                    for z in levels
                ]
            )
        Lb = wu if back in (0, 2) else wv  # glass back above the roof deck, with a door
        edges[back] = dict(
            openings=[
                dict(
                    s0=1.0,
                    s1=Lb - 1.0,
                    z0=g + DECKS[2] + 0.5,
                    z1=g + DECKS[2] + 4.2,
                    frame="frame_dark",
                    cols=max(3, int(Lb / 1.5)),
                    rows=2,
                    recess=0.1,
                )
            ]
        )
        bands = [(g + top - 0.25, g + top, "frame_dark")]
        # into m itself: a door's frame and the light over it are added to the mesh at the end (kit._make_door)
        kit.shell(m, None, ring, g - 0.3, g + top, BRICK, edges=edges, coping=None, zones=bands, roof="roof_membrane_dark")
        kit.hip_roof(
            m, GREEN, P((ua + ub) / 2, (va + vb) / 2), (wu, wv), yaw, g + top, rise, overhang=0.6, fascia=0.3, soffit=GREEN
        )
        kit.prism(hit, "steel_grey", ring, g - 0.3, g + top + rise)
    kit.sign(
        m,
        "ELEVATOR",
        P(t["sw"][2] + 0.01, 11.4),
        P(t["sw"][2] + 0.01, 12.35),
        g + DECKS[2] + 1.9,
        g + DECKS[2] + 2.2,
        back=(0.85, 0.85, 0.83),
        px_per_m=200,
    )

    kit.node("lmk_garage_frame", m, "building", building_id=b["id"])
    kit.node("lmk_garage_decks", deck, "building", building_id=b["id"])
    # the body's collision box, like the decks, stops at the towers' walls (they have boxes of their own)
    (swu, swv), (nwu, nwv), (neu, nev) = t["sw"][2:4], (t["nw"][2], t["nw"][1]), t["ne"][:2]
    body = [(swu, 0), (LX, 0), (LX, nev), (neu, nev), (neu, LY), (nwu, LY), (nwu, nwv), (0, nwv), (0, swv), (swu, swv)]
    kit.prism(hit, "steel_grey", [P(*q) for q in body], g - 0.3, g + SCREEN[1])
    kit.open_air([P(*q) for q in body])     # open decks: the towers' walls towards them stay
    kit.collider("lmk_garage_collision", hit, building_id=b["id"])

    kit.note(
        "outline 70.3 x 86.15 m; roof deck 9.6 m; raised middle ramp 9.6 m at the north to 12.9 m at the "
        "south; towers: walls 15.1 to "
        "15.3 m, roof tops 16.6, 17.4 and 17.9 m; the north towers stand 1 m in front of the face",
        "2018 lidar (USGS 3DEP), truth outline, 2023 aerial (Indiana GIO, CC0)",
        "measured",
    )
    kit.note(
        "bands: tan spandrel 2.5 to 4.2 m, brick beam 5.9 to 7.9 m, silver screens 7.9 to 11.7 m; six bays "
        "between the north towers, car "
        "lanes in the two middle ones, name board on the middle pier; paired tower windows on four levels; "
        "green hipped roofs; the screens ribbed across; a mulch bank with low concrete end walls in front of the "
        "north face, a grass bank along the east face",
        "wginc.com project photo and PNW parking video frames (looked at only), scaled by the lidar's tower height",
        "seen",
    )
    kit.note(
        "decks at 3.3 and 6.5 m (four levels and a part fifth; 874 spaces stated by the designer); bays 6.23 "
        "m on the long sides",
        "floor plan, exterior only (sheet count, pier spacing); wginc.com (spaces)",
        "stated",
    )
    kit.note(
        "the open stair in the raised middle's south-west corner: a switchback in a concrete box 4.4 x 6.4 m, up from "
        "the roof "
        "deck at its south-west corner, a landing at the north end, out to the east at the top; the raised middle's "
        "south end "
        "at 11.7 m from the south face",
        "2018 lidar (USGS 3DEP): the steps, the landing about 1.8 m up, the walls' tops; seen on the 2023 aerial "
        "(Indiana GIO, "
        "CC0); the walls' lines: floor plan, exterior only",
        "measured",
    )
    kit.note(
        "that stair's 19 risers of 0.17 m on 0.28 m treads, solid flights, 1.07 m guards, 0.90 m handrails",
        "chosen (IBC 2012 1009, 1012, 1013)",
        "guess",
    )
    kit.note(
        "the three stair towers are hollow: the decks stop at their walls",
        "chosen",
        "guess",
    )
    kit.note(
        "banks: 0.75 m high and 3 m deep on the north, 0.8 m over 5 m on the east, 0.6 m over 3.5 m on the west "
        "(the garage floor above the walks round it); the middle bays ramp one level up from north to south on every "
        "level, as the roof's raised middle does",
        "2018 lidar (USGS 3DEP) ground and roof",
        "measured",
    )
    kit.note(
        "the three towers' ground-floor glass doors: the north-west one on the tower's east half, the north-east one "
        "on its west half, the south-west one on its east half (where the walks meet the north face, too)",
        "floor plan, exterior only (door swings on the outer wall); 2023 aerial (walks)",
        "measured",
    )
    kit.note(
        "round light fittings under the deck above the open second level, three a bay on the north face; size and "
        "place chosen (the south front is a mesh-grilled ground storey with no plate on the 2024 Street View)",
        "P 0:45-0:48 walking-tour frames, looked at only",
        "seen",
    )
    kit.note(
        "bays of the south face (7), which tower face is glazed to the deck, the west glass wall's place, "
        "kerb islands and arm, stall "
        "lines, lamp poles, the parked cars, the arrows and light tubes of the levels under the roof; rib spacing (three a metre) and the guard walls of the ramps; that "
        "the west bank has no end walls",
        "chosen",
        "guess",
    )
