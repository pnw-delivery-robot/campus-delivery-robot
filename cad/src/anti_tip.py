# /// script
# dependencies = ["pyyaml"]
# ///
"""The two anti-tip wheels ahead of the drive axle, their arms, and the bumper bar with its foam. PROVISIONAL (D-031).

Package S30 of the mechanical review of 25 Dec 2026 (docs/reports/2026-12-25-anti-tip-s30/): two small free wheels, off the ground,
catch the cart when it pitches forward. Per side one flat 1/4 in plate (the arm) lies on the OUTER face of the lower rail, held by
M5 x 14 screws and slot nuts like a drive plate. The wheel turns on a 5/16 in bolt that a thin nut clamps to the arm. A piece of
20 x 20 rail joins the two arms in front, one M5 into each tapped end like the tie rails, and carries the foam bumper: foam, not an
arm's edge, is what meets a leg, and the bar keeps the arms from bending sideways. Numbers: params/cart.yaml anti_tip (where the
wheels are) and params/components.yaml anti_tip (the arm). Drawn for the left side and mirrored. Millimetres, base_link.

hand_sum() is the strength sum by hand, redone from the params on every run. Simulation and drawing only: nothing made or tested.
"""
import math

import build123d as bd
from cad import model

import hybrid_frame as hf
from components import load as load_components
from lib import params, style

Y = (0, 1, 0)
PLATE_COL = "#6FA8DC"
SLOT_Z = 10.0              # the rail's outer slot, above the rail's underside
SCREW = (14.0, 20.0)       # M5: arm to rail, and arm to the bar's tapped end
YIELD_6061 = 275.0         # MPa, 6061-T6, handbook
BOLT_YIELD = 634.0         # MPa, SAE grade 5 (92 ksi)
M5_PRELOAD_N = 5000.0      # ASSUMED: an M5 slot nut tightened to 5 N.m, F = T / (0.2 d). Measure the torque the rail's maker allows
SLIP_MU = 0.15             # ASSUMED: oiled or anodised aluminium on aluminium, low end
SLOT_LIP = (1.8, 200.0)    # ASSUMED: thickness of the slot's lip the screw would bear on if it slipped, and what it bears (MPa, 6063-T5)
SIDE_MU = 0.6              # tyre on concrete, sideways, as the review's grip


def numbers():
    p, c = params.load(), load_components()["anti_tip"]
    a, w, f = p["anti_tip"], p["anti_tip"]["wheel"], p["body"]["frame"]
    thick, high = (params.mm(p["body"]["bumper"][k]) for k in ("thickness", "height"))
    n = {"x": params.mm(a["axle_x"]), "y": params.mm(a["axle_y"]), "r": params.mm(w["radius"]), "w": params.mm(w["width"]),
         "t": c["arm"]["thickness"], "rail_x": c["arm"]["rail_x"], "screws_x": c["arm"]["screws_x"], "edge": c["arm"]["edge"], "leg": c["arm"]["leg"],
         "axle": c["axle"], "load": c["design_load_n"], "peak": c["peak_load_n"], "half": params.mm(f["y"]) / 2, "z0": params.mm(f["z_min"]), "front": params.mm(f["x_max"]),
         "foam": (thick, high), "bar_z": c["bar_z"]}
    n["z"] = params.mm(a["clearance"]) + n["r"]                                   # the axle's height
    n["bar_x"] = params.mm(p["footprint"]["x_max"]) - thick - hf.RAIL / 2          # the foam's face is the cart's front
    ax = n["axle"]
    n["wheel_y"] = n["half"] - ax["jam_nut"] - ax["washer"] - ax["hub"] / 2       # where the stack on the bolt puts the wheel
    assert abs(n["wheel_y"] - n["y"]) < 0.5, (n["wheel_y"], n["y"])               # params/cart.yaml must say the same
    assert n["rail_x"][1] <= n["front"] and all(n["rail_x"][0] + 8 <= x <= n["rail_x"][1] - 8 for x in n["screws_x"])
    assert n["bar_z"] - hf.RAIL / 2 >= n["z"] + n["r"] + 5, "the bumper bar is less than 5 mm above the anti-tip wheels"
    return n


def outline():
    """The arm's outer edge, x and z, clockwise from its rear top corner."""
    n = numbers()
    (x0, x1), top, low, e = n["rail_x"], n["z0"] + hf.RAIL, n["z0"], n["edge"]
    nose = max(n["bar_x"] + hf.RAIL / 2, n["x"] + e)                              # flush with the bar's front face; below the bar it slopes back to the axle
    return [(x0, top), (x1, top), (nose, n["bar_z"] + hf.RAIL / 2 + 4), (nose, n["bar_z"] - hf.RAIL / 2 - 4), (n["x"] + e, n["z"] - e), (n["x"] - e, n["z"] - e), (x0 + 42, low), (x0, low)]


