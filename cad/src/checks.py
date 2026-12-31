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
- adjusts: every "it can be moved that far" of the build guide, moved there, touches nothing; the 20 Ah battery fits too
- taking apart: the electronics lid, then the tray, and the battery come out with the bucket and its rails in place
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
import boards
import frame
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
IN_AN_END = ("screw_tie", "screw_gps", "screw_estop_", "screw_bar", "screw_atlug", "screw_atwebend", "screw_atca", "screw_atcw")      # these go into a tapped end, not a slot
RAILS = ("lower_", "top_", "upright", "caster_rail", "post", "mast", "l2_head_rail", "battery_stop")
LID_WAY = ((0, 0, 72), (30, 0, 72), (30, 420, 72))          # up, forward, out to the left
# What can be moved when a guess was wrong, and how far (make/README.md, "What can be moved"): moving parts, parts they may touch (what they are screwed to), end points in mm
ADJUST = {"3D LiDAR on the post": (("plate_l2", "sensor_l2", "l2_head_rail", "screw_l2", "screw_l2plate", "screw_cheek"), ("post_",), ((0, 0, -30), (0, 0, 10))),
          "E-stop on the mast": (("plate_estop", "estop_box", "estop", "mast_estop", "washer_estoppost", "screw_estoppost", "screw_estop"), ("mast", "clip_mast"), ((0, 0, -40), (0, 0, 60))),
          "left curb sensor": (("asa_tof_block_0", "sensor_tof_0", "sleeve_tof_0", "washer_tof_0", "screw_tof_0", "screw_tofm2_0"), ("lower_cross_2",), ((0, -10, 0),)),
          "box on the top side rails": (("bucket", "washer_angle", "screw_angle", "washer_bucket", "screw_bucket", "nut_bucket", "washer_blockstop", "nut_blockstop", "screw_blockstop"), ("top_rail",), ((-3, 0, 0), (15, 0, 0))),
          "rear battery stops, for the 20 Ah battery": (("battery_stop_0", "battery_stop_1", "washer_stop_0", "washer_stop_1", "screw_stop_0", "screw_stop_1"), ("floor_sheet",), ((-23, 0, 0),))}
BATTERY_WAY = ((0, 0, 66), (-46, 0, 66), (-46, 420, 66))      # up between the box's two angles, back, out to the left over the Jetson's cover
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
NEAR_FREE_DEG = 40.0     # the near sensors at the back: their maker draws an echo from up to 30 deg off for a pipe, 45 for a board at 0.8 m
BEAM_MARGIN_DEG = 5.0    # least angle between a sensor's field of view and the anti-tip parts: chosen
TURNING_GAP_MM = 2.5     # least air round a turning tyre (its soft guard; fingers: finger_gaps), caster or anti-tip wheel: chosen, as TYRE_GAP_MM
AXLE_STACK = ("pillow_", "axle_", "ring_hub", "screw_blockout", "nut_blockout", "outer_plate", "collar", "shim_collar", "brake", "spacer_", "screw_drive",
              "nut_drive", "screw_blockin", "washer_blockin", "screw_brake", "screw_motor", "motor_plate", "gearmotor")      # inside the hollow wheel: the drive_axle check
CASTER_OWN = ("caster_plate", "screw_caster", "washer_caster", "lower_rail", "caster_rail")     # its still plate, 4 mm, lies between the fork and these rails
FINGER_MM = (4.0, 25.0)  # beside a turning drive tyre: no gap between these two (spec.md R19; from ISO 13854, not read: 25 lets a finger go free, 4 keeps it out)
HAND_MM = 56.0           # a small fist coming down on the stop button: across, chosen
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


def nose_down_angle(n, R):
    """Radians the cart turns nose-down about the drive axle until an anti-tip wheel is on the ground."""
    lo, hi = 0.0, math.radians(45)
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if R + (n["z"] - R) * math.cos(mid) - n["x"] * math.sin(mid) > n["r"] else (lo, mid)
    return hi


def air_at_ramp_foot(n, R, still):
    """Air under the wheels and under the arms, bar and foam at the foot of a 1:12 ramp, going up or coming down: the drive tyres stand at the foot,
    the casters still on the other plane."""
    slope = math.atan(RAMP)
    foot = R * math.tan(slope / 2)                           # where the ramp's line leaves the ground, ahead of the axle, when the tyre touches both

    def over_ramp(px, pz):
        return (pz - (px - foot) * RAMP) * math.cos(slope)
    return over_ramp(n["x"], n["z"]) - n["r"], min(over_ramp(q[0], q[2]) for s in still.values() for q in points_of(s))


