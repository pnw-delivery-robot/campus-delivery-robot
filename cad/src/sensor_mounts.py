# /// script
# dependencies = ["pyyaml"]
# ///
"""The sensor mounts: three flat plates for the 3D LiDAR on its post, printed ASA for the two low sensors.

Provisional (D-031), part of cart.py through frame.build_parts(). Since 29 Dec 2026 (3,500 USD in all): the front post is two 20 x 20 rails side
by side that run down in front of both middle cross rails, one screw straight through each rail into each cross rail. The square tube, the foot
plates, their brackets and the camera plate are gone. The rear mast is held the same way against the rear cross rails. The plates are straight cuts
and round holes, for a saw and a drill. Threads are plain cylinders. Millimetres, base_link (X forward, Y left, Z up,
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
from components import load as load_components
from hybrid_frame import rod, tube
from lib import params, style

T = 3.175              # 1/8 in 6061 sheet, every flat plate
FRONT = params.mm(params.load()["body"]["frame"]["x_max"])      # the frame's front face: everything on the nose is placed from it
RAIL_TOP = 205.0       # top of the front rail: C1 and curb feet stand on metal, not on the floor
FOOT = 10.0            # thickness of the 2D LiDAR stool's printed foot, on its 1.6 mm strip
TOF_FOOT = 11.0        # the same of a curb sensor's block, which stands on the rail itself
FOOT_SCREW = 16.0      # M5 x 16, the head straight on the sleeve: 4.4 and 5 mm into the rail. M5 x 20 on two and three thin washers until 31 Dec 2026
UNDER_SLEEVE = 1.0     # a thin M5 washer, 10 mm across, under a sleeve that would stand on a rail: the sleeve is 8 mm across, the slot below it 6 mm wide
PLATE_COL = "#6FA8DC"
ASA_G_CM3 = 1.07       # typical ASA datasheet value, 100 % solid
SHIM = 1.6             # one flat strip under the C1 stool's whole foot, from the spare piece of the box's 1/16 in angle: the foot stands on its full depth, not on two washers
SHORT = 0.2            # the C1 sleeves are filed this much shorter than the print, so the screws clamp the print too and the stool cannot rock
M5_SLEEVE, M5_BORE = hf.SLEEVE_M5
M5_HOLE = M5_SLEEVE + 0.2           # in the print
ROUND = 2.0            # outside edges a hand can touch (R19)
ASA_COL = "#D9772B"
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
POST_X = hf.numbers()["ux"][1] + hf.RAIL   # the front post stands against the front of the cross rails on the front uprights' line (params body.uprights_x); its rear and front face:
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
    tofs = [((mm(p[0]), mm(p[1]), mm(p[2])), p[4], p[5]) for p in (*s["tof"]["poses"], s["tof"]["middle"])]      # left, right, middle
    return {"c1_x": mm(c1[0]), "c1_base": mm(c1[2]) - 29.8, "cam_z0": mm(cam[2]) - 19.0, "cam_x1": mm(cam[0]),
            "l2_eye": eye, "l2_base": add(eye, axis, -44.5), "l2_axis": axis, "l2_up": up, "tofs": tofs}


L2_HOLES = [22.5 + 90 * k for k in range(4)]   # deg from "up", towards the left: the holes that put the cable outlet straight up, as our programs assume. The maker's drawing of the bottom (manual v1.1, page 8) has the outlet at 6 o'clock and the nearest hole 22.5 deg counterclockwise of it. Until 31 Dec 2026 they stood at 45: the whole picture would have been turned by 22.5 deg


def l2_point(p, deg, r, t):
    a, u = p["l2_axis"], p["l2_up"]
    q = add(add(p["l2_base"], u, r * math.cos(math.radians(deg))), a, t)
    return (q[0], q[1] + r * math.sin(math.radians(deg)), q[2])


# ---- printed parts -----------------------------------------------------------------------------------
C1_FEET = [(FRONT - 10, 38.0), (FRONT - 10, -38.0)]     # both on the front cross rail; a third foot behind, on a rail of its own with two brackets, went on 30 Dec 2026: 0.10 kg for a sensor of 0.11


def c1_stool():
    p = poses()
    x, z1, z0 = p["c1_x"], p["c1_base"], RAIL_TOP + SHIM
    s = rext(x - 28, x + 28, -28, 28, z0, z1) - ext(x - 25, x + 25, -25, 25, z0 - 1, z1 - 4)
    s += rext(FRONT - 19, FRONT - 1, -48, 48, z0, z0 + FOOT) - ext(x - 25, x + 25, -25, 25, z0 - 1, z1 - 4)
    for sy in (1, -1):                                       # ribs over the front feet
        s += bd.extrude(bd.Plane(origin=(FRONT - 19, 0, 0), x_dir=Y, z_dir=X) *
                        bd.Polygon((sy * 27, z0 + FOOT), (sy * 46, z0 + FOOT), (sy * 27, z0 + FOOT + 18), align=None), 3.5, dir=X)
    s += rext(x + 22, x + 28, -28, 28, z0, z0 + 32)          # the front wall and the first 11 mm of both side walls are 6 thick low down: all of a push on the lidar goes through here
    s += rext(x + 11, x + 23, 22, 28, z0, z0 + 32) + rext(x + 11, x + 23, -28, -22, z0, z0 + 32)
    s -= rod((x, -40, 236), Y, 80, 28)                       # side windows: light, air, cable tie
    for fx, fy in C1_FEET:
        s -= rod((fx, fy, z0 - 1), Z, FOOT + 2, M5_HOLE)
    for sx in (1, -1):
        for sy in (1, -1):
            s -= rod((x + sx * 21.5, sy * 21.5, z1 - 5), Z, 6, 2.9)
    return middle_seat(p, s, x + 28)


def middle_seat(p, s, wall):
    """The third curb sensor's seat: a wedge on the front wall of the 2D LiDAR's stool, so it needs no bracket and no M5 screw of its own. Its upper side slopes 45
    degrees back to the wall: the stool is printed upside down."""
    def f(up, out):
        q, _, _ = tof_face(p, 2, up, out)
        return (q[0], q[2])
    top, low = f(8, -2.2), f(-9, -2.2)
    s += prism([(wall - 1, low[1] - 1), (wall - 1, top[1] + top[0] - wall + 1), top, low], -11, 11)
    q, n, _ = tof_face(p, 2, -5.7, -2.2)                     # groove for the solder tails, as in the two blocks
    s -= bd.Plane(origin=q, x_dir=Y, z_dir=n).location * bd.Box(30, 3.6, 5)
    for sy in (6.35, -6.35):
        q, n, _ = tof_face(p, 2, 3.3, -2.2)
        s -= rod((q[0], sy, q[2]), neg(n), 5.5, 1.6)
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
POST_Y = 20.0          # half width: the post and the piece behind the L2 are each two 20 x 20 rails side by side, 40 across the cart
ROWS = (-10.0, 10.0)   # their middles
THROUGH = 25.0         # M5 screw straight through a rail on a wide washer, into the slot of the cross rail behind it: 3.8 mm in
CHEEK_HOLE = (-7.0, 728.0)      # x, z of a 36.5 mm hole that only saves weight
CHEEK_POST_Z, CHEEK_HEAD_T = (655.0, 735.0), (-78.0, -43.0)     # a third screw stood between the two on the post until 31 Dec 2026: up to 70 N on one of these at 50 N on the lidar, one starts to slip at about 750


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
    return s - rod((CHEEK_HOLE[0], y0 - 1, CHEEK_HOLE[1]), Y, T + 2, 36.5)


def l2_plate():
    p = poses()
    s = prism([l2_at(-T, -55), l2_at(0, -55), l2_at(0, 55), l2_at(-T, 55)], -31, 31)
    s = bd.fillet([e for e in s.edges() if abs(e.length - T) < 1e-6], 6)
    for deg in L2_HOLES:                                     # M3 flat heads from behind, flush
        s -= rod(l2_point(p, deg, 25.5, -T - 1), p["l2_axis"], T + 2, 3.4)
        s -= bd.Plane(origin=l2_point(p, deg, 25.5, -T), z_dir=p["l2_axis"]).location * bd.Cone(
            3.3, 1.7, 1.6, align=hf.ALIGN_MIN)
    s -= rod(l2_point(p, 0, 0, -T - 1), p["l2_axis"], T + 2, 36.5)     # these three holes, here and in the cheeks, only save weight: 27 g, with the drive plates' 1-7/16 in hole saw (31 Dec 2026, room for the near sensors)
    for t in (-46, 46):
        x, z = l2_at(-T - 1, t)
        for y in ROWS:
            s -= rod((x, y, z), p["l2_axis"], T + 2, 5.3)
    return s


CAM_X = PB + T                                             # where a camera's back would be, on a plate on the post. None is bought: the place and its view are kept free


def tof_face(p, i, s, t):
    """Point, outward normal and "up" on a curb sensor's face, `s` up it and `t` out of it, as if it looked straight ahead: turned() then turns block, board and screws together."""
    eye, pitch, _ = p["tofs"][i]
    n, u = (math.cos(pitch), 0, -math.sin(pitch)), (math.sin(pitch), 0, math.cos(pitch))
    return add(add(eye, n, t), u, s), n, u


