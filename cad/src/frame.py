# /// script
# dependencies = ["pyyaml"]
# ///
"""The body of the bare-bones cart (decision D-013), in base_link: X forward, Y left, Z up, origin on the
ground under the middle of the drive axle. Millimetres.

build_parts() puts it together: the rails, floor and electronics tray (hybrid_frame.py), the sensors on their mounts
(sensor_mounts.py), the motors, bearings and casters on theirs (drive_mount.py), and from this file the bucket, the
GPS antenna, the E-stop, the headlights and the bought parts on the deck (params/components.yaml), which are plain boxes
at their real outer size. Provisional (D-031): nothing here has been built or tested, the team reviews it.
"""
import math

import build123d as bd
from cad import model

import hybrid_frame as hf
from components import internals_shapes, load as load_components
from lib import params, style

RAIL = 20.0            # 2020 extrusion
BUCKET_SCREW = 16.0    # M5, through the box's floor and the angle into a lock nut
BLOCK_POCKET = (22.0, 12.0)            # holes pressed into the foam block's underside for the heads of the box's two front screws: across, deep
BLOCK_WALL = 25.4                          # the block is a hollow one of 1 in boards since 30 Dec 2026, 0.10 kg lighter than a solid one. Its back holds 5 kg of food at the hardest stop with 1 % of its strength
BLOCK_STOP = 12.0                      # M5 screws through the box's side walls just behind the block, so it cannot slide back: length
LID_T = 4.0                            # corrugated polypropylene sheet, 4 mm, 700 to 730 g/m2; was 2 mm solid plastic: 0.24 kg heavier
COVER = (-417.0, -176.0, 174.0, 75.0)  # electronics lid, DRAFT: x_min, x_max, half width, height above its tray (the low-voltage relay is 68)
FAN = (-284.0, 60.0, 25.0, 50.0)       # a 60 mm fan OUTSIDE the lid's left wall, above the frame's edge, with a finger guard: x, size, thickness, its screw holes' spacing (the usual one).
                                       # Inside until 30 Dec 2026: the brake board's edge stood 2 mm in front of it, and the wires need that room
CABLE_NOTCHES = ((-88.0, 44.0), (0.0, 36.0), (90.0, 36.0))      # cable notches in the lid's front wall, y and width: beside the motor leads' floor holes, and the battery. The right one is wider: the switch panel's wires come in there too
ESTOP_T = 3.175       # the plates on the mast. The stop button itself: params/components.yaml, estop
LIGHT_SCREW = 8.0                      # M5, through the headlight's bracket into the front top cross rail's slot
SMALL_PLATE_SCREW = 8.0                # M5 button, no washer: 4.8 mm in the slot through a 1/8 in plate. Threadlocker holds it (until 29 Dec: M5 x 10 on a wedge washer pair)
SWITCH_SCREW_Z = 195.0                 # the lower rail's outer slot
ROBOCLAW_FEET = 6.0                    # nylon standoffs under the RoboClaw
PANEL_T = 3.5                          # the switch panel: printed in ASA since 30 Dec 2026 (was 1/8 in aluminium, 40 g more, and its switch slot had to be filed)
PANEL_SCREW = 10.0                     # M5 on a wide washer: 5.3 mm in the slot
BLOCK_TOP = 4.0                        # a piece of the corrugated sheet glued on the foam block's top: a bag put down there does not break through
GPS_PLATE_Y = -30.0                    # the plate's middle, to the right of the mast's: a hand must come straight down on the stop button (checks.py, stop_button_room). It was over half the button until 30 Dec 2026
TYRE_GUARD = (110.0, 2.0)              # soft side of the hook-and-loop, stuck on each lower rail beside the tyre: length, thickness. Leaves 3 mm, too little for a finger (4 mm)
PANEL_CUT = (28.0, 20.0)               # the switch panel's lower front corner is cut away, along x and up: 25 mm to the turning tyre, room for a finger to go free
GPS_LIGHT = 28.0                       # where the middles of its four lightening holes are, along and across
GPS_SCREWS = (0.0,)                    # y of the screws through the GPS plate into the mast's end: one bore in a 20 x 20 rail, tapped M6
AIR_OUT = 14.0                          # height of the Pi cover's windows under its roof
REAR_NOTCHES = ((40.0, 30.0, 18.0), (-111.0, 30.0, 36.0))       # in the lid's rear wall, y, width, height: the stop button's cable from the mast; the big minus wire (wire 4) from the fuse block's rear stud, which stands 1 mm from the wall
LID_NOTCH = (-205.0, 40.0, 15.0)       # cable notch low in the lid's left wall: middle x, length, height (Electrical: 40 x 15, the Pi's trunk). The one on the right went on 30 Dec: the contactor stands there
REAR_LIGHT = (560.0, -33.0, 19.0)      # the rear light on its small plate on the rear mast: z, y of its middle, hole (Optronics MCL10RKB, grommet)
REAR_LIGHT_PLATE = (-52.0, 10.0, 44.0) # that plate: from y, to y, height. Two M5 into the mast's rear slot
MAST_CLIPS_Z = (435.0, 340.0, 245.0)   # cable clips for the E-stop's cables on the mast's left face, below the offcut that carries the button, at most 150 mm apart (Electrical)
FENDER = (20.0, 1.3)                   # large washer M5 on each end of the bucket's angles: the 1/16 in tab alone bends when the cart is lifted by the bucket
COVER_T = 4.0                          # splash covers: the lid's corrugated polypropylene. Plastic on purpose: the Pi's Bluetooth antenna is under it
PI_ANTENNA_CLEAR = 20.0                # no metal within this of the Pi's antenna corner, above the floor (Electrical)


