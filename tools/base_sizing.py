#!/usr/bin/env python3
"""Which base and which motors? Numbers for the bare-bones cart (decision D-013).

Two parts:

1. Hand numbers (always): for each candidate base and motor, the wheel torque needed on a 1:12 curb ramp, on a
   long 3 % slope, on the flat and to turn in place, against what the motor gives (a straight-line DC motor
   curve between no-load speed and stall torque). Writes sizing.json and prints a table.
2. Simulator check (--sim): builds each candidate as a plain rigid cart in Gazebo (DART) and measures a turn in
   place, an arc, a track (13 mm lip, then a 1:12 ramp with a stop and restart half way up) and single lips of
   13, 20 and 30 mm met at a crawl and at 0.5 m/s. Writes sim_results.json.
   SIMULATION ONLY: rigid tyres, a flat torque limit, no motor heating.

These are candidates under test, not the cart's parameters: the chosen numbers move into params/cart.yaml in
the model pull request (Adrian reviews kinematics and mass).

    python tools/base_sizing.py                      # hand numbers
    python tools/base_sizing.py --sim                # hand numbers + Gazebo runs (about 20 minutes)
    python tools/base_sizing.py --sim --only diff_front
"""
from __future__ import annotations

import argparse
import json
import math
import os
import signal
import subprocess
import time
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


# ---------------------------------------------------------------------------------------------------------
# Simulator check
# ---------------------------------------------------------------------------------------------------------
def _inertial(m, ixx, iyy, izz, pose="0 0 0 0 0 0"):
    return (f"<inertial><pose>{pose}</pose><mass>{m}</mass><inertia><ixx>{ixx:.6f}</ixx><iyy>{iyy:.6f}</iyy>"
            f"<izz>{izz:.6f}</izz><ixy>0</ixy><ixz>0</ixz><iyz>0</iyz></inertia></inertial>")


def _wheel(name, x, y, r, width, mass, grip):
    ixx = mass * (3 * r * r + width * width) / 12
    return f"""
    <link name="{name}"><pose>{x} {y} {r} 0 0 0</pose>{_inertial(mass, ixx, mass * r * r / 2, ixx)}
      <collision name="c"><pose>0 0 0 1.5708 0 0</pose><geometry><cylinder><radius>{r}</radius><length>{width}</length></cylinder></geometry>
        <surface><friction><ode><mu>{grip}</mu><mu2>{grip}</mu2></ode></friction></surface></collision>
      <visual name="v"><pose>0 0 0 1.5708 0 0</pose><geometry><cylinder><radius>{r}</radius><length>{width}</length></cylinder></geometry></visual>
    </link>"""


def _joint(name, parent, child, axis, effort=None, velocity=None, damping=0.01):
    lim = ""
    if effort is not None:
        lim = f"<limit><effort>{effort:.4f}</effort><velocity>{velocity:.4f}</velocity></limit>"
    return (f'<joint name="{name}" type="revolute"><parent>{parent}</parent><child>{child}</child>'
            f"<axis><xyz>{axis}</xyz>{lim}<dynamics><damping>{damping}</damping></dynamics></axis></joint>")


