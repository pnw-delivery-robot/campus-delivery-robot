# /// script
# dependencies = ["pyyaml"]
# ///
"""Sensor mounts, concept "printed": one ASA piece per sensor, metal only for hardware and for the post's foot.

A block model for comparing ideas, not a finished part: edges are not rounded, threads are plain cylinders.
Millimetres, base_link (X forward, Y left, Z up, origin on the ground under the drive axle). The neighbours are the
real ones from cad/src/frame.py, minus its placeholder mounts and sensors. Reasons and sums: printed.md.
Check: cad run printed.py, then on a printed part
cad model dfm "$ID" --process printing --material abs --build-volume 250x250x250 (it has no asa; abs is the nearest)
"""
import math
import sys
from pathlib import Path

import build123d as bd
from cad import model

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "cad" / "src"))
import frame  # noqa: E402
from lib import params, style  # noqa: E402

SLOT = 6.0             # assumed MISUMI HFS5-2020 slot; only named here, no feature depends on it (R14)
ASA_G_CM3 = 1.07       # typical ASA datasheet value, 100 % solid
SHIM = 1.0             # nominal metal shim pack under each C1 foot (levelling)
M5_HOLE, M5_SLEEVE = 7.2, 7.0       # hole in the plastic / outside of the metal sleeve
ASA_COL = "#D9772B"
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
PLACEHOLDERS = ("lidar_riser", "rplidar_c1", "camera_post", "camera_bracket", "oak_d_lite", "lidar3d", "vl53l1x", "tof_bracket")


def ext(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def rod(start, direction, length, d):
    return bd.Plane(origin=start, z_dir=direction).location * bd.Cylinder(
        d / 2, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))


def tube(start, direction, length, d_out, d_in):
    return rod(start, direction, length, d_out) - rod(start, direction, length, d_in)


def prism(points_xz, y0, y1):
    face = bd.Plane.XZ * bd.Polygon(*points_xz, align=None)
    return bd.Pos(0, y0, 0) * bd.extrude(face, y1 - y0, dir=Y)     # dir: a clockwise polygon would go the other way


def neg(v):
    return tuple(-c for c in v)


def add(p, v, t):
    return tuple(a + b * t for a, b in zip(p, v))


def screw(seat, into, d, length, head_d, head_h):
    """seat = under the head, into = the way it goes in."""
    return rod(seat, into, length, d) + rod(seat, neg(into), head_h, head_d)


# ---- the exact sensor poses --------------------------------------------------------------------------
def poses():
    s = params.load()["sensors"]
    mm = params.mm
    c1, cam, l2 = s["lidar"]["pose"], s["camera"]["pose"], s["lidar3d"]["pose"]
    below = l2[4] - math.pi / 2                               # 15 deg below level
    axis, up = (math.cos(below), 0, -math.sin(below)), (math.sin(below), 0, math.cos(below))
    eye = (mm(l2[0]), 0, mm(l2[2]))
    tofs = [((mm(p[0]), mm(p[1]), mm(p[2])), p[4]) for p in s["tof"]["poses"]]
    return {"c1_x": mm(c1[0]), "c1_base": mm(c1[2]) - 29.8, "cam_z0": mm(cam[2]) - 19.0, "cam_x1": mm(cam[0]),
            "l2_eye": eye, "l2_base": add(eye, axis, -44.5), "l2_axis": axis, "l2_up": up, "tofs": tofs}


L2_HOLES = [22.5 + 90 * k for k in range(4)]     # deg from "up"; cable outlet assumed at the +/-Y side


def l2_point(p, deg, r, t):
    a, u = p["l2_axis"], p["l2_up"]
    q = add(add(p["l2_base"], u, r * math.cos(math.radians(deg))), a, t)
    return (q[0], q[1] + r * math.sin(math.radians(deg)), q[2])


# ---- printed parts -----------------------------------------------------------------------------------
C1_FEET = [(120.0, 38.0), (120.0, -38.0), (52.0, 0.0)]


