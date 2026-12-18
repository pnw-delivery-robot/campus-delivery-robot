"""Shared by signs.py, lamps.py and campus_items.py: where the things between the buildings stand, and how they are put.

Not a part (landmarks.py loads only files that start with a letter). Every position is campus metres (east, north),
read from the 2023 15 cm aerial photo (worlds_src/indiana, CC0) unless its entry says otherwise: a post is the south
end of its own shadow (shadows run north, 1.25 times the height), a sign board is the pale bar of its top edge with
its shadow north of it. What each thing looks like is from public walking-tour frames, looked at and never copied.
Positions read off a scratch copy of that photo were moved by (+0.5, -0.85) m on 17 Dec 2026: the copy sat 0.5 m west
and 0.85 m north of worlds_src/indiana (found by correlation with it; the 2018 lidar's poles and roofs agree).

Placing rule (BRIEF, 16 Dec 2026): nothing nearer than 0.6 m to a walk edge, nothing on a walk unless the photo
shows it there, the delivery route and its end at Calumet Hall's north-east door kept clear. The simulator's lawn is
the truth layer's turf (kit.ground = 0.165); walks, plazas and floors are 0.150; car surfaces 0. Lawn within a metre
or two of a kerb is at walk level too, and kit.ground cannot tell it from paving: the test counts it as paving, so
a post beside a kerb is moved inward or left out. Simulation only.
"""
import math

TURF = 0.158                    # kit.ground above this is lawn
EDGE = 0.6                      # metres kept clear of a walk edge
ROUTE_SIDE = 1.6                # metres kept clear either side of the route line, plus the thing's own radius
ROUTE_END = (-76.9, -289.8)     # Calumet Hall's north-east corner door (D-025)
TOUR = "public walking-tour video frames of 18 Jul 2023 (W) and two shorter public videos (P, H), looked at only"
END_CLEAR = 7.0

# ---- lamps -------------------------------------------------------------------------------------------------------
# Black square-pole lamps with one flat square head (east, north, banner). x from the shadow line, y from its south end.
LAMPS = [
    (-97.1, -49.05, 0), (-88.3, -36.35, 0), (-105.8, -62.15, 0), (-113.7, -72.05, 0), (-130.3, -72.35, 0),
    (-102.1, -78.25, 0), (-102.0, -88.85, 0), (-86.4, -95.55, 0), (-81.4, -76.45, 0), (-73.7, -87.65, 0),
    (-63.9, -87.45, 0), (-70.8, -58.45, 0), (-67.9, -73.35, 0), (-54.4, -71.15, 0), (-54.8, -77.45, 0),
    (-49.4, -91.55, 0), (-20.4, -64.55, 0), (-11.3, -46.55, 0), (-70.5, -104.45, 0), (-62.5, -109.75, 1),
    (-55.4, -125.15, 0), (-30.5, -125.35, 0), (-3.2, -125.55, 0), (18.7, -125.85, 0), (42.8, -125.35, 0),
    (-52.2, 25.45, 0), (-66.3, 21.15, 0), (-66.3, 7.75, 0), (-127.7, 241.55, 0), (-47.5, 288.65, 1),
    (-47.5, 270.45, 0), (-65.8, 289.85, 0), (-65.8, 304.65, 0), (-47.3, 303.95, 0), (-55.9, 322.75, 0),
    (-143.0, 357.15, 0), (-143.9, 330.15, 0), (-147.3, 386.75, 0), (-100.3, 175.55, 0), (49.3, 39.65, 0),
    (52.1, 55.65, 0), (68.3, 66.65, 0), (13.7, 109.35, 0), (-6.5, 378.15, 0), (66.5, -102.85, 0),
    (36.9, -407.85, 1), (53.5, -407.85, 1), (61.6, -460.85, 0), (244.8, -388.05, 0), (241.4, -374.25, 0),
]
# Round black column lights along the walk from 173rd Street to the Nelson building.
COLUMNS = [(-6.5, -333.55), (-5.5, -294.65), (-7.2, -276.45), (-2.9, -254.95), (-7.0, -252.35), (-7.1, -237.85),
           (-6.8, -220.45), (-11.8, -203.95), (-3.3, -188.35), (-5.9, -171.15), (-5.3, -153.45), (-11.0, -137.25)]
# The props layer's lamp posts (tools/unity_look/props.py, from survey notes, "approximate"): one of ours within
# 4 m of one of these stands in for it.
PROPS_LAMPS = {"props_lamp_post_000": (-65.9, -134.3), "props_lamp_post_001": (-47.3, -39.4),
               "props_lamp_post_002": (-111.0, 244.0), "props_lamp_post_003": (-63.0, 256.0),
               "props_lamp_post_004": (175.0, 305.0), "props_lamp_post_005": (190.0, 308.0)}