def model_sdf(c: dict, mass: float, torque: float, max_wheel_speed: float, grip: float) -> str:
    r, w = c["wheel_radius"], c["track"]
    parts, joints, left, right = [], [], [], []
    wheel_mass = 1.0 if c["layout"] == "diff" else 0.5
    used = 0.0
    if c["layout"] == "skid":
        for sx, x in (("front", c["wheelbase"] / 2), ("rear", -c["wheelbase"] / 2)):
            for side, y in (("left", w / 2), ("right", -w / 2)):
                n = f"{side}_{sx}_wheel"
                parts.append(_wheel(n, x, y, r, 0.05, wheel_mass, grip))
                joints.append(_joint(n + "_joint", "base_link", n, "0 1 0", torque, max_wheel_speed))
                (left if side == "left" else right).append(n + "_joint")
                used += wheel_mass
    else:
        for side, y in (("left", w / 2), ("right", -w / 2)):
            n = f"{side}_wheel"
            parts.append(_wheel(n, c["drive_x"], y, r, 0.06, wheel_mass, grip))
            joints.append(_joint(n + "_joint", "base_link", n, "0 1 0", torque, max_wheel_speed))
            (left if side == "left" else right).append(n + "_joint")
            used += wheel_mass
            # swivel caster: fork turns about a vertical pin, wheel trails behind the pin
            rc, trail = c["caster_radius"], c["caster_trail"]
            cy = math.copysign(c["caster_y"], y)
            sign = -1.0  # the wheel starts behind its pin, where forward driving puts it
            fork, cw = f"{side}_caster_fork", f"{side}_caster_wheel"
            parts.append(f"""
    <link name="{fork}"><pose>{c['caster_x']} {cy} {rc + 0.05} 0 0 0</pose>{_inertial(0.3, 3e-4, 3e-4, 2e-4)}</link>""")
            parts.append(_wheel(cw, c["caster_x"] + sign * trail, cy, rc, 0.03, 0.4, grip))
            joints.append(_joint(fork + "_swivel", "base_link", fork, "0 0 1", damping=0.005))
            joints.append(_joint(cw + "_joint", fork, cw, "0 1 0", damping=0.002))
            used += 0.7
    body = mass - used
    bx, by, bz = 0.60, 0.36, 0.16
    ixx, iyy, izz = body * (by**2 + bz**2) / 12, body * (bx**2 + bz**2) / 12, body * (bx**2 + by**2) / 12
    lj = "".join(f"<left_joint>{j}</left_joint>" for j in left)
    rj = "".join(f"<right_joint>{j}</right_joint>" for j in right)
    return f"""<?xml version="1.0"?>
<!-- GENERATED by tools/base_sizing.py: a candidate base for the sizing test, not the cart model. -->
<sdf version="1.11">
  <model name="cart">
    <self_collide>false</self_collide>
    <link name="base_link"><pose>0 0 0.22 0 0 0</pose>{_inertial(body, ixx, iyy, izz, f"{c['com_x']} 0 {COM_Z - 0.22} 0 0 0")}
      <collision name="c"><geometry><box><size>{bx} {by} {bz}</size></box></geometry></collision>
      <visual name="v"><geometry><box><size>{bx} {by} {bz}</size></box></geometry></visual>
    </link>{''.join(parts)}
    {''.join(joints)}
    <plugin filename="gz-sim-diff-drive-system" name="gz::sim::systems::DiffDrive">
      {lj}{rj}
      <wheel_separation>{w}</wheel_separation><wheel_radius>{r}</wheel_radius>
      <max_linear_velocity>1.5</max_linear_velocity><min_linear_velocity>-1.5</min_linear_velocity>
      <max_linear_acceleration>1.0</max_linear_acceleration><min_linear_acceleration>-2.5</min_linear_acceleration>
      <topic>cmd_vel</topic><odom_topic>odom</odom_topic><tf_topic>tf</tf_topic>
      <frame_id>odom</frame_id><child_frame_id>base_link</child_frame_id><odom_publish_frequency>50</odom_publish_frequency>
    </plugin>
    <plugin filename="gz-sim-odometry-publisher-system" name="gz::sim::systems::OdometryPublisher">
      <odom_frame>world</odom_frame><robot_base_frame>base_link</robot_base_frame>
      <odom_topic>ground_truth</odom_topic><tf_topic>ground_truth_tf</tf_topic>
      <dimensions>3</dimensions><odom_publish_frequency>50</odom_publish_frequency>
    </plugin>
  </model>
</sdf>
"""


LIP_X = 1.2                           # x of the step up in the lip tests (the cart starts at x = 0)
TRACK_LIP = (2.0, 0.013)              # the track starts with the tallest legal bevelled lip
RAMP_X, RAMP_RISE, RAMP_RUN = 5.0, 0.25, 3.0


def world_sdf(lips: tuple, ramp: bool, grip: float) -> str:
    def box(name, size, pose):
        return f"""
    <model name="{name}"><static>true</static><pose>{pose}</pose><link name="link">
      <collision name="c"><geometry><box><size>{size}</size></box></geometry>
        <surface><friction><ode><mu>{grip}</mu><mu2>{grip}</mu2></ode></friction></surface></collision>
      <visual name="v"><geometry><box><size>{size}</size></box></geometry></visual></link></model>"""
    obstacles = ""
    for i, (x, h) in enumerate(lips):
        obstacles += box(f"lip{i}", f"1.5 3.0 {h}", f"{x + 0.75} 0 {h / 2} 0 0 0")
    if ramp:
        a = math.atan2(RAMP_RISE, RAMP_RUN)
        length, thick = math.hypot(RAMP_RISE, RAMP_RUN), 0.05
        cx = RAMP_X + RAMP_RUN / 2 + (thick / 2) * math.sin(a)
        cz = RAMP_RISE / 2 - (thick / 2) * math.cos(a)
        obstacles += box("ramp", f"{length} 3.0 {thick}", f"{cx} 0 {cz} 0 {-a} 0")
        obstacles += box("landing", f"4.0 3.0 {RAMP_RISE}", f"{RAMP_X + RAMP_RUN + 2.0} 0 {RAMP_RISE / 2} 0 0 0")
    return f"""<?xml version="1.0"?>
<sdf version="1.11">
  <world name="base_sizing">
    <physics name="1ms" type="ignored"><max_step_size>0.001</max_step_size><real_time_factor>0</real_time_factor></physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <model name="ground"><static>true</static><link name="link">
      <collision name="c"><geometry><plane><normal>0 0 1</normal><size>100 100</size></plane></geometry>
        <surface><friction><ode><mu>{grip}</mu><mu2>{grip}</mu2></ode></friction></surface></collision>
    </link></model>{obstacles}
    <include><uri>model://cart</uri><name>cart</name><pose>0 0 0.01 0 0 0</pose></include>
  </world>
</sdf>
"""


