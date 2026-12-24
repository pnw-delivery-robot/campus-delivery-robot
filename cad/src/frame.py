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
from components import internals_shapes
from lib import params, style

RAIL = 20.0            # 2020 extrusion
BUCKET_WALL = 3.0
COVER = (-447.0, -211.0, 169.0, 95.0)  # electronics cover: x_min, x_max, half width, height above its tray
ESTOP, ESTOP_T = (68.0, 53.0, 91.5), 3.175     # Schneider XALK178: box 68 x 68, 91.5 deep with the button (maker); the box alone is our guess
TUBE = 31.75                           # the square tube the headlights stand on
ROBOCLAW_FEET = 6.0                    # nylon standoffs under the RoboClaw


def part(shape, colour, label):
    shape.color, shape.label = bd.Color(colour), label
    return shape


def box(sx, sy, sz, x=0.0, y=0.0, z=0.0):
    return bd.Pos(x, y, z) * bd.Box(sx, sy, sz)


def pose_loc(pose):
    x, y, z, roll, pitch, yaw = pose
    return bd.Location((params.mm(x), params.mm(y), params.mm(z)),
                       (math.degrees(roll), math.degrees(pitch), math.degrees(yaw)), bd.Extrinsic.XYZ)


def estop_plate():
    """Flat plate on the mast's left side. The box's own holes are drilled with the box as the guide: its maker's hole drawing was not found."""
    m = params.load()["body"]["mast"]
    mx, my, ez = params.mm(m["x"]), params.mm(m["y"]) + RAIL / 2, params.mm(m["z_max"]) - 120
    s = box(ESTOP[0], ESTOP_T, 110, mx - 10, my + ESTOP_T / 2, ez)
    s = bd.fillet(s.edges().filter_by(bd.Axis.Y), 5)
    for z in (-47.5, 47.5):
        s -= bd.Pos(mx, my, ez + z) * (bd.Rot(90, 0, 0) * bd.Cylinder(2.65, 20))
    return s


def base_parts():
    p = params.load()
    b, sens = p["body"], p["sensors"]
    F, K, M = b["frame"], b["bucket"], b["mast"]
    z0, z1, deck = params.mm(F["z_min"]), params.mm(F["z_max"]), params.mm(b["deck_z"])
    parts = []

    # ---- bucket ------------------------------------------------------------------------------
    kx0, kx1, ky = params.mm(K["x_min"]), params.mm(K["x_max"]), params.mm(K["y"])
    kz0, kz1 = params.mm(K["z_min"]), params.mm(K["z_max"])
    shell = box(kx1 - kx0, ky, kz1 - kz0, (kx0 + kx1) / 2, 0, (kz0 + kz1) / 2)
    hollow = box(kx1 - kx0 - 2 * BUCKET_WALL, ky - 2 * BUCKET_WALL, kz1 - kz0, (kx0 + kx1) / 2, 0, (kz0 + kz1) / 2 + BUCKET_WALL)
    shell -= hollow
    for i, x in enumerate(hf.numbers()["bucket_rails"]):     # four screws through its floor into the two rails under it
        for sy in (1, -1):
            at = bd.Pos(x, sy * 100, kz0)
            shell -= at * bd.Cylinder(2.75, 20)
            parts.append(part(at * bd.Pos(0, 0, BUCKET_WALL + 0.6) * (bd.Cylinder(7.5, 1.2) - bd.Cylinder(2.7, 1.2)), style.METAL, f"washer_bucket_{i}_{sy}"))
            parts.append(part(at * (bd.Pos(0, 0, BUCKET_WALL + 1.2 - 5) * bd.Cylinder(2.5, 10) + bd.Pos(0, 0, BUCKET_WALL + 1.2 + 1.375) * bd.Cylinder(4.75, 2.75)),
                              style.DARK, f"screw_bucket_{i}_{sy}"))
    parts.append(part(shell, style.BUCKET, "bucket"))

    # ---- rear mast: GPS antenna on a ground plate, E-stop button on its left side --------------------
    mx, my, mz = params.mm(M["x"]), params.mm(M["y"]), params.mm(M["z_max"])
    parts.append(part(bd.Pos(mx, my, mz + 1.5) * bd.Cylinder(55, 3), style.METAL, "gnss_ground_plate"))
    parts.append(part(box(82, 60, 22.5, mx, my, mz + 3 + 11.25), style.WHITE, "gnss_antenna"))
    ez = mz - 120
    side, (w, box_y, all_y) = my + RAIL / 2, ESTOP           # it faces left: facing back it would stick out past the longest allowed cart
    parts.append(part(estop_plate(), "#6FA8DC", "plate_estop"))
    parts.append(part(box(w, box_y, w, mx - 10, side + ESTOP_T + box_y / 2, ez), style.ESTOP_YELLOW, "estop_box"))
    parts.append(part(bd.Pos(mx - 10, side + ESTOP_T + (box_y + all_y) / 2, ez) * (bd.Rot(90, 0, 0) * bd.Cylinder(20, all_y - box_y)), style.ESTOP_RED, "estop"))
    for i, z in enumerate((-47.5, 47.5)):
        at = bd.Pos(mx, side + ESTOP_T, ez + z) * bd.Rot(-90, 0, 0)
        parts.append(part(at * (bd.Pos(0, 0, -4) * bd.Cylinder(2.5, 8) + bd.Pos(0, 0, 1.375) * bd.Cylinder(4.75, 2.75)), style.DARK, f"screw_estop_{i}"))

    # ---- headlights and IMU -------------------------------------------------------------------
    for i, lp in enumerate((sens.get("lights") or {}).get("poses", [])):
        lamp = pose_loc(lp) * (bd.Rot(0, 90, 0) * bd.Cylinder(18, 30))
        parts.append(part(lamp, style.LIGHT, f"headlight_{i}"))
        x, y, z = (params.mm(v) for v in lp[:3])             # the light's own U bracket, one M5 x 45 through it and the square tube
        u = box(20, 42, z - z1, x, y, (z1 + z) / 2) - box(22, 38, z - z1, x, y, (z1 + z) / 2 + 2) - bd.Pos(x, y, z1) * bd.Cylinder(2.75, 9)
        parts.append(part(u - lamp, style.ALU, f"headlight_bracket_{i}"))
        parts.append(part(bd.Pos(x, y, z1 + 2) * (bd.Pos(0, 0, -22.5) * bd.Cylinder(2.5, 45) + bd.Pos(0, 0, 1.375) * bd.Cylinder(4.75, 2.75)), style.DARK, f"screw_light_{i}"))
        parts.append(part(bd.Pos(x, y, z1 - TUBE - 2.5) * (bd.Cylinder(4.6, 5) - bd.Cylinder(2.45, 5)), style.DARK, f"nut_light_{i}"))
    imu = sens["imu"]["pose"]
    parts.append(part(box(25.4, 22.9, 4.6, params.mm(imu[0]), params.mm(imu[1]), params.mm(imu[2]) + z0 + RAIL + hf.FLOOR_T - deck), style.ACCENT, "bno085"))

    # ---- the parts on the deck. params/ still has the 3 mm deck of the first design: lift them onto the real floor
    # and, at the rear, the tray -----------------------------------------------------------------
    floor = z0 + RAIL + hf.FLOOR_T
    for s in internals_shapes():
        on_tray = s.label not in ("battery_20ah", "pi5")
        up = floor - deck + (hf.TRAY_T if on_tray else 0) + (ROBOCLAW_FEET if s.label == "roboclaw" else 0)
        parts.append(part(bd.Pos(0, 0, up) * s, s.color, s.label))
    return parts


