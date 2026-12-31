# /// script
# dependencies = ["pyyaml"]
# ///
"""What holds the two goBILDA 5204 motors, the drive wheels and the two casters to the frame. PROVISIONAL (D-031).

Per side one flat 1/4 in plate stands on the inside of the lower rail. The motor's front end passes through it and hangs on a
thin plate on its outside. Then, along the shaft: the inner pillow block, the brake plate with the spring brake on it (it clamps when
its power is off; its own three screws come out of its face into threads in this plate, and so do the block's, from the motor's side), a thin clamp collar, the outer plate and the outer block, which sits inside the hollow wheel, beside the hub. Four long
M4 screws outside the brake hold it all to the drive plate. The outer block alone holds the wheel along its axle: the collar
stops it going out, the hub with a ring stops it going in. Two pieces of rail (the ties) join the left and right plates, so the push of
the ground does not twist the side rails. The numbers
are params/components.yaml drive_axle and power.brake. Drawn for the left side and mirrored. Millimetres, base_link.
"""
import math

import build123d as bd
from cad import model  # pyright: ignore[reportAttributeAccessIssue] - this is the installed cad tool; pyright takes it for this repo's cad/ folder

import hybrid_frame as hf
from components import load as load_components
from hybrid_frame import tube
from lib import params, style

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
PLATE_COL = "#6FA8DC"
RAIL_SCREWS = (-68.0, -53.0, 24.0, 46.0, 68.0)     # along the lower rail, clear of the notch and of the brackets on the rail's inside
RAIL_SCREW = 12.0                                  # M5: through a wedge washer and the plate, 3.85 mm into the rail (14 until round 10: 5.85, too near the slot's bottom)
TIE_X, TIE_Z = (-42.0, 42.0), 130.0
MOTOR_SCREWS = [(8.0, 8.0), (8.0, -8.0), (-8.0, -8.0), (-8.0, 8.0)]     # M4, 10 mm deep: goBILDA's drawing and CAD file
MOTOR_HOLE = 36.5                                  # a 1-7/16 in hole saw (or 1-3/8 in and a half-round file). The gearbox is 36.0 across for its first 17 mm
CSK = 8.5                                          # countersink for an M4 flat head (8.0), 90 degrees
BRAKE_COVER = (57.6, 60.6, 35.6)                   # printed ring round the brake: inside, outside, length (36 between the plates)
COLLAR_HOLE = 25.4                                 # a 1 in hole saw: the 20 mm collar turns in it
KEY_SLOT = (3.0, 10.0)                             # x, below the shaft: the hex key reaches the collar's clamp screw here
RESISTORS = ((0.0, 160.0, False), (-67.0, 141.0, True))   # two brake resistors on the drive plate's inner face: x, z, standing upright. One above the motor, one behind it
BRAKE_AT = (105, 225, 345)                         # degrees round the shaft, of the brake's three screws. Three on a 48 mm circle and four on a 32 mm
#   square come within 6.2 mm of each other however they are turned. So the inner block
BLOCK_LEFT_OUT = (-1, -1)                          # is held by three screws, not four: this corner's hole (rear, low) stays empty and the nearest is 12.1 mm away
TIE_SCREW = 20.0                                   # M6: through the drive plate into the tie rail's end (bore 5, tapped M6), threadlocker
LOCK_M4 = (7.6, 4.4, 1.8)                          # Nord-Lock NL4 wedge washer pair: outside, inside, thickness
CASTER_WASHER = (1.3, 20.0)                        # thickness and outside of the washers between the 8.5 mm holes and the M5 heads: parts review, 29 Dec; the shop's are 1.3 thick, 2 was drawn until 30 Dec
CASTER_SCREW = 10.0                                # M5, up through a wide washer and the caster's plate
CASTER_PLATE = (66.0, 90.0, 4.0)                   # Blickle LKPA-POA 150G (and the rubber LKPA-VPA 150G): 66 x 90 mm (maker); its thickness is not given, 4 mm is assumed


