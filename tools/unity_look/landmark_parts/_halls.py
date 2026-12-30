"""Shared geometry of Peregrine Hall and Griffin Hall (The University Village), used by peregrine.py and griffin.py.

Both halls are one design: four storeys, walls that step in and out in bays about 10.5 m wide with links about
3.5 m wide between them, and a green standing-seam roof with a ridge over every bay. Bays come in two kinds: a
gabled bay and a hipped bay (brick up to the fourth-floor sills on the entrance sides). A taller block with its own
gables stands behind a three-storey brick entrance block with one wide arch and deep eaves.

Where things come from: the truth outline for the walls; the 2018 lidar (USGS 3DEP, all depths) for every eave,
ridge, hip, gable, tower, vent and porch; the 2023 aerial at 15 cm for the roof plan; public video frames (PNW's
housing and parking videos, 26 Sep 2023) for materials, windows and the arches. Pictures were looked at, never
copied. The truth outline is the roofs' drip line (it was fitted to the lidar): the roofs keep to it, and each wall
stands inside it by what the floor plan's outer wall does (S["eaves"], D-026: exterior only), 0.75 m on average. Until
24 Dec 2026 the walls stood on the drip line itself and the plan inside was stretched to them, so half the bedrooms had
no window and their outer wall stood a metre and a half behind the glass. Simulation only.
"""
import math

import numpy as np
import shapely

import building_textures as bt

STOREY = 3.1
OVER = 0.3                       # the gutter and roof edge beyond the drip line traced from the lidar
FASCIA = 0.2
IN = 0.25                        # a soffit goes on this far inside the wall line: the wall may stand inside it (chosen)
CAP = ((0.12, -0.012), (0.04, 0.012))   # the cap over a ridge: out from the ridge line, over the slope there (chosen)
BRICK = "brick_buff@0.49,0.40,0.58"   # a muted brown brick (sRGB about 0.52, 0.40, 0.35), not the campus red-brown
PALE = "stone_pale"
TRIM = "frame_white"
SOFFIT = (0.66, 0.64, 0.58)
ROOF = "hall_roof"
GLASS = "hall_glass"
WIN_H, SILL = 1.5, 0.9           # window height and sill above its floor
BAND1, BAND2 = (2.60, 2.75), (3.20, 3.35)     # two pale lines over the brick ground storey


def lin(c):
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def setup(kit):
    """Two textures of our own (pale lap siding to tint, teal standing-seam metal) and the window glass."""
    if "hall_siding" not in kit.mats.tex:
        px = kit.mats.tex["siding_tan"].base.shape[0]
        kit.mats.tex["hall_siding"] = bt.lap_siding("hall_siding", (0.93, 0.91, 0.86), px, seed=52)
        kit.mats.tex[ROOF] = bt.ribbed_metal(ROOF, (0.25, 0.44, 0.46), px, seed=44, rib_m=0.45, ribs=2, metal=0.3, rough=0.45)
    kit.mats.defs.setdefault(GLASS, dict(tex=None, rgba=[0.075, 0.10, 0.125, 1.0], metal=0.1, rough=0.12, tile=None, size="",
                                         source="flat PBR colour: window glass, opaque here; the private interiors layer makes it see-through"))


def siding(rgb):
    """The pale siding tinted to an sRGB colour (0..255)."""
    return "hall_siding@" + ",".join(f"{min(1.0, lin(t) / lin(255 * b)):.3f}" for t, b in zip(rgb, (0.93, 0.91, 0.86)))


def face(kit, m, mat, pts, toward):
    """A flat triangle or quad facing `toward`; UVs in metres with the texture's up along the slope or the wall."""
    mt = kit.mat(mat)
    tw, th = kit.tile(mt)
    q = [np.array(p, float) for p in pts]
    n = np.cross(q[1] - q[0], q[2] - q[0])
    if np.linalg.norm(n) < 1e-9:
        return
    n = n / np.linalg.norm(n)
    if float(n @ np.array(toward, float)) < 0:
        n = -n
    ex = np.cross((0, 0, 1.0), n)
    ex = np.array((1.0, 0, 0)) if np.linalg.norm(ex) < 1e-6 else ex / np.linalg.norm(ex)
    ey = np.cross(n, ex)
    uv = [(float(p @ ex) / tw, float(p @ ey) / th) for p in q]
    m.tri(mt, (q[0], q[1], q[2]), n, (uv[0], uv[1], uv[2]))
    if len(q) == 4:
        m.tri(mt, (q[0], q[2], q[3]), n, (uv[0], uv[2], uv[3]))


