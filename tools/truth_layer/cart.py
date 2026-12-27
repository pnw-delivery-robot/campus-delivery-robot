"""The cart's numbers for Unity: params/cart.yaml as cart.json."""
from __future__ import annotations

import copy
import math
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def cart_json(sha: str, now: str) -> dict:
    """The cart's numbers for Unity, from params/cart.yaml (the single source of truth), names kept.
    Poses stay as the YAML has them: [x, y, z, roll, pitch, yaw] in base_link (x forward, y left, z up; metres,
    radians; origin on the ground under the middle of the drive axle). Keys ending in _computed are worked out here."""
    p = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    s, w, c, d, b = p["sensors"], p["wheel"], p["caster"], p["drivetrain"], p["body"]
    cam, li, l3 = s["camera"], s["lidar"], s.get("lidar3d")
    out = {
        "schema": 1, "units": "metres, kilograms, radians, seconds; degrees where a key ends in _deg",
        "generated": now, "generator": "tools/unity_export.py", "source": "params/cart.yaml", "source_commit": sha,
        "frame": "base_link: x forward, y left, z up; origin on the ground under the middle of the drive axle. pose = [x, y, z, roll, pitch, yaw]",
        "simulation_only": True,
        "meta": p["meta"],
        "envelope": p["envelope"],
        "mass_budget": p["mass_budget"],
        "mass": {"body": b["mass"], "wheel": w["mass"], "caster_wheel": c["wheel_mass"], "caster_fork": c["fork_mass"],
                 "total_computed": round(b["mass"] + 2 * w["mass"] + 2 * (c["wheel_mass"] + c["fork_mass"]), 3),
                 "total_note": "body.mass + 2 wheel.mass + 2 (caster.wheel_mass + caster.fork_mass), as tools/gen_model.py mass_and_com; no payload",
                 "com": list(b["com"])},
        "wheel": {k: w[k] for k in ("radius", "width", "mass", "friction")},
        "caster": {k: c[k] for k in ("pin_x", "pin_y", "radius", "width", "trail", "wheel_mass", "fork_mass", "friction")},
        "drivetrain": {"layout": d["layout"], "track_width": d["track_width"], "max_speed": d["max_speed"],
                       "service_speed": d["service_speed"], "max_accel": d["max_accel"], "max_decel": d["max_decel"],
                       "motor": d["motor"]},
        "footprint": p["footprint"],
        # The body's boxes, mass and centre of mass, for the Unity cart's collision boxes and inertia (CartBuilder,
        # CartAgent): the boxes and the inertia formula tools/gen_model.py gave the Gazebo cart (tag gazebo-final).
        "body": copy.deepcopy(b),
        "sensors": {
            "camera": {"pose": list(cam["pose"]), "rate": cam["rate"], "width": cam["width"], "height": cam["height"],
                       "hfov_deg": cam["hfov_deg"],
                       "vfov_deg_computed": round(math.degrees(2 * math.atan(math.tan(math.radians(cam["hfov_deg"]) / 2) * cam["height"] / cam["width"])), 3),
                       "vfov_note": "2 atan(tan(hfov / 2) * height / width): Unity cameras take the vertical angle"},
            "lidar": {"pose": list(li["pose"]), "fov_deg": li["fov_deg"], "rate": li["rate"], "samples": li["samples"],
                      "angular_resolution_deg_computed": round(li["fov_deg"] / li["samples"], 4),
                      "range_min": li["range_min"], "range_max": li["range_max"], "noise_std": li["noise_std"]},
        },
    }
    if p.get("anti_tip"):
        # Two free wheels ahead of the drive axle, off the ground. Copied whole; the Unity cart does not build them yet: CartBuilder
        # would add two freely rolling spheres of wheel.radius at (axle_x, +-axle_y, clearance + wheel.radius).
        out["anti_tip"] = copy.deepcopy(p["anti_tip"])
    if l3:
        out["sensors"]["lidar3d"] = {
            "pose": list(l3["pose"]), "elevation_min_deg": l3["elevation_min_deg"], "elevation_max_deg_computed": 90.0,
            "fov_note": "a hemisphere about the unit's own axis: 360 deg around it, from elevation_min_deg up to the axis (90 deg), as tools/gen_model.py",
            "spokes_per_s": l3["spokes_per_s"], "rev_per_s": l3["rev_per_s"], "points_per_s": l3["points_per_s"],
            "rate_computed": l3["rev_per_s"],
            "spokes_per_rev_computed": int(l3["spokes_per_s"] / l3["rev_per_s"]),
            "points_per_spoke_computed": int(l3["points_per_s"] / l3["spokes_per_s"]),
            "resolution_note": "int(spokes_per_s / rev_per_s) spokes per turn, int(points_per_s / spokes_per_s) points along each, as tools/gen_model.py",
            "range_min": l3["range_min"], "range_max": l3["range_max"], "noise_std": l3["noise_std"],
            "status": "proposed part (Unitree L2, D-017): not bought, not bench-checked"}
    return out