def numbers():
    p, c = params.load(), load_components()
    motors, block, axle, brake = c["power"]["motors"], c["power"]["pillow_blocks"], c["drive_axle"], c["power"]["brake"]
    n = {"r": params.mm(p["wheel"]["radius"]), "t": block["size"][1], "size": block["size"], "bore": block["bore"],
         "half": block["hole_pattern"] / 2, "motor": motors["size"], "shaft": motors["shaft"], "plate_t": axle["plate"],
         "thin": axle["motor_plate"], "spacer": axle["brake_spacer"], "screw": axle["screw"], "block_screw": axle["block_screw"],
         "posts": [v / 2 for v in axle["posts"]], "outline": [v / 2 for v in axle["small_plates"]], "brake_outline": [v / 2 for v in axle["brake_plate"]],
         "collar": [axle["collar"][k] for k in ("diameter", "length", "shim")],
         "brake": (brake["size"][0], brake["size"][1]), "brake_holes": brake["bolt_circle"] / 2,
         "rail_z": params.mm(p["body"]["frame"]["z_min"]) + 10,
         "pin": (params.mm(p["caster"]["pin_x"]), params.mm(p["caster"]["pin_y"]))}
    n["plate_out"] = params.mm(p["body"]["frame"]["y"]) / 2 - hf.RAIL          # the plate's outside = the rail's inside
    n["plate_in"] = n["plate_out"] - n["plate_t"]
    n["face"] = n["plate_out"]                                                 # the motor's face, against its thin plate
    n["inner"] = n["face"] + n["thin"]                                         # the inner block's inner side
    n["brake_plate"] = n["inner"] + n["t"]
    n["brake_in"] = n["brake_plate"] + n["thin"]                               # the brake's back, on its plate
    n["outer_plate"] = n["brake_in"] + n["spacer"]
    n["outer"] = n["outer_plate"] + n["thin"]                                  # the outer block's inner side
    web, hub = axle["wheel_web"], axle["hub"]                                  # the hub's inner end, as wheel.py places it
    n["hub"] = params.mm(p["drivetrain"]["track_width"]) / 2 + params.mm(p["wheel"]["width"]) / 2 - web["from_outside"] - web["thickness"] - hub["length"]
    n["ring"] = n["hub"] - n["outer"] - n["t"]                                 # length of the ring between outer bearing and hub
    return n


def cone(start, way, d0, d1, length):
    return bd.Plane(origin=start, z_dir=way).location * bd.Cone(d0 / 2, d1 / 2, length, align=hf.ALIGN_MIN)


def flat_head(start, way, length, d=4.0, head=8.0):
    """A 90 degree flat-head screw, its head flush with start. The length counts the head, as shops do."""
    return hf.rod(start, way, length, d) + cone(start, way, head, d, (head - d) / 2)


def sink(start, way, d=4.5):
    return cone(start, way, CSK, d, (CSK - d) / 2)


def corners(hx, hz):
    return [(sx * hx, sz * hz) for sx, sz in ((1, 1), (1, -1), (-1, -1), (-1, 1))]


def brake_points():
    """Its three screws, x and z from the shaft."""
    from math import cos, radians, sin
    h = numbers()["brake_holes"]
    return [(h * cos(radians(a)), h * sin(radians(a))) for a in BRAKE_AT]


def block_points():
    """The three screws of the inner block."""
    h = numbers()["half"]
    return [(sx * h, sz * h) for sx, sz in corners(1, 1) if (sx, sz) != BLOCK_LEFT_OUT]


