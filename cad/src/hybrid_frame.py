# /// script
# dependencies = ["pyyaml"]
# ///
"""The cart's frame: 2020 rail sawn from ten 1 m bars, bought corner brackets, a flat plastic floor and a tray for the electronics.

PROVISIONAL (D-031), part of cart.py. It keeps the frame of params/cart.yaml and adds rails where something heavy or
wobbly is held: under the 2D LiDAR, under the battery, beside each caster. The rear mast (20 x 20) runs down behind both rear
cross rails, one screw straight through it into each (sensor_mounts.py). The drive plates are in drive_mount.py. Millimetres, base_link. Weighed by weigh().
"""
import build123d as bd

import boards
from components import load as load_components
from lib import params, style

RAIL = 20.0
SLOT = 6.0             # "European standard" 2020 rail takes nuts for a 6 mm slot. The seller gives no slot depth: measure the first bar
RAIL_KG_M = 0.45       # VEVOR 10 x 1000 mm pack, 65.90 USD: 4.5 kg for ten (seller's page, stored copy of 24 Oct 2026). 6063-T5, bore 5 mm. Until 29 Dec: MISUMI HFS5-2020, 0.50 kg/m
BAR_MM, BARS = 1000.0, 10   # what the pack holds; tools and docs lay the saw list out on it (sheets.py)
BORE = 5.0             # so a rail's end is tapped M6, not M5
END_D, END_HEAD, END_HOLE = 6.0, (10.5, 3.3), 6.4     # M6 button head into a rail's end: thread, head (across, high), hole in the plate
STOP_POST = 80.0       # the offcut beside the rear mast that carries the stop button, tapped M6 on top. 80 mm, its two screws 49 mm apart: 200 N on the button from any side then stays under their grip (60 mm and 29 mm for a few hours on 30 Dec 2026: it slipped at 118 N)
MAST_Y = 10.0          # half width of the rear mast: 20 x 20 rail since the ninth round (was 20 x 40, 0.25 kg more); it carries the antenna (0.24 kg) and the E-stop box
MID_RAIL_X = -120.0    # the cross rail under the battery
FLOOR_T = 4.0          # 4 mm corrugated polypropylene since 30 Dec 2026, the same sheet as the tray, the lid and the covers: 0.40 kg lighter than 1/8 in HDPE and, along its flutes, as
                       # stiff (sum: two 0.25 mm skins 3.8 mm apart, about 2.3 N.m against 2.4). Cut with a knife. The battery stands over two cross rails, the tray over two more
TRAY_T = 4.0           # 4 mm corrugated polypropylene since the ninth round (the lid's sheet; was 1/8 in HDPE, 0.19 kg more), on the floor: carries the electronics, comes out in one piece
FLOOR_WINDOW_X, FLOOR_WINDOW_Y = (-405.0, -175.0), (15.0, 95.0)   # the floor's two windows under the tray: between the rear cross rail and the motor leads' holes,
                                                                   # a 30 mm rib left in the middle; the caster rails are at +-115
TRAY_KG_M2 = 0.75      # that sheet: 700 to 750 g/m2 by its sellers
CASTER_BOLTS = (45.0, 75.0)       # Blickle LKPA-POA 150G (and the rubber LKPA-VPA 150G): 45 along the cart, 75 across it (the maker gives 75 x 45 / 61 x 51: slots), 8.5 mm holes
RHO = {"6061": 2.70e-6, "6063": 2.70e-6, "ASA": 1.07e-6}      # kg/mm3, handbook values
BRACKET_KG = 0.015     # MISUMI HBLFSN5, catalogue
# Leg length of the corner bracket. The maker's drawing shows 30, 18, 12 and 4.5 without saying what is what; 30 legs (hole at 18,
# 4.5 thick) also fit its 15 g, 20 legs do not. Everything must fit with 20 and with 30: measure a real one, then set this.
BRACKET_LEG = 30.0
WEDGE_T = 1.8          # Nord-Lock NL5 wedge washer pair: 5.4 / 9.0 mm, 1.8 thick. Since 29 Dec only under the drive plates' and the anti-tip arms' rail screws: one pack of 20
WIDE_T = 1.2           # wide M5 washer
BUCKET_ANGLE = (19.05, 1.5875) # 3/4 x 3/4 x 1/16 in, 6061-T6 (1/8 in until the ninth round, 0.11 kg more): 5.8 kg of bucket and cargo at a 3 g bump, all in the
                               # middle: 52 MPa of 241, 0.6 mm of sag
