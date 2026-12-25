"""Donald S. Powers Computer Education Building: brick in a cream concrete frame, eight-sided corner tower.

The upper floor overhangs the west side on cream piers with stepped heads; a taller brick block stands at the
north-east beside the entrance porch; a lower, glazed two-storey block joins it to the Potter building; a lean-to
roof runs along the east wall. Heights are from the 2018 lidar, the bands from one public walking-tour frame.
"""
import math

import numpy as np

BRICK = "brick_buff@0.40,0.30,0.33"         # a tan-brown brick, browner than the campus red-brown (W 4:50 frames)
CREAM = "precast_cream"
HOOD = (0.105, 0.075, 0.06)               # dark brown ribbed metal, flat colour
SEAM = (0.36, 0.38, 0.40)                 # grey standing-seam metal
# heights above the ground at the wall, metres
BAND1 = (2.77, 4.30)                      # cream band at the first floor
SILL, HEAD = 5.25, 6.60                   # upper window strip
BAND2 = (7.80, 8.80)                      # cream band at the roof
ROOF, TOP, CAP = 8.70, 9.70, 0.15         # roof membrane, parapet top, cream cap
TALL_ROOF, TALL_TOP = 12.30, 13.25        # the north-east block
LINK_ROOF, LINK_TOP = 7.40, 7.55          # the block that joins Potter
LINK_FLOOR = 3.95                         # its upper floor: level with Potter's, which its double doors open into
WALK_IN = (18.6, 19.5)                    # along the west side: a walk meets the arcade here (2023 aerial, y 208.9 to 210.6)
STEP_W, STEP_H, STEPS = 0.27, 0.24, 4     # stepped (corbelled) pier heads
XW = -123.38                              # ground-floor wall behind the west piers (the tower's west face, carried on)

# the truth outline, counter-clockwise, and the names used below
O = [(-106.33, 228.79), (-126.23, 228.79), (-126.33, 193.09), (-123.33, 193.09), (-123.43, 182.29), (-117.53, 176.49),
     (-112.93, 176.49), (-107.53, 181.99), (-107.53, 186.29), (-88.93, 186.29), (-88.93, 192.69), (-69.05, 192.69),
     (-69.03, 197.19), (-69.03, 200.29), (-73.03, 200.29), (-73.03, 197.29), (-88.33, 197.39), (-88.23, 235.09),
     (-106.33, 235.09)]
TX0, TX1, TY0 = -104.6, -97.2, 227.4      # the tall block (lidar): west, east, south; its north wall is the outline's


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


def seam(kit, m, mat, q0, q1, w=0.05, h=0.03):
    """A standing seam on a sloping sheet from q0 to q1: two narrow faces like a tent (4 triangles, not a box)."""
    q0, q1 = np.array(q0, float), np.array(q1, float)
    x = (q1 - q0) / np.linalg.norm(q1 - q0)
    c = np.cross(x, (0.0, 0.0, 1.0))
    c /= np.linalg.norm(c)
    up = np.cross(c, x)
    for sd in (-1, 1):
        a0, a1 = q0 + sd * c * w / 2, q1 + sd * c * w / 2
        t0, t1 = q0 + up * h, q1 + up * h
        nn = sd * c * h + up * w / 2
        m.quad(mat, *([a0, a1, t1, t0] if sd < 0 else [a1, a0, t0, t1]), tuple(nn / np.linalg.norm(nn)))


def unit(a, b):
    L = math.dist(a, b)
    return L, ((b[0] - a[0]) / L, (b[1] - a[1]) / L)


def at(a, b, s, out=0.0):
    """The point s metres along the wall a -> b, `out` metres in front of it."""
    _, d = unit(a, b)
    return (a[0] + s * d[0] + out * d[1], a[1] + s * d[1] - out * d[0])


