# /// script
# dependencies = ["pyyaml"]
# ///
"""The two anti-tip wheels ahead of the drive axle, their arms, and the bumper bar with its foam. PROVISIONAL (D-031).

Package S30 of the mechanical review of 25 Dec 2026 (docs/reports/2026-12-25-anti-tip-s30/): two small free wheels, off the ground,
catch the cart when it pitches forward. Ninth round (docs/reports/2026-12-25-cad-round-9/): each arm now holds on its own and no joint
needs friction to carry the wheel's load. Per side:
- the arm, one flat 1/4 in plate on the OUTER face of the lower rail, clamped by M5 screws and slot nuts like a drive plate;
- a lug at its rear end rises over the rail, and a 20 mm offcut of rail screwed to it lies ON the rail: when the wheel is pushed up the arm's
  rear end wants to go down, and this block stops it (a positive stop);
- the web, a flat 1/8 in plate across the cart on the frame's FRONT face: one M6 into the side rail's tapped end (a screw in a hole, so it holds
  without friction), four M5 into the front cross rail's slot. Two tabs of the web pass through slots in the arm and one M5 with a nut caught
  in the web pulls the two together. The web carries the wheel's load into the rail's end and keeps the arm from bending sideways;
- the wheel, a disc of acetal, turns on an M8 screw that a thin nut clamps to the arm.
A piece of 20 x 20 rail joins the two arms in front, one M6 into each tapped end, and carries the foam bumper: foam, not an arm's edge, is what
meets a leg. Numbers: params/cart.yaml anti_tip (where the wheels are) and params/components.yaml anti_tip (arm, web, axle). Drawn for the left
side and mirrored. Millimetres, base_link.

hand_sum() is the strength sum by hand, redone from the params on every run. Simulation and drawing only: nothing made or tested.
"""
import math

import build123d as bd
from cad import model  # pyright: ignore[reportAttributeAccessIssue] - this is the installed cad tool; pyright takes it for this repo's cad/ folder

import hybrid_frame as hf
from components import load as load_components
from hybrid_frame import tube
from lib import params, style

Y = (0, 1, 0)
PLATE_COL = "#6FA8DC"
SLOT_Z = 10.0              # the rail's outer slot, above the rail's underside
SCREW = 12.0               # M5 on a wedge washer: arm to the rail's slot
END_SCREW = 16.0           # M6: arm to the bar's end, lug to its block, web to the side rail's end (the rail's bore is 5 mm, tapped M6)
CLEAT_SCREW = 16.0         # M5 with a lock nut: arm and web to the cleat
WEB_SCREW = 8.0            # M5: web to the front cross rail's slot
REAR_CUT = (26.0, 19.0)    # the arm's lower rear corner is cut away, along x and up: a finger (25 mm) between the turning tyre and the arm goes free. 12 mm until 30 Dec 2026
BLOCK = 20.0               # length of the rail offcut on the lug
ARM_HOLES = ((143.0, 166.0, 36.5),)     # x, z, across: a hole that only saves weight, 18 g an arm, with the hole saw of the drive plates (31 Dec 2026, room for the near sensors). Nearer the wheel none: two more there made the arm 2.2 times weaker (finite elements)
WEB_HOLE = (150.0, 165.0, 36.5)     # y, z, across: the same in the web, 9 g
CLEAT_ANGLE = (31.75, 3.175)   # 1-1/4 x 1-1/4 x 1/8 in angle, 6061-T6: sold by the foot
YIELD_6061 = 275.0         # MPa, 6061-T6, handbook
BOLT_YIELD = 940.0         # MPa, class 10.9: the axle screw
M5_YIELD = 640.0           # MPa, class 8.8: every M5
M5_AREA, M6_AREA, M8_ROOT = 14.2, 20.1, 6.83   # mm2 stress area of M5; mm, diameter of the M8 thread's stress area (36.6 mm2)
M5_PRELOAD_N = 4000.0      # ASSUMED: an M5 slot nut tightened to 4 N.m, F = T / (0.2 d): the cheap rail's alloy is softer (5 N.m until 29 Dec). Nobody gives a torque for it: try one nut in a scrap first
SLIP_MU = 0.15             # ASSUMED: oiled or anodised aluminium on aluminium, low end
SLOT_LIP = (1.8, 145.0)    # ASSUMED: thickness of the slot's lip the screw would bear on if it slipped, and what it bears (MPa, 6063-T5 yield, handbook; 200 for the dearer rail until 29 Dec)
SIDE_MU = 0.6              # tyre on concrete, sideways, as the review's grip


