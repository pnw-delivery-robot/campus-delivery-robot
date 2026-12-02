# /// script
# dependencies = ["pyyaml"]
# ///
"""The cart body in base_link's frame: origin on the ground under the body centre, X forward,
Z up, millimetres. Everything that does not move with the suspension: tray, upper body, visor,
rim, cargo tub, lid, sensors, lights, E-stop, charging contacts and the antenna flag.

Structure sizes come from params/cart.yaml (body.tray, body.upper, body.lid, cargo, sensors).
Styling numbers (fillets, the visor's slant, light positions) are the constants below.
"""
import math

import build123d as bd
from bd_materials import plastics
from cad import model

from lib import params, style

TRAY_FILLET = 30.0
UPPER_FILLET = 45.0
LID_FILLET = 50.0
LID_CROWN = 26.0          # rounding of the lid's top edges: the "pillow"
BUMPER_CHAMFER = 32.0
RIM_HEIGHT = 70.0         # black band at the top of the upper body
VISOR_BOTTOM = 365.0      # the black face starts this high (mm above ground)
VISOR_SLANT = (190.0, 120.0)  # visor side edge runs from x=190 at the bottom to x=120 at the top
TUB_WALL = 3.0


def asa(shape, colour, label):
    shape.material = plastics.asa()
    shape.color = colour
    shape.label = label
    return shape


def box(sx, sy, sz, x=0.0, y=0.0, z=0.0):
    return bd.Pos(x, y, z) * bd.Box(sx, sy, sz)


def disc(r, t, x, y, z, axis="x"):
    rot = {"x": bd.Rot(0, 90, 0), "y": bd.Rot(90, 0, 0), "z": bd.Rot(0, 0, 0)}[axis]
    return bd.Pos(x, y, z) * (rot * bd.Cylinder(r, t))


def pose_loc(pose):
    x, y, z, roll, pitch, yaw = pose
    return bd.Location((params.mm(x), params.mm(y), params.mm(z)),
                       (math.degrees(roll), math.degrees(pitch), math.degrees(yaw)), bd.Extrinsic.XYZ)


