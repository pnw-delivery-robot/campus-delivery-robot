# /// script
# dependencies = ["pyyaml"]
# ///
"""What holds the two goBILDA 5204 motors, the drive wheels and the two casters to the frame. PROVISIONAL (D-031).

Per side one flat 1/4 in plate stands on the inside of the lower rail. The motor's front end passes through it and hangs on a
thin plate on its outside. Four long M4 screws hold that plate, the inner pillow block and the outer one, which sits inside
the hollow wheel, right beside the hub. Two pieces of rail (the ties) join the left and right plates, so the push of the
ground does not twist the side rails. The numbers
are params/components.yaml drive_axle. Drawn for the left side and mirrored. Millimetres, base_link.
"""
import build123d as bd
from cad import model

import hybrid_frame as hf
from components import load as load_components
from lib import params, style

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
PLATE_COL = "#6FA8DC"
RAIL_SCREWS = (-98.0, -83.5, 0.0, 22.0, 44.0)      # along the lower rail
RAIL_SCREW = 14.0                                  # M5: through a wedge washer and the plate, 5.85 mm into the rail
TIE_X, TIE_Z = (-42.0, 42.0), 130.0
MOTOR_SCREWS = [(8.0, 8.0), (8.0, -8.0), (-8.0, -8.0), (-8.0, 8.0)]     # M4, 10 mm deep: goBILDA's drawing and CAD file
MOTOR_HOLE = 36.6                                  # the gearbox is 36.0 across for its first 17 mm
CASTER_PLATE = (63.5, 92.1, 4.0)                   # Zoro 406P71: 2-1/2 x 3-5/8 x 5/32 in


def numbers():
    p, c = params.load(), load_components()
    motors, block, axle = c["power"]["motors"], c["power"]["pillow_blocks"], c["drive_axle"]
    n = {"r": params.mm(p["wheel"]["radius"]), "t": block["size"][1], "size": block["size"], "bore": block["bore"],
         "half": block["hole_pattern"] / 2, "motor": motors["size"], "shaft": motors["shaft"], "plate_t": axle["plate"],
         "thin": axle["motor_plate"], "gap": axle["motor_spacer"], "spacer": axle["block_spacer"], "screw": axle["screw"], "collar": [axle["collar"][k] for k in ("diameter", "length", "boss_diameter", "boss")],
         "rail_z": params.mm(p["body"]["frame"]["z_min"]) + 10,
         "pin": (params.mm(p["caster"]["pin_x"]), params.mm(p["caster"]["pin_y"]))}
    n["plate_out"] = params.mm(p["body"]["frame"]["y"]) / 2 - hf.RAIL          # the plate's outside = the rail's inside
    n["plate_in"] = n["plate_out"] - n["plate_t"]
    n["face"] = n["plate_out"]                                                 # the motor's face, against its thin plate
    n["inner"] = n["face"] + n["thin"] + n["gap"]                              # the inner block's inner side
    n["outer"] = n["inner"] + n["t"] + n["spacer"]                             # the outer block's inner side
    return n


def drive_plate():
    """One side's plate. Its top slips past the cross rail behind the axle; both sides are cut from the same file."""
    n = numbers()
    a, b, r = n["plate_in"], n["plate_out"], n["r"]
    outline = [(-55, r - 24), (55, r - 24), (55, 203), (-16, 203), (-16, 182), (-73, 182), (-73, 203), (-108, 203), (-108, 176), (-55, 136)]     # the notch clears a bracket with 30 mm legs
    s = bd.Pos(0, b, 0) * bd.extrude(bd.Plane.XZ * bd.Polygon(*outline, align=None), n["plate_t"], dir=(0, -1, 0))
    s = bd.fillet([e for e in s.edges().filter_by(bd.Axis.Y)], 4)
    cuts = [((x, n["rail_z"]), 5.3) for x in RAIL_SCREWS] + [((x, TIE_Z), 5.3) for x in TIE_X] + [((0, r), MOTOR_HOLE)]
    cuts += [((sx * n["half"], r + sz * n["half"]), 4.5) for sx in (1, -1) for sz in (1, -1)]
    for (x, z), d in cuts:
        s -= hf.rod((x, a - 1, z), Y, b - a + 2, d)
    return s