BATTERY_STOP = (36.0, 40.0)    # rail offcut: length, and where its middle is off the centre line; one screw in its middle, the battery's end stops it from turning
PI_UP, IMU_UP = 10.0, 5.0                     # height of the M2.5 stand-offs under the Raspberry Pi and the IMU
ON_FLOOR = ("battery", "pi5", "gnss", "dcdc_24v", "dcdc_5v", "dcdc_l2", "fuse_f1", "jetson", "dcdc", "radio_stop", "near_link")   # everything else in the layout stands on the tray
STRAP_X = (-90.0, -30.0)                     # the two battery straps, between the cross rails under it
POST_ROOM = 1.5                              # air round the front post where it passes the floor
MOTOR_LEADS_X = -158.0                       # two 22 mm holes in the floor, between the battery and the lid
ALIGN_MIN = (bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN)
FLOOR_SCREW, TRAY_SCREW, STOP_SCREW = 10.0, 14.0, 10.0   # M5 lengths: floor to the rails, tray through the floor, battery stops from below
TRAY_SCREW_X = (-345.0, -240.0)              # the tray's four screws: on tabs that reach the lower side rails, OUTSIDE the lid, so nothing on the tray can stand on one
TRAY_TAB = 24.0                              # width of a tab
SLEEVE_M5 = (7.94, 6.15)                     # 5/16 in tube, wall 0.035 in (7 x 5 mm until 31 Dec 2026: sold out). Metal sleeves through the soft sheets, so a screw clamps metal and not the sheet's flutes
SLEEVE_FOOT = (10.0, 5.3, 1.0, 10.6)         # a thin M5 washer between each sleeve and the rail: across, hole, thick, and the hole for it in the sheet. The sleeve alone (7 mm then) stood on a 6 mm slot:
                                             # two slivers of 2 mm2 in all, which sink in at a tenth of the screw's pull (31 Dec 2026)
LID_STRAP = ((-320.0, 11.0), (-215.0, 14.0))   # the two straps over the lid, round the lower side rails: x and length of their slots in the floor. Free below there: not over a caster's plate, a bracket or the fan
LID_STRAP_Y = 177.0
COVER_STRAP_X = 85.0                         # the two floor slots for the strap over the Raspberry Pi's splash cover
EXPECT = {}                                  # cut-outs each flat part is meant to have, filled as the part is built: check_all.py compares them with the outline


def stop_post_top():
    """Height of the shelf under the stop button's box: params/components.yaml has the button's top."""
    return load_components()["estop"]["button_top_z"] - load_components()["estop"]["high"] - 3.175


def only_passes(screw, rail):
    """Does this screw only go through that rail, on its way into the slot of the one behind it? (the front post and the rear mast)"""
    return (screw.startswith("screw_foot_") and rail.startswith("post_")) or (screw.startswith("screw_mast_") and rail == "mast") or (screw.startswith("screw_estoppost_") and rail == "mast_estop")


def ext(x0, x1, y0, y1, z0, z1):
    return bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * bd.Box(x1 - x0, y1 - y0, z1 - z0)


def rod(start, direction, length, d):
    return bd.Plane(origin=start, z_dir=direction).location * bd.Cylinder(d / 2, length, align=ALIGN_MIN)


def tube(start, direction, length, d_out, d_in):
    """A round tube (a washer, a spacer, a sleeve) from `start` along `direction`. The one copy: the other files take it from here."""
    return rod(start, direction, length, d_out) - rod(start, direction, length, d_in)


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
    y = caster_rail_y()
    for sy, side in ((1, "left"), (-1, "right")):                          # new: the inner two bolts of each caster
        add(f"caster_rail_{side}", x0 + RAIL, MID_RAIL_X - 10, *sorted((sy * (y - 10), sy * (y + 10))), z0, z0 + RAIL)
    add("mast", n["mast_x"] - 10, n["mast_x"] + 10, -MAST_Y, MAST_Y, z0, n["mast_z"])     # against the back of both rear cross rails
    top = stop_post_top()
    add("mast_estop", n["mast_x"] - 10, n["mast_x"] + 10, MAST_Y, MAST_Y + RAIL, top - STOP_POST, top)      # on the mast's left: a hand presses the button down, along the mast. A 235 mm rail stood beside the mast until 30 Dec, when the button faced left and a slap bent the mast
    return out


