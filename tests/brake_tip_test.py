#!/usr/bin/env python3
"""Does the cart tip forward when it brakes hard? Flat ground and down a 1:12 ramp.

The driven wheels are in front and nothing is ahead of them (D-013), so a hard stop pitches the nose down.
Each run drives at full speed, then commands zero; the drive plugin slows the wheels at `max_decel`.
Measured: stopping distance, the braking actually reached, and how far the nose pitched down beyond the slope
it stands on. More than
5 degrees means the casters left the ground. Simulation only (rigid tyres, grip 0.9, no tyre squash).

    python tests/brake_tip_test.py                 # the cases in CASES, JSON
    python tests/brake_tip_test.py --out brake.json
"""
from __future__ import annotations

import argparse
import json
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SLOPE = 1.0 / 12.0
TOP, RUN = 0.5, 6.0     # the ramp falls 0.5 m over 6 m, starting at x = 2

# (name, ground, payload kg, payload height m or None for the middle of the bucket, braking m/s2 or None for params)
# The what-if cases brake harder than the params allow, with the torque cap raised to stall, to find where the
# cart really tips: at the default cap (half of stall) the motors cannot brake harder than about 3 m/s2 downhill.
CASES = [
    ("flat, empty", "flat", 0.0, None, None),
    ("flat, 5 kg", "flat", 5.0, None, None),
    ("flat, 5 kg at the bucket rim", "flat", 5.0, 0.60, None),
    ("down 1:12, empty", "ramp", 0.0, None, None),
    ("down 1:12, 5 kg", "ramp", 5.0, None, None),
    ("down 1:12, 5 kg at the bucket rim", "ramp", 5.0, 0.60, None),
    ("what-if: down 1:12, 5 kg at the rim, braking 4.0, stall torque", "ramp", 5.0, 0.60, 4.0),
    ("what-if: down 1:12, 5 kg at the rim, braking 6.0, stall torque", "ramp", 5.0, 0.60, 6.0),
]


def world(ground: str) -> str:
    def box(name, size, pose):
        return f"""
    <model name="{name}"><static>true</static><pose>{pose}</pose><link name="link">
      <collision name="c"><geometry><box><size>{size}</size></box></geometry>
        <surface><friction><ode><mu>0.9</mu><mu2>0.9</mu2></ode></friction></surface></collision>
      <visual name="v"><geometry><box><size>{size}</size></box></geometry></visual></link></model>"""
    extra, z0 = "", 0.01
    if ground == "ramp":
        a = math.atan2(TOP, RUN)
        length, thick = math.hypot(TOP, RUN), 0.05
        cx = 2.0 + RUN / 2 - (thick / 2) * math.sin(a)
        cz = TOP / 2 - (thick / 2) * math.cos(a)
        extra = box("top", f"4.0 3.0 {TOP}", f"0 0 {TOP / 2} 0 0 0") + box("ramp", f"{length} 3.0 {thick}", f"{cx} 0 {cz} 0 {a} 0")
        z0 = TOP + 0.01
    return f"""<?xml version="1.0"?>
<sdf version="1.11">
  <world name="brake">
    <physics name="1ms" type="ignored"><max_step_size>0.001</max_step_size><real_time_factor>0</real_time_factor></physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <model name="ground"><static>true</static><link name="link">
      <collision name="c"><geometry><plane><normal>0 0 1</normal><size>100 100</size></plane></geometry>
        <surface><friction><ode><mu>0.9</mu><mu2>0.9</mu2></ode></friction></surface></collision>
    </link></model>{extra}
    <include><uri>model://cart</uri><name>cart</name><pose>-1.5 0 {z0} 0 0 0</pose></include>
  </world>
</sdf>
"""


def _tip(p: dict, payload: dict | None, slope: float) -> float:
    sys.path.insert(0, str(ROOT / "tools"))
    from gen_model import G, mass_and_com
    _, com = mass_and_com(p, payload)
    a = math.atan(slope)
    return G * (-com[0] * math.cos(a) - com[2] * math.sin(a)) / com[2]