def turned(p, i, shape):
    """Turned about the upright line through the curb sensor's window, outward by its yaw in params/cart.yaml. Straight ahead they miss a kerb beside
    the path: at 10 degrees and less the tyre, 127 mm further out than the sensor, is over the edge before the cart stands. Turned, the two alone miss holes in the casters'
    track (31 Dec 2026, PR 146): the third one, in the middle on the 2D LiDAR's stool, sees those."""
    (x, y, _), _, yaw = p["tofs"][i]
    return bd.Pos(x, y, 0) * bd.Rot(0, 0, math.degrees(yaw)) * bd.Pos(-x, -y, 0) * shape


TOF_BOLT = 23.5


def tof_block(i=0):
    """The printed block under a curb sensor: a foot square on the rail, on it a hollow neck turned outward with the sensor. Left and right are mirror images."""
    p = poses()

    def f(s, t):
        q, _, _ = tof_face(p, i, s, t)
        return (q[0], q[2])
    y = p["tofs"][i][0][1]
    neck = prism([(FRONT - 26, 214), (FRONT - 26, 253), f(8, -13), f(8, -2.2), f(-9, -2.2), (FRONT - 8, 236), (FRONT - 1, 226), (FRONT - 1, 214)], y - 13, y + 13)
    foot = ext(FRONT - 26, FRONT - 1, y - 31, y + 31, RAIL_TOP, RAIL_TOP + 60)
    neck = turned(p, i, neck)
    neck = (neck & foot) + (neck & ext(FRONT - 27.5, FRONT + 20, y - 40, y + 40, 226, 270))     # low down nothing stands out past the foot: the floor and the bumper are there; behind it the radio board's cover
    s = rext(FRONT - 26, FRONT - 1, y - 31, y + 31, RAIL_TOP, RAIL_TOP + TOF_FOOT) + neck
    # hollow, open to the rail below it, 3 mm walls, 4.5 at the sides, thicker behind the board for its screws: the block carries 1 g
    room = [(FRONT - 23, RAIL_TOP - 1), (FRONT - 23, 245), (FRONT - 19, 249), (FRONT - 12, 234), (FRONT - 4, 222), (FRONT - 4, RAIL_TOP - 1)]
    away = prism(room, y - 8.5, y + 8.5)
    q, n, _ = tof_face(p, i, -5.7, -2.2)                     # groove for the solder tails, pins on the low edge
    away += bd.Plane(origin=q, x_dir=Y, z_dir=n).location * bd.Box(30, 3.6, 5)
    for sy in (6.35, -6.35):
        q, n, _ = tof_face(p, i, 3.3, -2.2)
        away += rod((q[0], y + sy, q[2]), neg(n), 5.5, 1.6)  # the M2 screw cuts its own thread: the board weighs 1 g
    away += rod((FRONT - 18, y - 16, 226), Y, 32, 4)         # tie hole
    s -= turned(p, i, away)
    s += bd.extrude(bd.Plane(origin=(FRONT - 26, 0, 0), x_dir=Y, z_dir=X) * bd.Polygon(
        (y - 30, 214), (y + 30, 214), (y + 12, 249), (y - 12, 249), align=None), 3.5, dir=X)       # a wall behind the neck, square on the foot: a push backwards goes through it to the two bolts
    for sy in (TOF_BOLT, -TOF_BOLT):
        s -= rod((FRONT - 10, y + sy, RAIL_TOP - 1), Z, TOF_FOOT + 2, M5_HOLE) + rod((FRONT - 10, y + sy, RAIL_TOP + TOF_FOOT), Z, 14, 10.5) + rod((FRONT - 10, y + sy, RAIL_TOP - 1), Z, 1 + UNDER_SLEEVE, 10.6)
    return s