def numbers():
    p, c = params.load(), load_components()["anti_tip"]
    a, w, f = p["anti_tip"], p["anti_tip"]["wheel"], p["body"]["frame"]
    thick, high = (params.mm(p["body"]["bumper"][k]) for k in ("thickness", "height"))
    n = {"x": params.mm(a["axle_x"]), "y": params.mm(a["axle_y"]), "r": params.mm(w["radius"]), "w": params.mm(w["width"]),
         "t": c["arm"]["thickness"], "rail_x": c["arm"]["rail_x"], "screws_x": c["arm"]["screws_x"], "edge": c["arm"]["edge"], "leg": c["arm"]["leg"],
         "lug": c["arm"]["lug"], "web": c["web"], "axle": c["axle"], "load": c["design_load_n"], "peak": c["peak_load_n"], "half": params.mm(f["y"]) / 2, "z0": params.mm(f["z_min"]), "front": params.mm(f["x_max"]),
         "foam": (thick, high), "bar_z": c["bar_z"]}
    n["z"] = params.mm(a["clearance"]) + n["r"]                                   # the axle's height
    n["bar_x"] = params.mm(p["footprint"]["x_max"]) - thick - hf.RAIL / 2          # the foam's face is the cart's front
    ax = n["axle"]
    n["wheel_y"] = n["half"] - ax["clamp_washer"][1] - ax["jam_nut"] - ax["washer"] - ax["hub"] / 2       # where the stack on the bolt puts the wheel
    assert abs(n["wheel_y"] - n["y"]) < 0.5, (n["wheel_y"], n["y"])               # params/cart.yaml must say the same
    n["web_x"] = (n["front"], n["front"] + c["web"]["thickness"])                 # the web lies on the frame's front face
    assert n["rail_x"][1] <= n["front"] and all(n["rail_x"][0] + 8 <= x <= n["rail_x"][1] - 8 for x in n["screws_x"])
    assert n["bar_z"] - hf.RAIL / 2 >= n["z"] + n["r"] + 5, "the bumper bar is less than 5 mm above the anti-tip wheels"
    return n


def outline():
    """The arm's outer edge, x and z, clockwise from its rear top corner."""
    n = numbers()
    (x0, x1), top, low, e = n["rail_x"], n["z0"] + hf.RAIL, n["z0"], n["edge"]
    nose = max(n["bar_x"] + hf.RAIL / 2, n["x"] + e)                              # flush with the bar's front face; below the bar it slopes back to the axle
    ax, az = REAR_CUT
    (l0, l1), lz = n["lug"]["x"], n["lug"]["z"]                                   # the lug over the rail, at the rear
    return [(l0, lz), (l1, lz), (l1 + 6, top), (x1, top), (nose, n["bar_z"] + hf.RAIL / 2 + 4), (nose, n["bar_z"] - hf.RAIL / 2 - 4), (n["x"] + e, n["z"] - e), (n["x"] - e, n["z"] - e), (x0 + 42, low), (x0 + ax, low), (x0, low + az)]


def web_parts():
    """Where the web's cleat and screws are: all from params/components.yaml anti_tip web."""
    n = numbers()
    w = n["web"]
    c = w["cleat"]
    return {"cleat_z": c["z"], "web_z": c["web_screws_z"], "arm_z": c["arm_screws_z"], "web_y": n["half"] - c["hole"], "arm_x": n["web_x"][1] + c["hole"],
            "screws_y": w["screws_y"], "end_y": n["half"] - hf.RAIL / 2, "mid_x": sum(n["web_x"]) / 2, "slot_z": n["z0"] + SLOT_Z}


