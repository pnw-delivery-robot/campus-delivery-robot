#!/usr/bin/env python3
"""Does a 12 V 20 Ah battery carry the cart? The power budget, in watts and amps.

    python tools/power_budget.py [--out docs/reports/2026-12-03-iteration]

Reads the cart (mass, wheel, motor, speeds) from params/cart.yaml and the battery and the parts' power from
params/components.yaml. Everything marked 'typical' or 'assumed' is exactly that: not measured on the cart.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import yaml

import gen_model

ROOT = Path(__file__).resolve().parents[1]
G = 9.81
C_RR = 0.025                 # rolling resistance, small pneumatic tyre on concrete: estimate
DRIVE_EFFICIENCY = 0.35      # battery to wheel through RoboClaw, motor and gearbox at light load: assumed
CONVERTER_EFFICIENCY = 0.90  # the two DC-DC converters: typical
USABLE = 0.90                # of the nominal capacity, leaving the last 10 % in the battery
# electronics, watts (typical, peak). From components.yaml where a part gives power_w; the rest typical.
ELECTRONICS = {"lidar": (1.5, 2.5), "camera": (3.5, 5.0), "gps": (0.4, 0.6), "imu and curb sensors": (0.2, 0.3),
               "roboclaw logic": (0.6, 1.0)}
# The proposed forward 3D LiDAR is added in main() from params/cart.yaml (sensors.lidar3d.power_w) when it is there.
FAN_W = 1.0                   # the 60 mm fan in the lid, required since the ninth round (Electrical)
K11_W = 0.53                  # the second brake relay, Omron G2R-2 DC12, on the brake board since the council's review (coil: maker's data sheet)
ROUTE_SECONDS = 428          # SULB to Calumet Hall in the simulator (docs/reports/2026-12-02-cart-v2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--no-lidar3d", action="store_true", help="the cart of D-015, without the proposed forward 3D LiDAR")
    a = ap.parse_args()
    cart = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    comp = yaml.safe_load((ROOT / "params/components.yaml").read_text())
    bat, d = comp["power"]["battery_20ah"], cart["drivetrain"]
    v_nom, ah = 12.8, 20.0
    wh = v_nom * ah
    mass = gen_model.mass_and_com(cart)[0] + cart["mass_budget"]["payload_max"]
    jet, pi, light = comp["compute"]["jetson"]["power_w"], comp["compute"]["pi5"]["power_w"], comp["power"]["headlights"]
    extra = dict(ELECTRONICS)
    l3 = cart["sensors"].get("lidar3d")
    if l3 and not a.no_lidar3d:
        extra["3d lidar and its USB-Ethernet adapter"] = (l3["power_w"][0] + 1.0, l3["power_w"][1] + 1.0)   # adapter: about 1 W, typical
    typ = {"jetson": (jet[0] + jet[1]) / 2, "raspberry pi": (pi[0] + pi[1]) / 2, **{k: v[0] for k, v in extra.items()}}
    peak = {"jetson": jet[1], "raspberry pi": pi[1], **{k: v[1] for k, v in extra.items()}}
    lights = light["qty"] * light["power_w"][1]

    power = comp["power"]
    n_relays = power["motor_relay"]["qty"]
    # On as long as the cart may drive, standing or moving; off after a stop. The brakes are fed through the 12 to 24 V converter.
    coils = {"two brakes held open, and the relay that watches them": (power["brake"]["qty"] * power["brake"]["power_w"] + power["board_brake"]["power_w"]) / CONVERTER_EFFICIENCY,
             "contactor and relay coils, the control board, the lid's fan": power["estop_contactor"]["power_w"] + n_relays * power["motor_relay"]["power_w"]
             + power["holding_relay"]["qty"] * power["holding_relay"]["power_w"] + power["signal_relay"]["power_w"] + power["low_voltage_relay"]["power_w"]
             + power["board_control"]["power_w"] + FAN_W + K11_W}
    held = sum(coils.values())

    def drive_w(slope, speed):
        force = mass * G * (math.sin(math.atan(slope)) + C_RR * math.cos(math.atan(slope)))
        return force * speed / DRIVE_EFFICIENCY

    def scenario(name, motors_w, with_lights, electronics=typ, held_w=held):
        e = (sum(electronics.values()) + (lights if with_lights else 0)) / CONVERTER_EFFICIENCY
        total = e + motors_w + held_w
        return {"scenario": name, "motors_w": round(motors_w, 1), "electronics_w": round(e, 1), "brakes_and_relays_w": round(held_w, 1), "total_w": round(total, 1),
                "amps_at_12p8v": round(total / v_nom, 1), "hours": round(wh * USABLE / total, 1),
                "route_runs": int(wh * USABLE / total * 3600 / ROUTE_SECONDS)}

    stall_a = 2 * comp["power"]["motors"]["stall_a"]      # at 12 V; a full battery (14.4 V) gives 20 % more
    rows = [
        scenario("stopped: brakes on, relays off, computers on", 0.0, False, held_w=0.0),
        scenario("standing still, ready to drive", 0.0, False),
        scenario(f"driving on the flat at {d['max_speed']} m/s, day", drive_w(0.0, d["max_speed"]), False),
        scenario(f"driving on the flat at {d['max_speed']} m/s, night, both lights on", drive_w(0.0, d["max_speed"]), True),
        scenario(f"a long 3 % slope at {d['max_speed']} m/s", drive_w(0.03, d["max_speed"]), False),
        scenario("up a 1:12 ramp at 0.5 m/s", drive_w(1 / 12, 0.5), False),
    ]
    worst_a = stall_a + ((sum(peak.values()) + lights) / CONVERTER_EFFICIENCY + 1.1 * held) / 12.0     # at a sagging 12.0 V
    checks = {
        "battery": bat["part"], "nominal_v": v_nom, "capacity_ah": ah, "energy_wh": wh,
        "loaded_mass_kg": round(mass, 1),
        "worst_case_amps": round(worst_a, 1),
        "worst_case_is": f"both motors stalled ({stall_a / 2} A each at 12 V) with every computer and light at its peak, brakes held open",
        "bms_continuous_a": bat["continuous_a"], "bms_ok": worst_a <= bat["continuous_a"],
        "margin_a": round(bat["continuous_a"] - worst_a, 1),
        "fuses_a": {"main": 30, "motor feed (through the E-stop contactor)": 20, "each computer": 5, "stop loop": 3, "brakes": 5,
                    "thin wire to the control board's B+ (in-line, at the contactor)": 1},
        "voltage_window_v": [10.0, 14.6],
        "voltage_notes": {
            "RoboClaw 2x30A": "6-34 V: inside",
            "Jetson Orin Nano": "9-20 V at its jack: inside even without a converter; it gets 15 V from its own converter so motor dips cannot reset it",
            "Raspberry Pi 5": "5 V from its own 5 A converter",
            "motors (12 V nominal)": "a full battery is 14.4 V, 20 % over nominal: more speed, set the RoboClaw's current limit to the motor's 9.2 A stall",
        },
        "top_speed_no_load_mps": {f"{v} V": round(d["motor"]["no_load_rpm"] * v / 12.0 * 2 * math.pi / 60 * cart["wheel"]["radius"], 2) for v in (14.4, 12.8, 12.0, 11.0)},
    }
    res = {"note": "estimate from typical and assumed figures; nothing measured on the cart",
           "assumptions": {"c_rr": C_RR, "drive_efficiency": DRIVE_EFFICIENCY, "converter_efficiency": CONVERTER_EFFICIENCY, "usable_fraction": USABLE},
           "electronics_typical_w": typ, "electronics_peak_w": peak, "lights_w": lights, "brakes_and_relays_w": {k: round(v, 1) for k, v in coils.items()}, "scenarios": rows, "checks": checks}
    print(f"{bat['part']}\n{wh:.0f} Wh, loaded cart {mass:.1f} kg")
    for r in rows:
        print(f"  {r['scenario']:62} {r['total_w']:>6.1f} W  {r['amps_at_12p8v']:>4.1f} A  {r['hours']:>4.1f} h  {r['route_runs']:>3} route runs")
    print(f"  worst case {checks['worst_case_amps']} A against a {bat['continuous_a']} A battery limit: {'ok' if checks['bms_ok'] else 'TOO MUCH'}, margin {checks['margin_a']} A")
    print(f"  top speed with no load: {checks['top_speed_no_load_mps']}")
    if a.out:
        (Path(a.out) / "power_budget.json").write_text(json.dumps(res, indent=1) + "\n")
    if not checks["bms_ok"]:
        raise SystemExit("the battery's current limit is below the worst case")


if __name__ == "__main__":
    main()
