# /// script
# dependencies = ["pyyaml"]
# ///
"""Automatic design checks for the bare-bones cart. Writes cad/checks.json; exits 1 if a check fails.

    cad run src/checks.py

- envelope: the whole cart, mast and antenna included, fits params.envelope
- caster sweep: a caster swung to any angle never enters the frame, the deck parts or a driven wheel
- driven wheels clear the frame
- drive axle: the pillow block fits between the motor and the tyre, the motor shaft reaches the wheel's middle, the
  motors do not meet in the middle of the cart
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
from frame import build_body
from lib import params

OUT = Path(__file__).resolve().parents[1] / "checks.json"
TOL_MM3 = 1.0
TYRE_GAP_MM = 5.0        # least air between the pillow block and the tyre: chosen, the wheel and its hub are not picked
ROLLING = ("tyre", "hub_face", "accent_ring", "caster_plate", "caster_leg_left", "caster_leg_right")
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

    body = build_body()
    body_leaves = list(leaves(body))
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

    # drive axle: motor face, plate, pillow block, tyre, all along Y (left side; the right one is mirrored)
    y = {s.label: s.bounding_box() for s in body_leaves if s.label.endswith("_left")}
    tyre_in = params.mm(p["drivetrain"]["track_width"] - p["wheel"]["width"]) / 2
    middle = params.mm(p["drivetrain"]["track_width"]) / 2
    axle = {"motor_face_to_tyre": round(tyre_in - y["gearmotor_left"].max.Y, 1),
            "pillow_block_to_tyre": round(tyre_in - y["pillow_block_left"].max.Y, 1),
            "shaft_past_wheel_middle": round(y["axle_left"].max.Y - middle, 1),
            "between_the_two_motors": round(2 * y["gearmotor_left"].min.Y, 1)}
    ok = axle["pillow_block_to_tyre"] >= TYRE_GAP_MM and axle["shaft_past_wheel_middle"] >= 0 and axle["between_the_two_motors"] > 0
    results["drive_axle_mm"] = {**axle, "note": "the pillow block is a placeholder, no product chosen", "pass": ok}
    if not ok:
        failed.append("drive_axle")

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
    if failed:
        raise SystemExit(f"CAD CHECKS FAILED: {', '.join(failed)}")
    print("cad checks: ok")


if __name__ == "__main__":
    main()