def at_a_kerb(front):
    """A kerb face: (what is furthest forward below its top, at which x, how far the foam leads everything hard)."""
    reach = {k: s.bounding_box().max.X for k, s in front.items() if s.bounding_box().min.Z < KERB_MM}
    first = max(reach, key=lambda k: reach[k])
    return first, reach[first], front["bumper_foam"].bounding_box().max.X - max(v for k, v in reach.items() if k != "bumper_foam")


def curb_sensor_margin(poses, pts):
    """(least angle between a curb sensor's axis and a point of the front parts, that part's name)."""
    beams = []
    for pose in poses:
        o, pitch, yaw = [params.mm(v) for v in pose[:3]], pose[4], pose[5]
        d = (math.cos(pitch) * math.cos(yaw), math.cos(pitch) * math.sin(yaw), -math.sin(pitch))
        for k, v in pts.items():
            for q in v:
                w = [b - c for b, c in zip(q, o)]
                L = math.sqrt(sum(c * c for c in w))
                beams.append((math.degrees(math.acos(max(-1.0, min(1.0, sum(b * c for b, c in zip(w, d)) / L)))), k))
    return min(beams)


def curb_sensors_look(p):
    """Two curb sensors look straight ahead. Turned outward they must reach past the tyres AND a third one must look straight ahead in the middle: two turned ones
    alone drove the simulated cart into 32 of 180 holes in the casters' track, 1 of 180 straight ahead (31 Dec 2026, PR 146). The price of straight ahead: a kerb met
    at 10 degrees or less goes under the tyre, 91 mm further out, before a sensor sees it."""
    S, w = p["sensors"]["tof"], p["wheel"]
    x, y, z, _, pitch, yaw = S["poses"][0]
    middle = params.mm(p["drivetrain"]["track_width"]) / 2
    near, far = (params.mm(y + z / math.tan(pitch + s * math.radians(S["zone_offset_deg"])) * math.sin(yaw)) for s in (1, -1))
    mirrored = all(abs(a - b) < 1e-6 for a, b in zip(S["poses"][1], (x, -y, z, 0.0, pitch, -yaw)))
    outside = middle + params.mm(w["width"]) / 2
    ahead = "middle" in S and S["middle"][1] == S["middle"][5] == 0 and abs(S["middle"][2] - z) < 1e-6 and abs(S["middle"][4] - pitch) < 1e-6
    ok = mirrored and (yaw == 0 or near >= middle and far >= outside and ahead)
    return {"turned_deg": round(math.degrees(yaw), 1), "one_ahead_in_the_middle": ahead, "near_zone_y": round(near, 1), "tyre_middle_y": round(middle, 1), "far_zone_y": round(far, 1),
            "tyre_outside_y": round(outside, 1), "mirrored": mirrored, "pass": ok}, ok


def sleeves_seated(named):
    """No sleeve stands on a rail by itself: it is 8 mm across and the slot is 6 mm wide. A 10 mm washer or a strip goes between them. Found by a reviewer on 31 Dec 2026."""
    rails = {k: s for k, s in named.items() if k.startswith(("lower_", "top_", "upright", "caster_rail", "battery_stop", "post_", "mast"))}
    bare = sorted(k for k, s in named.items() if k.startswith("sleeve_") and any(boxes_touch(s.bounding_box(), r.bounding_box(), 0.3) and s.distance_to(r) < 0.3 for r in rails.values()))
    return {"standing_on_a_slot": bare, "sleeves": sum(k.startswith("sleeve_") for k in named), "pass": not bare}, not bare


POST_GAP_MM = (2.0, 6.0)      # between the battery's front end and the front post: a strip of foam tape fills it