def arm():
    """One flat plate, standing in the XZ plane on the rail's outer face (left side)."""
    n, w = numbers(), web_parts()
    y0, t = n["half"], n["t"]
    face = bd.Plane.XZ * bd.Polygon(*outline(), align=None)
    s = bd.Pos(0, y0, 0) * bd.extrude(face, t, dir=Y)
    s = bd.fillet(s.edges().filter_by(bd.Axis.Y), 4)
    assert not n["leg"], "a window in the arm was not studied: leave leg at 0"
    cuts = [((x, n["z0"] + SLOT_Z), 5.3) for x in n["screws_x"]] + [((n["x"], n["z"]), n["axle"]["diameter"] + 0.2), ((n["bar_x"], n["bar_z"]), hf.END_HOLE)]
    cuts += [((n["lug"]["block_x"], n["z0"] + hf.RAIL + BLOCK / 2), hf.END_HOLE)] + [((w["arm_x"], z), 5.3) for z in w["arm_z"]]
    cuts += [((x, z), d) for x, z, d in ARM_HOLES]
    for (x, z), d in cuts:
        s -= hf.rod((x, y0 - 1, z), Y, t + 2, d)
    assert len(s.solids()) == 1
    return s


def web():
    """The web: a flat plate in the YZ plane on the frame's front face (left side). A strip along the front cross rail and a gusset down beside the arm."""
    n, w = numbers(), web_parts()
    c = n["web"]
    (x0, x1), h, top, low = n["web_x"], n["half"], n["z0"] + hf.RAIL - 2, n["z0"]
    pts = [(c["y_in"], top), (h, top), (h, c["gusset"][1]), (h - 2 * c["cleat"]["hole"], c["gusset"][1]), (c["gusset"][0], low), (c["y_in"], low)]      # y, z
    face = bd.Plane(origin=(x0, 0, 0), x_dir=Y, z_dir=(1, 0, 0)) * bd.Polygon(*pts, align=None)
    s = bd.extrude(face, x1 - x0, dir=(1, 0, 0))
    s = bd.fillet(s.edges().filter_by(bd.Axis.X), 3)
    for y, z in [(y, w["slot_z"]) for y in (w["end_y"], *w["screws_y"])] + [(w["web_y"], z) for z in w["web_z"]]:
        s -= hf.rod((x0 - 1, y, z), (1, 0, 0), x1 - x0 + 2, hf.END_HOLE if y == w["end_y"] else 5.3)
    s -= hf.rod((x0 - 1, *WEB_HOLE[:2]), (1, 0, 0), x1 - x0 + 2, WEB_HOLE[2])
    assert len(s.solids()) == 1
    return s


def cleat(holes=True):
    """A piece of 1-1/4 x 1-1/4 x 1/8 in angle standing in the corner between the web's front face and the arm's inner face."""
    n, w = numbers(), web_parts()
    leg, t = CLEAT_ANGLE
    x0, h, (z0, z1) = n["web_x"][1], n["half"], w["cleat_z"]
    s = hf.ext(x0, x0 + t, h - leg, h, z0, z1) + hf.ext(x0, x0 + leg, h - t, h, z0, z1)
    if holes:
        for z in w["web_z"]:
            s -= hf.rod((x0 - 1, w["web_y"], z), (1, 0, 0), t + 2, 5.3)
        for z in w["arm_z"]:
            s -= hf.rod((w["arm_x"], h - t - 1, z), Y, t + 2, 5.3)
    return s


def block():
    """A 20 mm offcut of rail, its tapped end against the lug, lying on the rail."""
    n = numbers()
    x, z = n["lug"]["block_x"], n["z0"] + hf.RAIL
    return hf.ext(x - hf.RAIL / 2, x + hf.RAIL / 2, n["half"] - BLOCK, n["half"], z, z + hf.RAIL)


def hexagon(start, way, high, across, bore=0.0):
    at = bd.Plane(origin=start, x_dir=(0, 0, 1) if abs(way[0]) > 0.5 else (1, 0, 0), z_dir=way) * bd.RegularPolygon(across / 2, 6, major_radius=False)
    s = bd.extrude(at, high, dir=way)
    return s - hf.rod(tuple(a - b for a, b in zip(start, way)), way, high + 2, bore) if bore else s


def button(seat, way, length):
    """An M5 button-head screw: seat = under the head, way = the way it goes in."""
    return hf.rod(seat, way, length, 5) + hf.rod(seat, tuple(-v for v in way), 2.75, 9.5)


