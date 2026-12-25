# /// script
# dependencies = ["pyyaml"]
# ///
"""The cart's frame: bought 2020 rail and corner brackets, a flat plastic floor and a tray for the electronics.

PROVISIONAL (D-031), part of cart.py. It keeps the frame of params/cart.yaml and adds rails where something heavy or
wobbly is held: under the 2D LiDAR, under the battery, beside each caster. The rear mast (20 x 40) runs down behind both rear
cross rails, on two flat plates (sensor_mounts.py). The drive plates are in drive_mount.py. Millimetres, base_link. Weighed by weigh().
"""
import build123d as bd

from components import load as load_components
from lib import params, style

RAIL = 20.0
SLOT = 6.0             # MISUMI HFS5-2020, the 5 series; only the slot nut depends on it
RAIL_KG_M = 0.50       # MISUMI catalogue
RAIL_2040_KG_M = 0.88  # HFS5-2040
MAST_Y = 20.0          # half width of the rear mast: 20 x 40 rail, 40 across the cart, as the front post
MID_RAIL_X = -120.0    # the cross rail under the battery
FLOOR_T = 4.7625       # 3/16 in HDPE; was 1/4 until the brakes came: 0.33 kg lighter. Its screws are 2 mm shorter for it
TRAY_T = 3.175         # 1/8 in HDPE, on the floor: carries the electronics, comes out in one piece
CASTER_BOLTS = (44.45, 71.4)      # Zoro 406P71: 1-3/4 along the cart, 2-13/16 to 3-1/16 in (slots) across it
RHO = {"6061": 2.70e-6, "6063": 2.70e-6, "HDPE": 0.95e-6, "ASA": 1.07e-6}      # kg/mm3, handbook values
BRACKET_KG = 0.015     # MISUMI HBLFSN5, catalogue
# Leg length of the corner bracket. The maker's drawing shows 30, 18, 12 and 4.5 without saying what is what; 30 legs (hole at 18,
# 4.5 thick) also fit its 15 g, 20 legs do not. Everything must fit with 20 and with 30: measure a real one, then set this.
BRACKET_LEG = 30.0
WEDGE_T = 1.8          # Nord-Lock NL5 wedge washer pair: 5.4 / 9.0 mm, 1.8 thick
WIDE_T = 1.2           # wide M5 washer
BUCKET_ANGLE = (19.05, 3.175)  # 3/4 x 3/4 x 1/8 in, 6061-T6: Online Metals 970, 0.21 lb a foot
BATTERY_STOP = (40.0, 38.0, (28.0, 48.0))    # rail offcut: length, where its middle is off the centre line, its two screws
PI_UP, IMU_UP = 10.0, 5.0                     # height of the M2.5 stand-offs under the Raspberry Pi and the IMU
ON_FLOOR = ("battery_20ah", "pi5", "dcdc_24v")   # everything else in the layout stands on the tray
STRAP_X = (-90.0, -30.0)                     # the two battery straps, between the cross rails under it
MOTOR_LEADS_X = -158.0                       # two 22 mm holes in the floor, between the battery and the lid
ALIGN_MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)