def battery_held(named):
    """The front post is the battery's front stop since 31 Dec 2026: it must stand close, as high as the battery, and the two rear offcuts behind."""
    b, posts = named["battery"].bounding_box(), [named[k] for k in ("post_l", "post_r")]
    front = min(s.bounding_box().min.X for s in posts) - b.max.X
    behind = b.min.X - max(named[f"battery_stop_{i}"].bounding_box().max.X for i in (0, 1))
    play = max(hole.bounding_box().size.X for hole in hf.battery_stop_holes(0)) - hf.SLEEVE_M5[0]            # how far a stop can slide in its hole: 23 mm when it was a slot (31 Dec 2026)
    ok = POST_GAP_MM[0] <= front <= POST_GAP_MM[1] and 0 <= behind <= 1.5 and play <= 3 and all(s.bounding_box().max.Z > b.max.Z for s in posts)
    return {"to_the_post_mm": round(front, 1), "to_the_rear_stops_mm": round(behind, 1), "a_stop_can_slide_mm": round(play, 1), "pass": ok}, ok


def seen_by_lidar_3d(l3, pts, foam, x_max):
    """What the 3D LiDAR sees of the front parts, None when the cart has none."""
    if not l3:
        return None
    eye, tilt = [params.mm(v) for v in l3["pose"][:3]], l3["pose"][4] - math.pi / 2
    axis = (math.cos(tilt), 0.0, -math.sin(tilt))
    ang = [math.degrees(math.acos(sum((b - c) * e for b, c, e in zip(q, eye, axis)) / math.dist(q, eye))) for v in pts.values() for q in v]
    return {"points_inside_its_view": sum(1 for v in ang if v < 90 - l3["elevation_min_deg"]), "points": len(ang),
            "all_inside_the_footprint": foam.max.X <= x_max + 0.01,
            "note": "the 3D LiDAR looks down on the arms and the bumper; cart_perception drops returns inside params footprint, which now ends at the foam"}