def arm():
    """One flat plate, standing in the XZ plane on the rail's outer face (left side)."""
    n = numbers()
    y0, t = n["half"], n["t"]
    face = bd.Plane.XZ * bd.Polygon(*outline(), align=None)
    s = bd.Pos(0, y0, 0) * bd.extrude(face, t, dir=Y)
    s = bd.fillet(s.edges().filter_by(bd.Axis.Y), 4)
    if n["leg"]:                                                                  # the window: the outline moved in by a leg's width, kept clear of the rail, the axle and the bar
        pts = outline()
        inner = bd.offset(bd.Polygon(*pts, align=None), -n["leg"], kind=bd.Kind.INTERSECTION)
        left, right, low, top = pts[6][0], n["bar_x"] - 20, n["z"] + 2.8 * n["edge"], n["z0"] - n["leg"] / 2
        keep = bd.Pos((left + right) / 2, (low + top) / 2) * bd.Rectangle(right - left, top - low)
        window = bd.Pos(0, y0 - 1, 0) * bd.extrude(bd.Plane.XZ * (inner & keep), t + 2, dir=Y)
        window = bd.fillet(window.edges().filter_by(bd.Axis.Y), 6)
        s -= window
    cuts = [((x, n["z0"] + SLOT_Z), 5.3) for x in n["screws_x"]] + [((n["x"], n["z"]), n["axle"]["diameter"] + 0.2), ((n["bar_x"], n["bar_z"]), 5.3)]
    for (x, z), d in cuts:
        s -= hf.rod((x, y0 - 1, z), Y, t + 2, d)
    assert len(s.solids()) == 1
    return s


def tube(start, way, length, d_out, d_in):
    return hf.rod(start, way, length, d_out) - hf.rod(start, way, length, d_in)


def hexagon(start, way, high, across, bore=0.0):
    at = bd.Plane(origin=start, x_dir=(1, 0, 0), z_dir=way) * bd.RegularPolygon(across / 2, 6, major_radius=False)
    s = bd.extrude(at, high, dir=way)
    return s - hf.rod(tuple(a - b for a, b in zip(start, way)), way, high + 2, bore) if bore else s


def one_side():
    """name -> (shape, colour, names it may enter), left side."""
    n = numbers()
    ax, y0, t, inward = n["axle"], n["half"], n["t"], (0, -1, 0)
    d, x, z = ax["diameter"], n["x"], n["z"]
    out = {"plate_antitip": (arm(), PLATE_COL, ())}
    for i, sx in enumerate(n["screws_x"]):                                        # as a drive plate's screws, from outside
        seat = y0 + t + hf.WEDGE_T
        out[f"washer_antitip_{i}"] = (tube((sx, y0 + t, n["z0"] + SLOT_Z), Y, hf.WEDGE_T, 9, 5.4), style.METAL, ())
        s = hf.rod((sx, seat, n["z0"] + SLOT_Z), inward, SCREW[0], 5) + hf.rod((sx, seat, n["z0"] + SLOT_Z), Y, 2.75, 9.5)
        out[f"screw_antitip_{i}"] = (s, style.DARK, ("lower_rail",))
    # along the bolt, from outside in: head, washer, arm, thin nut (clamps the bolt to the arm), washer, the wheel's hub, washer, lock nut left just free
    w = ax["washer"]
    head = y0 + t + w
    bolt = hf.rod((x, head, z), inward, ax["length"], d) + hexagon((x, head, z), Y, 5.3, 12.7)
    out["antitip_axle"] = (bolt, style.DARK, ())
    out["washer_antitip_axle_out"] = (tube((x, y0 + t, z), Y, w, 17.5, d + 0.4), style.METAL, ())
    y = y0 - ax["jam_nut"]
    out["nut_antitip_jam"] = (hexagon((x, y, z), Y, ax["jam_nut"], 12.7, d), style.DARK, ())
    out["washer_antitip_axle_a"] = (tube((x, y - w, z), Y, w, 17.5, d + 0.4), style.METAL, ())
    y -= w + ax["hub"]
    wheel = tube((x, y, z), Y, ax["hub"], ax["hub_diameter"], d + 0.2) + tube((x, n["wheel_y"] - n["w"] / 2, z), Y, n["w"], 2 * n["r"], d + 0.2)
    out["antitip_wheel"] = (wheel, style.TYRE, ())
    out["washer_antitip_axle_b"] = (tube((x, y - w, z), Y, w, 17.5, d + 0.4), style.METAL, ())
    y -= w + ax["lock_nut"]
    out["nut_antitip_lock"] = (hexagon((x, y, z), Y, ax["lock_nut"], 12.7, d), style.DARK, ())
    assert head - ax["length"] <= y - 1.5, "the axle bolt is too short for its lock nut"
    seat = y0 + t + hf.WEDGE_T                                                    # the bar's end screw
    out["washer_bar"] = (tube((n["bar_x"], y0 + t, n["bar_z"]), Y, hf.WEDGE_T, 9, 5.4), style.METAL, ())
    s = hf.rod((n["bar_x"], seat, n["bar_z"]), inward, SCREW[1], 5) + hf.rod((n["bar_x"], seat, n["bar_z"]), Y, 2.75, 9.5)
    out["screw_bar"] = (s, style.DARK, ("bumper_bar",))
    return out