def cover():
    """The lid over the electronics, drawn see-through. Not chosen, no vents or cable holes yet."""
    p = params.load()
    z = params.mm(p["body"]["frame"]["z_min"]) + RAIL + hf.FLOOR_T + hf.TRAY_T
    x0, x1, half, high = COVER
    s = box(x1 - x0, 2 * half, high, (x0 + x1) / 2, 0, z + high / 2) - box(x1 - x0 - 4, 2 * half - 4, high, (x0 + x1) / 2, 0, z + high / 2 - 2)
    s.color, s.label = bd.Color(style.BOXGREY, 0.25), "electronics_cover"
    return s


def build_parts():
    """Every part that does not roll or swivel: label -> shape, and per screw the parts it may enter."""
    import drive_mount            # these two use base_parts() above
    import sensor_mounts

    _, parts, allowed = sensor_mounts.build()
    drive, into = drive_mount.build()
    parts.update(drive)
    allowed.update(into)
    parts.update({s.label: s for s in base_parts()})
    for i in range(2):
        allowed[f"screw_estop_{i}"] = {"mast"}
        allowed[f"screw_light_{i}"] = {"foot_tube", f"nut_light_{i}"}
        for sy in (1, -1):
            allowed[f"screw_bucket_{i}_{sy}"] = {f"bucket_rail_{i}"}
    parts["electronics_cover"] = cover()
    return parts, allowed


# The folders of the assembly tree, as Onshape shows them: folder -> how the names of its parts begin. First match wins.
GROUPS = {
    "5_small_hardware": ("screw_", "washer_", "nut_", "sleeve_", "shim_", "insert_", "spacer_"),
    "2_drive_and_casters": ("drive_plate", "motor_plate", "pillow_", "gearmotor", "axle", "tie_rail", "caster_plate"),
    "3_electronics": ("tray", "battery", "pi5", "jetson", "roboclaw", "dcdc", "fuse", "estop_contactor", "electronics_cover", "bno"),
    "1_frame": ("lower_", "top_", "upright", "lidar_rail", "caster_rail", "mast", "br_low", "br_top", "br_up", "br_under", "br_foot", "br_lidar",
                "br_caster", "br_mast", "br_bucket", "floor", "bucket"),
    "4_sensors_and_lights": ("",),
}


def grouped(parts):
    """The parts sorted into GROUPS, as one compound per folder."""
    folders = {g: [] for g in GROUPS}
    for name, shape in parts.items():
        folders[next(g for g, starts in GROUPS.items() if name.startswith(starts))].append(shape)
    return [bd.Compound(children=folders[g], label=g) for g in sorted(folders) if folders[g]]


def build_body(lid=True):
    parts = build_parts()[0]
    if not lid:
        parts.pop("electronics_cover")
    return bd.Compound(children=grouped(parts), label="body")


@model
def body():
    """The body without screws and sleeves: this one becomes the sim mesh."""
    parts = [s for name, s in build_parts()[0].items() if not name.startswith(GROUPS["5_small_hardware"])]
    return bd.Compound(children=parts, label="body")


if __name__ == "__main__":
    body()
