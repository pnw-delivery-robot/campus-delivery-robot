# /// script
# dependencies = ["pyyaml"]
# ///
"""Automatic design checks for the bare-bones cart. Writes cad/checks.json; exits 1 if a check fails.

    cad run src/checks.py

- envelope: the whole cart, mast and antenna included, fits params.envelope
- caster sweep: a caster swung to any angle never enters the frame, the deck parts or a driven wheel
- driven wheels clear the frame
- drive axle: the tyre clears the frame, the outer pillow block clears the hub, enough shaft is inside the hub, the two
  motors keep room between them
- fit: no part of the body is inside another one, except a screw in its thread and a shaft in its motor
- ground clearance: lowest point that is not a tyre or a caster
- bucket volume; sideways tip angle from the params masses
(Fit and cable lengths of the deck parts: tools/placement_eval.py. Forward tip under braking:
tools/gen_model.py and, at the tag gazebo-final, tests/brake_tip_test.py.)
"""
import json
import math
from pathlib import Path

from cad.build123d import leaves, overlap_volume

from cart import place_links
from frame import build_parts
from lib import params

OUT = Path(__file__).resolve().parents[1] / "checks.json"
TOL_MM3 = 1.0
TYRE_GAP_MM = 5.0        # least air between the tyre and the frame rail beside it: chosen
HUB_GAP_MM = 3.0         # least air between the hub, which turns, and the outer block: chosen; screw heads stand 2.2 mm out
HUB_GRIP_MM = 16.0       # least shaft inside the 20 mm hub, so both pinch bolts are on it: chosen
MOTOR_GAP_MM = 20.0      # least room between the backs of the two motors, for their plugs: chosen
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
            "between_the_two_motors": round(motor.min.Y - y["gearmotor_right"].max.Y, 1)}
    ok = (axle["tyre_to_the_frame"] >= TYRE_GAP_MM and axle["shaft_inside_the_hub"] >= HUB_GRIP_MM
          and axle["outer_block_to_the_hub"] >= HUB_GAP_MM and axle["between_the_two_motors"] >= MOTOR_GAP_MM)
    results["drive_axle_mm"] = {**axle, "note": "provisional: goBILDA wheel, hub and blocks, a first pick", "pass": ok}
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

    # does the bucket stand on something? (until 2026-12-24 it hung in an open frame)
    import build123d as bd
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