def end_button(seat, way):
    """An M6 button-head screw into a rail's tapped end."""
    return hf.rod(seat, way, END_SCREW, hf.END_D) + hf.rod(seat, tuple(-v for v in way), hf.END_HEAD[1], hf.END_HEAD[0])


def one_side():
    """name -> (shape, colour, names it may enter), left side."""
    n, w = numbers(), web_parts()
    ax, y0, t, inward = n["axle"], n["half"], n["t"], (0, -1, 0)
    d, x, z = ax["diameter"], n["x"], n["z"]
    out = {"plate_antitip": (arm(), PLATE_COL, ()), "plate_antitip_web": (web(), PLATE_COL, ()), "antitip_block": (block(), style.ALU, ()), "antitip_cleat": (cleat(), style.ALU, ())}
    seat = y0 + t + hf.WEDGE_T
    for i, sx in enumerate(n["screws_x"]):                                        # as a drive plate's screws, from outside
        out[f"washer_antitip_{i}"] = (tube((sx, y0 + t, n["z0"] + SLOT_Z), Y, hf.WEDGE_T, 9, 5.4), style.METAL, ())
        out[f"screw_antitip_{i}"] = (button((sx, seat, n["z0"] + SLOT_Z), inward, SCREW), style.DARK, ("lower_rail",))
    sx, sz = n["lug"]["block_x"], n["z0"] + hf.RAIL + BLOCK / 2                   # the lug's screw into its block
    out["screw_atlug"] = (end_button((sx, y0 + t, sz), inward), style.DARK, ("antitip_block",))
    at = CLEAT_ANGLE[1]
    for i, sz in enumerate(w["arm_z"]):                                           # arm to cleat: head outside, lock nut on the cleat's leg
        out[f"screw_atca_{i}"] = (button((w["arm_x"], y0 + t, sz), inward, CLEAT_SCREW), style.DARK, (f"nut_atca_{i}",))
        out[f"nut_atca_{i}"] = (hexagon((w["arm_x"], y0 - at - 5, sz), Y, 5, 8.0, 4.2), style.DARK, (f"screw_atca_{i}",))
    wx0, wx1 = n["web_x"]
    for i, sz in enumerate(w["web_z"]):                                           # cleat to web: head on the cleat, lock nut behind the web
        out[f"screw_atcw_{i}"] = (button((wx1 + at, w["web_y"], sz), (-1, 0, 0), CLEAT_SCREW), style.DARK, (f"nut_atcw_{i}",))
        out[f"nut_atcw_{i}"] = (hexagon((wx0 - 5, w["web_y"], sz), (1, 0, 0), 5, 8.0, 4.2), style.DARK, (f"screw_atcw_{i}",))
    # the web on the frame's front face: one screw into the side rail's tapped end, the others into the cross rail's slot
    face = n["web_x"][1]
    for i, sy in enumerate([w["end_y"], *w["screws_y"]]):
        key = "atwebend" if i == 0 else f"atweb_{i - 1}"
        at0 = (face, sy, w["slot_z"])
        out[f"screw_{key}"] = (end_button(at0, (-1, 0, 0)) if i == 0 else button(at0, (-1, 0, 0), WEB_SCREW), style.DARK, ("lower_rail",) if i == 0 else ("lower_cross_2",))
    # along the axle screw, from outside in: head, large washer, arm, large washer, thin nut (clamps the screw to the arm between the two large
    # washers, which spread the wheel's leverage over the plate), washer, the wheel's hub, washer, lock nut left just free
    wsh, (big, cw) = ax["washer"], ax["clamp_washer"]
    head = y0 + t + cw
    bolt = hf.rod((x, head, z), inward, ax["length"], d) + hexagon((x, head, z), Y, 5.3, 13.0)
    out["antitip_axle"] = (bolt, style.DARK, ())
    out["washer_antitip_axle_out"] = (tube((x, y0 + t, z), Y, cw, big, d + 0.4), style.METAL, ())
    out["washer_antitip_axle_in"] = (tube((x, y0 - cw, z), Y, cw, big, d + 0.4), style.METAL, ())
    y = y0 - cw - ax["jam_nut"]
    out["nut_antitip_jam"] = (hexagon((x, y, z), Y, ax["jam_nut"], 13.0, d), style.DARK, ())
    out["washer_antitip_axle_a"] = (tube((x, y - wsh, z), Y, wsh, 16.0, d + 0.4), style.METAL, ())
    y -= wsh + ax["hub"]
    wheel = tube((x, y, z), Y, ax["hub"], ax["hub_diameter"], d + 0.2) + tube((x, n["wheel_y"] - n["w"] / 2, z), Y, n["w"], 2 * n["r"], d + 0.2)
    out["antitip_wheel"] = (wheel, style.TYRE, ())
    out["washer_antitip_axle_b"] = (tube((x, y - wsh, z), Y, wsh, 16.0, d + 0.4), style.METAL, ())
    y -= wsh + ax["lock_nut"]
    out["nut_antitip_lock"] = (hexagon((x, y, z), Y, ax["lock_nut"], 13.0, d), style.DARK, ())
    assert head - ax["length"] <= y - 1.5, "the axle screw is too short for its lock nut"
    out["screw_bar"] = (end_button((n["bar_x"], y0 + t, n["bar_z"]), inward), style.DARK, ("bumper_bar",))
    return out


