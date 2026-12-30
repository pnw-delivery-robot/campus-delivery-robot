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


def cargo_front(p: dict) -> float:
    """x of the furthest forward the cargo can reach: the box's front end, or the back of the block that fills the box's front (body.bucket.block)."""
    b = p["body"]["bucket"]
    if not b.get("block"):
        return b["x_max"]
    return (b["x_min"] + b["x_max"]) / 2 + b["inside"][0] / 2 - b["block"]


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
        centre = [(cargo_front(p) + bk["x_min"]) / 2, 0.0, bk["z_min"] + 0.12]
        items.append((payload["mass"], [payload.get("x", centre[0]), payload.get("y", 0.0), payload.get("z", centre[2])]))
    m = sum(i[0] for i in items)
    return m, [sum(i[0] * i[1][k] for i in items) / m for k in range(3)]


def tip_limit(p: dict, payload_mass: float = 0.0, slope: float = 0.0, payload: dict | None = None) -> float:
    """Braking (m/s2) at which the cart starts to tip forward about the drive axle, driving down `slope`.
    The cargo sits in the middle of the bucket unless `payload` says where."""
    _, com = mass_and_com(p, payload or ({"mass": payload_mass} if payload_mass else None))
    a = math.atan(slope)
    return G * (-com[0] * math.cos(a) - com[2] * math.sin(a)) / com[2]


def side_tip_deg(p: dict, payload: dict | None = None) -> float:
    """Side slope that tips the cart standing still, over the line from a drive tyre to a caster turned inward."""
    _, com = mass_and_com(p, payload)
    c = p["caster"]
    (x0, y0), (x1, y1) = (0.0, p["drivetrain"]["track_width"] / 2), (c["pin_x"], c["pin_y"] - c["trail"])
    reach = abs((x1 - x0) * (com[1] - y0) - (y1 - y0) * (com[0] - x0)) / math.hypot(x1 - x0, y1 - y0)
    return math.degrees(math.atan2(reach, com[2]))


def bad_cargo(p: dict) -> dict:
    """The full load placed badly (assumed): its middle 0.215 m above the bucket's floor, 0.10 m to the left, 30 mm behind
    the furthest forward it can reach. The block in the box moves that point back; without a block it is the box's outside, the older and slightly harsher rule."""
    b = p["body"]["bucket"]
    return {"mass": p["mass_budget"]["payload_max"], "x": cargo_front(p) - 0.03, "y": 0.10, "z": b["z_min"] + 0.215}


def load_share(p: dict, payload: dict | None = None, slope: float = 0.0) -> float:
    """Part of the weight on the driven wheels, climbing `slope` (casters trailing)."""
    _, com = mass_and_com(p, payload)
    back = p["caster"]["pin_x"] - p["caster"]["trail"]
    return (com[0] - com[2] * slope - back) / -back


def anti_tip_touch(p: dict) -> float:
    """Nose-down angle (rad) at which the anti-tip wheels reach level ground, the cart turning about the drive axle. 0 without them."""
    a = p.get("anti_tip")
    if not a:
        return 0.0
    R, r, x = p["wheel"]["radius"], a["wheel"]["radius"], a["axle_x"]
    z = a["clearance"] + r
    lo, hi = 0.0, math.radians(45)
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if R + (z - R) * math.cos(mid) - x * math.sin(mid) > r else (lo, mid)
    return hi