def behind_the_cart(p, named):
    """Is the near sensors' view free: a cone of NEAR_FREE_DEG to every side of each sound face, 400 mm long, no part of the cart in it? The casters end lower, at every angle."""
    S, inside = p["sensors"]["near"], {}
    reach = 400.0
    for i, q in enumerate(S["poses"]):
        at = [params.mm(v) for v in q[:3]]
        cone = bd.Plane(origin=(at[0] - 0.5, at[1], at[2]), z_dir=(-1, 0, 0)).location * bd.Cone(8.0, 8.0 + reach * math.tan(math.radians(NEAR_FREE_DEG)), reach, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        box = cone.bounding_box()
        for k, s in named.items():
            if k != f"sensor_near_{i}" and boxes_touch(s.bounding_box(), box, 0.0) and s.distance_to(cone) < 0.01:
                inside.setdefault(k, []).append(i)
    proud = {k: round(params.mm(p["body"]["frame"]["x_min"]) - s.bounding_box().min.X, 1) for k, s in named.items() if k in ("mast", "sensor_near_0", "sensor_near_1")}
    return {"free_to_every_side_deg": NEAR_FREE_DEG, "in_the_view": inside, "behind_the_frame_mm": proud, "pass": not inside and proud["mast"] > max(proud["sensor_near_0"], proud["sensor_near_1"])}


def what_the_sensors_see(p, front, foam):
    """The front parts against the 2D LiDAR's plane, the curb sensors' beams, the camera and the 3D LiDAR. Returns (results, ok)."""
    S, pts = p["sensors"], {k: points_of(s) for k, s in front.items()}
    top, plane = max(q[2] for v in pts.values() for q in v), params.mm(S["lidar"]["pose"][2])
    off_axis, nearest_beam = curb_sensor_margin([*S["tof"]["poses"], S["tof"]["middle"]], pts)
    cam = [params.mm(v) for v in S["camera"]["pose"][:3]]
    vfov = max(load_components()["sensors"]["stereo_camera"][k]["v"] for k in ("colour_fov_deg", "stereo_fov_deg"))
    below = min(math.degrees(math.atan2(cam[2] - q[2], q[0] - cam[0])) for v in pts.values() for q in v if q[0] > cam[0])
    seen3d = seen_by_lidar_3d(S.get("lidar3d"), pts, foam, params.mm(p["footprint"]["x_max"]))
    beam = S["tof"]["fov_deg"] / 2
    res = {"lidar_2d": {"plane_z": plane, "top_of_the_arms": round(top, 1), "gap": round(plane - top, 1), "need": PLANE_GAP_MM},
           "curb_sensors": {"nearest_point_off_the_beam_axis_deg": round(off_axis, 1), "half_view_deg": beam,
                            "margin_deg": round(off_axis - beam, 1), "nearest_part": nearest_beam, "need_deg": BEAM_MARGIN_DEG},
           "camera": {"highest_point_below_level_deg": round(below, 1), "half_view_deg": vfov / 2, "margin_deg": round(below - vfov / 2, 1), "need_deg": BEAM_MARGIN_DEG},
           "lidar_3d": seen3d}
    return res, (plane - top >= PLANE_GAP_MM and off_axis - beam >= BEAM_MARGIN_DEG and below - vfov / 2 >= BEAM_MARGIN_DEG
                 and (seen3d is None or seen3d["all_inside_the_footprint"]))


def air_round_what_turns(named, tyres, wheels):
    """name -> (least air in mm, to which part) of every tyre, anti-tip wheel and caster; the casters' with the worst swivel angle."""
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
    return turning


def finger_gaps(named, tyres):
    """Beside a drive tyre: the soft guard on the rail leaves under 4 mm, everything else outside the frame's side is 25 mm away. The rail behind the guard is covered. What stays behind the frame's side
    (uprights, brackets, drive plate, resistors) is left out: the way to it is open to the outside, or from below only."""
    low, high = FINGER_MM
    out, ok, f = {}, True, params.load()["body"]["frame"]
    half = params.mm(f["y"]) / 2 + 0.1
    beside = {k: s for k, s in named.items() if s.bounding_box().max.Y > half or s.bounding_box().min.Y < -half}
    for lbl, t in tyres.items():
        side = lbl[6:]
        guard = round(t.distance_to(named[f"tyre_guard_{side}"]), 1)
        d, k = nearest(t, beside, (*AXLE_STACK, f"tyre_guard_{side}", f"lower_rail_{side}"), high + 1)
        out[side] = {"to_the_guard_mm": guard, "next_mm": d if d < 999 else f"over {high + 1:g}", "next": k}
        ok = ok and 1.5 <= guard < low and d >= high
    return {**out, "pass": ok}, ok


def stop_button_room(named):
    """A fist comes straight down on the stop button from above the GPS plate."""
    b = named["estop"].bounding_box()
    way = bd.Pos(b.center().X, b.center().Y, b.max.Z + 0.5) * bd.Cylinder(HAND_MM / 2, 300, align=hf.ALIGN_MIN)
    hit = sorted(k for k, s in named.items() if k != "estop" and overlap_volume(way, s) > TOL_MM3)
    return {"in_the_way": hit, "pass": not hit}, not hit


def room_at_the_switch_panel(p, named, tyres):
    """Nothing may be in the space a hand needs in front of the panel, above the tyre."""
    sp, half = load_components()["switch_panel"], params.mm(p["body"]["frame"]["y"]) / 2
    low = min(b[1] for b in sp["buttons"] + sp["lamps"] + [sp["main_switch"]]) - 20
    room = bd.Pos((sp["x"][0] + sp["x"][1]) / 2, -half - 20 - REACH_MM / 2, (low + sp["z"][1]) / 2) * bd.Box(sp["x"][1] - sp["x"][0], REACH_MM, sp["z"][1] - low)
    return {"in_the_way": sorted(k for k, s in {**named, **tyres}.items() if overlap_volume(room, s) > TOL_MM3),
            "panel_to_the_right_arm_mm": round(named["plate_switches"].distance_to(named["plate_antitip_right"]), 1),
            "panel_to_the_right_tyre_mm": round(named["plate_switches"].distance_to(tyres["wheel_right"]), 1)}


def anti_tip_checks(p, named, neutral):
    """The numbers of the anti-tip wheels, their arms and the bumper. Returns (results, ok)."""
    n, R = anti_tip.numbers(), params.mm(p["wheel"]["radius"])
    front = {k: s for k, s in named.items() if k.startswith(FRONT_PARTS)}
    wheels = {k: s for k, s in front.items() if k.startswith("antitip_wheel")}
    still = {k: s for k, s in front.items() if k not in wheels}
    air = min(s.bounding_box().min.Z for s in wheels.values())
    lowest_still = min(s.bounding_box().min.Z for s in still.values())
    ramp_wheel, ramp_still = air_at_ramp_foot(n, R, still)
    first, first_x, foam_lead = at_a_kerb(front)
    foam = named["bumper_foam"].bounding_box()
    seen, unseen_ok = what_the_sensors_see(p, front, foam)
    tyres = {lbl: next(s for s in leaves(sh) if s.label == "tyre") for lbl, sh in neutral if lbl.startswith("wheel_")}
    turning = air_round_what_turns(named, tyres, wheels)
    panel = room_at_the_switch_panel(p, named, tyres)
    hand = anti_tip.hand_sum()
    weight = (p["mass_budget"]["all_up_max"] + p["mass_budget"]["payload_max"]) * 9.81
    on_one_wheel = round(hand["wheel_static_rating_n"] / weight, 2)
    res = {"air_under_the_wheels": round(air, 1), "lowest_arm_point": round(lowest_still, 1), "touch_at_nose_down_deg": round(math.degrees(nose_down_angle(n, R)), 1),
           "axle_xyz": [n["x"], n["wheel_y"], round(n["z"], 1)], "wheel_d_x_w": [2 * n["r"], n["w"]],
           "at_a_1_in_12_ramp_foot": {"under_the_wheels": round(ramp_wheel, 1), "under_arm_bar_foam": round(ramp_still, 1), "need": RAMP_AIR_MM},
           "at_a_kerb_face_150": {"first_to_touch": first, "at_x": round(first_x, 1), "foam_ahead_of_everything_hard_by": round(foam_lead, 1),
                                  "foam_z": [round(foam.min.Z, 1), round(foam.max.Z, 1)]},
           **seen,
           "air_round_what_turns": {k: {"mm": v[0], "to": v[1], **({"swivel_deg": v[2]} if len(v) > 2 else {})} for k, v in turning.items()},
           "switch_panel": panel,
           "hand_sum": hand, "need": {"every_factor": FACTOR_NEED, "wheel_static_over_peak": WHEEL_NEED},
           "wheel_static_rating_over_the_loaded_cart_on_one_wheel": on_one_wheel,
           "note": "provisional, drawing, hand sums and a linear FEA only, nothing built or pushed; the wheel's rolling rating is under the peak "
                   "(it stands still when it is pushed that hard, so the static rating is the one compared); see the round 9 report"}
    ok = all((abs(air - params.mm(p["anti_tip"]["clearance"])) < 0.1, lowest_still > air, ramp_wheel >= RAMP_AIR_MM, ramp_still >= RAMP_AIR_MM,
              first == "bumper_foam", foam_lead >= FOAM_LEAD_MM - 0.05, unseen_ok, all(v[0] >= TURNING_GAP_MM for v in turning.values()), not panel["in_the_way"],
              hand["least_factor"] >= FACTOR_NEED, hand["wheel_static_over_peak"] >= WHEEL_NEED, on_one_wheel >= 1.0))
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


def envelope(p, named, neutral):
    bb = bbox_of([*named.values(), *(s for _, s in neutral)])
    size = (round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.max.Z, 1))
    limit = tuple(params.mm(p["envelope"][k]) for k in ("length", "width", "height"))
    ok = all(a <= b + 0.5 for a, b in zip(size, limit))
    return {"size_LxWxH": size, "limit": limit, "pass": ok}, ok