# ---- the near sensors at the back -----------------------------------------------------------------------
NEAR_T, NEAR_LIP = 3.0, 4.0            # the holder's plate, and how far it reaches up over the rail's rear face: that lip stops it from turning on its one screw
NEAR_OPEN = (31.2, 16.2)               # the maker's own opening for a plate of 1 to 4 mm
NEAR_ARM, NEAR_FOOT = 37.0, 3.5        # the screw's place beside the sensor, towards the cart's middle; the foot's thickness under the rail
NEAR_SCREW, NEAR_EAR = 10.0, 8.0       # M5 up into the rail's lower slot, on a wide washer: 5.3 mm in; M2.5 through the sensor's ears, cuts its own thread


def near_places():
    """x of the sound face, y, z of the middle, and the way to the cart's middle, for each sensor."""
    return [(params.mm(q[0]), params.mm(q[1]), params.mm(q[2]), -1 if q[1] > 0 else 1) for q in params.load()["sensors"]["near"]["poses"]]


def oval(x0, x1, y, z, wide, high):
    r = high / 2
    e = wide / 2 - r
    return ext(x0, x1, y - e, y + e, z - r, z + r) + rod((x0, y - e, z), X, x1 - x0, high) + rod((x0, y + e, z), X, x1 - x0, high)