def forward_push(p: dict, height: float, payload: dict | None = None) -> dict:
    """A level push forward on the rear mast, `height` above the ground, cart standing with its brakes on (N). `lifts_the_casters`: the
    cart starts to turn about the drive tyres' contact. `tips_it_over`: it has come down on the anti-tip wheels and turns over them.
    Rigid, level ground, nothing slides: a hand sum for the luggage-scale test, not a measurement."""
    m, com = mass_and_com(p, payload)
    out = {"height_m": height, "lifts_the_casters_n": round(m * G * -com[0] / height, 1)}
    a = p.get("anti_tip")
    if a:
        t, R = anti_tip_touch(p), p["wheel"]["radius"]

        def turned(x, z):                                    # a point of the cart after it has turned nose-down about the drive axle
            return x * math.cos(t) + (z - R) * math.sin(t), R + (z - R) * math.cos(t) - x * math.sin(t)
        cx, _ = turned(com[0], com[2])
        ax, _ = turned(a["axle_x"], a["clearance"] + a["wheel"]["radius"])
        _, hz = turned(p["body"]["mast"]["x"], height)
        out.update(anti_tip_wheels_touch_at_deg=round(math.degrees(t), 1), tips_it_over_n=round(m * G * (ax - cx) / hz, 1))
    return out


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
    front, rear = p["footprint"]["x_max"], min(p["footprint"]["x_min"], c["pin_x"] - c["trail"] - c["radius"])
    full, bad = {"mass": p["mass_budget"]["payload_max"]}, bad_cargo(p)
    at_rear = {**full, "x": b["bucket"]["x_min"] + 0.03}
    return {
        "mass_total_kg": round(mass, 3),   # cart only, without payload
        "payload_kg": round(pay.get("mass", 0.0), 3),
        "com_m": [round(v, 3) for v in cart_com],
        "drive_wheel_load_share": round(load_share(p), 2),
        "drive_wheel_load_share_loaded": {"cargo_centred": round(load_share(p, full), 2), "cargo_centred_up_1in12": round(load_share(p, full, 1 / 12), 2),
                                          "cargo_at_the_rear": round(load_share(p, at_rear), 2), "cargo_at_the_rear_up_1in12": round(load_share(p, at_rear, 1 / 12), 2)},
        "overall_length_m": round(max(front, r) - rear, 3),
        "overall_width_m": round(d["track_width"] + w["width"], 3),
        "overall_height_m": round(max(M["z_max"] + 0.025, lidar3d_top(p)), 3),
        "body_underside_m": round(F["z_min"], 3),
        "top_speed_no_load_mps": round(motor["no_load_rpm"] * 2 * math.pi / 60 * r, 3),
        "tip_forward_braking_mps2": {
            "empty_flat": round(tip_limit(p), 2),
            "loaded_flat": round(tip_limit(p, p["mass_budget"]["payload_max"]), 2),
            "loaded_down_1in12": round(tip_limit(p, p["mass_budget"]["payload_max"], 1 / 12), 2),
        },
        # the same load high, to the front and to one side: assumed, not a rule for how to load
        "bad_cargo": {"tip_forward_flat_mps2": round(tip_limit(p, payload=bad), 2), "tip_forward_down_1in12_mps2": round(tip_limit(p, slope=1 / 12, payload=bad), 2),
                      "side_slope_that_tips_it_deg": round(side_tip_deg(p, bad), 1)},
        "side_slope_that_tips_it_empty_deg": round(side_tip_deg(p), 1),
        # the luggage-scale test of docs/reports/2026-12-24-cad-sensor-mounts/tests.md: a pull forward on the mast, 0.70 m up
        "forward_push_on_the_mast": {"empty": forward_push(p, 0.70), "with_2p5_kg_in_the_bucket": forward_push(p, 0.70, {"mass": 2.5})},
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
    # A badly placed load eats into the 1.5; it fails only where an ordinary safety stop would really tip the cart.
    decel, bad = d.get("max_decel", d["max_accel"]), summary["bad_cargo"]["tip_forward_down_1in12_mps2"]
    if bad <= decel:
        problems.append(f"with badly placed cargo it tips at {bad} m/s2 down a 1:12 ramp; a safety stop brakes at {decel}")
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
    b = summary["bad_cargo"]["tip_forward_down_1in12_mps2"]
    print(f"badly placed cargo, braking down 1:12: tips at {b} m/s2, {b / p['drivetrain']['max_decel']:.2f} x max_decel (aim 1.5, fails at 1.0)")
    print("param checks: ok")


if __name__ == "__main__":
    main()
