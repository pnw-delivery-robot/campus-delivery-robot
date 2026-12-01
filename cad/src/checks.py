# /// script
# dependencies = ["pyyaml"]
# ///
"""Automatic design checks for the cart. Writes cad/checks.json; exits 1 if a check fails.

    cad run src/checks.py

- envelope: the cart (antenna flag excluded, like Starship's published size) fits params.envelope
- suspension sweep: wheels, arms and motors never enter the body through the rocker and bogie
  range (differential: right rocker = -left rocker). Reports the largest clean rocker angle.
- ground clearance: lowest point that is not a tyre
- cargo volume of the tub, static tip-over angles from params masses
"""
import json
import math
from pathlib import Path

import build123d as bd
from cad.build123d import leaves, overlap_volume

from cart import place_links
from body import build_body
from lib import params

OUT = Path(__file__).resolve().parents[1] / "checks.json"
STATIC = ("tray", "band", "visor_rim", "cargo_tub")   # what a wheel, arm or motor must never enter
TOL_MM3 = 1.0


def bbox_of(shapes):
    bb = None
    for s in shapes:
        b = s.bounding_box()
        bb = b if bb is None else bb.add(b)
    return bb


def boxes_touch(a, b, pad=0.5):
    return (a.min.X - pad <= b.max.X and b.min.X - pad <= a.max.X and a.min.Y - pad <= b.max.Y
            and b.min.Y - pad <= a.max.Y and a.min.Z - pad <= b.max.Z and b.min.Z - pad <= a.max.Z)


def interference(links, body_parts):
    worst, where = 0.0, ""
    boxes = [(bp, bp.bounding_box()) for bp in body_parts]
    for label, shape in links:
        for part in leaves(shape):
            pb = part.bounding_box()
            for bp, bb in boxes:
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
    static = [s for s in body_leaves if s.label in STATIC]

    # envelope
    neutral = place_links()
    shapes = [s for s in body_leaves if not s.label.startswith("flag")] + [s for _, s in neutral]
    bb = bbox_of(shapes)
    size = (round(bb.size.X, 1), round(bb.size.Y, 1), round(bb.max.Z, 1))
    limit = (params.mm(env["length"]), params.mm(env["width"]), params.mm(env["height"]))
    ok = all(a <= b + 0.5 for a, b in zip(size, limit))
    results["envelope_mm"] = {"size_LxWxH": size, "limit": limit, "pass": ok}
    if not ok:
        failed.append("envelope")
    flag_top = max(s.bounding_box().max.Z for s in body_leaves if s.label.startswith("flag"))
    results["flag_top_mm"] = round(flag_top, 1)

    # suspension sweep
    s = p["suspension"]
    rl, bl = s["rocker_limit_deg"], s["bogie_limit_deg"]
    poses = [(a, 0.0) for a in range(-rl, rl + 1, 5)] + [(0.0, b) for b in (-bl, -bl / 2, bl / 2, bl)]
    poses += [(a, b) for a in (-rl, rl) for b in (-bl, bl)]
    sweep, clean = [], []
    for ra, ba in poses:
        v, where = interference(place_links((ra, -ra), (ba, ba)), static)
        sweep.append({"rocker_deg": ra, "bogie_deg": ba, "overlap_mm3": round(v, 1), "where": where})
        if v <= TOL_MM3 and ba == 0.0:
            clean.append(abs(ra))
    bad = [x for x in sweep if x["overlap_mm3"] > TOL_MM3]
    rocker_clean = max(a for a in range(0, rl + 1, 5)
                       if all(x["overlap_mm3"] <= TOL_MM3 for x in sweep
                              if x["bogie_deg"] == 0.0 and abs(x["rocker_deg"]) <= a))
    results["suspension_sweep"] = {"poses": len(sweep), "interfering": bad,
                                   "rocker_clean_to_deg": rocker_clean,
                                   "rocker_limit_deg": rl, "pass": not bad}
    if bad:
        failed.append("suspension_sweep")

    # ground clearance (lowest non-tyre point, neutral pose)
    lowest = min(part.bounding_box().min.Z for _, sh in neutral for part in leaves(sh)
                 if part.label not in ("tyre", "hub_face", "accent_ring"))
    lowest = min(lowest, min(x.bounding_box().min.Z for x in body_leaves))
    results["ground_clearance_mm"] = round(lowest, 1)
    if lowest < 40:
        failed.append("ground_clearance")

    # cargo and stability
    c = p["cargo"]["size"]
    tub_depth = params.mm(p["body"]["upper"]["z_max"] - p["body"]["upper"]["z_min"]) - 13
    results["cargo_tub_litres"] = round(params.mm(c["x"]) * params.mm(c["y"]) * tub_depth / 1e6, 1)
    results["cargo_with_lid_dome_litres"] = round(params.mm(c["x"]) * params.mm(c["y"]) * params.mm(c["z"]) / 1e6, 1)
    com_z = p["body"]["com_z"]
    half_track = p["drivetrain"]["track_width"] / 2
    half_base = (p["drivetrain"]["wheel_x"]["front"] - p["drivetrain"]["wheel_x"]["rear"]) / 2
    results["tip_angle_deg"] = {"sideways": round(math.degrees(math.atan2(half_track, com_z)), 1),
                                "fore_aft": round(math.degrees(math.atan2(half_base, com_z)), 1),
                                "note": "rigid-body estimate from params com_z; payload raises the CoM"}
    results["failed"] = failed
    OUT.write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results, indent=2))
    if failed:
        raise SystemExit(f"CAD CHECKS FAILED: {', '.join(failed)}")
    print("cad checks: ok")


if __name__ == "__main__":
    main()