def build():
    """Both sides, the bar and the foam: parts and, per part, the parts it may enter."""
    n = numbers()
    parts, allowed = {}, {}
    shared = ("bumper_bar", "lower_cross_2")
    for name, sign in (("left", 1), ("right", -1)):
        for key, (shape, colour, into) in one_side().items():
            s = shape if sign > 0 else bd.mirror(shape, about=bd.Plane.XZ)
            full = f"{key}_{name}"
            parts[full] = hf.named(s.moved(bd.Location()), full, colour)
            allowed[full] = {i if i in shared else f"{i}_{name}" for i in into}
    bx, bz, h, r = n["bar_x"], n["bar_z"], n["half"], hf.RAIL / 2
    parts["bumper_bar"] = hf.named(hf.ext(bx - r, bx + r, -h, h, bz - r, bz + r), "bumper_bar", style.ALU)
    thick, high = n["foam"]
    wide = h + n["t"]                                                             # over the arms' front edges too
    parts["bumper_foam"] = hf.named(hf.ext(bx + r, bx + r + thick, -wide, wide, bz - high / 2, bz + high / 2), "bumper_foam", style.BLACK)
    allowed["bumper_bar"], allowed["bumper_foam"] = set(), set()
    return parts, allowed


def hand_sum():
    """One arm ALONE (no bar, no help from the other side) under the peak load straight up at its wheel together with the sideways grip of that
    load, either way. No friction is counted where a part bears on another: the lug's block on the rail, the screw in the rail's end. Friction is
    counted, and said so, for the web's four screws in the cross rail's slot. Returns loads and factors; checks.py fails a factor under its limit."""
    n, w = numbers(), web_parts()
    P, t = n["peak"], n["t"]
    side = SIDE_MU * P
    xe, xb = w["mid_x"], n["lug"]["block_x"]
    # straight up: the arm is a lever on two stops, the block on the rail (rear, pushed down) and the web's screw in the rail's end (front, pushed up)
    r_block = P * (n["x"] - xe) / (xe - xb)
    r_end = P + r_block
    m5_shear, m6_shear = (0.577 * M5_YIELD * a for a in (M5_AREA, M6_AREA))      # N, one screw class 8.8 in shear, at yield
    # sideways: the wheel's grip, at the ground, and the wheel standing beside the plate turn the arm about the rail; the web takes that in its own plane
    drop = n["z0"] + SLOT_Z - (n["z"] - n["r"])                                   # screw line down to where the wheel touches
    offset = n["half"] + t / 2 - n["wheel_y"]
    turn = side * drop + P * offset                                               # N.mm about the screw line
    arms = [w["end_y"] - y for y in w["screws_y"]]
    worst = turn * max(arms) / sum(a * a for a in arms)                           # the innermost slot screw, about the screw in the rail's end
    end_all = r_end + turn * sum(arms) / sum(a * a for a in arms)                 # the end screw: the lift and its share of the turning, the same way
    lip = 5.0 * SLOT_LIP[0] * SLOT_LIP[1]
    # the arm between the web and the wheel: bent sideways and twisted, as a flat bar
    pts = outline()
    def edge(i, x):                                                               # z on the outline's edge from point i to i + 1
        (x0, z0), (x1, z1) = pts[i], pts[i + 1]
        return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    high = edge(3, n["web_x"][1]) - edge(7, n["web_x"][1])                        # the arm's height at the web
    bend = side * (n["x"] - n["web_x"][1]) / (high * t ** 2 / 6)
    twist = 3 * (side * ((edge(3, xe) + edge(7, xe)) / 2 - (n["z"] - n["r"])) + P * offset) / (high * t ** 2)
    mises = math.sqrt(bend ** 2 + 3 * twist ** 2)
    c = n["web"]
    web_high = (n["z0"] + hf.RAIL - 2) - c["gusset"][1]                          # the web's height beside the arm
    web_bend = turn / (c["thickness"] * web_high ** 2 / 6)
    # the cleat between arm and web: its four screws in shear from the lift, and the lower arm screw pulled when the wheel is pushed outward (the arm leans on the web's top)
    cleat_shear = end_all / 2
    pull = turn / (n["z0"] + hf.RAIL - 2 - min(w["arm_z"]))
    leg_t = CLEAT_ANGLE[1]
    cleat_bend = 6 * pull * (c["cleat"]["hole"] - leg_t) / ((w["cleat_z"][1] - w["cleat_z"][0]) * leg_t ** 2)      # the leg bent between its screw and the corner
    lever = n["half"] - n["wheel_y"]
    bolt = P * lever / (math.pi * M8_ROOT ** 3 / 32)
    wheel = params.load()["anti_tip"]["wheel"]
    f = {"block_screw_shear": m6_shear / r_block, "end_screw_shear": m6_shear / end_all, "end_screw_bearing_in_the_web": 1.5 * YIELD_6061 * hf.END_D * c["thickness"] / end_all,
         "web_screws_before_one_slips": SLIP_MU * M5_PRELOAD_N / worst, "slot_lip_if_they_slip": lip / worst,
         "arm_between_web_and_wheel": YIELD_6061 / mises, "web_in_its_plane": YIELD_6061 / web_bend, "cleat_screws_shear": m5_shear / cleat_shear,
         "cleat_screw_pulled": M5_YIELD * M5_AREA / pull, "cleat_leg_bent": YIELD_6061 / cleat_bend, "axle_screw": BOLT_YIELD / bolt}
    return {"load_n": P, "sideways_n": round(side), "design_load_n": n["load"],
            "block_on_the_rail_n": round(r_block), "screw_in_the_rail_end_n": round(end_all), "turning_about_the_rail_nm": round(turn / 1000, 1),
            "worst_web_screw_n": round(worst), "arm_mpa": round(mises, 1), "web_mpa": round(web_bend, 1), "axle_screw_mpa": round(bolt, 1), "cleat_screw_pull_n": round(pull), "cleat_leg_mpa": round(cleat_bend, 1),
            "factors": {k: round(v, 2) for k, v in f.items()}, "least_factor": round(min(f.values()), 2), "least_is": min(f, key=lambda k: f[k]),
            "wheel_static_rating_n": wheel["rated_load_n"], "wheel_static_over_peak": round(wheel["rated_load_n"] / P, 2),
            "wheel_rolling_rating_n": wheel["rolling_load_n"], "wheel_rolling_over_peak": round(wheel["rolling_load_n"] / P, 2),
            "assumed": {"m5_preload_n": M5_PRELOAD_N, "slip_friction": SLIP_MU, "slot_lip_mm_mpa": SLOT_LIP, "sideways_grip": SIDE_MU, "m5_class": "8.8", "axle_screw_class": "10.9"}}