def ext(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def rod(start, direction, length, d):
    return bd.Plane(origin=start, z_dir=direction).location * bd.Cylinder(d / 2, length, align=ALIGN_MIN)


def named(shape, name, colour):
    shape.label, shape.color = name, bd.Color(colour)
    assert shape.is_valid and shape.volume > 0, name
    return shape


def numbers():
    b = params.load()["body"]
    f = b["frame"]
    return {"x0": params.mm(f["x_min"]), "x1": params.mm(f["x_max"]), "half": params.mm(f["y"]) / 2,
            "bucket_x": [params.mm(b["bucket"][k]) + d for k, d in (("x_min", 100), ("x_max", -100))],
            "mast_x": params.mm(b["mast"]["x"]), "mast_z": params.mm(b["mast"]["z_max"]), "z0": params.mm(f["z_min"]), "z1": params.mm(f["z_max"]), "ux": [params.mm(v) for v in b["uprights_x"]]}


def caster_rail_y():
    """The outer bolts of a caster go into the side rail, the inner ones into a rail this far from the middle."""
    return numbers()["half"] - 10 - CASTER_BOLTS[1]


def rails():
    """name -> (shape, cut length). Boxes at the rail's outer size, as in frame.py."""
    n = numbers()
    x0, x1, h, z0, z1 = n["x0"], n["x1"], n["half"], n["z0"], n["z1"]
    out = {}

    def add(name, *box):
        s = named(ext(*box), name, style.ALU)
        size = s.bounding_box().size
        out[name] = (s, round(max(size.X, size.Y, size.Z), 1))
    for sy, side in ((1, "left"), (-1, "right")):
        a, b = sorted((sy * (h - RAIL), sy * h))
        add(f"lower_rail_{side}", x0, x1, a, b, z0, z0 + RAIL)
        add(f"top_rail_{side}", x0, n["ux"][1] + 10, a, b, z1 - RAIL, z1)
        for i, x in enumerate(n["ux"]):
            add(f"upright_{i}_{side}", x - 10, x + 10, a, b, z0 + RAIL, z1 - RAIL)
    inner = h - RAIL
    for i, x in enumerate((x0 + 10, n["ux"][1], x1 - 10, MID_RAIL_X)):         # the last one is new: under the battery
        add(f"lower_cross_{i}", x - 10, x + 10, -inner, inner, z0, z0 + RAIL)
    for i, x in enumerate(n["ux"]):
        add(f"top_cross_{i}", x - 10, x + 10, -inner, inner, z1 - RAIL, z1)
    add("lidar_rail", n["ux"][1] + 10, x1 - RAIL, -10, 10, z0, z0 + RAIL)  # new: under the 2D LiDAR
    y = caster_rail_y()
    for sy, side in ((1, "left"), (-1, "right")):                          # new: the inner two bolts of each caster
        add(f"caster_rail_{side}", x0 + RAIL, MID_RAIL_X - 10, *sorted((sy * (y - 10), sy * (y + 10))), z0, z0 + RAIL)
    add("mast", n["mast_x"] - 10, n["mast_x"] + 10, -MAST_Y, MAST_Y, z0, n["mast_z"])     # behind both rear cross rails
    return out


def bucket_angles():
    """Two aluminium angles, 3/4 x 1/8 in, across the top rails, under the bucket, which would drop between them. The upright leg is cut
    away over the rails and hangs between them. A flat bar of the same width would sag 8 mm and nearly bend at a 3 g bump; two rails weigh 0.2 kg more.
    The M5 holes stand in the middle of the free part of the flat leg, at bucket_x. Between the rails the leg is 180 - 0.5 mm to each side.
    """
    n = numbers()
    leg, t = BUCKET_ANGLE
    inner, out = n["half"] - RAIL - 0.5, []
    for x in n["bucket_x"]:
        x0 = x - (leg + t) / 2
        s = ext(x0, x0 + leg, -n["half"] + 1, n["half"] - 1, n["z1"], n["z1"] + t) + ext(x0, x0 + t, -inner, inner, n["z1"] + t - leg, n["z1"] + t)
        for y in (-n["half"] + 10, -100, 100, n["half"] - 10):
            s -= rod((x, y, n["z1"] - 1), (0, 0, 1), t + 2, 5.5)
        out.append(s)
    return out


def wedge(corner, u, v, w):
    """A bought corner bracket as a solid wedge, 18 wide, with legs of BRACKET_LEG: the most room it can take."""
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(*corner), bd.Vector(*corner) + bd.Vector(*u) * BRACKET_LEG,
                                         bd.Vector(*corner) + bd.Vector(*v) * BRACKET_LEG], close=True))
    return bd.extrude(face, 9, dir=bd.Vector(*w), both=True)


def brackets():
    n = numbers()
    y, zc, zt = n["half"] - RAIL, n["z0"] + 10, n["z1"] - 10
    out = {}

    def add(name, *a):
        out[name] = named(wedge(*a), name, style.METAL)
    for sy, s in ((1, "l"), (-1, "r")):
        for i, (x, d) in enumerate(((n["x0"] + 20, 1), (n["ux"][1] - 10, -1), (n["x1"] - 20, -1), (MID_RAIL_X - 10, -1), (MID_RAIL_X + 10, 1))):
            add(f"br_low_{i}_{s}", (x, sy * y, zc), (d, 0, 0), (0, -sy, 0), (0, 0, 1))
        for i, (x, d) in enumerate(((n["ux"][0] + 10, 1), (n["ux"][1] - 10, -1))):
            add(f"br_top_{i}_{s}", (x, sy * y, zt), (d, 0, 0), (0, -sy, 0), (0, 0, 1))
            add(f"br_up_{i}_{s}", (x, sy * (y + 10), n["z0"] + RAIL), (d, 0, 0), (0, 0, 1), (0, 1, 0))
            add(f"br_under_{i}_{s}", (x, sy * (y + 10), n["z1"] - RAIL), (d, 0, 0), (0, 0, -1), (0, 1, 0))
        add(f"br_foot_front_{s}", (n["ux"][1] + 10, sy * (y + 10), n["z0"] + RAIL), (1, 0, 0), (0, 0, 1), (0, 1, 0))
        for i, (x, d) in enumerate(((n["ux"][1] + 10, 1), (n["x1"] - 20, -1))):
            add(f"br_lidar_{i}_{s}", (x, sy * 10, zc), (d, 0, 0), (0, sy, 0), (0, 0, 1))
        for i, (x, d) in enumerate(((n["x0"] + RAIL, 1), (MID_RAIL_X - 10, -1))):
            add(f"br_caster_{i}_{s}", (x, sy * (caster_rail_y() - 10), zc), (d, 0, 0), (0, -sy, 0), (0, 0, 1))
    return out


