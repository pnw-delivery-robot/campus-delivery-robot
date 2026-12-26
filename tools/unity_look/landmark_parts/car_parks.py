"""Car parks: the tall light poles, the parking signs at the lots, the residence lot's kiosk and bins.

Poles stand where the 2023 15 cm aerial photo shows them (props.LOT_POLES, shared with the props layer so no car is
parked against one). Signs and kiosk look as public video frames show them, looked at only; where a sign's words cannot
be read the board carries generic words and the notes say so. Parked cars and stall paint are not here (props layer,
ground layer). Simulation only.
Positions read off a scratch copy of that photo were moved by (+0.5, -0.85) m on 17 Dec 2026: the copy sat 0.5 m west
and 0.85 m north of worlds_src/indiana (found by correlation with it; the 2018 lidar's poles and roofs agree).
"""
import importlib.util
import math
from pathlib import Path

import props

_s = importlib.util.spec_from_file_location("landmark_between", Path(__file__).with_name("_between.py"))
bt = importlib.util.module_from_spec(_s)
_s.loader.exec_module(bt)

PHOTO = "2023 15 cm aerial photo (Indiana GIO, CC0)"
VIDEO = "public parking video P (JdKxeeE3NfM, Sep 2023) and walking-tour W (18 Jul 2023), looked at only"
POLE_H, POLE_W = 9.2, 0.18              # shadow 11.5 m / 1.25; square steel pole
ARM, HEAD = 0.55, (0.75, 0.45, 0.16)    # twin flat heads on short arms, one to each aisle
BASE_R, BASE_H = 0.30, 0.55             # round concrete footing
GREY = (0.33, 0.34, 0.35)
WHITE = (0.90, 0.90, 0.88)
BLACK = (0.02, 0.02, 0.02)
# Signs: (east, north, bearing the board faces (degrees from north, clockwise), text, how the place is known).
# The board is black with white words under a white band with "PNW", on a black square post (P 0:05-0:12).
SIGNS = [
    (32.6, -138.4, 180, "Preferred\nPermit Parking\n8 - 4:30pm  <-", "P 0:05: Nelson straight behind it across the "
     "lot; on the end island at the lot's north edge, a guess, +/- 10 m"),
    (13.6, -138.4, 180, "Visitor\nParking\n8 - 4:30pm  ->", "P 0:12: Nelson's south walk behind it; on the end "
     "island at the lot's north edge, a guess, +/- 10 m"),
    (-28.8, 375.3, 0, "Permit\nParking", "north car park at its 169th Street drive (photo: the lot's north kerb); "
     "words unreadable in the frames, generic"),
    (-13.8, -275.0, 0, "Permit\nParking", "173rd Street lots at the walk's crossing (photo: the island tip); generic"),
    (-31.5, -378.85, 180, "Permit\nParking", "car park south of 173rd Street at its drive (photo: kerb west of the "
     "drive); generic"),
    (31.0, 235.15, 90, "Permit\nParking", "car park west of the garage at its north-west entrance; generic"),
    (83.0, -437.85, 90, "Permit\nParking", "residence lot west, at its entrance from the housing drive; generic"),
]
KIOSK = ((191.3, -450.25), (5.7, 3.2), 2.8)       # centre, size (e, n), eave height: the roof on the photo
# The bins by the residence lot: lids read off the photo (+/- 0.2 m), (east, north, length, depth), all turned with the pad;
# heights from their shadows (about 1.6 m long / 1.25). No wall shows round them, and the walk's fork west of them is clear.
BINS_YAW, BIN_H = -22.0, 1.3
BINS = [(205.15, -444.65, 1.3, 1.5), (206.4, -445.8, 1.5, 0.8), (208.0, -445.4, 1.5, 1.5), (207.45, -442.6, 1.7, 0.6),
        (209.75, -442.25, 1.9, 0.7)]


