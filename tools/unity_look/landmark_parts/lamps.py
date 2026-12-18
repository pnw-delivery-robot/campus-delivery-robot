"""Lamp posts along the walks: black square poles with one flat square head, and the round column lights of the
walk from 173rd Street to the Nelson building. Each stands where the 2023 15 cm aerial photo shows its shadow.

A post is the south end of a thin shadow 5 to 6 m long that ends in the head's own small shadow; 50 posts and 12
columns were found that way (docs/reports/2026-12-16-campus-one-to-one/). Walks under trees and in building shadow
show no lamp shadow, so those lamps are missing, not guessed. Looks are from walking-tour frames. Simulation only.
"""
import importlib.util
import math
from pathlib import Path

_s = importlib.util.spec_from_file_location("landmark_between", Path(__file__).with_name("_between.py"))
bt = importlib.util.module_from_spec(_s)
_s.loader.exec_module(bt)

POLE, HEIGHT = 0.13, 4.3                 # square pole; height = shadow / 1.25, +/- 0.5 m
HEAD, HEAD_T, ARM = 0.52, 0.12, 0.34     # flat square head on a short arm
COL_R, COL_H = 0.11, 3.8                 # column light
GOLD = (0.58, 0.42, 0.16)
GROUPS = 8                               # lamps are split into a few nodes by place, so Unity can cull them
# Two more posts found the same way on 17 Dec 2026 (_between.LAMPS has the first 50): on the paver walk's south edge
# at the diagonal walk, and in front of Griffin Hall's east-end porch
MORE_LAMPS = [(-6.4, 47.55, 0), (381.4, -387.65, 0)]


def lamp(kit, m, hit, e, n, g, toward, banner):
    """One square-head lamp at (e, n); `toward` is the bearing (anticlockwise from east) its head leans to."""
    a = math.radians(toward)
    ux, uy = math.cos(a), math.sin(a)
    kit.cyl(m, "concrete_pale", (e, n, g - 0.02), 0.22, 0.12, 8)
    kit.box(m, "steel_dark", (e, n, g + 0.10 + (HEIGHT - 0.10) / 2), (POLE, POLE, HEIGHT - 0.10), toward)
    kit.box(m, "steel_dark", (e + ux * ARM / 2, n + uy * ARM / 2, g + HEIGHT - 0.05), (ARM, 0.07, 0.07), toward)
    hc = (e + ux * (ARM + HEAD / 2 - 0.06), n + uy * (ARM + HEAD / 2 - 0.06))
    kit.box(m, "steel_dark", (*hc, g + HEIGHT - HEAD_T / 2 + 0.02), (HEAD, HEAD, HEAD_T), toward)
    kit.box(m, "lamp_glass", (*hc, g + HEIGHT - HEAD_T - 0.0), (HEAD - 0.14, HEAD - 0.14, 0.03), toward, faces="all")
    kit.box(hit, "steel_grey", (e, n, g + HEIGHT / 2), (0.22, 0.22, HEIGHT), toward)
    if banner:                                           # a black and old-gold banner on two short arms, away from the head
        vx, vy = -uy, ux
        z0, z1, w = g + 2.45, g + 3.85, 0.62
        for z in (z0 - 0.03, z1 + 0.03):
            kit.box(m, "steel_dark", (e + vx * (POLE / 2 + w / 2 + 0.03), n + vy * (POLE / 2 + w / 2 + 0.03), z),
                    (w + 0.10, 0.03, 0.03), toward + 90)
        c = (e + vx * (POLE / 2 + 0.06 + w / 2), n + vy * (POLE / 2 + 0.06 + w / 2))
        bearing = 90.0 - (toward + 90)
        kit.box(m, "sign_black", (*c, (z0 + z1) / 2), (w, 0.012, z1 - z0), toward + 90)
        bt.board(kit, m, "P\nN\nW", c, bearing, w - 0.10, z0 + 0.42, z1 - 0.10, GOLD, None, thick=0.014, px_per_m=160,
                 spacing=1.0)
        for s in (-1, 1):                                # the gold foot of the banner, both faces
            p = (c[0] + s * ux * 0.008, c[1] + s * uy * 0.008)
            kit.box(m, "sign_gold", (*p, z0 + 0.17), (w, 0.004, 0.30), toward + 90)


