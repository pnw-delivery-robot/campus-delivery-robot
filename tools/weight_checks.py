#!/usr/bin/env python3
"""What the cart's weight does to its brakes, motors and stops. Hand sums from the params; nothing is measured.

    python tools/weight_checks.py            # exits 1 when a line fails; BELOW AIM is printed but does not fail

Tipping, mass and size are in gen_model.py, the battery in power_budget.py, the strength of the anti-tip arms in cad/src/checks.py.
The aims and fail lines are chosen here, except the brakes' aim of 2, which is brake.md's. The formulas are those of docs/reports/2026-12-24-whole-cart-check/details/brake.md, wiring.md (section 5) and numbers.md.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

import yaml

import gen_model

ROOT = Path(__file__).resolve().parents[1]
G = 9.81
RAMP = 1 / 12                # the steepest legal ramp
ROLL = 0.025                 # rolling resistance, estimate: the same as in power_budget.py
OHM, KE, KT, DRAG = 1.30, 1.33, 1.03, 0.33     # motor at the wheel's shaft, from goBILDA's four figures (numbers.md); DRAG in N.m from the no-load current
RESISTOR = 1.5               # ohm, R3 and R4
ROTOR = 0.05                 # kg m2 at the wheel, ASSUMED (1e-5 x 71.2^2)
WARM_LIMIT = 1.5             # N.m a motor may give for long by our own estimate (numbers.md, finding 6). The params' 2.29 is Pololu's rule of thumb
# (aim, fails under). The brakes' aim of 2 is brake.md's own pass line; below 1.5 is a fail, 1.5 being the usual factor in this repo
BRAKE = (2.0, 1.5)


def rows(cart: dict, comp: dict) -> list[dict]:
    r, slope = cart["wheel"]["radius"], math.atan(RAMP)
    empty = gen_model.mass_and_com(cart)[0]
    loaded = empty + cart["mass_budget"]["payload_max"]
    brake = comp["power"]["brake"]["torque"]
    out = []

    def add(what, value, unit, aim, fails, more_is_better=True, note=""):
        good = (lambda x: value >= x - 1e-9) if more_is_better else (lambda x: value <= x + 1e-9)
        state = "PASS" if good(aim) else "BELOW AIM" if good(fails) else "FAIL"
        out.append({"what": what, "value": round(value, 2), "unit": unit, "aim": aim, "fails_at": fails, "state": state, "note": note})

    hold = loaded * G * math.sin(slope) * r / 2                                   # N.m each wheel must hold; the casters' friction is not counted
    add("two brakes hold the loaded cart on 1:12", brake / hold, "x", *BRAKE, note=f"each wheel needs {hold:.2f} N.m, a brake gives {brake:.1f} (maker, dry)")
    out.append({"what": "one brake alone, loaded, 1:12", "value": round(brake / hold / 2, 2), "unit": "x", "aim": None, "fails_at": None, "state": "KNOWN" if brake < 2 * BRAKE[1] * hold else "PASS",
                "note": "under 1 it does not hold: with one brake dead, do not drive (tests.md, 13)"})
    spare = 2 * brake / r - loaded * G * math.sin(slope)
    out.append({"what": "extra downhill pull before the brakes slip, loaded, 1:12", "value": round(spare / G, 2), "unit": "kg on the scale", "aim": None, "fails_at": None, "state": "INFO",
                "note": f"{spare:.0f} N. Empty: {(2 * brake / r - empty * G * math.sin(slope)) / G:.2f} kg"})
    climb = (loaded * G * (math.sin(slope) + ROLL * math.cos(slope))) * r / 2     # N.m each motor, steady
    motor = cart["drivetrain"]["motor"]
    add("motor, loaded, steady up 1:12, against Pololu's rule", motor["continuous_torque"] / climb, "x", 1.25, 1.0, note=f"{climb:.2f} N.m of {motor['continuous_torque']}")
    add("the same against our own warm limit", WARM_LIMIT / climb, "x", 1.0, 0.8, note=f"{climb:.2f} N.m of {WARM_LIMIT}, both estimates; about {(climb + DRAG) / KT:.1f} A a motor")

    def torque(v):                                                                # one wheel on its resistor, N.m
        return KT * KE * v / r / (OHM + RESISTOR)
    v = cart["drivetrain"]["max_speed"]
    slow = 2 * ((torque(v) + DRAG) / r) + loaded * G * ROLL
    stop = slow / (loaded + 2 * ROTOR / r ** 2)
    tips = gen_model.summarize(cart)["bad_cargo"]["tip_forward_flat_mps2"]
    add(f"E-stop from {v} m/s on the flat, resistors only: braking under the tipping limit", tips / stop, "x", 1.5, 1.0, note=f"{stop:.1f} m/s2; badly placed cargo tips at {tips}")
    creep = {}
    for name, part in (("normal", 1.0), ("half", 0.5)):
        left = hold - part * (DRAG + loaded * G * ROLL * r / 2)
        creep[name] = max(0.0, left) * (OHM + RESISTOR) / (KT * KE) * r * 100
    add("creep on 1:12 with the resistors alone, half friction", creep["half"], "cm/s", 15.0, 20.0, more_is_better=False, note=f"{creep['normal']:.0f} with normal friction; the spring brakes stop it")
    a = cart.get("anti_tip")
    if a:
        w, c = a["wheel"], comp["anti_tip"]
        add("anti-tip wheel, standing rating over the whole loaded cart on one wheel", w["rated_load_n"] / (loaded * G), "x", 1.5, 1.0, note=f"{w['rated_load_n']} N over {loaded * G:.0f} N")
        add("anti-tip wheel, standing rating over the hardest shove used in the strength sums", w["rated_load_n"] / c["peak_load_n"], "x", 1.4, 1.0, note=f"{c['peak_load_n']} N, an assumed instant")
    return out


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.parse_args()
    cart = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    comp = yaml.safe_load((ROOT / "params/components.yaml").read_text())
    m = gen_model.mass_and_com(cart)[0]
    print(f"cart {m:.2f} kg, loaded {m + cart['mass_budget']['payload_max']:.2f} kg. Hand sums, nothing measured.")
    res = rows(cart, comp)
    for x in res:
        aim = "" if x["aim"] is None else f"(aim {x['aim']}, fails at {x['fails_at']})"
        print(f"  {x['state']:9} {x['what']}: {x['value']} {x['unit']} {aim} {x['note']}")
    bad = [x["what"] for x in res if x["state"] == "FAIL"]
    if bad:
        raise SystemExit("WEIGHT CHECKS FAILED: " + "; ".join(bad))


if __name__ == "__main__":
    main()