LEVELS = {"continuous": CONTINUOUS, "short": SHORT, "peak": PEAK}
TESTS = ("turn", "arc", "track", "lip13_crawl", "lip20_crawl", "lip30_crawl", "lip30_run")


def sim_run(cid: str, mid: str, mass: float, test: str, level: str, grip: float = 0.9) -> dict:
    """One Gazebo run. test: one of TESTS. level: torque limit as a fraction of stall (LEVELS)."""
    from gz.msgs10.odometry_pb2 import Odometry
    from gz.msgs10.twist_pb2 import Twist
    from gz.transport13 import Node
    c, m = CANDIDATES[cid], MOTORS[mid]
    torque = LEVELS[level] * m["stall_nm"]
    wheel_speed = m["no_load_rpm"] * 2 * math.pi / 60
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"base_{os.getpid()}_{cid}_{mid}_{test}_{level}_{int(mass)}"
    (tmp / "models/cart").mkdir(parents=True, exist_ok=True)
    (tmp / "models/cart/model.sdf").write_text(model_sdf(c, mass, torque, wheel_speed, grip))
    (tmp / "models/cart/model.config").write_text(
        '<?xml version="1.0"?><model><name>cart</name><version>1.0</version><sdf version="1.11">model.sdf</sdf></model>')
    lip_h = int(test[3:5]) / 1000 if test.startswith("lip") else None
    lips = ((LIP_X, lip_h),) if lip_h else ((TRACK_LIP,) if test == "track" else ())
    (tmp / "w.sdf").write_text(world_sdf(lips, test == "track", grip))
    part = f"base{os.getpid()}{int(time.time() * 1000) % 1000000}"
    env = dict(os.environ, GZ_SIM_RESOURCE_PATH=str(tmp / "models"), GZ_PARTITION=part)
    os.environ["GZ_PARTITION"] = part
    srv = subprocess.Popen(["gz", "sim", "-s", "-r", "-v", "1", str(tmp / "w.sdf")], env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=os.setsid)
    st = {"t": 0.0, "x": 0.0, "y": 0.0, "yaw": 0.0, "vx": 0.0}
    log = []

    def cb(msg: Odometry):
        q = msg.pose.orientation
        st["t"] = msg.header.stamp.sec + msg.header.stamp.nsec * 1e-9
        st["yaw"] = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        st["x"], st["y"] = msg.pose.position.x, msg.pose.position.y
        st["vx"] = msg.twist.linear.x
        log.append((st["t"], st["x"], st["y"], st["yaw"], st["vx"]))

    node = Node()
    node.subscribe(Odometry, "/ground_truth", cb)
    pub = node.advertise("/cmd_vel", Twist)
    res = {"base": cid, "motor": mid, "mass_kg": mass, "test": test, "torque_level": level,
           "torque_limit_nm": round(torque, 2), "grip": grip}
    t0 = time.time()

    def send(v, w):
        cmd = Twist()
        cmd.linear.x, cmd.angular.z = v, w
        pub.publish(cmd)

    try:
        if test in ("turn", "arc"):
            v, w = (0.0, 0.8) if test == "turn" else (0.6, 0.4)
            while st["t"] < 10.0 and time.time() - t0 < 240:
                if st["t"] > 2.0:
                    send(v, w)
                time.sleep(0.02)
            seg = [r for r in log if r[0] > 4.0]
            if len(seg) < 2:
                return dict(res, error="no data")
            total = sum(math.atan2(math.sin(b[3] - a[3]), math.cos(b[3] - a[3])) for a, b in zip(seg[:-1], seg[1:]))
            dt = seg[-1][0] - seg[0][0]
            res.update(cmd_v=v, cmd_w=w, yaw_rate=round(total / dt, 3), yaw_rate_fraction=round(total / dt / w, 2))
        elif test.startswith("lip"):
            v = 0.1 if test.endswith("crawl") else 0.5
            goal = LIP_X + 1.5 + 0.9          # the whole cart is back on the ground past the 1.5 m slab
            limit = 2.0 + (goal / v) * 1.5 + 6.0
            while st["t"] < limit and time.time() - t0 < 400:
                if st["t"] > 2.0:
                    send(v, 0.0)
                    if st["x"] >= goal:
                        break
                time.sleep(0.02)
            res.update(cmd_v=v, lip_mm=int(lip_h * 1000), crossed=st["x"] >= goal, reached_x=round(st["x"], 2),
                       sim_time_s=round(st["t"], 1), drift_y_m=round(st["y"], 2))
        else:
            v = 0.5
            stop_x = RAMP_X + RAMP_RUN / 2
            phase, t_stop, x_stop, t_go = "drive", None, None, None
            rollback, regain = 0.0, None
            goal = RAMP_X + RAMP_RUN + 1.0
            while st["t"] < 60.0 and time.time() - t0 < 400:
                if st["t"] > 2.0:
                    if phase == "drive" and st["x"] >= stop_x:
                        phase, t_stop, x_stop = "hold", st["t"], st["x"]
                    if phase == "hold":
                        rollback = max(rollback, x_stop - st["x"])
                        if st["t"] - t_stop > 3.0:
                            phase, t_go = "restart", st["t"]
                    if phase == "restart" and regain is None and st["vx"] >= 0.4:
                        regain = st["t"] - t_go
                    send(0.0 if phase == "hold" else v, 0.0)
                    if st["x"] >= goal:
                        break
                time.sleep(0.02)
            on_ramp = [r[4] for r in log if RAMP_X + 0.3 <= r[1] <= stop_x - 0.2 and r[0] < (t_stop or 1e9)]
            res.update(cmd_v=v, reached_x=round(st["x"], 2), finished=st["x"] >= goal, sim_time_s=round(st["t"], 1),
                       crossed_13mm_lip=any(r[1] > TRACK_LIP[0] + 1.6 for r in log),
                       ramp_speed_m_s=round(sum(on_ramp) / len(on_ramp), 2) if on_ramp else None,
                       stopped_on_ramp=phase != "drive", rollback_m=round(rollback, 3),
                       restart_to_0p4_s=round(regain, 2) if regain is not None else None,
                       drift_y_m=round(st["y"], 2))
    finally:
        os.killpg(os.getpgid(srv.pid), signal.SIGTERM)
        time.sleep(0.4)
    return res


