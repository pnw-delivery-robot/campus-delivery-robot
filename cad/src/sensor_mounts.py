# /// script
# dependencies = ["pyyaml"]
# ///
"""The sensor mounts: flat water-jet plates for the two tall sensors, printed ASA for the low ones.

Provisional (D-031), part of cart.py through frame.build_parts(). All the
flat plates come from one 1/8 in sheet. Threads are plain cylinders. Millimetres, base_link (X forward, Y left, Z up,
origin on the ground under the drive axle). The frame around them is hybrid_frame.py. Reasons, sums, parts to buy and
real-life tests: docs/reports/2026-12-24-cad-sensor-mounts/. Running this checks fit, screw depths, views and mass.
Check a printed part's walls: cad model dfm "$ID" --process printing --material abs --build-volume 250x250x250
"""
import math

import build123d as bd
from cad import model  # pyright: ignore[reportAttributeAccessIssue] - this is the installed cad tool; pyright takes it for this repo's cad/ folder

import anti_tip
import frame
import hybrid_frame as hf
from hybrid_frame import rod, tube
from lib import params, style

T = 3.175              # 1/8 in 6061 sheet, every flat plate
FRONT = params.mm(params.load()["body"]["frame"]["x_max"])      # the frame's front face: everything on the nose is placed from it
RAIL_TOP = 205.0       # top of the front rail: C1 and curb feet stand on metal, not on the floor
FOOT = 12.0            # thickness of the printed feet
FOOT_SCREW = 20.0      # M5 x 20 through foot, sleeve and 3 mm of washers and shim: 5 mm into the rail
PLATE_COL = "#6FA8DC"
ASA_G_CM3 = 1.07       # typical ASA datasheet value, 100 % solid
SHIM = 1.0             # nominal metal shim pack under each C1 foot (levelling)
M5_HOLE, M5_SLEEVE = 7.2, 7.0       # hole in the plastic / outside of the metal sleeve
TUBE, WALL = 31.75, 3.175            # 1-1/4 in square, 1/8 in wall aluminium tube
ROUND = 2.0            # outside edges a hand can touch (R19)
ASA_COL = "#D9772B"
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
POST_X = hf.numbers()["ux"][1]   # the front post stands on the front uprights' line (params body.uprights_x); its rear and front face:
PA, PB = POST_X - 10.0, POST_X + 10.0


