"""Signs between the buildings: black and old-gold building name signs, campus map boards, the entrance pylons at
169th and 173rd Street, the corner sign at 169th and Woodmar, the University Village sign, hall signs, two flagpoles.

Places are from the 2023 15 cm aerial photo (a board is a pale bar with its shadow north of it); looks and wording
are from public walking-tour frames, looked at and drawn again here, never copied. Lettering is kit.sign's own font,
so no letter form is the university's; no logo or seal is drawn. Simulation only.
"""
import importlib.util
from pathlib import Path

_s = importlib.util.spec_from_file_location("landmark_between", Path(__file__).with_name("_between.py"))
bt = importlib.util.module_from_spec(_s)
_s.loader.exec_module(bt)

BLACK, GOLD, WHITE = (0.02, 0.02, 0.02), (0.58, 0.42, 0.16), (0.92, 0.92, 0.90)
HEADER = "PURDUE UNIVERSITY NORTHWEST"
STACKED = "PURDUE\nUNIVERSITY\nNORTHWEST"
BLUE_GREY = (0.26, 0.33, 0.40)


def posts(kit, m, c, bearing, half, g, top, side=0.10):
    ux, uy = bt.along(bearing)
    for s in (-1, 1):
        p = (c[0] + s * ux * half, c[1] + s * uy * half, g + top / 2)
        kit.box(m, "steel_dark", p, (side, side, top), bt.yaw(bearing))


def plants(kit, m, put, c, bearing, half, out, n, r, h, mat="shrub_green"):
    """A row of n low plants `out` metres in front of (right of) a board, each one only where it stands clear."""
    ux, uy = bt.along(bearing)
    for k in range(n):
        s = (k - (n - 1) / 2) * (2 * half / max(1, n - 1)) if n > 1 else 0.0
        p = (c[0] + ux * s + uy * out, c[1] + uy * s - ux * out)
        if bt.clear(kit, *p, r) and bt.route_distance(kit, *p)[0] > bt.ROUTE_SIDE + r:
            bt.dome(kit, m, mat, (*p, bt.ground(kit, *p)), r, h * (0.85 + 0.3 * ((k * 7) % 3) / 2))


def name_sign(kit, m, hit, c, bearing, text, g, w=2.0):
    """Two black posts, a low old-gold panel with the name in black, a black strip with the university's name above."""
    y = bt.yaw(bearing)
    top, big, low = text.split("|")
    posts(kit, m, c, bearing, w / 2 + 0.08, g, 1.38, 0.16)
    kit.box(m, "sign_gold", (*c, g + 0.81), (w, 0.07, 0.72), y)
    kit.box(m, "sign_black", (*c, g + 1.26), (w, 0.07, 0.18), y)
    bt.board(kit, m, big, c, bearing, w - 0.30, g + 0.68, g + (0.98 if top else 1.12), BLACK, None, thick=0.07)
    for line, z0, z1 in ((top, 1.01, 1.12), (low, 0.52, 0.63)):
        if line:
            bt.board(kit, m, line, c, bearing, w - 0.30, g + z0, g + z1, BLACK, None, thick=0.07, px_per_m=200)
    bt.board(kit, m, HEADER, c, bearing, w - 0.20, g + 1.21, g + 1.31, GOLD, None, thick=0.07, px_per_m=220)
    kit.box(hit, "steel_grey", (*c, g + 0.69), (w + 0.32, 0.18, 1.38), y)


def map_board(kit, m, hit, c, bearing, g, w=1.4):
    y = bt.yaw(bearing)
    posts(kit, m, c, bearing, w / 2 + 0.045, g, 2.2, 0.09)
    kit.box(m, "sign_cream", (*c, g + 1.40), (w, 0.06, 1.0), y)
    kit.box(m, "sign_black", (*c, g + 2.03), (w, 0.06, 0.26), y)
    kit.box(m, (0.52, 0.58, 0.46), (*c, g + 1.27), (w - 0.24, 0.08, 0.58), y)           # the map itself: a plain field
    bt.board(kit, m, HEADER, c, bearing, w - 0.16, g + 1.97, g + 2.09, GOLD, None, thick=0.06, px_per_m=220)
    bt.board(kit, m, "CAMPUS MAP", c, bearing, w - 0.3, g + 1.62, g + 1.86, BLACK, None, thick=0.06, px_per_m=160)
    kit.box(hit, "steel_grey", (*c, g + 1.1), (w + 0.2, 0.14, 2.2), y)