def sim_all(only: str | None, jsonl: Path) -> list[dict]:
    done = {}
    if jsonl.exists():   # resume: the workspace can restart in the middle of a long batch
        for line in jsonl.read_text().splitlines():
            r = json.loads(line)
            done[(r["base"], r["motor"], r["test"], r["torque_level"])] = r
    rows = []
    for cid, c in CANDIDATES.items():
        if only and cid != only:
            continue
        for mid in c["motors"]:
            for test in TESTS:
                levels = {"track": ("continuous", "short"), "turn": ("continuous", "short", "peak"),
                          "arc": ("continuous", "short", "peak")}.get(test, ("short", "peak"))
                for level in levels:
                    key = (cid, mid, test, level)
                    if key not in done:
                        done[key] = sim_run(cid, mid, 25.0, test, level)
                        with jsonl.open("a") as f:
                            f.write(json.dumps(done[key]) + "\n")
                        print(json.dumps(done[key]), flush=True)
                    rows.append(done[key])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sim", action="store_true", help="also run the Gazebo checks (about 20 minutes)")
    ap.add_argument("--only", help="simulate one candidate base only")
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--scratch", default="/tmp/base_sizing_runs.jsonl", help="finished runs, so a batch can resume")
    ap.add_argument("--markdown", action="store_true", help="print the report tables from sizing.json and sim_results.json")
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
    if a.sim:
        rows = sim_all(a.only, Path(a.scratch))
        if not a.only:
            (out / "sim_results.json").write_text(json.dumps(
                {"label": "simulation only", "engine": "Gazebo Harmonic, DART, 1 ms step", "mass_kg": 25.0,
                 "torque_levels": LEVELS, "runs": rows}, indent=1) + "\n")
        os._exit(0)


if __name__ == "__main__":
    main()