def near_sensor(i):
    """The bought sensor by its maker's drawing: a step in front, the body, two ears."""
    x, y, z, _ = near_places()[i]
    c = load_components()["sensors"]["near"]
    (fw, fh, fd), (bw, bh), e, deep = c["face"], c["body"], c["ears"], c["size"][0]
    s = oval(x, x + fd, y, z, fw, fh) + oval(x + fd, x + deep, y, z, bw, bh)
    a = x + e["behind_face"]
    s += ext(a, a + e["thick"], y - e["holes"] / 2, y + e["holes"] / 2, z - 3.5, z + 3.5)
    for sy in (1, -1):
        s += rod((a, y + sy * e["holes"] / 2, z), X, e["thick"], 7)
    for sy in (1, -1):
        s -= rod((a - 1, y + sy * e["holes"] / 2, z), X, e["thick"] + 2, e["hole"])
    return s


def near_holder(i):
    """A small printed plate across the rail's lower rear edge: the sensor's step sits in its opening, two bosses take the ears, a foot goes under the rail."""
    x, y, z, m = near_places()[i]
    n, e = hf.numbers(), load_components()["sensors"]["near"]["ears"]
    rear, under = n["x0"], n["z1"] - hf.RAIL
    a, b = sorted((y - m * 25.0, y + m * (NEAR_ARM + 11.0)))
    s = rext(rear - NEAR_T, rear, a, b, z - 12, under + NEAR_LIP, bd.Axis.X)
    s -= oval(rear - NEAR_T - 1, rear + 1, y, z, *NEAR_OPEN)
    for sy in (1, -1):
        s += rod((rear - 0.5, y + sy * e["holes"] / 2, z), X, x + e["behind_face"] - rear + 0.5, 6.4)
    ys = y + m * NEAR_ARM
    s += ext(rear - 0.5, rear + hf.RAIL, ys - 11, ys + 11, under - NEAR_FOOT, under)
    for sy in (1, -1):                                       # two ribs from the foot to the plate, the screw's washer between them
        s += prism([(rear - 0.5, under - 1), (rear + 13, under - 1), (rear + 13, under - NEAR_FOOT), (rear - 0.5, z - 9)], *sorted((ys + sy * 8.6, ys + sy * 11)))
    s -= rod((rear + hf.RAIL / 2, ys, under - NEAR_FOOT - 1), Z, NEAR_FOOT + 2, 5.5)
    for sy in (1, -1):
        s -= rod((x + e["behind_face"], y + sy * e["holes"] / 2, z), neg(X), NEAR_EAR - e["thick"] + 1.5, 2.1)
    return s


