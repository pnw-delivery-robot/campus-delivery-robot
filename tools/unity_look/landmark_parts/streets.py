"""173rd Street at the campus's central entrance: mast-arm traffic signals, the controller cabinet, and the wooden utility
poles with their overhead wires along the street's south side.

Pole feet are where the 2023 15 cm aerial photo shows each pole's shadow start (shadows run north, 1.25 times the
height); what they look like is from walking-tour frames W (18 Jul 2023, at 173rd Street), looked at only. Street paint
is the ground layer's, not here. Simulation only.
Positions read off a scratch copy of that photo were moved by (+0.5, -0.85) m on 17 Dec 2026: the copy sat 0.5 m west
and 0.85 m north of worlds_src/indiana (found by correlation with it; the 2018 lidar's poles and roofs agree).
"""
import importlib.util
import math
from pathlib import Path

_s = importlib.util.spec_from_file_location("landmark_between", Path(__file__).with_name("_between.py"))
bt = importlib.util.module_from_spec(_s)
_s.loader.exec_module(bt)

PHOTO = "2023 15 cm aerial photo (Indiana GIO, CC0)"
TOUR = "walking-tour frames W (wYRfYvaPCWY, 18 Jul 2023) near 173rd Street, looked at only"
BLACK = (0.025, 0.025, 0.028)
WOOD = (0.22, 0.17, 0.12)
WIRE = (0.03, 0.03, 0.03)
CAB = (0.32, 0.33, 0.32)
# Signal poles at the four corners: (east, north, bearing of the arm (degrees from north, clockwise), arm length,
# bearing the heads look to, where the foot is known from). Each arm reaches over the lanes of the traffic it faces on
# the far side of the crossing.
SIGNALS = [
    (-29.0, -343.35, 180, 10.0, 90, "north-west corner, shadow on the photo; arm over the westbound lanes"),
    (-7.5, -344.35, 270, 8.0, 180, "north-east corner, shadow on the photo; arm over the lanes coming up from the south"),
    (-37.5, -372.5, 90, 12.0, 0, "south-west corner: the photo's foot (-30.5, -372.35) is on the simulator's wider "
     "road, so on its kerb; arm over the lanes leaving campus"),
    (-7.0, -369.0, 0, 8.0, 270, "south-east corner: the photo has it on the east median's nose (-4.5, -360.35), which "
     "the simulator lacks; arm over the eastbound lanes"),
]
POLE_H, ARM_Z = 7.6, 6.3
CABINET = (-6.1, -343.15)                           # beside the north-east signal pole (W s010: grey box by a black pole)
# Utility poles on the south side of 173rd Street: (east, north, height from the shadow, m)
UTILITY = [(-37.5, -373.35, 13.0), (12.6, -372.75, 12.5), (42.2, -371.65, 12.2), (85.1, -369.25, 12.0),
           (131.8, -368.15, 11.0), (177.2, -366.85, 11.0)]


def raised(kit, e, n, r, reach=2.0):
    """(e, n) moved to the nearest point within `reach` whose disc of radius r is raised ground (kerb, walk, lawn)."""
    for ring in range(0, int(reach / 0.25) + 1):
        for k in range(12 if ring else 1):
            a = 2 * math.pi * k / 12
            x, y = e + ring * 0.25 * math.cos(a), n + ring * 0.25 * math.sin(a)
            if all(bt.ground(kit, x + r * math.cos(b), y + r * math.sin(b)) > 0.1
                   for b in (j * math.pi / 4 for j in range(8))):
                return x, y
    return None


def head(kit, m, c, facing):
    """A three-lamp signal head with its backplate, hanging so its lamps look along `facing`."""
    yaw = 90.0 - facing
    kit.box(m, BLACK, c, (0.28, 0.34, 1.05), yaw)
    kit.box(m, BLACK, c, (0.04, 0.56, 1.30), yaw)
    a = math.radians(facing)
    fx, fy = math.sin(a), math.cos(a)
    for k, rgb in enumerate(((0.55, 0.05, 0.04), (0.55, 0.40, 0.04), (0.05, 0.40, 0.20))):
        kit.box(m, rgb, (c[0] + fx * 0.15, c[1] + fy * 0.15, c[2] + 0.33 - 0.33 * k), (0.02, 0.22, 0.22), yaw)


def signal(kit, m, hit, e, n, g, bearing, length, facing):
    kit.cyl(m, "concrete_pale", (e, n, g - 0.05), 0.35, 0.15, 8)
    kit.cyl(m, BLACK, (e, n, g + 0.1), 0.15, POLE_H - 0.1, 8, r_top=0.11)
    a = math.radians(bearing)
    ux, uy = math.sin(a), math.cos(a)
    tip = (e + ux * length, n + uy * length, g + ARM_Z + 0.35)
    kit.beam(m, BLACK, (e, n, g + ARM_Z), tip, 0.14)
    kit.beam(m, BLACK, (e, n, g + ARM_Z + 1.3), (e + ux * length * 0.4, n + uy * length * 0.4, g + ARM_Z + 0.15), 0.05)
    for t in (0.55, 0.92):
        c = (e + ux * length * t, n + uy * length * t, tip[2] - 0.35 * (1 - t) - 0.75)
        head(kit, m, c, facing)
    kit.cyl(hit, "steel_grey", (e, n, g), 0.2, POLE_H, 6)