def build_body(lid_open_deg: float = 0.0):
    p = params.load()
    b, cargo, sens = p["body"], p["cargo"], p["sensors"]
    T, U, L = b["tray"], b["upper"], b["lid"]
    tx, ty = params.mm(T["x"]), params.mm(T["y"])
    t0, t1 = params.mm(T["z_min"]), params.mm(T["z_max"])
    ux, uy = params.mm(U["x"]), params.mm(U["y"])
    u0, u1 = params.mm(U["z_min"]), params.mm(U["z_max"])
    lx, ly, l1 = params.mm(L["x"]), params.mm(L["y"]), params.mm(L["z_max"])
    cx, cy = params.mm(cargo["size"]["x"]), params.mm(cargo["size"]["y"])
    parts = []

    # ---- tray: black lower body with bumper chamfers, LiDAR notch, sensor ports -------------
    # side profile with bumper chamfers front and rear, extruded across, then corners rounded
    c = BUMPER_CHAMFER
    profile = bd.Polygon((-tx / 2 + c, t0), (tx / 2 - c, t0), (tx / 2, t0 + c), (tx / 2, t1),
                         (-tx / 2, t1), (-tx / 2, t0 + c), align=None)
    tray = bd.extrude(bd.Plane.XZ * profile, amount=ty / 2, both=True)
    tray = bd.fillet(tray.edges().filter_by(bd.Axis.Z), TRAY_FILLET)
    lid_pose = sens["lidar"]["pose"]
    lr = params.mm(sens["lidar"]["size"][0]) / 2
    lh = params.mm(sens["lidar"]["size"][2])
    lzc = params.mm(lid_pose[2])
    tray = tray - box(2 * (tx / 2 - params.mm(lid_pose[0]) + lr + 12), 2 * lr + 30, lh + 22,
                      x=tx / 2, z=lzc)
    for i, us in enumerate(sens["ultrasonic"]["poses"]):
        tray = tray - (pose_loc(us) * (bd.Rot(0, 90, 0) * bd.Cylinder(15, 30)))
    parts.append(asa(tray, style.BLACK, "tray"))

    # ---- upper body: grey band, black visor and rim, cargo opening ---------------------------
    shell = box(ux, uy, u1 - u0, z=(u0 + u1) / 2)
    shell = bd.fillet(shell.edges().filter_by(bd.Axis.Z), UPPER_FILLET)
    opening = box(cx + 2 * TUB_WALL, cy + 2 * TUB_WALL, u1 - u0 + 2, z=(u0 + u1) / 2 + 10)
    shell = shell - opening
    rim_slab = box(ux + 20, uy + 20, RIM_HEIGHT, z=u1 - RIM_HEIGHT / 2)
    (s0, s1) = VISOR_SLANT
    wedge = bd.extrude(bd.Plane.XZ * bd.Polygon((s0, VISOR_BOTTOM), (ux, VISOR_BOTTOM), (ux, u1 + 5),
                                                (s1, u1 + 5), align=None), amount=uy + 40, both=True)
    black_top = (shell & rim_slab) + (shell & wedge)
    grey = shell - rim_slab - wedge
    parts.append(asa(grey, style.GREY, "band"))
    parts.append(asa(black_top, style.BLACK, "visor_rim"))

    # ---- cargo tub (PP liner, removable) ---------------------------------------------------
    tub_h = u1 - u0 - 10
    tub = box(cx + 2 * TUB_WALL, cy + 2 * TUB_WALL, tub_h, z=u1 - tub_h / 2)
    tub = bd.fillet(tub.edges().filter_by(bd.Axis.Z), 22)
    tub = tub - box(cx, cy, tub_h, z=u1 - tub_h / 2 + TUB_WALL)
    tub.material = plastics.pp()
    tub.color, tub.label = style.TUB, "cargo_tub"
    parts.append(tub)

    # ---- face: eyes, camera, light bar -------------------------------------------------------
    fx = ux / 2
    cam = sens["camera"]
    cam_w, cam_d, cam_h = (params.mm(v) for v in (cam["size"][1], cam["size"][2], cam["size"][0]))
    cz = params.mm(cam["pose"][2])
    oak = box(cam_d, cam_h if False else params.mm(cam["size"][0]), params.mm(cam["size"][1]),
              x=fx + 2 - cam_d / 2, z=cz)
    oak.color, oak.label = style.LENS, "oak_d_lite"
    parts.append(oak)
    for i, yy in enumerate((-37.5, 0.0, 37.5)):      # stereo pair 75 mm apart, colour camera centred
        lens = disc(6.5 if yy else 5.0, 1.5, fx + 2.6, yy, cz)
        lens.color, lens.label = style.DARK, f"lens_{i}"
        parts.append(lens)
    for side in (+1, -1):
        eye = disc(17, 2.5, fx + 1.0, side * 128, cz)
        eye.color, eye.label = style.EYE_RED, f"eye_{'left' if side > 0 else 'right'}"
        glint = disc(5.5, 0.8, fx + 2.4, side * 128 + 6, cz + 6)
        glint.color, glint.label = style.GLINT, f"eye_glint_{'left' if side > 0 else 'right'}"
        parts += [eye, glint]
    bar = box(2.0, 240, 7, x=fx + 0.6, z=VISOR_BOTTOM + 9)
    bar.color, bar.label = style.LIGHT, "face_light_bar"
    parts.append(bar)

    # ---- tray lights, status LEDs, ultrasonic probes, rear details ---------------------------
    for side in (+1, -1):
        head = box(2.0, 56, 7, x=tx / 2 + 0.5, y=side * 118, z=t1 - 22)
        head.color, head.label = style.LIGHT, f"headlight_{'left' if side > 0 else 'right'}"
        tail = box(2.0, 70, 9, x=-ux / 2 - 0.5, y=side * 120, z=u1 - RIM_HEIGHT / 2)
        tail.color, tail.label = style.TAIL, f"taillight_{'left' if side > 0 else 'right'}"
        pad = box(3.0, 26, 12, x=-tx / 2 - 1, y=side * 55, z=t0 + 48)
        pad.color, pad.label = style.COPPER, f"charge_contact_{'left' if side > 0 else 'right'}"
        parts += [head, tail, pad]
    for i, yy in enumerate((-18.0, 0.0, 18.0)):
        led = disc(3.0, 1.2, tx / 2 + 0.4, yy, t1 - 22)
        led.color, led.label = style.ACCENT, f"status_led_{i}"
        parts.append(led)
    pr = params.mm(sens["ultrasonic"]["probe_diameter"]) / 2
    for i, us in enumerate(sens["ultrasonic"]["poses"]):
        probe = pose_loc(us) * (bd.Pos(-6, 0, 0) * (bd.Rot(0, 90, 0) * bd.Cylinder(pr, 20)))
        probe.color, probe.label = style.METAL, f"ultrasonic_{i}"
        ring = pose_loc(us) * (bd.Pos(4.5, 0, 0) * (bd.Rot(0, 90, 0) * (bd.Cylinder(pr + 4, 1) - bd.Cylinder(pr + 1, 1))))
        ring.color, ring.label = style.ACCENT, f"ultrasonic_ring_{i}"
        parts += [probe, ring]

    # ---- LiDAR and ToF sensors --------------------------------------------------------------
    lidar = bd.Pos(params.mm(lid_pose[0]), 0, lzc - lh / 2) * bd.Cylinder(lr, lh, align=(bd.Align.CENTER,) * 2 + (bd.Align.MIN,))
    lidar = lidar - bd.Pos(params.mm(lid_pose[0]), 0, lzc - 4) * (bd.Cylinder(lr + 1, 9) - bd.Cylinder(lr - 2.5, 9))
    lidar.color, lidar.label = style.LENS, "rplidar_c1"
    parts.append(lidar)
    tsx, tsy, tsz = (params.mm(v) for v in sens["tof"]["size"])
    for i, pose in enumerate(sens["tof"]["poses"]):
        tof = pose_loc(pose) * bd.Box(tsz, tsy, tsx)
        tof.color, tof.label = style.DARK, f"vl53l1x_{i}"
        parts.append(tof)

    # ---- E-stop on the rear face, antenna flag on the left side ------------------------------
    es = disc(20, 16, -ux / 2 - 8, -118, u0 + 95)
    es.color, es.label = style.ESTOP_RED, "estop"
    collar = disc(28, 3, -ux / 2 - 1.5, -118, u0 + 95)
    collar.color, collar.label = style.ESTOP_YELLOW, "estop_collar"
    clip = box(24, 16, 30, x=-ux / 2 + 70, y=uy / 2 + 8, z=u1 - 40)
    clip.color, clip.label = style.BLACK, "flag_clip"
    mast = bd.Pos(-ux / 2 + 70, uy / 2 + 12, u1 - 50) * bd.Cylinder(4, 330, align=(bd.Align.CENTER,) * 2 + (bd.Align.MIN,))
    mast.color, mast.label = style.BLACK, "flag_mast"
    tip = bd.Pos(-ux / 2 + 70, uy / 2 + 12, u1 + 280) * bd.Cylinder(5.5, 26, align=(bd.Align.CENTER,) * 2 + (bd.Align.MIN,))
    tip.color, tip.label = style.ACCENT, "flag_tip"
    parts += [es, collar, clip, mast, tip]

    # ---- lid: white pillow, hinged at the rear top edge ---------------------------------------
    lid = box(lx, ly, l1 - u1, z=(u1 + l1) / 2)
    lid = bd.fillet(lid.edges().filter_by(bd.Axis.Z), LID_FILLET)
    lid = bd.fillet(lid.edges().group_by(bd.Axis.Z)[-1], LID_CROWN)
    lid = lid - box(22, 170, 15, x=lx / 2, z=u1 + 24)              # front handle recess
    lid = asa(lid, style.WHITE, "lid")
    handle = box(4, 168, 13, x=lx / 2 - 9, z=u1 + 24)
    handle.color, handle.label = style.DARK, "lid_handle"
    lid_parts = [lid, handle]
    for side in (+1, -1):
        hinge = disc(7, 40, -lx / 2 + 4, side * 140, u1 + 2, axis="y")
        hinge.color, hinge.label = style.DARK, f"hinge_{'left' if side > 0 else 'right'}"
        parts.append(hinge)
    if lid_open_deg:
        hinge_axis = bd.Axis((-lx / 2 + 4, 0, u1 + 2), (0, 1, 0))
        lid_parts = [s.rotate(hinge_axis, -lid_open_deg) for s in lid_parts]
        lid_parts[0].label, lid_parts[1].label = "lid", "lid_handle"
        lid_parts[0].color, lid_parts[1].color = style.WHITE, style.DARK
    parts += lid_parts
    return bd.Compound(children=parts, label="body")


@model
def body():
    return build_body()


if __name__ == "__main__":
    body()