def floor(z=None):
    """One flat HDPE sheet. Rounded cut-outs clear the uprights, their brackets and the 2D LiDAR's feet."""
    n = numbers()
    z = n["z0"] + RAIL if z is None else z
    x1 = n["x1"] - RAIL - 8.0                                # stops short of the front rail: mounts sit on metal
    s = ext(n["x0"], x1, -n["half"], n["half"], z, z + FLOOR_T)
    room = 10 + 30 + 4                                       # half an upright, a bracket's leg of up to 30, air
    cuts = [(n["x0"] - 1, n["ux"][0] + room), (n["ux"][1] - room, n["ux"][1] + room)]
    for sy in (1, -1):
        for a, b in cuts:
            c = ext(a, b, *sorted((sy * (n["half"] - 22), sy * (n["half"] + 9))), z - 1, z + FLOOR_T + 1)
            s -= bd.fillet(c.edges().filter_by(bd.Axis.Z), 3)
    s -= bd.fillet(ext(x1 - 64, x1 + 16, -33, 33, z - 1, z + FLOOR_T + 1).edges().filter_by(bd.Axis.Z), 5)
    # M5 screws into the rails: one round hole fixes the sheet, slots let it grow (HDPE: about 2.6 mm over 580 mm at 30 C)
    holes = [(n["ux"][1], 60, 0), (n["ux"][1], -60, 0)]
    holes += [(x, sy * 80, 1) for x in (n["x0"] + 10, MID_RAIL_X) for sy in (1, -1)]
    holes += [(x, sy * (n["half"] - 10), 1) for x in (-270.0, n["x1"] - 50) for sy in (1, -1)]
    holes += [(x, y, 1) for x, y in tray_screws()]
    for x, y, slot in holes:
        cut = rod((x, y, z - 1), (0, 0, 1), FLOOR_T + 2, 5.8)
        if slot:
            cut = ext(x - 3, x + 3, y - 2.9, y + 2.9, z - 1, z + FLOOR_T + 1) + rod((x - 3, y, z - 1), (0, 0, 1), FLOOR_T + 2, 5.8) \
                + rod((x + 3, y, z - 1), (0, 0, 1), FLOOR_T + 2, 5.8)
        s -= cut
    x0, x1, half, _ = battery()                              # two straps round the battery and under the floor, and four end stops
    for x in STRAP_X:
        for sy in (1, -1):
            s -= strap(x, sy * (half + 5.5), 24, z, FLOOR_T)
    for x, y in stop_screws():
        s -= rod((x, y, z - 1), (0, 0, 1), FLOOR_T + 2, 5.5)
    layout = load_components()["layout"]
    for x, y, _ in standoffs():                              # drill 2.1 mm by hand, tap M2.5: the jet makes only a mark there
        s -= rod((x, y, z - 1), (0, 0, 1), FLOOR_T + 2, 2.1)
    cx, cy, _ = layout["dcdc_24v"]["at"]                     # the 24 V converter's strap
    for sy in (1, -1):
        s -= strap(cx, cy + sy * 34, 22, z, FLOOR_T)
        s -= rod((MOTOR_LEADS_X, sy * 90, z - 1), (0, 0, 1), FLOOR_T + 2, 22)      # the motor's leads come up here
    assert len(s.solids()) == 1
    return named(s, "floor_hdpe", "#F4F1E6")


def standoffs():
    """x, y and height of the stand-offs in the floor: four under the Raspberry Pi, four under the IMU. The Pi's sockets for USB point back."""
    c, p = load_components(), params.load()
    (px, py, _), (a, b) = c["layout"]["pi5"]["at"], c["compute"]["pi5"]["hole_pattern"]
    first = px + 85 / 2 - 3.5                                # its holes are 3.5 mm from the end without USB
    out = [(x, py + sy * b / 2, PI_UP) for x in (first, first - a) for sy in (1, -1)]
    ix, iy = (params.mm(v) for v in p["sensors"]["imu"]["pose"][:2])
    a, b = c["sensors"]["imu"]["hole_pattern"]
    return out + [(ix + sx * a / 2, iy + sy * b / 2, IMU_UP) for sx in (1, -1) for sy in (1, -1)]


