#!/usr/bin/env python3
"""Where should things go? A search over the choices that are still free, scored by rules, not by eye.

  lidar   every scan-plane height from 0.20 to 0.50 m: does the cart see itself, which campus furniture
          crosses the plane (tools/campus_furniture.py), and how far ahead the plane meets the ground when the
          cart is nose-down on a 1:12 ramp
  deck    every combination of battery position and orientation, Raspberry Pi position and electronics-box
          arrangement that fits (tools/placement_eval.py rules: inside the frame, no overlaps, cable limits),
          scored by weight on the driven wheels, forward-tip margin under braking and total cable length
  mass    the body mass and centre of mass that go with the chosen layout, for params/cart.yaml

    python tools/placement_search.py                      # tables
    python tools/placement_search.py --out docs/reports/2026-12-03-iteration
    python tools/placement_search.py --apply              # write the best deck layout and mass into params/

Geometry on paper. Masses are mostly typical weights. The layout is provisional (D-031).
"""
from __future__ import annotations

import argparse
import copy
import itertools
import json
import math
import re
from pathlib import Path

import yaml

import campus_furniture as cf
import gen_model
import placement_eval as pe

ROOT = Path(__file__).resolve().parents[1]

MOTOR_KG = yaml.safe_load((ROOT / "params/cart.yaml").read_text())["drivetrain"]["motor"]["mass"]

# Fixed masses that are not deck parts: (kg, x, z) in base_link. 'typical' unless a part has a maker figure.
# How each weight is known: [P] the maker publishes it, [C] volume or length from the CAD times a handbook density or a published kg/m, [G] a guess.
FIXED = {
    # frame, floor and mounts: volumes and middles from the CAD (provisional; handbook densities).
    # 25 Dec 2026 (S30): everything on the frame 30 mm forward; the drive, on the axle, and the switch panel stay; the drive plates recut.
    # 25 Dec 2026, ninth CAD round: mast 20 x 20, floor 1/8 in, bucket angles 1/16 in, tray of corrugated sheet, Utz bucket, new anti-tip set; screws recounted (they came out heavier)
    "20 x 20 rail 5.61 m [C, 0.5 kg/m published]": (2.81, -0.169, 0.257), "two angles under the bucket, 1/16 in [C]": (0.12, -0.225, 0.382), "rear mast, 20 x 20, 640 mm [C]": (0.32, -0.453, 0.505), "its two plates [C]": (0.09, -0.442, 0.315),
    "36 corner brackets [P, 15 g each]": (0.54, -0.121, 0.258),
    "screws, nuts, washers, sleeves outside the anti-tip set [C+G: 351 drawn pieces 0.62 (round 10: the floor's, the tray's and four more are drawn now; cad/src/check_all.py prints it), 72 bracket screws 0.16, about 195 slot nuts at 1.5 g 0.29]": (1.07, -0.110, 0.290),
    "HDPE floor, 1/8 in, two windows under the tray [C]": (0.54, -0.134, 0.207), "electronics tray, 4 mm corrugated polypropylene [C, 0.75 kg/m2 by its sellers]": (0.06, -0.299, 0.212),
    "drive plates, tie rails, blocks, spacers, collars [C, blocks P]": (1.12, -0.001, 0.129), "2 brakes [P, 0.4 kg each] with their printed covers [C]": (0.82, 0.0, 0.096), "2 brake resistors [P]": (0.06, 0.0, 0.16), "2 gearmotors [P]": (2 * MOTOR_KG, 0.0, 0.10),
    "bucket, Utz EUROWAVE 400 x 300 x 220 [P]": (0.81, -0.220, 0.493),
    "battery stops and straps [C+G]": (0.13, -0.050, 0.235),
    "antenna 0.17 [P], its aluminium plate 0.07 [C]": (0.24, -0.453, 0.83), "E-stop box Schneider XALK1786 with a second contact block 0.155 [P, Electrical], its plate 0.06 [C], three cable clips": (0.23, -0.463, 0.705),
    "rear light 0.02 [G], its plate 0.02 [C]": (0.04, -0.466, 0.560),
    "LiDAR, camera, curb sensors, IMU [P], lights [G], printed mounts [C]": (0.61, 0.100, 0.31),
    "switch panel: plate 0.08 [C], breaker as main switch 0.08, two buttons 0.07 [G], the brake release's extra contact block and the light switch 0.02 [G]": (0.25, -0.10, 0.25), "wiring [C+G: 0.87 by Electrical's wire list at typical weights a metre, with terminals, splices and clamps; 0.02 more in round 10]": (0.97, -0.170, 0.23), "brake wires, coil diodes, lamps [G]": (0.04, -0.120, 0.20), "in-line fuse holders F9, F10 0.027 and F14 0.012 [G]; F1's is in the layout": (0.04, -0.220, 0.23), "two splash covers of corrugated sheet in front [C, 750 g/m2]": (0.03, 0.050, 0.235), "cable clips and tie mounts, 14 [G]": (0.02, -0.150, 0.300), "electronics lid 0.12 (4 mm corrugated plastic, 750 g/m2) [C], fan 0.07 [G]": (0.19, -0.298, 0.268),
    # forward 3D LiDAR (issue #23): 0.23 kg unit, 0.67 kg of post and plates, 0.41 kg of square tube under them, and a
    # 0.03 kg USB-Ethernet adapter beside the Pi
    "3D LiDAR [P], its post and plates [C]": (0.90, 0.000, 0.65), "tube at the post's foot [C]": (0.41, 0.026, 0.37), "USB-Ethernet adapter [G]": (0.03, 0.080, 0.23),
    # anti-tip, ninth round: two 1/4 in arms 0.43, two 1/8 in webs 0.15, two cleats 0.09, the bar between them 0.20, two nylon wheels 0.20 [P],
    # two M8 screws with nuts and large washers, 30 M5 screws, the foam: cad/src/anti_tip.py weigh()
    "anti-tip arms, webs, wheels, bumper bar and foam [C, wheels P]": (1.41, 0.185, 0.122),
}
TARGET_SHARE = 0.62      # weight on the driven wheels in the base-sizing runs (docs/reports/2026-12-02-base-sizing)


