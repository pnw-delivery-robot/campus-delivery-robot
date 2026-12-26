# /// script
# dependencies = ["pyyaml"]
# ///
"""Automatic design checks for the bare-bones cart. Writes cad/checks.json; exits 1 if a check fails.

    cad run src/checks.py

- envelope: the whole cart, mast and antenna included, fits params.envelope
- caster sweep: a caster swung to any angle never enters the frame, the deck parts or a driven wheel
- driven wheels clear the frame
- drive axle: the tyre clears the frame, the outer pillow block clears the hub, enough shaft is inside the hub, the two
  motors keep room between them; the brake (at its assumed length) has air; the outer block holds the wheel in and out
- fit: no part of the body is inside another one, except a screw in its thread and a shaft in its motor
- bracket: it also fits when the corner brackets turn out to have 20 mm legs (the model draws 30, the largest they can be)
- screw depth: how far each M5 screw stands in a rail's slot, for the screws that are drawn
- taking apart: the electronics lid, and then the tray, come out with the bucket and its rails in place
- ground clearance: lowest point that is not a tyre or a caster
- anti-tip wheels (since 2026-12-25): air under them, the nose-down angle at which they touch, what is left at the foot of a 1:12 ramp, what
  meets a 15 cm kerb first, that the foam leads, that no sensor sees them (2D LiDAR plane, curb sensors' beams, camera; the 3D LiDAR does see
  them, inside the footprint), the hand sum of the arm, and the air round every turning tyre and caster and in front of the switch panel
- bucket volume; sideways tip angle from the params masses
(Fit and cable lengths of the deck parts: tools/placement_eval.py. Forward tip under braking:
tools/gen_model.py and, at the tag gazebo-final, tests/brake_tip_test.py.)
"""
import json
import math
from pathlib import Path

from cad.build123d import leaves, overlap_volume

import build123d as bd

import anti_tip
import hybrid_frame as hf
from cart import place_links
from components import load as load_components
from frame import build_parts
from lib import params

OUT = Path(__file__).resolve().parents[1] / "checks.json"
TOL_MM3 = 1.0
TYRE_GAP_MM = 5.0        # least air between the tyre and the frame rail beside it: chosen
HUB_GAP_MM = 3.0         # least air between the hub, which turns, and the outer block: chosen; the screw heads stand 4 mm out, but beside the hub's narrow part
HUB_GRIP_MM = 16.0       # least shaft inside the 20 mm hub, so both pinch bolts are on it: chosen
MOTOR_GAP_MM = 20.0      # least room between the backs of the two motors, for their plugs: chosen
SLOT_MM = (3.5, 5.5)     # least and most screw past a rail's face: chosen. A generic 6 mm slot is 6.0 deep and the maker's was not found (test 2), so 0.5 mm is kept
                         # in hand since round 10: an M5 x 14 through a 1/4 in plate stood 5.85 in, and would have touched the bottom of a slot only 0.15 mm shallower
IN_AN_END = ("screw_tie", "screw_post_axial", "screw_end_top", "screw_gps", "screw_bar", "screw_atlug", "screw_atwebend", "screw_atca", "screw_atcw")      # these go into a tapped end, not a slot
RAILS = ("lower_", "top_", "upright", "lidar_rail", "caster_rail", "post", "mast", "l2_head_rail", "battery_stop")
LID_WAY = ((0, 0, 72), (30, 0, 72), (30, 420, 72))          # up, forward, out to the left
TRAY_WAY = ((0, 0, 32), (0, 420, 32))                       # up over the frame's brackets, out to the left
BRAKE_AIR_MM = 0.5       # least air between the brake and the collar, which turns: chosen
NOT_SOLID = ("axle_left", "axle_right")     # the axle passes through its wheel on purpose
FRONT_PARTS = ("plate_antitip", "antitip_", "nut_antitip", "washer_antitip", "screw_antitip", "bumper", "screw_bar", "washer_bar", "screw_at", "washer_at", "nut_at")
FACTOR_NEED = 1.5          # every metal part and joint of one arm, alone, at the peak load
WHEEL_NEED = 1.4           # the wheel's published static rating over the peak load
RAMP = 1 / 12            # steepest legal curb ramp
KERB_MM = 150.0
RAMP_AIR_MM = 8.0        # least air under the anti-tip wheels at the foot of that ramp: chosen (the review found 8 at a 12 % ramp)
PLANE_GAP_MM = 30.0      # least height of the 2D LiDAR's plane over anything on the cart, as tools/placement_eval.py
FOAM_LEAD_MM = 15.0      # least foam ahead of every hard part of the front: chosen, the whole strip
BEAM_MARGIN_DEG = 5.0    # least angle between a sensor's field of view and the anti-tip parts: chosen
TURNING_GAP_MM = 5.0     # least air round a turning tyre, caster or anti-tip wheel: chosen, as TYRE_GAP_MM
AXLE_STACK = ("pillow_", "axle_", "ring_hub", "screw_blockout", "nut_blockout", "outer_plate", "collar", "shim_collar", "brake", "spacer_", "screw_drive",
              "nut_drive", "screw_blockin", "washer_blockin", "screw_brake", "screw_motor", "motor_plate", "gearmotor")      # inside the hollow wheel: the drive_axle check