def block(kit, m, mat, a, b, s0, s1, z0, z1, out, back=0.0):
    """A box on the wall a -> b from s0 to s1, standing `out` in front of the face and `back` behind it."""
    _, d = unit(a, b)
    c = at(a, b, (s0 + s1) / 2, (out - back) / 2)
    kit.box(m, mat, (c[0], c[1], (z0 + z1) / 2), (s1 - s0, out + back, z1 - z0), math.degrees(math.atan2(d[1], d[0])))


def strip(L, s0, s1, g):
    """One upper window strip: dark glass in panes about 1.4 m wide."""
    return dict(s0=s0, s1=s1, z0=g + SILL, z1=g + HEAD, recess=0.15, cols=max(1, round((s1 - s0) / 1.4)), frame="frame_bronze")


def wall(kit, m, a, b, g, groups=(), ground=(), z0=0.0, top=TOP, hood=False, panel=False, mat=BRICK):
    """A wall in the building's bands. groups: (s0, s1) of upper window strips; ground: openings of the ground floor.

    panel: the ground floor is one brick panel set in the cream frame, with stepped corners (the tower's faces)."""
    L, _ = unit(a, b)
    zones = [(g + BAND1[0], g + BAND1[1], CREAM), (g + BAND2[0], g + BAND2[1], CREAM), (g + top - CAP, g + top, CREAM)]
    if z0 < BAND1[1]:
        lo = [dict(o) for o in ground]
        if panel:                                          # the brick panel, around any door in it (not over it)
            ds = sorted((o["s0"], o["s1"], o["z1"]) for o in ground if o.get("fill") == "door")
            pane = dict(z0=g, z1=g + BAND1[0], fill="blank", blank=mat, recess=0.15, frame=None, reveal=CREAM)
            edge = 0.5
            for d0, d1, dz in ds:
                lo.append(dict(pane, s0=edge, s1=d0))
                lo.append(dict(pane, s0=d0, s1=d1, z0=dz))
                edge = d1
            lo.append(dict(pane, s0=edge, s1=L - 0.5))
            for s, side in ((0.5, 1), (L - 0.5, -1)):
                for k in range(STEPS):
                    e = s + side * (STEPS - k) * STEP_W
                    block(kit, m, CREAM, a, b, min(s, e), max(s, e), g + BAND1[0] - (k + 1) * STEP_H, g + BAND1[0] - k * STEP_H, 0.0, 0.15)
        facade(kit, m, CREAM if panel else mat, a, b, g + z0, g + BAND1[1], lo, zones=zones)
    cuts = sorted(groups)
    s = 0.0                                                # the sill course: brick, with cream blocks at each strip's ends
    row = []
    for s0, s1 in cuts:
        e = min(1.2, 0.14 * (s1 - s0))
        row += [(s, s0, mat), (s0, s0 + e, CREAM), (s0 + e, s1 - e, mat), (s1 - e, s1, CREAM)]
        s = s1
    row.append((s, L, mat))
    zs = max(z0, BAND1[1])
    for s0, s1, mt in row:
        if s1 - s0 > 0.01 and zs < SILL:
            facade(kit, m, mt, at(a, b, s0), at(a, b, s1), g + zs, g + SILL, s_uv=s0)
    facade(kit, m, mat, a, b, g + max(z0, SILL), g + top, [strip(L, s0, s1, g) for s0, s1 in cuts], zones=zones)
    if hood:
        for s0, s1 in cuts:
            hood_over(kit, m, a, b, s0 - 0.15, s1 + 0.15, g)


def hood_over(kit, m, a, b, s0, s1, g, out=0.7, z_wall=7.78, z_edge=6.72):
    """A sloping dark metal hood over a window strip, with its two cheeks."""
    mt = kit.mat(HOOD)
    p = [(*at(a, b, s0), g + z_wall), (*at(a, b, s1), g + z_wall), (*at(a, b, s1, out), g + z_edge), (*at(a, b, s0, out), g + z_edge)]
    kit._slope(m, mt, [p[3], p[2], p[1], p[0]])
    _, d = unit(a, b)
    lo = [(*at(a, b, s0), g + z_edge), (*at(a, b, s1), g + z_edge)]
    m.tri(mt, (lo[0], p[3], p[0]), (-d[0], -d[1], 0), ((0, 0),) * 3)
    m.tri(mt, (lo[1], p[1], p[2]), (d[0], d[1], 0), ((0, 0),) * 3)
    m.quad(mt, lo[0], lo[1], p[2], p[3], (0, 0, -1))
    for k in range(1, int((s1 - s0) / 0.4)):               # the ribs, as thin raised seams
        q0, q1 = at(a, b, s0 + 0.4 * k), at(a, b, s0 + 0.4 * k, out)
        seam(kit, m, mt, (*q0, g + z_wall), (*q1, g + z_edge))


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