def motor_plate():
    """Thin plate on the motor's face. Its outer holes are 5 mm for M4 screws, so the two bearings, not the screws,
    decide where the motor sits.
    """
    n = numbers()
    y0, r = n["face"], n["r"]
    e = n["half"] + 6
    s = hf.ext(-e, e, y0, y0 + n["thin"], r - e, r + e)
    s = bd.fillet(s.edges().filter_by(bd.Axis.Y), 5)
    s -= hf.rod((0, y0 - 1, r), Y, 6, 14.0)
    for x, z in MOTOR_SCREWS:
        s -= hf.rod((x, y0 - 1, r + z), Y, 6, 4.4)
    for sx in (1, -1):
        for sz in (1, -1):
            s -= hf.rod((sx * n["half"], y0 - 1, r + sz * n["half"]), Y, 6, 5.0)
    return s


def block(y0):
    n = numbers()
    sx, t, sz = n["size"]
    s = hf.ext(-sx / 2, sx / 2, y0, y0 + t, n["r"] - sz / 2, n["r"] + sz / 2)
    s = bd.fillet(s.edges().filter_by(bd.Axis.Y), 4) - hf.rod((0, y0 - 1, n["r"]), Y, t + 2, n["bore"])
    for x in (1, -1):
        for z in (1, -1):
            s -= hf.rod((x * n["half"], y0 - 1, n["r"] + z * n["half"]), Y, t + 2, 4.05)      # goBILDA: 4.0
    return s


def tube(start, length, d_out, d_in):
    return hf.rod(start, Y, length, d_out) - hf.rod(start, Y, length, d_in)