CASTER_OWN = ("caster_plate", "screw_caster", "washer_caster", "lower_rail", "caster_rail")     # its still plate, 4 mm, lies between the fork and these rails
REACH_MM = 100.0         # room for a hand in front of the switch panel


def points_of(shape, per_edge=5):
    """Corners and points along every edge: enough to find what a sensor could see of a part made of flats and cylinders."""
    pts = [(v.X, v.Y, v.Z) for v in shape.vertices()]
    for e in shape.edges():
        pts += [tuple(e.position_at(i / (per_edge - 1))) for i in range(per_edge)]
    return pts


def nearest(shape, named, skip, pad):
    """Least distance from a turning part to any still part not in `skip`, and that part's name."""
    box, best = shape.bounding_box(), (999.0, "")
    for k, other in named.items():
        if k.startswith(skip):
            continue
        b = other.bounding_box()
        if all(getattr(box.min, a) - pad <= getattr(b.max, a) and getattr(b.min, a) - pad <= getattr(box.max, a) for a in "XYZ"):
            d = shape.distance_to(other)
            if d < best[0]:
                best = (d, k)
    return round(best[0], 1), best[1]


def anti_tip_checks(p, named, neutral):
    """The numbers of the anti-tip wheels, their arms and the bumper. Returns (results, ok)."""
    a, n = p["anti_tip"], anti_tip.numbers()
    front = {k: s for k, s in named.items() if k.startswith(FRONT_PARTS)}
    wheels = {k: s for k, s in front.items() if k.startswith("antitip_wheel")}
    still = {k: s for k, s in front.items() if k not in wheels}
    R, r, x, z = params.mm(p["wheel"]["radius"]), n["r"], n["x"], n["z"]
    air = min(s.bounding_box().min.Z for s in wheels.values())
    lowest_still = min(s.bounding_box().min.Z for s in still.values())
    # nose-down about the drive axle until an anti-tip wheel is on the ground
    lo, hi = 0.0, math.radians(45)
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if R + (z - R) * math.cos(mid) - x * math.sin(mid) > r else (lo, mid)
    # the foot of a 1:12 ramp, going up or coming down: the drive tyres stand at the foot, the casters still on the other plane
    slope = math.atan(RAMP)
    foot = R * math.tan(slope / 2)                           # where the ramp's line leaves the ground, ahead of the axle, when the tyre touches both
    def over_ramp(px, pz):
        return (pz - (px - foot) * RAMP) * math.cos(slope)
    ramp_wheel = over_ramp(x, z) - r
    ramp_still = min(over_ramp(q[0], q[2]) for s in still.values() for q in points_of(s))
    # a kerb face: what is furthest forward below its top
    reach = {k: s.bounding_box().max.X for k, s in front.items() if s.bounding_box().min.Z < KERB_MM}
    first = max(reach, key=reach.get)
    hard = max(v for k, v in reach.items() if k != "bumper_foam")
    foam = named["bumper_foam"].bounding_box()
    # sensors
    S = p["sensors"]
    pts = {k: points_of(s) for k, s in front.items()}
    top = max(q[2] for v in pts.values() for q in v)
    plane = params.mm(S["lidar"]["pose"][2])
    beams = []
    for pose in S["tof"]["poses"]:
        o, pitch = [params.mm(v) for v in pose[:3]], pose[4]
        d = (math.cos(pitch), 0.0, -math.sin(pitch))
        for k, v in pts.items():
            for q in v:
                w = [b - c for b, c in zip(q, o)]
                L = math.sqrt(sum(c * c for c in w))
                beams.append((math.degrees(math.acos(max(-1.0, min(1.0, sum(b * c for b, c in zip(w, d)) / L)))), k))
    off_axis, nearest_beam = min(beams)
    cam = [params.mm(v) for v in S["camera"]["pose"][:3]]
    vfov = max(load_components()["sensors"]["stereo_camera"][k]["v"] for k in ("colour_fov_deg", "stereo_fov_deg"))
    below = min(math.degrees(math.atan2(cam[2] - q[2], q[0] - cam[0])) for v in pts.values() for q in v if q[0] > cam[0])
    l3, seen3d = S.get("lidar3d"), None
    if l3:
        eye, tilt = [params.mm(v) for v in l3["pose"][:3]], l3["pose"][4] - math.pi / 2
        axis = (math.cos(tilt), 0.0, -math.sin(tilt))
        ang = [math.degrees(math.acos(sum((b - c) * e for b, c, e in zip(q, eye, axis)) / math.dist(q, eye))) for v in pts.values() for q in v]
        seen3d = {"points_inside_its_view": sum(1 for v in ang if v < 90 - l3["elevation_min_deg"]), "points": len(ang),
                  "all_inside_the_footprint": foam.max.X <= params.mm(p["footprint"]["x_max"]) + 0.01,
                  "note": "the 3D LiDAR looks down on the arms and the bumper; cart_perception drops returns inside params footprint, which now ends at the foam"}
    # air round everything that turns
    tyres = {lbl: next(s for s in leaves(sh) if s.label == "tyre") for lbl, sh in neutral if lbl.startswith("wheel_")}
    turning = {f"drive tyre {lbl[6:]}": nearest(t, named, AXLE_STACK, 12.0) for lbl, t in tyres.items()}
    for k, s in wheels.items():
        side = k.rsplit("_", 1)[1]
        turning[f"anti-tip wheel {side}"] = nearest(s, named, (k, f"antitip_axle_{side}", f"washer_antitip_axle_a_{side}", f"washer_antitip_axle_b_{side}", f"nut_antitip_jam_{side}", f"nut_antitip_lock_{side}"), 12.0)
    worst = (999.0, "", 0)
    for deg in range(0, 360, 30):
        for lbl, sh in place_links(float(deg)):
            if lbl.startswith("caster"):
                d, k = nearest(sh, named, CASTER_OWN, 12.0)
                worst = min(worst, (d, f"{lbl} to {k}", deg))
    turning["casters, any swivel angle"] = worst
    # the switch panel: nothing in the space a hand needs in front of it, above the tyre
    sp, half = load_components()["switch_panel"], params.mm(p["body"]["frame"]["y"]) / 2
    low = min(b[1] for b in sp["buttons"] + sp["lamps"] + [sp["main_switch"]]) - 20
    room = bd.Pos((sp["x"][0] + sp["x"][1]) / 2, -half - 20 - REACH_MM / 2, (low + sp["z"][1]) / 2) * bd.Box(sp["x"][1] - sp["x"][0], REACH_MM, sp["z"][1] - low)
    in_the_way = sorted(k for k, s in {**named, **tyres}.items() if overlap_volume(room, s) > TOL_MM3)
    panel = {"in_the_way": in_the_way, "panel_to_the_right_arm_mm": round(named["plate_switches"].distance_to(named["plate_antitip_right"]), 1),
             "panel_to_the_right_tyre_mm": round(named["plate_switches"].distance_to(tyres["wheel_right"]), 1)}
    hand = anti_tip.hand_sum()
    weight = (p["mass_budget"]["all_up_max"] + p["mass_budget"]["payload_max"]) * 9.81
    res = {"air_under_the_wheels": round(air, 1), "lowest_arm_point": round(lowest_still, 1), "touch_at_nose_down_deg": round(math.degrees(hi), 1),
           "axle_xyz": [x, n["wheel_y"], round(z, 1)], "wheel_d_x_w": [2 * r, n["w"]],
           "at_a_1_in_12_ramp_foot": {"under_the_wheels": round(ramp_wheel, 1), "under_arm_bar_foam": round(ramp_still, 1), "need": RAMP_AIR_MM},
           "at_a_kerb_face_150": {"first_to_touch": first, "at_x": round(reach[first], 1), "foam_ahead_of_everything_hard_by": round(foam.max.X - hard, 1),
                                  "foam_z": [round(foam.min.Z, 1), round(foam.max.Z, 1)]},
           "lidar_2d": {"plane_z": plane, "top_of_the_arms": round(top, 1), "gap": round(plane - top, 1), "need": PLANE_GAP_MM},
           "curb_sensors": {"nearest_point_off_the_beam_axis_deg": round(off_axis, 1), "half_view_deg": S["tof"]["fov_deg"] / 2,
                            "margin_deg": round(off_axis - S["tof"]["fov_deg"] / 2, 1), "nearest_part": nearest_beam, "need_deg": BEAM_MARGIN_DEG},
           "camera": {"highest_point_below_level_deg": round(below, 1), "half_view_deg": vfov / 2, "margin_deg": round(below - vfov / 2, 1), "need_deg": BEAM_MARGIN_DEG},
           "lidar_3d": seen3d,
           "air_round_what_turns": {k: {"mm": v[0], "to": v[1], **({"swivel_deg": v[2]} if len(v) > 2 else {})} for k, v in turning.items()},
           "switch_panel": panel,
           "hand_sum": hand, "need": {"every_factor": FACTOR_NEED, "wheel_static_over_peak": WHEEL_NEED},
           "wheel_static_rating_over_the_loaded_cart_on_one_wheel": round(hand["wheel_static_rating_n"] / weight, 2),
           "note": "provisional, drawing, hand sums and a linear FEA only, nothing built or pushed; the wheel's rolling rating is under the peak "
                   "(it stands still when it is pushed that hard, so the static rating is the one compared); see the round 9 report"}
    ok = (abs(air - params.mm(a["clearance"])) < 0.1 and lowest_still > air and ramp_wheel >= RAMP_AIR_MM and ramp_still >= RAMP_AIR_MM
          and first == "bumper_foam" and foam.max.X - hard >= FOAM_LEAD_MM - 0.05 and plane - top >= PLANE_GAP_MM and off_axis - S["tof"]["fov_deg"] / 2 >= BEAM_MARGIN_DEG
          and below - vfov / 2 >= BEAM_MARGIN_DEG and (seen3d is None or seen3d["all_inside_the_footprint"])
          and all(v[0] >= TURNING_GAP_MM for v in turning.values()) and not in_the_way
          and hand["least_factor"] >= FACTOR_NEED and hand["wheel_static_over_peak"] >= WHEEL_NEED
          and res["wheel_static_rating_over_the_loaded_cart_on_one_wheel"] >= 1.0)
    return res, ok