def put_near(a):
    n = hf.numbers()
    e = load_components()["sensors"]["near"]["ears"]
    for i, (x, y, z, m) in enumerate(near_places()):
        a.put(f"sensor_near_{i}", near_sensor(i), "#1F5FA8")
        h = near_holder(i)
        assert len(h.solids()) == 1
        a.put(f"asa_near_holder_{i}", h, ASA_COL)
        seat = (n["x0"] + hf.RAIL / 2, y + m * NEAR_ARM, n["z1"] - hf.RAIL - NEAR_FOOT)
        a.put(f"washer_near_{i}", tube(seat, neg(Z), hf.WIDE_T, 15, 5.4), style.METAL)
        a.put(f"screw_near_{i}", screw(add(seat, neg(Z), hf.WIDE_T), Z, 5, NEAR_SCREW, 9.5, 2.75), style.DARK, ["top_cross_0"])
        for k, sy in (("a", 1), ("b", -1)):
            back = (x + e["behind_face"] + e["thick"], y + sy * e["holes"] / 2, z)
            a.put(f"screw_nearear_{i}_{k}", screw(back, neg(X), 2.5, NEAR_EAR, 4.5, 2.0), style.DARK, [f"asa_near_holder_{i}", f"sensor_near_{i}"])


# ---- everything in place -----------------------------------------------------------------------------
class Assembly:
    """The parts by name, and for every screw the parts it may enter."""

    def __init__(self):
        self.parts, self.allowed = {}, {}

    def put(self, name, shape, colour, into=()):
        self.parts[name], self.allowed[name] = hf.named(shape, name, colour), set(into)

    def through(self, name, seat, into, target):
        """An M5 screw straight through a rail, on a wide washer that lies on both lips of its slot."""
        self.put(f"washer_{name}", tube(seat, neg(into), hf.WIDE_T, 15, 5.4), style.METAL)
        self.put(f"screw_{name}", screw(add(seat, neg(into), hf.WIDE_T), into, 5, THROUGH, 9.5, 2.75), style.DARK, target)


def put_neighbours(a):
    for n, (s, _) in hf.rails().items():
        a.put(n, s, style.ALU)
    for n, s in hf.brackets().items():
        a.put(n, s, style.METAL)
    a.put("floor_sheet", hf.floor(), "#F4F1E6")
    a.put("tray_sheet", hf.tray(), "#FFFDF2")
    for c in frame.base_parts():
        if c.label.startswith(("bucket", "headlight", "pi5", "battery", "bno")):
            a.put(c.label, c, style.GREY)
    front, into = anti_tip.build()                           # the anti-tip arms, wheels and bumper: they must stay out of every view below
    for n, s in front.items():
        a.put(n, s, s.color, into[n])


def put_sensors(a, p):
    x, cz = p["c1_x"], p["c1_base"]
    a.put("sensor_c1", ext(x - 27.8, x + 27.8, -27.8, 27.8, cz, cz + 23.1) + rod((x, 0, cz + 23.1), Z, 18.2, 54), style.LENS)
    a.put("sensor_l2", rod(p["l2_base"], p["l2_axis"], 65, 75), style.DARK)
    for i in range(3):
        q, n, _ = tof_face(p, i, -0.55, -2.2)
        board = bd.Plane(origin=add(q, n, 0.51), x_dir=Y, z_dir=n).location * bd.Box(17.8, 12.7, 1.02)
        q, n, _ = tof_face(p, i, 0, -0.6)
        a.put(f"sensor_tof_{i}", turned(p, i, board + bd.Plane(origin=q, x_dir=Y, z_dir=n).location * bd.Box(4.9, 2.5, 1.2)), "#1F5FA8")


def put_printed(a):
    printed = {"asa_c1_stool": c1_stool(), "asa_tof_block_0": tof_block(0), "asa_tof_block_1": tof_block(1)}
    for k, v in printed.items():
        assert len(v.solids()) == 1, (k, len(v.solids()))
        a.put(k, v, ASA_COL)


def put_post(a):
    """The post, the plates and the rail pieces behind the L2."""
    foot = hf.numbers()["z0"]
    for y, t in ((10, "l"), (-10, "r")):
        a.put(f"post_{t}", ext(PA, PB, y - 10, y + 10, foot, POST_TOP), style.ALU)
        a.put(f"l2_head_rail_{t}", prism([l2_at(-T - 20, -88), l2_at(-T, -88), l2_at(-T, 52), l2_at(-T - 20, 52)], y - 10, y + 10), style.ALU)
    plates = {"plate_l2_cheek_l": l2_cheek(1), "plate_l2_cheek_r": l2_cheek(-1), "plate_l2": l2_plate()}
    for k, v in plates.items():
        assert len(v.solids()) == 1, k
        a.put(k, v, PLATE_COL)