FOAM_KG = 0.036        # the strip the shops sell: EPDM, 3/4 x 5/8 in, 413 mm long, 18 lb/ft3 by the seller (30 Dec 2026). 15 x 20 mm at 60 kg/m3 was drawn, 7 g


def weigh():
    """kg and middle (x, z) of what this file adds, for tools/placement_search.py. The wheel's weight is the maker's; screws and nuts as steel."""
    parts, _ = build()
    wheel = params.load()["anti_tip"]["wheel"]["mass"]
    items = []
    for k, s in parts.items():
        c = s.center(bd.CenterOf.MASS)
        kg = wheel if k.startswith("antitip_wheel") else s.volume * hf.RHO["6061"] if k.startswith("antitip_cleat") else hf.RAIL_KG_M * 2 * numbers()["half"] / 1000 if k == "bumper_bar" else hf.RAIL_KG_M * BLOCK / 1000 if k.startswith("antitip_block") else \
            s.volume * (hf.RHO["6061"] if k.startswith("plate_") else FOAM_KG / s.volume if k == "bumper_foam" else 7.85e-6)
        items.append((k, kg, c.X, c.Z))
    slot_nuts = 0.0023 * 2 * (len(numbers()["screws_x"]) + len(numbers()["web"]["screws_y"]))      # typical
    m = sum(i[1] for i in items)
    return {"kg": round(m + slot_nuts, 3), "x": round(sum(i[1] * i[2] for i in items) / m, 1), "z": round(sum(i[1] * i[3] for i in items) / m, 1),
            "arm_kg_each": round(parts["plate_antitip_left"].volume * hf.RHO["6061"], 3), "web_kg_each": round(parts["plate_antitip_web_left"].volume * hf.RHO["6061"], 3)}