def drive_plate():
    """One side's plate. Its top slips past the cross rail over the axle (the front uprights' line) and stops 2 mm short of the bracket of the
    cross rail under the battery; both sides are cut from the same file."""
    n = numbers()
    a, b, r = n["plate_in"], n["plate_out"], n["r"]
    cross = hf.numbers()["ux"][1]
    n0, n1, back = cross - 43, cross + 10.5, hf.MID_RAIL_X + 42        # the notch clears a bracket with 30 mm legs behind the cross rail; its FRONT edge is the stop: push the plate back until it touches the rail (14 until 30 Dec: 4 mm of play)
    assert -55 > back and n0 - back >= 30 and n1 <= 30, (back, n0, n1)  # room for the screws at each end of the notch
    outline = [(-40, r - 28), (40, r - 28), (40, 108), (55, 120), (55, 150), (77, 176), (77, 203), (n1, 203), (n1, 182), (n0, 182), (n0, 203), (back, 203), (back, 182), (-85, 176), (-85, 110), (-55, 104), (-40, 98)]      # the rear lobe carries the second brake resistor. 40 wide below since 31 Dec 2026 (55 before): 20 g a plate
    s = bd.Pos(0, b, 0) * bd.extrude(bd.Plane.XZ * bd.Polygon(*outline, align=None), n["plate_t"], dir=(0, -1, 0))
    s = bd.fillet(list(s.edges().filter_by(bd.Axis.Y)), 4)
    cuts = [((x, n["rail_z"]), 5.3) for x in RAIL_SCREWS] + [((x, TIE_Z), hf.END_HOLE) for x in TIE_X] + [((0, r), MOTOR_HOLE)]
    cuts += [((x, r + z), 4.5) for x, z in block_points() + corners(*n["posts"])]
    cuts += [((x, z), 3.4) for x, z in resistor_holes()]
    for (x, z), d in cuts:
        s -= hf.rod((x, a - 1, z), Y, b - a + 2, d)
    return s


def resistor_holes():
    """The plate's holes for the resistors, four places each. The bought part has two ears, at opposite corners (maker's drawing), and it is the same part on both
    sides of the cart, so the left plate uses one pair and the right plate the other. All four are in the file, because both plates are cut from it."""
    px, pz = load_components()["power"]["brake_resistor"]["hole_pattern"]
    return [(x0 + (z if up else x), z0 + (x if up else z)) for x0, z0, up in RESISTORS for x, z in corners(px / 2, pz / 2)]


def resistor_ears(hand):
    """Which of `resistor_holes` a resistor's two ears sit on, one list for each resistor. hand: 1 left side, -1 right side (drawn on the left, then mirrored)."""
    px, pz = load_components()["power"]["brake_resistor"]["hole_pattern"]
    pairs = [[i for i, (x, z) in enumerate(corners(px / 2, pz / 2)) if x * z * hand * (-1 if up else 1) > 0] for _, _, up in RESISTORS]
    return [[4 * k + i for i in pair] for k, pair in enumerate(pairs)]


def small_plate(y0, outline="outline"):
    """A 1/8 in plate round the shaft. The motor plate and the outer plate share one outline, the brake plate is 6 mm higher."""
    n = numbers()
    hx, hz = n[outline]
    s = hf.ext(-hx, hx, y0, y0 + n["thin"], n["r"] - hz, n["r"] + hz)
    return bd.fillet(s.edges().filter_by(bd.Axis.Y), 5)


def drill(s, y0, points, d):
    n = numbers()
    for x, z in points:
        s -= hf.rod((x, y0 - 1, n["r"] + z), Y, n["thin"] + 2, d)
    return s


def motor_plate(sunk=True):
    """On the motor's face, its four flat screws sunk so the inner block lies flat on it. Its other holes are 5 mm for M4 screws, so the
    two bearings, not the screws, decide where the motor sits.
    """
    n = numbers()
    y0 = n["face"]
    s = drill(small_plate(y0), y0, [(0, 0)], 12.0)
    s = drill(drill(s, y0, MOTOR_SCREWS, 4.5), y0, block_points() + corners(*n["posts"]), 5.0)
    if sunk:
        for x, z in MOTOR_SCREWS:
            s -= sink((x, y0 + n["thin"], n["r"] + z), (0, -1, 0))
    return s


