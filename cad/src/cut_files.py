# /// script
# dependencies = ["pyyaml"]
# ///
"""DRAFT: the flat outlines to send to the water jet, one model per plate, in millimetres at true size (no kerf allowance).

They are sliced from the same solids as the assembly, so they cannot drift from it. Export: cad model export <id> x.dxf.
cut_coupon is the first thing to cut: it tells whether our machine's holes and edges come out at size.
"""
import build123d as bd
from cad import model  # pyright: ignore[reportAttributeAccessIssue] - this is the installed cad tool; pyright takes it for this repo's cad/ folder

import anti_tip
import drive_mount as d
import frame
import hybrid_frame as hf
import sensor_mounts as m


def outline(solid, origin, x_dir, z_dir, name):
    """The section of a plate through origin, laid flat with its corner at 0, 0."""
    plane = bd.Plane(origin=origin, x_dir=x_dir, z_dir=z_dir)
    faces = bd.section(solid, section_by=plane).faces()
    assert len(faces) == 1, (name, len(faces))
    flat = plane.location.inverse() * faces[0]
    low = flat.bounding_box().min
    flat = flat.moved(bd.Location((-low.X, -low.Y, -low.Z)))
    flat.label = name
    size = flat.bounding_box().size
    holes = len(flat.inner_wires())
    print(f"{name}: {size.X:.1f} x {size.Y:.1f} mm, {holes} cut-outs, {flat.area / 100:.1f} cm2")
    return flat


@model
def cut_l2_cheek():
    return outline(m.l2_cheek(1), (0, m.POST_Y + m.T / 2, 0), m.X, m.neg(m.Y), "cut_l2_cheek")


@model
def cut_l2_plate():
    p = m.poses()
    return outline(m.l2_plate(), m.add(p["l2_base"], p["l2_axis"], -0.2), m.Y, p["l2_axis"], "cut_l2_plate")


@model
def cut_camera_plate():
    return outline(m.camera_plate(), (m.PB + m.T / 2, 0, 0), m.Y, m.X, "cut_camera_plate")


@model
def cut_estop_plate():
    s = frame.estop_plate()
    return outline(s, s.center(), m.X, m.neg(m.Y), "cut_estop_plate")


@model
def cut_rear_light_plate():
    """Seen from behind the cart."""
    s = frame.rear_light_plate()
    return outline(s, (s.bounding_box().center().X, 0, 0), m.neg(m.Y), m.neg(m.X), "cut_rear_light_plate")


@model
def cut_gps_plate():
    p = frame.gps_plate()
    b = p.bounding_box()
    return outline(p, (b.center().X, 0, b.min.Z + 0.1), m.X, m.Z, "cut_gps_plate")


@model
def cut_foot_tee():
    return outline(m.foot_tee(), (m.PA - m.T / 2, 0, 0), m.Y, m.X, "cut_foot_tee")


@model
def cut_floor():
    return outline(hf.floor(), (0, 0, 205 + hf.FLOOR_T / 2), m.X, m.Z, "cut_floor")


@model
def cut_tray():
    return outline(hf.tray(), (0, 0, 205 + hf.FLOOR_T + hf.TRAY_T / 2), m.X, m.Z, "cut_tray")


@model
def cut_drive_plate():
    n = d.numbers()
    return outline(d.drive_plate(), (0, (n["plate_in"] + n["plate_out"]) / 2, 0), m.X, m.neg(m.Y), "cut_drive_plate")


@model
def cut_antitip_arm():
    """One arm of an anti-tip wheel, seen from outside on the left of the cart; turn the second one over."""
    n = anti_tip.numbers()
    return outline(anti_tip.arm(), (0, n["half"] + n["t"] / 2, 0), m.X, m.neg(m.Y), "cut_antitip_arm")


@model
def cut_antitip_web():
    """The plate behind an anti-tip arm, on the frame's front face, seen from the front; turn the second one over."""
    n = anti_tip.numbers()
    return outline(anti_tip.web(), ((n["web_x"][0] + n["web_x"][1]) / 2, 0, 0), m.Y, m.X, "cut_antitip_web")


@model
def cut_motor_plate():
    n = d.numbers()
    return outline(d.motor_plate(sunk=False), (0, n["face"] + n["thin"] / 2, 0), m.X, m.neg(m.Y), "cut_motor_plate")


@model
def cut_brake_plate():
    """Seen from the wheel's side on the left of the cart, like the other small plates. The countersinks are made by hand."""
    n = d.numbers()
    return outline(d.brake_plate(sunk=False), (0, n["brake_plate"] + n["thin"] / 2, 0), m.X, m.neg(m.Y), "cut_brake_plate")


@model
def cut_outer_plate():
    n = d.numbers()
    return outline(d.outer_plate(sunk=False), (0, n["outer_plate"] + n["thin"] / 2, 0), m.X, m.neg(m.Y), "cut_outer_plate")


@model
def cut_switch_panel():
    s = frame.switch_plate()
    return outline(s, (0, s.bounding_box().center().Y, 0), m.X, m.neg(m.Y), "cut_switch_panel")


@model
def cut_coupon():
    """110 x 40, with the real holes (M3, M4, M5) in 0.2 mm steps and one 20 mm notch that must slide over the rail."""
    s = m.ext(0, 110, 0, 40, 0, m.T)
    for i, hole in enumerate((3.2, 3.4, 3.6, 4.3, 4.5, 4.7)):
        s -= m.rod((9 + 9 * i, 30, -1), m.Z, 6, hole)
    for i, hole in enumerate((5.1, 5.3, 5.5, 5.8)):
        s -= m.rod((9 + 12 * i, 14, -1), m.Z, 6, hole)
    s -= m.ext(74, 94.3, 20, 41, -1, 6)
    return outline(s, (0, 0, m.T / 2), m.X, m.Z, "cut_coupon")


if __name__ == "__main__":
    cut_l2_cheek()
    cut_l2_plate()
    cut_camera_plate()
    cut_estop_plate()
    cut_rear_light_plate()
    cut_gps_plate()
    cut_foot_tee()
    cut_floor()
    cut_tray()
    cut_drive_plate()
    cut_antitip_arm()
    cut_antitip_web()
    cut_motor_plate()
    cut_brake_plate()
    cut_outer_plate()
    cut_switch_panel()
    cut_coupon()