def lidar_table(cart: dict) -> list[dict]:
    S, w = cart["sensors"], cart["wheel"]
    tyre_top, bracket_top = 2 * w["radius"], max(p[2] for p in S["tof"]["poses"]) + 0.012
    rail = cart["body"]["frame"]["z_max"] - 0.02          # underside of the top rails behind the shelf
    rows = []
    for mm in range(200, 501, 20):
        h = mm / 1000
        seen = [k for k in cf.CATALOGUE if cf.crossing(k, h)["parts_crossed"]]
        thin = [k for k in seen if cf.crossing(k, h)["widest_m"] < 0.06]
        clear = h - tyre_top >= 0.03 and h - bracket_top >= 0.03
        rows.append({"height_m": h, "sees_itself": not clear, "under_the_top_rails": h < rail - 0.02,
                     "furniture_kinds_crossed": len(seen), "missed": [k for k in cf.CATALOGUE if k not in seen],
                     "only_thin_parts": thin, "sees_shins": h <= 0.45,
                     "ground_met_on_a_1in12_ramp_at_m": round(h / math.tan(math.atan(1 / 12)), 1)})
    ok = [r for r in rows if not r["sees_itself"] and r["sees_shins"]]
    best = max(ok, key=lambda r: (r["furniture_kinds_crossed"], -len(r["only_thin_parts"]), -abs(r["height_m"] - 0.30)))
    for r in rows:
        r["best"] = r is best
    return rows


def body_mass(comp: dict, layout: dict) -> tuple[float, list[float]]:
    parts = {k: v for grp in ("sensors", "compute", "power") for k, v in comp[grp].items()}
    items = [(m, x, z) for m, x, z in FIXED.values()]
    for key, spec in layout.items():
        items.append((parts[spec.get("part", key)]["mass"], spec["at"][0] / 1000, spec["at"][2] / 1000))
    m = sum(i[0] for i in items)
    return m, [sum(i[0] * i[1] for i in items) / m, 0.0, sum(i[0] * i[2] for i in items) / m]


def deck_search(cart: dict, comp: dict) -> list[dict]:
    deck = cart["body"]["deck_z"] * 1000
    parts = {k: v for grp in ("sensors", "compute", "power") for k, v in comp[grp].items()}
    z = lambda key: round(deck + parts[key]["size"][2] / 2, 1)  # noqa: E731
    boxes = {  # two ways to fill the electronics box at the rear of the deck
        "jetson left, RoboClaw right": {"jetson": [-240, 62], "roboclaw": [-240, -60]},
        "jetson right, RoboClaw left": {"jetson": [-240, -85], "roboclaw": [-240, 60]},
    }
    pis = {"front shelf, right of the LiDAR": [80, -110], "front shelf, left of the LiDAR": [80, 110],
           "in the box, rear": [-300, 0]}
    rows = []
    for bx, rot, (bname, box), (pname, pi) in itertools.product(range(-370, -10, 10), (False, True), boxes.items(), pis.items()):
        lay = {"battery_20ah": {"at": [bx, 0, z("battery_20ah")], **({"rot90": True} if rot else {})},
               "pi5": {"at": [*pi, z("pi5")]},
               "jetson": {"at": [*box["jetson"], z("jetson")]}, "roboclaw": {"at": [*box["roboclaw"], z("roboclaw")]},
               **{k: v for k, v in comp["layout"].items() if k not in ("battery_20ah", "pi5", "jetson", "roboclaw")}}
        trial = dict(comp, layout=lay)
        chk = pe.layout_check(cart, trial)
        if chk["problems"]:
            continue
        m, com = body_mass(comp, lay)
        c2 = copy.deepcopy(cart)
        c2["body"]["mass"], c2["body"]["com"] = round(m, 2), [round(v, 3) for v in com]
        total, ccom = gen_model.mass_and_com(c2)
        cst = c2["caster"]
        share = (ccom[0] - (cst["pin_x"] - cst["trail"])) / -(cst["pin_x"] - cst["trail"])
        tip = gen_model.tip_limit(c2, c2["mass_budget"]["payload_max"], 1 / 12)
        cable = sum(c["length_m"] for c in chk["cables"])
        rows.append({"battery_x_mm": bx, "battery_turned": rot, "pi": pname, "box": bname, "layout": lay,
                     "body_mass_kg": round(m, 2), "body_com_m": [round(v, 3) for v in com], "cart_mass_kg": round(total, 2),
                     "drive_wheel_share": round(share, 3), "tip_loaded_down_ramp_mps2": round(tip, 2),
                     "cable_total_m": round(cable, 2),
                     "score": round(-abs(share - TARGET_SHARE) * 10 - cable * 0.05 + min(tip - 3.75, 1.0) * 0.2, 3)})
    rows.sort(key=lambda r: -r["score"])
    return rows


