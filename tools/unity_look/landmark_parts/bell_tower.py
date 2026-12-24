"""The bell tower: ten steel I-beams in two spirals on a round pad, a crossbeam, a diamond cage and one bell.

Sizes: fitted together from three public photos and the pad's diameter on the 2023 aerial, checked on a fourth
photo (tops within 0.08 m); docs/reports/2026-12-16-campus-one-to-one/. Photos were looked at, never copied.
"""
import math

import numpy as np

PAD = (-84.6, -65.1)                     # centre on worlds_src/indiana/route_ortho_2023_15cm.jpg, +/- 0.2 m
PAD_R = 8.35 / 2
RING = 2.95
HEIGHTS = (12.2, 7.4, 5.6, 4.1, 2.45)    # +/- 0.3, 0.2, 0.15, 0.1, 0.1 m
FIRST, STEP = 181.5, 24.0                # bearing of the first beam of spiral A, then every 24 degrees
DEPTH, FLANGE, T = 0.44, 0.30, 0.02
TOP = HEIGHTS[0]
STEEL = (0.392, 0.402, 0.412)            # satin silver-grey, sRGB about (168, 170, 172)
BELL = (0.089, 0.065, 0.051)             # bronze-brown, sRGB about (84, 72, 64)


def beams():
    for k, turn in enumerate((0.0, 180.0)):
        for i, h in enumerate(HEIGHTS):
            b = math.radians(FIRST + STEP * i + turn)
            yield "AB"[k] + str(i + 1), b, h, (PAD[0] + RING * math.sin(b), PAD[1] + RING * math.cos(b))


def bend(path, r, seg=6):
    """A polyline with its inner corners rounded to radius r."""
    path = [np.array(p, float) for p in path]
    out = [path[0]]
    for a, b, c in zip(path, path[1:], path[2:]):
        u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b)
        half = math.acos(float(np.clip(u @ v, -1, 1))) / 2
        t = r / math.tan(half)
        centre = b + (u + v) / np.linalg.norm(u + v) * (r / math.sin(half))
        p0, p1 = b + u * t - centre, b + v * t - centre
        ang = math.acos(float(np.clip(p0 @ p1 / r ** 2, -1, 1)))
        for k in range(seg + 1):
            f = k / seg
            out.append(centre + (math.sin((1 - f) * ang) * p0 + math.sin(f * ang) * p1) / math.sin(ang))
    return out + [path[-1]]