def part(shape, colour, label):
    shape.color, shape.label = bd.Color(colour), label
    return shape


def box(sx, sy, sz, x=0.0, y=0.0, z=0.0):
    return bd.Pos(x, y, z) * bd.Box(sx, sy, sz)


def button(length):
    """An M5 button head standing on z = 0, its thread going down."""
    return bd.Pos(0, 0, -length / 2) * bd.Cylinder(2.5, length) + bd.Pos(0, 0, 1.375) * bd.Cylinder(4.75, 2.75)


def pose_loc(pose):
    x, y, z, roll, pitch, yaw = pose
    return bd.Location((params.mm(x), params.mm(y), params.mm(z)),
                       (math.degrees(roll), math.degrees(pitch), math.degrees(yaw)), bd.Extrinsic.XYZ)


def estop_box():
    """Middle of the stop button's box in x and y, its size and the height of its underside. It stands beside the mast on its left, button UP: a hand presses it down along the mast. Facing
    left, as until 30 Dec 2026, a hard slap (200 N for 0.1 s, simulated) tipped the empty cart."""
    m, e = params.load()["body"]["mast"], hf.load_components()["estop"]
    return params.mm(m["x"]) + e["dx"], hf.MAST_Y + 1.0 + e["wide"] / 2, e, hf.stop_post_top() + ESTOP_T


def estop_plate():
    """A shelf under the stop button's box, on the tapped end of the offcut beside the mast. Its edge lies along the mast's side, so it cannot turn. The box's own holes are drilled with the box as the guide."""
    mx, (x, y, e, z) = params.mm(params.load()["body"]["mast"]["x"]), estop_box()
    s = box(e["wide"], e["wide"], ESTOP_T, x, y, z - ESTOP_T / 2)
    s = bd.fillet(s.edges().filter_by(bd.Axis.Z), 5)
    s -= bd.Pos(x + 4, y + 4, z) * bd.Cylinder(18.25, 20)          # under the closed box: only saves weight, 9 g. The 1-7/16 in hole saw of the drive plates
    at = bd.Pos(mx, hf.MAST_Y + hf.RAIL / 2, z)
    return s - at * bd.Cylinder(3.2, 20) - at * bd.Pos(0, 0, -3.1) * bd.Cone(3.2, 6.3, 3.1, align=hf.ALIGN_MIN)


def gps_plate():
    """100 x 100 mm aluminium plate with cut corners, straight edges only, on the mast's top, one flat-head M6 screw into the mast's tapped bore (the 20 x 20 mast has one; thread-locker, and the
    antenna's lead tied to the mast so that it cannot turn the plate). A magnet does not hold on it: the antenna is screwed on with its own two M4 holes
    (u-blox ANN-MB data sheet). They are not drawn: mark them with the antenna in hand."""
    m = params.load()["body"]["mast"]
    at = bd.Pos(params.mm(m["x"]), params.mm(m["y"]) + GPS_PLATE_Y, params.mm(m["z_max"]))
    s = at * bd.extrude(bd.Polygon(*[(sx * a, sy * b) for sx, sy, turn in ((1, 1, 0), (-1, 1, 1), (-1, -1, 0), (1, -1, 1)) for a, b in (((50, 30), (30, 50)) if not turn else ((30, 50), (50, 30)))], align=None), ESTOP_T)
    for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)):         # four 1 in holes, 17 g less at the top of the mast. For the antenna the plate is still closed: 25 mm is an eighth of its wave
        s -= at * bd.Pos(a * GPS_LIGHT, b * GPS_LIGHT, 0) * bd.Cylinder(12.7, 10)
    s -= at * bd.Cylinder(18.25, 10)                          # and one of 36.5 mm in the middle, under the antenna, 9 g (31 Dec 2026, room for the near sensors)
    for y in GPS_SCREWS:
        s -= at * bd.Pos(0, y - GPS_PLATE_Y, -1) * bd.Cylinder(3.2, 9, align=hf.ALIGN_MIN)
        s -= at * bd.Pos(0, y - GPS_PLATE_Y, ESTOP_T - 3.1) * bd.Cone(3.2, 6.3, 3.1, align=hf.ALIGN_MIN)
    return s


def switch_plate():
    """Panel for the main switch, two buttons and three lamps, printed. The switch's slot is a first guess and its two small screw holes are not drawn: mark them
    with the switch in hand."""
    s = load_components()["switch_panel"]
    (x0, x1), (z0, z1), y1 = s["x"], s["z"], -params.mm(params.load()["body"]["frame"]["y"]) / 2
    p = box(x1 - x0, PANEL_T, z1 - z0, (x0 + x1) / 2, y1 - PANEL_T / 2, (z0 + z1) / 2)
    cx, cz = PANEL_CUT
    p -= bd.Pos(0, y1 + 10, 0) * bd.extrude(bd.Plane.XZ * bd.Polygon((x1 + 1, z0 - 1), (x1 + 1, z0 + cz), (x1, z0 + cz), (x1 - cx, z0), (x1 - cx, z0 - 1), align=None), 30)
    p = bd.fillet(p.edges().filter_by(bd.Axis.Y), 4)
    holes = [(*b, 22.5) for b in s["buttons"]] + [(*b, 8.2) for b in s["lamps"]] + [(x, SWITCH_SCREW_Z, 5.3) for x in s["screws_x"]] + ([(*s["light_switch"], 12.2)] if later_part("headlights") else [])
    (x, z), (w, h) = s["main_switch"], s["switch_slot"]
    p -= bd.fillet(box(w, 20, h, x, y1, z).edges().filter_by(bd.Axis.Y), 3)
    for x, z, d in holes:
        p -= bd.Pos(x, y1, z) * bd.Rot(90, 0, 0) * bd.Cylinder(d / 2, 20)
    return p