def hall_sign(kit, m, hit, c, bearing, text, g, field):
    y = bt.yaw(bearing)
    kit.box(m, "steel_dark", (*c, g + 0.5), (0.10, 0.10, 1.0), y)
    kit.box(m, field, (*c, g + 1.6), (1.2, 0.06, 1.2), y)
    bt.board(kit, m, text, c, bearing, 1.0, g + 1.30, g + 1.90, GOLD, None, thick=0.06, px_per_m=160)
    kit.box(hit, "steel_grey", (*c, g + 1.1), (1.2, 0.12, 2.2), y)


def pylon(kit, m, hit, c, bearing, h, text, g, t=0.45):
    """A tall entrance sign: a ribbed black post, on it a black panel that widens to one side with the entrance's
    name in white, and a cream box on top with the university's name. Proportions from one tour frame (P 0:52)."""
    w = 0.36 * h                                          # the cream box's width; post 0.65 w, panel 0.59 w high
    hc, hp, wp = 0.56 * w, 0.59 * w, 0.65 * w
    ux, uy = bt.along(bearing)
    nx, ny = uy, -ux
    y = bt.yaw(bearing)
    z1 = g + h - hc                                       # top of the black panel
    z0 = z1 - hp                                          # its foot, the post's top
    e = w / 2 - wp                                        # the post's south (or west) edge; its other edge at w / 2

    def P(sv, z, k):                                      # sv along the board, k across it (+: the right-hand face)
        return (c[0] + ux * sv + nx * k, c[1] + uy * sv + ny * k, z)
    kit.box(m, "sign_black", P(w / 2 - wp / 2, (g + z0) / 2, 0), (wp, t, z0 - g), y)
    for k in range(1, 5):                                 # the post's ribs, both faces
        kit.box(m, "sign_black", P(e + wp * k / 5, (g + z0) / 2, 0), (0.05, t + 0.06, z0 - g - 0.1), y)
    quad = [(w / 2, z0), (w / 2, z1), (-w / 2, z1), (e, z0)]      # the panel, widening upward to one side
    mt = kit.mat("sign_black")
    for k in (-1, 1):
        q = [P(sv, z, k * t / 2) for sv, z in (quad if k > 0 else quad[::-1])]
        m.quad(mt, *q, (k * nx, k * ny, 0))
    for (sa, za), (sb, zb) in zip(quad, quad[1:] + quad[:1]):
        dx, dz = sb - sa, zb - za
        L = (dx * dx + dz * dz) ** 0.5
        o = (dz / L, -dx / L)                             # outward in the board's plane (quad runs clockwise there)
        m.quad(mt, P(sa, za, -t / 2), P(sb, zb, -t / 2), P(sb, zb, t / 2), P(sa, za, t / 2),
               (ux * o[0], uy * o[0], o[1]))
    kit.box(m, "sign_cream", P(0, z1 + hc / 2, 0), (w + 0.04, t + 0.06, hc), y)
    bt.board(kit, m, STACKED, P(0, 0, 0)[:2], bearing, w - 0.3, z1 + 0.08, z1 + hc - 0.08, BLACK, None, thick=t + 0.06)
    bt.board(kit, m, text, P(e + wp / 2, 0, 0)[:2], bearing, wp - 0.1, z0 + 0.08, z1 - 0.1, WHITE, None, thick=t)
    kit.box(hit, "steel_grey", P(0, g + h / 2, 0), (w, t + 0.1, h), y)


def wall_sign(kit, m, hit, c, bearing, length, g, panels):
    """A long sign on a low red-brick wall with a pale cap, read from the right of `bearing`.

    panels: (share of the length, field colour, lettering colour, text), from the reader's left."""
    y = bt.yaw(bearing)
    ux, uy = bt.along(bearing)
    kit.box(m, "brick_red_brown", (*c, g + 0.27), (length, 0.60, 0.54), y)
    kit.box(m, "concrete_pale", (*c, g + 0.59), (length + 0.12, 0.72, 0.10), y)
    s = -(length - 0.3) / 2
    for share, field, ink, text in panels:
        pw = share * (length - 0.3)
        pc = (c[0] + ux * (s + pw / 2), c[1] + uy * (s + pw / 2))
        kit.box(m, field, (*pc, g + 1.12), (pw, 0.22, 0.96), y)
        bt.board(kit, m, text, pc, bearing, pw - 0.3, g + 0.78, g + 1.46, ink, None, thick=0.22, both=False)
        s += pw
    kit.box(hit, "steel_grey", (*c, g + 0.8), (length + 0.12, 0.72, 1.6), y)