def utility(kit, m, hit, e, n, g, h):
    """A wooden pole with a cross-arm across the street's line and three insulators."""
    kit.cyl(m, WOOD, (e, n, g), 0.15, h, 6, r_top=0.11)
    kit.box(m, WOOD, (e, n, g + h - 0.45), (0.10, 2.4, 0.10))
    for y in (-1.05, 0.0, 1.05):
        kit.cyl(m, (0.35, 0.33, 0.30), (e, n + y, g + h - 0.40 + (0.45 if y == 0 else 0)), 0.05, 0.16, 4)
    kit.cyl(hit, "steel_grey", (e, n, g), 0.18, h, 6)


def wire(kit, m, p, q, sag):
    """A span drawn as two straight pieces dipping `sag` metres at its middle."""
    mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, (p[2] + q[2]) / 2 - sag)
    kit.beam(m, WIRE, p, mid, 0.025)
    kit.beam(m, WIRE, mid, q, 0.025)


def build(kit):
    put = bt.Placer(kit)
    m, hit, wires = kit.mesh(), kit.mesh(), kit.mesh()
    for e, n, bearing, length, facing, why in SIGNALS:
        at = raised(kit, e, n, 0.35)
        at = at and put.put("signal pole", *at, 0.35, paving=True)
        if at:
            signal(kit, m, hit, *at, bt.ground(kit, *at), bearing, length, facing)
    at = raised(kit, *CABINET, 0.75)
    at = at and put.put("signal cabinet", *at, 0.75, paving=True)
    if at:
        g = bt.ground(kit, *at)
        kit.box(m, "concrete_pale", (*at, g + 0.1), (1.4, 0.9, 0.2))
        kit.box(m, CAB, (*at, g + 0.2 + 0.8), (1.15, 0.65, 1.6))
        kit.box(m, CAB, (*at, g + 1.83), (1.25, 0.75, 0.06))
        kit.box(hit, "steel_grey", (*at, g + 0.9), (1.4, 0.9, 1.8))
    tops = []
    for e, n, h in UTILITY:
        at = raised(kit, e, n, 0.2)
        at = at and put.put("utility pole", *at, 0.18, paving=True)
        if at is None:
            tops.append(None)
            continue
        g = bt.ground(kit, *at)
        utility(kit, m, hit, *at, g, h)
        tops.append((at, g + h))
    for a, b in zip(tops, tops[1:]):
        if a is None or b is None:
            continue
        (pa, za), (pb, zb) = a, b
        for y, dz in ((-1.05, -0.24), (1.05, -0.24), (0.0, 0.21)):
            wire(kit, wires, (pa[0], pa[1] + y, za - 0.45 + dz + 0.24), (pb[0], pb[1] + y, zb - 0.45 + dz + 0.24), 0.5)
    kit.node("lmk_streets_173rd", m, "landmark")
    kit.node("lmk_streets_173rd_wires", wires, "landmark")
    kit.collider("lmk_streets_173rd_collision", hit, surface="structure")
    put.note("signal poles, cabinet and utility poles")
    kit.note("signal poles: " + "; ".join(f"({e}, {n}) {why}" for e, n, _, _, _, why in SIGNALS) + ". Feet +/- 0.7 m. Which "
             "corner carries which arm is the usual far-side layout, a guess; the frames show black round poles with "
             "long black arms and black three-lamp heads with backplates, two heads an arm",
             PHOTO + "; " + TOUR, "guess")
    kit.note(f"signal pole {POLE_H} m, arm at {ARM_Z} m rising toward its tip, heads 1.05 m: sizes against the cars in "
             "the frames, +/- 20 %", TOUR, "guess")
    kit.note("controller cabinet: a grey box about 1.15 by 0.65 by 1.6 m on a concrete pad beside a black pole at the "
             "north-east corner (W frame at the corner); its exact spot a guess, +/- 2 m", TOUR, "seen")
    kit.note("utility poles: " + ", ".join(f"({e}, {n}) {h} m" for e, n, h in UTILITY) + ": feet at the south ends of "
             "long shadows on the photo (+/- 0.7 m), heights from the shadow / 1.25 rounded, 11 to 13 m; shorter "
             "shadows west of x -40 and between these (street lights or other poles) are not built", PHOTO, "measured")
    kit.note("three wires on a cross-arm at the top between neighbouring poles, sag 0.5 m: wires are seen in the "
             "frames, their count and heights are a guess (lower cables are left out)", TOUR, "guess")
