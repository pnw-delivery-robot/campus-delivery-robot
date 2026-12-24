# /// script
# dependencies = ["pyyaml"]
# ///
"""DRAFT v0.1 of the hybrid frame: bought 2020 rail and corner brackets, flat cut plates, a flat plastic floor.

Not approved and not wired into cart.py, checks.py or params. It keeps the frame of params/cart.yaml and adds two short
rails: one under the 2D LiDAR and one under the battery, so the floor carries no sensor and no heavy part. The drive
wheels, motors and their bearing plates are not in it. Millimetres, base_link. Weighed by weigh().
"""
import build123d as bd

from lib import params, style

RAIL = 20.0
SLOT = 6.0             # MISUMI HFS5-2020, the 5 series; only the slot nut depends on it
RAIL_KG_M = 0.50       # MISUMI catalogue
FLOOR_T = 6.35         # 1/4 in HDPE
RHO = {"6061": 2.70e-6, "6063": 2.70e-6, "HDPE": 0.95e-6, "ASA": 1.07e-6}      # kg/mm3, handbook values
BRACKET_KG = 0.015     # MISUMI HBLFSN5, catalogue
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
            "z0": params.mm(f["z_min"]), "z1": params.mm(f["z_max"]), "ux": [params.mm(v) for v in b["uprights_x"]]}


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
    for i, x in enumerate((x0 + 10, n["ux"][1], x1 - 10, -150.0)):         # the last one is new: under the battery
        add(f"lower_cross_{i}", x - 10, x + 10, -inner, inner, z0, z0 + RAIL)
    for i, x in enumerate(n["ux"]):
        add(f"top_cross_{i}", x - 10, x + 10, -inner, inner, z1 - RAIL, z1)
    add("lidar_rail", n["ux"][1] + 10, x1 - RAIL, -10, 10, z0, z0 + RAIL)  # new: under the 2D LiDAR
    return out


def wedge(corner, u, v, w):
    """A bought corner bracket as a 20 x 20 x 18 wedge (outer size to be checked on the maker's drawing)."""
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(*corner), bd.Vector(*corner) + bd.Vector(*u) * 20,
                                         bd.Vector(*corner) + bd.Vector(*v) * 20], close=True))
    return bd.extrude(face, 9, dir=bd.Vector(*w), both=True)


def brackets():
    n = numbers()
    y, zc, zt = n["half"] - RAIL, n["z0"] + 10, n["z1"] - 10
    out = {}

    def add(name, *a):
        out[name] = named(wedge(*a), name, style.METAL)
    for sy, s in ((1, "l"), (-1, "r")):
        for i, (x, d) in enumerate(((n["x0"] + 20, 1), (n["ux"][1] - 10, -1), (n["x1"] - 20, -1), (-160.0, -1), (-140.0, 1))):
            add(f"br_low_{i}_{s}", (x, sy * y, zc), (d, 0, 0), (0, -sy, 0), (0, 0, 1))
        for i, (x, d) in enumerate(((n["ux"][0] + 10, 1), (n["ux"][1] - 10, -1))):
            add(f"br_top_{i}_{s}", (x, sy * y, zt), (d, 0, 0), (0, -sy, 0), (0, 0, 1))
            add(f"br_up_{i}_{s}", (x, sy * (y + 10), n["z0"] + RAIL), (d, 0, 0), (0, 0, 1), (0, 1, 0))
            add(f"br_under_{i}_{s}", (x, sy * (y + 10), n["z1"] - RAIL), (d, 0, 0), (0, 0, -1), (0, 1, 0))
        add(f"br_foot_front_{s}", (n["ux"][1] + 10, sy * (y + 10), n["z0"] + RAIL), (1, 0, 0), (0, 0, 1), (0, 1, 0))
        for i, (x, d) in enumerate(((n["ux"][1] + 10, 1), (n["x1"] - 20, -1))):
            add(f"br_lidar_{i}_{s}", (x, sy * 10, zc), (d, 0, 0), (0, sy, 0), (0, 0, 1))
    return out


def floor(z=None):
    """One flat HDPE sheet. Rounded cut-outs clear the uprights, their brackets and the 2D LiDAR's feet."""
    n = numbers()
    z = n["z0"] + RAIL if z is None else z
    x1 = n["x1"] - RAIL - 8.0                                # stops short of the front rail: mounts sit on metal
    s = ext(n["x0"], x1, -n["half"], n["half"], z, z + FLOOR_T)
    cuts = [(n["x0"] - 1, n["ux"][0] + 34), (n["ux"][1] - 34, n["ux"][1] + 34)]
    for sy in (1, -1):
        for a, b in cuts:
            c = ext(a, b, *sorted((sy * (n["half"] - 22), sy * (n["half"] + 9))), z - 1, z + FLOOR_T + 1)
            s -= bd.fillet(c.edges().filter_by(bd.Axis.Z), 3)
    s -= bd.fillet(ext(38, x1 + 16, -33, 33, z - 1, z + FLOOR_T + 1).edges().filter_by(bd.Axis.Z), 5)
    # M5 screws into the rails: one round hole fixes the sheet, slots let it grow (HDPE: about 2.6 mm over 580 mm at 30 C)
    holes = [(n["ux"][1], 60, 0), (n["ux"][1], -60, 0)]
    holes += [(x, sy * 80, 1) for x in (n["x0"] + 10, -150.0) for sy in (1, -1)]
    holes += [(x, sy * (n["half"] - 10), 1) for x in (-300.0, 80.0) for sy in (1, -1)]
    for x, y, slot in holes:
        cut = rod((x, y, z - 1), (0, 0, 1), FLOOR_T + 2, 5.8)
        if slot:
            cut = ext(x - 3, x + 3, y - 2.9, y + 2.9, z - 1, z + FLOOR_T + 1) + rod((x - 3, y, z - 1), (0, 0, 1), FLOOR_T + 2, 5.8) \
                + rod((x + 3, y, z - 1), (0, 0, 1), FLOOR_T + 2, 5.8)
        s -= cut
    for x in (-215.0, 15.0):                                 # battery strap slots
        for sy in (1, -1):
            s -= bd.fillet(ext(x - 14, x + 14, *sorted((sy * 62, sy * 67)), z - 1, z + FLOOR_T + 1).edges().filter_by(bd.Axis.Z), 2)
    assert len(s.solids()) == 1
    return named(s, "floor_hdpe", "#F4F1E6")


def weigh():
    r, b = rails(), brackets()
    metres = sum(v[1] for v in r.values()) / 1000
    return {"rail_m": round(metres, 2), "rail_kg": round(metres * RAIL_KG_M, 2), "brackets": len(b),
            "brackets_kg": round(len(b) * BRACKET_KG, 2), "floor_kg": round(floor().volume * RHO["HDPE"], 2)}


def cut_list():
    """(count, length mm) of every rail, longest first; the post and the L2's rail piece are in sensor_mounts.py."""
    lengths = [v[1] for v in rails().values()]
    return sorted(((lengths.count(v), v) for v in set(lengths)), key=lambda t: -t[1])


if __name__ == "__main__":
    print("rails", cut_list())
    print("weights", weigh())