def one_side():
    """name -> (shape, colour, names it may enter) for the left side."""
    n = numbers()
    r, h, out = n["r"], n["half"], {}
    out["drive_plate"] = (drive_plate(), PLATE_COL, ())
    out["motor_plate"] = (motor_plate(), PLATE_COL, ())
    out["pillow_block_outer"] = (block(n["outer"]), style.METAL, ())
    out["pillow_block_inner"] = (block(n["inner"]), style.METAL, ())
    length, d, _ = n["motor"]
    body = hf.rod((0, n["face"], r), (0, -1, 0), 17, 36.0) + hf.rod((0, n["face"] - 17, r), (0, -1, 0), length - 17, d)
    out["gearmotor"] = (body, style.MOTOR, ())
    out["axle"] = (hf.rod((0, n["face"], r), Y, n["shaft"]["length"], n["shaft"]["diameter"]), style.METAL, ("gearmotor",))
    d_out, wide, boss_d, boss = n["collar"]                                    # one against each bearing: they keep the wheel in along its axle
    for name, y0, way in (("collar_inner", n["inner"] + n["t"], 1), ("collar_outer", n["outer"], -1)):
        s = hf.rod((0, y0 + way * boss, r), (0, way, 0), wide - boss, d_out) + hf.rod((0, y0, r), (0, way, 0), boss, boss_d)
        out[name] = (s - hf.rod((0, n["face"], r), Y, 90, n["shaft"]["diameter"]), style.DARK, ())
    for i, (sx, sz) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
        x, z = sx * h, r + sz * h
        out[f"spacer_block_{i}"] = (tube((x, n["inner"] + n["t"], z), n["spacer"], 6, 4.1), style.METAL, ())
        out[f"spacer_motor_{i}"] = (tube((x, n["face"] + n["thin"], z), n["gap"], 6, 4.1), style.METAL, ())
        head, nut_at = n["outer"] + n["t"], n["plate_in"]
        s = hf.rod((x, head, z), (0, -1, 0), n["screw"], 4) + hf.rod((x, head, z), Y, 4, 7)      # a socket head: M4 x 70 is hard to find with a button head
        out[f"screw_drive_{i}"] = (s, style.DARK, (f"nut_drive_{i}",))
        nut = bd.Plane(origin=(x, nut_at, z), x_dir=X, z_dir=(0, -1, 0)) * bd.RegularPolygon(3.5, 6, major_radius=False, rotation=30 + 45)
        nut = bd.extrude(nut, 5, dir=(0, -1, 0)) - hf.rod((x, nut_at + 1, z), (0, -1, 0), 8, 3.9)
        out[f"nut_drive_{i}"] = (nut, style.DARK, (f"screw_drive_{i}",))
        x, z = MOTOR_SCREWS[i]
        s = hf.rod((x, n["face"] + n["thin"], r + z), (0, -1, 0), 10, 4) + hf.rod((x, n["face"] + n["thin"], r + z), Y, 2.2, 7.6)
        out[f"screw_motor_{i}"] = (s, style.DARK, ("gearmotor",))
    for i, x in enumerate(RAIL_SCREWS):
        seat = n["plate_in"] - hf.WEDGE_T
        out[f"washer_plate_{i}"] = (tube((x, seat, n["rail_z"]), hf.WEDGE_T, 9, 5.4), style.METAL, ())
        s = hf.rod((x, seat, n["rail_z"]), Y, RAIL_SCREW, 5) + hf.rod((x, seat, n["rail_z"]), (0, -1, 0), 2.75, 9.5)
        out[f"screw_plate_{i}"] = (s, style.DARK, ("lower_rail",))
    for i, x in enumerate(TIE_X):
        seat = n["plate_out"] + hf.WEDGE_T
        out[f"washer_tie_{i}"] = (tube((x, n["plate_out"], TIE_Z), hf.WEDGE_T, 9, 5.4), style.METAL, ())
        s = hf.rod((x, seat, TIE_Z), (0, -1, 0), 20, 5) + hf.rod((x, seat, TIE_Z), Y, 2.75, 9.5)
        out[f"screw_tie_{i}"] = (s, style.DARK, (f"tie_rail_{i}",))
    # caster: its plate stays still, the fork below it swivels (caster.py)
    px, py = n["pin"][0], hf.caster_rail_y() + hf.CASTER_BOLTS[1] / 2           # within 1 mm of params caster.pin_y
    z0, (cx, cy, ct) = n["rail_z"] - 10, CASTER_PLATE
    plate = bd.fillet(hf.ext(px - cx / 2, px + cx / 2, py - cy / 2, py + cy / 2, z0 - ct, z0).edges().filter_by(bd.Axis.Z), 4)
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
        x, y = px + sx * hf.CASTER_BOLTS[0] / 2, py + sy * hf.CASTER_BOLTS[1] / 2
        plate -= hf.rod((x, y, z0 - ct - 1), Z, ct + 2, 8.7)
        out[f"washer_caster_{i}"] = (hf.rod((x, y, z0 - ct - 2.4), Z, 2.4, 15) - hf.rod((x, y, z0 - ct - 3), Z, 4, 5.3), style.METAL, ())
        s = hf.rod((x, y, z0 - ct - 2.4), Z, 12, 5) + hf.rod((x, y, z0 - ct - 2.4), (0, 0, -1), 2.75, 9.5)
        out[f"screw_caster_{i}"] = (s, style.DARK, ("lower_rail", "caster_rail"))
    out["caster_plate"] = (plate, style.METAL, ())
    return out


def build():
    """Both sides and the two ties: parts and, per part, the parts it may enter (a screw in its thread)."""
    n = numbers()
    parts, allowed = {}, {}
    side = one_side()
    for name, sign in (("left", 1), ("right", -1)):
        for key, (shape, colour, into) in side.items():
            s = shape if sign > 0 else bd.mirror(shape, about=bd.Plane.XZ)
            full = f"{key}_{name}"
            parts[full] = hf.named(s.moved(bd.Location()), full, colour)
            allowed[full] = {i if i.startswith("tie_rail") else f"{i}_{name}" for i in into}
    for i, x in enumerate(TIE_X):
        key = f"tie_rail_{i}"
        parts[key] = hf.named(hf.ext(x - 10, x + 10, -n["plate_in"], n["plate_in"], TIE_Z - 10, TIE_Z + 10), key, style.ALU)
        allowed[key] = set()
    grip = n["outer"] + n["t"] - n["plate_in"]
    assert 5 <= n["screw"] - grip <= 10, n["screw"] - grip           # through the 5 mm lock nut
    return parts, allowed


@model
def drive_mount():
    """The drive on its own, with the rails it sits on."""
    rails = [s for k, (s, _) in hf.rails().items() if k.startswith(("lower", "caster_rail"))]
    return bd.Compound(children=[*build()[0].values(), *rails], label="drive_mount")


if __name__ == "__main__":
    n = numbers()
    print({k: v for k, v in n.items()})
    drive_mount()