@model
def print_switch_panel():
    """The panel as it lies on the printer, its outer face down."""
    s = bd.Rot(-90, 0, 0) * switch_plate()
    b = s.bounding_box()
    s = bd.Pos(-b.center().X, -b.center().Y, -b.min.Z) * s
    s.label, s.color = "print_switch_panel", bd.Color("#F2C200")
    return s


def switch_panel():
    s, power = load_components()["switch_panel"], load_components()["power"]
    y1 = -params.mm(params.load()["body"]["frame"]["y"]) / 2
    out, turn = [part(switch_plate(), "#6FA8DC", "plate_switches")], bd.Rot(90, 0, 0)          # a cylinder's top end then faces the right side
    (x, z), (w, deep, h) = s["main_switch"], power["main_switch"]["size"]
    out.append(part(box(w, deep, h, x, y1 + deep / 2, z), style.BLACK, "main_switch"))
    out.append(part(bd.Pos(x, y1 - 10, z) * turn * bd.Cylinder(4, 20), style.BLACK, "main_switch_toggle"))
    w, _, tall = power["panel_button"]["size"]
    for (x, z), name, colour in zip(s["buttons"], ("panel_restart", "panel_release"), ("#2E9E4F", style.BLACK)):
        body = box(w, power["panel_button"]["behind_panel"][name], tall, x, y1 + power["panel_button"]["behind_panel"][name] / 2, z)
        out.append(part(body, style.BOXGREY, f"{name}_body"))
        out.append(part(bd.Pos(x, y1 - PANEL_T - 6, z) * turn * bd.Cylinder(20 if name == "panel_release" else 14.5, 12), colour, name))
    if later_part("headlights"):
        (x, z), (w, deep, h) = s["light_switch"], power["light_switch"]["size"]
        out.append(part(box(w, deep, h, x, y1 + deep / 2, z), style.BLACK, "light_switch"))
        out.append(part(bd.Pos(x, y1 - PANEL_T - 6, z) * turn * bd.Cylinder(3, 12), style.METAL, "light_switch_toggle"))
    for i, x in enumerate(s["screws_x"]):
        at, w = bd.Pos(x, y1 - PANEL_T, SWITCH_SCREW_Z) * turn, hf.WIDE_T
        out.append(part(at * bd.Pos(0, 0, w / 2) * (bd.Cylinder(7.5, w) - bd.Cylinder(2.7, w)), style.METAL, f"washer_switch_{i}"))
        out.append(part(at * bd.Pos(0, 0, w) * button(PANEL_SCREW), style.DARK, f"screw_switch_{i}"))
    return out


def rear_light_plate():
    """Small flat plate on the rear mast's back, the light beside the mast on the right: its 24 mm body passes the mast, clear of the bucket."""
    m = params.load()["body"]["mast"]
    x, (z, y, d), (y0, y1, h) = params.mm(m["x"]) - hf.MAST_Y, REAR_LIGHT, REAR_LIGHT_PLATE
    s = box(ESTOP_T, y1 - y0, h, x - ESTOP_T / 2, (y0 + y1) / 2, z)
    s = bd.fillet(s.edges().filter_by(bd.Axis.X), 5)
    for dz in (-12.0, 12.0):
        s -= bd.Pos(x, params.mm(m["y"]), z + dz) * (bd.Rot(0, 90, 0) * bd.Cylinder(2.65, 20))
    return s - bd.Pos(x, y, z) * (bd.Rot(0, 90, 0) * bd.Cylinder(d / 2, 20))