def brake_plate():
    """Between the inner block and the brake. Six threads (drill 3.3 mm, tap M4): the block's three screws come from the motor's side, the brake's own
    three come out of the brake's face, so nothing has to be held behind the brake."""
    n = numbers()
    y0 = n["brake_plate"]
    s = drill(drill(small_plate(y0, "brake_outline"), y0, [(0, 0)], 16.0), y0, corners(*n["posts"]), 4.5)
    return drill(s, y0, block_points() + brake_points(), 3.3)


def outer_plate(sunk=True):
    """Holds the outer block. The collar turns inside its large hole; the slot below lets a hex key reach the collar's screw."""
    n = numbers()
    y0, half = n["outer_plate"], corners(n["half"], n["half"])
    s = drill(drill(small_plate(y0), y0, [(0, 0)], COLLAR_HOLE), y0, half + corners(*n["posts"]), 4.5)
    s -= hf.ext(*KEY_SLOT, y0 - 1, y0 + n["thin"] + 1, n["r"] - n["outline"][1] - 1, n["r"])
    if sunk:
        for x, z in half:
            s -= sink((x, y0, n["r"] + z), Y)
    return s


def brake_cover():
    """Printed ring against dust and rain, slid over the brake before the outer plate goes on. Both openings face down: one for the brake's
    wire, one for the hex key. Water that gets in runs out there."""
    n = numbers()
    d_in, d_out, long = BRAKE_COVER
    y0 = n["brake_in"] + (n["spacer"] - long) / 2
    s = tube((0, y0, n["r"]), Y, long, d_out, d_in)
    s -= hf.ext(-6, 6, y0 - 1, y0 + 9, n["r"] - d_out, n["r"])
    wide = KEY_SLOT[1] + 1                                    # as wide to the front as to the rear: one file is printed twice, and the right side needs the slot mirrored (until 31 Dec 2026 its key hit plastic)
    return s - hf.ext(-wide, wide, y0 + long - 6, y0 + long + 1, n["r"] - d_out, n["r"])


def block(y0):
    n = numbers()
    sx, t, sz = n["size"]
    s = hf.ext(-sx / 2, sx / 2, y0, y0 + t, n["r"] - sz / 2, n["r"] + sz / 2)
    s = bd.fillet(s.edges().filter_by(bd.Axis.Y), 4) - hf.rod((0, y0 - 1, n["r"]), Y, t + 2, n["bore"])
    for x in (1, -1):
        for z in (1, -1):
            s -= hf.rod((x * n["half"], y0 - 1, n["r"] + z * n["half"]), Y, t + 2, 4.05)      # goBILDA: 4.0
    return s


def nut(x, y0, z, way, high=5.0):
    at = bd.Plane(origin=(x, y0, z), x_dir=X, z_dir=way) * bd.RegularPolygon(3.5, 6, major_radius=False, rotation=30 + 45)
    return bd.extrude(at, high, dir=way) - hf.rod((x, y0 + way[1], z), way, high + 3, 3.9)


