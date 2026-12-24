# /// script
# dependencies = ["pyyaml"]
# ///
"""The body of the bare-bones cart (decision D-013), in base_link: X forward, Y left, Z up, origin on the
ground under the middle of the drive axle. Millimetres.

An open 2020-extrusion frame, a deck plate, a bucket strapped on the top rails, a rear mast for the GPS antenna
and the E-stop, the sensors where params/cart.yaml puts them, the two gearmotors on the drive axle and the
bought parts on the deck (params/components.yaml). Everything is a plain box or cylinder at its real outer
size: enough to see what fits and what Adrian has to design mounts for. Nothing here is a finished part.
"""
import math

import build123d as bd
from cad import model

from components import internals_shapes, load as load_components
from lib import params, style

RAIL = 20.0            # 2020 extrusion
BUCKET_WALL = 3.0
BOX = (-452.0, -208.0, 176.0, 95.0)   # electronics box: x_min, x_max, half width, height above the deck


def part(shape, colour, label):
    shape.color, shape.label = bd.Color(colour), label
    return shape


def box(sx, sy, sz, x=0.0, y=0.0, z=0.0):
    return bd.Pos(x, y, z) * bd.Box(sx, sy, sz)


def pose_loc(pose):
    x, y, z, roll, pitch, yaw = pose
    return bd.Location((params.mm(x), params.mm(y), params.mm(z)),
                       (math.degrees(roll), math.degrees(pitch), math.degrees(yaw)), bd.Extrinsic.XYZ)


