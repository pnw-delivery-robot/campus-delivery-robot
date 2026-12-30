# /// script
# dependencies = ["pyyaml"]
# ///
"""DRAFT: the flat outlines of the plates, one model each, in millimetres at true size. For the lab's band saw and drill press (30 Dec 2026): straight edges, round
holes of sizes a drill, a step drill or a hole saw makes, 8 mm holes in the inside corners of notches. Two openings need a file: the main switch's slot and the
key slot in the outer plate. Outside corners are drawn round; filing them blunt is enough.

They are sliced from the same solids as the assembly, so they cannot drift from it. Export: cad model export <id> x.dxf.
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
    """Seen from the wheel's side on the left of the cart, like the other small plates. Six of its holes are tapped M4."""
    n = d.numbers()
    return outline(d.brake_plate(), (0, n["brake_plate"] + n["thin"] / 2, 0), m.X, m.neg(m.Y), "cut_brake_plate")


@model
def cut_outer_plate():
    n = d.numbers()
    return outline(d.outer_plate(sunk=False), (0, n["outer_plate"] + n["thin"] / 2, 0), m.X, m.neg(m.Y), "cut_outer_plate")


@model
def cut_switch_panel():
    s = frame.switch_plate()
    return outline(s, (0, s.bounding_box().center().Y, 0), m.X, m.neg(m.Y), "cut_switch_panel")


if __name__ == "__main__":
    cut_l2_cheek()
    cut_l2_plate()
    cut_estop_plate()
    cut_rear_light_plate()
    cut_gps_plate()
    cut_floor()
    cut_tray()
    cut_drive_plate()
    cut_antitip_arm()
    cut_antitip_web()
    cut_motor_plate()
    cut_brake_plate()
    cut_outer_plate()
    cut_switch_panel()