class Wall:
    """Points on the wall a -> b (outside on the right): s along it, z up, depth behind the face."""

    def __init__(self, a, b):
        self.a, self.b = (float(a[0]), float(a[1])), (float(b[0]), float(b[1]))
        self.L = math.dist(a, b)
        self.d = ((b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L)
        self.n = (self.d[1], -self.d[0])

    def p(self, s, z, depth=0.0):
        return (self.a[0] + s * self.d[0] - depth * self.n[0], self.a[1] + s * self.d[1] - depth * self.n[1], z)

    def xy(self, s, depth=0.0):
        return self.p(s, 0.0, depth)[:2]

    @property
    def out(self):
        return (*self.n, 0.0)

    @property
    def side(self):
        """N, E, S or W: where the wall looks."""
        return ("E" if self.n[0] > 0 else "W") if abs(self.n[0]) > abs(self.n[1]) else ("N" if self.n[1] > 0 else "S")


def window(s, w, z, h=WIN_H, panes=1, door=False):
    return dict(s0=s - w / 2, s1=s + w / 2, z0=z, z1=z + h, panes=panes, door=door)


def wall(kit, m, a, b, z0, z1, mat, zones=(), wins=(), reach=1.5):
    """A wall with windows. The vinyl windows sit nearly flush in the siding: an opening in the wall, the glass in it and
    a white frame (sash()), so the rooms behind show through (until 23 Dec 2026 a window was glass laid on a white board
    on an uncut wall: the furnished halls looked like empty shells). A door is a hole in the wall with a leaf that opens (kit.door); reach: how far out of the
    wall its gap in the collision goes (short of the porches' piers, 1.5 m out: until 25 Dec 2026 it cut into them)."""
    w = Wall(a, b)
    ok = [o for o in wins if o["s0"] > 0.05 and o["s1"] < w.L - 0.05]
    holes = []
    for o in ok:
        if o["door"] == "hole":                              # a way through, no door of its own (behind an arch's doors)
            holes.append(dict(s0=o["s0"], s1=o["s1"], z0=o["z0"], z1=o["z1"], fill="hole", recess=0.3))
        elif o["door"]:                                      # a glazed door keeps its white jambs and head
            k = 0.1 if o["door"] == "glass" else 0.0
            holes.append(dict(s0=o["s0"] + k, s1=o["s1"] - k, z0=o["z0"], z1=o["z1"] - k, fill="hole", recess=0.1, reveal=TRIM))
        else:
            holes.append(dict(s0=o["s0"], s1=o["s1"], z0=o["z0"], z1=o["z1"], fill="hole", recess=0.08, reveal=TRIM))
    kit.facade(m, mat, a, b, z0, z1, holes, zones=zones)
    for o in ok:
        s0, s1, a0, a1, fw = o["s0"], o["s1"], o["z0"], o["z1"], 0.1
        if o["door"] == "hole":
            continue
        leaves = 2 if s1 - s0 > 1.4 else 1                  # a double door past 1.4 m
        if o["door"] in ("plain", "pale"):                  # solid leaves: dark, or pale like the siding
            kit.door(m, a, b, s0, s1, a0, a1, depth=0.05, glass=False, leaves=leaves, reach=reach, back=o.get("back"),
                     mat="door_dark" if o["door"] == "plain" else "door_light")
            continue
        if o["door"]:                                        # a glazed door: white jambs and head, a leaf in white
            for q0, q1, v0, v1 in ((s0, s0 + fw, a0, a1), (s1 - fw, s1, a0, a1), (s0, s1, a1 - fw, a1)):
                face(kit, m, TRIM, [w.p(q0, v0, -0.02), w.p(q1, v0, -0.02), w.p(q1, v1, -0.02), w.p(q0, v1, -0.02)], w.out)
            kit.door(m, a, b, s0 + fw, s1 - fw, a0, a1 - fw, depth=0.05, glass=True, frame=TRIM, leaves=leaves, reach=reach,
                     back=o.get("back"))
            continue
        sash(kit, m, w, s0, s1, a0, a1, o["panes"])


def sash(kit, m, w, s0, s1, z0, z1, panes=1, rail=True, fw=0.1):
    """A window's glass in one sheet, set 5 cm back in its opening, and its white frame: the ring, the bars between the
    panes and the meeting rail, 2 cm proud outside and, seen from the room, on the glass."""
    face(kit, m, GLASS, [w.p(s0, z0, 0.05), w.p(s1, z0, 0.05), w.p(s1, z1, 0.05), w.p(s0, z1, 0.05)], w.out)
    bars = [(s0, s1, z0, z0 + fw), (s0, s1, z1 - fw, z1), (s0, s0 + fw, z0 + fw, z1 - fw), (s1 - fw, s1, z0 + fw, z1 - fw)]
    for k in range(1, panes):
        c = s0 + (s1 - s0) * k / panes
        bars.append((c - fw / 2, c + fw / 2, z0 + fw, z1 - fw))
    if rail:                                                 # one piece per pane: the bars do not lie over each other
        zm = (z0 + z1) / 2
        for k in range(panes):
            bars.append((s0 + (s1 - s0) * k / panes + (fw if k == 0 else fw / 2),
                         s0 + (s1 - s0) * (k + 1) / panes - (fw if k == panes - 1 else fw / 2), zm - 0.03, zm + 0.03))
    for u0, u1, v0, v1 in bars:
        for depth, way in ((-0.02, 1), (0.06, -1)):
            face(kit, m, TRIM, [w.p(u0, v0, depth), w.p(u1, v0, depth), w.p(u1, v1, depth), w.p(u0, v1, depth)],
                 (way * w.n[0], way * w.n[1], 0.0))


def ridge_roof(kit, m, rect, axis, zw, zr, ends=("gable", "gable"), o=OVER, gable=None, roof=ROOF, trim=TRIM, f=FASCIA,
               ins=(0.0, 0.0), deep=0.0, soffit=None):
    """A roof with one ridge over the wall rectangle (x0, y0, x1, y1): ridge along `axis`, each end a gable, a hip
    or 'none' (it runs into another roof). zw: top of the wall, zr: the ridge. Roofs may run through one another:
    the highest surface is the roof, the rest is hidden inside. ins: how far inside the rectangle the gable wall at each
    end stands; deep: how much further in than IN the soffits run, laid in the mesh `soffit` (the caller cuts them at
    the walls)."""
    under = m if soffit is None else soffit
    x0, y0, x1, y1 = rect
    u0, u1, v0, v1 = (x0, x1, y0, y1) if axis == "x" else (y0, y1, x0, x1)

    def W(u, v, z):
        return (u, v, z) if axis == "x" else (v, u, z)

    def NU(s):
        return (s, 0, 0) if axis == "x" else (0, s, 0)

    def NV(s):
        return (0, s, 0) if axis == "x" else (s, 0, 0)
    vc, hw = (v0 + v1) / 2, (v1 - v0) / 2
    p = (zr - zw) / hw
    zd, half, hi = zw - p * o, hw + o, max(hw - IN - deep, 0.0)                 # hi: the soffits run on a little past the wall line
    hb = max(hw - deep, 0.0)                                   # where the boxed eave's end meets the wall
    ue = [u0 - (o if ends[0] != "none" else 0), u1 + (o if ends[1] != "none" else 0)]
    ur = [ue[0] + (half if ends[0] == "hip" else 0), ue[1] - (half if ends[1] == "hip" else 0)]
    if ur[0] > ur[1]:
        ur = [(ur[0] + ur[1]) / 2] * 2
    up = (0, 0, 1)
    # the folded cap over the ridge: the two slopes meet on a line, and nothing may show through it
    (c0, d0), (c1, d1) = CAP
    if ur[1] - ur[0] > 0.5:
        z0, z1 = zr - p * c0 + d0, zr - p * c1 + d1
        for s in (-1, 1):
            face(kit, m, roof, [W(ur[0], vc + s * c0, z0), W(ur[1], vc + s * c0, z0), W(ur[1], vc + s * c1, z1),
                                W(ur[0], vc + s * c1, z1)], up)
        face(kit, m, roof, [W(ur[0], vc - c1, z1), W(ur[1], vc - c1, z1), W(ur[1], vc + c1, z1), W(ur[0], vc + c1, z1)], up)
    for s in (-1, 1):
        ve = vc + s * half
        face(kit, m, roof, [W(ue[0], ve, zd), W(ue[1], ve, zd), W(ur[1], vc, zr), W(ur[0], vc, zr)], up)
        face(kit, m, trim, [W(ue[0], ve, zd - f), W(ue[1], ve, zd - f), W(ue[1], ve, zd), W(ue[0], ve, zd)], NV(s))
        face(kit, under, SOFFIT, [W(ue[0], ve, zd - f), W(ue[1], ve, zd - f), W(ue[1], vc + s * hi, zd - f),
                              W(ue[0], vc + s * hi, zd - f)],
             (0, 0, -1))
    for k, s in ((0, -1), (1, 1)):
        ud, uw = ue[k], (u0, u1)[k]
        ug = uw - s * ins[k]                                   # the gable wall
        if ends[k] == "hip":
            face(kit, m, roof, [W(ud, vc - half, zd), W(ud, vc + half, zd), W(ur[k], vc, zr)], up)
            face(kit, m, trim, [W(ud, vc - half, zd - f), W(ud, vc + half, zd - f), W(ud, vc + half, zd), W(ud, vc - half, zd)], NU(s))
            face(kit, under, SOFFIT, [W(ud, vc - half, zd - f), W(ud, vc + half, zd - f), W(uw - s * (IN + deep), vc + half, zd - f),
                                  W(uw - s * (IN + deep), vc - half, zd - f)],
                 (0, 0, -1))
        elif ends[k] == "gable":
            for t in (-1, 1):
                if deep:                                       # the boxed eave's end, closed at the roof's edge
                    face(kit, m, trim, [W(ud, vc + t * half, zd - f), W(ud, vc + t * hb, zd - f), W(ud, vc + t * hb, zr - p * hb - f)],
                         NU(s))
                e, r = W(ud, vc + t * half, zd), W(ud, vc, zr)
                face(kit, m, trim, [e, r, (r[0], r[1], r[2] - f), (e[0], e[1], e[2] - f)], NU(s))
                e2, r2 = W(ug - s * IN, vc + t * half, zd), W(ug - s * IN, vc, zr)
                face(kit, under, SOFFIT, [(q[0], q[1], q[2] - 0.04) for q in (e, r, r2, e2)], (0, 0, -1))
            if gable:
                face(kit, m, gable, [W(ug, v0, zw), W(ug, v1, zw), W(ug, vc, zr - 0.02)], NU(s))


def skirt(kit, m, pts, z, pitch, depth, roof=ROOF, trim=TRIM, f=FASCIA, soffit=True, ends=None):
    """Lean-to roof strips along a drip line (outside on the right), rising inward; mitred where two strips meet.
    depth: how far in they run, one number or one for each strip. ends: its two free ends are boarded up to this height."""
    n, depths = len(pts), depth if isinstance(depth, tuple) else (depth,) * (len(pts) - 1)
    for i in range(n - 1):
        w, depth = Wall(pts[i], pts[i + 1]), depths[i]
        m0, m1 = (depth if i > 0 else 0.0), (depth if i < n - 2 else 0.0)
        a, b = w.p(0, z), w.p(w.L, z)
        a2, b2 = w.p(m0, z + pitch * depth, depth), w.p(w.L - m1, z + pitch * depth, depth)
        face(kit, m, roof, [a, b, b2, a2], (0, 0, 1))
        face(kit, m, trim, [w.p(0, z - f), w.p(w.L, z - f), b, a], w.out)
        if soffit:
            face(kit, m, SOFFIT, [w.p(0, z - f), w.p(w.L, z - f), w.p(w.L - m1, z - f, depth), w.p(m0, z - f, depth)], (0, 0, -1))
        for at, sg, free in ((0.0, -1, i == 0), (w.L, 1, i == n - 2)):
            if ends is not None and free:
                out, zc = (sg * w.d[0], sg * w.d[1], 0), min(z + pitch * depth, ends)
                k = (zc - z) / pitch
                face(kit, m, trim, [w.p(at, z - f), w.p(at, z), w.p(at, zc, k), w.p(at, z - f, k)], out)
                if depth - k > 1e-3:
                    face(kit, m, trim, [w.p(at, z - f, k), w.p(at, zc, k), w.p(at, zc, depth), w.p(at, z - f, depth)], out)


def arch_front(kit, m, a, b, z0, z1, mat, zones, wins, c, width, spring, crown, depth, back, door, seg=14, reach=1.6):
    """A wall with one wide basket arch: pale surround, a vaulted porch `depth` deep and a glazed entrance at its back:
    side lights, a pair of glazed doors that open (kit.door) and a fanlight. reach: how far out of the doors their gap
    in the collision goes."""
    w = Wall(a, b)
    s0, s1, zc = c - width / 2, c + width / 2, z0 + crown

    def za(s):
        t = (s - c) / (width / 2)
        return z0 + spring + (crown - spring) * math.sqrt(max(0.0, 1 - t * t))
    low = [zn for zn in zones if zn[0] < zc]
    wall(kit, m, a, w.xy(s0), z0, zc, mat, low, [o for o in wins if o["s1"] < s0 and o["z1"] < zc])
    wall(kit, m, w.xy(s1), b, z0, zc, mat, low, [dict(o, s0=o["s0"] - s1, s1=o["s1"] - s1) for o in wins if o["s0"] > s1 and o["z1"] < zc])
    wall(kit, m, a, b, zc, z1, mat, [zn for zn in zones if zn[0] >= zc], [o for o in wins if o["z0"] > zc])
    ss = [s0 + width * i / seg for i in range(seg + 1)]
    t = 0.3
    gw, zt = door[0], z0 + door[1]
    pws = [f * (gw - 0.7) for f in (0.19, 0.31, 0.31, 0.19)]
    ds0 = c - gw / 2 + 0.1 + pws[0] + 0.1667                         # the two middle lights are the doors
    ds1 = ds0 + pws[1] + 0.1667 + pws[2]
    e0, e1 = c - gw / 2, c + gw / 2
    mid = w.p(c, z0 + spring, depth / 2)
    for sa, sb in zip(ss, ss[1:]):
        face(kit, m, mat, [w.p(sa, za(sa)), w.p(sb, za(sb)), w.p(sb, zc), w.p(sa, zc)], w.out)
        face(kit, m, mat, [w.p(sa, za(sa)), w.p(sb, za(sb)), w.p(sb, za(sb), depth), w.p(sa, za(sa), depth)],
             np.array(mid) - np.array(w.p((sa + sb) / 2, za((sa + sb) / 2))))
        for pa, pb in ((sa, min(sb, e0)), (max(sa, e1), sb)):     # the back wall, open where the doors and side lights are
            if pb - pa > 1e-6:
                face(kit, m, back, [w.p(pa, z0, depth), w.p(pb, z0, depth), w.p(pb, za(pb), depth), w.p(pa, za(pa), depth)], w.out)
        pa, pb = max(sa, e0), min(sb, e1)
        if pb - pa > 1e-6:
            face(kit, m, back, [w.p(pa, zt + 0.12, depth), w.p(pb, zt + 0.12, depth), w.p(pb, za(pb), depth), w.p(pa, za(pa), depth)], w.out)

        def ring(s):                                         # the surround: the same curve, 0.3 m further out
            k = (s - c) / (width / 2)
            so, zo = c + k * (width / 2 + t), z0 + spring + (crown + t - spring) * math.sqrt(max(0.0, 1 - k * k))
            return w.p(so, zo, -0.04)
        face(kit, m, PALE, [w.p(sa, za(sa), -0.04), w.p(sb, za(sb), -0.04), ring(sb), ring(sa)], w.out)
    for s, e in ((s0, -1), (s1, 1)):
        face(kit, m, PALE, [w.p(s, z0, -0.04), w.p(s + e * t, z0, -0.04), w.p(s + e * t, z0 + spring, -0.04), w.p(s, z0 + spring, -0.04)], w.out)
        face(kit, m, PALE, [w.p(s, z0, -0.04), w.p(s, z0 + spring, -0.04), w.p(s, z0 + spring, 0), w.p(s, z0, 0)], (-e * w.d[0], -e * w.d[1], 0))
        face(kit, m, mat, [w.p(s, z0, 0), w.p(s, z0 + spring, 0), w.p(s, z0 + spring, depth), w.p(s, z0, depth)], (-e * w.d[0], -e * w.d[1], 0))
    face(kit, m, "concrete_light", [w.p(s0, z0 + 0.03), w.p(s1, z0 + 0.03), w.p(s1, z0 + 0.03, depth), w.p(s0, z0 + 0.03, depth)], (0, 0, 1))
    # the entrance: two glazed doors with side lights and a round-topped fanlight, white frames
    d1, d2, hf = depth - 0.03, depth - 0.06, door[2]
    face(kit, m, TRIM, [w.p(ds0, zt, d1), w.p(ds1, zt, d1), w.p(ds1, zt + 0.12, d1), w.p(ds0, zt + 0.12, d1)], w.out)
    inner = Wall(w.xy(0, depth), w.xy(w.L, depth))
    for q0, q1 in ((e0, ds0), (ds1, e1)):   # a side light: glass from near the floor to the doors' head
        sash(kit, m, inner, q0, q1, z0 + 0.02, zt + 0.12, rail=False)
    kit.door(m, a, b, ds0, ds1, z0 + 0.02, zt, depth=d2 - 0.02, glass=True, frame=TRIM, leaves=2, reach=reach)
    fan = [(c - gw / 2 * math.cos(q), zt + 0.12 + hf * math.sin(q)) for q in np.linspace(0, math.pi, 13)]
    for (sa, a0), (sb, a1) in zip(fan, fan[1:]):
        face(kit, m, TRIM, [w.p(c, zt + 0.12, d1), w.p(sa, a0, d1), w.p(sb, a1, d1)], w.out)
    for i in range(0, 12, 2):
        q = [fan[i], fan[i + 1], fan[i + 2]]
        cs, cz = sum(v[0] for v in q) / 3, sum(v[1] for v in q) / 3
        q = [(cs + 0.84 * (v[0] - cs), cz + 0.84 * (v[1] - cz)) for v in q]
        o = (c + 0.25 * (cs - c), zt + 0.12 + 0.25 * (cz - zt - 0.12))
        face(kit, m, GLASS, [w.p(*o, d2), w.p(*q[0], d2), w.p(*q[1], d2), w.p(*q[2], d2)], w.out)


def outside(src, dst, hole):
    """The triangles of the mesh src that lie outside `hole` in plan, cut along its edge, added to dst (a porch's roof
    ends at the wall it leans on)."""
    for mat, tris in src.t.items():
        for P, n, uv in tris:
            T = shapely.Polygon(P[:, :2])
            if abs(n[2]) < 0.05 or T.area < 1e-9:              # upright: cut in its own plane, along the ground and up
                d = np.array([-n[1], n[0]]) / max(math.hypot(n[0], n[1]), 1e-9)
                o = P[0, :2]
                s = (P[:, :2] - o) @ d
                line = shapely.LineString([o + d * s.min(), o + d * s.max()])
                keep = line.difference(hole.buffer(0.02))
                if keep.length > line.length - 1e-6:
                    dst.tri(mat, P, n, uv)
                    continue
                Q = np.c_[s, P[:, 2]]
                A = np.linalg.inv(np.c_[Q, np.ones(3)])
                for ln in shapely.get_parts(keep):
                    if ln.length < 1e-4:
                        continue
                    k = sorted((np.array(ln.coords) - o) @ d)
                    left = shapely.Polygon(Q).intersection(shapely.box(k[0], Q[:, 1].min() - 1, k[-1], Q[:, 1].max() + 1))
                    if left.area < 1e-7:
                        continue
                    for part in shapely.get_parts(shapely.constrained_delaunay_triangles(left)):
                        q = np.array(part.exterior.coords)[:3]
                        w = np.c_[q, np.ones(3)] @ A
                        if np.cross((w @ P)[1] - (w @ P)[0], (w @ P)[2] - (w @ P)[0]) @ np.asarray(n) < 0:
                            w = w[::-1]
                        dst.tri(mat, w @ P, n, w @ uv)
                continue
            left = T.difference(hole)
            if left.area > T.area - 1e-9:
                dst.tri(mat, P, n, uv)
                continue
            A = np.linalg.inv(np.c_[P[:, :2], np.ones(3)])            # plan point -> its weights on the corners
            for part in shapely.get_parts(shapely.constrained_delaunay_triangles(left)):
                q = np.array(shapely.orient_polygons(part).exterior.coords)[:3]
                if n[2] < 0:
                    q = q[::-1]
                w = np.c_[q, np.ones(3)] @ A
                dst.tri(mat, w @ P, n, w @ uv)


def patched(ring, patches):
    """The wall ring: the truth outline with some runs of corners replaced (porch roofs and eaves are not walls)."""
    ring = list(ring)
    for first, last, new in patches:
        i0 = min(range(len(ring)), key=lambda i: math.dist(ring[i], first))
        ring = ring[i0:] + ring[:i0]
        i1 = min(range(len(ring)), key=lambda i: math.dist(ring[i], last))
        if math.dist(ring[0], first) > 0.3 or math.dist(ring[i1], last) > 0.3:
            raise ValueError(f"the outline has no corner at {first} or {last}: it changed, look at this part again")
        ring = [tuple(p) for p in new] + ring[i1 + 1:]
    return ring


def inside_eaves(ring, eaves):
    """The walls under a drip line: for each of its sides, in order, the wall `eaves` inside it. Two walls that meet at a
    corner are run on to it; two in one line with different eaves get a step between them -> [(side, a, b)], the side
    being None on a step."""
    sides = [(a, c) for a, c in zip(ring, ring[1:] + ring[:1]) if math.dist(a, c) >= 0.05]
    if len(sides) != len(eaves):
        raise ValueError(f"{len(eaves)} eaves for {len(sides)} sides: the outline changed, measure them again")
    W = [Wall(*s) for s in sides]
    lines = [(np.array(w.xy(0, e)), np.array(w.d)) for w, e in zip(W, eaves)]
    ends = []                                                  # at the end of side i: its own end and the next side's start
    for i, (p, d) in enumerate(lines):
        q, h = lines[(i + 1) % len(lines)]
        cr = d[0] * h[1] - d[1] * h[0]
        if abs(cr) > 0.2:
            v = q - p
            x = p + d * ((v[0] * h[1] - v[1] * h[0]) / cr)
            ends.append((x, x))
        else:
            c = np.array(sides[i][1])
            ends.append((p + d * ((c - p) @ d), q + h * ((c - q) @ h)))
    out = []
    for i, s in enumerate(sides):
        out.append((s, tuple(ends[i - 1][1].tolist()), tuple(ends[i][0].tolist())))
        if math.dist(*ends[i]) > 1e-6:
            out.append((None, tuple(ends[i][0].tolist()), tuple(ends[i][1].tolist())))
    return out


def bay_of(w, bays, tol=0.5):
    """The bay a wall belongs to and whether it is its front or one of its returns."""
    mx, my = w.xy(w.L / 2)
    for kind, axis, x0, y0, x1, y1 in bays:
        if x0 - tol < mx < x1 + tol and y0 - tol < my < y1 + tol:
            return kind, ("front" if (w.side in "NS") == (axis == "y") else "side")
    return None, "link"


def hall(kit, S):
    """One hall from its table S (see peregrine.py): nodes lmk_<key>_walls, _roof, _entrance and two colliders."""
    setup(kit)
    b = kit.building(S["name"])
    kit.replaces_building(b)
    g, key = b["ground_u"], S["key"]
    full = [(q["e"], q["n"]) for q in b["footprint"]]
    if sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(full, full[1:] + full[:1])) < 0:
        full = full[::-1]
    drip = patched(full, S["patches"])
    faces = inside_eaves(drip, S["eaves"])                     # (side of the drip line, the wall under it)
    ring = ring_ = [a for _, a, _ in faces]
    stand = shapely.Polygon(ring)
    deep = max(S["eaves"])
    kit.eaves[b["id"]] = {"building_id": b["id"], "most_m": round(deep, 2), "mean_m": round(sum(S["eaves"]) / len(S["eaves"]), 2),
                          "walls": [{"e": round(x, 3), "n": round(y, 3)} for x, y in ring]}
    E, pitch = S["eave"], STOREY                               # wall top and storey height
    base = g + (E - 12.4) / 2                                  # the ground floor's level
    bay_sd, link_sd = siding(S["siding"]), siding(S["link_siding"])
    walls, roof, hit = kit.mesh(), kit.mesh(), kit.mesh()
    hide = [r for bl in S["blocks"] for r in bl["hide"]] + [(*r, 3.4) for r in S.get("end_halls", ())]
    T = S["tower"]

    def zones(kind, brick):
        if not brick:                                          # a wide pale band at the second floor (H 0:34 frame)
            return [(base + BAND1[0], base + BAND2[1], PALE), (g, g + 0.5, BRICK)]
        top = base + (3 * pitch + SILL if kind == "H" else BAND2[1])
        lines = [(base + BAND1[0], base + BAND1[1], PALE), (base + BAND2[0], base + BAND2[1], PALE)]
        return lines + ([(top - 0.15, top, PALE)] if kind == "H" else []) + [(g, top, BRICK)]

    def windows(v, w, where, doors):                         # v: the side of the drip line, w: the wall under it
        L = w.L
        mid = v.xy(v.L / 2)
        if where == "side" or L < 2.2 or any(math.dist(mid, q) < 0.6 for q in S.get("blank", ())):
            cols = []
        elif any(math.dist(mid, q) < 0.6 for q in S.get("ends", ())):     # a wing's narrow end bay: one double a floor
            cols = [(L / 2, 1.9, 2)]
        elif where == "front" or L >= 7.5:
            cols = [(0.17 * L, 0.95, 1), (0.5 * L, 1.9, 2), (0.83 * L, 0.95, 1)]
        elif L < 3.0:
            cols = [(L / 2, 0.85, 1)]
        else:
            cols = [(max(0.85, 0.24 * L), 0.85, 1), (min(L - 0.85, 0.76 * L), 0.85, 1)]
        out = [window(s, ww, base + k * pitch + SILL, panes=n) for k in range(4) for s, ww, n in cols]
        for (dx, dy, style, *more) in doors:                 # (x, y, style[, width[, how far back its gap goes]])
            dw = more[0] if more else 1.0
            sd = (dx - w.a[0]) * w.d[0] + (dy - w.a[1]) * w.d[1]
            off = abs((dx - w.a[0]) * w.n[0] + (dy - w.a[1]) * w.n[1])
            if dw / 2 + 0.3 < sd < L - dw / 2 - 0.3 and off < 0.4:
                out = [o for o in out if o["z0"] > base + pitch or o["s1"] < sd - dw / 2 - 0.4 or o["s0"] > sd + dw / 2 + 0.4]
                out.append(dict(window(sd, dw, g + 0.02, 2.15, door=style), back=more[1] if len(more) > 1 else None))
        mx, my = mid
        for fx, fy, at in T["window_faces"]:                   # the tall block's storey over the entrance
            if math.dist((mx, my), (fx, fy)) < 0.6:
                return [window(f * L, 1.9, base + 3 * pitch + SILL, panes=2) for f in at]

        def hidden(o):
            x, y = w.xy((o["s0"] + o["s1"]) / 2)
            return any(x0 - 0.4 < x < x1 + 0.4 and y0 - 0.4 < y < y1 + 0.4 and o["z0"] < g + top for (x0, y0, x1, y1, top) in hide)
        return [o for o in out if not hidden(o)]

    arch_doors = []                                            # the doors at the back of each arch: (centre, normal, width, height)
    for bl in S["blocks"]:
        for a, c, how in bl["faces"]:
            if how == "arch":
                w = Wall(a, c)
                arch_doors.append((w.xy(bl.get("arch_at", w.L / 2), bl["depth"]), w.n, bl["door"][0], bl["door"][1]))

    def behind_arch(w):
        """A way through a wall of the hall that stands right behind an arch's doors (within 3 m): without it the
        doors open onto a blank wall."""
        out = []
        for (px, py), n, gw, h in arch_doors:
            if n[0] * w.n[0] + n[1] * w.n[1] < 0.9:
                continue
            off = (px - w.a[0]) * w.n[0] + (py - w.a[1]) * w.n[1]
            sd = (px - w.a[0]) * w.d[0] + (py - w.a[1]) * w.d[1]
            if -0.05 < off < 3.0 and gw / 2 < sd < w.L - gw / 2:
                out.append(dict(s0=sd - gw / 2 + 0.1, s1=sd + gw / 2 - 0.1, z0=g + 0.02, z1=g + h + 0.12, panes=1, door="hole"))
        return out

    first = Wall(*next(side for side, _, _ in faces if side is not None))
    kind, brick = bay_of(first, S["bays"])[0], S["brick_side"](*first.xy(first.L / 2))
    for side, a, c in faces:
        w = Wall(a, c)
        if side is None:                                       # a step in one line: looks like the wall before it
            wall(kit, walls, a, c, g, g + E, bay_sd, zones(kind, brick))
            kit.facade(hit, "steel_grey", a, c, g, g + E)
            continue
        v = Wall(*side)
        kind, where = bay_of(v, S["bays"])
        brick = S["brick_side"](*v.xy(v.L / 2))
        # over the way into an end stair hall the wall starts at the hall's soffit
        z0 = g + (2.75 if any(math.dist(w.xy(w.L / 2), q) < 0.3 for q in S.get("hall_open", ())) else 0.0)
        wall(kit, walls, a, c, z0, g + E, link_sd if where == "link" else bay_sd, 
             [(max(p, z0), q, mt) for p, q, mt in zones(kind, brick) if q > z0],
             [o for o in windows(v, w, where, S["doors"]) + behind_arch(w) if o["z0"] > z0])
        # behind an entrance block the collision wall is open from the second floor to the block's top: the upper floors
        # run on into it (plan)
        cut = [(s0, s1, bl["top"]) for bl in S["blocks"] for q in shapely.get_parts(
               shapely.LineString([a, c]).intersection(shapely.Polygon(bl["cap"]).buffer(0.05))) if q.length > 1.0
               for s0, s1 in [sorted((p[0] - a[0]) * w.d[0] + (p[1] - a[1]) * w.d[1] for p in (q.coords[0], q.coords[-1]))]]
        at = 0.0
        for s0, s1, top in sorted(cut):
            if s0 - at > 0.01:
                kit.facade(hit, "steel_grey", w.xy(at), w.xy(s0), g, g + E)
            kit.facade(hit, "steel_grey", w.xy(s0), w.xy(s1), g, g + 2.9)       # (the ground storey's wall stays)
            if E - top > 0.05:
                kit.facade(hit, "steel_grey", w.xy(s0), w.xy(s1), g + top, g + E)
            at = s1
        if w.L - at > 0.01:
            kit.facade(hit, "steel_grey", w.xy(at), c, g, g + E)
        if where == "link" and brick and 2.0 < v.L < 4.6:      # a small metal pent over the link's brick storey
            zt, dp = base + 3.95, 0.55
            face(kit, roof, ROOF, [w.p(0, zt), w.p(w.L, zt), w.p(w.L, zt - 0.25, -dp), w.p(0, zt - 0.25, -dp)], (0, 0, 1))
            lo, hi = zt - 0.4, zt - 0.25
            face(kit, roof, TRIM, [w.p(0, lo, -dp), w.p(w.L, lo, -dp), w.p(w.L, hi, -dp), w.p(0, hi, -dp)], w.out)
            face(kit, roof, SOFFIT, [w.p(0, lo), w.p(w.L, lo), w.p(w.L, lo, -dp), w.p(0, lo, -dp)], (0, 0, -1))
    kit.cap(hit, "steel_grey", ring, g + E, True)
    kit.cap(hit, "steel_grey", ring, g, False)                 # closed below too: a solid, so joined blocks open (kit)
    # (nothing solid where the truth outline runs on past the walls, round the porches and under the eaves: until 25 Dec 2026
    # a collision wall one storey high shut it, and neither the cart nor a LiDAR got into an open porch)
    open_ = shapely.union_all([shapely.box(*q[:4]) for q in S["porches"]]).difference(
        shapely.union_all([stand] + [shapely.box(*q) for q in S.get("end_halls", ())]))
    slab = shapely.Polygon(full).difference(open_)             # the floor's slab, and the strip of concrete under the eaves
    for part in shapely.get_parts(slab):                       # (a porch has its own floor, flush with the walks)
        if part.area < 0.01:
            continue
        out = list(shapely.orient_polygons(part).exterior.coords)[:-1]
        kit.cap(walls, "concrete_light", out, g + 0.02, True)
        for a, c in zip(out, out[1:] + out[:1]):
            if math.dist(a, c) > 0.01:
                kit.facade(walls, "concrete_light", a, c, g - 0.2, g + 0.02)

    eave = kit.mesh()                                          # the soffits, cut at the walls below
    for kind, axis, x0, y0, x1, y1 in S["bays"]:
        # the walls under this bay's two ends
        ins = [next((e for (a, c), e in zip(((q, r) for q, r in zip(drip, drip[1:] + drip[:1]) if math.dist(q, r) >= 0.05), S["eaves"])
                     if (lambda w: w.side == s and x0 - 0.5 < w.xy(w.L / 2)[0] < x1 + 0.5 and y0 - 0.5 < w.xy(w.L / 2)[1] < y1 + 0.5
                         and w.L > 7.0)(Wall(a, c))), 0.0) for s in ("WE" if axis == "x" else "SN")]
        e = "gable" if kind == "G" else "hip"
        ridge_roof(kit, roof, (x0, y0, x1, y1), axis, g + E, g + S["ridge_bay"], (e, e), gable=bay_sd, ins=ins, deep=deep, soffit=eave)
        # a gable's foot: the wall under it follows the outline, up to 0.1 m off the gable's line, so the gap is closed
        # flat at the wall's top, from above where the wall stands further out, from below where the gable does
        for at, sg in ((x0 + ins[0], -1), (x1 - ins[1], 1)) if axis == "x" else ((y0 + ins[0], -1), (y1 - ins[1], 1)):
            if kind != "G":
                break
            # (0.12 m in and no further: a room's wall behind the gable starts 0.15 m in)
            lo, hi = sorted((at - sg * 0.12, at + sg * 0.3)), sorted((at - sg * 0.12, at))
            sill, over = (shapely.box(q[0], y0, q[1], y1) if axis == "x" else shapely.box(x0, q[0], x1, q[1])
                          for q in (lo, hi))
            for part, up in ((sill.intersection(stand), True), (over, False)):
                for q in shapely.get_parts(part):
                    if q.geom_type == "Polygon" and q.area > 1e-4:
                        kit.cap(roof, bay_sd, list(q.exterior.coords)[:-1], g + E, up)
    flush = shapely.union_all([shapely.box(*q) for q in T.get("flush", ())])
    for axis, x0, y0, x1, y1, e0, e1, *zr in S["mains"]:       # (their eaves end where the tall block's wall stands in them)
        roof_ = kit.mesh()
        ridge_roof(kit, roof_, (x0, y0, x1, y1), axis, g + E, g + (zr[0] if zr else S["ridge"]), (e0, e1), gable=link_sd,
                   deep=deep, soffit=eave)
        outside(roof_, roof, flush)
    for x0, y0, x1, y1 in T.get("flush", ()):                  # the cut eave's end, boarded up
        kit.facade(roof, TRIM, (x1, y1), (x1, y0), g + E - FASCIA, g + E)
    zt = g + T["eave"]
    outside(eave, roof, stand.buffer(-IN, join_style="mitre").union(flush))
    out, eave = T["outline"], kit.mesh()
    for axis, x0, y0, x1, y1, e0, e1, *ins in T["roofs"]:
        ridge_roof(kit, roof, (x0, y0, x1, y1), axis, zt, g + T["ridge"], (e0, e1), gable=bay_sd, ins=ins or (0.0, 0.0), deep=deep, soffit=eave)
    outside(eave, roof, shapely.Polygon(out).buffer(-IN, join_style="mitre"))
    for a, c in zip(out, out[1:] + out[:1]):                   # the tall block's walls over the other roofs
        kit.facade(walls, bay_sd, a, c, g + E, zt)
    for (x, y, sx, sy, vt, vf) in S["vents"]:                  # flue housings on the ridges: top and foot
        kit.box(roof, TRIM, (x, y, g + (vt + vf) / 2), (sx, sy, vt - vf))
        kit.box(roof, "steel_dark", (x, y, g + vt + 0.06), (sx + 0.2, sy + 0.2, 0.12))
    for pts, drop, slope, depth in T["pents"]:                 # the eave carried across the foot of a gable
        skirt(kit, roof, pts, zt - drop, slope, depth, ends=zt - 0.3 if drop > 1 else None)

    ent, ehit = kit.mesh(), kit.mesh()
    for bl in S["blocks"]:
        top = g + bl["top"]
        porch = []
        zs = [(base + BAND1[0], base + BAND1[1], PALE), (base + BAND2[0], base + BAND2[1], PALE), (g, g + 0.35, PALE)]
        for a, c, how in bl["faces"]:
            w = Wall(a, c)
            drips = [Wall(p, q) for p, q in zip(bl["drip"], bl["drip"][1:])]
            # the wall ends under the roof over it: the block's flat top stood up to 0.14 m through it at the eaves
            over = [abs((x - q.a[0]) * q.n[0] + (y - q.a[1]) * q.n[1]) for q in drips
                    if q.d[0] * w.d[0] + q.d[1] * w.d[1] > 0.99 for x, y in (a, c)]
            under = min([top] + [g + bl["drip_z"] + bl["pitch"] * v - 0.01 for v in over])
            wins = [window(f * w.L, ww, base + k * pitch + SILL, panes=n) for k, f, ww, n in bl["windows"].get(how, ())]
            if how == "arch":
                arch_front(kit, ent, a, c, g, under, BRICK, zs, wins, bl.get("arch_at", w.L / 2), *bl["arch"], bl["depth"], BRICK, bl["door"],
                           reach=bl.get("reach", 1.6))
            else:
                wall(kit, ent, a, c, g, under, BRICK, zs, wins)
            if how != "arch":
                kit.facade(ehit, "steel_grey", a, c, g, top)
                continue
            # the arch's porch is open air: the collider has a box-shaped porch, as wide as the arch, its depth deep and
            # up to the arch's springing, so the porch is outside the block's solid
            c0 = bl.get("arch_at", w.L / 2)
            s0, s1, zs_, dp = c0 - bl["arch"][0] / 2, c0 + bl["arch"][0] / 2, g + bl["arch"][1], bl["depth"]
            kit.facade(ehit, "steel_grey", a, w.xy(s0), g, top)
            kit.facade(ehit, "steel_grey", w.xy(s1), c, g, top)
            kit.facade(ehit, "steel_grey", w.xy(s0), w.xy(s1), zs_, top)
            kit.facade(ehit, "steel_grey", w.xy(s0), w.xy(s0, dp), g, zs_)
            kit.facade(ehit, "steel_grey", w.xy(s0, dp), w.xy(s1, dp), g, zs_)
            kit.facade(ehit, "steel_grey", w.xy(s1, dp), w.xy(s1), g, zs_)
            porch.append([w.xy(s0), w.xy(s1), w.xy(s1, dp), w.xy(s0, dp)])
            kit.cap(ehit, "steel_grey", porch[-1], zs_, False)
        zd = g + bl["drip_z"]
        skirt(kit, ent, bl["drip"], zd, bl["pitch"], bl["run"], trim=(0.05, 0.12, 0.10))
        kit.cap(ehit, "steel_grey", bl["cap"], top, True)
        floor = shapely.Polygon(bl["cap"]).difference(shapely.union_all([shapely.Polygon(q) for q in porch]))
        for part in getattr(floor, "geoms", [floor]):              # closed below too (but under the porch): a solid
            ring = list(shapely.orient_polygons(part).exterior.coords)[:-1]
            kit.cap(ehit, "steel_grey", ring, g, False)
    halls = shapely.union_all([shapely.box(*q) for q in S.get("end_halls", ())])
    body = shapely.Polygon(ring_) if S.get("end_halls") else shapely.Polygon()
    for (x0, y0, x1, y1, piers, axis) in S["porches"]:         # one-storey porches: hipped roof on brick piers
        zp = g + 3.05
        top, low, foot = kit.mesh(), kit.mesh(), kit.mesh()
        ridge_roof(kit, top, (x0 + OVER, y0 + OVER, x1 - OVER, y1 - OVER), axis, zp, zp + 0.65, ("hip", "hip"))
        face(kit, low, TRIM, [(x0, y0, zp - 0.3), (x1, y0, zp - 0.3), (x1, y1, zp - 0.3), (x0, y1, zp - 0.3)], (0, 0, -1))
        face(kit, foot, "concrete_light", [(x, y, g + kit.PAVE_UP) for x, y in
                                      ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], (0, 0, 1))
        outside(top, ent, body)
        outside(low, ent, body)                                # (the soffit closes the stair halls above too)
        outside(foot, ent, body.union(halls))
        if halls.is_empty:
            kit.box(hit, "steel_grey", ((x0 + x1) / 2, (y0 + y1) / 2, zp + 0.1), (x1 - x0, y1 - y0, 0.7))
        else:
            q = shapely.orient_polygons(shapely.box(x0, y0, x1, y1).difference(body.union(halls)))
            for part in getattr(q, "geoms", [q]):
                out = list(part.exterior.coords)[:-1]
                for a, c in zip(out, out[1:] + out[:1]):
                    kit.facade(hit, "steel_grey", a, c, zp - 0.25, zp + 0.45)
                kit.cap(hit, "steel_grey", out, zp + 0.45, True)
                kit.cap(hit, "steel_grey", out, zp - 0.25, False)
        for (px, py) in piers:
            kit.box(ent, BRICK, (px, py, (g + zp - 0.3) / 2), (0.6, 0.6, zp - 0.3 - g), faces=((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)))
            kit.box(hit, "steel_grey", (px, py, (g + zp) / 2), (0.6, 0.6, zp - g))
    for (x0, y0, x1, y1) in S.get("end_halls", ()):            # one-storey stair halls beside the porches, under their roofs
        out, zt_ = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], g + 3.4
        for a, c in zip(out, out[1:] + out[:1]):
            w = Wall(a, c)
            if any(math.dist(w.xy(w.L / 2), q) < 0.3 for q in S["hall_open"]):
                continue                                       # the side towards the building: open into it
            wins = []
            for dx, dy, style, wx, wy in S["hall_doors"]:      # a single door and the light beside it (floor plan)
                sd, sw = ((x - w.a[0]) * w.d[0] + (y - w.a[1]) * w.d[1] for x, y in ((dx, dy), (wx, wy)))
                if abs((dx - w.a[0]) * w.n[0] + (dy - w.a[1]) * w.n[1]) < 0.2 and 0 < sd < w.L:
                    wins = [window(sd, 0.93, g + 0.02, 2.15, door=style), window(sw, 0.8, base + SILL)]
            wall(kit, ent, a, c, g, g + 2.75, link_sd, [(g, g + 0.5, BRICK)], wins)
            # the inner side over door and window, up to the soffit: seen from the hall over its lining
            kit.facade(ent, TRIM, w.xy(w.L - 0.006, 0.006), w.xy(0.006, 0.006), g + 2.18, g + 2.745)
            kit.facade(hit, "steel_grey", a, c, g, zt_)
        kit.cap(hit, "steel_grey", out, zt_, True)
        kit.cap(hit, "steel_grey", out, g, False)
        kit.facade(hit, "steel_grey", *next((a, c) for a, c in zip(out, out[1:] + out[:1])
                                            if any(math.dist(Wall(a, c).xy(Wall(a, c).L / 2), q) < 0.3 for q in S["hall_open"])), g, zt_)
    bid = b["id"]
    kit.node(f"lmk_{key}_walls", walls, "building_wall", building_id=bid)
    kit.node(f"lmk_{key}_roof", roof, "building_roof", building_id=bid)
    kit.node(f"lmk_{key}_entrance", ent, "building_wall", building_id=bid)
    kit.collider(f"lmk_{key}_collision", hit, building_id=bid)
    kit.collider(f"lmk_{key}_entrance_collision", ehit, building_id=bid if S["block_in_outline"] else "")
    return b, g