def resistors(n, hand):
    """The two brake resistors of a side with their screws, as `one_side` lists parts."""
    out, inward, dark = {}, (0, -1, 0), style.DARK
    res = load_components()["power"]["brake_resistor"]["size"]
    y0, foot = n["plate_in"], 2.6                                              # its feet are this thick (maker); its screws pass there

    def bar(half, deep, y1, tall):
        return hf.ext(-half, half, y1 - deep, y1, -tall, tall)
    holes, ears = resistor_holes(), resistor_ears(hand)
    for k, (x, z, up) in enumerate(RESISTORS):
        s = bar(24.5, res[1], y0, 7.1) + bar(res[0] / 2, 4, y0 - 6, 2.5)
        s = bd.Pos(x, 0, z) * (bd.Rot(0, 90, 0) * s if up else s)
        for a, b in (holes[i] for i in ears[k]):             # an ear 10 mm wide from the body's edge to 14 mm from its middle
            (u, v), wide = ((b - z, a - x) if up else (a - x, b - z)), 5.0
            u0, u1 = sorted((u - wide, u + wide))
            v0, v1 = sorted((0.0, math.copysign(res[2] / 2, v)))
            s += hf.ext(*((x + v0, x + v1) if up else (x + u0, x + u1)), y0 - foot, y0, *((z + u0, z + u1) if up else (z + v0, z + v1)))
            s -= hf.rod((a, y0 - 20, b), Y, 30, 3.4)
        out[f"brake_resistor_{k}"] = (s, style.COPPER, ())
    for i, (a, b) in enumerate(holes[i] for pair in ears for i in pair):
        q = hf.rod((a, y0 - foot, b), Y, 20, 3)                 # one length with the boards since 31 Dec 2026; 16 was enough
        out[f"screw_res_{i}"] = (q + hf.rod((a, y0 - foot, b), inward, 1.8, 5.7), dark, (f"nut_res_{i}",))
        out[f"nut_res_{i}"] = (hf.rod((a, n["plate_out"], b), Y, 4, 6) - hf.rod((a, n["plate_out"] - 1, b), Y, 6, 2.9), dark, (f"screw_res_{i}",))
    return out