def caster_sweep(named):
    """Casters at any angle against the frame, and casters and drive wheels against each other."""
    static, sweep = [s for s in named.values() if s.label not in NOT_SOLID], []
    for a in range(0, 360, 30):
        v, where = interference(place_links(float(a)), static)
        sweep.append({"swivel_deg": a, "overlap_mm3": round(v, 1), "where": where})
    bad = [x for x in sweep if x["overlap_mm3"] > TOL_MM3]
    return {"poses": len(sweep), "interfering": bad, "pass": not bad}, not bad


def drive_axle(p, y, neutral):
    """Motor, two pillow blocks, hub and tyre, along Y (left side; the right one is mirrored). `y`: name -> bounding box."""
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
    return {**axle, "note": "provisional: goBILDA wheel, hub and blocks, StepperOnline brake (its length is from the maker's drawing, not measured), a first pick", "pass": ok}, ok


def fit(named, allowed, y):
    """Nothing inside anything else."""
    bad, keys = [], list(named)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if b in allowed.get(a, ()) or a in allowed.get(b, ()) or not boxes_touch(y[a], y[b], pad=0.0):
                continue
            v = overlap_volume(named[a], named[b])
            if v > TOL_MM3:
                bad.append({"parts": [a, b], "overlap_mm3": round(v, 1)})
    return {"parts": len(keys), "overlapping": bad, "pass": not bad}, not bad