def build_body():
    p = params.load()
    b, sens = p["body"], p["sensors"]
    F, K, M = b["frame"], b["bucket"], b["mast"]
    x0, x1, half = params.mm(F["x_min"]), params.mm(F["x_max"]), params.mm(F["y"]) / 2
    z0, z1, deck = params.mm(F["z_min"]), params.mm(F["z_max"]), params.mm(b["deck_z"])
    ux = [params.mm(v) for v in b["uprights_x"]]
    side_y = half - RAIL / 2
    parts = []

    # ---- frame: lower rails, uprights, top rails ---------------------------------------------
    for sy, name in ((1, "left"), (-1, "right")):
        parts.append(part(box(x1 - x0, RAIL, RAIL, (x0 + x1) / 2, sy * side_y, z0 + RAIL / 2), style.ALU, f"lower_rail_{name}"))
        top_len = ux[1] + RAIL / 2 - x0
        parts.append(part(box(top_len, RAIL, RAIL, x0 + top_len / 2, sy * side_y, z1 - RAIL / 2), style.ALU, f"top_rail_{name}"))
        for i, x in enumerate(ux):
            parts.append(part(box(RAIL, RAIL, z1 - z0 - 2 * RAIL, x, sy * side_y, (z0 + z1) / 2), style.ALU, f"upright_{i}_{name}"))
    for i, x in enumerate((x0 + RAIL / 2, ux[1], x1 - RAIL / 2)):
        parts.append(part(box(RAIL, 2 * half - 2 * RAIL, RAIL, x, 0, z0 + RAIL / 2), style.ALU, f"lower_cross_{i}"))
    for i, x in enumerate(ux):
        parts.append(part(box(RAIL, 2 * half - 2 * RAIL, RAIL, x, 0, z1 - RAIL / 2), style.ALU, f"top_cross_{i}"))
    parts.append(part(box(x1 - x0, 2 * half, deck - z0 - RAIL, (x0 + x1) / 2, 0, (z0 + RAIL + deck) / 2), style.METAL, "deck_plate"))

    # ---- bucket ------------------------------------------------------------------------------
    kx0, kx1, ky = params.mm(K["x_min"]), params.mm(K["x_max"]), params.mm(K["y"])
    kz0, kz1 = params.mm(K["z_min"]), params.mm(K["z_max"])
    shell = box(kx1 - kx0, ky, kz1 - kz0, (kx0 + kx1) / 2, 0, (kz0 + kz1) / 2)
    hollow = box(kx1 - kx0 - 2 * BUCKET_WALL, ky - 2 * BUCKET_WALL, kz1 - kz0, (kx0 + kx1) / 2, 0, (kz0 + kz1) / 2 + BUCKET_WALL)
    parts.append(part(shell - hollow, style.BUCKET, "bucket"))

    # ---- rear mast: GPS antenna on a ground plate, E-stop button facing back --------------------
    mx, my, mz = params.mm(M["x"]), params.mm(M["y"]), params.mm(M["z_max"])
    parts.append(part(box(RAIL, RAIL, mz - z1, mx, my, (mz + z1) / 2), style.ALU, "mast"))
    parts.append(part(bd.Pos(mx, my, mz + 1.5) * bd.Cylinder(55, 3), style.METAL, "gnss_ground_plate"))
    parts.append(part(box(82, 60, 22.5, mx, my, mz + 3 + 11.25), style.WHITE, "gnss_antenna"))
    ez = mz - 120
    parts.append(part(bd.Pos(mx - RAIL / 2 - 1.5, my, ez) * (bd.Rot(0, 90, 0) * bd.Cylinder(28, 3)), style.ESTOP_YELLOW, "estop_collar"))
    parts.append(part(bd.Pos(mx - RAIL / 2 - 11, my, ez) * (bd.Rot(0, 90, 0) * bd.Cylinder(20, 16)), style.ESTOP_RED, "estop"))

    # ---- sensors -----------------------------------------------------------------------------
    lid = sens["lidar"]
    lr, lh = params.mm(lid["size"][0]) / 2, params.mm(lid["size"][2])
    lx, lz = params.mm(lid["pose"][0]), params.mm(lid["pose"][2])
    parts.append(part(box(50, 50, lz - lh / 2 - deck, lx, 0, (deck + lz - lh / 2) / 2), style.DARK, "lidar_riser"))
    lidar = bd.Pos(lx, 0, lz - lh / 2) * bd.Cylinder(lr, lh, align=(bd.Align.CENTER,) * 2 + (bd.Align.MIN,))
    parts.append(part(lidar, style.LENS, "rplidar_c1"))
    cam = sens["camera"]
    cx, cz = params.mm(cam["pose"][0]), params.mm(cam["pose"][2])
    cw, ch, cd = (params.mm(v) for v in cam["size"])     # 91 wide, 28 high, 17.5 deep
    parts.append(part(box(RAIL, RAIL, cz - ch / 2 - z1, ux[1], 0, (z1 + cz - ch / 2) / 2), style.ALU, "camera_post"))
    parts.append(part(box(cx - cd - ux[1], 30, 4, (ux[1] + cx - cd) / 2, 0, cz - ch / 2 - 2), style.ALU, "camera_bracket"))
    parts.append(part(box(cd, cw, ch, cx - cd / 2, 0, cz), style.LENS, "oak_d_lite"))
    l3 = sens.get("lidar3d")
    if l3:   # PROPOSED forward 3D LiDAR (issue #23): the camera's post carried on up, the unit tilted forward on top
        x3, z3 = params.mm(l3["pose"][0]), params.mm(l3["pose"][2])
        s3 = [params.mm(v) for v in l3["size"]]
        parts.append(part(box(RAIL, RAIL, z3 - 30 - (cz - ch / 2), ux[1], 0, (z3 - 30 + cz - ch / 2) / 2), style.ALU, "lidar3d_post"))
        parts.append(part(box(x3 - ux[1] + 10, 40, 4, (ux[1] + x3) / 2, 0, z3 - 30 - 2), style.ALU, "lidar3d_bracket"))
        parts.append(part(pose_loc(l3["pose"]) * bd.Box(*s3), style.DARK, "lidar3d_unitree_l2"))
    tsx, tsy, tsz = (params.mm(v) for v in sens["tof"]["size"])
    for i, pose in enumerate(sens["tof"]["poses"]):
        parts.append(part(pose_loc(pose) * bd.Box(tsz, tsy, tsx), style.DARK, f"vl53l1x_{i}"))
        ty = params.mm(pose[1])
        parts.append(part(box(4, 20, params.mm(pose[2]) + 12 - z0 - RAIL, x1 - 2, ty, (z0 + RAIL + params.mm(pose[2]) + 12) / 2), style.ALU, f"tof_bracket_{i}"))
    for i, lp in enumerate((sens.get("lights") or {}).get("poses", [])):
        lamp = pose_loc(lp) * (bd.Rot(0, 90, 0) * bd.Cylinder(18, 30))
        parts.append(part(lamp, style.LIGHT, f"headlight_{i}"))
        parts.append(part(box(8, 20, params.mm(lp[2]) - 18 - z1, params.mm(lp[0]), params.mm(lp[1]), (z1 + params.mm(lp[2]) - 18) / 2), style.ALU, f"headlight_post_{i}"))
    imu = sens["imu"]["pose"]
    parts.append(part(box(25.4, 22.9, 4.6, params.mm(imu[0]), params.mm(imu[1]), params.mm(imu[2])), style.ACCENT, "bno085"))

    # ---- drive: per wheel, a bracket with two walls under the lower rail, a pillow block on the outside of each wall
    # and the gearmotor's face against the inside of the inner wall. The motor's own shaft runs through both blocks into
    # the wheel. Provisional: params/components.yaml drive_axle; no block is chosen and the bracket is a placeholder
    # without its screw holes.
    comp = load_components()
    motors, blocks, axle = comp["power"]["motors"], comp["power"]["pillow_blocks"], comp["drive_axle"]
    r = params.mm(p["wheel"]["radius"])
    motor_len, motor_d, _ = motors["size"]
    shaft_len, shaft_d = motors["shaft"]["length"], motors["shaft"]["diameter"]
    bx, by, bz = blocks["size"]
    br, wall = axle["bracket"], axle["bracket"]["wall"]
    tyre_in = params.mm(p["drivetrain"]["track_width"] - p["wheel"]["width"]) / 2
    outer = tyre_in - axle["block_to_tyre"] - by / 2      # the middles of the two blocks, from the cart's centre line
    inner = outer - axle["block_spacing"]
    face = inner - by / 2 - wall                          # the motor's face
    end = outer - by / 2                                  # the outside of the outer wall
    low = r - 30                                          # the bracket's lowest point, above the ground
    for sy, name in ((1, "left"), (-1, "right")):
        def along_axle(diameter, length, y):
            return bd.Pos(0, sy * y, r) * (bd.Rot(90, 0, 0) * bd.Cylinder(diameter / 2, length))
        bracket = box(br["top_length"], end - face, wall, 0, sy * (face + end) / 2, z0 - wall / 2)
        for y, hole in ((face + wall / 2, br["inner_hole"]), (end - wall / 2, br["outer_hole"])):
            bracket += box(br["width"], wall, z0 - low, 0, sy * y, (z0 + low) / 2) - along_axle(hole, 2 * wall, y)
        parts.append(part(bracket, style.ALU, f"drive_bracket_{name}"))
        for y, where in ((inner, "inner"), (outer, "outer")):
            pillow = box(bx, by, bz, 0, sy * y, r) - along_axle(blocks["bore"], 2 * by, y)
            parts.append(part(pillow, style.METAL, f"pillow_block_{where}_{name}"))
        parts.append(part(along_axle(motor_d, motor_len, face - motor_len / 2), style.MOTOR, f"gearmotor_{name}"))
        parts.append(part(along_axle(shaft_d, shaft_len, face + shaft_len / 2), style.METAL, f"axle_{name}"))

    # ---- electronics box (open top here; the real one has a lid) and the parts on the deck -----------
    bx0, bx1, bh, bz = BOX
    outer = box(bx1 - bx0, 2 * bh, bz, (bx0 + bx1) / 2, 0, deck + bz / 2)
    inner_box = box(bx1 - bx0 - 4, 2 * bh - 4, bz, (bx0 + bx1) / 2, 0, deck + bz / 2 + 2)
    parts.append(part(outer - inner_box, style.BOXGREY, "electronics_box"))
    parts += internals_shapes()
    return bd.Compound(children=parts, label="body")


@model
def body():
    return build_body()


if __name__ == "__main__":
    body()