def one_side(hand=1):
    """name -> (shape, colour, names it may enter), drawn as the left side. hand=-1: as the right side needs it before it is mirrored; only the resistors differ."""
    n = numbers()
    r, out, inward, dark = n["r"], {}, (0, -1, 0), style.DARK
    out["drive_plate"] = (drive_plate(), PLATE_COL, ())
    out["motor_plate"] = (motor_plate(), PLATE_COL, ())
    out["brake_plate"] = (brake_plate(), PLATE_COL, ())
    out["outer_plate"] = (outer_plate(), PLATE_COL, ())
    out["pillow_block_outer"] = (block(n["outer"]), style.METAL, ())
    out["pillow_block_inner"] = (block(n["inner"]), style.METAL, ())
    length, d, _ = n["motor"]
    body = hf.rod((0, n["face"], r), inward, 17, 36.0) + hf.rod((0, n["face"] - 17, r), inward, length - 17, d)
    out["gearmotor"] = (body, style.MOTOR, ())
    bore = n["shaft"]["diameter"]
    out["axle"] = (hf.rod((0, n["face"], r), Y, n["shaft"]["length"], bore), style.METAL, ("gearmotor",))
    d_brake, l_brake = n["brake"]
    out["brake"] = (tube((0, n["brake_in"], r), Y, l_brake, d_brake, bore), "#D9534F", ())
    out["brake_cover"] = (brake_cover(), "#F2C200", ())
    d_out, wide, shim = n["collar"]                                            # against the outer bearing: the wheel cannot go out
    out["shim_collar"] = (tube((0, n["outer"] - shim, r), Y, shim, 10, bore), style.METAL, ())
    out["collar"] = (tube((0, n["outer"] - shim - wide, r), Y, wide, d_out, bore), dark, ())
    out["ring_hub"] = (tube((0, n["outer"] + n["t"], r), Y, n["ring"], 10, bore), style.METAL, ())      # and the hub: it cannot go in
    for i, (x, z) in enumerate(corners(*n["posts"])):                          # the four long ones, outside the brake
        z += r
        head = n["outer_plate"] + n["thin"]
        out[f"spacer_brake_{i}"] = (tube((x, n["brake_in"], z), Y, n["spacer"], 6, 4.1), style.METAL, ())
        out[f"spacer_block_{i}"] = (tube((x, n["inner"], z), Y, n["t"], 6, 4.1), style.METAL, ())
        out[f"screw_drive_{i}"] = (hf.rod((x, head, z), inward, n["screw"], 4) + hf.rod((x, head, z), Y, 4, 7), dark, (f"nut_drive_{i}",))
        out[f"nut_drive_{i}"] = (nut(x, n["plate_in"], z, inward), dark, (f"screw_drive_{i}",))
    d1, d2, t = LOCK_M4
    for i, (x, z) in enumerate(block_points()):                                # the inner block, from the motor's side, into the brake plate's threads
        z, seat = z + r, n["plate_in"] - t
        out[f"washer_blockin_{i}"] = (tube((x, seat, z), Y, t, d1, d2), style.METAL, ())
        out[f"screw_blockin_{i}"] = (hf.rod((x, seat, z), Y, n["block_screw"][0], 4) + hf.rod((x, seat, z), inward, 4, 7), dark, ("brake_plate",))
    for i, (x, z) in enumerate(corners(n["half"], n["half"])):                 # the outer block on its plate
        z += r
        out[f"screw_blockout_{i}"] = (flat_head((x, n["outer_plate"], z), Y, n["block_screw"][1]), dark, (f"nut_blockout_{i}",))
        out[f"nut_blockout_{i}"] = (nut(x, n["outer"] + n["t"], z, Y), dark, (f"screw_blockout_{i}",))
    for i, (x, z) in enumerate(MOTOR_SCREWS):
        out[f"screw_motor_{i}"] = (flat_head((x, n["inner"], r + z), inward, 10), dark, ("gearmotor",))
    for i, (x, z) in enumerate(brake_points()):
        stick = load_components()["power"]["brake"]["screw_out"]              # the brake's own M4 x 8. The one at 225 degrees meets the block's corner: file it 1 mm shorter
        length = 8.0 if abs(z) > n["size"][2] / 2 or abs(x) > n["size"][0] / 2 else 7.0
        stick -= 8.0 - length
        out[f"screw_brake_{i}"] = (hf.rod((x, n["brake_in"] - stick, r + z), Y, length, 4) + hf.rod((x, n["brake_in"] - stick + length, r + z), Y, 4, 7), dark, ("brake", "brake_plate"))
    out.update(resistors(n, hand))
    for i, x in enumerate(RAIL_SCREWS):
        seat = n["plate_in"] - hf.WEDGE_T
        out[f"washer_plate_{i}"] = (tube((x, seat, n["rail_z"]), Y, hf.WEDGE_T, 9, 5.4), style.METAL, ())
        s = hf.rod((x, seat, n["rail_z"]), Y, RAIL_SCREW, 5) + hf.rod((x, seat, n["rail_z"]), (0, -1, 0), 2.75, 9.5)
        out[f"screw_plate_{i}"] = (s, style.DARK, ("lower_rail",))
    for i, x in enumerate(TIE_X):
        s = hf.rod((x, n["plate_out"], TIE_Z), (0, -1, 0), TIE_SCREW, hf.END_D) + hf.rod((x, n["plate_out"], TIE_Z), Y, hf.END_HEAD[1], hf.END_HEAD[0])
        out[f"screw_tie_{i}"] = (s, style.DARK, (f"tie_rail_{i}",))
    # caster: its plate stays still, the fork below it swivels (caster.py)
    px, py = n["pin"][0], hf.caster_rail_y() + hf.CASTER_BOLTS[1] / 2           # within 1 mm of params caster.pin_y
    z0, (cx, cy, ct) = n["rail_z"] - 10, CASTER_PLATE
    plate = bd.fillet(hf.ext(px - cx / 2, px + cx / 2, py - cy / 2, py + cy / 2, z0 - ct, z0).edges().filter_by(bd.Axis.Z), 4)
    for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, -1), (-1, 1))):
        x, y = px + sx * hf.CASTER_BOLTS[0] / 2, py + sy * hf.CASTER_BOLTS[1] / 2
        plate -= hf.rod((x, y, z0 - ct - 1), Z, ct + 2, 8.5)
        w, across = CASTER_WASHER                                # it covers the 8.5 mm hole; 4.7 mm in the slot with a 4 mm plate
        out[f"washer_caster_{i}"] = (hf.rod((x, y, z0 - ct - w), Z, w, across) - hf.rod((x, y, z0 - ct - w - 1), Z, w + 2, 5.3), style.METAL, ())
        s = hf.rod((x, y, z0 - ct - w), Z, CASTER_SCREW, 5) + hf.rod((x, y, z0 - ct - w), (0, 0, -1), 2.75, 9.5)
        out[f"screw_caster_{i}"] = (s, style.DARK, ("lower_rail", "caster_rail"))
    out["caster_plate"] = (plate, style.METAL, ())
    return out