def bracket_legs(named, allowed, y):
    """The fit again with the smaller corner bracket the drawing may also mean."""
    drawn, hf.BRACKET_LEG = hf.BRACKET_LEG, 20.0
    small = [(k, o) for k, s in hf.brackets().items() for o in named
             if o != k and k not in allowed.get(o, ()) and boxes_touch(s.bounding_box(), y[o], pad=0.0) and overlap_volume(s, named[o]) > TOL_MM3]
    hf.BRACKET_LEG = drawn
    return {"drawn": drawn, "clashes_with_20": small, "pass": not small}, not small


def screw_depth(named, allowed):
    """How deep each drawn M5 screw stands in a slot."""
    depth = {}
    for k, into in allowed.items():
        if k.startswith("screw_") and not k.startswith(IN_AN_END):
            for r in into:
                if hf.only_passes(k, r):
                    continue
                if r.startswith(RAILS) and r in named and (v := overlap_volume(named[k], named[r])) > 1:
                    depth[k] = round(v / (math.pi * 2.5 ** 2), 2)
    wrong = {k: v for k, v in depth.items() if not SLOT_MM[0] <= v <= SLOT_MM[1] + 0.01}
    return {"screws": len(depth), "least": min(depth.values()), "most": max(depth.values()), "limits": SLOT_MM, "wrong": wrong, "pass": not wrong}, not wrong


def taking_apart(named):
    """Can it be opened, bucket and rails in place?"""
    lid = way_out(named, ("electronics_cover", "electronics_cover_fan"), ("none",), LID_WAY)
    on_tray = ("tray_sheet", *(k for k in load_components()["layout"] if k not in hf.ON_FLOOR))
    tray = way_out(named, on_tray, ("electronics_cover", "screw_", "washer_tray"), TRAY_WAY)
    battery = way_out(named, ("battery",), ("battery_strap",), BATTERY_WAY)
    ok = not lid and not tray and not battery
    return {"battery_way_mm": BATTERY_WAY, "battery_hits": battery, "lid_way_mm": LID_WAY, "lid_hits": lid, "tray_way_mm": TRAY_WAY, "tray_hits": tray, "pass": ok}, ok


def adjusts(named):
    """Every "it can be moved that far" of the build guide, moved there: what does it run into? And the 20 Ah battery in the 15 Ah one's place."""
    out = {}
    for what, (move, on, ends) in ADJUST.items():
        moving = tuple(k for k in named if any(k == m or k.startswith(m + "_") for m in move) and k != "estop_contactor")
        assert moving, f"ADJUST: the drawing has no part named {move}"
        out[what] = {str(e): way_out(named, moving, on, (e,), step=1e3) for e in ends}
    b = named["battery"].bounding_box()
    big = max(load_components()["power"]["battery"]["fits"].values())
    out["20 Ah battery"] = way_out({**named, "battery": bd.Pos(b.max.X - big[0] / 2, 0, b.min.Z + big[2] / 2) * bd.Box(*big)}, ("battery",), ("battery_strap", "battery_stop_0", "battery_stop_1", "screw_stop"), ((0, 0, 0.01),), step=1e3)
    ok = not any(h for v in out.values() for h in (v.values() if v and isinstance(next(iter(v.values())), dict) else (v,)))
    return {**out, "pass": ok}, ok


PLASTIC = ("floor_sheet", "tray_sheet", "cover_", "asa_", "bucket", "electronics_cover", "radio_stop", "bumper_foam")