def splash_covers():
    """Four open-bottom covers of 4 mm corrugated plastic, DRAFT like the lid: over the Raspberry Pi and its 5 V converter, the 3D LiDAR's
    converter, the GPS board with the radio stop's board, and the Jetson. Plastic, never metal: the Pi's Bluetooth antenna is under the first. Its wall on the cart's middle side is open low down for the USB,
    Ethernet and pin cables, so a socket stays reachable with the cover on; a strap through two floor slots holds it. Returns label -> shape."""
    c = load_components()
    floor = params.mm(params.load()["body"]["frame"]["z_min"]) + RAIL + hf.FLOOR_T
    x0, x1, y0, y1, high = hf.cover_pi_box()
    t = COVER_T
    pi = box(x1 - x0, y1 - y0, high, (x0 + x1) / 2, (y0 + y1) / 2, floor + high / 2) - box(x1 - x0 - 2 * t, y1 - y0 - 2 * t, high, (x0 + x1) / 2, (y0 + y1) / 2, floor + high / 2 - t)
    px, _, _ = c["layout"]["pi5"]["at"]
    pi -= box(64, 3 * t, 2 * 30, px, y0, floor)                 # cables out towards the cart's middle: 64 wide, 30 high for a plug in the upper USB row, open below
    pi -= box(3 * t, 30, 2 * 12, x0, c["layout"]["dcdc_5v"]["at"][1], floor)      # the 12 V wire in, at the rear
    pi -= box(3 * t, 40, 2 * 12, x1, (y0 + y1) / 2, floor)      # the wires to the curb sensors and the IMU, at the front
    for x in (x1, x0):                                          # warm air out: windows under the roof, front and rear. Closed at the top, the air under it would be about 46 K warmer than outside (Electrical's sum, 31 Dec 2026)
        pi -= box(3 * t, y1 - y0 - 6 * t, AIR_OUT, x, (y0 + y1) / 2, floor + high - t - AIR_OUT / 2)
    (lx, ly, _), (sx, sy, sz) = c["layout"]["dcdc_l2"]["at"], c["power"]["dcdc_l2"]["size"]
    l2 = box(sx + 20, sy + 20, sz + 16, lx, ly, floor + (sz + 16) / 2) - box(sx + 20 - 2 * t, sy + 20 - 2 * t, sz + 16, lx, ly, floor + (sz + 16) / 2 - t)
    for sgn in (1, -1):
        l2 -= box(3 * t, 16, 2 * 10, lx + sgn * (sx + 20) / 2, ly, floor)
        l2 -= box(3 * t, sy + 20 - 4 * t, 6, lx + sgn * (sx + 20) / 2, ly, floor + sz + 16 - t - 3)
    out = {}
    (_, gy, _), (_, gwide, ghigh) = c["layout"]["gnss"]["at"], c["sensors"]["gnss"]["place"]
    (rx, ry, _), (sx, sy, sz) = c["layout"]["radio_stop"]["at"], c["power"]["radio_stop"]["size"]
    x0, x1, high = rx - sx / 2 - 18, rx + sx / 2 + 6, max(ghigh, sz + 8)            # 14 mm for the five wires behind the radio board's terminals; 2 mm of air elsewhere
    y0, y1 = gy - gwide / 2, ry + sy / 2 + 6                                        # one cover over the GPS board and the radio board beside it: two until 31 Dec 2026
    radio = box(x1 - x0, y1 - y0, high, (x0 + x1) / 2, (y0 + y1) / 2, floor + high / 2) - box(x1 - x0 - 2 * t, y1 - y0 - 2 * t, high, (x0 + x1) / 2, (y0 + y1) / 2, floor + high / 2 - t)
    a, b = gy - 15, ry - sy / 2 + 26                                                # one window for the GPS board's USB and antenna leads and the radio board's wires, at the rear, open below
    radio -= box(3 * t, b - a, 2 * 18, x0, (a + b) / 2, floor)                      # until 31 Dec 2026 the USB window was in front, 0.5 mm from the right curb sensor's block: no lead fits there
    (jx, jy, _), (sx, sy, sz) = c["layout"]["jetson"]["at"], hf.box_size("jetson")
    sx, sy, high = sx + t, sy + 2 * t + 1, sz + 25                                 # 20 of air over its fan
    jet = box(sx, sy, high, jx, jy, floor + high / 2) - box(sx - 2 * t, sy - 2 * t, high, jx, jy, floor + high / 2 - t)
    for sgn in (1, -1):
        jet -= box(3 * t, sy - 2 * t, 2 * (high - 3 * t), jx + sgn * sx / 2, jy, floor)     # both ends open under a lip: its fan breathes, its plugs stay reachable
    for name, shape in (("cover_pi", pi), ("cover_l2", l2), ("cover_radio", radio), ("cover_jetson", jet)):
        shape.color, shape.label = bd.Color(style.BOXGREY, 0.3), name
        out[name] = shape
    return out


def pi_antenna_corner():
    """x, y, z of the corner of the Raspberry Pi's board where its radio antenna is said to be: beside the row of 40 pins, at the end away from the USB
    sockets (Electrical, from pictures, NOT confirmed on the maker's drawing). With rot90 the USB end is towards the cart's middle and the pins in front."""
    c = load_components()
    spec = c["layout"]["pi5"]
    assert spec.get("rot90"), "pi_antenna_corner() knows the turned Pi only"
    floor = params.mm(params.load()["body"]["frame"]["z_min"]) + RAIL + hf.FLOOR_T
    return (spec["at"][0] + 56 / 2, spec["at"][1] + 85 / 2, floor + hf.PI_UP + 1.6)


def later_part(key):
    """Is this electrical part in the build? Lights are left out of the first one (params/components.yaml, first_build)."""
    return load_components()["power"][key].get("first_build", True)


def cargo_block(K):
    """The hollow block of stiff foam boards that fills the front of the cargo box, so that the heaviest cargo cannot stand over the drive axle (tipping: tools/gen_model.py
    bad_cargo). Full height, wall to wall. The box's front wall holds it against braking; four screws through the side walls stop it from sliding back."""
    ix, iy, iz = (params.mm(v) for v in K["inside"])
    x1 = (params.mm(K["x_min"]) + params.mm(K["x_max"])) / 2 + ix / 2
    x0, top = x1 - params.mm(K["block"]), params.mm(K["z_max"])
    t = BLOCK_WALL                                            # five boards: back, two sides, top, a rib in the middle. Open to the box's front wall and to its floor
    rim, top, iz = top, top - BLOCK_TOP, iz - BLOCK_TOP
    s = box(x1 - x0, iy, iz, (x0 + x1) / 2, 0, top - iz / 2) - box(x1 - x0 - t + 1, iy - 2 * t, iz - t + 1, (x0 + t + x1 + 1) / 2, 0, top - t - (iz - t + 1) / 2)
    s += box(x1 - x0 - t, t, iz - t, (x0 + t + x1) / 2, 0, top - t - (iz - t) / 2)      # a rib in the middle: the top board spans half as far
    d, deep = BLOCK_POCKET
    for x in hf.numbers()["bucket_x"]:
        for sy in (1, -1):
            if x0 - d < x < x1 + d:
                s -= bd.Pos(x, sy * 100, top - iz) * bd.Cylinder(d / 2, 2 * deep)
    out = [part(s, "#E8A0B8", "bucket_block"), part(box(x1 - x0, iy, BLOCK_TOP, (x0 + x1) / 2, 0, rim - BLOCK_TOP / 2), "#FFFDF2", "bucket_top_sheet")]
    wall = (params.mm(K["y"]) - iy) / 2
    for i, (sy, z) in enumerate(((1, 110), (-1, 110))):
        at = bd.Pos(x0 - 9.0, sy * iy / 2, top - iz + z) * bd.Rot(90 * sy, 0, 0)          # z points into the box
        out.append(part(at * bd.Pos(0, 0, 0.6) * (bd.Cylinder(7.5, 1.2) - bd.Cylinder(2.7, 1.2)), style.METAL, f"washer_blockstop_{i}"))
        out.append(part(at * bd.Pos(0, 0, 1.2 + 2.5) * (bd.Cylinder(4.6, 5) - bd.Cylinder(2.45, 5)), style.DARK, f"nut_blockstop_{i}"))
        out.append(part(at * bd.Pos(0, 0, 1.2 + 5 + 1 - BLOCK_STOP / 2) * bd.Cylinder(2.5, BLOCK_STOP), style.DARK, f"screw_blockstop_{i}"))
    assert wall > 0
    return out


