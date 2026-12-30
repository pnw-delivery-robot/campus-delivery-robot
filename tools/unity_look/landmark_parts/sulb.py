"""Student Union and Library Building, the whole building.

Orange-red brick piers the full height of the long sides with pale panels and dark slits between them, a tan
ribbed band under the roof, the open walkway along the north side (the cart's route starts there), the glazed
south entrances under their low roof, the curved drop-off roof on square brick piers, the dock roof, the roof
plant block, the silver sculpture in the loop (its flagpole is drawn by signs.py). Walls, the open floor, its eight piers, the south
pier row and the low roof stand where the truth layer has them. Heights: 2018 lidar. Where slits, windows and
doors are along the outer wall: "floor plan, exterior only". The rest: public photos and the 2023 aerial, looked
at, never copied. Simulation only.
"""
import importlib.util
import math
from pathlib import Path

import numpy as np

_s = importlib.util.spec_from_file_location("sulb_between", Path(__file__).with_name("_between.py"))
assert _s and _s.loader
bt = importlib.util.module_from_spec(_s)
_s.loader.exec_module(bt)

PIER_BRICK = "brick_buff@0.76,0.33,0.28"  # orange-red, the piers
BRICK = "brick_buff@0.76,0.42,0.36"      # the walls: lighter and more orange than the campus's red-brown brick
PANEL, RIB, CONC = "sulb_panel", "metal_ribbed_tan", "sulb_panel"
PANEL_RGB = (0.66, 0.64, 0.56)           # smooth pale cream panels, the edge beam and the roof edges
WHITE = (0.80, 0.79, 0.75)
JOINT = (0.42, 0.40, 0.35)
LOUVRE = (0.20, 0.20, 0.21)
# heights above the ground at the building (lidar, +/- 0.15 m, unless a note says otherwise)
CLEAR, CEIL, DECK = 3.05, 3.40, 4.30     # under the edge beam (the truth layer keeps 3.0 clear), soffit, beam top
BAND, ROOF, TOP = 12.3, 13.3, 14.0       # foot of the ribbed band (seen), roof, parapet
E_ROOF, E_TOP, WELL = 11.3, 11.6, 8.7    # east block; the sunk roof of its north part
PH = (-25.5, 16.0, -17.0, 3.5, 17.65)    # roof plant block: x0, x1, y0, y1, top
# The seven walkway piers of the truth layer (worlds_src/pnw_hammond_building_details.yaml), which the cart's clear
# way is built on, and an eighth in the wall east of the walkway's end. The real building has twelve at 7.95 m from -48.4 to 38.8 ("floor plan, exterior
# only", and counted on the 2023 aerial): a change for the truth layer first, then this one line.
PIERS_N = tuple(round(-49.05 + 10.0857 * i, 2) for i in range(8)) + (30.55, 39.55)
PIERS_BACK = (-40.6, -32.6, -24.7, -16.8, -8.9)       # on the walkway's back wall: "floor plan, exterior only"
WEST_BAY = 12.2                           # south edge of the west wall's panel bay
PIERS_S = (-49.05, -41.1, -33.1, -25.15, -17.2)      # south side, west part: free of the truth layer, so the real ones
S_PANEL_END = -9.55                                   # east of here the south wall is plain brick
PIER, SLIT, SET = 0.9, 0.6, 0.2          # pier width, slit width, panels set back behind the pier faces
# truth layer: the piers under the low south roof
ROW_S = dict(y=-32.95, x=(-1.65, 6.28, 14.21, 22.14, 28.16, 34.18, 40.2))
# the one-storey glazed front between the first four of them (the truth layer's `low_parts`): the two south entrances'
# lobbies
# and the bay between. "Floor plan, exterior only": x0, x1, its glass line; over it the low roof (2018 lidar), whose
# underside
# is its ceiling
FRONT = (-1.8, 22.3, -32.55)
FRONT_DOORS = ((-0.12, 1.76), (2.92, 4.80), (15.72, 17.60), (18.77, 20.65))
FRONT_GLASS = ((-1.1, -0.2, 1), (1.84, 2.84, 1), (4.88, 5.75, 1), (6.8, 13.7, 6), (14.75, 15.64, 1),
               (17.68, 18.69, 1), (20.73, 21.6, 1))
LOW_ROOF = (-2.0, 41.0, -41.0, -32.5, 3.0, 3.5)       # truth layer outline; underside (truth), top (lidar)
ARC = dict(c=(51.9, -52.4), r0=11.9, r1=17.2, a0=5.0, a1=155.0, top=4.85, deep=0.9, pier_r=16.75,
           piers=(10.0, 27.5, 45.0, 62.5, 78.0, 91.0, 119.5, 135.0, 150.0))     # clear of the route graph's walks
PAD, PAD_R = (51.0, -54.4), 1.85         # the sculpture's round pad, 2023 aerial
RAMP_UP = 0.82                  # m: the landing at the east door over the service court (2018 lidar: 0.80 to 0.91)
DOOR_E = -8.6                   # the east door's middle, between the two lean-tos (the bay is open to the sky and paved, 2018 lidar)
LANDING = (55.02, 59.3, -10.98, -6.22)                  # x0, x1, y0, y1
# the ramp's middle line from the landing to its foot (2023 aerial, +/- 0.2 m; its last 3 m by the wall up to 0.9 m north of the
# photo's, where the truth layer's south lean-to stands in the way)
RAMP = ((59.3, -10.05), (60.3, -10.3), (61.5, -10.4), (62.5, -10.2), (63.4, -9.75), (64.1, -9.0), (64.65, -8.0), (65.05, -6.9), (65.3, -5.6),
        (65.3, -3.9))
