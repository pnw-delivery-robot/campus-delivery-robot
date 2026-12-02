#!/usr/bin/env python3
"""Where should a forward-looking 3D LiDAR go, and how should it be tilted?

Geometry only: it casts the sensor's rays (one revolution) at simple targets in front of the cart and counts
the returns that land on each. Nothing here is a measurement, and nothing is simulated in Gazebo.

The sensor model is the Unitree 4D LiDAR L2 as far as its published figures go (params/cart.yaml,
sensors.lidar3d): a hemisphere of 360 x 96 deg around the unit's axis, scanned as "spokes" that run from the
axis out to 6 deg past the unit's base plane. 216 spokes a second and 5.55 revolutions a second give 38 spokes
per revolution; 64,000 points a second give 296 points along each spoke. The spokes are assumed to fall in
the same places every revolution, which is the pessimistic case.

    python tools/lidar3d_mount.py                       # table for the candidate mounts
    python tools/lidar3d_mount.py --out docs/reports/<date>/lidar3d_mount.json
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]

# targets: (name, centre x offset from "distance ahead of the cart front", size x, size y, bottom z, top z)
TARGETS = [
    ("bench seat, 5 cm thick at 0.43 m", 0.45, 1.5, 0.405, 0.455),
    ("picnic-table seat board at 0.44 m", 0.25, 1.8, 0.42, 0.46),
    ("wheel stop, 12 cm high", 0.15, 1.8, 0.0, 0.12),
    ("scooter deck, 16 cm high, 12 cm deep", 0.12, 1.0, 0.08, 0.16),
    ("box 10 x 10 x 10 cm on the ground", 0.10, 0.10, 0.0, 0.10),
    ("bollard 16 cm wide", 0.16, 0.16, 0.0, 0.90),
    ("bar across the path at 0.80 m, 5 cm thick", 0.05, 1.5, 0.775, 0.825),
]
DISTANCES = (1.0, 1.5, 2.0, 3.0, 4.0)


def rays(spec: dict) -> np.ndarray:
    """Unit vectors of one revolution in the SENSOR frame (z = the unit's axis)."""
    n_spoke = int(spec["spokes_per_s"] / spec["rev_per_s"])          # 38.9 -> 38: never more than the real unit
    n_along = int(spec["points_per_s"] / spec["spokes_per_s"])
    az = np.arange(n_spoke) * 2 * math.pi / n_spoke
    el = np.linspace(math.radians(spec["elevation_min_deg"]), math.pi / 2, n_along)
    a, e = np.meshgrid(az, el, indexing="ij")
    return np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], -1).reshape(-1, 3)


def rot_y(pitch: float) -> np.ndarray:
    c, s = math.cos(pitch), math.sin(pitch)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def hit_box(o, d, lo, hi):
    """Distance along each ray to an axis-aligned box, inf where missed."""
    with np.errstate(divide="ignore", invalid="ignore"):
        t1, t2 = (lo - o) / d, (hi - o) / d
    tn, tf = np.nanmax(np.minimum(t1, t2), 1), np.nanmin(np.maximum(t1, t2), 1)
    return np.where((tf >= tn) & (tf > 0), np.maximum(tn, 0), np.inf)


def evaluate(cart: dict, x: float, z: float, pitch_deg: float) -> dict:
    spec, fp = cart["sensors"]["lidar3d"], cart["footprint"]
    B = cart["body"]
    o = np.array([x, 0.0, z])
    d = rays(spec) @ rot_y(math.radians(pitch_deg)).T
    half = fp["half_width"] + 0.15
    # the cart's own boxes: frame and bucket (returns from them are thrown away, and they shadow what is behind)
    own = [(np.array([B["frame"]["x_min"], -B["frame"]["y"] / 2, B["frame"]["z_min"]]), np.array([B["frame"]["x_max"], B["frame"]["y"] / 2, B["frame"]["z_max"]])),
           (np.array([B["bucket"]["x_min"], -B["bucket"]["y"] / 2, B["bucket"]["z_min"]]), np.array([B["bucket"]["x_max"], B["bucket"]["y"] / 2, B["bucket"]["z_max"]]))]
    t_own = np.minimum.reduce([hit_box(o, d, lo, hi) for lo, hi in own])
    with np.errstate(divide="ignore", invalid="ignore"):
        t_ground = np.where(d[:, 2] < 0, -o[2] / d[:, 2], np.inf)
    rng = spec["range_max"]
    g = o + d * np.where(np.isfinite(t_ground), t_ground, 0)[:, None]
    ground_ok = (t_ground < t_own) & (t_ground < rng) & (np.abs(g[:, 1]) <= half) & (g[:, 0] > fp["x_max"])
    res = {"x_m": x, "z_m": z, "pitch_deg": pitch_deg,
           "top_of_unit_m": round(z + 0.5 * (spec["size"][0] * abs(math.sin(math.radians(pitch_deg))) + spec["size"][2] * abs(math.cos(math.radians(pitch_deg)))), 3),
           "rays_per_revolution": len(d), "lost_on_the_cart_itself_pct": round(100 * float(np.mean(np.isfinite(t_own))), 1),
           "ground_first_seen_ahead_of_front_m": round(float(g[ground_ok, 0].min() - fp["x_max"]), 2) if ground_ok.any() else None,
           "ground_points_in_corridor_0_to_3m": int((ground_ok & (g[:, 0] < fp["x_max"] + 3.0)).sum()), "targets": {}}
    for name, sx, sy, z0, z1 in TARGETS:
        row = {}
        for dist in DISTANCES:
            near = fp["x_max"] + dist
            lo, hi = np.array([near, -sy / 2, z0]), np.array([near + sx, sy / 2, z1])
            t = hit_box(o, d, lo, hi)
            p = o + d * np.where(np.isfinite(t), t, 0)[:, None]
            ok = np.isfinite(t) & (t < t_own) & (t < t_ground + 1e-6) & (t < rng) & (np.abs(p[:, 1]) <= half)
            row[f"{dist:g} m"] = int(ok.sum())
        res["targets"][name] = row
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    cart = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    rows = [evaluate(cart, x, z, p) for (x, z) in ((0.0, 0.53), (0.0, 0.80)) for p in (70, 90, 105, 120)]
    for r in rows:
        worst2 = min(v["2 m"] for v in r["targets"].values())
        worst3 = min(v["3 m"] for v in r["targets"].values())
        r["fewest_points_on_any_target"] = {"at 2 m": worst2, "at 3 m": worst3}
        print(f"z {r['z_m']:.2f} m, pitch {r['pitch_deg']:>3} deg | top {r['top_of_unit_m']:.3f} m | lost on the cart {r['lost_on_the_cart_itself_pct']:>4} % | "
              f"ground from {r['ground_first_seen_ahead_of_front_m']} m | fewest points on a target: {worst2} at 2 m, {worst3} at 3 m")
        for name, v in r["targets"].items():
            print(f"      {name:44} " + "  ".join(f"{k}: {n:>3}" for k, n in v.items()))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps({"note": "geometry only, one revolution, ideal ranges, no noise; not a measurement", "mounts": rows}, indent=1) + "\n")


if __name__ == "__main__":
    main()