def c1_stool():
    p = poses()
    x, z1, z0 = p["c1_x"], p["c1_base"], 208.0 + SHIM
    s = ext(x - 28, x + 28, -28, 28, z0, z1) - ext(x - 25, x + 25, -25, 25, z0 - 1, z1 - 4)
    s += ext(111, 129, -48, 48, z0, z0 + 8) + ext(42, x - 26, -12, 12, z0, z0 + 8)
    for y in (-12, 9):                                       # ribs beside the rear foot
        s += prism([(44, z0 + 8), (x - 26, z0 + 8), (x - 26, z0 + 30)], y, y + 3)
    for sy in (1, -1):                                       # ribs over the front feet
        s += bd.extrude(bd.Plane(origin=(111, 0, 0), x_dir=Y, z_dir=X) *
                        bd.Polygon((sy * 27, z0 + 8), (sy * 47, z0 + 8), (sy * 27, z0 + 28), align=None), 3, dir=X)
    s -= rod((x, -40, 236), Y, 80, 28)                       # side windows: light, air, cable tie
    s -= ext(111, x + 25, -25, 25, z0 - 1, z0 + 8)
    for fx, fy in C1_FEET:
        s -= rod((fx, fy, z0 - 1), Z, 10, M5_HOLE)
    for sx in (1, -1):
        for sy in (1, -1):
            s -= rod((x + sx * 21.5, sy * 21.5, z1 - 5), Z, 6, 4.7)
    return s


def camera_tee():
    p = poses()
    z = p["cam_z0"] + 28 + 4                                 # 4 above the camera's top
    s = ext(-20, -8, -15, 15, z, z + 34)
    for sy in (1, -1):
        a, b = sorted((sy * 10.5, sy * 46.5))
        s += ext(-29.5, -12, a, b, z, z + 16)
        a, b = sorted((sy * 28.5, sy * 46.5))
        s += ext(-29.5, -17.5, a, b, z - 22, z + 1)
        hz = p["cam_z0"] + 18.5
        s -= rod((-30, sy * 37.5, hz), X, 14, 6.2) + rod((-30, sy * 37.5, hz), X, 4.5, 10)
        s -= rod((-21, sy * 21, z - 1), Z, 18, 4)            # tie hole
    for dz in (9, 27):
        s -= rod((-21, 0, z + dz), X, 14, M5_HOLE)
    return s


L2_BOLTS_Z = (702.0, 732.0)


def l2_holder():
    p = poses()

    def w(s, t):
        q = add(add(p["l2_base"], p["l2_up"], s), p["l2_axis"], t)
        return (q[0], q[2])
    neck = [(-40, 746), w(-36, -5.5), w(-20, -5.5), w(15, -10), w(-30, -22), (-56, 738), (-56, 735), (-40, 735)]
    s = prism(neck, -22, 22) + ext(-56, -40, -14, 14, 690, 736)
    s += rod(add(p["l2_base"], p["l2_axis"], -11), p["l2_axis"], 8, 72)
    for deg in L2_HOLES:
        s -= rod(l2_point(p, deg, 25.5, -12), p["l2_axis"], 12, 5.2)
        s -= rod(l2_point(p, deg, 25.5, -11), neg(p["l2_axis"]), 40, 10)
    for bz in L2_BOLTS_Z:
        s -= rod((-57, 0, bz), X, 18, M5_HOLE)
    s -= rod((-52, -30, 748), Y, 60, 4)                      # tie hole
    return s


def tof_face(p, i, s, t):
    (cx, cy, cz), pitch = p["tofs"][i]
    n, u = (math.cos(pitch), 0, -math.sin(pitch)), (math.sin(pitch), 0, math.cos(pitch))
    return add(add((cx, cy, cz), n, t), u, s), n, u