WALL_Y, WALL = -3.7, ((59.3, 0.82), (61.2, 0.53), (62.9, 0.37), (63.8, 0.25), (64.3, 0.08))    # the wall along the court: x, height of the bed behind
BANK = (3.0, 3.0, 3.0, 2.8, 2.2, 1.4, 0.7, 0.3, 0.1, 0.1)                                      # m the lawn takes to fall from the ramp's outer edge
LAWN = (0.085, 0.137, 0.03)      # the ground layer's grass as one colour


def op(p0, p1, a, b, z0, z1, **kw):
    """An opening of kit.facade given by coordinates along an east-west or north-south wall."""
    i = 0 if abs(p1[0] - p0[0]) > abs(p1[1] - p0[1]) else 1
    s0, s1 = sorted((abs(a - p0[i]), abs(b - p0[i])))
    return dict(s0=s0, s1=s1, z0=z0, z1=z1, **kw)


def facade(kit, m, mat, p0, p1, z0, z1, ops=(), **kw):
    """kit.facade, with the frames and mullions of the openings drawn as their front faces only (a sixth of the
    triangles of the kit's whole boxes, the same look)."""
    kit.facade(m, mat, p0, p1, z0, z1, [q if kit.door_like(q, p0, p1) else dict(q, frame=None) for q in ops], **kw)
    L = math.dist(p0, p1)
    d = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
    yaw = math.degrees(math.atan2(d[1], d[0]))
    for q in ops:
        fr = q.get("frame", "frame_black")
        if not fr or q.get("fill") == "hole" or kit.door_like(q, p0, p1):   # a door with leaves: the kit draws its frame
            continue
        s0, s1, a, b = max(0.0, q["s0"]), min(L, q["s1"]), max(z0, q["z0"]), min(z1, q["z1"])
        fw, r = q.get("fw", 0.05), q.get("recess", 0.12)
        fd, cols, rows = min(0.06, r), int(q.get("cols", 1)), int(q.get("rows", 1))

        def P(s, z):
            return (p0[0] + s * d[0] + (r - fd / 2) * d[1] * -1, p0[1] + s * d[1] + (r - fd / 2) * d[0], z)
        for i in range(cols + 1):
            kit.box(m, fr, P(s0 + fw / 2 + (s1 - s0 - fw) * i / cols, (a + b) / 2), (fw, fd, b - a), yaw, faces=((0, -1, 0),))
        for j in range(rows + 1):
            kit.box(m, fr, P((s0 + s1) / 2, a + fw / 2 + (b - a - fw) * j / rows), (s1 - s0, fd, fw), yaw, faces=((0, -1, 0),))


def parapet(kit, m, ring, z0, z1, mat, skip=()):
    """The inner face of a parapet and its pale coping, round a counter-clockwise ring."""
    for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
        if i in skip:
            continue
        L = math.dist(a, b)
        n = (-(b[1] - a[1]) / L * 0.3, (b[0] - a[0]) / L * 0.3)          # 0.3 m inside the outer face
        kit.facade(m, mat, (b[0] + n[0], b[1] + n[1]), (a[0] + n[0], a[1] + n[1]), z0, z1)
        yaw = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        # 0.2 m out over the wall and 0.05 m in past the inner face, or one looks down between the two
        mid = ((a[0] + b[0]) / 2 + n[0] / 4, (a[1] + b[1]) / 2 + n[1] / 4, z1 + 0.02)
        kit.box(m, "aluminium", mid, (L + (0.4 if abs(n[1]) > 0.1 else -0.7), 0.55, 0.08), yaw)


def arc_slab(kit, m, c, r0, r1, a0, a1, z0, z1, side, top, under, n=30):
    """A flat roof in the shape of a piece of a ring, a0..a1 degrees counter-clockwise from east."""
    side, top, under = kit.mat(side), kit.mat(top), kit.mat(under)

    def P(r, a, z):
        return (c[0] + r * math.cos(a), c[1] + r * math.sin(a), z)
    for i in range(n):
        t0, t1 = (math.radians(a0 + (a1 - a0) * k / n) for k in (i, i + 1))
        tm = (t0 + t1) / 2
        m.quad(top, P(r0, t0, z1), P(r1, t0, z1), P(r1, t1, z1), P(r0, t1, z1), (0, 0, 1))
        m.quad(under, P(r0, t1, z0), P(r1, t1, z0), P(r1, t0, z0), P(r0, t0, z0), (0, 0, -1))
        m.quad(side, P(r1, t0, z0), P(r1, t1, z0), P(r1, t1, z1), P(r1, t0, z1), (math.cos(tm), math.sin(tm), 0))
        m.quad(side, P(r0, t1, z0), P(r0, t0, z0), P(r0, t0, z1), P(r0, t1, z1), (-math.cos(tm), -math.sin(tm), 0))
    for t, s in ((math.radians(a0), 1), (math.radians(a1), -1)):
        q = [P(r0, t, z0), P(r1, t, z0), P(r1, t, z1), P(r0, t, z1)]
        m.quad(side, *(q if s > 0 else q[::-1]), (s * math.sin(t), -s * math.cos(t), 0))