# ---- signs -------------------------------------------------------------------------------------------------------
# Building name signs: (east, north, bearing the board runs along, lines). Boards along Woodmar stand across the
# street's direction, so someone going along it reads them. Lines: small | large | small.
NAME_SIGNS = [
    (-158.5, 336.95, 90, "EDWARD D.|ANDERSON|BUILDING"),
    (-158.8, 278.45, 90, "|CLASSROOM\nOFFICE|BUILDING"),
    (-159.2, 211.15, 90, "DONALD S.|POWERS|COMPUTER EDUCATION BUILDING"),
    (-159.0, 94.35, 90, "MILLARD E.|GYTE|BUILDING"),
    (-148.1, -161.35, 90, "C.H.|LAWSHE|HALL"),
    (-73.7, -155.75, 90, "C.H.|LAWSHE|HALL"),
]
HALL_SIGNS = [(116.8, -376.35, 90, "PEREGRINE\nHALL"), (251.1, -375.65, 90, "GRIFFIN\nHALL")]
MAP_BOARDS = [(-147.7, 44.0, 90, None), (-46.0, 196.0, 0, "props_sign_post_000")]
# Entrance pylons: (east, north, bearing of the slab's long side, height, lines of the black panel). The photo has
# them at (-22.8, 429.75), on the paved tip of the entrance island, and (-8.8, -339.85), which is car surface in the
# simulator: that one stands in the simulator's bed 3 m to the north-west.
PYLONS = [(-22.8, 429.35, 0, 5.3, "169th\nStreet\nEntrance"), (-11.5, -336.9, 0, 4.7, "173rd St\nNorth\nEntrance")]
CORNER_SIGN = (-158.4, 429.05, 45, 4.5)            # east, north, bearing of the wall, length; reads to the north-west
VILLAGE_SIGN = (208.7, -381.85, 14.5, 5.0)         # reads to the east, to the housing drive
FLAGPOLES = [(51.5, -63.85, 11.7), (-147.1, -153.45, 10.8)]    # the loop's: its pale footing on the photo

# ---- campus items ------------------------------------------------------------------------------------------------
# Red EMERGENCY posts: (east, north, how the place is known)
EMERGENCY = [
    (-131.0, 326.3, "right of the west door of the Anderson-COB link (survey note, 2011; tour frame W 1:50)"),
    (-54.3, 141.0, "in front of Gyte's north entrance (tour frames W 5:30-5:40); the place is a guess, +/- 5 m"),
    (-6.7, -258.15, "west of the central walk on the island between the 173rd Street lots (photo, W 35:20-35:30)"),
    (49.8, 56.35, "on its pad at the north edge of the paver walk's east end (photo, survey note, W 40:40-40:50)"),
    (-39.0, -440.0, "on the lawn beside the walk west of the Fitness Center (W 18:30-18:40); a guess, +/- 15 m"),
    (244.4, -388.35, "west of the walk at Griffin Hall's west end (photo: a pale red dot; H 0:09)"),
]
PLANTERS = [(-86.7, -152.45), (-86.7, -158.85), (-79.5, -152.55), (-79.5, -159.05), (-71.5, -152.55), (-71.5, -158.95),
            (-23.0, 423.15), (-23.2, 418.95), (-23.5, 415.35), (-23.5, 411.65)]
BOLLARD_MOUTH = (-159.5, 47.5)                    # the paver walk's mouth on Woodmar Avenue: four across it
RUSTY = (-75.2, -92.15)
TOTEM = (-154.8, 77.15)
COLOURED = (11.7, 90.85)
ANDERSON_DARK = (-149.2, 356.65)
TEAL_CIRCLE = ((107.3, -384.85), [(106.2, -376.35), (99.5, -381.85), (113.5, -381.85), (101.5, -390.85), (111.0, -390.85)])
# Planted beds seen on the photo: (east, north, half length, half width, bearing of the long side, kind)
BEDS = [
    (-12.5, -179.35, 5.5, 1.5, 0, "flowers"), (-1.5, -223.85, 5.0, 1.4, 0, "flowers"),
    (-11.3, -281.85, 5.0, 1.2, 150, "shrubs"),
    (-11.1, -335.35, 3.2, 2.6, 0, "grass"), (11.5, 46.15, 3.2, 2.0, 80, "flowers"), (-79.0, -155.65, 6.5, 2.6, 90, "shrubs"),
    (205.5, -378.35, 3.6, 2.4, 0, "grass"),
]


def ground(kit, e, n):
    """kit.ground, and the raised level where the truth layer has no ground under the point."""
    try:
        return kit.ground(e, n)
    except TypeError:
        return 0.15


def turf(kit, e, n):
    return ground(kit, e, n) > TURF


def clear(kit, e, n, r, margin=EDGE):
    """True when the disc of radius r + margin round (e, n) is all lawn."""
    if not turf(kit, e, n):
        return False
    return all(turf(kit, e + (r + margin) * math.cos(a), n + (r + margin) * math.sin(a))
               for a in (2 * math.pi * k / 12 for k in range(12)))


