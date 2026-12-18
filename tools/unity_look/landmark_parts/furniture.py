"""Site furniture between the buildings: slab benches on the paver walk, black benches and a litter bin at its
Woodmar Avenue end, picnic and round tables, the residence plaza's tables.

Each thing stands where the 2023 15 cm aerial photo shows it (a pale slab or table top with its shadow) unless its
note says the place is a guess; what it looks like is from public walking-tour frames, looked at and drawn again
here, never copied. The props layer (tools/unity_look/props.py) keeps its own benches, bins and tables under the
Student Union and Gyte roofs: nothing here stands within 5 m of one of them. Simulation only.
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
# Pale concrete slab benches beside the paver walk north of the Student Union: (east, north, bearing of the long side)
SLAB_BENCHES = [(-116.3, 53.55, 90), (-23.4, 58.75, 65), (-7.4, 66.65, 72), (-9.0, 52.95, 150)]
SLAB = (1.8, 0.55, 0.45)                         # length, depth, height
# Black metal benches with backs at the paver walk's Woodmar end (W 7:50: on a paved bay between beds; places a
# guess): east, north, the bearing they face
BLACK_BENCHES = [(-154.5, 51.5, 180), (-151.5, 51.0, 180)]
BINS = [(-145.2, 42.6)]                          # dark slatted litter bin beside the map board (W 7:50)
# Picnic tables: (east, north, bearing of the long side, top colour); the residence plaza's tops are wood
PICNIC = [(64.2, 51.45, 90, "dark"),
          (276.9, -420.55, 120, "wood"), (275.7, -425.35, 0, "wood"), (287.8, -432.95, 90, "wood"),
          (298.2, -419.15, 125, "wood"), (298.5, -425.05, 55, "wood")]
# Dark round tables with four seats on the residence plaza (each a dark blot of table, seats and shadow)
ROUND = [(288.3, -415.25), (298.0, -422.45), (296.0, -427.85), (290.0, -430.25), (283.3, -433.05)]
# The stone lions before Nelson are drawn by nelson.py (two plinths and the bench between): drawing them here too put a
# second pair on top of those.
WOOD = (0.36, 0.22, 0.12)
DARK = "steel_dark"
GREY_TOP = (0.40, 0.41, 0.42)
PLINTH = (0.42, 0.42, 0.41)


def frame(bearing):
    """Unit vectors along a bearing and to its right, (east, north)."""
    ux, uy = bt.along(bearing)
    return (ux, uy), (uy, -ux)


def at(c, u, v, s, t):
    return (c[0] + u[0] * s + v[0] * t, c[1] + u[1] * s + v[1] * t)


def slab_bench(kit, m, hit, c, bearing, g):
    """A pale concrete slab on two square concrete legs, open between them (W 8:20)."""
    L, D, H = SLAB
    u, _ = frame(bearing)
    y = bt.yaw(bearing)
    kit.box(m, "concrete_pale", (*c, g + H - 0.06), (L, D, 0.12), y)
    for s in (-1, 1):
        leg = at(c, u, (0, 0), s * (L / 2 - 0.22), 0)
        kit.box(m, "concrete_pale", (*leg, g + (H - 0.12) / 2), (0.30, D - 0.06, H - 0.12), y)
    kit.box(hit, "steel_grey", (*c, g + H / 2), (L, D, H), y)


def black_bench(kit, m, hit, c, faces, g):
    """A black steel bench with a back and arms; `faces` is the bearing someone sitting on it looks along."""
    bearing = faces - 90                               # the long side runs across the way it faces
    u, v = frame(bearing)                              # v: to the right of the long side = the way it faces
    y = bt.yaw(bearing)
    L = 1.8
    kit.box(m, DARK, (*c, g + 0.44), (L, 0.46, 0.05), y)                                 # seat
    back = at(c, u, v, 0, -0.24)
    kit.box(m, DARK, (*back, g + 0.70), (L, 0.04, 0.40), y)                              # back
    for s in (-1, 1):
        p = at(c, u, v, s * (L / 2 - 0.03), 0)
        kit.box(m, DARK, (*p, g + 0.22), (0.05, 0.50, 0.44), y)                          # end frame
        kit.box(m, DARK, (*at(c, u, v, s * (L / 2 - 0.03), 0.02), g + 0.64), (0.05, 0.46, 0.04), y)     # arm
    kit.box(hit, "steel_grey", (*at(c, u, v, 0, -0.03), g + 0.45), (L, 0.56, 0.90), y)


def bin_(kit, m, hit, c, g):
    """A dark grey slatted round litter bin with a domed lid."""
    kit.cyl(m, (0.12, 0.12, 0.12), (*c, g), 0.30, 0.82, 10)
    kit.lathe(m, (0.08, 0.08, 0.08), (*c, g + 0.82), [(0.32, 0.0), (0.32, 0.04), (0.22, 0.12), (0.0, 0.16)], 10)
    kit.box(hit, "steel_grey", (*c, g + 0.49), (0.64, 0.64, 0.98))


def picnic(kit, m, hit, c, bearing, g, top):
    """A table 1.8 m long with a bench either side on one steel frame."""
    u, v = frame(bearing)
    y = bt.yaw(bearing)
    mat = WOOD if top == "wood" else GREY_TOP
    kit.box(m, mat, (*c, g + 0.74), (1.8, 0.76, 0.05), y)
    for t in (-0.66, 0.66):
        kit.box(m, mat, (*at(c, u, v, 0, t), g + 0.44), (1.8, 0.28, 0.05), y)
    for s in (-0.6, 0.6):                               # one A-frame at each end: two legs and the seats' bearer
        p = at(c, u, v, s, 0)
        for t in (-1, 1):
            kit.beam(m, DARK, (*at(c, u, v, s, 0.80 * t), g), (*p, g + 0.72), 0.05)
        kit.box(m, DARK, (*p, g + 0.40), (0.05, 1.6, 0.05), y)
    kit.box(hit, "steel_grey", (*c, g + 0.38), (1.8, 1.6, 0.76), y)


def round_table(kit, m, hit, c, g):
    """A dark round table with four round seats on arms from its foot."""
    kit.cyl(m, DARK, (*c, g + 0.72), 0.50, 0.04, 10)
    kit.cyl(m, DARK, (*c, g), 0.05, 0.72, 6)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        p = (c[0] + 0.75 * math.cos(a), c[1] + 0.75 * math.sin(a))
        kit.cyl(m, DARK, (*p, g + 0.42), 0.17, 0.04, 8)
        kit.beam(m, DARK, (*c, g + 0.08), (*p, g + 0.42), 0.04)
    kit.cyl(hit, "steel_grey", (*c, g), 0.95, 0.76, 8)


def build(kit):
    put = bt.Placer(kit)
    m, hit = kit.mesh(), kit.mesh()
    stood = []

    def place(what, e, n, r, **kw):
        c = put.put(what, e, n, r, **kw)
        if c:
            stood.append((what, c, r))
        return c
    for e, n, bearing in SLAB_BENCHES:
        c = place("slab bench", e, n, 0.9, reach=2.0)
        if c:
            slab_bench(kit, m, hit, c, bearing, bt.ground(kit, *c))
    for e, n, faces in BLACK_BENCHES:
        c = place("black bench", e, n, 0.9, paving=True)
        if c:
            black_bench(kit, m, hit, c, faces, bt.ground(kit, *c))
    for e, n in BINS:
        c = place("litter bin", e, n, 0.32, reach=2.0)
        if c:
            bin_(kit, m, hit, c, bt.ground(kit, *c))
    for i, (e, n, bearing, top) in enumerate(PICNIC):
        c = place("picnic table", e, n, 0.9, paving=i > 0, reach=2.0)
        if c:
            picnic(kit, m, hit, c, bearing, bt.ground(kit, *c), top)
    for e, n in ROUND:
        c = place("round table", e, n, 0.95, paving=True)
        if c:
            round_table(kit, m, hit, c, bt.ground(kit, *c))
    kit.node("lmk_furniture_things", m, "furniture")
    kit.collider("lmk_furniture_collision", hit, surface="furniture")

    put.note("benches, tables and a litter bin")
    kit.note("slab benches: four pale slabs 1.8 to 2.2 m long with their shadows at the edges of the paver walk, "
             "+/- 0.3 m, and which way each runs; size 1.8 x 0.55 x 0.45 m; a pale concrete slab on two square legs",
             PHOTO + "; look: " + bt.TOUR + " (W 8:20)", "measured")
    kit.note("two black steel benches with backs and arms and a dark slatted round litter bin at the Woodmar end of the "
             "paver walk: seen, with the four bollards and the map board; the trees hide them on the photo, so their "
             "places are a guess, +/- 4 m; sizes typical (seat 0.44 m, back to 0.9 m, bin 0.6 m across, 1 m high)",
             bt.TOUR + " (W 7:50-8:00)", "guess")
    kit.note("picnic table at the paver walk's east end: a table top with a bench either side on the photo, +/- 0.4 m; "
             "dark steel frame and grey top as seen beside that walk (W 41:20); 1.8 m long", PHOTO, "measured")
    kit.note("residence plaza between Peregrine and Griffin: five wooden picnic tables and five dark round tables with "
             "four seats each, every one where the photo shows its top and shadow, +/- 0.3 m, and how each picnic table "
             "is turned; the tables' looks (dark metal, seats on the frame)", PHOTO + "; H 0:34-0:36", "measured")
    kit.note("not built: the Gyte courtyard's benches and picnic table and the Student Union's north plaza (three "
             "benches, two bins, a board) lie in building shadow or under trees on the photo; the curved benches round "
             "the round paver plaza near (-76, 43) (2011, the photo shows only its rim); bins and a bike rack at doors "
             "named in worlds_src/street_view/entrances_2026-12-09.yaml (no place firmer than 'beside the door'); "
             "a dark bin seen at the central walk's island north end and Nelson's yellow yard bollards (no place on "
             "the photo); no bus stop is seen in any source", PHOTO + "; " + bt.TOUR, "seen")
