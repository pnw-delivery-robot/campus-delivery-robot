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
- bucket volume; sideways tip angle from the params masses
(Fit and cable lengths of the deck parts: tools/placement_eval.py. Forward tip under braking:
tools/gen_model.py and, at the tag gazebo-final, tests/brake_tip_test.py.)
"""
import json
import math
from pathlib import Path

from cad.build123d import leaves, overlap_volume

import build123d as bd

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
SLOT_MM = (3.5, 6.0)     # least and most screw past a rail's face: chosen; a generic 6 mm slot is 6.0 deep, the maker's was not found (test 2)
IN_AN_END = ("screw_tie", "screw_post_axial", "screw_end_top", "screw_gps")      # these go into a tapped end, not a slot
RAILS = ("lower_", "top_", "upright", "lidar_rail", "caster_rail", "post", "mast", "l2_head_rail", "battery_stop")
LID_WAY = ((0, 0, 72), (30, 0, 72), (30, 420, 72))          # up, forward, out to the left
TRAY_WAY = ((0, 0, 32), (0, 420, 32))                       # up over the frame's brackets, out to the left
BRAKE_AIR_MM = 0.5       # least air between the brake and the collar, which turns: chosen
NOT_SOLID = ("axle_left", "axle_right")     # the axle passes through its wheel on purpose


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
    tray = way_out(named, on_tray, ("electronics_cover", "screw_"), TRAY_WAY)
    results["taking_apart"] = {"lid_way_mm": LID_WAY, "lid_hits": lid, "tray_way_mm": TRAY_WAY, "tray_hits": tray, "pass": not lid and not tray}
    if lid or tray:
        failed.append("taking_apart")

    # does the bucket stand on something? (until 2026-12-24 it hung in an open frame)
    pressed = bd.Pos(0, 0, -1) * named["bucket"]
    carried = sorted(n for n in keys if n != "bucket" and not n.startswith("screw_") and overlap_volume(pressed, named[n]) > 100)
    results["bucket_stands_on"] = carried
    if len(carried) < 2:
        failed.append("bucket_stands_on")

    # ground clearance (lowest point that does not roll)
    lowest = min(x.bounding_box().min.Z for x in body_leaves)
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