def build():
    """Both sides and the two ties: parts and, per part, the parts it may enter (a screw in its thread)."""
    n = numbers()
    parts, allowed = {}, {}
    for name, sign in (("left", 1), ("right", -1)):
        for key, (shape, colour, into) in one_side(sign).items():
            s = shape if sign > 0 else bd.mirror(shape, about=bd.Plane.XZ)
            full = f"{key}_{name}"
            parts[full] = hf.named(s.moved(bd.Location()), full, colour)
            allowed[full] = {i if i.startswith("tie_rail") else f"{i}_{name}" for i in into}
    for i, x in enumerate(TIE_X):
        key = f"tie_rail_{i}"
        parts[key] = hf.named(hf.ext(x - 10, x + 10, -n["plate_in"], n["plate_in"], TIE_Z - 10, TIE_Z + 10), key, style.ALU)
        allowed[key] = set()
    for screw, a, b in ((n["screw"], n["plate_in"], n["outer"]),
                        (n["block_screw"][1], n["outer_plate"], n["outer"] + n["t"])):
        assert 5 <= screw - (b - a) <= 10, (screw, b - a)            # through the 5 mm lock nut
    short = n["brake_in"] - (n["plate_in"] - LOCK_M4[2] + n["block_screw"][0])
    assert 0 <= short <= 0.8, short                                  # nearly the whole thread, and never into the brake
    return parts, allowed


@model
def print_brake_cover():
    """Standing on its end, as it is printed."""
    n = numbers()
    s = (bd.Rot(90, 0, 0) * bd.Pos(0, 0, -n["r"]) * brake_cover())
    b = s.bounding_box()
    return hf.named((bd.Pos(0, 0, -b.min.Z) * s).moved(bd.Location()), "print_brake_cover", "#F2C200")


@model
def drive_side_cut():
    """The left side cut open along the axle, wheel included: a picture for the build guide."""
    from cad.build123d import leaves

    from cart import place_links
    keep = hf.ext(0, 300, 30, 300, -10, 215)
    kids = []
    for name, (s, colour, _) in one_side().items():
        if name.startswith(("caster", "screw_caster", "washer_caster")):
            continue
        c = s if name == "axle" else s - keep
        if c.volume > 0.01:
            kids.append(hf.named(c.moved(bd.Location()), name, colour))
    for leaf in leaves(next(sh for lbl, sh in place_links() if lbl == "wheel_left")):
        c = leaf - keep
        if c.volume > 0.01:
            c.label, c.color = leaf.label, leaf.color
            kids.append(c)
    rail = hf.rails()["lower_rail_left"][0] - keep
    rail.label, rail.color = "lower_rail_left", bd.Color(style.ALU)
    return bd.Compound(children=[*kids, rail], label="drive_side_cut")


@model
def drive_mount():
    """The drive on its own, with the rails it sits on."""
    return hf.with_rails(build()[0], ("lower", "caster_rail"), "drive_mount")


if __name__ == "__main__":
    print(numbers())
    drive_mount()
    drive_side_cut()
    print_brake_cover()