def bucket_parts(b):
    """The bucket on its two angles, with the screws, washers and nuts of both."""
    F, K = b["frame"], b["bucket"]
    z1, parts = params.mm(F["z_max"]), []
    kx0, kx1, ky = params.mm(K["x_min"]), params.mm(K["x_max"]), params.mm(K["y"])
    kz0, kz1 = params.mm(K["z_min"]), params.mm(K["z_max"])
    ix, iy, iz = (params.mm(v) for v in K["inside"])          # the box narrows downward: drawn as a block of its largest outside size with the smallest inside, so a clash cannot hide
    shell = box(kx1 - kx0, ky, kz1 - kz0, (kx0 + kx1) / 2, 0, (kz0 + kz1) / 2)
    shell -= box(ix, iy, iz, (kx0 + kx1) / 2, 0, kz1 - iz / 2)
    floor = kz1 - iz - kz0                                    # thickness of the box's floor
    parts += cargo_block(K)
    for i, s in enumerate(hf.bucket_angles()):
        parts.append(part(s, style.ALU, f"bucket_angle_{i}"))
    under = z1 + hf.BUCKET_ANGLE[1]
    for i, x in enumerate(hf.numbers()["bucket_x"]):         # one screw at each end of an angle, four through the bucket's floor into lock nuts under it
        for sy, side in ((1, "left"), (-1, "right")):
            at = bd.Pos(x, sy * (params.mm(F["y"]) / 2 - 10), under)                 # M5 x 8 on a LARGE washer (round 10; the shop's are 1.3 mm thick, 2 was drawn until 30 Dec): it reaches the upright leg, so the thin tab is not bent when the cart is lifted by the bucket
            d, t = FENDER
            parts.append(part(at * bd.Pos(0, 0, t / 2) * (bd.Cylinder(d / 2, t) - bd.Cylinder(2.7, t)), style.METAL, f"washer_angle_{i}_{side}"))
            parts.append(part(at * bd.Pos(0, 0, t) * (bd.Pos(0, 0, -4) * bd.Cylinder(2.5, 8) + bd.Pos(0, 0, 1.375) * bd.Cylinder(4.75, 2.75)),
                              style.DARK, f"screw_angle_{i}_{side}"))
        for sy in (1, -1):
            at = bd.Pos(x, sy * 100, kz0)
            shell -= at * bd.Cylinder(2.75, 20)
            parts.append(part(at * bd.Pos(0, 0, floor + 0.6) * (bd.Cylinder(7.5, 1.2) - bd.Cylinder(2.7, 1.2)), style.METAL, f"washer_bucket_{i}_{sy}"))
            parts.append(part(at * (bd.Pos(0, 0, floor + 1.2 - BUCKET_SCREW / 2) * bd.Cylinder(2.5, BUCKET_SCREW) + bd.Pos(0, 0, floor + 1.2 + 1.375) * bd.Cylinder(4.75, 2.75)),
                              style.DARK, f"screw_bucket_{i}_{sy}"))
            parts.append(part(bd.Pos(x, sy * 100, z1 - 2.5) * (bd.Cylinder(4.6, 5) - bd.Cylinder(2.45, 5)), style.DARK, f"nut_bucket_{i}_{sy}"))
    parts.append(part(shell, style.BUCKET, "bucket"))
    return parts


def rear_light_parts(mx, my):
    """The rear light, its plate and the two screws of the plate."""
    parts = [part(rear_light_plate(), "#6FA8DC", "plate_rear_light")]
    (lz, ly, ld), back = REAR_LIGHT, mx - hf.MAST_Y - ESTOP_T
    deep = load_components()["power"]["rear_light"]["size"][0]
    parts.append(part(bd.Pos(back + ESTOP_T + deep / 2 - ESTOP_T, ly, lz) * (bd.Rot(0, 90, 0) * bd.Cylinder(ld / 2 - 0.5, deep)) + bd.Pos(back - 2, ly, lz) * (bd.Rot(0, 90, 0) * bd.Cylinder(ld / 2 + 3, 4)), style.ESTOP_RED, "rear_light"))
    for i, dz in enumerate((-12.0, 12.0)):
        parts.append(part(bd.Pos(back, my, lz + dz) * bd.Rot(0, -90, 0) * button(SMALL_PLATE_SCREW), style.DARK, f"screw_rearlight_{i}"))
    return parts