def tof_block(i=0):
    p = poses()

    def f(s, t):
        q, _, _ = tof_face(p, i, s, t)
        return (q[0], q[2])
    y = p["tofs"][i][0][1]
    s = ext(104, 129, y - 26, y + 26, 208, 216)
    s += prism([(104, 215), (104, 253), f(8, -13), f(8, -2.2), f(-9, -2.2), (121, 236), (125, 229), (125, 215)], y - 11, y + 11)
    q, n, u = tof_face(p, i, -5.7, -2.2)                     # groove for the solder tails, pins on the low edge
    s -= bd.Plane(origin=q, x_dir=Y, z_dir=n).location * bd.Box(24, 3.6, 5)
    for sy in (6.35, -6.35):
        q, n, _ = tof_face(p, i, 3.3, -2.2)
        s -= rod((q[0], y + sy, q[2]), neg(n), 5.5, 3.2)     # M2 brass insert
    for sy in (17.5, -17.5):
        s -= rod((120, y + sy, 207), Z, 10, M5_HOLE)
    s -= rod((114, y - 12, 226), Y, 24, 4)                   # tie hole
    return s


# ---- everything in place -----------------------------------------------------------------------------
def build():
    p = poses()
    parts, allowed = {}, {}

    def put(name, shape, colour, into=()):
        shape.label, shape.color = name, bd.Color(colour)
        assert shape.is_valid and shape.volume > 0, name
        parts[name], allowed[name] = shape, set(into)

    # neighbours
    old = [c for c in frame.build_body().children if not c.label.startswith(PLACEHOLDERS)]
    near = [c for c in old if c.label.startswith(("lower_", "top_", "upright", "deck", "bucket", "headlight", "pi5", "battery", "bno"))]
    for c in near:
        put(c.label, c.moved(bd.Location()), style.GREY if c.label == "bucket" else style.ALU)

    # sensors
    x, cz = p["c1_x"], p["c1_base"]
    put("sensor_c1", ext(x - 27.8, x + 27.8, -27.8, 27.8, cz, cz + 23.1) + rod((x, 0, cz + 23.1), Z, 18.2, 54), style.LENS)
    put("sensor_oak", ext(p["cam_x1"] - 17.5, p["cam_x1"], -45.5, 45.5, p["cam_z0"], p["cam_z0"] + 28), style.LENS)
    put("sensor_l2", rod(p["l2_base"], p["l2_axis"], 65, 75), style.DARK)
    for i in range(2):
        q, n, _ = tof_face(p, i, -0.55, -2.2)
        board = bd.Plane(origin=add(q, n, 0.51), x_dir=Y, z_dir=n).location * bd.Box(17.8, 12.7, 1.02)
        q, n, _ = tof_face(p, i, 0, -0.6)
        put(f"sensor_tof_{i}", board + bd.Plane(origin=q, x_dir=Y, z_dir=n).location * bd.Box(4.9, 2.5, 1.2), "#1F5FA8")

    # printed
    printed = {"asa_c1_stool": c1_stool(), "asa_camera_tee": camera_tee(), "asa_l2_holder": l2_holder(),
               "asa_tof_block_0": tof_block(0), "asa_tof_block_1": tof_block(1)}
    for k, v in printed.items():
        assert len(v.solids()) == 1, (k, len(v.solids()))
        put(k, v, ASA_COL)

    # post and metal foot
    put("post", ext(-40, -20, -10, 10, 385, 760), style.ALU)
    put("foot_tube_30x30x3", ext(-20, 10, -200, 200, 355, 385) - ext(-17, 7, -201, 201, 358, 382), style.METAL)
    put("foot_angle_front", ext(-20, 10, -20, 20, 385, 389) + ext(-20, -16, -20, 20, 385, 415), style.METAL)
    tri = [(0, 0), (20, 0), (0, 20)]
    for sy, n in ((1, "l"), (-1, "r")):
        pr = bd.extrude(bd.Plane(origin=(-39, 0, 0), x_dir=Y, z_dir=X) *
                        bd.Polygon(*[(sy * (10 + a), 385 + b) for a, b in tri], align=None), 18, dir=X)
        put(f"foot_corner_{n}", pr, style.METAL)
        a, b = sorted((sy * 180, sy * 200))
        put(f"foot_end_angle_{n}", ext(-20, 10, a, b, 351, 355) + ext(-20, -16, a, b, 311, 355), style.METAL)
        for z in (320, 336):
            put(f"screw_end_{n}_{z}", screw((-16, sy * 190, z), neg(X), 5, 10, 8.5, 5), style.DARK, [f"upright_1_{'left' if sy > 0 else 'right'}", f"foot_end_angle_{n}"])
        put(f"screw_end_top_{n}", screw((10, sy * 190, 375), neg(X), 5, 42, 8.5, 5), style.DARK,
            ["foot_tube_30x30x3", f"top_rail_{'left' if sy > 0 else 'right'}"])
        put(f"screw_tube_{n}", screw((-4, sy * 12, 389), neg(Z), 5, 12, 8.5, 5), style.DARK, ["foot_angle_front", "foot_tube_30x30x3"])
    for z in (396, 408):
        put(f"screw_post_{z}", screw((-16, 0, z), neg(X), 5, 11, 8.5, 2.8), style.DARK, ["foot_angle_front", "post"])
    put("screw_post_axial", screw((-30, 0, 365), Z, 5, 35, 8.5, 5), style.DARK, ["top_cross_1", "post"])

    # C1 hardware
    for i, (fx, fy) in enumerate(C1_FEET):
        put(f"shim_c1_{i}", tube((fx, fy, 208), Z, SHIM, 10, 5.3), style.METAL)
        put(f"sleeve_c1_{i}", tube((fx, fy, 209), Z, 8, M5_SLEEVE, 5.2), style.METAL)
        put(f"washer_c1_{i}", tube((fx, fy, 217), Z, 1, 10, 5.3), style.METAL)
        put(f"screw_c1_{i}", screw((fx, fy, 218), neg(Z), 5, 20, 8.5, 5), style.DARK, ["deck_plate", "lower_cross_2"])
    n = 0
    for sx in (1, -1):
        for sy in (1, -1):
            h = (x + sx * 21.5, sy * 21.5)
            put(f"sleeve_c1top_{n}", tube((*h, cz - 4), Z, 4, 4.5, 2.7), style.METAL)
            put(f"washer_c1top_{n}", tube((*h, cz - 4.5), Z, 0.5, 6, 2.7), style.METAL)
            put(f"screw_c1top_{n}", screw((*h, cz - 4.5), Z, 2.5, 8, 4.5, 2.5), style.DARK, ["sensor_c1"])
            n += 1
    assert 8 - 4 - 0.5 <= 4 and 8 - 4 <= 4                   # R10, also with the washer forgotten

    # camera hardware
    hz = p["cam_z0"] + 18.5
    for sy in (1, -1):
        t = "l" if sy > 0 else "r"
        put(f"sleeve_cam_{t}", tube((-25.5, sy * 37.5, hz), X, 8, 6, 4.2), style.METAL)
        put(f"washer_cam_{t}", tube((-26.3, sy * 37.5, hz), X, 0.8, 9, 4.2), style.METAL)
        put(f"screw_cam_{t}", screw((-26.3, sy * 37.5, hz), X, 4, 14, 7, 4), style.DARK, ["sensor_oak"])
    assert 14 - 8 <= 6.5
    for z in (p["cam_z0"] + 41, p["cam_z0"] + 59):
        put(f"sleeve_tee_{z:.0f}", tube((-20, 0, z), X, 12, M5_SLEEVE, 5.2), style.METAL)
        put(f"washer_tee_{z:.0f}", tube((-8, 0, z), X, 1, 10, 5.3), style.METAL)
        put(f"screw_tee_{z:.0f}", screw((-7, 0, z), neg(X), 5, 20, 8.5, 5), style.DARK, ["post"])

    # L2 hardware
    a = p["l2_axis"]
    for i, deg in enumerate(L2_HOLES):
        put(f"spacer_l2_{i}", tube(l2_point(p, deg, 25.5, -3), a, 3, 9, 3.2), style.METAL)
        put(f"sleeve_l2_{i}", tube(l2_point(p, deg, 25.5, -11), a, 8, 5, 3.2), style.METAL)
        put(f"washer_l2_{i}", tube(l2_point(p, deg, 25.5, -11.5), a, 0.5, 9, 3.2), style.METAL)
        put(f"screw_l2_{i}", screw(l2_point(p, deg, 25.5, -11.5), a, 3, 16, 5.5, 3), style.DARK, ["sensor_l2"])
    assert 16 - 11 <= 6
    for z in L2_BOLTS_Z:
        put(f"sleeve_l2post_{z:.0f}", tube((-56, 0, z), X, 16, M5_SLEEVE, 5.2), style.METAL)
        put(f"washer_l2post_{z:.0f}", tube((-57, 0, z), X, 1, 10, 5.3), style.METAL)
        put(f"screw_l2post_{z:.0f}", screw((-57, 0, z), X, 5, 25, 8.5, 5), style.DARK, ["post"])

    # curb sensor hardware
    for i in range(2):
        y = p["tofs"][i][0][1]
        for sy in (17.5, -17.5):
            t = f"{i}_{'a' if sy > 0 else 'b'}"
            put(f"sleeve_tof_{t}", tube((120, y + sy, 208), Z, 8, M5_SLEEVE, 5.2), style.METAL)
            put(f"washer_tof_{t}", tube((120, y + sy, 216), Z, 1, 10, 5.3), style.METAL)
            put(f"screw_tof_{t}", screw((120, y + sy, 217), neg(Z), 5, 20, 8.5, 5), style.DARK, ["deck_plate", "lower_cross_2"])
            q, nrm, _ = tof_face(p, i, 3.3, -2.2)
            q = (q[0], y + sy * 6.35 / 17.5, q[2])
            put(f"insert_tof_{t}", tube(add(q, nrm, -4), nrm, 4, 3.2, 2.0), "#B8963E")
            put(f"screw_tofm2_{t}", screw(add(q, nrm, 1.02), neg(nrm), 2, 5, 3.8, 1.3), style.DARK, [f"sensor_tof_{i}"])
    return p, parts, allowed