def flagpole(kit, m, hit, c, h, g):
    kit.cyl(m, "concrete_pale", (*c, g - 0.02), 0.45, 0.10, 12)
    kit.cyl(m, "aluminium", (*c, g + 0.08), 0.085, h - 0.08, 8, r_top=0.04)
    kit.lathe(m, "sign_gold", (*c, g + h), [(0.0, 0.0), (0.07, 0.05), (0.07, 0.10), (0.0, 0.16)], 6)
    kit.box(hit, "steel_grey", (*c, g + h / 2), (0.2, 0.2, h))


def flag(kit, name, c, h, g, fly=2.4, hoist=1.5):
    """Stars and stripes drawn as thirteen strips and a plain blue canton, flying east; its own node, so it can move."""
    m = kit.mesh()
    top = g + h - 0.25
    for k in range(13):
        z = top - (k + 0.5) * hoist / 13
        x0 = 0.4 * fly if k < 7 else 0.0
        mat = (0.55, 0.04, 0.06) if k % 2 == 0 else (0.90, 0.90, 0.88)
        kit.box(m, mat, (c[0] + 0.06 + (x0 + fly) / 2, c[1], z), (fly - x0, 0.012, hoist / 13))
    canton = (c[0] + 0.06 + 0.2 * fly, c[1], top - 3.5 * hoist / 13)
    kit.box(m, (0.05, 0.08, 0.28), canton, (0.4 * fly, 0.012, 7 * hoist / 13))
    kit.node(name, m, "flag", static=False, pivot=(c[0], c[1], top - hoist / 2))
    kit.motion(name, "swing", (0.0, 0.0, 1.0), 14.0, 5.0, "turns a little about the pole; amplitude and period chosen")