def mast_parts(M):
    """On the rear mast: the GPS antenna on a ground plate, the E-stop button on its left side, the rear light, the cable clips."""
    parts = []
    mx, my, mz = params.mm(M["x"]), params.mm(M["y"]), params.mm(M["z_max"])
    parts.append(part(gps_plate(), style.METAL, "gnss_ground_plate"))
    (long, thick), half = TYRE_GUARD, params.mm(params.load()["body"]["frame"]["y"]) / 2
    for sy, side in ((1, "left"), (-1, "right")):
        parts.append(part(box(long, thick, RAIL, 0, sy * (half + thick / 2), params.mm(params.load()["body"]["frame"]["z_min"]) + RAIL / 2), "#3A3A3A", f"tyre_guard_{side}"))
    for i, y in enumerate(GPS_SCREWS):
        s = bd.Cylinder(3.0, 16, align=hf.ALIGN_MIN) + bd.Pos(0, 0, 16 - 3.0) * bd.Cone(3.0, 6.0, 3.0, align=hf.ALIGN_MIN)
        parts.append(part(bd.Pos(mx, my + y, mz + ESTOP_T - 16) * s, style.DARK, f"screw_gps_{i}"))
    parts.append(part(box(82, 60, 22.5, mx, params.mm(params.load()["sensors"]["gnss"]["antenna_pose"][1]), mz + ESTOP_T + 11.25), style.WHITE, "gnss_antenna"))
    ex, ey, e, ez = estop_box()
    parts.append(part(estop_plate(), "#6FA8DC", "plate_estop"))
    parts.append(part(box(e["wide"], e["wide"], e["box_high"], ex, ey, ez + e["box_high"] / 2), style.ESTOP_YELLOW, "estop_box"))
    parts.append(part(bd.Pos(ex, ey, ez + (e["box_high"] + e["high"]) / 2) * bd.Cylinder(20, e["high"] - e["box_high"]), style.ESTOP_RED, "estop"))
    s = bd.Cylinder(3.0, 16, align=hf.ALIGN_MIN) + bd.Pos(0, 0, 16 - 3.0) * bd.Cone(3.0, 6.0, 3.0, align=hf.ALIGN_MIN)
    parts.append(part(bd.Pos(mx, my + hf.MAST_Y + hf.RAIL / 2, ez - 16) * s, style.DARK, "screw_estop_0"))
    if later_part("rear_light"):
        parts += rear_light_parts(mx, my)
    for i, z in enumerate(MAST_CLIPS_Z):                        # nylon cable clips in the mast's left slot, for the E-stop's cable
        parts.append(part(box(12, 8, 10, mx, my + hf.MAST_Y + 4, z), style.WHITE, f"clip_mast_{i}"))
    return parts


def lights_and_imu(sens, z0, z1):
    """The headlights with their brackets, the IMU, and the stand-offs of the IMU and the Raspberry Pi."""
    parts = []
    for i, lp in enumerate(sens["lights"]["poses"] if later_part("headlights") else []):
        lamp = pose_loc(lp) * (bd.Rot(0, 90, 0) * bd.Cylinder(18, 30))
        parts.append(part(lamp, style.LIGHT, f"headlight_{i}"))
        x, y, z = (params.mm(v) for v in lp[:3])             # the light's own U bracket, one M5 into the front top cross rail
        u = box(20, 42, z - z1, x, y, (z1 + z) / 2) - box(22, 38, z - z1, x, y, (z1 + z) / 2 + 2) - bd.Pos(x, y, z1) * bd.Cylinder(2.75, 9)
        parts.append(part(u - lamp, style.ALU, f"headlight_bracket_{i}"))
        parts.append(part(bd.Pos(x, y, z1 + 2) * bd.Pos(0, 0, hf.WIDE_T) * button(LIGHT_SCREW), style.DARK, f"screw_light_{i}"))
        parts.append(part(bd.Pos(x, y, z1 + 2 + hf.WIDE_T / 2) * (bd.Cylinder(7.5, hf.WIDE_T) - bd.Cylinder(2.7, hf.WIDE_T)), style.METAL, f"washer_light_{i}"))
    imu = sens["imu"]["pose"]
    top = z0 + RAIL + hf.FLOOR_T
    parts.append(part(box(25.4, 22.9, 4.6, params.mm(imu[0]), params.mm(imu[1]), top + hf.IMU_UP + 2.3), style.ACCENT, "bno085"))
    for i, (x, y, up) in enumerate(hf.standoffs()):         # nylon, M2.5: their thread goes through the floor into a nylon nut
        parts.append(part(bd.Pos(x, y, top) * (bd.Pos(0, 0, up / 2) * bd.Cylinder(2.5, up) + bd.Pos(0, 0, -3) * bd.Cylinder(1.25, 6)), style.WHITE, f"standoff_{i}"))
        parts.append(part(bd.Pos(x, y, top - hf.FLOOR_T - 1) * (bd.Cylinder(2.9, 2) - bd.Cylinder(1.25, 2)), style.WHITE, f"nut_standoff_{i}"))
    return parts


