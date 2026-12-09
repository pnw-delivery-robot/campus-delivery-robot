#!/usr/bin/env python3
"""Street furniture a US campus has, as simple shapes for the simulator.

Each kind is a list of parts: ("box", x, y, z, sx, sy, sz) or ("cyl", x, y, z, radius, height), in the item's
own frame (x along the item, z up from the ground, z = centre of the part). Sizes are typical ones, not
measurements of anything at PNW. What matters for the cart is WHERE each thing is solid: a 2D LiDAR only sees
what crosses its scan plane, so a bench is two thin legs to it, and a parking block is nothing.

Used by tools/gen_campus.py (random furniture beside walkways) and tests/furniture_detection_test.py.

    python tools/campus_furniture.py --plane 0.26       # what a scan plane at this height meets, per kind
"""
from __future__ import annotations

import argparse
import json
import math

WOOD, METAL, DARK, GREEN, RED, CONCRETE, BLUE, ORANGE = ((0.45, 0.32, 0.2), (0.55, 0.57, 0.6), (0.15, 0.15, 0.17),
                                                         (0.15, 0.3, 0.2), (0.75, 0.15, 0.12), (0.62, 0.62, 0.6),
                                                         (0.15, 0.3, 0.6), (0.9, 0.45, 0.1))



def _round_table() -> list:
    """Top 1.16 m across and 0.76 m up, four seats 0.47 m up reaching 0.98 m from the centre. Each seat sits on
    a leg that leans outward, so at the 2D LiDAR's height the leg ends about 0.26 m inside the seat's edge."""
    parts = [("cyl", 0, 0, 0.73, 0.58, 0.06), ("box", 0, 0, 0.35, 0.20, 0.20, 0.70)]
    for ux, uy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        along = lambda r, t: (r, t) if ux else (t, r)      # box size: radial length, tangential width  # noqa: E731
        parts += [("box", 0.80 * ux, 0.80 * uy, 0.44, *along(0.36, 0.80), 0.06),      # the seat, 0.62 to 0.98 m out
                  ("box", 0.30 * ux, 0.30 * uy, 0.11, *along(0.40, 0.08), 0.22),      # leg, low part, 0.10 to 0.50 m out
                  ("box", 0.56 * ux, 0.56 * uy, 0.315, *along(0.32, 0.08), 0.19)]     # leg, high part, 0.40 to 0.72 m out
    return parts


# kind: {"radius": for scoring and spacing, "colour", "parts": [...], "weight": how often gen_campus places it,
#        "test_yaw": how the detection test turns it (default: long side across the path for the long kinds)}
CATALOGUE = {
    "bench": {"radius": 0.85, "colour": WOOD, "weight": 5, "parts": [
        ("box", 0, 0, 0.43, 1.5, 0.45, 0.05), ("box", 0, -0.20, 0.66, 1.5, 0.05, 0.40),
        ("box", 0.65, 0, 0.20, 0.06, 0.40, 0.40), ("box", -0.65, 0, 0.20, 0.06, 0.40, 0.40)]},
    "picnic_table": {"radius": 1.1, "colour": WOOD, "weight": 2, "parts": [
        ("box", 0, 0, 0.74, 1.8, 0.75, 0.05), ("box", 0, 0.62, 0.44, 1.8, 0.25, 0.04), ("box", 0, -0.62, 0.44, 1.8, 0.25, 0.04),
        ("box", 0.7, 0.3, 0.36, 0.08, 0.08, 0.72), ("box", 0.7, -0.3, 0.36, 0.08, 0.08, 0.72),
        ("box", -0.7, 0.3, 0.36, 0.08, 0.08, 0.72), ("box", -0.7, -0.3, 0.36, 0.08, 0.08, 0.72),
        ("box", 0.7, 0, 0.40, 0.08, 1.5, 0.06), ("box", -0.7, 0, 0.40, 0.08, 1.5, 0.06)]},
    "bin": {"radius": 0.30, "colour": GREEN, "weight": 4, "parts": [("cyl", 0, 0, 0.5, 0.30, 1.0)]},
    "recycling_station": {"radius": 0.70, "colour": BLUE, "weight": 1, "parts": [("box", 0, 0, 0.55, 1.2, 0.5, 1.1)]},
    "lamp_post": {"radius": 0.15, "colour": DARK, "weight": 4, "parts": [("cyl", 0, 0, 0.15, 0.15, 0.3), ("cyl", 0, 0, 2.0, 0.08, 4.0)]},
    "bollard": {"radius": 0.08, "colour": DARK, "weight": 3, "parts": [("cyl", 0, 0, 0.45, 0.08, 0.9)]},
    "bike_rack": {"radius": 1.0, "colour": METAL, "weight": 2, "parts": [
        p for y in (-0.8, 0.0, 0.8) for p in (("cyl", -0.3, y, 0.425, 0.025, 0.85), ("cyl", 0.3, y, 0.425, 0.025, 0.85),
                                               ("box", 0, y, 0.85, 0.65, 0.05, 0.05))]},
    "bicycle": {"radius": 0.9, "colour": RED, "weight": 2, "parts": [
        ("box", 0.52, 0, 0.33, 0.66, 0.04, 0.66), ("box", -0.52, 0, 0.33, 0.66, 0.04, 0.66),
        ("box", 0, 0, 0.62, 1.0, 0.04, 0.06), ("cyl", -0.2, 0, 0.75, 0.02, 0.3)]},
    "scooter": {"radius": 0.55, "colour": DARK, "weight": 2, "parts": [
        ("box", 0, 0, 0.12, 1.0, 0.12, 0.08), ("cyl", 0.45, 0, 0.60, 0.02, 1.0), ("box", 0.45, 0, 1.10, 0.04, 0.45, 0.04)]},
    "hydrant": {"radius": 0.12, "colour": RED, "weight": 1, "parts": [("cyl", 0, 0, 0.30, 0.12, 0.6)]},
    "planter": {"radius": 0.70, "colour": CONCRETE, "weight": 2, "parts": [("box", 0, 0, 0.25, 1.0, 1.0, 0.5)]},
    "a_frame_sign": {"radius": 0.35, "colour": ORANGE, "weight": 1, "parts": [("box", 0, 0, 0.47, 0.05, 0.6, 0.9)]},
    "cone": {"radius": 0.15, "colour": ORANGE, "weight": 1, "parts": [("box", 0, 0, 0.015, 0.28, 0.28, 0.03), ("cyl", 0, 0, 0.25, 0.07, 0.45)]},
    # car-park furniture: never placed beside walkways by gen_campus (weight 0), used by the detection test
    "wheel_stop": {"radius": 0.9, "colour": CONCRETE, "weight": 0, "parts": [("box", 0, 0, 0.06, 0.15, 1.8, 0.12)]},
    # Seen at PNW Hammond in Jih's videos of 2026-12-02 (docs/survey/video-notes-2026-12-02.md). The SHAPES are
    # from the videos; every SIZE is an estimate from typical products, to be replaced by the route survey.
    # Weight 0: not scattered at random; they get placed where they really stand once that is measured.
    # A concrete slab on a narrower brick base: rows of them between the columns of a covered walkway.
    "slab_bench": {"radius": 0.75, "colour": CONCRETE, "weight": 0, "parts": [
        ("box", 0, 0, 0.40, 1.40, 0.50, 0.10), ("box", 0, 0, 0.175, 0.90, 0.30, 0.35)]},
    # A round pedestal table with four seats that stick out from a centre base on sloping legs.
    "round_table": {"radius": 1.0, "colour": DARK, "weight": 0, "parts": _round_table()},
    # The same table turned 45 degrees: the cart comes at the gap between two seats, under the table top.
    "round_table_diagonal": {"radius": 1.0, "colour": DARK, "weight": 0, "test_yaw": math.pi / 4, "parts": _round_table()},
    # Seen beside the main walk and its car park (2023 state photo and a satellite view, 9 Dec 2026:
    # worlds_src/street_view/satellite_view_2026-12-09.yaml). What they are is seen; every size is a typical one.
    # A parking sign: a thin post with a plate at head height. At the 2D LiDAR's height it is 6 cm wide.
    "sign_post": {"radius": 0.2, "colour": METAL, "weight": 0, "parts": [
        ("cyl", 0, 0, 1.05, 0.03, 2.1), ("box", 0, 0, 1.87, 0.03, 0.30, 0.45)]},
    # A car-park light: a concrete base, a tall pole, a head.
    "light_pole": {"radius": 0.3, "colour": DARK, "weight": 0, "parts": [
        ("cyl", 0, 0, 0.375, 0.30, 0.75), ("cyl", 0, 0, 4.75, 0.09, 8.0), ("box", 0.35, 0, 8.7, 0.9, 0.35, 0.15)]},
    # A round planter, knee high.
    "round_planter": {"radius": 0.5, "colour": WOOD, "weight": 0, "parts": [("cyl", 0, 0, 0.30, 0.45, 0.60)]},
}