def build(kit):
    put = bt.Placer(kit)
    m, hit, green = kit.mesh(), kit.mesh(), kit.mesh()
    for e, n, bearing, text in bt.NAME_SIGNS:
        c = put.put(f"name sign {text.split('|')[1].split()[0].title()}", e, n, 0.75)
        if c:
            name_sign(kit, m, hit, c, bearing, text, bt.ground(kit, *c))
            ring = bt.oval(c, 1.7, 1.0, bearing)
            if all(bt.clear(kit, *p, 0.0) for p in ring):
                kit.prism(green, "mulch", ring, bt.ground(kit, *c) - 0.02, bt.ground(kit, *c) + 0.05)
            for side in (bearing, bearing + 180):
                plants(kit, green, put, c, side, 1.2, 0.55, 5, 0.32, 0.38, (0.13, 0.27, 0.08))
    for e, n, bearing, old in bt.MAP_BOARDS:
        c = put.put("map board", e, n, 0.6, paving=bool(old))
        if c:
            map_board(kit, m, hit, c, bearing, bt.ground(kit, *c))
            if old:
                kit.replaces(old)
    for (e, n, bearing, text), field in zip(bt.HALL_SIGNS, (BLUE_GREY, BLACK)):
        c = put.put(f"hall sign {text.split()[0].title()}", e, n, 0.5)
        if c:
            hall_sign(kit, m, hit, c, bearing, text, bt.ground(kit, *c), field)
    for e, n, bearing, h, text in bt.PYLONS:
        c = put.put(f"entrance pylon {text.split()[0].title()}", e, n, 0.8, paving=True)
        if c:
            pylon(kit, m, hit, c, bearing, h, text, bt.ground(kit, *c))
    e, n, bearing, length = bt.CORNER_SIGN
    c = put.put("corner sign at 169th and Woodmar", e, n, 1.2)
    if c:
        wall_sign(kit, m, hit, c, bearing + 180, length, bt.ground(kit, *c), [(1.0, "sign_gold", BLACK, HEADER)])
        plants(kit, green, put, c, bearing + 180, length / 2, 0.75, 6, 0.38, 0.5)
        plants(kit, green, put, c, bearing + 180, length / 2 + 0.3, 1.45, 8, 0.3, 0.26, "flower_pink")
    e, n, bearing, length = bt.VILLAGE_SIGN
    c = put.put("University Village sign", e, n, 1.2)
    if c:
        wall_sign(kit, m, hit, c, bearing, length, bt.ground(kit, *c),
                  [(0.33, "sign_black", WHITE, STACKED),
                   (0.67, "sign_gold", BLACK, "THE UNIVERSITY VILLAGE\nStudent Housing")])
        plants(kit, green, put, c, bearing + 180, length / 2 + 0.4, 0.8, 7, 0.26, 0.9, (0.24, 0.31, 0.12))
    for i, (e, n, h) in enumerate(bt.FLAGPOLES):
        c = put.put("flagpole", e, n, 0.45)
        if c:
            g = bt.ground(kit, *c)
            flagpole(kit, m, hit, c, h, g)
            flag(kit, f"lmk_signs_flag_{i}", c, h, g)
    kit.node("lmk_signs_boards", m, "sign")
    kit.node("lmk_signs_planting", green, "planting")
    kit.collider("lmk_signs_collision", hit, surface="furniture")
    put.note("signs and flagpoles")
    photo = "2023 15 cm aerial photo (Indiana GIO, CC0)"
    kit.note("where each name sign, pylon, corner sign and flagpole stands, and which way its board runs: the board's pale "
             "bar and its shadow, +/- 0.5 m. The 169th Street pylon stands on the paved tip of its island, 0.4 m south of "
             "the photo's place to keep the crossing clear", photo, "measured")
    kit.note("the 173rd Street pylon: the photo has it near (-8.8, -339.85), +/- 1.5 m, which is car surface in the "
             "simulator; it stands in the simulator's planted bed 3 m to the north-west instead", photo, "guess")
    kit.note("flagpole heights 11.7 m (Student Union loop, from its pale footing; sulb.py draws no second pole) and "
             "10.8 m (Lawshe's west lawn): shadow length / 1.25; pylon "
             "5.3 m at 169th Street the same way; corner sign 4.5 m long", photo, "measured")
    kit.note("name signs: two black posts, a low old-gold panel (small line, large name, small line, in black), a black "
             "strip with the university's name in gold, hostas in a mulch bed round the posts; "
             "wording of the Powers, Classroom Office and Gyte signs. The real letters are a serif face; ours the kit's",
             bt.TOUR, "seen")
    kit.note("wording of the Anderson and Lawshe signs: the buildings' public names in the same pattern; the signs "
             "themselves were not read", "campus_manifest.json building names", "guess")
    kit.note("name sign 2.0 m wide and 1.4 m high, map board 1.4 m wide, pylon 0.45 m thick, hall signs 1.2 m square: "
             "sizes against people and doors in the frames, +/- 20 %", bt.TOUR, "guess")
    kit.note("pylons: a ribbed black post 0.65 as wide as the cream box on top, between them a black panel widening upward "
             "to one side; cream box 0.56 and panel 0.59 of the box's width high, the box 0.36 of the height wide: "
             "proportions measured on frame P 0:52 (one side seen; the 173rd Street pylon drawn the same)", bt.TOUR, "seen")
    kit.note("pylons: cream panel with the university's name over the entrance's name in white on black; "
             "corner sign and University Village sign: panels on a low red-brick wall with a pale cap; shrubs and pink "
             "flowers before the corner sign; the Village sign's tall grass is put behind it, so the lettering reads",
             bt.TOUR, "seen")
    kit.note("where the University Village sign and the Peregrine and Griffin hall signs stand: pale marks at the housing "
             "drive and by each hall's walk, +/- 5 m; which way they face", photo, "guess")
    kit.note("the map board at the Woodmar end of the paver walk: seen there, its place +/- 3 m; the one east of Potter "
             "stands in for the props layer's blank board at the same spot, which the simulator has as car surface",
             bt.TOUR + " (W 7:40); survey note for [-46, 196]", "seen")
    kit.note("flags: stars and stripes as thirteen strips and a plain canton (no stars drawn); which flags fly, and that "
             "they fly east, is not known", "chosen", "guess")
    kit.note("not built: the Hospitality and Tourism Management sign and two more map boards seen in the tour (their "
             "places could not be fixed on the photo); the falcon and griffin drawings on the hall signs (logos are not "
             "copied)",
             "P 0:26, W 9:20, 46:10", "seen")