def parapet_back(kit, m, ring, skip, g, roof, top, mat=BRICK, cap=CREAM, t=0.3):
    """The inner faces of a parapet t thick, its top and the roof inside it."""
    n, inner = len(ring), inset(ring, t)
    for i in range(n):
        j = (i + 1) % n
        if i not in skip:
            facade(kit, m, mat, inner[j], inner[i], g + roof, g + top)
            m.quad(kit.mat(cap), (*ring[i], g + top), (*ring[j], g + top), (*inner[j], g + top), (*inner[i], g + top), (0, 0, 1))
    kit.cap(m, "roof_membrane", ring, g + roof, True)


def rail(kit, m, a, b, s0, s1, g, out=1.25, ends=(True, True)):
    """A black pipe railing along a wall (the ramp to the tower's west door); ends: which ends turn back to the wall
    (an open end is the way onto the ramp)."""
    for z in (0.55, 1.05):
        kit.beam(m, "steel_dark", (*at(a, b, s0, out), g + z), (*at(a, b, s1, out), g + z), 0.045, 0.045)
    k = max(2, round((s1 - s0) / 1.5))
    for i in range(k + 1):
        p = at(a, b, s0 + (s1 - s0) * i / k, out)
        kit.beam(m, "steel_dark", (*p, g), (*p, g + 1.05), 0.045, 0.045)
    for s, shut in zip((s0, s1), ends):
        if shut:
            kit.beam(m, "steel_dark", (*at(a, b, s, out), g + 1.05), (*at(a, b, s, 0.05), g + 1.05), 0.045, 0.045)