def one(name, ground, payload, payload_z, decel) -> dict:
    from gz.msgs10.odometry_pb2 import Odometry
    from gz.msgs10.twist_pb2 import Twist
    from gz.transport13 import Node
    p = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    speed = p["drivetrain"]["max_speed"]
    if decel is not None:
        p["drivetrain"]["max_decel"] = decel
    if payload:
        p["randomization"] = {"payload": {"mass": payload, **({"z": payload_z} if payload_z else {})}}
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"brake_{os.getpid()}_{abs(hash(name)) % 100000}"
    (tmp / "models").mkdir(parents=True, exist_ok=True)
    (tmp / "p.yaml").write_text(yaml.safe_dump(p))
    extra = ["--torque-limit", str(p["drivetrain"]["motor"]["stall_torque"])] if decel is not None else []
    r = subprocess.run([sys.executable, str(ROOT / "tools/gen_model.py"), "--params", str(tmp / "p.yaml"), "--primitives",
                        "--out", str(tmp / "models/cart"), *extra], capture_output=True, text=True)
    # a what-if braking rate may fail the params check on purpose; the model is still written
    (tmp / "w.sdf").write_text(world(ground))
    part = f"brake{os.getpid()}{int(time.time() * 1000) % 1000000}"
    env = dict(os.environ, GZ_SIM_RESOURCE_PATH=str(tmp / "models"), GZ_PARTITION=part)
    os.environ["GZ_PARTITION"] = part
    srv = subprocess.Popen(["gz", "sim", "-s", "-r", "-v", "1", str(tmp / "w.sdf")], env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=os.setsid)
    st = {"t": 0.0, "x": -1.5, "pitch": 0.0, "v": 0.0}
    log = []

    def cb(m: Odometry):
        q = m.pose.orientation
        st["t"] = m.header.stamp.sec + m.header.stamp.nsec * 1e-9
        st["x"] = m.pose.position.x
        st["pitch"] = math.asin(max(-1.0, min(1.0, 2 * (q.w * q.y - q.z * q.x))))
        st["v"] = m.twist.linear.x
        log.append((st["t"], st["x"], st["pitch"], st["v"]))

    node = Node()
    node.subscribe(Odometry, "/ground_truth", cb)
    pub = node.advertise("/cmd_vel", Twist)
    brake_x = 5.0 if ground == "ramp" else 2.5     # the middle of the ramp, or well into the flat
    t_brake, t0 = None, time.time()
    try:
        while time.time() - t0 < 240:
            cmd = Twist()
            if st["t"] > 2.0 and t_brake is None:
                cmd.linear.x = speed
                if st["x"] >= brake_x:
                    t_brake = st["t"]
            if st["t"] > 2.0:
                pub.publish(cmd)
            if t_brake is not None and st["t"] - t_brake > 4.0:
                break
            time.sleep(0.01)
    finally:
        os.killpg(os.getpgid(srv.pid), signal.SIGTERM)
        time.sleep(0.4)
    if t_brake is None:
        return {"case": name, "error": "never reached the braking point", "reached_x": round(st["x"], 2)}
    before = [r for r in log if t_brake - 1.0 < r[0] < t_brake]
    after = [r for r in log if r[0] >= t_brake]
    base = sum(r[2] for r in before) / len(before)
    v0 = sum(r[3] for r in before) / len(before)
    stopped = next((r for r in after if abs(r[3]) < 0.02), None)
    extra = max(r[2] - base for r in after)
    # the braking actually reached: steepest fall of speed over 0.1 s, from positions (the odometry's own
    # speed is a rolling mean)
    fd = [((q[1] - o[1]) / (q[0] - o[0]), q[0]) for o, q in zip(after[:-1], after[1:]) if q[0] > o[0]]
    reached = max(((fd[i][0] - fd[i + 5][0]) / (fd[i + 5][1] - fd[i][1]) for i in range(len(fd) - 5)), default=0.0)
    pay = {"mass": payload, **({"z": payload_z} if payload_z else {})} if payload else None
    base_p = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    hand = _tip(base_p, pay, SLOPE if ground == "ramp" else 0.0)
    return {
        "case": name, "ground": ground, "payload_kg": payload, "payload_z_m": payload_z,
        "braking_cmd_mps2": p["drivetrain"]["max_decel"], "braking_reached_mps2": round(reached, 1),
        "speed_before_mps": round(v0, 2),
        "stop_distance_m": round(stopped[1] - after[0][1], 3) if stopped else None,
        "stop_time_s": round(stopped[0] - t_brake, 2) if stopped else None,
        "nose_down_extra_deg": round(math.degrees(extra), 2),
        "casters_lifted": math.degrees(extra) > 5.0,
        "end_pitch_extra_deg": round(math.degrees(after[-1][2] - base), 2),
        "hand_tip_limit_mps2": round(hand, 2),
        "params_check": "ok" if r.returncode == 0 else "failed (expected for a what-if braking rate)",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    rows = []
    for c in CASES:
        r = one(*c)
        rows.append(r)
        print(json.dumps(r), flush=True)
    params_cases = [r for r, c in zip(rows, CASES) if c[4] is None]
    res = {"note": "simulation only", "passed": all(not r.get("casters_lifted", True) and r.get("stop_distance_m") is not None
                                                   for r in params_cases), "runs": rows}
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({"passed": res["passed"]}))
    os._exit(0 if res["passed"] else 1)


if __name__ == "__main__":
    main()