def notes(kit, S, lidar_shift):
    """What every hall's numbers rest on."""
    lid = f"2018 lidar (USGS 3DEP IN_Statewide_Opt2_B1_2017, all depths), moved {lidar_shift} onto the truth outline"
    air = "Indiana GIO 2023 orthophoto, 15 cm, looked at"
    vid = "PNW videos 'University Village' and 'On-campus parking' (26 Sep 2023), preview frames 320 px wide, looked at"
    kit.note(f"wall top {S['eave']} m, bay ridges {S['ridge_bay']} m, main ridge {S['ridge']} m, tall block eave "
             f"{S['tower']['eave']} m and ridge {S['tower']['ridge']} m, entrance block roof edge, porch roofs 3 m, flue tops", lid, "measured")
    kit.note("which bay is gabled and which hipped, every ridge, hip and valley; the tall block's gables", lid + "; " + air, "measured")
    kit.note(f"each wall stands inside the truth outline (the roofs' drip line) by what the floor plan's outer wall does, "
             f"{sum(S['eaves']) / len(S['eaves']):.2f} m on average and at most {max(S['eaves']):.2f} m; the roofs keep to the outline",
             "floor plan, exterior only (D-026), laid at its own scale (its overlap with the outline drawn in 0.75 m all round "
             "is 0.94 on both halls, 0.86 before); " + lid, "measured")
    kit.note("brick to the fourth-floor sills on hipped bays and one storey elsewhere, on the entrance sides only; siding to the "
             "ground on the car-park and court sides, with a wide pale band at the second floor; two pale lines over the ground "
             "storey; two siding tones; white frames flush in the siding; a muted brown brick, not the campus red-brown; a small "
             "metal pent over each link's brick storey; teal roofs a little bluer than green", vid + "; frames at 0:34, 0:40, 0:41",
             "seen")
    kit.note("three windows to a bay front (single, double, single), two to a link, none on a bay's returns; ground-floor windows "
             "of the entrance block", "floor plan, exterior only (D-026); the bay pattern also seen in the videos", "stated")
    kit.note("entrance block: three brick storeys, arch width and height, deep eaves (1.3 m), glazed doors with a fanlight", vid, "seen")
    kit.note("storey height, window sizes and sills, depth of the porch behind the arch, door places under the porches, "
             "pier count, colours, windows of the tall block's storey", "chosen to fit the frames", "guess")