def sculpture(kit, m, base, mat):
    """The silver sculpture: a post, a crumpled knot, a twisting blade that leans as it rises, a needle."""
    b = np.array(base, float)
    kit.cyl(m, mat, b, 0.16, 0.5, 10)
    rng = np.random.default_rng(7)
    for k in range(10):                                    # the knot, 0.4 to 2.5 m
        c = b + np.array([0.14 * math.cos(2.4 * k), 0.14 * math.sin(2.4 * k), 0.55 + 0.2 * k])
        R = np.linalg.qr(rng.normal(size=(3, 3)))[0]
        kit.box(m, mat, c, (0.62 - 0.02 * k, 0.46, 0.34), R=R)
    path = [(0.0, 0.0, 2.3), (0.10, 0.05, 3.0), (0.30, 0.12, 3.7), (0.55, 0.20, 4.3), (0.78, 0.27, 4.9), (0.98, 0.34, 5.5)]
    for k, (p, q) in enumerate(zip(path, path[1:])):       # the blade
        up = (math.cos(0.8 * k), math.sin(0.8 * k), 0.2)
        e = (np.array(q) - np.array(p)) * 0.08
        kit.beam(m, mat, b + np.array(p) - e, b + np.array(q) + e, 0.50 - 0.075 * k, 0.16 - 0.015 * k, up=up)
    kit.beam(m, mat, b + np.array(path[-1]), b + np.array((1.75, 0.6, 7.5)), 0.035, 0.035)