def build():
    """Both sides, the bar and the foam: parts and, per part, the parts it may enter."""
    n = numbers()
    parts, allowed = {}, {}
    for name, sign in (("left", 1), ("right", -1)):
        for key, (shape, colour, into) in one_side().items():
            s = shape if sign > 0 else bd.mirror(shape, about=bd.Plane.XZ)
            full = f"{key}_{name}"
            parts[full] = hf.named(s.moved(bd.Location()), full, colour)
            allowed[full] = {i if i == "bumper_bar" else f"{i}_{name}" for i in into}
    bx, bz, h, r = n["bar_x"], n["bar_z"], n["half"], hf.RAIL / 2
    parts["bumper_bar"] = hf.named(hf.ext(bx - r, bx + r, -h, h, bz - r, bz + r), "bumper_bar", style.ALU)
    thick, high = n["foam"]
    wide = h + n["t"]                                                             # over the arms' front edges too
    parts["bumper_foam"] = hf.named(hf.ext(bx + r, bx + r + thick, -wide, wide, bz - high / 2, bz + high / 2), "bumper_foam", style.BLACK)
    allowed["bumper_bar"], allowed["bumper_foam"] = set(), set()
    return parts, allowed


def hand_sum():
    """The arm under the design load straight up at one wheel, and with the sideways grip of that load. Returns the numbers; factors under 1 fail."""
    n = numbers()
    F, t, sx = n["load"], n["t"], n["screws_x"]
    mid = sum(sx) / len(sx)
    moment = F * (n["x"] - mid)                                                   # N.mm, about the middle of the screws
    far = max(abs(x - mid) for x in sx)
    worst = moment * far / sum((x - mid) ** 2 for x in sx) + F / len(sx)          # the front screw: the moment's share and its part of the load
    lip = 5.0 * SLOT_LIP[0] * SLOT_LIP[1]
    offset = n["half"] + t / 2 - n["wheel_y"]                                     # wheel beside the plate: twists the arm
    pts = outline()
    neck = pts[1][0] + hf.RAIL * (pts[2][0] - pts[1][0]) / (pts[1][1] - pts[2][1]) - pts[6][0]      # the arm's width just under the rail
    z_plate = neck * t ** 2 / 6
    lever = n["z0"] - (n["z"] - n["r"])                                           # rail's underside down to the tyre's contact
    side = SIDE_MU * F
    bend = (F * offset + side * lever) / z_plate                                  # sideways grip on one arm alone: the bar shares it with the other arm
    if n["leg"]:                                                                  # and through the window, half way down: two legs, cut level
        z_mid = (n["z0"] + n["z"]) / 2
        slant = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) / abs(pts[i + 1][1] - pts[i][1]) for i in (1, 5)]
        z_legs = sum(n["leg"] * k for k in slant) * t ** 2 / 6
        bend = max(bend, (F * offset + side * (z_mid - (n["z"] - n["r"]))) / z_legs)
    d = n["axle"]["diameter"]
    bolt = F * (n["half"] - n["wheel_y"]) / (math.pi * d ** 3 / 32)
    depth = hf.RAIL * 2                                                           # least depth of the arm, in its plane, taken low: between the two legs it is more
    in_plane = F * (n["x"] - pts[1][0]) / (t * depth ** 2 / 6)
    pry = F * offset / SLOT_Z / len(sx)
    k = n["peak"] / F                                                             # everything here grows with the load
    at_peak = {"load_n": n["peak"], "factor_before_a_screw_slips": round(SLIP_MU * M5_PRELOAD_N / worst / k, 2), "factor_on_the_slot_lip_after_a_slip": round(lip / worst / k, 2),
               "factor_sideways_on_yield_one_arm_alone": round(YIELD_6061 / bend / k, 2), "factor_axle_bolt": round(BOLT_YIELD / bolt / k, 2),
               "wheel_rating_over_it": round(params.load()["anti_tip"]["wheel"]["rated_load_n"] / n["peak"], 2)}
    return {"at_peak": at_peak, "load_n": F, "screws": len(sx), "front_screw_shear_n": round(worst), "slip_holds_n": round(SLIP_MU * M5_PRELOAD_N),
            "factor_before_a_screw_slips": round(SLIP_MU * M5_PRELOAD_N / worst, 2), "factor_on_the_slot_lip_after_a_slip": round(lip / worst, 2),
            "screw_pulled_n": round(pry), "arm_in_its_plane_mpa": round(in_plane, 1), "arm_bent_sideways_mpa": round(bend, 1),
            "factor_sideways_on_yield": round(YIELD_6061 / bend, 2), "axle_bolt_mpa": round(bolt, 1), "factor_axle_bolt": round(BOLT_YIELD / bolt, 2),
            "wheel_rated_n": params.load()["anti_tip"]["wheel"]["rated_load_n"],
            "assumed": {"m5_preload_n": M5_PRELOAD_N, "slip_friction": SLIP_MU, "slot_lip_mm_mpa": SLOT_LIP, "sideways_grip": SIDE_MU}}