@model
def anti_tip():
    """The arms, webs, wheels and bumper on their own, with the rails they hang on."""
    return hf.with_rails(build()[0], ("lower_rail", "lower_cross_2"), "anti_tip")


def study_rails():
    """The pieces of rail one arm is held by, for the strength study: the side rail under the arm and the front cross rail behind the web."""
    n = numbers()
    (x0, x1), z0, h = n["rail_x"], n["z0"], n["half"]
    side = hf.named(hf.ext(x0, x1, h - hf.RAIL, h, z0, z0 + hf.RAIL), "rail_piece", style.ALU)
    cross = hf.named(hf.ext(x1 - hf.RAIL, x1, n["web"]["y_in"] - 10, h - hf.RAIL, z0, z0 + hf.RAIL), "cross_rail_piece", style.ALU)
    return side, cross


def study_wheel():
    """A stand-in for the axle screw and the wheel, for the strength study only: a pin in the arm's hole and a block down to where the wheel touches
    the ground, so that a load on the block's underside reaches the arm with its true levers. Its own stress means nothing."""
    n = numbers()
    d, x, z = n["axle"]["diameter"] + 0.2, n["x"], n["z"]
    pin = hf.rod((x, n["half"] + n["t"], z), (0, -1, 0), n["half"] + n["t"] - n["wheel_y"] + n["w"] / 2, d)
    foot = hf.ext(x - 6, x + 6, n["wheel_y"] - n["w"] / 2, n["wheel_y"] + n["w"] / 2, z - n["r"], z)
    big, thick = n["axle"]["clamp_washer"]                                        # the two large washers that clamp the screw to the arm
    clamp = hf.rod((x, n["half"], z), (0, -1, 0), thick, big) + hf.rod((x, n["half"] + n["t"], z), Y, thick, big)
    return hf.named(pin + foot + clamp, "wheel_stand_in", style.DARK)


@model
def antitip_arm_on_rail():
    """ONE arm alone on its piece of rail, WITHOUT its web: what the eighth round had. For the strength study, to show what the web is for."""
    return bd.Compound(children=[hf.named(arm(), "antitip_arm", PLATE_COL), study_rails()[0], study_wheel()], label="antitip_arm_on_rail")


@model
def antitip_arm_and_web():
    """ONE arm alone with its web, its block and the two pieces of rail, no bar: for the strength study (docs/reports/2026-12-25-cad-round-9/fea/).
    The study bonds every face that touches, which is stiffer than screws: the hand sum is the check of the joints."""
    kids = [hf.named(arm(), "antitip_arm", PLATE_COL), hf.named(web(), "antitip_web", PLATE_COL), hf.named(cleat(holes=False), "antitip_cleat", style.ALU),
            hf.named(block(), "antitip_block", style.ALU), *study_rails(), study_wheel()]
    return bd.Compound(children=kids, label="antitip_arm_and_web")


if __name__ == "__main__":
    antitip_arm_on_rail()
    antitip_arm_and_web()
    print("hand sum", hand_sum())
    print("weight", weigh())
    anti_tip()