def east_ramp(kit, low, hit, roof, XE, Z, g):
    """The curved ramp from the service court up round a planted bed to the landing between the two lean-tos, and the door there."""
    P = np.array(RAMP, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    top = [(x, y, Z(0.01) + (RAMP_UP - 0.01) * (1 - t / s[-1])) for (x, y), t in zip(P, s)]
    inner, outer = kit.way((low, hit), "concrete_light", top, 1.8, g - 0.2)
    x0, x1, y0, y1 = LANDING
    kit.flight((low, hit), "concrete_light", (x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2), y1 - y0, Z(RAMP_UP), Z(RAMP_UP), g - 0.2)
    inner, outer = (inner, outer) if inner[-1][0] < outer[-1][0] else (outer, inner)
    for e, f in ((inner, outer), (outer, inner)):
        kit.pipe_rail(low, [tuple(p + (q - p) * (0.06, 0.06, 0) / 1.8) for p, q in zip(e, f)])
    # the bed inside the bend lies as high as the ramp beside it and falls to a low wall at the court (2018 lidar, m over the court)
    X = np.linspace(x1, WALL[-1][0], len(P))
    wall = np.c_[X, np.full(len(P), WALL_Y), [Z(h) for h in np.interp(X, *zip(*WALL))]]
    kit.way((low, hit), "concrete_light", [(x, y - 0.1, z + 0.08) for x, y, z in wall], 0.2, g - 0.2, ramp=False)
    edge = inner - (0, 0, 0.03)
    kit.ruled((low,), "mulch", wall - (0, 0.2, 0), edge)
    for i, t in enumerate(np.linspace(0.06, 0.94, 22)):            # shrubs, a sunflower's even spread
        k = t * (len(P) - 1)
        a, b = (np.array([np.interp(k, range(len(P)), L[:, c]) for c in range(3)]) for L in (wall - (0, 0.2, 0), edge))
        p = a + (b - a) * (0.2 + 0.6 * (i * 0.618 % 1))
        if np.linalg.norm(b - a) > 1.6:
            room = float(np.linalg.norm(inner[:, :2] - p[:2], axis=1).min()) - 0.15      # clear of the ramp's inner rail
            if room > 0.25:
                bt.dome(kit, low, "shrub_green", tuple(p - (0, 0, 0.03)), min(room, 0.5 + 0.1 * (i % 3)), 0.55 + 0.1 * (i % 4))
    # outside the bend the lawn falls away from it
    out = np.array([o + (o - n) / 1.8 * (r, r, 0) for o, n, r in zip(outer, inner, BANK)])
    out[:, 2] = g - 0.02
    kit.ruled((low,), LAWN, outer - (0, 0, 0.03), out)
    kit.prism(roof, "concrete_light", [(XE, DOOR_E - 1.0), (XE + 1.6, DOOR_E - 1.0), (XE + 1.6, DOOR_E + 1.0), (XE, DOOR_E + 1.0)],
              Z(RAMP_UP + 2.4), Z(RAMP_UP + 2.6))


def build(kit):
    b = kit.building("Student Union")
    kit.replaces_building(b)
    bid, g = b["id"], float(b["ground_u"])
    fp = [(p["e"], p["n"]) for p in b["footprint"]]
    X0, X1, XE = fp[0][0], fp[3][0], fp[1][0]
    Y0, YE, YN = fp[0][1], fp[2][1], fp[4][1]
    og = b["open_ground_floor"][0]
    # the walkway's back wall, west to east: a long wall, a block that projects from it, the main entrance's bay, the end wall
    ox = [(q["e"], q["n"]) for q in og["outline"]]
    YB, YM, XEND = ox[0][1], ox[4][1], ox[5][0]
    (BX0, YP), BX1 = ox[2], ox[3][0]
    floor = [[(X0, YB), (BX0, YB), (BX0, YN), (X0, YN)], [(BX0, YP), (BX1, YP), (BX1, YN), (BX0, YN)],
             [(BX1, YM), (XEND, YM), (XEND, YN), (BX1, YN)]]
    doors = {d["name"]: d for d in b["doors"]}

    def Z(h):
        return g + h
    white, joint = kit.mat(WHITE), kit.mat(JOINT)
    kit.mats.defs[PANEL] = dict(tex=None, rgba=[*PANEL_RGB, 1.0], metal=0.0, rough=0.85, tile=None, size="",
                                source="flat PBR colour: smooth pale cream precast panel")
    silver = "sulb_sculpture"
    kit.mats.defs[silver] = dict(tex=None, rgba=[0.74, 0.75, 0.76, 1.0], metal=0.7, rough=0.32, tile=None, size="",
                                 source="flat PBR colour: silver-white metal")
    walls, low, roof, hit = kit.mesh(), kit.mesh(), kit.mesh(), kit.mesh()
    glass = dict(recess=0.12, frame="frame_dark", fw=0.06)
    slit = dict(recess=0.10, frame="frame_dark", fw=0.05)

    def slits(p0, p1, piers, lo, hi):
        out = []
        for x in piers:
            for a, c in ((x - PIER / 2 - SLIT, x - PIER / 2), (x + PIER / 2, x + PIER / 2 + SLIT)):
                if lo < a and c < hi:
                    out.append(op(p0, p1, a, c, Z(DECK + 0.2), Z(BAND), **slit))
        return out

    def panel_joints(y, n_out, piers, lo, hi):
        """Each panel bay in three, with one level joint (seen on the north side)."""
        edges = [lo] + [x for x in piers if lo < x < hi] + [hi]
        for a, c in zip(edges, edges[1:]):
            a, c = a + PIER / 2 + SLIT, c - PIER / 2 - SLIT
            if c - a < 2.0:
                continue
            for k in (1, 2):
                kit.box(walls, joint, (a + (c - a) * k / 3, y + 0.005 * n_out, Z((DECK + BAND) / 2)), (0.04, 0.02, BAND - DECK))
            kit.box(walls, joint, ((a + c) / 2, y + 0.005 * n_out, Z(8.4)), (c - a, 0.02, 0.04))

    # -- north side: panels and slits set back between full-height piers, the band over them ------------------
    yp = YN - SET
    p0, p1 = (X1, yp), (X0, yp)
    facade(kit, walls, PANEL, p0, p1, Z(DECK), Z(BAND), slits(p0, p1, PIERS_N, X0, X1))
    panel_joints(yp, 1, PIERS_N, X0 - PIER / 2 - SLIT, X1 + PIER / 2 + SLIT)
    for x in PIERS_N:
        kit.box(walls, PIER_BRICK, (x, YN - PIER / 2, Z(BAND / 2)), (PIER, PIER, BAND))
    # ground floor east of the walkway: three glazed bays between the piers over a brick apron
    p0, p1 = (X1, yp), (XEND, yp)
    bays = [op(p0, p1, a + PIER / 2, c - PIER / 2, Z(0.9), Z(CLEAR), cols=5, **glass)
            for a, c in zip((XEND - 0.45,) + PIERS_N[7:], PIERS_N[7:])]
    facade(kit, walls, BRICK, p0, p1, g, Z(DECK), bays, zones=[(Z(CLEAR), Z(DECK), CONC)])
    # -- west side --------------------------------------------------------------------------------------------
    p0, p1 = (X0, YN), (X0, Y0)
    bay = [op(p0, p1, WEST_BAY + 0.1, YN - PIER, Z(DECK), Z(BAND), fill="blank", blank=PANEL, recess=SET, frame=None)]
    facade(kit, walls, BRICK, p0, p1, Z(DECK), Z(TOP), bay, zones=[(Z(BAND), Z(TOP), RIB)])
    for y in (WEST_BAY + 0.1 + SLIT / 2, YN - PIER - SLIT / 2):
        kit.box(walls, "glass_dark", (X0 + SET - 0.01, y, Z((DECK + BAND) / 2 + 0.1)), (0.03, SLIT, BAND - DECK - 0.2))
    p0, p1 = (X0, YB), (X0, Y0)
    roll = dict(fill="door", door="door_overhead", recess=0.15, frame="frame_dark", rows=5, leaf=True, swing="up")
    dock = [op(p0, p1, -3.85, -1.65, Z(1.2), Z(3.7), **roll),    # the dock's doors open, on its 1.2 m platform
            op(p0, p1, -1.45, 0.75, Z(1.2), Z(3.7), **roll),
            op(p0, p1, -5.01, -4.11, Z(1.2), Z(3.3), fill="door", door="door_light", recess=0.1, frame="frame_dark",
               leaf=True),
            op(p0, p1, 1.08, 1.98, Z(1.2), Z(3.3), fill="door", door="door_dark", recess=0.1, frame="frame_dark",
               leaf=True)]                                         # north of the roll-up doors (floor plan): dark (seen)
    facade(kit, walls, BRICK, p0, p1, g, Z(DECK), dock)
    # -- south side -------------------------------------------------------------------------------------------
    ys = Y0 + SET
    p0, p1 = (X0, ys), (S_PANEL_END, ys)
    facade(kit, walls, BRICK, p0, p1, g, Z(BAND), slits(p0, p1, PIERS_S + (S_PANEL_END + PIER / 2,), X0, S_PANEL_END),
               zones=[(Z(DECK), Z(BAND), PANEL)])
    panel_joints(ys, -1, PIERS_S, X0 - PIER / 2 - SLIT, S_PANEL_END + SLIT)
    for x in PIERS_S:
        kit.box(walls, PIER_BRICK, (x, Y0 + PIER / 2, Z(BAND / 2)), (PIER, PIER, BAND))
    facade(kit, walls, BRICK, (S_PANEL_END, ys), (S_PANEL_END, Y0), g, Z(BAND))
    p0, p1 = (S_PANEL_END, Y0), (X1, Y0)
    fx0, fx1, fy = FRONT
    south = [op(p0, p1, fx0, fx1, g, Z(LOW_ROOF[4]), fill="hole", frame=None, recess=0.0)]    # open into the glazed front
    south += [op(p0, p1, a, c, Z(1.0), Z(2.25), **glass) for a, c in
              ((23.7, 24.9), (26.1, 27.4), (28.6, 29.8), (32.2, 33.5), (34.5, 35.8))]
    facade(kit, walls, BRICK, p0, p1, g, Z(BAND), south, zones=[(Z(2.9), Z(LOW_ROOF[4]), CONC)])
    k0, k1, hd = Z(0.35), Z(2.75), Z(2.2)                   # the front: glass on a low brick kerb under a pale fascia
    lr = [(Z(0.35), Z(2.75), "frame_dark"), (Z(2.75), Z(LOW_ROOF[4]), PANEL)]
    p0, p1 = (fx0, fy), (fx1, fy)
    front = [op(p0, p1, a, c, k0, k1, cols=n, **glass) for a, c, n in FRONT_GLASS]
    for a, c in FRONT_DOORS:                               # two entrances of two double doors
        front.append(op(p0, p1, a, c, Z(0.02), hd, cols=2, recess=0.14, frame="frame_dark", fw=0.09, leaf=True))
        front.append(op(p0, p1, a, c, hd + 0.06, k1, **glass))
    facade(kit, walls, BRICK, p0, p1, g, Z(LOW_ROOF[4]), front, zones=lr)
    for p0, p1 in (((fx0, Y0), (fx0, fy)), ((fx1, fy), (fx1, Y0))):            # its two ends
        facade(kit, walls, BRICK, p0, p1, g, Z(LOW_ROOF[4]), [op(p0, p1, fy + 0.5, Y0 - 0.12, k0, k1, **glass)], zones=lr)
    bump = [(fx0, fy), (fx1, fy), (fx1, Y0), (fx0, Y0)]
    kit.prism(walls, PANEL, bump, Z(LOW_ROOF[4]), Z(LOW_ROOF[5]), top="roof_membrane", bottom=white)
    kit.cap(walls, "paving", bump, Z(-0.06), True)          # a floor to see through the glass, just under an interior's own
    facade(kit, walls, RIB, (X0, Y0), (X1, Y0), Z(BAND), Z(TOP))
    kit.cap(walls, RIB, [(X0, Y0), (S_PANEL_END, Y0), (S_PANEL_END, ys), (X0, ys)], Z(BAND), False)
    # -- the band on the north, the notch, the east block -----------------------------------------------------
    facade(kit, walls, RIB, (X1, YN), (X0, YN), Z(BAND), Z(TOP))
    kit.cap(walls, RIB, [(X0, yp), (X1, yp), (X1, YN), (X0, YN)], Z(BAND), False)
    p0, p1 = (X1, YE), (X1, YN)
    notch = [op(p0, p1, 11.6, YN - PIER - 0.1, Z(0.35), Z(2.9), cols=4, **glass),
             op(p0, p1, 10.5, 11.4, Z(0.01), Z(2.15), fill="door", recess=0.1, frame="frame_dark"),
             op(p0, p1, 10.6, YN - PIER, Z(DECK), Z(BAND), fill="blank", blank=PANEL, recess=SET, frame=None)]
    facade(kit, walls, BRICK, p0, p1, g, Z(TOP), notch, zones=[(Z(BAND), Z(TOP), RIB)])
    for y in (10.6 + SLIT / 2, YN - PIER - SLIT / 2):
        kit.box(walls, "glass_dark", (X1 - SET + 0.01, y, Z((DECK + BAND) / 2 + 0.1)), (0.03, SLIT, BAND - DECK - 0.2))
    facade(kit, walls, BRICK, (X1, Y0), (X1, YE), Z(E_ROOF), Z(TOP), zones=[(Z(BAND), Z(TOP), RIB)])
    eband = [(Z(E_TOP - 1.5), Z(E_TOP), RIB)]
    facade(kit, walls, BRICK, (XE, YE), (X1, YE), g, Z(E_TOP), zones=eband)
    facade(kit, walls, BRICK, (X1, Y0), (XE, Y0), g, Z(E_TOP), zones=eband)
    p0, p1 = (XE, Y0), (XE, YE)
    lv = [op(p0, p1, a, a + 3.0, Z(5.6), Z(7.4), fill="blank", blank=kit.mat(LOUVRE), recess=0.08, frame="frame_dark", rows=6)
          for a in (-28.3, -12.6, 3.1)]
    lv.append(op(p0, p1, DOOR_E - 0.45, DOOR_E + 0.45, Z(RAMP_UP + 0.01), Z(RAMP_UP + 2.15), fill="door", door="door_grey",
                 recess=0.1, frame="frame_dark"))
    ramp_hit = kit.mesh()
    east_ramp(kit, low, ramp_hit, roof, XE, Z, g)
    kit.collider("lmk_sulb_east_ramp_collision", ramp_hit)      # stands in the court, up to 11 m out: not one of the building's walls
    facade(kit, walls, BRICK, p0, p1, g, Z(E_TOP), lv, zones=eband)

    # -- the open walkway: back wall, end wall, soffit, edge beam, floor ----------------------------------------
    p0, p1 = (BX0, YB), (X0, YB)
    c2, c1 = doors["C-2"]["e"], doors["C-1"]["e"]
    back = [op(p0, p1, c2 - 0.76, c2 + 0.76, Z(0.01), Z(2.15), fill="door", cols=2, recess=0.25, frame="frame_dark", fw=0.07),
            op(p0, p1, c2 - 0.76, c2 + 0.76, Z(2.2), Z(2.75), fill="blank", blank="frame_dark", recess=0.25, frame=None),
            op(p0, p1, -32.8, -9.6, Z(0.35), Z(2.9), cols=16, **glass)]
    kerb = [(g, Z(0.3), BRICK)]
    facade(kit, low, PANEL, p0, p1, g, Z(CEIL), back, zones=kerb)
    p0, p1 = (XEND, YM), (BX1, YM)
    main_ = []
    for a in (c1 - 2.85, c1 - 0.93, c1 + 0.99):             # the main entrance: six leaves, drawn as three double doors
        main_.append(op(p0, p1, a, a + 1.86, Z(0.01), Z(2.15), cols=2, recess=0.14, frame="frame_dark", fw=0.09, leaf=True))
        main_.append(op(p0, p1, a, a + 1.86, Z(2.21), Z(2.9), **glass))
    facade(kit, low, PANEL, p0, p1, g, Z(CEIL), main_, zones=kerb)
    for p0, p1 in (((BX0, YP), (BX0, YB)), ((BX1, YP), (BX0, YP)), ((BX1, YM), (BX1, YP))):    # the projecting block
        facade(kit, low, PANEL, p0, p1, g, Z(CEIL), zones=kerb)
    for x in PIERS_BACK + (c2 - 1.4, c2 + 1.4):           # the piers show again on the back wall, a brick thick
        kit.box(low, PIER_BRICK, (x, YB + 0.06, Z(CEIL / 2)), (0.8, 0.12, CEIL))
    for x in (c2 - 1.4, c2 + 1.4):                          # globe lamps beside the west door
        kit.lathe(low, "lamp_glass", (x, YB + 0.28, Z(2.25)), [(0.0, 0.0), (0.13, 0.05), (0.17, 0.17), (0.13, 0.29), (0.0, 0.34)], 10)
        kit.box(low, "frame_dark", (x, YB + 0.17, Z(2.42)), (0.08, 0.12, 0.08))
    p0, p1 = (XEND, yp), (XEND, YM)
    de = doors["east end wall door"]["n"]
    facade(kit, low, PANEL, p0, p1, g, Z(CEIL), [op(p0, p1, de - 0.5, de + 0.5, Z(0.01), Z(2.15), fill="door", recess=0.1,
                                                   frame="frame_dark")], zones=kerb)
    for q in floor:
        kit.cap(low, white, [(x, min(y, yp)) for x, y in q], Z(CEIL), False)     # to the edge beam, not out past its face
        kit.cap(low, "paving", q, b["floor_u"] + kit.PAVE_UP, True)
    xb = X0 + 0.02                                          # behind the corner pier's face, which runs on over it
    beam = [(xb, YB), (X0 + 0.6, YB), (X0 + 0.6, yp - 0.6), (XEND, yp - 0.6), (XEND, yp + 0.1), (xb, yp + 0.1)]
    kit.prism(low, CONC, beam, Z(CLEAR), Z(DECK))
    kit.sign(low, "STUDENT UNION & LIBRARY", (XEND - 0.8, yp + 0.1), (XEND - 9.8, yp + 0.1), Z(3.45), Z(3.9), rgb=(0.05, 0.04, 0.03))

    # -- roofs ------------------------------------------------------------------------------------------------
    main = [(X0, Y0), (X1, Y0), (X1, YN), (X0, YN)]
    kit.cap(roof, "roof_membrane", main, Z(ROOF), True)
    parapet(kit, roof, main, Z(ROOF), Z(TOP), RIB)
    kit.shell(roof, hit, [(PH[0], PH[2]), (PH[1], PH[2]), (PH[1], PH[3]), (PH[0], PH[3])], Z(ROOF), Z(PH[4]), RIB, parapet=0.25)
    wx0, wx1, wy0, wy1 = 42.5, 53.5, -13.5, 8.0             # the sunk roof of the east block's north part
    for r in ([(X1, Y0), (XE, Y0), (XE, wy0), (X1, wy0)], [(X1, wy0), (wx0, wy0), (wx0, YE), (X1, YE)],
              [(wx1, wy0), (XE, wy0), (XE, YE), (wx1, YE)], [(wx0, wy1), (wx1, wy1), (wx1, YE), (wx0, YE)]):
        kit.cap(roof, "roof_membrane", r, Z(E_ROOF), True)
    well = [(wx0, wy0), (wx1, wy0), (wx1, wy1), (wx0, wy1)]
    kit.cap(roof, "roof_membrane", well, Z(WELL), True)
    for a, c in zip(well, well[1:] + well[:1]):
        kit.facade(roof, BRICK, c, a, Z(WELL), Z(E_ROOF))
    parapet(kit, roof, [(X1, Y0), (XE, Y0), (XE, YE), (X1, YE)], Z(E_ROOF), Z(E_TOP), BRICK, skip=(3,))
    kit.prism(roof, BRICK, [(X1, -7.0), (X1 + 2.0, -7.0), (X1 + 2.0, 1.0), (X1, 1.0)], Z(E_ROOF), Z(12.7), top="roof_membrane")

    # -- collision: the truth layer's walls, open floor, piers, roof, floor -------------------------------------
    for a, c, lo, hi in (((X0, YB), (X0, Y0), 0, TOP), ((X0, Y0), (fx0, Y0), 0, TOP),
                         ((fx0, Y0), (fx1, Y0), LOW_ROOF[4], TOP), ((fx1, Y0), (X1, Y0), 0, TOP),
                         ((fx0, Y0), (fx0, fy), 0, LOW_ROOF[4]),
                         ((fx0, fy), (fx1, fy), 0, LOW_ROOF[4]), ((fx1, fy), (fx1, Y0), 0, LOW_ROOF[4]),
                         ((X1, Y0), (XE, Y0), 0, E_TOP),
                         ((XE, Y0), (XE, YE), 0, E_TOP), ((XE, YE), (X1, YE), 0, E_TOP), ((X1, YE), (X1, YN), 0, TOP),
                         ((X1, YN), (XEND, YN), 0, TOP), ((XEND, YN), (X0, YN), CLEAR, TOP), ((X0, YN), (X0, YB), CLEAR, TOP),
                         ((XEND, YM), (BX1, YM), 0, CLEAR), ((BX1, YM), (BX1, YP), 0, CLEAR), ((BX1, YP), (BX0, YP), 0, CLEAR),
                         ((BX0, YP), (BX0, YB), 0, CLEAR), ((BX0, YB), (X0, YB), 0, CLEAR), ((XEND, YN), (XEND, YM), 0, CLEAR), ((X1, Y0), (X1, YE), E_ROOF, TOP)):
        kit.facade(hit, "steel_grey", a, c, Z(lo), Z(hi))
    for q in floor:
        kit.cap(hit, "steel_grey", q, Z(CLEAR), False)
    kit.cap(hit, "steel_grey", main, Z(ROOF), True)
    kit.cap(hit, "steel_grey", [(X1, Y0), (XE, Y0), (XE, YE), (X1, YE)], Z(E_ROOF), True)
    kit.cap(hit, "steel_grey", fp, b["floor_u"], True)
    kit.cap(hit, "steel_grey", bump, b["floor_u"], False)
    kit.cap(hit, "steel_grey", bump, Z(LOW_ROOF[4]), True)
    for x in PIERS_N[:7]:
        kit.box(hit, "steel_grey", (x, YN - PIER / 2, Z(CLEAR / 2)), (PIER, PIER, CLEAR))
    kit.node("lmk_sulb_walls", walls, "building_wall", building_id=bid)
    kit.node("lmk_sulb_walkway", low, "building_wall", building_id=bid)
    kit.node("lmk_sulb_roof", roof, "building_roof", building_id=bid)
    kit.collider("lmk_sulb_collision", hit, surface="building", building_id=bid)

    # -- outside the outline: the low south roof and its pier row, the curved roof, the dock roof, the lean-tos --
    out, ohit = kit.mesh(), kit.mesh()
    lx0, lx1, ly0, ly1, lz0, lz1 = LOW_ROOF
    ring = [(lx0, ly0), (lx1, ly0), (lx1, ly1), (22.8, ly1), (22.8, Y0), (lx0, Y0)]
    seen_ = ring[:5] + [(fx1, Y0), (fx1, fy), (fx0, fy), (fx0, Y0), (lx0, Y0)]           # the front has its own roof
    kit.prism(out, PANEL, seen_, Z(lz0), Z(lz1), top="roof_membrane", bottom=white)
    kit.prism(ohit, "steel_grey", ring, Z(lz0), Z(lz1))
    for x in ROW_S["x"]:
        for m in (out, ohit):
            kit.box(m, PIER_BRICK if m is out else "steel_grey", (x, ROW_S["y"], Z(lz0 / 2)), (PIER, PIER, lz0))
    a = ARC
    az0, az1 = Z(a["top"] - a["deep"]), Z(a["top"])
    arc_slab(kit, out, a["c"], a["r0"], a["r1"], a["a0"], a["a1"], az0, az1, PANEL, "roof_membrane", white)
    arc_slab(kit, ohit, a["c"], a["r0"], a["r1"], a["a0"], a["a1"], az0, az1, "steel_grey", "steel_grey", "steel_grey", n=12)
    for t in a["piers"]:
        x, y = a["c"][0] + a["pier_r"] * math.cos(math.radians(t)), a["c"][1] + a["pier_r"] * math.sin(math.radians(t))
        gz = kit.ground(x, y)
        for m in (out, ohit):
            kit.box(m, PIER_BRICK if m is out else "steel_grey", (x, y, (gz + az0) / 2), (PIER, PIER, az0 - gz), t)
    dk = [(X0 - 3.7, -9.2), (X0, -9.2), (X0, 3.8), (X0 - 3.7, 3.8)]                    # the dock roof and its two piers
    kit.prism(out, CONC, dk, Z(3.75), Z(4.2), top="roof_membrane", bottom=white)
    kit.prism(ohit, "steel_grey", dk, Z(3.75), Z(4.2))
    for y in (-8.75, 3.35):
        gz = kit.ground(X0 - 3.25, y)
        gz -= 0.1                                          # its foot under the dock's, not on the same plane (flicker check)
        for m in (out, ohit):
            kit.box(m, PIER_BRICK if m is out else "steel_grey", (X0 - 3.25, y, (gz + Z(3.75)) / 2), (0.8, 0.8, Z(3.75) - gz))
    for (x0, x1, y0, y1), h in (((XE, 59.0, -24.8, -11.0), 2.4), ((XE, 59.3, -6.2, 7.3), 4.0)):   # brick lean-tos on the east
        r = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        lo = min(kit.ground(x, y) for x, y in r) - 0.3
        kit.prism(out, BRICK, r, lo, Z(h), top="roof_membrane")
        kit.prism(ohit, "steel_grey", r, lo, Z(h))
        for p, q in zip(r[:3], r[1:]):
            yaw = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
            kit.box(out, CONC, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, Z(h) + 0.05),
                    (math.dist(p, q) + (0.4 if abs(q[1] - p[1]) > 0.1 else -0.4), 0.4, 0.1), yaw)
    kit.node("lmk_sulb_canopies", out, "building_canopy")
    kit.collider("lmk_sulb_canopies_collision", ohit)

    art, ahit = kit.mesh(), kit.mesh()
    gp = kit.ground(*PAD)
    kit.cyl(art, "concrete_pale", (*PAD, gp), PAD_R, 0.05, 28)
    sculpture(kit, art, (*PAD, gp + 0.05), silver)
    kit.cyl(ahit, "steel_grey", (*PAD, gp), 0.45, 2.4, 8)
    kit.node("lmk_sulb_loop", art, "landmark")
    kit.collider("lmk_sulb_loop_collision", ahit, surface="furniture")

    lid, plan = "2018 lidar, heights above the ground", "floor plan, exterior only"
    aerial, photos = "2023 aerial at 15 cm", "public walking-tour video of 2024, in words"
    kit.note("roof 13.3 m, parapet 14.0; east block 11.6 with a sunk roof at 8.7; roof plant block 41.5 x 20.5 m to 17.65 m", lid, "measured")
    kit.note("outline, open walkway (back wall, end wall, 3.0 m clear), its eight piers, the south pier row and the low roof's "
             "outline: kept from the truth layer; the real building has 12 walkway piers at 7.95 m", "campus_manifest.json; " + plan + "; " + aerial, "stated")
    kit.note("the walkway's back wall, its projecting block, the end wall and their doors: the main entrance a bank of six "
             "leaves (x 8.1 to 13.8; drawn as three double doors, the plan hinges the outer four singly), the west double door at "
             "x -43.1, a single door in the end wall", plan, "measured")
    kit.note("the glazed one-storey front, x -1.8 to 22.3, 1.55 m out from the south wall, with the two entrances' "
             "four double "
             "doors in it and square piers at -1.65, 6.28, 14.21 and 22.14 (7.93 m apart)", plan + "; the roof over "
             "it 3.4 m up as "
             "far as y -33.8 in the 2018 lidar; seen on the 2023 aerial and in Street View Jul 2011 (a one-storey glazed "
             "bump, x 0 to 21, its glass on a low brick kerb)", "measured")
    kit.note("the front's kerb (0.35 m) and glass head (2.75 m); the three free piers east of it, evenly spaced to 40.2",
             "chosen", "guess")
    kit.note("slits 0.6 m wide beside every pier, panels 0.2 m behind the pier faces; south side west part: piers at 7.95 m; "
             "glazing and doors of the south entrances, the five small south windows, the north-east ground bays, the "
             "panel bays on the west and notch walls, three openings 3.0 m wide high on the east wall", plan, "measured")
    kit.note("edge beam 3.05 to 4.3 m, soffit 3.4 m, ribbed band from 12.3 m, piers stop under the band, panel joints (each bay in "
             "three), window and door heights, louvre heights 5.6 to 7.4 m", photos, "seen")
    kit.note("curved drop-off roof: centre (51.9, -52.4), radii 11.9 and 17.2 m, 5 to 155 degrees, top 4.85 m (lidar 4.65 to 5.0)",
             lid + "; " + aerial, "measured")
    kit.note("curved roof: edge 0.9 m deep; nine piers 0.9 m square at the outer edge, about 5 m apart where seen (two at a "
             "time); their count and places are not known, and they are set clear of the route graph's walks", photos, "guess")
    kit.note("low south roof top 3.5 m; dock roof 3.7 x 13 m, top 4.2 m, two piers; lean-tos on the east 2.4 and 4.0 m high", lid, "measured")
    kit.note("a second single door on the dock, north of the roll-up doors (y 1.08 to 1.98); drawn on the platform like "
             "the other single door (its sill not known)", "floor plan, exterior only (door swings on the outer wall)", "measured")
    kit.note("the dock's first single door at y -5.01 to -4.11; the roll-up doors (their places a guess) narrowed to 2.2 m "
             "and moved north to clear it", "floor plan, exterior only (door swings on the outer wall)", "measured")
    kit.note("dock doors, north to south: a dark single door, two roll-up doors with brick between them, a light "
             "single door, all on the platform between its two brick piers, a small number sign over each single door",
             "Street View Jul 2011 from the drive, in words (worlds_src/street_view/pass3_guesses.yaml sv3-07; it finds the "
             "north door pass2_sulb_route.yaml missed)", "seen")
    kit.note("what the east lean-tos are (drawn as plain brick)", "chosen", "guess")
    kit.note("the curved concrete ramp from the service court up round a planted bed to the paved bay between the two lean-tos: its line "
             "and width (1.8 m), rails on both sides", aerial + "; Street View Jul 2011 in words (worlds_src/street_view/sulb.yaml: a "
             "switchback ramp with black rails from the sidewalk to a canopied door beyond the end of the lean-to, a kerbed bed between)", "measured")
    kit.note(f"the ramp's rise ({RAMP_UP} m over 10.6 m, 1 in 13), the bed's slope and the wall at the court", lid + " (0.05 m at the ramp's "
             "foot, 0.80 to 0.91 in the bay, 0.53 to 0.08 behind the wall)", "measured")
    kit.note("where in the bay the door is, its size and its flat canopy's (shade hides them on the aerial); no level rest on the ramp", "chosen", "guess")
    kit.note("lettering STUDENT UNION & LIBRARY on the beam over the entrance bay", "Street View Jul 2011 in words (worlds_src/street_view/)", "seen")
    kit.note("sculpture: pad 3.7 m across at (51.0, -54.4) measured; the form (post, knot, leaning twisted blade to 5.5 m, "
             "needle to 7.5 m) from one small frame, +/- 1.5 m", aerial + "; " + photos, "guess")
    kit.note("brick, panel, band and roof colours; cladding of the roof plant block", "chosen to the photos", "guess")
