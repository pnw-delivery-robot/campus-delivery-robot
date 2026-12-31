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
    # 30 Dec 2026, the 3,500 USD redraw: lighter rail, one-piece front post, mast straight on the frame, other box with a block in its front, no camera.
    # The numbers of the round before are in git (main, 27 Dec 2026)
    "20 x 20 rail 5.48 m [C, 4.5 kg for ten 1 m bars by the seller]": (2.47, -0.175, 0.259), "two angles under the bucket, 1/16 in [C]": (0.12, -0.225, 0.381), "rear mast, 20 x 20, 640 mm [C]": (0.29, -0.450, 0.505), "rail offcut of 80 mm under the stop button [C]; a 235 mm rail stood beside the mast until 30 Dec": (0.036, -0.450, 0.514),
    "22 corner brackets [G, 15 g each: aluminium, no weight on the seller's page; MISUMI's of the same size weigh that]": (0.33, -0.219, 0.260),
    "screws, nuts, washers, sleeves outside the anti-tip set [C: 277 drawn pieces 0.508 (cad/src/check_all.py prints it), 44 bracket screws 0.093, 111 slot nuts at 2.3 g 0.255, K1's own screws 0.004; the 16 nuts of the anti-tip arms are in their own line, they were counted twice until 30 Dec]": (0.859, -0.121, 0.261),
    "floor, 4 mm corrugated polypropylene, two windows under the tray [C, 0.75 kg/m2 by its sellers]": (0.13, -0.135, 0.207), "electronics tray, 4 mm corrugated polypropylene [C, 0.75 kg/m2 by its sellers]": (0.06, -0.299, 0.212),
    "drive plates, tie rails, blocks, spacers, collars [C, blocks P; the plates 20 g lighter each since 31 Dec, narrower below]": (1.072, -0.004, 0.130), "2 brakes [P, 0.4 kg each] with their printed covers [C]": (0.82, 0.0, 0.096), "4 brake resistors [P]": (0.13, -0.034, 0.15), "2 gearmotors [P]": (2 * MOTOR_KG, 0.0, 0.10),
    "cargo box, SSI Schaefer ELB4220 [G: 1.3 lb on a dealer's sheet of the series]": (0.59, -0.220, 0.493), "hollow foam block in its front, 125 mm, five 1 in boards 0.088 [C at 25 kg/m3, the usual pink or blue insulation board; solid until 30 Dec: 0.18] and a sheet of corrugated plastic on its top 0.025 [C]": (0.113, -0.115, 0.515),
    "two battery stops, straps, the foam strip at the front post [C+G]; four stops until 31 Dec": (0.089, -0.090, 0.241),
    "antenna 0.17 [P], its aluminium plate with five holes 0.052 [C]": (0.222, -0.450, 0.83), "E-stop: IDEC box 0.125 and switch 0.072 [P], its shelf 0.040 [C], three cable clips and two glands 0.03 [G]": (0.267, -0.463, 0.590), "glue and tape on the foam block, blade fuses, soft strip on the cut edges, foam tape round the GPS plate, soft strips beside the tyres [G]; in no line until 30 Dec": (0.049, -0.170, 0.360),
    "2D LiDAR 0.110, curb sensors, IMU [P], its USB board 0.01 [G], printed mounts 0.134 [C: the two curb-sensor blocks are hollow since 30 Dec and turned outward since 31 Dec, 32 g each; 0.004 for the third curb sensor and its seat on the 2D LiDAR's stool]": (0.265, 0.133, 0.242),
    "switch panel: printed plate 0.035 [C], breaker as main switch 0.08, two buttons 0.07 [G], the brake release's extra contact block 0.01 [G]": (0.195, -0.10, 0.25), "wiring [C+G: 0.88 by the wire list at typical weights a metre, with terminals, splices and clamps; 0.14 more since K12, the second brake resistors and the radio stop are in it; 0.07 more on 30 Dec for bought cables longer than their run, two cables up the mast in place of one, lever and more butt splices; added up again on 30 Dec with what the shops sell: wire 0.725 by copper and insulation, sleeve 12.5 m 0.056, leads with plugs on 0.12, terminals and housings 0.11, ties and heat-shrink 0.03, the shielding and jacket of the two cables up the mast 0.025; 0.007 more on 31 Dec, the ring wire on the control board and the terminals of a converter; 0.016 more the same day: a sleeve over the six thick plus wires 0.009, one more resistor, splices and leads 0.007 [G]; 0.010 for the third curb sensor's wires]": (1.103, -0.168, 0.23), "brake wires, coil diodes, lamps [G]": (0.04, -0.120, 0.20), "in-line fuse holders F9, F10 0.027 and F14 0.012 [G]; F1's is in the layout": (0.04, -0.220, 0.23), "five splash covers of corrugated sheet in front [C, 750 g/m2]": (0.072, 0.020, 0.240), "cable clips and tie mounts, 14 [G]": (0.02, -0.150, 0.300), "electronics lid 0.123 (4 mm corrugated plastic, 750 g/m2) [C], fan 0.07, its guard and the lid's strap 0.016 [G]": (0.209, -0.298, 0.268),
    "two near sensors at the back 0.044 [G from their size, leads in it; nobody prints it, 0.05 each is a shop's packed weight], their two printed holders 0.016 [C], 3.6 m of 22 AWG, ties and splices 0.025 [C+G]": (0.085, -0.340, 0.330),
    "3D LiDAR 0.23 [P], its post of two rails 0.51, two rails 0.13 and three plates 0.123 behind it [C]": (0.993, 0.019, 0.622),
    # anti-tip: two 1/4 in arms 0.39, two 1/8 in webs 0.14, two cleats 0.09, the bar between them 0.18, two acetal wheels 0.13 [C],
    # two M8 screws with nuts and large washers, 26 M5 and M6 screws, the foam: cad/src/anti_tip.py weigh()
    "anti-tip arms, webs, wheels, bumper bar and foam [C; the foam is the bought strip, 0.036 by the seller's density; a 36.5 mm hole in each arm and web since 31 Dec, 0.054 less]": (1.248, 0.186, 0.123),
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
    old = comp["layout"]
    here = lambda *keys: {k: old[k] for k in keys}  # noqa: E731 - a short name used once below
    boxes = {"as drawn": here("jetson", "roboclaw"), "Jetson and RoboClaw one in the other's place": {
        "jetson": dict(old["jetson"], at=[*old["roboclaw"]["at"][:2], z("jetson")]), "roboclaw": dict(old["roboclaw"], at=[*old["jetson"]["at"][:2], z("roboclaw")])}}
    pis = {"front shelf, left (as drawn)": here("pi5", "gnss"), "front shelf, right, the GPS board left": {
        "pi5": dict(old["pi5"], at=[80, -110, z("pi5")]), "gnss": dict(old["gnss"], at=[94, 112, z("gnss")])}}
    rows = []
    for bx, rot, (bname, box), (pname, pi) in itertools.product([old["battery"]["at"][0], *range(-370, -10, 10)], (False, True), boxes.items(), pis.items()):
        lay = {"battery": {"at": [bx, 0, z("battery")], **({"rot90": True} if rot else {})},
               **pi, **box, **{k: v for k, v in old.items() if k not in ("battery", "pi5", "gnss", "jetson", "roboclaw")}}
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