def battery_holders(z0):
    """What holds the battery: two rail offcuts behind it, the front post ahead of it, two straps round it and under the floor."""
    parts = []
    for i, s in enumerate(hf.battery_stops()):
        parts.append(part(s, style.ALU, f"battery_stop_{i}"))
    for i, (x, y) in enumerate(hf.stop_screws()):
        at, w = bd.Pos(x, y, z0 + RAIL), hf.WIDE_T
        parts.append(part(at * bd.Pos(0, 0, -w / 2) * (bd.Cylinder(7.5, w) - bd.Cylinder(2.7, w)), style.METAL, f"washer_stop_{i}"))
        parts += sleeve_on_washer(f"stop_{i}", x, y, z0 + RAIL, hf.FLOOR_T, -1)
        parts.append(part(at * bd.Pos(0, 0, -w) * (bd.Cylinder(2.5, hf.STOP_SCREW, align=hf.ALIGN_MIN) + bd.Pos(0, 0, -1.375) * bd.Cylinder(4.75, 2.75)), style.DARK, f"screw_stop_{i}"))
    _, _, half, top = hf.battery()
    for i, x in enumerate(hf.STRAP_X):
        y, low = half + 5.5, z0 + RAIL - 2
        ring = box(20, 2 * y + 2, top + 2 - low, x, 0, (top + 2 + low) / 2) - box(22, 2 * y - 2, top - low - 2, x, 0, (top + low + 2) / 2)
        parts.append(part(ring, style.BLACK, f"battery_strap_{i}"))
    return parts


def sleeve_on_washer(name, x, y, z, long, up=1):
    """A metal sleeve through soft sheet `long` thick, standing on a thin washer on the rail. `z`: where the sheet begins; up = 1: the rail is below, -1: above."""
    (d, inner), (wide, hole, t, _) = hf.SLEEVE_M5, hf.SLEEVE_FOOT
    low, high = (z, z + t) if up > 0 else (z + long - t, z)
    return [part(bd.Pos(x, y, low + t / 2) * (bd.Cylinder(wide / 2, t) - bd.Cylinder(hole / 2, t)), style.METAL, f"washer_{name}_under"),
            part(bd.Pos(x, y, high + (long - t) / 2) * (bd.Cylinder(d / 2, long - t) - bd.Cylinder(inner / 2, long - t)), style.METAL, f"sleeve_{name}")]


def floor_and_tray_screws(floor_top):
    """The screws of the floor and the tray, with their wide washers; the sleeves in the soft sheets (all drawn since round 10, so the fit check sees them)."""
    parts = []

    def down(name, x, y, top_z, length):
        """An M5 button head put in from above on a wide washer; top_z is the face it stands on."""
        w = hf.WIDE_T
        parts.append(part(bd.Pos(x, y, top_z + w / 2) * (bd.Cylinder(7.5, w) - bd.Cylinder(2.7, w)), style.METAL, f"washer_{name}"))
        parts.append(part(bd.Pos(x, y, top_z + w) * (bd.Pos(0, 0, -length / 2) * bd.Cylinder(2.5, length) + bd.Pos(0, 0, 1.375) * bd.Cylinder(4.75, 2.75)), style.DARK, f"screw_{name}"))
    for i, (x, y, _) in enumerate(hf.floor_screws()):
        down(f"floor_{i}", x, y, floor_top, hf.FLOOR_SCREW)
        parts += sleeve_on_washer(f"floor_{i}", x, y, floor_top - hf.FLOOR_T, hf.FLOOR_T)
    for i, (x, y) in enumerate(hf.tray_screws()):
        down(f"tray_{i}", x, y, floor_top + hf.TRAY_T, hf.TRAY_SCREW)
        parts += sleeve_on_washer(f"tray_{i}", x, y, floor_top - hf.FLOOR_T, hf.TRAY_T + hf.FLOOR_T)          # through both soft sheets, down to the rail
    return parts


def deck_parts(floor, deck):
    """The bought parts on the deck. params/ still has the 3 mm deck of the first design: lift them onto the real floor and, at the rear, the tray."""
    parts = []
    for s in internals_shapes():
        on_tray = s.label not in hf.ON_FLOOR
        up = floor - deck + (hf.TRAY_T if on_tray else 0) + (ROBOCLAW_FEET if s.label == "roboclaw" else 0)
        parts.append(part(bd.Pos(0, 0, up) * s, s.color, s.label))
    return parts


def base_parts():
    p = params.load()
    b = p["body"]
    z0, z1, deck = params.mm(b["frame"]["z_min"]), params.mm(b["frame"]["z_max"]), params.mm(b["deck_z"])
    floor = z0 + RAIL + hf.FLOOR_T
    return [*bucket_parts(b), *mast_parts(b["mast"]), *lights_and_imu(p["sensors"], z0, z1), *switch_panel(), *battery_holders(z0),
            *floor_and_tray_screws(floor), *splash_covers().values(), *deck_parts(floor, deck)]


def cover():
    """DRAFT lid over the electronics, drawn see-through: 4 mm corrugated plastic, folded, open below. A fan outside the left wall blows in, air leaves by
    slots high in the right wall. Notches for cables, so it lifts off with everything wired. To take it off, bucket and rails in
    place: up 72, forward 30, out to the left (checks.py lid_off).
    """
    p = params.load()
    z = params.mm(p["body"]["frame"]["z_min"]) + RAIL + hf.FLOOR_T + hf.TRAY_T
    x0, x1, half, high = COVER
    s = box(x1 - x0, 2 * half, high, (x0 + x1) / 2, 0, z + high / 2) - box(x1 - x0 - 2 * LID_T, 2 * (half - LID_T), high, (x0 + x1) / 2, 0, z + high / 2 - LID_T)
    x, size, _, pitch = FAN
    zf = z + high - LID_T - 2 - size / 2
    s -= bd.Pos(x, half, zf) * bd.Rot(90, 0, 0) * bd.Cylinder(size / 2 - 1.5, 10)
    for a in (-1, 1):
        for b in (-1, 1):
            s -= bd.Pos(x + a * pitch / 2, half, zf + b * pitch / 2) * bd.Rot(90, 0, 0) * bd.Cylinder(2.2, 10)
    for i in range(4):                                       # air out: 8 slots of 40 x 5, as much area as the fan's hole is not needed
        for k in range(2):
            s -= box(40, 10, 5, x0 + 34 + 56 * i, -half, z + high - 14 - 12 * k)
    for y, wide in CABLE_NOTCHES:
        s -= box(10, wide, 36, x1, y, z)                     # 18 high, open below
    for y, wide, tall in REAR_NOTCHES:
        s -= box(10, wide, 2 * tall, x0, y, z)
    nx, nl, nh = LID_NOTCH
    s -= box(nl, 10, 2 * nh, nx, half, z)                    # low in the left wall, open below: the trunk to the Raspberry Pi
    s.color, s.label = bd.Color(style.BOXGREY, 0.25), "electronics_cover"
    return s


