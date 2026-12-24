# /// script
# dependencies = ["pyyaml"]
# ///
"""Concept "sheet": the five sensor mounts, the post and its foot in laser-cut, bent 5052-H32 aluminium.

Rough block model, not a finished part. Millimetres, base_link: X forward, Y left, Z up, origin on the ground
under the drive axle. Sensor poses come from params/cart.yaml and mean the point the sensor sees from
(research.md). The model asserts that no mount overlaps a neighbour or enters a view.
Check a bent part: cad model dfm <id> --process sheet --material aluminum --thickness 3.175 --bend-radius 3.175 --k-factor 0.44
"""
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "cad" / "src"))

import build123d as bd
from cad import model

from frame import build_body
from lib import params, style

# ---- stock: SendCutSend 5052 (sendcutsend.com/bending-calculator, /materials/5052-aluminum) -------------------
T, R_IN = 3.175, 3.175      # .125 in sheet and the shop's inside bend radius for it
MIN_FLANGE = 12.09          # .476 in, measured to the outside of the bend
T_CAM = 2.54                # .100 in, flat, camera only: fills the 2.5 mm between post and camera
RHO = 2.68e-6               # kg/mm3, 5052

# ---- rail and screws ---------------------------------------------------------------------------------------
RAIL, SLOT_WIDTH = 20.0, 6.0     # assumed MISUMI HFS5-2020; SLOT_WIDTH only picks the slot nut, no part uses it
M5, M4, M3 = 5.5, 4.5, 3.4       # clearance holes
SMALL = 3.2                      # M2.5 and M2: no hole may be smaller than the sheet is thick
TIE = 3.5                        # pairs of holes for a cable tie
POST_X, POST_TOP = -30.0, 757.0
PLACEHOLDERS = ("lidar_riser", "rplidar_c1", "camera_post", "camera_bracket", "oak_d_lite", "lidar3d_", "vl53l1x_", "tof_bracket_")

# ---- sensors, from the makers' drawings (research.md) --------------------------------------------------------
C1_SIDE, C1_H, C1_LASER, C1_HOLES = 55.6, 41.3, 29.8, 43.0
CAM_W, CAM_H, CAM_D, CAM_LENS, CAM_HOLE_Z, CAM_HOLES = 91.0, 28.0, 17.5, 19.0, 18.5, 75.0
CAM_USB_Y, CAM_USB_X = -15.75, -5.5   # scaled off Luxonis datasheet fig. 2, not dimensioned there
L2_D, L2_H, L2_EYE, L2_PCD = 75.0, 65.0, 44.5, 51.0
TOF_W, TOF_V, TOF_T, TOF_PIN_EDGE, TOF_HOLE_V, TOF_HOLES = 17.8, 12.7, 2.2, 6.9, 3.3, 12.8
TOF_SPACER = 1.0                      # insulating washer between the board and the metal


def named(shape, label, colour=style.ALU):
    shape = shape if isinstance(shape, bd.Compound) and len(shape.solids()) > 1 else shape.solid()
    shape.label, shape.color = label, bd.Color(colour)
    return shape