def ext(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def rext(x0, x1, y0, y1, z0, z1, axis=bd.Axis.Z):
    """A box whose four edges along `axis` are rounded."""
    b = ext(x0, x1, y0, y1, z0, z1)
    e = b.edges().filter_by(axis)
    assert len(e) == 4, len(e)
    return bd.fillet(e, ROUND)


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


L2_HOLES = [45 + 90 * k for k in range(4)]     # deg from "up": the unit is turned so the screws clear the rail behind


def l2_point(p, deg, r, t):
    a, u = p["l2_axis"], p["l2_up"]
    q = add(add(p["l2_base"], u, r * math.cos(math.radians(deg))), a, t)
    return (q[0], q[1] + r * math.sin(math.radians(deg)), q[2])


# ---- printed parts -----------------------------------------------------------------------------------
C1_FEET = [(FRONT - 10, 38.0), (FRONT - 10, -38.0), (FRONT - 78, 0.0)]


def c1_stool():
    p = poses()
    x, z1, z0 = p["c1_x"], p["c1_base"], RAIL_TOP + SHIM
    s = rext(x - 28, x + 28, -28, 28, z0, z1) - ext(x - 25, x + 25, -25, 25, z0 - 1, z1 - 4)
    s += rext(FRONT - 19, FRONT - 1, -48, 48, z0, z0 + FOOT) + rext(FRONT - 88, x - 24, -12, 12, z0, z0 + FOOT) - ext(x - 25, x + 25, -25, 25, z0 - 1, z1 - 4)
    for y in (-12, 9):                                       # ribs beside the rear foot
        s += prism([(FRONT - 86, z0 + FOOT), (x - 26, z0 + FOOT), (x - 26, z0 + 30)], y, y + 3)
    for sy in (1, -1):                                       # ribs over the front feet
        s += bd.extrude(bd.Plane(origin=(FRONT - 19, 0, 0), x_dir=Y, z_dir=X) *
                        bd.Polygon((sy * 27, z0 + FOOT), (sy * 46, z0 + FOOT), (sy * 27, z0 + FOOT + 18), align=None), 3, dir=X)
    s -= rod((x, -40, 236), Y, 80, 28)                       # side windows: light, air, cable tie
    s -= ext(FRONT - 19, x + 25, -25, 25, z0 - 1, z0 + 8)
    for fx, fy in C1_FEET:
        s -= rod((fx, fy, z0 - 1), Z, FOOT + 2, M5_HOLE)
    for sx in (1, -1):
        for sy in (1, -1):
            s -= rod((x + sx * 21.5, sy * 21.5, z1 - 5), Z, 6, 4.7)
    return s


def flat(points_xz, y0, name):
    """A plate cut from sheet, standing in the XZ plane from y0 to y0 + T."""
    s = prism(points_xz, y0, y0 + T)
    e = s.edges().filter_by(bd.Axis.Y)
    return hf.named(bd.fillet(e, 3), name, PLATE_COL)


def l2_at(a, t):
    """x, z of a point a along the unit's axis from its base and t up along the base."""
    p = poses()
    q = add(add(p["l2_base"], p["l2_axis"], a), p["l2_up"], t)
    return (q[0], q[2])


POST_TOP = 753.0
POST_Y = 20.0          # half width: the post and the piece behind the L2 are 20 x 40 rail (HFS5-2040), 40 across the cart
ROWS = (-10.0, 10.0)   # its two slots
BR_T = 4.5             # a corner bracket's wall, on the maker's drawing
CHEEK_POST_Z, CHEEK_HEAD_T = (655.0, 695.0, 735.0), (-78.0, -43.0)


def l2_cheek(sy=1):
    pts = [(PB, 643), (PB, POST_TOP), (l2_at(-T - 1, 0)[0] - 17.5, POST_TOP), l2_at(-T - 1, -34), l2_at(-T - 20, -34),
           l2_at(-T - 20, -88), (PA, 688), (PA, 643)]
    y0 = POST_Y if sy > 0 else -POST_Y - T
    s = flat(pts, y0, f"plate_l2_cheek_{'l' if sy > 0 else 'r'}")
    for z in CHEEK_POST_Z:
        s -= rod((POST_X, y0 - 1, z), Y, T + 2, 5.3)
    for t in CHEEK_HEAD_T:
        x, z = l2_at(-T - 10, t)
        s -= rod((x, y0 - 1, z), Y, T + 2, 5.3)
    return s


def l2_head_rail():
    return prism([l2_at(-T - 20, -88), l2_at(-T, -88), l2_at(-T, 52), l2_at(-T - 20, 52)], -POST_Y, POST_Y)


def l2_plate():
    p = poses()
    s = prism([l2_at(-T, -55), l2_at(0, -55), l2_at(0, 55), l2_at(-T, 55)], -31, 31)
    s = bd.fillet([e for e in s.edges() if abs(e.length - T) < 1e-6], 6)
    for deg in L2_HOLES:                                     # M3 flat heads from behind, flush
        s -= rod(l2_point(p, deg, 25.5, -T - 1), p["l2_axis"], T + 2, 3.4)
        s -= bd.Plane(origin=l2_point(p, deg, 25.5, -T), z_dir=p["l2_axis"]).location * bd.Cone(
            3.3, 1.7, 1.6, align=hf.ALIGN_MIN)
    for t in (-46, 46):
        x, z = l2_at(-T - 1, t)
        for y in ROWS:
            s -= rod((x, y, z), p["l2_axis"], T + 2, 5.3)
    return s


CAM_X = PB + T                                             # the camera's back: 0.7 mm ahead of the params, R1 allows 2


def camera_plate():
    c = poses()["cam_z0"]
    s = ext(PB, CAM_X, -46, 46, c + 30, c + 50) + ext(PB, CAM_X, -19, 19, c + 30, c + 76)
    for sy in (1, -1):
        y0, y1 = sorted((sy * 29, sy * 46))
        s += ext(PB, CAM_X, y0, y1, c + 12, c + 31)
    s = bd.fillet([e for e in s.edges().filter_by(bd.Axis.X) if e.length > T - 1e-6], 3)
    for sy in (1, -1):
        s -= rod((PB - 1, sy * 37.5, c + 18.5), X, T + 2, 4.5)
        s -= rod((PB - 1, sy * 28, c + 40), X, T + 2, 5)        # cable tie
    for z in (c + 40, c + 66):
        for y in ROWS:
            s -= rod((PB - 1, y, z), X, T + 2, 5.3)
    return s


TEE_Y, TEE_Z = (-48.0, -26.0, 26.0, 48.0), (402.0, 428.0, 454.0)
TEE_MID_Z = (393.0, 415.0, 441.0)      # a third row of holes on the middle line, between the others: the rear mast is 20 x 20 rail with one slot (ninth round)


def foot_tee():
    s = ext(PA - T, PA, -58, 58, 366, 384) + ext(PA - T, PA, -20, 20, 366, 466)
    s = bd.fillet([e for e in s.edges().filter_by(bd.Axis.X) if e.length > T - 1e-6], 5)
    for y in TEE_Y:
        s -= rod((PA - 5, y, 375), X, 8, 5.3)
    for z in TEE_Z:
        for y in ROWS:
            s -= rod((PA - 5, y, z), X, 8, 5.3)
    for z in TEE_MID_Z:
        s -= rod((PA - 5, 0, z), X, 8, 5.3)
    return s


def tof_face(p, i, s, t):
    (cx, cy, cz), pitch = p["tofs"][i]
    n, u = (math.cos(pitch), 0, -math.sin(pitch)), (math.sin(pitch), 0, math.cos(pitch))
    return add(add((cx, cy, cz), n, t), u, s), n, u


TOF_BOLT = 22.0


def tof_block(i=0):
    p = poses()

    def f(s, t):
        q, _, _ = tof_face(p, i, s, t)
        return (q[0], q[2])
    y = p["tofs"][i][0][1]
    s = rext(FRONT - 26, FRONT - 1, y - 31, y + 31, RAIL_TOP, RAIL_TOP + FOOT)
    s += prism([(FRONT - 26, 214), (FRONT - 26, 253), f(8, -13), f(8, -2.2), f(-9, -2.2), (FRONT - 8, 236), (FRONT - 1, 226), (FRONT - 1, 214)], y - 13, y + 13)
    for sy in (1, -1):                                       # gussets from the neck to the bolts
        s += bd.extrude(bd.Plane(origin=(FRONT - 26, 0, 0), x_dir=Y, z_dir=X) * bd.Polygon(
            (y + sy * 12, 216), (y + sy * 30, 216), (y + sy * 12, 242), align=None), 5, dir=X)
    q, n, _ = tof_face(p, i, -5.7, -2.2)                     # groove for the solder tails, pins on the low edge
    s -= bd.Plane(origin=q, x_dir=Y, z_dir=n).location * bd.Box(30, 3.6, 5)
    for sy in (6.35, -6.35):
        q, n, _ = tof_face(p, i, 3.3, -2.2)
        s -= rod((q[0], y + sy, q[2]), neg(n), 5.5, 3.2)     # M2 brass insert
    for sy in (TOF_BOLT, -TOF_BOLT):
        s -= rod((FRONT - 10, y + sy, RAIL_TOP - 1), Z, FOOT + 2, M5_HOLE)
    s -= rod((FRONT - 18, y - 14, 226), Y, 28, 4)                   # tie hole
    return s


# ---- everything in place -----------------------------------------------------------------------------
class Assembly:
    """The parts by name, and for every screw the parts it may enter."""

    def __init__(self):
        self.parts, self.allowed = {}, {}

    def put(self, name, shape, colour, into=()):
        self.parts[name], self.allowed[name] = hf.named(shape, name, colour), set(into)

    def wedged(self, name, seat, into, target, length=10, d_head=9.5, h_head=2.75):
        """An M5 screw on a wedge-lock washer: seat is the plate's face."""
        self.put(f"washer_{name}", tube(seat, neg(into), hf.WEDGE_T, 9, 5.4), style.METAL)
        self.put(f"screw_{name}", screw(add(seat, neg(into), hf.WEDGE_T), into, 5, length, d_head, h_head), style.DARK, [target] if isinstance(target, str) else target)


def put_neighbours(a):
    for n, (s, _) in hf.rails().items():
        a.put(n, s, style.ALU)
    for n, s in hf.brackets().items():
        a.put(n, s, style.METAL)
    a.put("floor_hdpe", hf.floor(), "#F4F1E6")
    a.put("tray_hdpe", hf.tray(), "#FFFDF2")
    for c in frame.base_parts():
        if c.label.startswith(("bucket", "headlight", "pi5", "battery", "bno")):
            a.put(c.label, c, style.GREY)
    front, into = anti_tip.build()                           # the anti-tip arms, wheels and bumper: they must stay out of every view below
    for n, s in front.items():
        a.put(n, s, s.color, into[n])


def put_sensors(a, p):
    x, cz = p["c1_x"], p["c1_base"]
    a.put("sensor_c1", ext(x - 27.8, x + 27.8, -27.8, 27.8, cz, cz + 23.1) + rod((x, 0, cz + 23.1), Z, 18.2, 54), style.LENS)
    a.put("sensor_oak", ext(CAM_X, CAM_X + 17.5, -45.5, 45.5, p["cam_z0"], p["cam_z0"] + 28), style.LENS)
    a.put("sensor_l2", rod(p["l2_base"], p["l2_axis"], 65, 75), style.DARK)
    for i in range(2):
        q, n, _ = tof_face(p, i, -0.55, -2.2)
        board = bd.Plane(origin=add(q, n, 0.51), x_dir=Y, z_dir=n).location * bd.Box(17.8, 12.7, 1.02)
        q, n, _ = tof_face(p, i, 0, -0.6)
        a.put(f"sensor_tof_{i}", board + bd.Plane(origin=q, x_dir=Y, z_dir=n).location * bd.Box(4.9, 2.5, 1.2), "#1F5FA8")


def put_printed(a):
    printed = {"asa_c1_stool": c1_stool(), "asa_tof_block_0": tof_block(0), "asa_tof_block_1": tof_block(1)}
    for k, v in printed.items():
        assert len(v.solids()) == 1, (k, len(v.solids()))
        a.put(k, v, ASA_COL)


def put_post_and_foot(a):
    """The post, the metal foot under it, the plates and the L2's rail piece."""
    a.put("post", ext(PA, PB, -POST_Y, POST_Y, 385, POST_TOP), style.ALU)
    a.put("l2_head_rail", l2_head_rail(), style.ALU)
    plates = {"plate_l2_cheek_l": l2_cheek(1), "plate_l2_cheek_r": l2_cheek(-1), "plate_l2": l2_plate(),
              "plate_camera": camera_plate(), "plate_foot_tee": foot_tee()}
    for k, v in plates.items():
        assert len(v.solids()) == 1, k
        a.put(k, v, PLATE_COL)
    tx, tz = PB + TUBE, 385 - TUBE
    a.put("foot_tube", ext(PB, tx, -200, 200, tz, 385) - ext(PB + WALL, tx - WALL, -201, 201, tz + WALL, 385 - WALL), style.METAL)
    for y in ROWS:                                           # ribbed corner brackets, tab on the post's side only
        a.put(f"br_post_front_{y:.0f}", hf.wedge((PB, y, 385), X, Z, Y), style.METAL)
    tri = [(0, 0), (hf.BRACKET_LEG, 0), (0, hf.BRACKET_LEG)]
    for sy, n in ((1, "l"), (-1, "r")):
        pr = bd.extrude(bd.Plane(origin=(PA + 1, 0, 0), x_dir=Y, z_dir=X) *
                        bd.Polygon(*[(sy * (POST_Y + v), 385 + w) for v, w in tri], align=None), 18, dir=X)
        a.put(f"foot_corner_{n}", pr, style.METAL)
        y0, y1 = sorted((sy * 180, sy * 200))
        a.put(f"angle_end_{n}", ext(PB, tx, y0, y1, tz - T, tz) + ext(PB, PB + T, y0, y1, tz - TUBE, tz), style.METAL)
        for z in (329, 343):
            a.put(f"screw_end_{n}_{z}", screw((PB + T, sy * 190, z), neg(X), 5, 8, 9.5, 2.75), style.DARK, [f"upright_1_{'left' if sy > 0 else 'right'}", f"angle_end_{n}"])
        a.put(f"screw_end_top_{n}", screw((tx, sy * 190, 375), neg(X), 5, 45, 8.5, 5), style.DARK,
            ["foot_tube", f"top_rail_{'left' if sy > 0 else 'right'}"])
    for y in ROWS:
        a.put(f"screw_brfront_tube_{y:.0f}", screw((PB + 14, y, 385 + BR_T), neg(Z), 5, 10, 9.5, 2.75), style.DARK, [f"br_post_front_{y:.0f}", "foot_tube"])
        a.put(f"screw_brfront_post_{y:.0f}", screw((PB + BR_T, y, 399), neg(X), 5, 10, 9.5, 2.75), style.DARK, [f"br_post_front_{y:.0f}", "post"])
        a.wedged(f"post_axial_{y:.0f}", (POST_X, y, 365), Z, ["top_cross_1", "post"], 35, 8.5, 5)


def put_c1_hardware(a, p):
    for i, (fx, fy) in enumerate(C1_FEET):
        a.put(f"shim_c1_{i}", tube((fx, fy, RAIL_TOP), Z, SHIM, 10, 5.3), style.METAL)
        a.put(f"sleeve_c1_{i}", tube((fx, fy, RAIL_TOP + SHIM), Z, FOOT, M5_SLEEVE, 5.2), style.METAL)
        a.put(f"washer_c1_{i}", tube((fx, fy, RAIL_TOP + SHIM + FOOT), Z, 2, 10, 5.3), style.METAL)
        a.put(f"screw_c1_{i}", screw((fx, fy, RAIL_TOP + FOOT + 3), neg(Z), 5, FOOT_SCREW, 8.5, 5), style.DARK, ["lidar_rail", "lower_cross_2"])
    n, x, cz = 0, p["c1_x"], p["c1_base"]
    for sx in (1, -1):
        for sy in (1, -1):
            h = (x + sx * 21.5, sy * 21.5)
            a.put(f"sleeve_c1top_{n}", tube((*h, cz - 4), Z, 4, 4.5, 2.7), style.METAL)
            a.put(f"washer_c1top_{n}", tube((*h, cz - 4.5), Z, 0.5, 6, 2.7), style.METAL)
            a.put(f"screw_c1top_{n}", screw((*h, cz - 4.5), Z, 2.5, 8, 4.5, 2.5), style.DARK, ["sensor_c1"])
            n += 1
    assert 8 - 4 - 0.5 <= 4 and 8 - 4 <= 4                   # R10, also with the washer forgotten


def put_camera_hardware(a, p):
    hz = p["cam_z0"] + 18.5
    for sy in (1, -1):
        t = "l" if sy > 0 else "r"
        a.put(f"washer_cam_{t}", tube((PB - 0.8, sy * 37.5, hz), X, 0.8, 9, 4.3), style.METAL)
        a.put(f"screw_cam_{t}", screw((PB - 0.8, sy * 37.5, hz), X, 4, 8, 7, 4), style.DARK, ["sensor_oak"])
    assert 3 <= 8 - T - 0.8 <= 6.5 and 8 - T <= 6.5            # R10, also with the washer forgotten
    for z in (p["cam_z0"] + 40, p["cam_z0"] + 66):
        for y in ROWS:
            a.put(f"screw_camplate_{z:.0f}_{y:.0f}", screw((CAM_X, y, z), neg(X), 5, 8, 9.5, 2.75), style.DARK, ["post"])


def put_l2_hardware(a, p):
    axis = p["l2_axis"]
    for i, deg in enumerate(L2_HOLES):
        a.put(f"screw_l2_{i}", rod(l2_point(p, deg, 25.5, -T), axis, 8, 3), style.DARK, ["sensor_l2"])
    assert 4 <= 8 - T <= 6                                     # M3x8 flat head, length counted over the head
    for i, t in enumerate((-46, 46)):
        x3, z3 = l2_at(0, t)
        for y in ROWS:
            a.put(f"screw_l2plate_{i}_{y:.0f}", screw((x3, y, z3), neg(axis), 5, 8, 9.5, 2.75), style.DARK, ["l2_head_rail"])
    for sy, t in ((1, "l"), (-1, "r")):
        out = (0, -sy, 0)
        for k, (x3, z3, into) in enumerate([(POST_X, z, "post") for z in CHEEK_POST_Z] + [(*l2_at(-T - 10, v), "l2_head_rail") for v in CHEEK_HEAD_T]):
            a.wedged(f"cheek_{t}_{k}", (x3, sy * (POST_Y + T), z3), out, into)


def put_foot_plates(a):
    """The foot plate three times: behind the front post, and twice between the rear mast and its two cross rails. A corner bracket
    cannot hold the mast: it passes behind the rails, so no bracket has a slot under both legs. Wedge washers under every head."""
    nf = hf.numbers()
    back = nf["x0"] - PA                                      # from behind the post to behind the rear cross rails
    for key, dx, dz, bar, post in (("", 0, 0, "top_cross_1", "post"), ("mt", back, 0, "top_cross_0", "mast"),
                                   ("ml", back, nf["z0"] - nf["z1"] + hf.RAIL, "lower_cross_0", "mast")):
        if key:
            a.put(f"plate_mast_tee_{'top' if key == 'mt' else 'low'}", foot_tee().moved(bd.Location((dx, 0, dz))), PLATE_COL)
        for y in TEE_Y:
            a.wedged(f"tee_{key}{y:.0f}", (dx + PA - T, y, 375 + dz), X, bar)
        for z, y in [(z, y) for z in (TEE_MID_Z if key else TEE_Z) for y in ((0.0,) if key else ROWS)]:      # the mast stands behind its plates, so there the screws go in from the front
            a.wedged(f"teepost_{key}{z:.0f}_{y:.0f}", (dx + PA - (0 if key else T), y, z + dz), neg(X) if key else X, post)


def put_curb_hardware(a, p):
    for i in range(2):
        y = p["tofs"][i][0][1]
        for sy in (TOF_BOLT, -TOF_BOLT):
            t = f"{i}_{'a' if sy > 0 else 'b'}"
            a.put(f"sleeve_tof_{t}", tube((FRONT - 10, y + sy, RAIL_TOP), Z, FOOT, M5_SLEEVE, 5.2), style.METAL)
            a.put(f"washer_tof_{t}", tube((FRONT - 10, y + sy, RAIL_TOP + FOOT), Z, 3, 10, 5.3), style.METAL)
            a.put(f"screw_tof_{t}", screw((FRONT - 10, y + sy, RAIL_TOP + FOOT + 3), neg(Z), 5, FOOT_SCREW, 8.5, 5), style.DARK, ["lower_cross_2"])
            q, nrm, _ = tof_face(p, i, 3.3, -2.2)
            q = (q[0], y + sy * 6.35 / TOF_BOLT, q[2])
            a.put(f"insert_tof_{t}", tube(add(q, nrm, -4), nrm, 4, 3.2, 2.0), "#B8963E")
            a.put(f"screw_tofm2_{t}", screw(add(q, nrm, 1.02), neg(nrm), 2, 5, 3.8, 1.3), style.DARK, [f"sensor_tof_{i}"])


def build():
    a, p = Assembly(), poses()
    put_neighbours(a)
    put_sensors(a, p)
    put_printed(a)
    put_post_and_foot(a)
    put_c1_hardware(a, p)
    put_camera_hardware(a, p)
    put_l2_hardware(a, p)
    put_foot_plates(a)
    put_curb_hardware(a, p)
    return p, a.parts, a.allowed


def overlap(a, b):
    A, B = a.bounding_box(), b.bounding_box()
    for k in ("X", "Y", "Z"):
        if getattr(A.max, k) <= getattr(B.min, k) + 1e-6 or getattr(B.max, k) <= getattr(A.min, k) + 1e-6:
            return 0.0
    common = a.intersect(b)
    if not common:
        return 0.0
    return sum(s.volume for s in common.solids()) if hasattr(common, "solids") else sum(s.volume for s in common)


def assert_fit(parts, allowed, ours):
    # the check must be able to fail: the foot plate pushed 5 mm forward has to hit something
    assert overlap(parts["plate_foot_tee"].moved(bd.Location((5, 0, 0))), parts["post"]) > 1
    bad, names = [], list(parts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if (a not in ours and b not in ours) or b in allowed[a] or a in allowed[b]:
                continue
            v = overlap(parts[a], parts[b])
            if v > 0.05:
                bad.append((a, b, round(v, 2)))
    assert not bad, bad


def assert_views(p, parts, ours):
    """No part of ours in a sensor's view."""
    # views (R5): nothing of ours but the C1 itself in the C1's laser plane ahead of it
    laser = ext(p["c1_x"] - 27, 400, -400, 400, p["c1_base"] + 25, p["c1_base"] + 35)
    for n in ours:
        if n != "sensor_c1":
            assert overlap(parts[n], laser) == 0, ("C1 view", n)
    for (cx, cy, cz), pitch in p["tofs"]:                                # 27 deg cone, 300 long
        d = (math.cos(pitch), 0, -math.sin(pitch))
        cone = bd.Plane(origin=(cx, cy, cz), z_dir=d).location * bd.Cone(
            1.0, 1.0 + 300 * math.tan(math.radians(13.5)), 300, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        for n in ours:
            assert overlap(parts[n], cone) < 0.01, ("curb view", n)
    # camera: from its whole front face, 45 deg to each side and 35 deg up and down (wider than params' 69 deg)
    lens_z = p["cam_z0"] + 19
    near, far = (bd.Plane(origin=(cx, 0, lens_z), x_dir=Y, z_dir=X) * bd.Rectangle(w, h)
                 for cx, w, h in ((CAM_X + 17.51, 91, 10), (CAM_X + 317.51, 91 + 600, 10 + 600 * math.tan(math.radians(35)))))
    seen = bd.loft([near, far])
    for n in ours:
        assert overlap(parts[n], seen) < 0.01, ("camera view", n)


def inside_l2_view(p, shapes, f):
    """Corners of the shapes inside the L2's 96 deg half-angle, and how far past the cart's edge, at deck height,
    those rays would pass without them (negative: they would hit the cart anyway)."""
    inside = {}
    for n, s in shapes.items():
        worst, past = 180.0, -999.0
        for v in s.vertices():
            d = tuple(a - b for a, b in zip((v.X, v.Y, v.Z), p["l2_eye"]))
            r = math.sqrt(sum(c * c for c in d))
            ang = math.degrees(math.acos(sum(a * b for a, b in zip(d, p["l2_axis"])) / r))
            if ang < 96:
                worst = min(worst, ang)
                k = (208 - p["l2_eye"][2]) / d[2]
                gx, gy = p["l2_eye"][0] + k * d[0], k * d[1]
                past = max(past, gx - f["x_max"], abs(gy) - f["y"] / 2, f["x_min"] - gx)
        inside[n] = (round(worst, 1), round(past, 1))
    return inside


def check(p, parts, allowed):
    ours = [n for n in parts if n.startswith(("asa_", "antitip_", "nut_antitip", "nut_at", "bumper", "plate_", "l2_head", "angle_", "floor", "br_", "sensor_", "post", "foot_", "shim", "sleeve", "washer", "spacer", "insert", "screw"))]
    assert_fit(parts, allowed, ours)
    asa = {n: s for n, s in parts.items() if n.startswith("asa_")}
    grams = {n: s.volume / 1000 * ASA_G_CM3 for n, s in asa.items()}
    assert sum(grams.values()) <= 300, grams                                           # R17
    front = max(s.bounding_box().max.X for n, s in parts.items() if n in ours)
    f = {k: params.mm(v) for k, v in params.load()["body"]["frame"].items()}
    assert front <= params.mm(params.load()["footprint"]["x_max"]) + 0.001, front                                                      # cart's front edge
    top = max(s.bounding_box().max.Z for n, s in parts.items() if n in ours)
    assert top <= 875                                                                    # R18
    assert_views(p, parts, ours)
    inside = inside_l2_view(p, {**asa, **{k: v for k, v in parts.items() if k.startswith("plate_")}}, f)
    gap = {"L2 plate to L2": parts["plate_l2"].distance_to(parts["sensor_l2"]),
           "camera to post": parts["sensor_oak"].distance_to(parts["post"]),
           "curb block to Pi": parts["asa_tof_block_0"].distance_to(parts["pi5"]),
           "stool to Pi": parts["asa_c1_stool"].distance_to(parts["pi5"]),
           "foot screws to bucket": parts["screw_teepost_402_10"].distance_to(parts["bucket"]),
           "post end to L2": parts["post"].distance_to(parts["sensor_l2"])}
    kg = {n: s.volume * hf.RHO["6061"] for n, s in parts.items() if n.startswith(("plate_", "angle_", "foot_tube"))}
    kg["post and head rail"] = (parts["post"].bounding_box().size.Z + 140) / 1000 * hf.RAIL_2040_KG_M
    print("metal kg", {k: round(v, 3) for k, v in kg.items()}, "sum", round(sum(kg.values()), 2))
    print("frame", hf.weigh())
    print("grams", {k: round(v, 1) for k, v in grams.items()}, "sum", round(sum(grams.values()), 1))
    print("front", round(front, 2), "top", round(top, 1))
    print("inside L2 view (smallest angle, mm past the cart's edge)", inside)
    print("gaps", {k: round(v, 2) for k, v in gap.items()})


@model
def hybrid_draft():
    p, parts, allowed = build()
    check(p, parts, allowed)
    keep = [s for n, s in parts.items()]
    return bd.Compound(children=keep, label="hybrid_draft")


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
def print_tof_block():
    return plate(tof_block(0), (0, 0, 0), "tof_block")       # as it stands


if __name__ == "__main__":
    hybrid_draft()
    print_c1_stool()
    print_tof_block()