def build(kit):
    g = kit.ground(*PAD)
    steel = "bell_tower_steel"
    kit.mats.defs[steel] = dict(tex=None, rgba=[*STEEL, 1.0], metal=0.55, rough=0.42, tile=None, size="",
                                source="flat PBR colour: satin silver-grey paint on steel")
    bronze = "bell_tower_bell"
    kit.mats.defs[bronze] = dict(tex=None, rgba=[*BELL, 1.0], metal=0.6, rough=0.45, tile=None, size="",
                                 source="flat PBR colour: bronze-brown bell")
    m, hit = kit.mesh(), kit.mesh()
    tall = {}
    for name, b, h, (x, y) in beams():
        tangent, radial = (math.cos(b), -math.sin(b), 0.0), (math.sin(b), math.cos(b), 0.0)
        kit.beam(m, steel, (x, y, g + 0.04), (x, y, g + h), FLANGE, DEPTH, "I", up=tangent, tw=T, tf=T)
        kit.box(hit, "steel_grey", (x, y, g + h / 2), (DEPTH, FLANGE, h), -math.degrees(b))
        kit.cyl(m, steel, (x, y, g), 0.63 / 2, 0.04, 24)
        lamp_r = 0.16 if name[1] == "1" else 0.12
        lx, ly = PAD[0] + 2.5 * math.sin(b), PAD[1] + 2.5 * math.cos(b)
        kit.cyl(m, "steel_silver", (lx, ly, g), lamp_r, 0.012, 18)
        kit.cyl(m, "lamp_glass", (lx, ly, g + 0.012), lamp_r - 0.03, 0.006, 18)
        if name[1] == "1":
            tall[name] = (x, y)
            o = FLANGE / 2 - 0.01                          # the outer channel is closed by a flat plate, full height
            R = np.stack([np.array(tangent), np.array(radial), np.array((0, 0, 1.0))], axis=1)
            kit.box(m, steel, (x + o * radial[0], y + o * radial[1], g + h / 2 + 0.02), (DEPTH - 2 * T, 0.012, h - 0.04), R=R)
            kit.lathe(m, "steel_dark", (x, y, g + h), [(0.0, 0.0), (0.05, 0.0), (0.05, 0.06), (0.10, 0.12), (0.10, 0.18), (0.0, 0.25)], 14)
        if name == "A1":                                   # the curved access cover at the foot of the south beam
            ring = [(x + u * tangent[0] + w * radial[0], y + u * tangent[1] + w * radial[1])
                    for u, w in [(0.16 * math.cos(t), FLANGE / 2 + 0.11 * math.sin(t)) for t in np.linspace(0, math.pi, 9)]]
            kit.prism(m, steel, ring, g + 0.04, g + 0.74)
    a, b = np.array(tall["A1"]), np.array(tall["B1"])
    d = (b - a) / np.linalg.norm(b - a)
    z = g + TOP - 0.16
    p0, p1 = (*(a + d * DEPTH * 0.05), z), (*(b - d * DEPTH * 0.05), z)
    kit.beam(m, steel, p0, p1, 0.30, 0.32)
    kit.beam(hit, "steel_grey", p0, p1, 0.30, 0.32)
    c = (a + b) / 2
    yaw = math.atan2(d[1], d[0])
    for q in range(4):                                     # the diamond cage: four bent square tubes
        u = np.array([math.cos(yaw + q * math.pi / 2), math.sin(yaw + q * math.pi / 2)])
        pts = bend([(*(c + r * u), g + zz) for r, zz in ((0.14, TOP + 0.02), (1.7, 13.9), (0.55, 15.2))], 0.35)
        side = (-u[1], u[0], 0.0)
        for s, t in zip(pts, pts[1:]):
            e = (t - s) / np.linalg.norm(t - s) * 0.02     # overlap at the bend, no gap
            kit.beam(m, steel, s - e, t + e, 0.10, 0.10, up=np.cross(side, t - s))
    half = 0.93 / math.sqrt(2)                             # the cap's corners stand over the four tubes
    ring = [tuple(c + half * np.array([math.cos(yaw + q * math.pi / 2), math.sin(yaw + q * math.pi / 2)])) for q in range(4)]
    kit.prism(m, steel, ring, g + 15.18, g + 15.22)
    for i in range(4):
        kit._slope(m, steel, [(*ring[i], g + 15.22), (*ring[(i + 1) % 4], g + 15.22), (*c, g + 15.6), (*c, g + 15.6)])
    kit.node("lmk_bell_tower_steel", m, "bell_tower")
    kit.collider("lmk_bell_tower_collision", hit)

    bell = kit.mesh()
    kit.lathe(bell, bronze, (*c, g), [(0.0, 14.85), (0.10, 14.85), (0.20, 14.82), (0.275, 14.72), (0.30, 14.55), (0.325, 14.35),
                                      (0.37, 14.20), (0.43, 14.10), (0.475, 14.05), (0.455, 14.05), (0.36, 14.16), (0.29, 14.35),
                                      (0.26, 14.60), (0.0, 14.76)][::-1], 28)
    kit.cyl(bell, steel, (*c, g + 14.84), 0.03, 0.40, 10)
    kit.lathe(bell, "steel_dark", (*c, g), [(0.0, 14.0), (0.05, 14.02), (0.06, 14.08), (0.015, 14.15), (0.015, 14.7), (0.0, 14.7)], 12)
    kit.node("lmk_bell_tower_bell", bell, "bell", static=False, pivot=(*c, g + 15.15))
    kit.motion("lmk_bell_tower_bell", "swing", (-d[1], d[0], 0.0), 9.0, 2.2, "rings on the hour; amplitude and period chosen")

    logo = kit.mesh()                                      # flush medallion, upright for someone on the walk (facing 320)
    kit.cyl(logo, (0.316, 0.327, 0.352), (*PAD, g), 1.54, 0.012, 48)   # each layer 5 mm over the last
    for r0, r1, col, h in ((1.44, 1.54, (0.045, 0.054, 0.069), 0.017), (1.40, 1.44, (0.40, 0.28, 0.11), 0.017)):
        for zz in (h,):
            for i in range(48):
                t0, t1 = 2 * math.pi * i / 48, 2 * math.pi * (i + 1) / 48
                q = [(PAD[0] + r * math.cos(t), PAD[1] + r * math.sin(t), g + zz) for r, t in ((r0, t0), (r1, t0), (r1, t1), (r0, t1))]
                logo.quad(kit.mat(col), *q, (0, 0, 1))
    lay_text(kit, logo, "PNW", PAD, 2.45, 0.95, 320.0, g + 0.022)
    kit.node("lmk_bell_tower_medallion", logo, "bell_tower")
    kit.replaces("bldg_structure_bell_tower")
    src = "photos and the 2023 aerial, fitted together (docs/reports/2026-12-16-campus-one-to-one/bell-tower.md)"
    kit.note("ten beams in two spirals of five; pad 8.35 m; ring radius 2.95 m; tops 12.2, 7.4, 5.6, 4.1, 2.45 m", src, "seen")
    kit.note("crossbeam top 12.2 m, cage to 1.7 m radius, cap peak 15.6 m (+/- 0.3), bell mouth 0.95 m", src, "seen")
    kit.note("colours, the bell's swing and the plate thickness", "chosen", "guess")


def lay_text(kit, m, text, c, w, h, bearing, z):
    """Lettering lying on the ground, upright for someone who looks along `bearing`."""
    b = math.radians(bearing)
    fwd, right = np.array([math.sin(b), math.cos(b)]), np.array([math.cos(b), -math.sin(b)])
    wall = kit.mesh()
    kit.sign(wall, text, (0, 0), (w, 0), 0, h, rgb=(0.045, 0.054, 0.069), px_per_m=200)
    name = next(iter(wall.t))
    c = np.array(c, float)
    q = [c + sx * w / 2 * right + sy * h / 2 * fwd for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    m.quad(name, *[(*p, z) for p in q], (0, 0, 1), [(0, 1), (1, 1), (1, 0), (0, 0)])
