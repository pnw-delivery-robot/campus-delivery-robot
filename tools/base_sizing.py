#!/usr/bin/env python3
"""Which base and which motors? Numbers for the bare-bones cart (decision D-013).

Two parts:

1. Hand numbers (always): for each candidate base and motor, the wheel torque needed on a 1:12 curb ramp, on a
   long 3 % slope, on the flat and to turn in place, against what the motor gives (a straight-line DC motor
   curve between no-load speed and stall torque). Writes sizing.json and prints a table.
2. Simulator check: the Gazebo runs (`--sim`) that wrote sim_results.json are at the tag `gazebo-final` (D-024);
   --markdown still prints the committed results. SIMULATION ONLY: rigid tyres, a flat torque limit.

These are candidates under test, not the cart's parameters: the chosen numbers move into params/cart.yaml in
the model pull request (Adrian reviews kinematics and mass).

    python tools/base_sizing.py                      # hand numbers
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/reports/2026-12-02-base-sizing"
G = 9.81
RAMP = 1.0 / 12.0            # steepest legal curb ramp (ADA 405.2 / PROWAG), worlds_src/pnw_hammond_extra.yaml
LONG_SLOPE = 0.03            # the route falls about 1 m; 3 % is a generous sustained grade
C_RR = 0.025                 # rolling resistance, small pneumatic tyre on concrete: estimate (0.015-0.03)
C_RR_CASTER = 0.04           # small solid caster on concrete: estimate
PATCH_RADIUS = 0.015         # effective radius of a tyre contact patch when it spins on the spot: estimate
CONTINUOUS = 0.25            # Pololu's guidance: keep continuous loads at or under 25 % of stall torque
SHORT = 0.50                 # peak-power point; fine for the few seconds a ramp takes, not for minutes
PEAK = 0.90                  # close to stall: a fraction of a second, e.g. getting a wheel over a lip
LIP_HEIGHTS = (0.013, 0.020, 0.030)   # 13 mm = tallest legal bevelled lip (ADA 303); 30 mm = the repo's lip test

# Motor data: maker pages, read 2026-12-02. Stall torque is the makers' extrapolated figure.
MOTORS = {
    "pololu_37d_24v_50": {
        "name": "Pololu 37D 24 V 50:1 (item 4693)", "volts": 24, "no_load_rpm": 200, "stall_nm": 2.26,
        "stall_a": 3.0, "usd": 56.07, "source": "params/cart.yaml (Pololu item 4693); price = the budget sheet's",
    },
    "pololu_37d_24v_100": {
        "name": "Pololu 37D 24 V 100:1 (item 4695)", "volts": 24, "no_load_rpm": 100, "stall_nm": 39 * 0.0980665,
        "stall_a": 3.0, "usd": 56.07, "source": "pololu.com/product/4695/specs: 100 rpm, 39 kg.cm, max 8 W; $56.07 at 5+",
    },
    "gobilda_5203_51": {
        "name": "goBILDA 5203 Yellow Jacket 50.9:1 (5203-2402-0051)", "volts": 12, "no_load_rpm": 117,
        "stall_nm": 68.4 * 0.0980665, "stall_a": 9.2, "usd": 54.99,
        "source": "gobilda.com Yellow Jacket list and servocity.com spec table: 12 V, 117 rpm, 68.4 kg.cm, 9.2 A stall",
    },
    "gobilda_5203_71": {
        "name": "goBILDA 5203 Yellow Jacket 71.2:1 (5203-2402-0071)", "volts": 12, "no_load_rpm": 84,
        "stall_nm": 93.6 * 0.0980665, "stall_a": 9.2, "usd": 54.99,
        "source": "gobilda.com Yellow Jacket list: 84 rpm, 93.6 kg.cm",
    },
}

# Bare-bones mass estimate (kg). 'typical' = no product chosen or not weighed.
MASS_ESTIMATE = {
    "2020 extrusion, about 5.8 m at 0.5 kg/m (typical)": 2.9,
    "brackets, T-nuts, fasteners (typical)": 0.8,
    "deck plate, 3 mm aluminium 0.60 x 0.40 m": 1.9,
    "battery (params/components.yaml, 20 Ah estimate)": 5.5,
    "2 gearmotors (typical 0.5 kg each)": 1.0,
    "2 drive wheels, 200 mm pneumatic (typical 1.0 kg each)": 2.0,
    "2 swivel casters, 125 mm (typical 0.7 kg each)": 1.4,
    "Jetson, RoboClaw, LiDAR, camera, GPS, converters, fuse, contactor (params/components.yaml)": 1.3,
    "wiring": 0.8,
    "bucket / tote": 1.0,
    "sensor mast": 0.3,
}
PAYLOAD = 5.0  # params/cart.yaml mass_budget.payload_max

# Candidate bases. x forward, y left, origin at the middle of the footprint.
CANDIDATES = {
    "skid4": {
        "label": "4 driven wheels, skid steer (the six-wheel cart without its middle wheels)",
        "layout": "skid", "wheel_radius": 0.075, "track": 0.48, "wheelbase": 0.50, "n_driven": 4,
        "com_x": 0.0, "motors": ["pololu_37d_24v_50"],
    },
    "skid4_short": {
        "label": "4 driven wheels, skid steer, short wheelbase, 200 mm wheels, stronger motors",
        "layout": "skid", "wheel_radius": 0.100, "track": 0.48, "wheelbase": 0.30, "n_driven": 4,
        "com_x": 0.0, "motors": ["gobilda_5203_51", "gobilda_5203_71"],
    },
    "diff_front": {
        "label": "2 driven wheels in front, 2 swivel casters behind",
        "layout": "diff", "wheel_radius": 0.100, "track": 0.48, "drive_x": 0.17, "caster_x": -0.22,
        "caster_y": 0.17, "caster_radius": 0.0625, "caster_trail": 0.04, "n_driven": 2, "com_x": 0.03,
        "motors": ["pololu_37d_24v_50", "pololu_37d_24v_100", "gobilda_5203_51", "gobilda_5203_71"],
    },
    "diff_rear": {
        "label": "2 driven wheels behind, 2 swivel casters in front (power-wheelchair layout)",
        "layout": "diff", "wheel_radius": 0.100, "track": 0.48, "drive_x": -0.17, "caster_x": 0.22,
        "caster_y": 0.17, "caster_radius": 0.0625, "caster_trail": 0.04, "n_driven": 2, "com_x": -0.03,
        "motors": ["gobilda_5203_71"],
    },
}
COM_Z = 0.25


def drive_share(c: dict) -> float:
    """Fraction of the weight on the driven wheels (static, level ground)."""
    if c["layout"] == "skid":
        return 1.0
    return (c["com_x"] - c["caster_x"]) / (c["drive_x"] - c["caster_x"])


def needs(c: dict, mass: float, grip: float = 0.7) -> dict:
    """Wheel torque per motor (N.m) and the force behind it, for each situation."""
    r, n, w = c["wheel_radius"], c["n_driven"], c["track"]
    a = math.atan(RAMP)
    out = {
        "flat": mass * G * C_RR,
        "long_slope_3pct": mass * G * (LONG_SLOPE + C_RR),
        "ramp_1in12": mass * G * (math.sin(a) + C_RR * math.cos(a)),
        "ramp_restart": mass * G * (math.sin(a) + C_RR * math.cos(a)) + mass * 0.3,  # pull away at 0.3 m/s2
    }
    torque = {k: f * r / n for k, f in out.items()}
    if c["layout"] == "skid":
        # every tyre is dragged sideways: resisting moment = grip x weight x half the wheelbase
        moment = grip * mass * G * c["wheelbase"] / 2
    else:
        share = drive_share(c)
        spin = grip * mass * G * share * PATCH_RADIUS                     # the two driven tyres twist on the spot
        casters = C_RR_CASTER * mass * G * (1 - share) * abs(c["drive_x"] - c["caster_x"])  # casters roll round
        moment = spin + casters
    torque["turn_in_place"] = moment * r / (n * w / 2)
    # A driven wheel standing against a lip of height h must lift its own load over the edge:
    # torque = load x sqrt(2 r h - h^2). No run-up, no push from other wheels: the worst case.
    load = mass * G * drive_share(c) / n
    for h in LIP_HEIGHTS:
        torque[f"lip_{int(h * 1000)}mm_from_rest"] = load * math.sqrt(2 * r * h - h * h)
    return {"force_n": {k: round(v, 1) for k, v in out.items()},
            "torque_nm": {k: round(v, 2) for k, v in torque.items()},
            "turn_moment_nm": round(moment, 1), "drive_weight_share": round(drive_share(c), 2)}


def motor_at(m: dict, torque: float, radius: float, burst: bool = False) -> dict:
    frac = torque / m["stall_nm"]
    if burst:  # a lip takes a fraction of a second: anything under PEAK of stall is available
        return {"fraction_of_stall": round(frac, 2), "verdict": "ok" if frac <= SHORT else ("near stall" if frac <= PEAK else "no")}
    rpm = max(0.0, m["no_load_rpm"] * (1 - frac))
    return {"fraction_of_stall": round(frac, 2), "speed_m_s": round(rpm * 2 * math.pi / 60 * radius, 2),
            "power_w": round(torque * rpm * 2 * math.pi / 60, 1),
            "verdict": "ok" if frac <= CONTINUOUS else ("short bursts only" if frac <= SHORT else "no")}


def hand_numbers() -> dict:
    empty = round(sum(MASS_ESTIMATE.values()), 1)
    masses = {"design (estimate + payload, rounded up)": 25.0, "old limit (30 kg cart, the six-wheel budget)": 30.0}
    rows = []
    for cid, c in CANDIDATES.items():
        for mlabel, mass in masses.items():
            nd = needs(c, mass)
            for mid in c["motors"]:
                m = MOTORS[mid]
                rows.append({
                    "base": cid, "mass_kg": mass, "mass_case": mlabel, "motor": mid, "needs": nd,
                    "motor_check": {k: motor_at(m, t, c["wheel_radius"], burst=k.startswith("lip_"))
                                    for k, t in nd["torque_nm"].items()},
                    "no_load_speed_m_s": round(m["no_load_rpm"] * 2 * math.pi / 60 * c["wheel_radius"], 2),
                    "continuous_torque_nm": round(CONTINUOUS * m["stall_nm"], 2),
                    "peak_power_w": round(0.25 * m["stall_nm"] * m["no_load_rpm"] * 2 * math.pi / 60, 1),
                })
    return {"assumptions": {"ramp": "1:12", "long_slope": LONG_SLOPE, "c_rr": C_RR, "c_rr_caster": C_RR_CASTER,
                            "grip_for_turning": 0.7, "patch_radius_m": PATCH_RADIUS, "continuous_fraction": CONTINUOUS,
                            "short_fraction": SHORT, "payload_kg": PAYLOAD},
            "mass_estimate_kg": MASS_ESTIMATE, "empty_mass_kg": empty, "loaded_mass_kg": round(empty + PAYLOAD, 1),
            "motors": MOTORS, "candidates": CANDIDATES, "rows": rows}


def print_table(h: dict) -> None:
    print(f"bare-bones mass estimate: {h['empty_mass_kg']} kg empty, {h['loaded_mass_kg']} kg with {PAYLOAD:.0f} kg payload")
    cols = ("long_slope_3pct", "ramp_1in12", "ramp_restart", "turn_in_place", "lip_13mm_from_rest", "lip_30mm_from_rest")
    print(f"{'base':12}{'kg':>4}  {'motor':20}{'cont N.m':>9}  " + "".join(f"{k:>24}" for k in cols))
    for r in h["rows"]:
        cells = ""
        for k in cols:
            mc = r["motor_check"][k]
            cells += f"{r['needs']['torque_nm'][k]:>7.2f} {mc['fraction_of_stall'] * 100:>3.0f}% {mc['verdict']:>11}"
        print(f"{r['base']:12}{r['mass_kg']:>4.0f}  {r['motor']:20}{r['continuous_torque_nm']:>9.2f}  {cells}")


def markdown(h: dict, sim: dict | None) -> str:
    """The two tables of docs/reports/2026-12-02-base-sizing/README.md."""
    def cell(r, k):
        mc = r["motor_check"][k]
        return f"{r['needs']['torque_nm'][k]:.2f} ({mc['fraction_of_stall'] * 100:.0f} %) {mc['verdict']}"
    out = ["| Base | Motor | 25 % of stall | Top speed, no load | Long 3 % slope | 1:12 ramp | Restart on the ramp | Turn in place | 13 mm lip from rest | 30 mm lip from rest |",
           "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in h["rows"]:
        if r["mass_kg"] != 25.0:
            continue
        out.append(f"| {r['base']} | {r['motor']} | {r['continuous_torque_nm']:.2f} N·m | {r['no_load_speed_m_s']:.2f} m/s | "
                   + " | ".join(cell(r, k) for k in ("long_slope_3pct", "ramp_1in12", "ramp_restart", "turn_in_place",
                                                     "lip_13mm_from_rest", "lip_30mm_from_rest")) + " |")
    if sim:
        by = {}
        for r in sim["runs"]:
            by.setdefault((r["base"], r["motor"]), {})[(r["test"], r["torque_level"])] = r
        out += ["", "| Base | Motor | Turn in place at 25 / 50 / 90 % of stall | Arc at 25 / 50 / 90 % | Track at 25 % (13 mm lip, ramp, restart) | Lips crossed from a crawl at 50 % | at 90 % | 30 mm lip at 0.5 m/s, 50 % / 90 % |",
                "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for (b, m), t in by.items():
            def yaw(test, t=t):
                return " / ".join(f"{t[(test, lv)]['yaw_rate_fraction'] * 100:.0f} %" for lv in ("continuous", "short", "peak"))
            tr = t[("track", "continuous")]
            track = ("finished" if tr["finished"] else f"stuck at x = {tr['reached_x']} m") + (
                f", back to speed in {tr['restart_to_0p4_s']} s" if tr["restart_to_0p4_s"] is not None else ", did not restart") + (
                f", drifted {abs(tr['drift_y_m'])} m sideways" if abs(tr["drift_y_m"]) >= 0.3 else "")
            def lips(lv, t=t):
                ok = [str(mm) for mm in (13, 20, 30) if t[(f"lip{mm}_crawl", lv)]["crossed"]]
                return ", ".join(ok) + " mm" if ok else "none"
            run = " / ".join("yes" if t[("lip30_run", lv)]["crossed"] else "no" for lv in ("short", "peak"))
            out.append(f"| {b} | {m} | {yaw('turn')} | {yaw('arc')} | {track} | {lips('short')} | {lips('peak')} | {run} |")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--markdown", action="store_true", help="print the report tables from sizing.json and the committed sim_results.json")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    h = hand_numbers()
    (out / "sizing.json").write_text(json.dumps(h, indent=1) + "\n")
    if a.markdown:
        simf = out / "sim_results.json"
        print(markdown(h, json.loads(simf.read_text()) if simf.exists() else None))
        return
    print_table(h)


if __name__ == "__main__":
    main()