def cover_fan():
    x, size, deep, _ = FAN
    _, _, half, high = COVER
    z = params.mm(params.load()["body"]["frame"]["z_min"]) + RAIL + hf.FLOOR_T + hf.TRAY_T + high - LID_T - 2 - size / 2
    s = box(size, deep, size, x, half + deep / 2, z) - bd.Pos(x, half, z) * bd.Rot(90, 0, 0) * bd.Cylinder(size / 2 - 1.5, 90)
    return part(s, style.BLACK, "electronics_cover_fan")


def build_parts():
    """Every part that does not roll or swivel: label -> shape, and per screw the parts it may enter."""
    import drive_mount            # these two use base_parts() above
    import sensor_mounts

    _, parts, allowed = sensor_mounts.build()
    drive, into = drive_mount.build()
    parts.update(drive)
    allowed.update(into)
    parts.update({s.label: s for s in base_parts()})
    for i in range(len(GPS_SCREWS)):
        allowed[f"screw_gps_{i}"] = {"mast"}
    allowed["screw_estop_0"] = {"mast_estop"}
    for i in range(2):
        allowed[f"screw_light_{i}"] = {"top_cross_1"}
        for sy in (1, -1):
            allowed[f"screw_bucket_{i}_{sy}"] = {f"nut_bucket_{i}_{sy}"}
        for side in ("left", "right"):
            allowed[f"screw_angle_{i}_{side}"] = {f"top_rail_{side}"}
    for i in range(2):
        allowed[f"screw_blockstop_{i}"] = {f"nut_blockstop_{i}", "bucket"}          # the real wall is about 3 mm; the drawn one is the box's widest outside
    for i in range(3):
        allowed[f"screw_switch_{i}"] = {"lower_rail_right"}
    for i in range(8):
        allowed[f"standoff_{i}"] = {"floor_sheet", f"nut_standoff_{i}"}
    for i in range(2):
        allowed[f"screw_stop_{i}"] = {f"battery_stop_{i}"}
    rails = ("lower_cross_1", "lower_cross_0", "lower_cross_3", "lower_rail_left", "lower_rail_right")
    for i in range(len(hf.floor_screws())):
        allowed[f"screw_floor_{i}"] = set(rails)
    for i in range(len(hf.tray_screws())):
        allowed[f"screw_tray_{i}"] = {"lower_rail_left", "lower_rail_right", f"sleeve_tray_{i}"}
    for i in range(2):
        allowed[f"screw_rearlight_{i}"] = {"mast"}
    allowed = {k: v for k, v in allowed.items() if k in parts}      # the lights are not in the first build
    parts["electronics_cover"] = cover()
    parts["electronics_cover_fan"] = cover_fan()
    return parts, allowed


# The folders of the assembly tree, as Onshape shows them: folder -> how the names of its parts begin. First match wins.
GROUPS = {
    "5_small_hardware": ("screw_", "washer_", "nut_", "sleeve_", "shim_", "insert_", "spacer_", "ring_", "standoff_", "clip_"),
    "2_drive_and_casters": ("drive_plate", "motor_plate", "brake", "outer_plate", "pillow_", "gearmotor", "axle", "collar", "tie_rail", "caster_plate", "plate_antitip", "antitip_"),
    "3_electronics": ("tray", "battery", "pi5", "jetson", "roboclaw", "dcdc", "fuse", "estop_contactor", "electronics_cover", "bno", "relay_", "board_", "near_link", "bus_minus", "d1", "plate_switches", "main_switch", "panel_", "cover_", "light_switch"),
    "1_frame": ("lower_", "top_", "upright", "caster_rail", "mast", "br_low", "br_top", "br_up", "br_under", "br_foot", 
                "br_caster", "plate_mast", "tyre_guard", "floor", "bucket", "bumper"),
    "4_sensors_and_lights": ("",),
}


LIDS = ("electronics_cover", "cover_")       # the draft lid and the two splash covers: left off where the parts under them must be seen


def grouped(parts):
    """The parts sorted into GROUPS, as one compound per folder."""
    folders = {g: [] for g in GROUPS}
    for name, shape in parts.items():
        folders[next(g for g, starts in GROUPS.items() if name.startswith(starts))].append(shape)
    return [bd.Compound(children=folders[g], label=g) for g in sorted(folders) if folders[g]]


def build_body(lid=True):
    parts = build_parts()[0]
    if not lid:
        parts = {k: s for k, s in parts.items() if not k.startswith(LIDS)}
    return bd.Compound(children=grouped(parts), label="body")


@model
def body():
    """The body without screws and sleeves: this one becomes the sim mesh."""
    parts = [s for name, s in build_parts()[0].items() if not name.startswith(GROUPS["5_small_hardware"])]
    return bd.Compound(children=parts, label="body")


if __name__ == "__main__":
    body()
    print_switch_panel()