def put_upright_screws(a):
    """Post and mast: straight through the rail into the cross rail it stands against, below and 180 mm higher. Nothing else holds them to the frame."""
    n = hf.numbers()
    levels = (("low", n["z0"] + 10), ("top", n["z1"] - 10))
    for level, z in levels:
        cross = {"low": ("lower_cross_1", "lower_cross_0"), "top": ("top_cross_1", "top_cross_0")}[level]
        for y, t in ((10, "l"), (-10, "r")):
            a.through(f"foot_{level}_{t}", (PB, y, z), neg(X), [f"post_{t}", cross[0]])
        a.through(f"mast_{level}", (n["mast_x"] - 10, 0, z), X, ["mast", cross[1]])
    for i, down in enumerate((13.0, 67.0)):                  # the offcut under the stop button, from the left into the mast's left slot. The upper one clears the M6 from above: that goes 13 mm in
        a.through(f"estoppost_{i}", (n["mast_x"], hf.MAST_Y + hf.RAIL, hf.stop_post_top() - down - 5 * (i == 0)), neg(Y), ["mast_estop", "mast"])


def put_c1_hardware(a, p):
    strip = ext(FRONT - 19, FRONT - 1, -48, 48, RAIL_TOP, RAIL_TOP + SHIM)
    for fx, fy in C1_FEET:
        strip -= rod((fx, fy, RAIL_TOP - 1), Z, SHIM + 2, 5.5)
    a.put("shim_c1", strip, style.METAL)
    for i, (fx, fy) in enumerate(C1_FEET):
        a.put(f"sleeve_c1_{i}", tube((fx, fy, RAIL_TOP + SHIM), Z, FOOT - SHORT, M5_SLEEVE, M5_BORE), style.METAL)
        a.put(f"screw_c1_{i}", screw((fx, fy, RAIL_TOP + SHIM + FOOT), neg(Z), 5, FOOT_SCREW, 9.5, 2.75), style.DARK, ["lower_cross_2"])
    n, x, cz = 0, p["c1_x"], p["c1_base"]
    for sx in (1, -1):
        for sy in (1, -1):
            h = (x + sx * 21.5, sy * 21.5)
            a.put(f"washer_c1top_{n}", tube((*h, cz - 4.5), Z, 0.5, 6, 2.7), style.METAL)
            a.put(f"screw_c1top_{n}", screw((*h, cz - 4.5), Z, 2.5, 8, 4.5, 2.5), style.DARK, ["sensor_c1"])
            n += 1
    assert 8 - 4 - 0.5 <= 4 and 8 - 4 <= 4                   # R10, also with the washer forgotten


def put_l2_hardware(a, p):
    axis = p["l2_axis"]
    for i, deg in enumerate(L2_HOLES):
        a.put(f"screw_l2_{i}", rod(l2_point(p, deg, 25.5, -T), axis, 8, 3), style.DARK, ["sensor_l2"])
    assert 4 <= 8 - T <= 6                                     # M3x8 flat head, length counted over the head
    first = l2_point(p, L2_HOLES[0], 25.5, 0)                  # the hole beside the outlet: high, and to the left. Mirrored or turned, the LiDAR would look askew
    assert abs(first[1] - 25.5 * math.sin(math.radians(22.5))) < 0.01 and first[2] > p["l2_base"][2] + 20
    for i, t in enumerate((-46, 46)):
        x3, z3 = l2_at(0, t)
        for y in ROWS:
            a.put(f"screw_l2plate_{i}_{y:.0f}", screw((x3, y, z3), neg(axis), 5, 8, 9.5, 2.75), style.DARK, [f"l2_head_rail_{'l' if y > 0 else 'r'}"])
    for sy, t in ((1, "l"), (-1, "r")):
        out = (0, -sy, 0)
        for k, (x3, z3, into) in enumerate([(POST_X, z, f"post_{t}") for z in CHEEK_POST_Z] + [(*l2_at(-T - 10, v), f"l2_head_rail_{t}") for v in CHEEK_HEAD_T]):
            a.put(f"screw_cheek_{t}_{k}", screw((x3, sy * (POST_Y + T), z3), out, 5, 8, 9.5, 2.75), style.DARK, [into])


