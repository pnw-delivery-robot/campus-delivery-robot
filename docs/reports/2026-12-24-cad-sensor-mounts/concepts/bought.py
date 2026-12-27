# /// script
# dependencies = ["pyyaml"]
# ///
"""Concept "bought": sensor mounts from off-the-shelf parts and hand-cut flat bar. A rough block model for
comparing principles, not a part to make. Millimetres, base_link. Holes, nuts and most screws are left out.
Makers' sizes and the sums are in bought.md; sensor sizes and mounting faces come from ../research.md.
Run from cad/:  cad run ../docs/reports/2026-12-24-cad-sensor-mounts/concepts/bought.py
"""
import itertools
import math
import sys
from pathlib import Path

import build123d as bd
from cad import model

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "cad" / "src"))
import frame  # noqa: E402
from lib import params  # noqa: E402

# ---- bought stock ------------------------------------------------------------------------------------
RAIL = 20.0                    # MISUMI HFS5-2020 (assumed). Spine: HFS5-2040, 20 x 40
SLOT_WIDTH = 6.0               # the rail's slot. Nothing here enters the slot except the nuts, so only the nuts change
BR_LEG, BR_T, BR_W = 20.0, 3.0, 18.0      # 80/20 20-4119 angle bracket, one M5 hole in each leg, 10 from the corner
BAR8, BAR316 = 3.175, 4.7625   # 1/8 in and 3/16 in 6061-T6511 flat bar
STRAP_W = 19.05                # 3/4 in
HEAD_M5, WASHER_M5 = 2.75, 1.8 # button head height; wedge-lock washer pair (typical, not read)
SPACER, SPACER_OD = 20.0, 8.0  # RAF M0609-4-AL, clear hole for M4
M2_POST, M2_AF = 10.0, 4.0     # Wuerth 971100244 M2 standoff, 10 body

PLACEHOLDERS = ("lidar_riser", "rplidar_c1", "camera_post", "camera_bracket", "oak_d_lite", "lidar3d_", "tof_bracket_", "vl53l1x_")
ALU, RAILC, BR, SENS = "#C9A227", "#5B8DB8", "#D9772B", "#30343A"


def lab(shape, label, colour):
    shape.label, shape.color = label, bd.Color(colour)
    return shape


def block(x, y, z):
    """A box from its limits."""
    (x0, x1), (y0, y1), (z0, z1) = x, sorted(y), z
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def slab(points, y0, y1):
    """A flat plate standing in the x-z plane, from y0 to y1, with straight sawn edges."""
    y0, y1 = sorted((y0, y1))
    wire = bd.Polyline(*[(x, y0, z) for x, z in points], close=True)
    return bd.Solid.extrude(bd.Face(bd.Wire(wire.edges())), bd.Vector(0, y1 - y0, 0))


def angle_bracket(corner, leg_a, leg_b, along):
    """20-4119: outer corner line through `corner`; leg_a, leg_b, along are unit axes; centred on `along`."""
    c, a, b, w = (bd.Vector(*v) for v in (corner, leg_a, leg_b, along))
    def leg(p, q):
        mid = c + p * (BR_LEG / 2) + q * (BR_T / 2)
        return bd.Plane(origin=mid, x_dir=p, z_dir=w) * bd.Box(BR_LEG, BR_T, BR_W)
    return leg(a, b) + leg(b, a)