def weigh():
    """kg and middle (x, z) of what this file adds, for tools/placement_search.py. The wheel's weight is params'; bolts and nuts as steel."""
    parts, _ = build()
    wheel = params.load()["anti_tip"]["wheel"]["mass"]
    items = []
    for k, s in parts.items():
        c = s.center(bd.CenterOf.MASS)
        kg = wheel if k.startswith("antitip_wheel") else hf.RAIL_KG_M * 2 * numbers()["half"] / 1000 if k == "bumper_bar" else \
            s.volume * (hf.RHO["6061"] if k.startswith("plate_") else 60e-9 if k == "bumper_foam" else 7.85e-6)
        items.append((k, kg, c.X, c.Z))
    slot_nuts = 0.004 * 2 * len(numbers()["screws_x"])                            # typical
    m = sum(i[1] for i in items)
    return {"kg": round(m + slot_nuts, 3), "x": round(sum(i[1] * i[2] for i in items) / m, 1), "z": round(sum(i[1] * i[3] for i in items) / m, 1),
            "arm_kg_each": round(parts["plate_antitip_left"].volume * hf.RHO["6061"], 3)}


@model
def anti_tip():
    """The arms, wheels and bumper on their own, with the rails they hang on."""
    rails = [s for k, (s, _) in hf.rails().items() if k.startswith(("lower_rail", "lower_cross_2"))]
    return bd.Compound(children=[*build()[0].values(), *rails], label="anti_tip")


@model
def antitip_arm():
    """One arm alone, where it stands on the left of the cart: for the strength study (docs/reports/2026-12-25-anti-tip-s30/fea/)."""
    return hf.named(arm(), "antitip_arm", PLATE_COL)


@model
def antitip_arm_on_rail():
    """The arm with the piece of rail it is clamped to, for the sideways study: the two are bonded over the face they share."""
    n = numbers()
    (x0, x1), z0 = n["rail_x"], n["z0"]
    rail = hf.named(hf.ext(x0, x1, n["half"] - hf.RAIL, n["half"], z0, z0 + hf.RAIL), "rail_piece", style.ALU)
    return bd.Compound(children=[hf.named(arm(), "antitip_arm", PLATE_COL), rail], label="antitip_arm_on_rail")


@model
def antitip_arms_and_bar():
    """Both arms on their pieces of rail with the bar between them, for the sideways study. The study bonds the bar's ends to the arms, which is
    stiffer than the one screw each end really has."""
    n = numbers()
    (x0, x1), z0, h, r = n["rail_x"], n["z0"], n["half"], hf.RAIL / 2
    kids = [hf.named(hf.ext(n["bar_x"] - r, n["bar_x"] + r, -h, h, n["bar_z"] - r, n["bar_z"] + r), "bumper_bar", style.ALU)]
    for name, flip in (("left", False), ("right", True)):
        pair = [hf.named(arm(), f"antitip_arm_{name}", PLATE_COL), hf.named(hf.ext(x0, x1, h - hf.RAIL, h, z0, z0 + hf.RAIL), f"rail_piece_{name}", style.ALU)]
        kids += [hf.named(bd.mirror(k, about=bd.Plane.XZ), k.label, k.color) if flip else k for k in pair]
    return bd.Compound(children=kids, label="antitip_arms_and_bar")


if __name__ == "__main__":
    antitip_arm()
    antitip_arm_on_rail()
    antitip_arms_and_bar()
    print("hand sum", hand_sum())
    print("weight", weigh())
    anti_tip()