def sdf(kind: str, name: str, x: float, y: float, z0: float, yaw: float, collide: bool = True) -> str:
    """<visual> and <collision> elements for one item, to go inside a static link."""
    spec = CATALOGUE[kind]
    c = " ".join(str(v) for v in spec["colour"])
    mat = f"<material><ambient>{c} 1</ambient><diffuse>{c} 1</diffuse></material>"
    out, cs, sn = [], math.cos(yaw), math.sin(yaw)
    for i, p in enumerate(spec["parts"]):
        px, py, pz = p[1], p[2], p[3]
        wx, wy = x + px * cs - py * sn, y + px * sn + py * cs
        if p[0] == "box":
            pose = f"<pose>{wx:.3f} {wy:.3f} {z0 + pz:.3f} 0 0 {yaw:.4f}</pose>"
            geom = f"<geometry><box><size>{p[4]} {p[5]} {p[6]}</size></box></geometry>"
        else:
            pose = f"<pose>{wx:.3f} {wy:.3f} {z0 + pz:.3f} 0 0 0</pose>"
            geom = f"<geometry><cylinder><radius>{p[4]}</radius><length>{p[5]}</length></cylinder></geometry>"
        if collide:
            out.append(f'<collision name="{name}_{i}_c">{pose}{geom}</collision>')
        out.append(f'<visual name="{name}_{i}">{pose}{geom}{mat}</visual>')
    return "".join(out)


def crossing(kind: str, plane: float) -> dict:
    """What a horizontal scan plane at this height meets: how many separate parts, and the widest one."""
    widths = []
    for p in CATALOGUE[kind]["parts"]:
        h = p[6] if p[0] == "box" else p[5]
        if p[3] - h / 2 <= plane <= p[3] + h / 2:
            widths.append(max(p[4], p[5]) if p[0] == "box" else 2 * p[4])
    return {"parts_crossed": len(widths), "widest_m": round(max(widths), 2) if widths else 0.0,
            "narrowest_m": round(min(widths), 2) if widths else 0.0}


def pick(rng) -> str:
    kinds = [k for k, v in CATALOGUE.items() if v["weight"] > 0]
    return rng.choices(kinds, weights=[CATALOGUE[k]["weight"] for k in kinds])[0]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--plane", type=float, default=0.26, help="scan plane height above the ground, m")
    a = ap.parse_args()
    print(json.dumps({k: crossing(k, a.plane) for k in CATALOGUE}, indent=1))