def build():
    p = params.load()
    s, b = p["sensors"], p["body"]
    front = params.mm(b["frame"]["x_max"])
    top, deck = params.mm(b["frame"]["z_max"]), params.mm(b["deck_z"])
    back = params.mm(b["frame"]["x_min"])
    px = params.mm(b["uprights_x"][1])                       # the post stands over the front top cross rail
    pf, pb = px + RAIL / 2, px - RAIL / 2
    out = []
    add = lambda shape, label, colour=ALU: out.append(lab(shape, label, colour))

    # ---- post and foot -------------------------------------------------------------------------------
    post_top = 755.0
    under = top - RAIL                                       # underside of the top cross rails
    add(block((pb, pf), (-10, 10), (top, post_top)), "post_2020", RAILC)
    add(block((back, pf + 25), (-10, 10), (under - 40, under)), "spine_2040", RAILC)
    add(block((pb - BAR8, pb), (-STRAP_W / 2, STRAP_W / 2), (under, 745)), "post_back_strap")
    add(block((pf, pf + BAR8), (-STRAP_W / 2, STRAP_W / 2), (under, 420)), "post_front_plate")
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    n = lambda v: tuple(-i for i in v)
    add(angle_bracket((pf + BAR8, 0, under), X, Z, Y), "br_spine_front", BR)
    add(angle_bracket((pb - BAR8, 0, under), n(X), Z, Y), "br_spine_back", BR)
    for sy, side in ((1, "l"), (-1, "r")):
        ys = (0, sy, 0)
        add(angle_bracket((px, sy * 10, top), ys, Z, X), f"br_post_{side}", BR)
        add(angle_bracket((px, sy * 10, under), ys, n(Z), X), f"br_under_front_{side}", BR)
        add(angle_bracket((back + 10, sy * 10, under), ys, n(Z), X), f"br_under_rear_{side}", BR)
    for i, z in enumerate((375, 415, 475, 535, 595)):        # strap screw heads: the tightest place to the bucket
        x0 = pb - BAR8 - (BR_T if z == 375 else 0)
        h = WASHER_M5 + HEAD_M5
        add(bd.Pos(x0 - h / 2, 0, z) * (bd.Rot(0, 90, 0) * bd.Cylinder(4.75, h)), f"strap_head_{i}", BR)

    # ---- Unitree L2 ----------------------------------------------------------------------------------
    ex, _, ez, _, pitch, _ = s["lidar3d"]["pose"]
    ax = (math.sin(pitch), math.cos(pitch))                  # the unit's axis in x-z: forward, 15 deg below level
    base = (params.mm(ex) - 44.5 * ax[0], params.mm(ez) - 44.5 * ax[1])
    assert abs(base[0] + 43.0) < 0.05 and abs(base[1] - 811.5) < 0.05, base
    up = (-ax[1], ax[0])                                     # up along the base plane
    at = lambda a, t: (base[0] + a * ax[0] + t * up[0], base[1] + a * ax[1] + t * up[1])
    quad = lambda a0, a1, t0, t1: [at(a0, t0), at(a1, t0), at(a1, t1), at(a0, t1)]
    l2 = bd.Plane(origin=(base[0], 0, base[1]), x_dir=(0, 1, 0), z_dir=(ax[0], 0, ax[1]))
    add(l2 * bd.Cylinder(37.5, 65, align=(bd.Align.CENTER,) * 2 + (bd.Align.MIN,)), "unitree_l2", SENS)
    add(slab(quad(-BAR316, 0, -58, 52), -31.75, 31.75), "l2_plate")
    add(slab(quad(-BAR316 - RAIL, -BAR316, -88, 50), -10, 10), "l2_head_2020", RAILC)
    for sy, side in ((1, "l"), (-1, "r")):                   # two side plates carry the head on the post
        cheek = [(pf, 640), (pf, 753), (at(-BAR316 - 1, 0)[0] - 17.5, 753), at(-BAR316 - 1, -40),
                 at(-BAR316 - RAIL, -40), at(-BAR316 - RAIL, -88), (pb, 693), (pb, 640)]
        add(slab(cheek, sy * 10, sy * (10 + BAR316)), f"l2_cheek_{side}")
    for i, t in enumerate((-46, 46)):
        ox, oz = at(0, t)
        add(bd.Plane(origin=(ox, 0, oz), x_dir=(0, 1, 0), z_dir=(ax[0], 0, ax[1]))
            * bd.Cylinder(4.75, HEAD_M5, align=(bd.Align.CENTER,) * 2 + (bd.Align.MIN,)), f"l2_plate_head_{i}", BR)

    # ---- OAK-D Lite ----------------------------------------------------------------------------------
    cx, cz = params.mm(s["camera"]["pose"][0]), params.mm(s["camera"]["pose"][2])
    cam_back, cam_bot = cx - 17.5, cz - 19.0
    add(block((cam_back, cx), (-45.5, 45.5), (cam_bot, cam_bot + 28)), "oak_d_lite", SENS)
    leg_x, m4z = cam_back - SPACER, cam_bot + 18.5           # front face of the outward leg; M4 height
    for sy, side in ((1, "l"), (-1, "r")):                   # 1-1/2 x 1 x 1/8 in angle, trimmed
        a = block((leg_x - BAR8, pf - 1), (sy * 10, sy * (10 + BAR8)), (m4z - 20, m4z + 20))
        a += block((leg_x - BAR8, leg_x), (sy * 10, sy * 48.1), (m4z - 10, m4z + 10))
        add(a, f"cam_angle_{side}")
        rod = bd.Rot(0, 90, 0) * (bd.Cylinder(SPACER_OD / 2, SPACER) - bd.Cylinder(2.15, SPACER))
        add(bd.Pos(cam_back - SPACER / 2, sy * 37.5, m4z) * rod, f"cam_spacer_{side}")

    # ---- RPLIDAR C1 ----------------------------------------------------------------------------------
    lx, lz = params.mm(s["lidar"]["pose"][0]), params.mm(s["lidar"]["pose"][2])
    c1 = lz - 29.8
    add(block((lx - 27.8, lx + 27.8), (-27.8, 27.8), (c1, c1 + 41.3)), "rplidar_c1", SENS)
    add(block((52, 128), (-46, 46), (c1 - BAR316, c1)), "c1_plate")
    for (x, y) in itertools.product((60, front - 10), (-38, 38)):
        tag = f"{x:.0f}_{'l' if y > 0 else 'r'}"
        add(bd.Pos(x, y, 0) * block((-2.5, 2.5), (-2.5, 2.5), (deck, c1 - BAR316)), f"c1_stud_{tag}", BR)
        add(bd.Pos(x, y, c1 + 2) * bd.Cylinder(4.6, 4), f"c1_nut_{tag}", BR)

    # ---- curb sensors --------------------------------------------------------------------------------
    for (tx, ty, tz, _, tp, _), side in zip(s["tof"]["poses"], ("l", "r")):
        tx, ty, tz = params.mm(tx), params.mm(ty), params.mm(tz)
        sy = 1 if ty > 0 else -1
        d, u = (math.cos(tp), -math.sin(tp)), (math.sin(tp), math.cos(tp))
        pt = lambda a, t: (tx + a * d[0] + t * u[0], tz + a * d[1] + t * u[1])
        q = lambda a0, a1, t0, t1: [pt(a0, t0), pt(a1, t0), pt(a1, t1), pt(a0, t1)]
        add(slab(q(-1.1, 1.1, -6.35, 6.35), ty - 8.9, ty + 8.9), f"vl53l1x_{side}", SENS)
        for j in (-6.4, 6.4):
            add(slab(q(-1.1 - M2_POST, -1.1, -2, 2), ty + j - 2, ty + j + 2), f"tof_post_{side}_{'a' if j < 0 else 'b'}", BR)
        cx_, cz_ = pt(-1.1 - M2_POST, 0)
        add(angle_bracket((cx_, ty + sy * 10, cz_), (-d[0], 0, -d[1]), (0, -sy, 0), (u[0], 0, u[1])), f"br_tof_{side}", BR)
        pv = pt(-1.1 - M2_POST - 10, 0)                      # the M5 the angle is set about
        upright = [(92, deck), (front, deck), (front, 232), (pv[0] + 9.5, 240), (pv[0] + 9.5, pv[1] + 9.5), (92, pv[1] + 9.5)]
        add(slab(upright, ty + sy * 10, ty + sy * (10 + BAR316)), f"tof_upright_{side}")
        add(angle_bracket((front - 10, ty + sy * 10, deck), (0, -sy, 0), Z, X), f"br_tof_foot_{side}", BR)
    return out