def overlap(a, b):
    A, B = a.bounding_box(), b.bounding_box()
    for k in ("X", "Y", "Z"):
        if getattr(A.max, k) <= getattr(B.min, k) + 1e-6 or getattr(B.max, k) <= getattr(A.min, k) + 1e-6:
            return 0.0
    common = a.intersect(b)
    if not common:
        return 0.0
    return sum(s.volume for s in common.solids()) if hasattr(common, "solids") else sum(s.volume for s in common)


def check(p, parts, allowed):
    names = list(parts)
    ours = [n for n in names if n.startswith(("asa_", "sensor_", "post", "foot_", "shim", "sleeve", "washer", "spacer", "insert", "screw"))]
    # the check must be able to fail: the L2 holder pushed 5 mm forward has to hit something
    assert overlap(parts["asa_l2_holder"].moved(bd.Location((5, 0, 0))), parts["post"]) > 1
    bad = []
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if (a not in ours and b not in ours) or b in allowed[a] or a in allowed[b]:
                continue
            v = overlap(parts[a], parts[b])
            if v > 0.05:
                bad.append((a, b, round(v, 2)))
    assert not bad, bad
    asa = {n: s for n, s in parts.items() if n.startswith("asa_")}
    grams = {n: s.volume / 1000 * ASA_G_CM3 for n, s in asa.items()}
    assert sum(grams.values()) <= 300, grams                                           # R17
    front = max(s.bounding_box().max.X for n, s in parts.items() if n in ours)
    assert front <= 130.001, front                                                      # cart's front edge
    top = max(s.bounding_box().max.Z for n, s in parts.items() if n in ours)
    assert top <= 875                                                                    # R18
    # views (R5): nothing of ours but the C1 itself in the C1's laser plane ahead of it
    laser = ext(p["c1_x"] - 27, 400, -400, 400, p["c1_base"] + 25, p["c1_base"] + 35)
    for n in ours:
        if n != "sensor_c1":
            assert overlap(parts[n], laser) == 0, ("C1 view", n)
    for i, ((cx, cy, cz), pitch) in enumerate(p["tofs"]):                                # 27 deg cone, 300 long
        d = (math.cos(pitch), 0, -math.sin(pitch))
        cone = bd.Plane(origin=(cx, cy, cz), z_dir=d).location * bd.Cone(
            1.0, 1.0 + 300 * math.tan(math.radians(13.5)), 300, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        for n in ours:
            assert overlap(parts[n], cone) < 0.01, ("curb view", n)
    # camera: from its whole front face, 45 deg to each side and 35 deg up and down (wider than params' 69 deg)
    lens_z = p["cam_z0"] + 19
    near, far = (bd.Plane(origin=(cx, 0, lens_z), x_dir=Y, z_dir=X) * bd.Rectangle(w, h)
                 for cx, w, h in ((0.01, 91, 10), (300.01, 91 + 600, 10 + 600 * math.tan(math.radians(35)))))
    seen = bd.loft([near, far])
    for n in ours:
        assert overlap(parts[n], seen) < 0.01, ("camera view", n)
    # L2: corners of the ASA inside its 96 deg half-angle, and how far past the cart's edge, at deck height,
    # those rays would pass without them (negative: they would hit the cart anyway)
    inside = {}
    for n, s in asa.items():
        worst, past = 180.0, -999.0
        for v in s.vertices():
            d = tuple(a - b for a, b in zip((v.X, v.Y, v.Z), p["l2_eye"]))
            r = math.sqrt(sum(c * c for c in d))
            ang = math.degrees(math.acos(sum(a * b for a, b in zip(d, p["l2_axis"])) / r))
            if ang < 96:
                worst = min(worst, ang)
                k = (208 - p["l2_eye"][2]) / d[2]
                gx, gy = p["l2_eye"][0] + k * d[0], k * d[1]
                past = max(past, gx - 130, abs(gy) - 200, -470 - gx)
        inside[n] = (round(worst, 1), round(past, 1))
    gap = {"L2 holder to L2": parts["asa_l2_holder"].distance_to(parts["sensor_l2"]),
           "tee to camera": parts["asa_camera_tee"].distance_to(parts["sensor_oak"]),
           "curb block to Pi": parts["asa_tof_block_0"].distance_to(parts["pi5"]),
           "stool to Pi": parts["asa_c1_stool"].distance_to(parts["pi5"]),
           "L2 holder to bucket": parts["asa_l2_holder"].distance_to(parts["bucket"]),
           "post end to L2": parts["post"].distance_to(parts["sensor_l2"])}
    print("grams", {k: round(v, 1) for k, v in grams.items()}, "sum", round(sum(grams.values()), 1))
    print("tube g", round(parts["foot_tube_30x30x3"].volume * 2.7e-3), "front", round(front, 2), "top", round(top, 1))
    print("inside L2 view (smallest angle, mm past the cart's edge)", inside)
    print("gaps", {k: round(v, 2) for k, v in gap.items()})
    c = asa["asa_l2_holder"].center()
    print("L2 holder centre", round(c.X, 1), round(c.Z, 1))


@model
def printed_mounts():
    p, parts, allowed = build()
    check(p, parts, allowed)
    keep = [s for n, s in parts.items()]
    return bd.Compound(children=keep, label="printed_mounts")


# ---- each printed part as it stands on the printer ----------------------------------------------------
def plate(shape, rot, label):
    s = bd.Rot(*rot) * shape
    b = s.bounding_box()
    s = bd.Pos(-b.center().X, -b.center().Y, -b.min.Z) * s
    s.label, s.color = label, bd.Color(ASA_COL)
    return s


@model
def print_c1_stool():
    return plate(c1_stool(), (180, 0, 0), "c1_stool")        # C1 face down


@model
def print_camera_tee():
    return plate(camera_tee(), (0, 90, 0), "camera_tee")     # front face down: layers lie in the YZ plane


@model
def print_l2_holder():
    return plate(l2_holder(), (90, 0, 0), "l2_holder")       # on its side: layers lie in the XZ plane


@model
def print_tof_block():
    return plate(tof_block(0), (0, 0, 0), "tof_block")       # as it stands


if __name__ == "__main__":
    printed_mounts()
    print_c1_stool()
    print_camera_tee()
    print_l2_holder()
    print_tof_block()