def nearest_raised(kit, e, n, r, reach=4.0):
    """(e, n) moved to the nearest point within `reach` whose disc of radius r is raised ground (an island, a kerbed
    walk or lawn), or None."""
    for ring in range(0, int(reach / 0.25) + 1):
        for k in range(12 if ring else 1):
            a = 2 * math.pi * k / 12
            x, y = e + ring * 0.25 * math.cos(a), n + ring * 0.25 * math.sin(a)
            if all(bt.ground(kit, x + r * math.cos(b), y + r * math.sin(b)) > 0.1
                   for b in (2 * math.pi * j / 8 for j in range(8))) and bt.ground(kit, x, y) > 0.1:
                return x, y
    return None


def pole(kit, m, hit, e, n, g):
    """A tall square steel pole on a round footing with two flat heads on short arms, one to the east, one west."""
    kit.box(m, "concrete_pale", (e, n, g + (BASE_H - 0.05) / 2), (2 * BASE_R, 2 * BASE_R, BASE_H + 0.05),
            faces=[(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)])
    z0 = g + BASE_H
    kit.box(m, GREY, (e, n, (z0 + g + POLE_H) / 2), (POLE_W, POLE_W, g + POLE_H - z0), faces=[(1, 0, 0), (-1, 0, 0),
            (0, 1, 0), (0, -1, 0)])
    kit.box(m, GREY, (e, n, g + POLE_H - 0.10), (2 * ARM, 0.08, 0.08))
    for s in (-1, 1):
        c = (e + s * (ARM + HEAD[0] / 2 - 0.05), n, g + POLE_H - 0.10)
        kit.box(m, GREY, c, HEAD, faces=[(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1)])
        kit.box(m, "lamp_glass", c, HEAD, faces=[(0, 0, -1)])
    kit.box(hit, "steel_grey", (e, n, g + BASE_H / 2), (2 * BASE_R, 2 * BASE_R, BASE_H))
    kit.box(hit, "steel_grey", (e, n, g + POLE_H / 2), (0.25, 0.25, POLE_H))


def sign(kit, m, hit, e, n, g, facing, text):
    """A parking sign: black post, a black board with white words, a white band with PNW across its top."""
    a = math.radians(facing)
    fx, fy = math.sin(a), math.cos(a)                  # the way the face looks
    ux, uy = fy, -fx                                   # along the board, left to right seen from the front
    w, z0, z1, top = 0.62, g + 1.35, g + 2.20, 0.20
    kit.box(m, BLACK, (e, n, g + 1.25), (0.08, 0.08, 2.5), math.degrees(math.atan2(uy, ux)))
    c = (e + fx * 0.06, n + fy * 0.06)
    kit.box(m, BLACK, (*c, (z0 + z1 + top) / 2), (w, 0.03, z1 + top - z0), math.degrees(math.atan2(uy, ux)))
    f = (c[0] + fx * 0.016, c[1] + fy * 0.016)
    # the face, outside on the right going p0 -> p1: p0 is the right end seen from the front
    p0, p1 = (f[0] - ux * w / 2, f[1] - uy * w / 2), (f[0] + ux * w / 2, f[1] + uy * w / 2)
    p0, p1 = p1, p0
    kit.sign(m, "PNW", p0, p1, z1 + 0.01, z1 + top - 0.01, rgb=BLACK, back=WHITE, proud=0.008, px_per_m=200)
    kit.sign(m, text, p0, p1, z0 + 0.03, z1 - 0.01, rgb=WHITE, back=BLACK, proud=0.008, px_per_m=200)
    kit.box(hit, "steel_grey", (e, n, g + 1.25), (0.12, 0.12, 2.5))


def kiosk(kit, m, hit):
    """The small roofed kiosk on the hatched island at the head of the residence lot's middle row."""
    (e, n), (lx, ly), h = KIOSK
    g = bt.ground(kit, e, n)
    for sx in (-1, 1):
        for sy in (-1, 1):
            kit.box(m, BLACK, (e + sx * (lx / 2 - 0.4), n + sy * (ly / 2 - 0.4), g + h / 2), (0.12, 0.12, h))
    kit.box(m, (0.55, 0.56, 0.57), (e, n, g + 0.75), (lx - 1.2, 0.5, 1.5))         # a bank of boxes under the roof
    kit.hip_roof(m, (0.80, 0.80, 0.78), (e, n), (lx - 0.4, ly - 0.4), 0.0, g + h, 0.45, overhang=0.2,
                 soffit=(0.55, 0.55, 0.53))
    kit.box(hit, "steel_grey", (e, n, g + h / 2), (lx - 0.6, ly - 0.6, h))