def overlaps(a, b):
    ba, bb = a.bounding_box(), b.bounding_box()
    if any(getattr(ba.max, k) <= getattr(bb.min, k) + 1e-6 or getattr(bb.max, k) <= getattr(ba.min, k) + 1e-6 for k in "XYZ"):
        return 0.0
    common = a & b
    if common is None:
        return 0.0
    solids = common.solids() if hasattr(common, "solids") else [x for c in common for x in c.solids()]
    return sum(x.volume for x in solids)


def check(mine, context):
    assert overlaps(bd.Box(10, 10, 10), bd.Pos(9, 0, 0) * bd.Box(10, 10, 10)) > 99, "the overlap check itself is broken"
    bad = [(a.label, b.label, round(v, 2)) for a, b in itertools.chain(
        itertools.combinations(mine, 2), itertools.product(mine, context)) if (v := overlaps(a, b)) > 0.05]
    assert not bad, bad
    byl = {m.label: m for m in mine}
    ctx = {c.label: c for c in context}
    for need in ("bucket", "pi5", "battery_20ah", "deck_plate", "top_cross_1", "lower_cross_2", "electronics_box"):
        assert need in ctx, need
    for m in mine:
        assert m.is_valid and len(m.solids()) == 1, m.label
        bb = m.bounding_box()
        assert bb.max.X <= 130.001 and bb.max.Z <= 875 and abs(bb.max.Y) <= 280, m.label
        if bb.max.Z > 385 and bb.min.Z < 635:                # beside the bucket, not under it
            assert bb.min.X > -50, (m.label, bb.min.X)
    print("bucket gap behind strap heads", round(min(byl[k].bounding_box().min.X for k in byl if k.startswith("strap_head") and k != "strap_head_0") + 50, 2))
    print("spine to battery", round(byl["spine_2040"].distance_to(ctx["battery_20ah"]), 1),
          "| Pi to nearest mount", round(min(m.distance_to(ctx["pi5"]) for m in mine), 1),
          "| L2 to post", round(byl["unitree_l2"].distance_to(byl["post_2020"]), 1),
          "| top", round(max(m.bounding_box().max.Z for m in mine), 1))
    # the 2D LiDAR: nothing of ours in its laser plane (z 300 +/- 3) inside the front 230 deg; the camera: its picture is empty
    band = block((-60, 130), (-200, 200), (297, 303))
    for m in mine:
        if m.label != "rplidar_c1" and overlaps(m, band):
            c = (m & band).bounding_box()
            worst = min(180 - abs(math.degrees(math.atan2(y, x - 90))) for x in (c.min.X, c.max.X) for y in (c.min.Y, c.max.Y))
            raise AssertionError(("in the laser plane", m.label, worst))
    mass = {m.label: m.volume * 2.70e-6 for m in mine if m.label not in ("unitree_l2", "oak_d_lite", "rplidar_c1") and "vl53" not in m.label}
    for k, kg_m, ln in (("post_2020", 0.50, 370), ("l2_head_2020", 0.50, 138), ("spine_2040", 0.88, 475)):
        assert abs(max(byl[k].bounding_box().size) - ln) < 6, (k, byl[k].bounding_box().size)
        mass[k] = kg_m * ln / 1000
    grp = lambda *ks: round(sum(v for k, v in mass.items() if any(q in k for q in ks)), 3)
    print("kg: head", grp("l2_"), "| post+strap+front", grp("post_2020", "post_back", "post_front"), "| foot brackets", grp("br_post", "br_spine", "br_under"),
          "| spine", grp("spine_2040"), "| cam", grp("cam_"), "| c1", grp("c1_"), "| curb both", grp("tof"), "| all", round(sum(mass.values()), 3))


@model
def bought():
    mine = build()
    context = [c for c in frame.build_body().children if not c.label.startswith(PLACEHOLDERS)]
    check(mine, context)
    return bd.Compound(children=[bd.Compound(children=mine, label="mounts"), bd.Compound(children=context, label="cart")], label="bought")


if __name__ == "__main__":
    bought()
