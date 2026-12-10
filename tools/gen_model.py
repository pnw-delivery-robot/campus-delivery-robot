#!/usr/bin/env python3
"""The cart's mass, centre of mass, size and tip limits from params/cart.yaml, and the param checks.

Usage:
    python tools/gen_model.py [--params params/cart.yaml] [--out DIR]   # DIR/summary.yaml as well, if given

The cart (decision D-013) is two driven wheels on one axle and two swivel casters behind it. base_link has its
origin on the ground under the middle of the drive axle. The checks refuse params that do not fit the envelope or
the mass budget, or that tip forward under braking. The Unity cart is cart.json, written from the same params by
tools/unity_export.py; unity_bridge/tests hold its mass and centre of mass to mass_and_com() here. This file
wrote the Gazebo (SDF) model until D-024; that writer is at the tag `gazebo-final`.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
G = 9.81


def mass_and_com(p: dict, payload: dict | None = None) -> tuple[float, list[float]]:
    """Total mass and centre of mass of the cart (with an optional payload), in base_link."""
    w, c, b, half = p["wheel"], p["caster"], p["body"], p["drivetrain"]["track_width"] / 2
    items = [(b["mass"], b["com"])]
    for sign in (1.0, -1.0):
        items.append((w["mass"], [0.0, sign * half, w["radius"]]))
        items.append((c["fork_mass"], [c["pin_x"], sign * c["pin_y"], c["radius"] + 0.05]))
        items.append((c["wheel_mass"], [c["pin_x"] - c["trail"], sign * c["pin_y"], c["radius"]]))
    if payload and payload.get("mass"):
        bk = b["bucket"]
        centre = [(bk["x_min"] + bk["x_max"]) / 2, 0.0, bk["z_min"] + 0.12]
        items.append((payload["mass"], [payload.get("x", centre[0]), payload.get("y", 0.0), payload.get("z", centre[2])]))
    m = sum(i[0] for i in items)
    return m, [sum(i[0] * i[1][k] for i in items) / m for k in range(3)]


def tip_limit(p: dict, payload_mass: float = 0.0, slope: float = 0.0) -> float:
    """Braking (m/s2) at which the cart starts to tip forward about the drive axle, driving down `slope`."""
    _, com = mass_and_com(p, {"mass": payload_mass} if payload_mass else None)
    a = math.atan(slope)
    return G * (-com[0] * math.cos(a) - com[2] * math.sin(a)) / com[2]


def lidar3d_top(p: dict) -> float:
    """Highest point of the forward 3D LiDAR's body, 0 if the cart has none."""
    L3 = p["sensors"].get("lidar3d")
    if not L3:
        return 0.0
    pitch, (sx, _, sz) = L3["pose"][4], L3["size"]
    return L3["pose"][2] + 0.5 * (sx * abs(math.sin(pitch)) + sz * abs(math.cos(pitch)))


def summarize(p: dict) -> dict:
    """Mass, centre of mass, overall size and forward-tip braking limits of the cart."""
    w, c, d, b = p["wheel"], p["caster"], p["drivetrain"], p["body"]
    F, M, r = b["frame"], b["mast"], w["radius"]
    motor = d["motor"]
    pay = (p.get("randomization") or {}).get("payload") or {}
    mass, cart_com = mass_and_com(p)
    rear = min(F["x_min"], c["pin_x"] - c["trail"] - c["radius"])
    return {
        "mass_total_kg": round(mass, 3),   # cart only, without payload
        "payload_kg": round(pay.get("mass", 0.0), 3),
        "com_m": [round(v, 3) for v in cart_com],
        "drive_wheel_load_share": round((cart_com[0] - (c["pin_x"] - c["trail"])) / -(c["pin_x"] - c["trail"]), 2),
        "overall_length_m": round(max(F["x_max"], r) - rear, 3),
        "overall_width_m": round(d["track_width"] + w["width"], 3),
        "overall_height_m": round(max(M["z_max"] + 0.025, lidar3d_top(p)), 3),
        "body_underside_m": round(F["z_min"], 3),
        "top_speed_no_load_mps": round(motor["no_load_rpm"] * 2 * math.pi / 60 * r, 3),
        "tip_forward_braking_mps2": {
            "empty_flat": round(tip_limit(p), 2),
            "loaded_flat": round(tip_limit(p, p["mass_budget"]["payload_max"]), 2),
            "loaded_down_1in12": round(tip_limit(p, p["mass_budget"]["payload_max"], 1 / 12), 2),
        },
    }


def check(p: dict, summary: dict) -> list[str]:
    """Checks that fail the generation when the params are inconsistent."""
    e, problems = p["envelope"], []
    if summary["overall_length_m"] > e["length"]:
        problems.append(f"length {summary['overall_length_m']} m exceeds envelope {e['length']} m")
    if summary["overall_width_m"] > e["width"]:
        problems.append(f"width {summary['overall_width_m']} m exceeds envelope {e['width']} m")
    if summary["overall_height_m"] > e["height"]:
        problems.append(f"height {summary['overall_height_m']} m exceeds envelope {e['height']} m")
    if summary["mass_total_kg"] > p["mass_budget"]["all_up_max"] + 1e-6:
        problems.append(f"mass {summary['mass_total_kg']} kg exceeds budget {p['mass_budget']['all_up_max']} kg")
    w, c, d, b = p["wheel"], p["caster"], p["drivetrain"], p["body"]
    if not b["frame"]["y"] / 2 + 0.005 <= d["track_width"] / 2 - w["width"] / 2 + 1e-9:
        problems.append("the frame side overlaps the driven wheels")
    if c["pin_y"] + c["trail"] + c["radius"] > d["track_width"] / 2 + w["width"] / 2 + 1e-9:
        problems.append("a caster swings outside the width of the driven wheels")
    if 2 * c["radius"] + 0.02 > b["frame"]["z_min"] + 1e-9:
        problems.append("the casters do not fit under the frame")
    bk, fr = b["bucket"], b["frame"]
    if bk["x_min"] < fr["x_min"] or bk["x_max"] > fr["x_max"] or bk["y"] > fr["y"]:
        problems.append("the bucket overhangs the frame")
    if not 0.5 <= summary["drive_wheel_load_share"] <= 0.8:
        problems.append(f"driven wheels carry {summary['drive_wheel_load_share']:.0%} of the weight (want 50-80 %)")
    worst = min(summary["tip_forward_braking_mps2"].values())
    need = 1.5 * d.get("max_decel", d["max_accel"])
    if worst < need:
        problems.append(f"tips forward at {worst} m/s2 of braking; safety stops need {need} (1.5 x max_decel)")
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--params", default=str(ROOT / "params/cart.yaml"))
    ap.add_argument("--out", default=None, help="also write summary.yaml into this folder")
    args = ap.parse_args()

    p = yaml.safe_load(Path(args.params).read_text())
    summary = summarize(p)
    problems = check(p, summary)
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "summary.yaml").write_text(yaml.safe_dump(summary, sort_keys=False))
    for k, v in summary.items():
        print(f"{k}: {v}")
    if problems:
        raise SystemExit("PARAM CHECK FAILED:\n  - " + "\n  - ".join(problems))
    print("param checks: ok")


if __name__ == "__main__":
    main()