def bins(kit, m, hit):
    """The refuse bins on their pad, as the photo shows them."""
    for k, (e, n, lx, ly) in enumerate(BINS):
        g = bt.ground(kit, e, n)
        for mesh, mat in ((m, ((0.10, 0.22, 0.45), (0.15, 0.15, 0.15))[k % 2]), (hit, "steel_grey")):
            kit.box(mesh, mat, (e, n, g + BIN_H / 2), (lx, ly, BIN_H), BINS_YAW)


def build(kit):
    put = bt.Placer(kit)
    looks, hits = {}, {}
    n_poles = 0
    for e, n in props.LOT_POLES:
        if put.put("car-park light pole", e, n, BASE_R, paving=True) is None:
            continue
        key = "north" if n > 100 else ("res" if n < -420 and e > 60 else "south")
        m, hit = looks.setdefault(key, kit.mesh()), hits.setdefault(key, kit.mesh())
        pole(kit, m, hit, e, n, bt.ground(kit, e, n))
        n_poles += 1
    for key in sorted(looks):
        kit.node(f"lmk_car_parks_poles_{key}", looks[key], "lamp_post")
        kit.collider(f"lmk_car_parks_poles_{key}_collision", hits[key], surface="furniture")
    m, hit = kit.mesh(), kit.mesh()
    placed = []
    for e, n, facing, text, why in SIGNS:
        at = nearest_raised(kit, e, n, 0.15) or (e, n)       # else on the asphalt where the frame shows it
        if put.put("parking sign", *at, 0.3, paving=True) is None:
            continue
        sign(kit, m, hit, *at, bt.ground(kit, *at), facing, text)
        placed.append(f"({at[0]:.1f}, {at[1]:.1f}) {text.splitlines()[0]}: {why}")
    kiosk(kit, m, hit)
    bins(kit, m, hit)
    kit.node("lmk_car_parks_things", m, "landmark")
    kit.collider("lmk_car_parks_collision", hit, surface="furniture")
    put.note("car-park poles and signs")
    kit.note(f"{n_poles} tall car-park light poles, each at the south end of its shadow (a thin line 11 to 13 m long "
             "running north to the shadow of a cross-bar of two heads), +/- 0.5 m; the residence lots' from the twin "
             "heads seen from above among parked cars, +/- 1 m; a pole is left out where its shadow is not clear "
             "(lots under trees, the planted medians)", PHOTO, "measured")
    kit.note(f"pole height {POLE_H} m: shadow 11.5 m / 1.25 (the ratio measured on six walls), +/- 0.7 m; square grey "
             "pole, two flat heads on a cross-bar, round concrete footing 0.55 m high (footing height a guess)",
             PHOTO + "; " + VIDEO, "seen")
    kit.note("parking signs: " + "; ".join(placed) + ". Black board, white words, white band with PNW on top, black "
             "post; only the two near Nelson could be read in the frames, the rest carry generic 'Permit Parking'",
             VIDEO, "guess")
    kit.note(f"residence lot kiosk: roof {KIOSK[1][0]} by {KIOSK[1][1]} m centred at {KIOSK[0]} on the hatched island "
             "at the head of the middle row (+/- 0.3 m); eave height 2.8 m from its 1.2 m shadow beyond the roof's edge "
             "is a guess; what is under the roof (a bank of boxes) is a guess", PHOTO, "measured")
    kit.note(f"residence lot bins: {len(BINS)} lids where the photo shows them (+/- 0.2 m), {BIN_H} m high from their shadows; "
             "no brick walls: until 25 Dec 2026 a guessed walled pad of 7.5 by 6 m stood across the walk's fork, where the "
             "photo shows clear concrete and no wall's shadow", PHOTO, "measured")