def bbox_of(shapes):
    bb = None
    for s in shapes:
        b = s.bounding_box()
        bb = b if bb is None else bb.add(b)
    return bb


def boxes_touch(a, b, pad=0.5):
    return (a.min.X - pad <= b.max.X and b.min.X - pad <= a.max.X and a.min.Y - pad <= b.max.Y
            and b.min.Y - pad <= a.max.Y and a.min.Z - pad <= b.max.Z and b.min.Z - pad <= a.max.Z)


def interference(links, static):
    """Largest overlap of any moving link with the body, and of a caster with a driven wheel."""
    worst, where = 0.0, ""
    boxes = [(bp, bp.bounding_box()) for bp in static]
    wheels = [(lbl, part) for lbl, sh in links if lbl.startswith("wheel_") for part in leaves(sh)]
    for label, shape in links:
        others = boxes + ([(w, w.bounding_box()) for _, w in wheels] if label.startswith("caster") else [])
        for part in leaves(shape):
            pb = part.bounding_box()
            for bp, bb in others:
                if not boxes_touch(pb, bb):
                    continue
                v = overlap_volume(part, bp)
                if v > worst:
                    worst, where = v, f"{label}/{part.label} into {bp.label}"
    return worst, where


def way_out(named, moving, gone, way, step=6.0):
    """What the moving parts run into on their way out: straight from point to point, looked at every few mm."""
    rest = [(k, s, s.bounding_box()) for k, s in named.items() if k not in moving and not k.startswith(gone)]
    at, hits = (0.0, 0.0, 0.0), {}
    for goal in way:
        n = max(1, math.ceil(math.dist(at, goal) / step))
        for i in range(1, n + 1):
            v = tuple(a + (b - a) * i / n for a, b in zip(at, goal))
            for m in moving:
                s = bd.Pos(*v) * named[m]
                box = s.bounding_box()
                for k, other, b in rest:
                    if boxes_touch(box, b, pad=0.0) and k not in hits and overlap_volume(s, other) > TOL_MM3:
                        hits[k] = [round(a) for a in v]
        at = goal
    return hits