def block(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def rod(at, axis, d, length):
    """A cylinder starting at `at` and running along `axis`."""
    return bd.Plane(origin=at, z_dir=axis) * bd.Cylinder(d / 2, length, align=(bd.Align.CENTER,) * 2 + (bd.Align.MIN,))


def drill(body, at, axis, d, through=T):
    before = body.volume
    body = body - bd.Plane(origin=at, z_dir=axis) * bd.Cylinder(d / 2, 2 * through + 2)
    assert before - body.volume > 0.98 * math.pi * d * d / 4 * through, f"hole at {at} missed the sheet"
    return body


def bent(points, plane, y0, y1, side):
    """A strip bent along `points` (one face of the sheet, 2D in `plane`), thickness T to `side` (+1 left of travel),
    from y0 to y1 along the plane's normal."""
    n = len(points)
    dirs = [((b[0] - a[0]), (b[1] - a[1])) for a, b in zip(points, points[1:])]
    dirs = [(dx / math.hypot(dx, dy), dy / math.hypot(dx, dy)) for dx, dy in dirs]
    norm = [(-dy * side, dx * side) for dx, dy in dirs]
    other, bends = [], []
    for i, p in enumerate(points):
        if i in (0, n - 1):
            m = norm[0] if i == 0 else norm[-1]
            other.append((p[0] + T * m[0], p[1] + T * m[1]))
            continue
        a, b = norm[i - 1], norm[i]
        k = T / (1 + a[0] * b[0] + a[1] * b[1])
        q = (p[0] + k * (a[0] + b[0]), p[1] + k * (a[1] + b[1]))
        other.append(q)
        turn = dirs[i - 1][0] * dirs[i][1] - dirs[i - 1][1] * dirs[i][0]
        bends.append((q, p) if turn * side > 0 else (p, q))          # (inside corner, outside corner)
    face = plane * bd.make_face(bd.Polyline(*points, *reversed(other), close=True))
    body = bd.extrude(plane.offset(y0) * bd.make_face(bd.Polyline(*points, *reversed(other), close=True)), y1 - y0)
    along = [e for e in body.edges() if abs(abs(e.tangent_at(0.5).dot(plane.z_dir)) - 1) < 1e-6]

    def at(p2):
        world = plane.offset(y0).from_local_coords((p2[0], p2[1], 0))
        hit = [e for e in along if abs((e.center() - world).cross(plane.z_dir).length) < 1e-3]
        assert len(hit) == 1, f"{len(hit)} edges at bend {p2}"
        return hit[0]
    ins, outs = [at(i) for i, _ in bends], [at(o) for _, o in bends]
    body = body.fillet(R_IN, ins)
    along = [e for e in body.edges() if abs(abs(e.tangent_at(0.5).dot(plane.z_dir)) - 1) < 1e-6 and e.geom_type == bd.GeomType.LINE]
    return body.fillet(R_IN + T, [at(o) for _, o in bends])


XZ = bd.Plane(origin=(0, 0, 0), x_dir=(1, 0, 0), z_dir=(0, -1, 0))      # local (x, z), normal -Y
YZ = bd.Plane(origin=(0, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))       # local (y, z), normal +X


def poses():
    s = params.load()["sensors"]
    out = {}
    for key, pose in (("c1", s["lidar"]["pose"]), ("cam", s["camera"]["pose"]), ("l2", s["lidar3d"]["pose"]),
                      ("tof0", s["tof"]["poses"][0]), ("tof1", s["tof"]["poses"][1])):
        out[key] = ([params.mm(v) for v in pose[:3]], pose[4])
    return out


def l2_frame():
    """Base centre, forward axis and the up direction in the base plane."""
    (x, y, z), pitch = poses()["l2"]
    down = pitch - math.pi / 2                       # 15 deg below level
    ax, up = (math.cos(down), 0, -math.sin(down)), (math.sin(down), 0, math.cos(down))
    return (x - L2_EYE * ax[0], y, z - L2_EYE * ax[2]), ax, up


def l2_holder():
    """One piece, two bends: strap up the back of the post, back over 18 mm, then the leaning base plate."""
    (bx, _, bz), ax, up = l2_frame()
    on = lambda s: (bx + s * up[0], bz + s * up[2])
    xs = POST_X - RAIL / 2
    p2 = on(-58.0)
    p1 = (xs, p2[1] - (xs - p2[0]) / math.tan(math.radians(60)))
    # travelling up, the sheet lies on the left (towards -X)
    body = bent([(xs, 697.0), p1, p2, on(33.0)], XZ, -30.0, 30.0, 1)
    for sy in (1, -1):                               # the strap narrows lower down, to stay out of the L2 view
        body = body - block(xs - 10, xs + 1, min(sy * 18, sy * 31), max(sy * 18, sy * 31), 670, 717)
    for z in (706.0, 730.0):          # nothing below z 696 beside the post, or the L2 sees it
        body = drill(body, (xs - T / 2, 0, z), (1, 0, 0), M5)
    for k in range(4):                               # 22.5 deg off the outlet line; the outlet points to +Y
        a = math.radians(22.5 + 90 * k)
        y, s = L2_PCD / 2 * math.cos(a), L2_PCD / 2 * math.sin(a)
        x, z = on(s)
        body = drill(body, (x - T / 2 * ax[0], y, z - T / 2 * ax[2]), ax, M3)
    for s in (-46.0, -36.0):
        x, z = on(s)
        body = drill(body, (x - T / 2 * ax[0], 23.0, z - T / 2 * ax[2]), ax, TIE)
    return named(body, "l2_holder")


def camera_plate():
    """Flat: a bar above the fins, screwed to the front of the post, with two lugs at the camera's M4 holes."""
    (cx, _, cz), _ = poses()["cam"]
    x1 = POST_X + RAIL / 2 + T_CAM
    bottom = cz - CAM_LENS
    hz = bottom + CAM_HOLE_Z
    body = block(x1 - T_CAM, x1, -46, 46, bottom + CAM_H + 2, bottom + CAM_H + 34)
    body += block(x1 - T_CAM, x1, -12, 12, bottom + CAM_H + 2, bottom + CAM_H + 58)
    for sy in (1, -1):
        body += block(x1 - T_CAM, x1, min(sy * 28, sy * 46), max(sy * 28, sy * 46), hz - 5, bottom + CAM_H + 4)
        body = drill(body, (x1 - T_CAM / 2, sy * CAM_HOLES / 2, hz), (1, 0, 0), M4, T_CAM)
        body = drill(body, (x1 - T_CAM / 2, -30, bottom + CAM_H + 16 + sy * 5), (1, 0, 0), TIE, T_CAM)
    for z in (474.0, 504.0):
        body = drill(body, (x1 - T_CAM / 2, 0, z), (1, 0, 0), M5, T_CAM)
    return named(body, "camera_plate")


def c1_stand(deck):
    """One piece, two bends (a Z): foot on the deck, upright on the right, shelf under the LiDAR."""
    (cx, _, cz), _ = poses()["c1"]
    base, yo = cz - C1_LASER, -37.0                  # shelf top; outer face of the upright
    # travelling from the foot's outer edge: foot top is the given face, sheet on the right (below, then inboard)
    body = bent([(-74.0, deck + T), (yo, deck + T), (yo, base), (28.0, base)], YZ, cx - 28, cx + 28, -1)
    for sx in (1, -1):
        for sy in (1, -1):
            body = drill(body, (cx + sx * C1_HOLES / 2, sy * C1_HOLES / 2, base - T / 2), (0, 0, 1), SMALL)
    for x, y in ((72.0, -50.0), (102.0, -50.0), (87.0, -66.0)):
        body = drill(body, (x, y, deck + T / 2), (0, 0, 1), M5)
    for z in (232.0, 242.0):
        body = drill(body, (cx, yo + T / 2, z), (0, 1, 0), TIE)
    return named(body, "c1_stand")


def tof_frame(i):
    (x, y, z), pitch = poses()[f"tof{i}"]
    return (x, y, z), (math.cos(pitch), 0, -math.sin(pitch)), (math.sin(pitch), 0, math.cos(pitch))


def tof_bracket(i, deck):
    """One piece, one bend: foot on the deck over the front rail, a narrow tongue leaning forward. Left and right mirror."""
    (x, y, z), ax, up = tof_frame(i)
    side = 1 if y > 0 else -1
    back = TOF_T + TOF_SPACER
    on = lambda v: (x - back * ax[0] + v * up[0], z - back * ax[2] + v * up[2])
    zf = deck + T
    v0 = (zf - on(0)[1]) / up[2]
    corner = on(v0)
    ya, yb = sorted((side * (abs(y) - 4.5), side * (abs(y) + 13.5)))     # clear of the Pi on the left
    # travelling back along the foot's top, then up the front of the tongue; the sheet is on the left (below, behind)
    body = bent([(129.0, zf), corner, on(2.5)], XZ, -yb, -ya, 1)
    fa, fb = sorted((side * (abs(y) - 22), side * (abs(y) + 28)))
    body += block(corner[0] + 9, 129.0, fa, fb, deck, zf)
    body += tof_lug(i, on, ax, up, y, side)
    for dy in (-TOF_HOLES / 2, TOF_HOLES / 2):
        hx, hz = on(-TOF_HOLE_V)
        body = drill(body, (hx - T / 2 * ax[0], y + dy, hz - T / 2 * ax[2]), ax, SMALL)
    for dy in (-15.0, 20.0):
        body = drill(body, (120.0, y + side * dy, deck + T / 2), (0, 0, 1), M5)
    for v in (-18.0, -28.0):
        hx, hz = on(v)
        body = drill(body, (hx - T / 2 * ax[0], y + side * 8, hz - T / 2 * ax[2]), ax, TIE)
    return named(body.clean(), f"tof_bracket_{'left' if side > 0 else 'right'}")


def tof_lug(i, on, ax, up, y, side):
    """The head of the tongue widens over the Pi's top (z 238) to carry the inboard screw."""
    a, b = on(2.5), on(-10.0)
    pts = [a, b, (b[0] - T * ax[0], b[1] - T * ax[2]), (a[0] - T * ax[0], a[1] - T * ax[2])]
    face = XZ * bd.make_face(bd.Polyline(*pts, close=True))
    return bd.Pos(0, y - 13.5, 0) * bd.extrude(face, 27.0, dir=(0, 1, 0))


def foot_tee(z1):
    """Flat: ties the back of the post to the back of the front top cross rail; takes the sideways moment."""
    x0 = POST_X - RAIL / 2 - T
    body = block(x0, x0 + T, -50, 50, z1 - 18.5, z1 - 1.5) + block(x0, x0 + T, -18, 18, z1 - 18.5, 448)
    for z in (402.0, 438.0):
        body = drill(body, (x0 + T / 2, 0, z), (1, 0, 0), M5)
    for y in (-38.0, 38.0):
        body = drill(body, (x0 + T / 2, y, z1 - RAIL / 2), (1, 0, 0), M5)
    return named(body, "post_foot_tee")


def foot_knee(z1, deck):
    """One piece, one bend: a deep plate on the post's left side, forward past the rail and down to the deck."""
    y0 = RAIL / 2
    outline = [(-40, 448), (-20, 448), (-20, 422), (9, 420), (56, 262), (56, deck + 10), (17, deck + 10), (17, 284), (8, 304), (-18.5, 372),
               (-18.5, z1 + 1), (-40, z1 + 1)]
    web = bd.extrude(XZ.offset(-(y0 + T)) * bd.make_face(bd.Polyline(*outline, close=True)), T)
    foot = bent([(y0 + T + 21.0, deck + T), (y0 + T, deck + T), (y0 + T, deck + 12)], YZ, 17, 56, 1)
    body = web + foot
    assert len(body.solids()) == 1
    for z in (402.0, 438.0):
        body = drill(body, (POST_X, y0 + T / 2, z), (0, 1, 0), M5)
    for x in (26.0, 47.0):
        body = drill(body, (x, y0 + T + 13.0, deck + T / 2), (0, 0, 1), M5)
    for x in (3.0, 13.0):
        body = drill(body, (x, y0 + T / 2, 385.0), (0, 1, 0), TIE)
    return named(body.clean(), "post_foot_knee")


def screw_heads(deck, z1):
    """M5 button heads on wedge-lock washers, as one 4.6 mm tall, 9.5 mm wide cylinder each: clearance only."""
    back, out = POST_X - RAIL / 2 - T, []
    spots = [((back, 0, z), (-1, 0, 0)) for z in (402, 438, 706, 730)] + [((back, y, z1 - 10), (-1, 0, 0)) for y in (-38, 38)]
    spots += [((POST_X, 10 + T, z), (0, 1, 0)) for z in (402, 438)] + [((POST_X + 10 + T_CAM, 0, z), (1, 0, 0)) for z in (474, 504)]
    spots += [((x, 10 + T + 13, deck + T), (0, 0, 1)) for x in (26, 47)]
    spots += [((x, y, deck + T), (0, 0, 1)) for x, y in ((72, -50), (102, -50), (87, -66), (120, 135), (120, 170), (120, -135), (120, -170))]
    for i, (at, ax) in enumerate(spots):
        out.append(named(rod(at, ax, 9.5, 4.6), f"screw_{i}", style.METAL))
    return out


def sensors():
    p = poses()
    (x, y, z), _ = p["c1"]
    b = z - C1_LASER
    c1 = block(x - C1_SIDE / 2, x + C1_SIDE / 2, y - C1_SIDE / 2, y + C1_SIDE / 2, b, b + C1_H - 18.2)
    c1 += rod((x, y, b + C1_H - 18.2), (0, 0, 1), C1_SIDE, 18.2)
    (x, y, z), _ = p["cam"]
    cam = block(x - CAM_D, x, y - CAM_W / 2, y + CAM_W / 2, z - CAM_LENS, z - CAM_LENS + CAM_H)
    base, ax, _ = l2_frame()
    out = [named(c1, "rplidar_c1", style.LENS), named(cam, "oak_d_lite", style.LENS),
           named(rod(base, ax, L2_D, L2_H), "unitree_l2", style.DARK)]
    for i in (0, 1):
        (x, y, z), ax, up = tof_frame(i)
        pl = bd.Plane(origin=(x, y, z), x_dir=(0, 1, 0), z_dir=ax)       # local y is up x ... checked below
        sign = 1 if pl.y_dir.dot(bd.Vector(*up)) > 0 else -1
        mid = sign * (TOF_PIN_EDGE - TOF_V / 2)                           # the pin edge is the upper one
        out.append(named(pl * bd.Pos(0, mid, -TOF_T / 2) * bd.Box(TOF_W, TOF_V, TOF_T), f"vl53l1x_{i}", "#2E7D32"))
    return out


def sheet_parts():
    b = params.load()["body"]
    deck, z1 = params.mm(b["deck_z"]), params.mm(b["frame"]["z_max"])
    return [l2_holder(), camera_plate(), c1_stand(deck), tof_bracket(0, deck), tof_bracket(1, deck), foot_tee(z1), foot_knee(z1, deck)]


def post():
    z1 = params.mm(params.load()["body"]["frame"]["z_max"])
    return named(block(POST_X - 10, POST_X + 10, -10, 10, z1, POST_TOP), "sensor_post")


def views():
    """Solids no mount may enter: the camera's picture, the curb cones, the 2D LiDAR's 230 deg slice."""
    p = poses()
    (x, y, z), _ = p["cam"]
    far, h, v = 400.0, math.tan(math.radians(36.5)), math.tan(math.radians(29))      # stereo pair, 73 x 58 deg
    a = bd.Plane(origin=(x + 0.1, 0, z), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    out = {"camera": bd.loft([a * bd.Rectangle(75, 8), a.offset(far) * bd.Rectangle(75 + 2 * far * h, 8 + 2 * far * v)])}
    for i in (0, 1):
        at, ax, _ = tof_frame(i)
        r = 300 * math.tan(math.radians(13.5))
        out[f"tof{i}"] = bd.Plane(origin=at, z_dir=ax) * bd.Cone(1.0, r, 300, align=(bd.Align.CENTER,) * 2 + (bd.Align.MIN,))
    (x, y, z), _ = p["c1"]
    half, r = math.radians(115), 700
    pts = [(x, y)] + [(x + r * math.cos(t), y + r * math.sin(t)) for t in [half * k / 12 for k in range(-12, 13)]]
    out["c1"] = bd.extrude(bd.Plane.XY.offset(z - 11.5) * bd.make_face(bd.Polyline(*pts, close=True)), 23)   # whole optical window
    return out


def shared(a, b):
    ba, bb = a.bounding_box(), b.bounding_box()
    if any(getattr(ba.max, k) < getattr(bb.min, k) or getattr(bb.max, k) < getattr(ba.min, k) for k in "XYZ"):
        return 0.0
    hit = a & b
    return 0.0 if hit is None else sum(s.volume for s in (hit.solids() if hasattr(hit, "solids") else bd.ShapeList(hit).solids()))


def neighbours():
    return [c for c in build_body().children if not c.label.startswith(PLACEHOLDERS)]


def check(mounts, sens, near):
    p1 = post()
    b = params.load()["body"]
    everything = mounts + [p1] + screw_heads(params.mm(b["deck_z"]), params.mm(b["frame"]["z_max"])) + sens
    for i, a in enumerate(everything):
        for c in everything[i + 1:] + near:
            v = shared(a, c)
            limit = 0.04 * 600 + 1 if {a.label, c.label} == {"camera_plate", "oak_d_lite"} else 0.05
            # .100 in sheet is 0.04 mm thicker than the gap: the camera ends up 0.04 mm forward of its place
            assert v <= limit, f"{a.label} and {c.label} share {v:.2f} mm3"
    for name, view in views().items():
        for a in mounts + [p1]:
            assert shared(a, view) < 0.05, f"{a.label} is in the view of {name}"
    base, ax, _ = l2_frame()
    eye, axis = bd.Vector(*poses()["l2"][0]), bd.Vector(*ax)
    holder = next(m for m in mounts if m.label == "l2_holder")
    low = min((bd.Vector(*v) - eye).get_angle(axis) for v in holder.vertices())
    assert low > 96, f"the 3D LiDAR sees its own holder ({low:.1f} deg)"
    front = max(m.bounding_box().max.X for m in mounts)
    assert front <= params.mm(b["frame"]["x_max"])
    for m in mounts:
        assert m.is_valid and len(m.solids()) == 1, m.label
        print(f"{m.label}: {m.volume * RHO:.4f} kg, {m.bounding_box().size}")
    print(f"sheet total {sum(m.volume for m in mounts) * RHO:.3f} kg; L2 holder no nearer the axis than {low:.1f} deg; front x {front:.1f}")


@model
def l2_holder_part():
    return l2_holder()


@model
def c1_stand_part():
    return c1_stand(params.mm(params.load()["body"]["deck_z"]))


@model
def tof_bracket_part():
    return tof_bracket(0, params.mm(params.load()["body"]["deck_z"]))


@model
def knee_part():
    b = params.load()["body"]
    return foot_knee(params.mm(b["frame"]["z_max"]), params.mm(b["deck_z"]))


@model
def sheet_concept():
    b = params.load()["body"]
    mounts, sens, near = sheet_parts(), sensors(), neighbours()
    check(mounts, sens, near)
    for m in mounts:
        m.color = bd.Color("#3F7FBF")
    show = [c for c in near if c.label.startswith(("lower_", "top_", "upright_", "deck", "bucket", "pi5", "battery"))]
    return bd.Compound(children=mounts + [post()] + screw_heads(params.mm(b["deck_z"]), params.mm(b["frame"]["z_max"])) + sens + show,
                       label="sheet_concept")


if __name__ == "__main__":
    for part in (l2_holder_part, c1_stand_part, tof_bracket_part, knee_part, sheet_concept):
        part()