def battery():
    """x of its back and front end, half its width, its top: on the floor, where params/components.yaml puts it."""
    c = load_components()
    at, (sx, sy, sz) = c["layout"]["battery_20ah"]["at"], c["power"]["battery_20ah"]["size"]
    return at[0] - sx / 2, at[0] + sx / 2, sy / 2, numbers()["z0"] + RAIL + FLOOR_T + sz


def battery_stops():
    """Four rail offcuts across the cart, 1 mm from the battery's ends, so it cannot slide out of its straps. Middle left open for cables."""
    x0, x1, _, _ = battery()
    length, y, _ = BATTERY_STOP
    z = numbers()["z0"] + RAIL + FLOOR_T
    at = [(x1 + 1, x1 + 1 + RAIL), (x0 - 1 - RAIL, x0 - 1)]
    return [ext(a, b, *sorted((sy * (y - length / 2), sy * (y + length / 2))), z, z + RAIL) for a, b in at for sy in (1, -1)]


def stop_screws():
    """x, y of their screws, up through the floor."""
    return [(s.center().X, (1 if s.center().Y > 0 else -1) * y) for s in battery_stops() for y in BATTERY_STOP[2]]


def strap(x, y, length, z, t):
    """A slot along x for a hook-and-loop strap; 5 mm wide."""
    return bd.fillet(ext(x - length / 2, x + length / 2, y - 2.5, y + 2.5, z - 1, z + t + 1).edges().filter_by(bd.Axis.Z), 2)


def tray_screws():
    y = caster_rail_y()
    return [(-300.0, y), (-195.0, y), (-290.0, -y), (-192.0, -y)]


TRAY_X = (-418.0, -180.0)         # the tray's rear and front edge
ROBOCLAW_HOLES = (66.68, 45.72)   # read off BasicMicro's datasheet drawing, which does not label them: check on ours


def tray():
    """Flat HDPE tray under the electronics: strap slots, and four holes for the RoboClaw."""
    z, at = numbers()["z0"] + RAIL + FLOOR_T, {k: v["at"] for k, v in load_components()["layout"].items()}
    s = bd.fillet(ext(*TRAY_X, -170, 170, z, z + TRAY_T).edges().filter_by(bd.Axis.Z), 6)
    for x, y in tray_screws():
        s -= rod((x, y, z - 1), (0, 0, 1), TRAY_T + 2, 5.5)
    x, y, _ = at["roboclaw"]
    for sx in (1, -1):
        for sy in (1, -1):
            s -= rod((x + sx * ROBOCLAW_HOLES[0] / 2, y + sy * ROBOCLAW_HOLES[1] / 2, z - 1), (0, 0, 1), TRAY_T + 2, 3.4)
    x, y, _ = at["jetson"]                                   # two narrow straps at its ends, clear of the fan
    slots = [(x + sx * 38, y + sy * 49, 12) for sx in (1, -1) for sy in (1, -1)]
    slots += [(at[k][0], at[k][1] + v, 22) for k, half in (("dcdc", 32.5), ("dcdc_5v", 32.5), ("estop_contactor", 23.1),
                                                          ("relay_k6", 8.75), ("board_brake", 30.0)) for v in (-half - 3.5, half + 3.5)]
    slots += [(at["relay_k3"][0] + v, at["relay_k3"][1] + w, 12) for v in (-25, 25) for w in (-48.5, 48.5)]      # two straps over K2, K3 and then K8 or K4: relay_k3 is about the middle of the row. The LiDAR's converter and the coil board (25 g or less) sit on adhesive hook-and-loop
    for a, b, length in slots:
        s -= strap(a, b, length, z, TRAY_T)
    assert len(s.solids()) == 1
    return named(s, "tray_hdpe", "#FFFDF2")


def weigh():
    r, b = rails(), brackets()
    mast = r.pop("mast")[1] / 1000
    metres = sum(v[1] for v in r.values()) / 1000
    return {"rail_m": round(metres, 2), "rail_kg": round(metres * RAIL_KG_M, 2), "mast_kg": round(mast * RAIL_2040_KG_M, 2), "brackets": len(b),
            "brackets_kg": round(len(b) * BRACKET_KG, 2), "floor_kg": round(floor().volume * RHO["HDPE"], 2),
            "tray_kg": round(tray().volume * RHO["HDPE"], 2)}


def cut_list():
    """(count, length mm) of every 20 x 20 rail, longest first; the mast, the post and the L2's rail piece are 20 x 40."""
    lengths = [v[1] for k, v in rails().items() if k != "mast"]
    return sorted(((lengths.count(v), v) for v in set(lengths)), key=lambda t: -t[1])


if __name__ == "__main__":
    print("rails", cut_list())
    print("weights", weigh())