def main():
    p = params.load()
    env = p["envelope"]
    results, failed = {}, []

    named, allowed = build_parts()
    body_leaves = list(named.values())
    static = [s for s in body_leaves if s.label not in NOT_SOLID]

    # envelope
    neutral = place_links()
    bb = bbox_of(body_leaves + [s for _, s in neutral])
    size = (round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.max.Z, 1))
    limit = (params.mm(env["length"]), params.mm(env["width"]), params.mm(env["height"]))
    ok = all(a <= b + 0.5 for a, b in zip(size, limit))
    results["envelope_mm"] = {"size_LxWxH": size, "limit": limit, "pass": ok}
    if not ok:
        failed.append("envelope")
    results["bucket_rim_mm"] = round(params.mm(p["body"]["bucket"]["z_max"]), 1)

    # caster sweep and wheel clearance
    sweep = []
    for a in range(0, 360, 30):
        v, where = interference(place_links(float(a)), static)
        sweep.append({"swivel_deg": a, "overlap_mm3": round(v, 1), "where": where})
    bad = [x for x in sweep if x["overlap_mm3"] > TOL_MM3]
    results["caster_sweep"] = {"poses": len(sweep), "interfering": bad, "pass": not bad}
    if bad:
        failed.append("caster_sweep")

    # drive axle: motor, two pillow blocks, hub and tyre, along Y (left side; the right one is mirrored)
    y = {k: s.bounding_box() for k, s in named.items()}
    motor, shaft, far = y["gearmotor_left"], y["axle_left"], y["pillow_block_outer_left"]
    hub = next(s for lbl, sh in neutral if lbl == "wheel_left" for s in leaves(sh) if s.label == "wheel_hub").bounding_box()
    middle = params.mm(p["drivetrain"]["track_width"]) / 2
    tyre_in = middle - params.mm(p["wheel"]["width"]) / 2
    axle = {"tyre_to_the_frame": round(tyre_in - params.mm(p["body"]["frame"]["y"]) / 2, 1),
            "outer_block_to_the_hub": round(hub.min.Y - far.max.Y, 1),
            "shaft_inside_the_hub": round(min(shaft.max.Y, hub.max.Y) - hub.min.Y, 1),
            "wheel_middle_outside_the_outer_block": round(middle - far.center().Y, 1),
            "between_the_two_motors": round(motor.min.Y - y["gearmotor_right"].max.Y, 1),
            "between_the_bearings": round(far.center().Y - y["pillow_block_inner_left"].center().Y, 1),
            "brake_length_assumed": round(y["brake_left"].size.Y, 1),
            "brake_to_the_collar": round(y["collar_left"].min.Y - y["brake_left"].max.Y, 1),
            "wheel_can_move_out": round(far.min.Y - y["shim_collar_left"].max.Y + y["shim_collar_left"].min.Y - y["collar_left"].max.Y, 2),
            "wheel_can_move_in": round(y["ring_hub_left"].min.Y - far.max.Y + hub.min.Y - y["ring_hub_left"].max.Y, 2)}
    ok = (axle["tyre_to_the_frame"] >= TYRE_GAP_MM and axle["shaft_inside_the_hub"] >= HUB_GRIP_MM
          and axle["outer_block_to_the_hub"] >= HUB_GAP_MM and axle["between_the_two_motors"] >= MOTOR_GAP_MM
          and axle["brake_to_the_collar"] >= BRAKE_AIR_MM and abs(axle["wheel_can_move_out"]) < 0.05 and abs(axle["wheel_can_move_in"]) < 0.05)
    results["drive_axle_mm"] = {**axle, "note": "provisional: goBILDA wheel, hub and blocks, StepperOnline brake (its length is assumed), a first pick", "pass": ok}
    if not ok:
        failed.append("drive_axle")

    # nothing inside anything else
    bad, keys = [], list(named)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if b in allowed.get(a, ()) or a in allowed.get(b, ()) or not boxes_touch(y[a], y[b], pad=0.0):
                continue
            v = overlap_volume(named[a], named[b])
            if v > TOL_MM3:
                bad.append({"parts": [a, b], "overlap_mm3": round(v, 1)})
    results["fit"] = {"parts": len(keys), "overlapping": bad, "pass": not bad}
    if bad:
        failed.append("fit")

    # the same with the smaller corner bracket the drawing may also mean
    drawn, hf.BRACKET_LEG = hf.BRACKET_LEG, 20.0
    small = [(k, o) for k, s in hf.brackets().items() for o in keys
             if o != k and k not in allowed.get(o, ()) and boxes_touch(s.bounding_box(), y[o], pad=0.0) and overlap_volume(s, named[o]) > TOL_MM3]
    hf.BRACKET_LEG = drawn
    results["bracket_legs_mm"] = {"drawn": drawn, "clashes_with_20": small, "pass": not small}
    if small:
        failed.append("bracket_legs")

    # how deep each drawn M5 screw stands in a slot
    depth = {}
    for k, into in allowed.items():
        if k.startswith("screw_") and not k.startswith(IN_AN_END):
            for r in into:
                if r.startswith(RAILS) and r in named and (v := overlap_volume(named[k], named[r])) > 1:
                    depth[k] = round(v / (math.pi * 2.5 ** 2), 2)
    wrong = {k: v for k, v in depth.items() if not SLOT_MM[0] <= v <= SLOT_MM[1] + 0.01}
    results["screw_depth_mm"] = {"screws": len(depth), "least": min(depth.values()), "most": max(depth.values()), "limits": SLOT_MM, "wrong": wrong, "pass": not wrong}
    if wrong:
        failed.append("screw_depth")

    # can it be opened, bucket and rails in place?
    lid = way_out(named, ("electronics_cover", "electronics_cover_fan"), ("none",), LID_WAY)
    on_tray = ("tray_hdpe", *(k for k in load_components()["layout"] if k not in hf.ON_FLOOR))
    tray = way_out(named, on_tray, ("electronics_cover", "screw_", "washer_tray", "washer_d1"), TRAY_WAY)
    results["taking_apart"] = {"lid_way_mm": LID_WAY, "lid_hits": lid, "tray_way_mm": TRAY_WAY, "tray_hits": tray, "pass": not lid and not tray}
    if lid or tray:
        failed.append("taking_apart")

    # does the bucket stand on something? (until 2026-12-24 it hung in an open frame)
    pressed = bd.Pos(0, 0, -1) * named["bucket"]
    carried = sorted(n for n in keys if n != "bucket" and not n.startswith("screw_") and overlap_volume(pressed, named[n]) > 100)
    results["bucket_stands_on"] = carried
    if len(carried) < 2:
        failed.append("bucket_stands_on")

    # the anti-tip wheels, their arms and the bumper
    results["anti_tip_mm"], ok = anti_tip_checks(p, named, neutral)
    if not ok:
        failed.append("anti_tip")

    # ground clearance (lowest point that does not roll)
    lowest = min(x.bounding_box().min.Z for x in body_leaves if not x.label.startswith("antitip_wheel"))
    results["ground_clearance_mm"] = round(lowest, 1)
    if lowest < 40:
        failed.append("ground_clearance")

    # bucket and stability
    c = p["cargo"]["size"]
    results["bucket_litres"] = round(params.mm(c["x"]) * params.mm(c["y"]) * params.mm(c["z"]) / 1e6, 1)
    com_z = p["body"]["com"][2]
    half_track = p["drivetrain"]["track_width"] / 2
    results["tip_angle_deg"] = {"sideways": round(math.degrees(math.atan2(half_track, com_z)), 1),
                                "note": "rigid-body estimate from the params body centre of mass; cargo in the "
                                        "bucket raises it. Forward tip under braking: tools/gen_model.py"}
    results["failed"] = failed
    OUT.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))
    if not results["fit"]["pass"]:
        print("\nThese parts are inside each other. Move one, or make room (cad/CHANGE-IT.md):")
        for clash in bad:
            print(f"  {clash['parts'][0]}  and  {clash['parts'][1]}")
    if failed:
        raise SystemExit(f"CAD CHECKS FAILED: {', '.join(failed)}")
    print("cad checks: ok")


if __name__ == "__main__":
    main()