def with_rails(parts, starts, label):
    """A group of parts on its own, together with the rails whose names begin with `starts`: what it hangs on."""
    held = [s for k, (s, _) in rails().items() if k.startswith(starts)]
    return bd.Compound(children=[*parts.values(), *held], label=label)


def bucket_angles():
    """Two aluminium angles, 3/4 x 1/16 in, across the top rails, under the bucket, which would drop between them. The upright leg is cut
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
    """A bought corner bracket as a solid wedge, 20 wide, with legs of BRACKET_LEG: the most room it can take (MISUMI's drawing: 30 legs, 20 wide, 4.5 thick)."""
    face = bd.Face(bd.Wire.make_polygon([bd.Vector(*corner), bd.Vector(*corner) + bd.Vector(*u) * BRACKET_LEG,
                                         bd.Vector(*corner) + bd.Vector(*v) * BRACKET_LEG], close=True))
    return bd.extrude(face, 10, dir=bd.Vector(*w), both=True)


def brackets():
    n = numbers()
    y, zc, zt = n["half"] - RAIL, n["z0"] + 10, n["z1"] - 10
    out = {}

    def add(name, *a):
        out[name] = named(wedge(*a), name, style.METAL)
    for sy, s in ((1, "l"), (-1, "r")):
        for i, (x, d) in enumerate(((n["x0"] + 20, 1), (n["ux"][1] - 10, -1), (MID_RAIL_X - 10, -1))):       # one at each end of every cross rail but the front one:
            # four M5 of the anti-tip arms' two plates tie that one to the side rails at each end (31 Dec 2026)
            add(f"br_low_{i}_{s}", (x, sy * y, zc), (d, 0, 0), (0, -sy, 0), (0, 0, 1))
        for i, (x, d) in enumerate(((n["ux"][0] + 10, 1), (n["ux"][1] - 10, -1))):
            add(f"br_top_{i}_{s}", (x, sy * y, zt), (d, 0, 0), (0, -sy, 0), (0, 0, 1))
            if i:
                add(f"br_up_{i}_{s}", (x, sy * (y + 10), n["z0"] + RAIL), (d, 0, 0), (0, 0, 1), (0, 1, 0))
            else:                                            # the rear uprights' lower brackets lie ACROSS the cart, on the rear cross rail (30 Dec 2026): nothing else held the frame square sideways
                add(f"br_up_{i}_{s}", (x - 10, sy * y, n["z0"] + RAIL), (0, -sy, 0), (0, 0, 1), (1, 0, 0))
            add(f"br_under_{i}_{s}", (x, sy * (y + 10), n["z1"] - RAIL), (d, 0, 0), (0, 0, -1), (0, 1, 0))
        for i, (x, d) in enumerate(((n["x0"] + RAIL, 1), (MID_RAIL_X - 10, -1))):
            add(f"br_caster_{i}_{s}", (x, sy * (caster_rail_y() - 10), zc), (d, 0, 0), (0, -sy, 0), (0, 0, 1))
    return out


def floor_screws():
    """x, y, slot of the six M5 screws that hold the floor to the rails: two round holes on the cross rail between the front uprights fix it, four slots let it grow.
    Behind the battery the tray's four screws clamp the same floor to the side rails: two screws there and two on the rear cross rail went on 31 Dec 2026."""
    n = numbers()
    out = [(n["ux"][1], 80, 0), (n["ux"][1], -80, 0)]        # 80, not 60: a 15 mm washer at 60 stood 1.5 mm under the battery
    out += [(MID_RAIL_X, sy * 80, 1) for sy in (1, -1)]
    out += [(n["x1"] - 50, sy * (n["half"] - 10), 1) for sy in (1, -1)]
    return out


def d1_tie():
    """x, y of the tray's two slots for the cable tie over the rectifier D1. A tie and not a screw: the hole in the GBPC case is for a No. 8 screw (4.9 mm by a
    copy of its sheet), an M5 does not go through, and D1 conducts for a moment only when the power is cut: it needs no cooling."""
    c = load_components()
    (x, y, _), (_, wide, _) = c["layout"]["d1"]["at"], c["power"]["d1"]["size"]
    return [(x, y + s * (wide / 2 + 4.0)) for s in (1, -1)]


def box_holes():
    """(x, y, hole diameter, screw) of the screws that hold boxes to the tray, from Electrical's board files (params/components.yaml, `holes`)."""
    c = load_components()
    return [(x, y, boards.SCREW_ROOM, "M3") for key in ("board_control", "board_brake") for x, y in boards.hole_places(c["power"][key], c["layout"][key]["at"])]


def converter_holes(key):
    """The M2 holes of a small Pololu converter: at opposite corners of its `hole_pattern`, or at `holes` of its corners."""
    c = load_components()
    (x, y, _), (a, b) = c["layout"][key]["at"], c["power"][key]["hole_pattern"]
    return [(x - a / 2, y - b / 2), (x + a / 2, y + b / 2), (x - a / 2, y + b / 2)][: c["power"][key].get("holes", 2)]


def tray_reliefs():
    """x, y, diameter of the room the floor leaves under a screw head below the tray, where the floor is solid there."""
    out = []
    for x, y, _, kind in box_holes() + [(x, y, 0.0, "M3") for x, y in roboclaw_holes()]:
        over_window = FLOOR_WINDOW_X[0] + 4 < x < FLOOR_WINDOW_X[1] - 4 and FLOOR_WINDOW_Y[0] + 4 < abs(y) < FLOOR_WINDOW_Y[1] - 4
        if not over_window:
            out.append((x, y, {"M2": 6.0, "M3": 7.0, "M5": 11.0}[kind]))
    return out


def cut_last():
    """x, y of the floor's holes that hang on a part nobody has in hand yet: under the tray's screw heads, the radio board, the IMU, the small converters."""
    c = load_components()
    return [(x, y) for x, y, _ in tray_reliefs()] + boards.hole_places(c["power"]["radio_stop"], c["layout"]["radio_stop"]["at"]) + [(x, y) for x, y, _ in standoffs()] \
        + converter_holes("dcdc_5v")


def f14_tie():
    """Two holes in the tray for the cable tie of fuse F14's in-line holder, beside the contactor K1, behind it (Electrical: within 100 mm of its stud)."""
    c = load_components()
    (x, y, _), sx = c["layout"]["estop_contactor"]["at"], box_size("estop_contactor")[0]
    x = x - sx / 2 - 7.5
    return (x, y - 6.0), (x, y + 6.0)


def cover_pi_box():
    """x0, x1, y0, y1, height of the splash cover over the Raspberry Pi and its 5 V converter: 5 mm of air round both, 10 at the rear, where a floor screw stands under it."""
    c = load_components()
    boxes = []
    for key in ("pi5", "dcdc_5v"):
        spec = c["layout"][key]
        sx, sy, _ = (c["compute"] | c["power"])[spec.get("part", key)]["size"]
        if spec.get("rot90"):
            sx, sy = sy, sx
        boxes.append((spec["at"][0] - sx / 2, spec["at"][0] + sx / 2, spec["at"][1] - sy / 2, spec["at"][1] + sy / 2))
    return (min(b[0] for b in boxes) - 14, max(b[1] for b in boxes) + 9, min(b[2] for b in boxes) - 6, max(b[3] for b in boxes) + 9, 50.0)


def strap_slots():
    """Every slot in the floor for a hook-and-loop strap: name, x, y, length along x. A strap goes down through it and on under the floor or round a rail, so there must be room below (checks.py, strap_room)."""
    layout, (_, _, half, _) = load_components()["layout"], battery()
    out = [(f"battery {i} {side}", x, sy * (half + 5.5), 24) for i, x in enumerate(STRAP_X) for sy, side in ((1, "left"), (-1, "right"))]
    out += [(f"battery {i} left", x, half + 9.5, 24) for i, x in enumerate(STRAP_X)]        # wider: the Jetson's straps go down there too
    for key, dx, long in (("dcdc_24v", -9, 14), ("fuse_f1", -4.5, 17)):      # the 24 V converter's strap 9 back and short: a corner bracket lies under the sheet further forward, fuse F1's slot behind
        (cx, cy, _), half_y = layout[key]["at"], box_size(key)[1] / 2 + 3.5
        out += [(f"{key} {s}", cx + dx, cy + s * half_y, long) for s in (1, -1)]
    (_, cy, _), half_y = layout["jetson"]["at"], box_size("jetson")[1] / 2 + 3.5     # the Jetson's two straps: outer slots of their own, the front one short and 11 back: between a corner bracket and a drive plate's screw
    out += [(f"jetson {i}", x - 11.5 * i, cy + half_y, (22, 12)[i]) for i, x in enumerate(STRAP_X)]
    assert abs(cy - half_y - (half + 5.5)) < 6, "the Jetson's inner strap no longer meets the battery's slot: give it one of its own"
    out += [(f"lid {i} {s}", x, s * LID_STRAP_Y, long) for i, (x, long) in enumerate(LID_STRAP) for s in (1, -1)]
    _, py, _ = layout["pi5"]["at"]                          # the strap over the Pi's splash cover
    return out + [(f"pi cover {i}", COVER_STRAP_X, y + (3.5 if y > py else -3.5), 22) for i, y in enumerate(cover_pi_box()[2:4])]


def floor_holes(z):
    """Every hole and slot in the floor that must stay one of its own, as solids to take away. M5 screws into the rails: one round hole fixes the sheet,
    slots let it grow (polypropylene: about 2.6 mm over 580 mm at 30 C). A metal sleeve on a thin washer in each, so that the screw clamps metal and not the soft sheet."""
    out = []
    for x, y, slot in floor_screws() + [(x, y, 1) for x, y in tray_screws()]:
        d = SLEEVE_FOOT[3]
        cut = rod((x, y, z - 1), (0, 0, 1), FLOOR_T + 2, d)
        if slot:
            cut = ext(x - 3, x + 3, y - d / 2, y + d / 2, z - 1, z + FLOOR_T + 1) + rod((x - 3, y, z - 1), (0, 0, 1), FLOOR_T + 2, d) \
                + rod((x + 3, y, z - 1), (0, 0, 1), FLOOR_T + 2, d)
        out.append(cut)
    slots = {}
    for name, x, y, long in strap_slots():                   # two that share a name are one wide slot
        slots[name] = slots.get(name, bd.Part()) + strap(x, y, long, z, FLOOR_T)
    out += slots.values()
    out += battery_stop_holes(z)
    x, w = numbers()["ux"][1] + 10, POST_ROOM                # the front post passes the floor just ahead of the cross rail
    out.append(ext(x - w, x + RAIL + w, -RAIL - w, RAIL + w, z - 1, z + FLOOR_T + 1))
    layout = load_components()["layout"]
    out += [rod((x, y, z - 1), (0, 0, 1), FLOOR_T + 2, boards.SCREW_ROOM) for x, y in boards.hole_places(load_components()["power"]["radio_stop"], layout["radio_stop"]["at"])]     # the radio board: M3 from below
    out += [rod((x, y, z - 1), (0, 0, 1), FLOOR_T + 2, 2.8) for x, y, _ in standoffs()]      # M2.5 through the sheet, a nylon nut under it
    out += [rod((MOTOR_LEADS_X, sy * 90, z - 1), (0, 0, 1), FLOOR_T + 2, 22) for sy in (1, -1)]      # the motor's leads come up here
    out += [rod((x, y, z - 1), (0, 0, 1), FLOOR_T + 2, 2.4) for x, y in converter_holes("dcdc_5v")]  # the Pi's 5 V converter: three M2 with nuts
    return out


def floor(z=None):
    """One flat sheet of 4 mm corrugated polypropylene, flutes along the cart. Rounded cut-outs clear the uprights, their brackets and the 2D LiDAR's stool."""
    n = numbers()
    z = n["z0"] + RAIL if z is None else z
    x1 = n["x1"] - RAIL - 8.0                                # stops short of the front rail: mounts sit on metal
    s = ext(n["x0"], x1, -n["half"], n["half"], z, z + FLOOR_T)
    room = 10 + 30 + 4                                       # half an upright, a bracket's leg of up to 30, air
    lug = load_components()["anti_tip"]["arm"]["lug"]["x"][1] + 4      # the anti-tip arms' blocks lie on the side rails, ahead of the front uprights
    cuts = [(n["x0"] - 1, n["ux"][0] + room), (n["ux"][1] - room, max(n["ux"][1] + room, lug))]
    for sy in (1, -1):
        for a, b in cuts:
            y0, y1 = sorted((sy * (n["half"] - 22), sy * (n["half"] + 9)))
            c = ext(a, b, y0, y1, z - 1, z + FLOOR_T + 1)
            s -= bd.fillet(c.edges().filter_by(bd.Axis.Z), 3)
        y0, y1 = sorted((sy * (n["half"] - RAIL - 34), sy * n["half"]))     # the rear uprights' brackets on the rear cross rail
        s -= ext(n["x0"] - 1, n["ux"][0] + 12, y0, y1, z - 1, z + FLOOR_T + 1)
    s -= bd.fillet(ext(x1 - 45, x1 + 16, -33, 33, z - 1, z + FLOOR_T + 1).edges().filter_by(bd.Axis.Z), 5)
    for sy in (1, -1):                                       # ninth round: two windows under the tray, 0.11 kg; the tray lies on the rib between them and on the caster rails
        a, b = sorted((sy * FLOOR_WINDOW_Y[0], sy * FLOOR_WINDOW_Y[1]))
        s -= bd.fillet(ext(*FLOOR_WINDOW_X, a, b, z - 1, z + FLOOR_T + 1).edges().filter_by(bd.Axis.Z), 8)
    inner = 2                                                # cut-outs that must stay separate holes: the two windows, then every hole and slot below
    for hole in floor_holes(z):
        s -= hole
        inner += 1
    # room under the tray for the heads of the screws that hold boxes to it, where the floor is solid below (over a window they hang free)
    for x, y, d in tray_reliefs():
        if abs(abs(y) - FLOOR_WINDOW_Y[1]) < d:              # beside a window: a bay of the window, not a hole with a thin strip left
            xc = min(max(x, FLOOR_WINDOW_X[0] + 9), FLOOR_WINDOW_X[1] - 9)      # a point well inside the window, past its rounded corner
            y0, y1 = sorted((y, (1 if y > 0 else -1) * (FLOOR_WINDOW_Y[1] - 9)))
            s -= ext(min(x - d / 2, xc), max(x + d / 2, xc), y0, y1, z - 1, z + FLOOR_T + 1) \
                + rod((x, y, z - 1), (0, 0, 1), FLOOR_T + 2, d)
        elif FLOOR_WINDOW_X[0] < x < FLOOR_WINDOW_X[1] and FLOOR_WINDOW_Y[0] - d < abs(y) < FLOOR_WINDOW_Y[0] + d:      # on the middle rib, at a window's edge: a bay of that window too
            y0, y1 = sorted((y, (1 if y > 0 else -1) * (FLOOR_WINDOW_Y[0] + 9)))
            s -= ext(x - d / 2, x + d / 2, y0, y1, z - 1, z + FLOOR_T + 1) + rod((x, y, z - 1), (0, 0, 1), FLOOR_T + 2, d)
        else:
            s -= rod((x, y, z - 1), (0, 0, 1), FLOOR_T + 2, d)
            inner += not (FLOOR_WINDOW_X[0] - d / 2 < x < FLOOR_WINDOW_X[1] + d / 2 and FLOOR_WINDOW_Y[0] - d / 2 < abs(y) < FLOOR_WINDOW_Y[1] + d / 2)     # one that opens into a window is part of it
    (ax, ay), (_, by) = f14_tie()                           # the cable tie of fuse F14's holder passes under the tray here
    s -= bd.fillet(ext(ax - 4, ax + 4, min(ay, by) - 4, max(ay, by) + 4, z - 1, z + FLOOR_T + 1).edges().filter_by(bd.Axis.Z), 3)
    inner += not (max(abs(ay), abs(by)) + 4 > FLOOR_WINDOW_Y[0] and min(abs(ay), abs(by)) - 4 < FLOOR_WINDOW_Y[1])     # beside a window it opens into it
    EXPECT["cut_floor"] = inner
    assert len(s.solids()) == 1
    return named(s, "floor_sheet", "#F4F1E6")


def standoffs():
    """x, y and height of the stand-offs in the floor: four under the Raspberry Pi, four under the IMU. The Pi's USB sockets point to the cart's middle
    (rot90 in the layout): the end with its radio antenna then points outward, away from metal (Electrical, round 10)."""
    c, p = load_components(), params.load()
    (px, py, _), (a, b) = c["layout"]["pi5"]["at"], c["compute"]["pi5"]["hole_pattern"]
    if c["layout"]["pi5"].get("rot90"):                      # turned: USB sockets to the cart's middle, the end with the radio antenna outward
        first = py + 85 / 2 - 3.5                            # its holes are 3.5 mm from the end without USB
        out = [(px + sx * b / 2, y, PI_UP) for y in (first, first - a) for sx in (1, -1)]
    else:
        first = px + 85 / 2 - 3.5
        out = [(x, py + sy * b / 2, PI_UP) for x in (first, first - a) for sy in (1, -1)]
    ix, iy = (params.mm(v) for v in p["sensors"]["imu"]["pose"][:2])
    a, b = c["sensors"]["imu"]["hole_pattern"]
    return out + [(ix + sx * a / 2, iy + sy * b / 2, IMU_UP) for sx in (1, -1) for sy in (1, -1)]


def battery():
    """x of its back and front end, half its width, its top: on the floor, where params/components.yaml puts it."""
    c = load_components()
    at, (sx, sy, sz) = c["layout"]["battery"]["at"], c["power"]["battery"]["size"]
    return at[0] - sx / 2, at[0] + sx / 2, sy / 2, numbers()["z0"] + RAIL + FLOOR_T + sz


def battery_stops():
    """Two rail offcuts across the cart, 1 mm behind the battery, so it cannot slide out of its straps. In front the front post stops it, 4 mm away, a strip of
    foam between them: two more offcuts there went on 31 Dec 2026. Middle left open for cables."""
    x0, _, _, _ = battery()
    length, y = BATTERY_STOP
    z = numbers()["z0"] + RAIL + FLOOR_T
    sides = [sorted((sy * (y - length / 2), sy * (y + length / 2))) for sy in (1, -1)]
    return [ext(x0 - 1 - RAIL, x0 - 1, y0, y1, z, z + RAIL) for y0, y1 in sides]


def battery_stop_holes(z):
    """The floor's holes for the stops' screws: two round ones for each stop, for the shortest and the longest battery of `fits` in params/components.yaml: the front end stays where it is.
    They were one long slot until 31 Dec 2026: the sleeve and its washer are as thick as the sheet, so the screw clamped metal only and the stop could slide 23 mm back."""
    lengths = [v[0] for v in load_components()["power"]["battery"]["fits"].values()]
    x0, x1, _, _ = battery()
    slide = max(lengths) - (x1 - x0)
    assert min(lengths) >= x1 - x0 - 0.01, "the battery drawn must be the shortest one: the rear stops only slide back"
    d = SLEEVE_FOOT[3]
    assert slide - d >= 10, "the two holes would run into each other: leave 10 mm of sheet between them"
    return [rod((x - back, y, z - 1), (0, 0, 1), FLOOR_T + 2, d) for x, y in stop_screws() for back in (0, slide)]


def stop_screws():
    """x, y of their screws, up through the floor."""
    return [(s.center().X, s.center().Y) for s in battery_stops()]


def box_size(key):
    """x, y, z size of a part as it lies in the layout."""
    c = load_components()
    spec = c["layout"][key]
    sx, sy, sz = (c["sensors"] | c["compute"] | c["power"])[spec.get("part", key)]["size"]
    return (sy, sx, sz) if spec.get("rot90") else (sx, sy, sz)


def strap(x, y, length, z, t):
    """A slot along x for a hook-and-loop strap; 5 mm wide."""
    return bd.fillet(ext(x - length / 2, x + length / 2, y - 2.5, y + 2.5, z - 1, z + t + 1).edges().filter_by(bd.Axis.Z), 2)


def tray_screws():
    """x, y of the tray's four M5 screws, into the top slot of the lower side rails. Until round 10 they were on the caster rails under the lid, where
    Electrical's parts came to stand on them (D1 on one, a Jetson strap slot run into another)."""
    y = numbers()["half"] - 10
    return [(x, sy * y) for x in TRAY_SCREW_X for sy in (1, -1)]


TRAY_X = (-418.0, -175.0)         # the tray's rear and front edge
TRAY_HALF = 174.0                  # half its width without the tabs: as wide as the lid
ROBOCLAW_HOLES = (66.68, 45.72)   # read off BasicMicro's datasheet drawing, which does not label them: check on ours


def roboclaw_holes():
    spec = load_components()["layout"]["roboclaw"]
    (x, y, _), (a, b) = spec["at"], ROBOCLAW_HOLES[::-1] if spec.get("rot90") else ROBOCLAW_HOLES
    return [(x + sx * a / 2, y + sy * b / 2) for sx in (1, -1) for sy in (1, -1)]


def tray():
    """Flat tray under the electronics, 4 mm corrugated polypropylene cut with a knife from the printed outline. Flutes across the cart, so it spans from
    one caster rail to the other. Four tabs reach out under the lid's side walls to the lower side rails: its screws are there, in the open."""
    n = numbers()
    z, at = n["z0"] + RAIL + FLOOR_T, {k: v["at"] for k, v in load_components()["layout"].items()}
    s = bd.fillet(ext(*TRAY_X, -TRAY_HALF, TRAY_HALF, z, z + TRAY_T).edges().filter_by(bd.Axis.Z), 6)
    for x in TRAY_SCREW_X:
        s += bd.fillet(ext(x - TRAY_TAB / 2, x + TRAY_TAB / 2, -n["half"] + 2, n["half"] - 2, z, z + TRAY_T).edges().filter_by(bd.Axis.Z), 4)
    inner = 0
    for x, y in tray_screws():
        s -= rod((x, y, z - 1), (0, 0, 1), TRAY_T + 2, SLEEVE_M5[0] + 0.2)
        inner += 1
    for x, y in roboclaw_holes():
        s -= rod((x, y, z - 1), (0, 0, 1), TRAY_T + 2, boards.SCREW_ROOM)
        inner += 1
    for x, y, d, _ in box_holes():                           # the two boards: punch these from the printed outline
        s -= rod((x, y, z - 1), (0, 0, 1), TRAY_T + 2, d)
        inner += 1
    for x, y in f14_tie():
        s -= rod((x, y, z - 1), (0, 0, 1), TRAY_T + 2, 4.5)
        inner += 1
    slots = [(at["estop_contactor"][0], at["estop_contactor"][1] + v, 22) for v in (-32.5, 32.5)]
    slots += [(at["relay_k6"][0], at["relay_k6"][1] + v, 14) for v in (-48.5, 48.5)]
    slots += [((at[a][0] + at[b][0]) / 2, at[a][1] + v, 22) for a, b in (("relay_k2", "relay_k3"), ("relay_k9", "relay_k12")) for v in (-43.5, 43.5)]      # one strap over each pair of the four relays
    slots += [(x, y, 10) for x, y in d1_tie()]
    for a, b, length in slots:
        s -= strap(a, b, length, z, TRAY_T)
        inner += 1
    assert len(s.solids()) == 1
    EXPECT["cut_tray"] = inner
    return named(s, "tray_sheet", "#FFFDF2")


def weigh():
    r, b = rails(), brackets()
    mast = (r.pop("mast")[1] + r.pop("mast_estop")[1]) / 1000
    metres = sum(v[1] for v in r.values()) / 1000
    return {"rail_m": round(metres, 2), "rail_kg": round(metres * RAIL_KG_M, 2), "mast_kg": round(mast * RAIL_KG_M, 2), "brackets": len(b),
            "brackets_kg": round(len(b) * BRACKET_KG, 2), "floor_kg": round(floor().volume / FLOOR_T * TRAY_KG_M2 * 1e-6, 2),
            "tray_kg": round(tray().volume / TRAY_T * TRAY_KG_M2 * 1e-6, 2)}


def cut_list():
    """(count, length mm) of the frame's rails, longest first, the mast with them. The front post, the L2's pieces, the ties and the bumper bar are in other files: make_files.shopping()."""
    lengths = [v[1] for k, v in rails().items()]
    return sorted(((lengths.count(v), v) for v in set(lengths)), key=lambda t: -t[1])


if __name__ == "__main__":
    print("rails", cut_list())
    print("weights", weigh())