def route_distance(kit, e, n):
    """Metres from the delivery route's line (campus_manifest.json) and from its end at Calumet Hall's door."""
    pts = [(w["e"], w["n"]) for w in kit.truth["route"]["waypoints"]]
    best = 1e9
    for a, b in zip(pts, pts[1:]):
        L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((e - a[0]) * (b[0] - a[0]) + (n - a[1]) * (b[1] - a[1])) / L2))
        best = min(best, math.dist((e, n), (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))))
    return best, math.dist((e, n), ROUTE_END)


class Placer:
    """Puts things down by the rule and keeps count: placed, moved off a walk edge, left out."""

    def __init__(self, kit):
        self.kit, self.moved, self.left_out, self.count, self.on_paving, self.placed = kit, [], [], 0, 0, []

    def put(self, what, e, n, r, paving=False, reach=3.2):
        """Where `what` (radius r) may stand near (e, n), or None. paving=True: the photo shows it on paving."""
        d, end = route_distance(self.kit, e, n)
        if d < ROUTE_SIDE + r or end < END_CLEAR:
            self.left_out.append(f"{what} at ({e:.1f}, {n:.1f}): {d:.1f} m from the route")
            return None
        if paving:
            self.count += 1
            self.on_paving += 1
            self.placed.append((what, e, n, r, True))
            return e, n
        for ring in range(0, int(reach / 0.15) + 1):
            for k in range(16 if ring else 1):
                a = 2 * math.pi * k / 16
                x, y = e + ring * 0.15 * math.cos(a), n + ring * 0.15 * math.sin(a)
                if clear(self.kit, x, y, r) and route_distance(self.kit, x, y)[0] >= ROUTE_SIDE + r:
                    if ring:
                        self.moved.append(f"{what} ({e:.1f}, {n:.1f}) by {ring * 0.15:.2f} m")
                    self.count += 1
                    self.placed.append((what, x, y, r, False))
                    return x, y
        self.left_out.append(f"{what} at ({e:.1f}, {n:.1f}): no lawn {EDGE} m clear of paving within {reach} m")
        return None

    def note(self, what):
        k = self.kit
        k.note(f"{what}: {self.count} placed, {self.on_paving} of them on paving where the photo shows them; every other "
               f"one stands on lawn at least {EDGE} m from a walk edge and {ROUTE_SIDE} m from the delivery route's line; "
               f"{len(self.moved)} moved off a walk edge to keep that ({'; '.join(self.moved) or 'none'}); "
               f"left out: {'; '.join(self.left_out) or 'none'}",
               "kit.ground (the truth layer's turf) and the route of campus_manifest.json, tested when built", "measured")


def toward_paving(kit, e, n, reach=4.0):
    """Bearing in degrees (anticlockwise from east) from (e, n) to the nearest paving, or None."""
    for ring in range(1, int(reach / 0.25) + 1):
        hits = [a for a in (2 * math.pi * k / 24 for k in range(24))
                if not turf(kit, e + ring * 0.25 * math.cos(a), n + ring * 0.25 * math.sin(a))]
        if hits:
            x, y = sum(math.cos(a) for a in hits), sum(math.sin(a) for a in hits)
            return math.degrees(math.atan2(y, x)) if abs(x) + abs(y) > 1e-6 else math.degrees(hits[0])
    return None


def along(bearing):
    """Unit vector (east, north) of a compass bearing in degrees."""
    b = math.radians(bearing)
    return math.sin(b), math.cos(b)


def yaw(bearing):
    """kit.box yaw (anticlockwise from east) whose x axis lies along a compass bearing."""
    return 90.0 - bearing


def board(kit, m, text, c, bearing, w, z0, z1, rgb, back, thick=0.06, both=True, **kw):
    """Lettering on both faces of a board centred at c = (e, n), w wide, running along `bearing`."""
    ux, uy = along(bearing)
    nx, ny = uy, -ux                                     # the right-hand side of p0 -> p1
    a = (c[0] - ux * w / 2, c[1] - uy * w / 2)
    b = (c[0] + ux * w / 2, c[1] + uy * w / 2)
    kit.sign(m, text, (a[0] + nx * thick / 2, a[1] + ny * thick / 2), (b[0] + nx * thick / 2, b[1] + ny * thick / 2),
             z0, z1, rgb=rgb, back=back, proud=0.004, **kw)
    if both:
        kit.sign(m, text, (b[0] - nx * thick / 2, b[1] - ny * thick / 2), (a[0] - nx * thick / 2, a[1] - ny * thick / 2),
                 z0, z1, rgb=rgb, back=back, proud=0.004, **kw)


def dome(kit, m, mat, base, r, h, seg=7):
    """A clipped shrub or a mound of flowers: a low dome."""
    kit.lathe(m, mat, base, [(r * 0.9, 0.0), (r, 0.3 * h), (0.78 * r, 0.75 * h), (0.38 * r, h), (0.0, h)], seg)


def oval(c, a, b, bearing, n=12):
    """An oval outline: half length a along `bearing`, half width b."""
    ux, uy = along(bearing)
    return [(c[0] + a * math.cos(t) * ux - b * math.sin(t) * uy, c[1] + a * math.cos(t) * uy + b * math.sin(t) * ux)
            for t in (2 * math.pi * k / n for k in range(n))]