def column(kit, m, hit, e, n, g):
    kit.cyl(m, "steel_dark", (e, n, g), COL_R, COL_H - 0.75, 10)
    kit.cyl(m, "lamp_glass", (e, n, g + COL_H - 0.75), COL_R - 0.012, 0.50, 10)
    kit.cyl(m, "steel_dark", (e, n, g + COL_H - 0.25), COL_R, 0.25, 10)
    kit.box(hit, "steel_grey", (e, n, g + COL_H / 2), (2 * COL_R, 2 * COL_R, COL_H))


def build(kit):
    put = bt.Placer(kit)
    looks, hits = {}, {}
    stood = []
    for e, n, banner in bt.LAMPS + MORE_LAMPS:
        at = put.put("lamp", e, n, 0.22)
        if at is None:
            continue
        toward = bt.toward_paving(kit, *at)
        key = int((at[1] + 520) // (960 / GROUPS))
        m, hit = looks.setdefault(key, kit.mesh()), hits.setdefault(key, kit.mesh())
        lamp(kit, m, hit, *at, bt.ground(kit, *at), 90.0 if toward is None else toward, banner)
        stood.append(at)
    for e, n in bt.COLUMNS:
        at = put.put("column light", e, n, COL_R)
        if at is None:
            continue
        key = int((at[1] + 520) // (960 / GROUPS))
        m, hit = looks.setdefault(key, kit.mesh()), hits.setdefault(key, kit.mesh())
        column(kit, m, hit, *at, bt.ground(kit, *at))
        stood.append(at)
    for key in sorted(looks):
        kit.node(f"lmk_lamps_{key}", looks[key], "lamp_post")
        kit.collider(f"lmk_lamps_{key}_collision", hits[key], surface="furniture")
    for name, p in bt.PROPS_LAMPS.items():               # ours within 4 m stands in for the props layer's guess
        if any(math.dist(p, q) < 4.0 for q in stood):
            kit.replaces(name)
    put.note("lamp posts and column lights")
    src = "2023 15 cm aerial photo (Indiana GIO, CC0): each post's shadow, found by a line filter and checked by eye"
    kit.note(f"{len(bt.LAMPS) + len(MORE_LAMPS)} square-head lamp posts and {len(bt.COLUMNS)} column lights found, "
             "each at the south end "
             "of its shadow, +/- 0.5 m (x from the shadow line, y from its end)", src, "measured")
    kit.note(f"post height {HEIGHT} m and column height {COL_H} m: shadow length / 1.25 (the ratio measured on six walls), "
             "+/- 0.5 m; the same height is used for every post", src, "measured")
    kit.note("black square pole, flat square head on a short arm, pale round footing; column: black cylinder with a "
             "pale band below a black cap; pole 0.13 m, head 0.52 m, column 0.22 m across",
             "walking-tour frames W 10:50, 11:30, 15:10-15:40, 36:00-36:40 (18 Jul 2023), looked at only", "seen")
    kit.note("which way each head points: toward the nearest paving", "chosen", "guess")
    kit.note("black and old-gold banners with our own 'PNW' lettering on four posts; banners were seen on many posts, "
             "which ones is not known (the real ones carry portraits and a slogan: not drawn)",
             "W 13:40, 16:50, 32:40, 33:30; survey note on the post north-east of the Classroom Office Building", "guess")
    kit.note("not found on the photo, so not built: lamps under tree crowns and in building shadow (the paver walk west of "
             "the Student Union, the lawns west of Gyte and the Classroom Office Building, the residence halls' courts), "
             "the tall car-park poles (the props layer has three), the Calumet Hall site (a car park in 2023)",
             "the same photo", "seen")