def put_curb_hardware(a, p):
    for i in range(2):
        y = p["tofs"][i][0][1]
        for sy in (TOF_BOLT, -TOF_BOLT):
            t = f"{i}_{'a' if sy > 0 else 'b'}"
            a.put(f"washer_tof_{t}", tube((FRONT - 10, y + sy, RAIL_TOP), Z, UNDER_SLEEVE, 10, 5.3), style.METAL)
            a.put(f"sleeve_tof_{t}", tube((FRONT - 10, y + sy, RAIL_TOP + UNDER_SLEEVE), Z, TOF_FOOT - UNDER_SLEEVE, M5_SLEEVE, M5_BORE), style.METAL)
            a.put(f"screw_tof_{t}", screw((FRONT - 10, y + sy, RAIL_TOP + TOF_FOOT), neg(Z), 5, FOOT_SCREW, 9.5, 2.75), style.DARK, ["lower_cross_2"])


def put_curb_boards(a, p):
    """Two M2 screws for each of the three boards: left and right into their blocks, the middle one into the 2D LiDAR's stool."""
    for i, seat in enumerate(("asa_tof_block_0", "asa_tof_block_1", "asa_c1_stool")):
        q, nrm, _ = tof_face(p, i, 3.3, -2.2)
        for sy, t in ((6.35, "a"), (-6.35, "b")):
            at = (q[0], p["tofs"][i][0][1] + sy, q[2])
            a.put(f"screw_tofm2_{i}_{t}", turned(p, i, screw(add(at, nrm, 1.02), neg(nrm), 2, 5, 3.8, 1.3)), style.DARK, [f"sensor_tof_{i}", seat])


def build():
    a, p = Assembly(), poses()
    put_neighbours(a)
    put_sensors(a, p)
    put_printed(a)
    put_post(a)
    put_c1_hardware(a, p)
    put_l2_hardware(a, p)
    put_upright_screws(a)
    put_curb_hardware(a, p)
    put_curb_boards(a, p)
    put_near(a)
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
    # the check must be able to fail: the LiDAR's plate pushed 5 mm back has to hit something
    assert overlap(parts["plate_l2"].moved(bd.Location((-5, 0, 0))), parts["l2_head_rail_l"]) > 1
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
    for (cx, cy, cz), pitch, yaw in p["tofs"]:                           # 27 deg cone, 300 long
        d = (math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), -math.sin(pitch))
        cone = bd.Plane(origin=(cx, cy, cz), z_dir=d).location * bd.Cone(
            1.0, 1.0 + 300 * math.tan(math.radians(13.5)), 300, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        for n in ours:
            assert overlap(parts[n], cone) < 0.01, ("curb view", n)
    # a camera, if one is ever added: from its whole front face, 45 deg to each side and 35 deg up and down (wider than params' 69 deg)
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
           "curb block to Pi": parts["asa_tof_block_0"].distance_to(parts["pi5"]),
           "stool to Pi": parts["asa_c1_stool"].distance_to(parts["pi5"]),
           "IMU to post": parts["bno085"].distance_to(parts["post_l"]),
           "post end to L2": parts["post_l"].distance_to(parts["sensor_l2"])}
    kg = {n: s.volume * hf.RHO["6061"] for n, s in parts.items() if n.startswith("plate_")}
    kg["post and head rail"] = 2 * (parts["post_l"].bounding_box().size.Z + 140) / 1000 * hf.RAIL_KG_M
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
def print_tof_block_left():
    return plate(tof_block(0), (0, 0, 0), "tof_block_left")  # as it stands


@model
def print_tof_block_right():
    return plate(tof_block(1), (0, 0, 0), "tof_block_right")


@model
def print_near_holder():
    """Both holders, left and right, the plate flat on the printer, so that no layer is pulled off by a knock."""
    left, right = (plate(near_holder(i), (0, -90, 0), "near_holder") for i in (0, 1))
    pair = bd.Compound(children=[bd.Pos(22, 0, 0) * left, bd.Pos(-22, 0, 0) * right], label="near_holder")
    pair.color = bd.Color(ASA_COL)
    return pair


if __name__ == "__main__":
    hybrid_draft()
    print_c1_stool()
    print_tof_block_left()
    print_tof_block_right()
    print_near_holder()