def build(kit):
    b = kit.building("Powers")
    fp = [(p["e"], p["n"]) for p in b["footprint"]]
    if len(fp) != len(O) or max(math.dist(p, q) for p, q in zip(fp, O)) > 0.05:
        raise ValueError("powers: the truth outline moved; this part is drawn on the outline of 16 Dec 2026")
    kit.replaces_building(b)
    kit.replaces("bldg_structure_lean_to_roof_on")
    g = kit.ground(-126.8, 210.0)
    bid = b["id"]
    m, hit = kit.mesh(), kit.mesh()

    # ---- main block and tower: walls on the outline ------------------------------------------------------------------
    nw = (TX0, O[0][1])                                    # where the north wall meets the tall block
    Ln, _ = unit(nw, O[1])
    wall(kit, m, nw, O[1], g, z0=-0.3, hood=True, groups=[(Ln - 19.3, Ln - 10.7), (Ln - 10.1, Ln - 0.61)],
         ground=[dict(s0=0.0, s1=2.7, z0=g - 0.3, z1=g + BAND1[0], fill="hole")])      # the entrance stands in front here (no
                                                                                       # sill over its floor)
    Lw, _ = unit(O[1], O[2])
    bay = (Lw - 0.61) / 4
    piers = [(i * bay, i * bay + 0.61) for i in range(5)]
    wall(kit, m, O[1], O[2], g, z0=BAND1[0], hood=True, groups=[(p[1], q[0]) for p, q in zip(piers, piers[1:])])
    wall(kit, m, O[2], O[3], g, z0=BAND1[0])
    for s0, s1 in piers:                                   # the piers the upper floor stands on, with stepped heads
        block(kit, m, CREAM, O[1], O[2], s0, s1, g, g + BAND1[0], 0.0, 0.6)
        for side, s in ((-1, s0), (1, s1)):
            if 0.01 < s < Lw - 0.01:
                for k in range(STEPS):
                    e = s + side * (STEPS - k) * STEP_W
                    block(kit, m, CREAM, O[1], O[2], min(s, e), max(s, e), g + BAND1[0] - (k + 1) * STEP_H, g + BAND1[0] - k * STEP_H, 0.0, 0.6)
    under = [O[1], O[2], (XW, O[2][1]), (XW, O[1][1])]
    kit.cap(m, CREAM, under, g + BAND1[0], False)          # the underside of the overhang
    kit.cap(m, "paving", under, g + 0.02, True)
    back0, back1 = (XW, O[1][1]), (XW, O[2][1])            # the ground-floor wall, 2.9 m behind the piers
    doors = [(Lw - 10.95, Lw - 9.99), (9.4, 10.36)]        # floor plan, exterior only: two flush doors
    low = [dict(s0=s0, s1=s1, z0=g + 0.02, z1=g + 2.13, fill="door", frame="frame_dark", recess=0.08) for s0, s1 in doors]
    low += [dict(s0=s0, s1=s1, z0=g + 1.85, z1=g + 2.55, recess=0.1, cols=5, frame="frame_bronze")
            for s0, s1 in ((piers[1][1] + 0.3, piers[2][0] - 0.3), (piers[2][1] + 0.3, piers[3][0] - 0.3))]
    facade(kit, m, BRICK, back0, back1, g, g + BAND1[0], low)
    facade(kit, m, BRICK, (XW, O[2][1]), O[3], g, g + BAND1[0])                         # (zero length when XW is the tower face)
    plinths = []
    for (p0, p1), (q0, q1) in zip(piers, piers[1:]):       # the low stepped cream plinth between the piers
        gaps = [d for d in [*doors, WALK_IN] if p1 < (d[0] + d[1]) / 2 < q0]
        gaps.sort()
        cut = [p1] + [v for d in gaps for v in (d[0] - 0.4, d[1] + 0.4)] + [q0]
        for s0, s1 in zip(cut[::2], cut[1::2]):
            plinths.append((s0, s1))
            block(kit, m, CREAM, O[1], O[2], s0, s1, g, g + 0.45, 0.0, 0.5)
            block(kit, m, CREAM, O[1], O[2], s0, s1, g, g + 0.22, 0.25, 0.0)
    T = O[3:9]                                             # the tower: five faces and the short east one
    for i, (p, q) in enumerate(zip(T, T[1:])):
        L, _ = unit(p, q)
        gr = []
        if i == 0:                                         # west face: a grey door 7.6 m from the south corner (plan), a railed ramp
            d0, d1 = L - 8.1, L - 7.14                     # the door (plan); its landing and the ramp run south from it
            gr = [dict(s0=d0, s1=d1, z0=g + 0.02, z1=g + 2.13, fill="door", door="door_grey", frame="frame_grey", recess=0.2)]
            r0, r1 = d0 - 0.4, L - 0.8                     # the railing runs from the door's north side, past the door, to
            rail(kit, m, p, q, d0 - 0.3, r1, g, ends=(True, False))   # near the south corner (seen, May 2024); the
            # north end meets the wall, so the way on is at the south end, the ramp's foot (inferred: one end must be open)
            kit.prism(m, "concrete_light", [at(p, q, r0, 0.0), at(p, q, r1, 0.0), at(p, q, r1, 1.25), at(p, q, r0, 1.25)],
                      g - 0.1, g + 0.025)                  # the landing and ramp, flush: no level step is known here
        wall(kit, m, p, q, g, groups=[(0.61, L - (1.22 if i == 0 else 0.61))], ground=gr, panel=True)
    wall(kit, m, O[8], O[9], g)                            # south wall east of the tower: no windows
    wall(kit, m, O[9], O[10], g)
    wall(kit, m, O[10], O[16], g, z0=LINK_ROOF)            # above the joining block's roof
    Le, _ = unit(O[16], O[17])
    east = [dict(s0=s0, s1=s1, z0=g + 0.25, z1=g + 2.6, recess=0.12, cols=5, rows=2, frame="frame_bronze")
            for s0, s1 in ((6.05, 11.7), (13.4, 20.5))]    # floor plan, exterior only: two glazed bays and four doors
    east += [dict(s0=s0, s1=s1, z0=g + 0.02, z1=g + 2.13, fill="door", frame="frame_dark", recess=0.1)
             for s0, s1 in ((11.85, 12.8), (21.05, 22.0), (Le - 4.75, Le - 2.35))]   # the north one a double door
    east += [dict(s0=5.1, s1=5.96, z0=g + 0.02, z1=g + 2.13, fill="door", door="glass_dark", frame="frame_bronze",
                  recess=0.12)]  # the glass door at the south end of the east face (plan; a walk meets it)
    wall(kit, m, O[16], O[17], g, groups=[(13.2, 21.4), (Le - 6.4, Le - 1.3)], ground=east)
    ne = (TX1, O[17][1])
    wall(kit, m, O[17], ne, g, ground=[dict(s0=5.6, s1=6.8, z0=g + 0.02, z1=g + 2.13, fill="door", door="door_grey",
                                            frame="frame_grey", recess=0.1)])
    main = [nw, *O[1:11], O[16], O[17], ne, (TX1, TY0), (TX0, TY0)]
    parapet_back(kit, m, main, {13, 14, 15}, g, ROOF, TOP)

    # ---- the tall block at the north-east ---------------------------------------------------------------------------
    tall = [(TX0, TY0), (TX1, TY0), ne, (TX0, O[17][1])]
    wall(kit, m, tall[0], tall[1], g, z0=ROOF, top=TALL_TOP)
    wall(kit, m, tall[1], tall[2], g, z0=ROOF, top=TALL_TOP)
    wall(kit, m, tall[2], tall[3], g, top=TALL_TOP)
    wall(kit, m, tall[3], (TX0, O[0][1]), g, top=TALL_TOP)
    wall(kit, m, (TX0, O[0][1]), tall[0], g, z0=ROOF, top=TALL_TOP)
    parapet_back(kit, m, tall, set(), g, TALL_ROOF, TALL_TOP)

    # ---- the entrance porch: a flat roof on the cream band, one pier with a stepped head ----------------------------
    px0, py0, py1, pv = -107.3, O[0][1], O[17][1], 230.6                               # west edge; the door wall stands at pv
    porch = [(px0, py0), (TX0, py0), (TX0, py1), (px0, py1)]
    kit.prism(m, CREAM, porch, g + BAND1[0], g + BAND1[1] - 0.1, top="roof_membrane")
    block(kit, m, CREAM, (px0, py1), (px0, py1 - 0.6), 0.0, 0.6, g, g + BAND1[0], 0.0, 0.6)
    for k in range(STEPS):
        w = (STEPS - k) * STEP_W
        zz = (g + BAND1[0] - (k + 1) * STEP_H, g + BAND1[0] - k * STEP_H)
        block(kit, m, CREAM, (px0, py1), (px0, py1 - 0.6), 0.6, 0.6 + w, *zz, 0.0, 0.6)
        block(kit, m, CREAM, (TX0, py1), (px0, py1), TX0 - px0 - 0.6 - w, TX0 - px0 - 0.6, *zz, 0.0, 0.6)
    glass = dict(z0=g + 0.05, z1=g + BAND1[0] - 0.05, recess=0.06, frame="frame_bronze")
    facade(kit, m, CREAM, (px0, pv), (px0, py0), g, g + BAND1[0], [dict(s0=0.1, s1=pv - py0 - 0.1, cols=2, rows=2, **glass)])
    facade(kit, m, CREAM, (TX0, pv), (px0, pv), g, g + BAND1[0],     # the porch's door (plan) and a side light
           [dict(s0=0.55, s1=1.51, z0=g + 0.02, z1=g + 2.2, fill="door", door="glass_dark", frame="frame_bronze",
                 recess=0.06),
            dict(s0=1.63, s1=TX0 - px0 - 0.15, cols=1, rows=2, **glass),
            dict(s0=0.55, s1=1.51, z0=g + 2.3, z1=glass["z1"], recess=0.06, frame="frame_bronze")])
    kit.cap(m, "paving", [(px0, pv), (TX0, pv), (TX0, py1), (px0, py1)], g + 0.02, True)   # the open porch, not the closed
                                                                                        # entrance behind its door

    # ---- the two-storey glazed block to Potter -----------------------------------------------------------------------
    link = [O[10], O[11], O[13], O[14], O[15], O[16]]
    lz = [(g + LINK_TOP - CAP, g + LINK_TOP, CREAM)]

    # Where each pane and door stands is the floor plan's (exterior only), laid on the truth outline (which follows the
    # building's move onto the lidar): the long sides three bays between piers and a glass door beside the main
    # block; the east end a double door between two panes. The one-storey wing that ran south from the east bay is gone
    # (2020): a walk meets that bay's south face, and Jih, 21 Dec 2026, says there are two (pairs of) doors here.
    def panes(spans, z0, z1, rows=2):
        return [dict(s0=s0, s1=s1, z0=g + z0, z1=g + z1, recess=0.12, cols=max(1, round((s1 - s0) / 1.5)), rows=rows,
                     frame="frame_bronze") for s0, s1 in spans]

    def glass_door(s0, s1, z0=0.02, **kw):
        z = g + z0
        out = [dict(s0=s0, s1=s1, z0=z, z1=z + 2.2, fill="door", door="glass_dark", frame="frame_bronze", recess=0.12,
                    cols=2 if s1 - s0 > 1.3 else 1, **kw)]
        return out + ([dict(s0=s0, s1=s1, z0=z + 2.27, z1=g + 3.0, recess=0.12, frame="frame_bronze")] if z0 < 1 else [])
    sx, nx = -link[0][0], link[4][0]                       # along the south face from the west, the north one from the east
    long_bays = [(-86.99, -83.44), (-82.83, -78.26), (-77.65, -73.08)]
    door_w = (-87.96, -87.04)                              # the doors at the main block, one on either long side
    s_of = lambda a, b: (a + sx, b + sx)
    n_of = lambda a, b: (max(0.06, nx - b), nx - a)
    sbays, nbays = [s_of(*q) for q in long_bays], [n_of(*q) for q in long_bays]
    stub = s_of(-72.53, -69.71)                            # the east bay's south face
    mid = (stub[0] + stub[1]) / 2
    south = (panes(sbays, 0.12, 3.0) + glass_door(*s_of(*door_w)) + panes(sbays + [stub], 4.0, 6.7)
             + panes([(stub[0], mid - 0.97), (mid + 0.97, stub[1])], 0.12, 3.0) + glass_door(mid - 0.91, mid + 0.91))
    east = panes([(0.40, 1.84), (3.46, 4.94)], 0.12, 3.0) + glass_door(1.89, 3.41) + panes([(0.25, 4.36)], 4.0, 6.7)
    north = panes(nbays, 0.12, 3.0) + glass_door(*n_of(*door_w)) + panes(nbays, 4.0, 6.7)
    into_potter = glass_door(1.28, 2.79, z0=LINK_FLOOR + 0.02, leaf=True)     # upstairs: double doors into Potter
    facade(kit, m, CREAM, link[0], link[1], g, g + LINK_TOP, south, zones=lz)
    facade(kit, m, CREAM, link[1], link[2], g, g + LINK_TOP, east, zones=lz)
    facade(kit, m, CREAM, link[2], link[3], g, g + LINK_TOP, into_potter, zones=lz)
    facade(kit, m, CREAM, link[3], link[4], g, g + LINK_TOP, zones=lz)
    facade(kit, m, CREAM, link[4], link[5], g, g + LINK_TOP, north, zones=lz)
    kit.cap(m, "roof_membrane", link, g + LINK_ROOF, True)
    for i in (0, 1, 2, 3, 4):
        facade(kit, m, CREAM, link[i + 1], link[i], g + LINK_ROOF, g + LINK_TOP)

    # ---- on the roof ---------------------------------------------------------------------------------------------------
    pent = [(-110.2, 215.0), (-97.5, 215.0), (-97.5, 220.0), (-110.2, 220.0)]
    kit.prism(m, "metal_ribbed_pale", pent, g + ROOF, g + 12.5, top="roof_membrane")
    kit.box(m, "steel_grey", (-95.6, 231.1, g + ROOF + 0.55), (3.0, 6.6, 1.1))         # the chiller, eight fans on top
    for i in range(8):
        kit.cyl(m, "steel_dark", (-96.35 + 1.5 * (i % 2), 228.65 + 1.63 * (i // 2), g + ROOF + 1.1), 0.6, 0.06, 8)
    kit.node("lmk_powers_walls", m, "building", building_id=bid)

    # ---- the lean-to roof along the east wall, over the walk ---------------------------------------------------------
    lean = kit.mesh()
    seam_mat = kit.mat(SEAM)
    x0, x1, y0, y1, za, zb = -88.31, -86.4, 197.45, 233.8, g + 4.1, g + 3.1
    kit._slope(lean, seam_mat, [(x1, y0, zb), (x1, y1, zb), (x0, y1, za), (x0, y0, za)])
    lean.quad(seam_mat, (x0, y0, za - 0.12), (x0, y1, za - 0.12), (x1, y1, zb - 0.12), (x1, y0, zb - 0.12), (-0.46, 0, -0.89))
    lean.quad(seam_mat, (x1, y0, zb - 0.12), (x1, y1, zb - 0.12), (x1, y1, zb), (x1, y0, zb), (1, 0, 0))
    for y, ny in ((y0, -1), (y1, 1)):
        q = [(x0, y, za - 0.12), (x1, y, zb - 0.12), (x1, y, zb), (x0, y, za)]
        lean.quad(seam_mat, *(q if ny < 0 else q[::-1]), (0, ny, 0))
    for k in range(1, int((y1 - y0) / 0.45)):
        seam(kit, lean, seam_mat, (x0, y0 + 0.45 * k, za), (x1, y0 + 0.45 * k, zb))
    for k in range(9):                                     # plain steel brackets off the wall, one every 4.5 m
        y = y0 + 0.2 + (y1 - y0 - 0.4) * k / 8
        kit.beam(lean, "steel_grey", (x0, y, za - 0.75), (x1 - 0.1, y, zb - 0.16), 0.06, 0.08)
    kit.node("lmk_powers_lean_to", lean, "canopy", building_id=bid)

    # ---- collision: the plain blocks ----------------------------------------------------------------------------------
    # under the west overhang it is open between the piers (it was shut along the truth outline until 25 Dec 2026)
    kit.prism(hit, "steel_grey", [nw, (XW, O[1][1]), (XW, O[2][1]), *O[3:11], O[16], O[17], ne, (TX1, TY0), (TX0, TY0)], g, g + BAND1[0])
    kit.prism(hit, "steel_grey", main, g + BAND1[0], g + TOP)
    for s0, s1 in piers:
        block(kit, hit, "steel_grey", O[1], O[2], s0, s1, g, g + BAND1[0], 0.0, 0.6)
    for s0, s1 in plinths:
        block(kit, hit, "steel_grey", O[1], O[2], s0, s1, g, g + 0.45, 0.0, 0.5)
    kit.prism(hit, "steel_grey", tall, g, g + TALL_TOP)
    kit.prism(hit, "steel_grey", link, g, g + LINK_TOP)
    kit.box(hit, "steel_grey", (px0 + 0.3, py1 - 0.3, g + BAND1[0] / 2), (0.6, 0.6, BAND1[0]))
    kit.prism(hit, "steel_grey", porch, g + BAND1[0], g + BAND1[1])
    # the porch is open to the north and west (Street View Jul 2011); the lobby behind it is the block below
    kit.prism(hit, "steel_grey", [(px0, py0), (TX0, py0), (TX0, pv), (px0, pv)], g, g + BAND1[0])
    kit.prism(hit, "steel_grey", [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], zb - 0.12, za)
    kit.collider("lmk_powers_collision", hit, building_id=bid)
    kit.open_front(bid, under, "floor plan, exterior only: the ground-floor wall stands 2.9 m behind five piers; walks meet both ends "
                   "of the covered way on the 2023 15 cm aerial")
    kit.open_front(bid, [(O[18][0], pv), (TX0, pv), (TX0, O[18][1]), O[18]], "Street View Jul 2011: a recessed porch with one square pier")

    lid = "2018 lidar (USGS 3DEP, public domain), returns per part"
    kit.note("roof 8.7 m, parapet top 9.7 m; tall north-east block roof 12.3, top 13.25 m, x -104.6..-97.2 from y 227.4; "
             "joining block roof 7.4 m; porch roof 4.2 m; penthouse top 12.5 m", lid, "measured")
    kit.note("lean-to roof 4.1 m at the wall to 3.1 m at x -86.4, y 197.45..233.8", lid + "; Street View Jul 2011 in words", "measured")
    kit.note("bands: brick to 2.77, cream to 4.3, sill 5.25, head 6.6, cream 7.8..8.8, cream cap; stepped pier heads of four "
             "0.27 x 0.24 m steps; cream blocks under the ends of each window strip", "walking-tour frame of 18 Jul 2023, "
             "scaled to the lidar height", "seen")
    kit.note("upper floor overhanging the west side by 2.9 m on five piers; where the window strips, the glazed bays of the "
             "east wall and of the joining block, and the doors are", "floor plan, exterior only", "stated")
    kit.note("doors moved 0.3 to 1.1 m along their walls onto the plan's swings: the east face's south glass door and its "
             "solid door at 21 m, the porch door, the tower's grey west door (7.6 m from the south corner, not 6.5)",
             "floor plan, exterior only (door swings on the outer wall)", "measured")
    kit.note("the tower's west door: a single solid grey door; a black pipe railing that starts at the door's north side, "
             "turned back to the wall there, and runs in front of the door and along the wall to near the south corner, "
             "with a lower sloping rail (a ramp down the wall); a pale raised concrete edge under it",
             "Street View May 2024 from two places on Woodmar Ave, in words (worlds_src/street_view/pass3_guesses.yaml "
             "sv3-01)", "seen")
    kit.note("the tower's west door: the railing 1.25 m out; the way onto the ramp at its south end (inferred: the north "
             "end meets the wall); landing and ramp drawn flush, their levels not known", "chosen", "guess")
    kit.note("the joining block's doors: a glass door on either long side beside the main block, a double door in the middle of "
             "the east end, a double door upstairs into Potter", "floor plan, exterior only (door swings on the outer wall)",
             "measured")
    kit.note("the double door in the south face of the joining block's east bay, where the wing stood until 2020",
             "a walk meets the wall here (2023 aerial); Jih, 21 Dec 2026: two doors here; its kind and width chosen", "stated")
    kit.note("the joining block's upper floor 3.95 m above the ground, level with Potter's", "chosen: its doors into Potter "
             "are level on the plan; the glass there starts at 4.0 m", "guess")
    kit.note("sloping dark hoods over the west and north strips: 0.7 m out, 7.8 down to 6.7 m", "Street View May 2024 in "
             "words; lidar returns at 6.8..7.8 m outside the west wall", "seen")
    kit.note("porch: one cream pier, glazed entrance set 1.8 m in front of the north wall", "Street View Jul 2011 in words; "
             "floor plan, exterior only", "seen")
    kit.note("the low cream plinth between the west piers and its gaps at the doors; brackets under the lean-to; the "
             "east wall above the lean-to; the colours", "chosen", "guess")