def radio_antenna(named):
    """No metal beside, in front of or above the radio board's antenna, up to the cargo box (Electrical, 30 Dec 2026). Plastic may be there."""
    c = load_components()
    x0, x1, y0, y1, z0 = boards.antenna_room(c["power"]["radio_stop"], c["layout"]["radio_stop"]["at"])
    room = bd.Pos((x0 + x1) / 2, (y0 + y1) / 2, z0) * bd.Box(x1 - x0, y1 - y0, 120, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    near = [k for k, s in named.items() if not k.startswith(PLASTIC) and (s & room) and (s & room).volume > TOL_MM3]
    return {"room_mm": [round(v, 1) for v in (x0, x1, y0, y1)], "metal_in_it": near, "pass": not near}, not near


WIRE_ROOM_MM = {"roboclaw_to_contactor": 20.0, "relays_to_fuse_block": 15.0, "relays_to_brake_board": 15.0, "k6_to_control_board": 15.0, "k6_to_fuse_block": 15.0, "fuse_block_to_lid": 15.0,
                "control_board_to_d1": 15.0, "control_board_to_lid": 15.0, "brake_board_to_lid": 15.0, "fan_to_boards": 20.0, "fuse_block_front_to_contactor": 15.0}      # 4 x a cable's thickness to bend it: 16 mm for 12 AWG, 12 for
                # 16 AWG; 15 for a screwdriver (docs/reports/2026-12-24-whole-cart-check/details/wiring.md, Room)


STRAP_ROOM = 11.0        # least free width under each strap slot, for 10 mm hook-and-loop: chosen


def strap_room(named):
    """A strap must get out below the floor: under every slot, 11 mm of its length and 20 mm down, free of rails, brackets and caster plates."""
    z, got, bad = params.mm(params.load()["body"]["frame"]["z_min"]) + hf.RAIL, {}, []
    near = {k: (s, s.bounding_box()) for k, s in named.items() if k != "floor_sheet" and "strap" not in k}
    for name, x, y, long in hf.strap_slots():
        best, hit = 0.0, []
        for k in range(int(long - STRAP_ROOM) + 1):
            x0 = x - long / 2 + k
            probe = hf.ext(x0, x0 + STRAP_ROOM, y - 1.5, y + 1.5, z - 20.5, z - 0.5)
            hit = [n for n, (s, b) in near.items() if b.max.X > x0 and b.min.X < x0 + STRAP_ROOM and b.max.Y > y - 1.5 and b.min.Y < y + 1.5 and b.max.Z > z - 20.5 and b.min.Z < z - 0.5 and overlap_volume(s, probe) > 1]
            if not hit:
                best = STRAP_ROOM
                break
        got[name] = best or hit
        if not best:
            bad.append(name)
    return {"slots": got, "pass": not bad}


def wire_room(named):
    """Is there room to bend a wire and turn a screwdriver at every row of terminals under the lid? Until 30 Dec 2026 nobody looked: six wires had 14 mm."""
    b = {k: named[k].bounding_box() for k in ("roboclaw", "estop_contactor", "fuse_disconnect", "relay_k2", "relay_k6", "board_brake", "board_control", "d1", "electronics_cover_fan")}
    inside = frame.COVER[2] - frame.LID_T
    fan = b["electronics_cover_fan"]
    before = [v for k, v in b.items() if k != "electronics_cover_fan" and v.min.X < fan.max.X and v.max.X > fan.min.X and v.max.Z > fan.min.Z]
    got = {"roboclaw_to_contactor": b["roboclaw"].min.Y - b["estop_contactor"].max.Y, "relays_to_fuse_block": b["relay_k2"].min.Y - b["fuse_disconnect"].max.Y,
           "relays_to_brake_board": b["board_brake"].min.Y - b["relay_k2"].max.Y, "k6_to_control_board": b["board_control"].min.Y - b["relay_k6"].max.Y,
           "k6_to_fuse_block": b["relay_k6"].min.Y - b["fuse_disconnect"].max.Y, "fuse_block_to_lid": b["fuse_disconnect"].min.Y + inside,
           "control_board_to_d1": b["board_control"].min.Y - b["d1"].max.Y, "control_board_to_lid": inside - b["board_control"].max.Y, "brake_board_to_lid": inside - b["board_brake"].max.Y,
           "fan_to_boards": min(fan.min.Y - v.max.Y for v in before)}
    fuse, notch = b["fuse_disconnect"], [(y - w / 2, y + w / 2) for y, w, h in frame.REAR_NOTCHES if h >= 30]
    got["fuse_block_front_to_contactor"] = b["estop_contactor"].min.X - fuse.max.X
    stud = (fuse.min.Y + fuse.max.Y) / 2                                    # the studs stand on its long middle line, one at each end
    behind = fuse.min.X - (frame.COVER[0] + frame.LID_T)                    # 1 mm: nobody looked at the block's two ends until 31 Dec 2026
    got = {k: round(v, 1) for k, v in got.items()}
    out = behind >= 15 or any(a <= stud - 15 and stud + 15 <= z for a, z in notch)
    ok = out and all(got[k] >= need - 0.05 for k, need in WIRE_ROOM_MM.items())
    return {"room_mm": got, "need_mm": WIRE_ROOM_MM, "fuse_block_rear_stud": {"to_the_lid_mm": round(behind, 1), "wire_goes_out_through_a_notch": out}, "pass": ok}, ok


NUT_AND_END = 4.0 + 0.3  # an M3 LOCK nut, and its nylon ring full of thread. Counted as a plain nut (2.4) until 31 Dec 2026: the ring got none


def board_screws():
    """Do the M3 sets that hold the boards reach through sheet, spacer, board and nut? They are not drawn, so nothing else would notice."""
    power, got = load_components()["power"], {}
    for key, foot, long, sheet in (("roboclaw", frame.ROBOCLAW_FEET, 20, hf.TRAY_T), ("board_control", None, 20, hf.TRAY_T), ("radio_stop", None, 20, hf.FLOOR_T), ("board_brake", None, 20, hf.TRAY_T)):
        got[key] = round(long - (sheet + (foot or power[key]["standoff"]) + boards.THICK + NUT_AND_END), 1)
    ok = all(0 <= v < 6 for v in got.values())
    return {"thread_to_spare_mm": got, "pass": ok}, ok


def bucket_stands_on(named):
    """Does the bucket stand on something? (until 2026-12-24 it hung in an open frame)"""
    pressed = bd.Pos(0, 0, -1) * named["bucket"]
    carried = sorted(n for n in named if n != "bucket" and not n.startswith("screw_") and overlap_volume(pressed, named[n]) > 100)
    return carried, len(carried) >= 2


def ground_clearance(named):
    """The lowest point that does not roll."""
    lowest = min(x.bounding_box().min.Z for x in named.values() if not x.label.startswith("antitip_wheel"))
    return round(lowest, 1), lowest >= 40


def main():
    p = params.load()
    results, failed = {}, []
    named, allowed = build_parts()
    neutral = place_links()
    y = {k: s.bounding_box() for k, s in named.items()}

    def note(key, got, name=None):
        results[key], ok = got
        if not ok:
            failed.append(name or key)
    note("envelope_mm", envelope(p, named, neutral), "envelope")
    results["bucket_rim_mm"] = round(params.mm(p["body"]["bucket"]["z_max"]), 1)
    note("caster_sweep", caster_sweep(named))
    note("drive_axle_mm", drive_axle(p, y, neutral), "drive_axle")
    note("fit", fit(named, allowed, y))
    note("bracket_legs_mm", bracket_legs(named, allowed, y), "bracket_legs")
    note("screw_depth_mm", screw_depth(named, allowed), "screw_depth")
    note("taking_apart", taking_apart(named))
    note("adjusts", adjusts(named))
    note("radio_antenna", radio_antenna(named))
    note("wire_room", wire_room(named))
    got = strap_room(named)
    note("strap_room", (got, got["pass"]))
    note("board_screws", board_screws())
    note("curb_sensors_look", curb_sensors_look(p))
    note("sleeves_seated", sleeves_seated(named))
    note("battery_held", battery_held(named))
    got = behind_the_cart(p, named)
    note("behind_the_cart", (got, got["pass"]))
    note("finger_gaps", finger_gaps(named, {lbl: next(s for s in leaves(sh) if s.label == "tyre") for lbl, sh in neutral if lbl.startswith("wheel_")}))
    note("stop_button_room", stop_button_room(named))
    note("bucket_stands_on", bucket_stands_on(named))
    note("anti_tip_mm", anti_tip_checks(p, named, neutral), "anti_tip")
    note("ground_clearance_mm", ground_clearance(named), "ground_clearance")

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
        for clash in results["fit"]["overlapping"]:
            print(f"  {clash['parts'][0]}  and  {clash['parts'][1]}")
    if failed:
        raise SystemExit(f"CAD CHECKS FAILED: {', '.join(failed)}")
    print("cad checks: ok")


if __name__ == "__main__":
    main()