def apply(best: dict) -> None:
    """Write the chosen deck layout and the body mass into the params files (text edits, comments kept)."""
    why = {k: v["why"] for k, v in yaml.safe_load((ROOT / "params/components.yaml").read_text())["layout"].items()}
    lines = ["layout:"]
    for k, v in best["layout"].items():
        extra = "".join(f"{kk}: {json.dumps(vv) if not isinstance(vv, bool) else str(vv).lower()}, " for kk, vv in v.items() if kk not in ("at", "why"))
        at = [int(a) if float(a).is_integer() else a for a in v["at"]]
        lines.append(f'  {k + ":":16} {{{extra}at: {at}, why: "{why[k]}"}}')
    c = ROOT / "params/components.yaml"
    t = c.read_text()
    after = t[t.index("\n# The main switch, the green restart button"):]           # the switch panel stands below the layout
    c.write_text(t[: t.index("\nlayout:\n") + 1] + "\n".join(lines) + "\n" + after)
    p = ROOT / "params/cart.yaml"
    s = p.read_text()
    s = re.sub(r"  com: \[[^\]]*\][^\n]*", f"  com: {best['body_com_m']}    # from tools/placement_search.py: part masses and the deck layout", s)
    s = re.sub(r"  mass: [0-9.]+ +# everything except the wheels and casters[^\n]*",
               f"  mass: {best['body_mass_kg']}                  # everything except the wheels and casters: tools/placement_search.py, mostly typical weights", s)
    p.write_text(s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    cart = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    comp = yaml.safe_load((ROOT / "params/components.yaml").read_text())
    lid, deck = lidar_table(cart), deck_search(cart, comp)
    print("LiDAR height:  m  sees itself  kinds crossed  missed                 ground on a ramp")
    for r in lid:
        print(f"  {'>' if r['best'] else ' '} {r['height_m']:.2f}  {str(r['sees_itself']):11}  {r['furniture_kinds_crossed']:>2} of {len(cf.CATALOGUE)}       {','.join(r['missed']) or '-':22} {r['ground_met_on_a_1in12_ramp_at_m']} m")
    print(f"\ndeck layouts that fit: {len(deck)}; best five:")
    for r in deck[:5]:
        print(f"  battery x {r['battery_x_mm']:>5} mm{' turned' if r['battery_turned'] else '       '} | Pi {r['pi']:32} | {r['box']} | "
              f"driven-wheel share {r['drive_wheel_share']:.2f} | tip {r['tip_loaded_down_ramp_mps2']} m/s2 | cables {r['cable_total_m']} m")
    best = deck[0]
    print(f"\nbody with the best layout above: mass {best['body_mass_kg']} kg, com {best['body_com_m']}; cart {best['cart_mass_kg']} kg")
    # what params/cart.yaml must say is the layout params/components.yaml really has, not the best of the list
    m, com = body_mass(comp, comp["layout"])
    b = cart["body"]
    agree = abs(m - b["mass"]) < 0.02 and max(abs(x - y) for x, y in zip(com, b["com"])) < 0.002
    print(f"body with the layout in params/components.yaml: mass {m:.2f} kg, com {[round(v, 3) for v in com]}; "
          f"params/cart.yaml says {b['mass']} kg, {b['com']}: {'agrees' if agree else 'DOES NOT AGREE'}")
    if a.out:
        out = Path(a.out)
        out.mkdir(parents=True, exist_ok=True)
        (out / "placement_search.json").write_text(json.dumps(
            {"note": "geometry on paper; masses mostly typical", "lidar_heights": lid, "fixed_masses_kg_x_z": FIXED,
             "deck_layouts_that_fit": len(deck), "best": best, "next_best": [{k: v for k, v in r.items() if k != "layout"} for r in deck[1:10]]}, indent=1) + "\n")
    if a.apply:
        apply(best)
        print("applied to params/components.yaml and params/cart.yaml")
    elif not agree:
        raise SystemExit("write the body mass and com of the layout in use into params/cart.yaml")


if __name__ == "__main__":
    main()
