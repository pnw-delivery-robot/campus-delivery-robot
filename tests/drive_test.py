#!/usr/bin/env python3
"""Headless drive test: spawn the cart on the test track, drive forward, measure.

Usage (inside the ROS/Gazebo environment):
    python tests/drive_test.py --lip 0.04 --torque 1.13 --engine dart --speed 0.6 --csv out.csv

Reports whether the cart passed each obstacle and how well the differential held
(right rocker angle should equal minus the left rocker angle).
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from gz.msgs10.model_pb2 import Model
from gz.msgs10.odometry_pb2 import Odometry
from gz.msgs10.twist_pb2 import Twist
from gz.transport13 import Node

ROOT = Path(__file__).resolve().parents[1]
ENGINES = {
    "dart": "gz-physics-dartsim-plugin",
    "bullet": "gz-physics-bullet-featherstone-plugin",
}


def pitch_roll(q):
    roll = math.atan2(2 * (q.w * q.x + q.y * q.z), 1 - 2 * (q.x * q.x + q.y * q.y))
    pitch = math.asin(max(-1.0, min(1.0, 2 * (q.w * q.y - q.z * q.x))))
    return pitch, roll


def run(lip, torque, engine, speed, sim_seconds, csv_path, differential="coupler", params_path=None):
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"cart_test_{os.getpid()}"
    models, world = tmp / "models", tmp / "world.sdf"
    params = Path(params_path) if params_path else ROOT / "params/cart.yaml"
    if differential != "coupler":  # same cart with another differential model
        import yaml
        p = yaml.safe_load(params.read_text())
        p["suspension"]["differential"]["type"] = differential
        tmp.mkdir(parents=True, exist_ok=True)
        params = tmp / "cart_nodiff.yaml"
        params.write_text(yaml.safe_dump(p))
    subprocess.run([sys.executable, str(ROOT / "tools/gen_model.py"), "--params", str(params),
                    "--out", str(models / "cart"), "--torque-limit", str(torque)],
                   check=True, capture_output=True)
    subprocess.run([sys.executable, str(ROOT / "tools/gen_world.py"), "--lip", str(lip), "--rtf", "0", "--out", str(world)],
                   check=True, capture_output=True)

    plug = str(ROOT / "cart_gazebo/plugins")
    env = dict(os.environ, GZ_SIM_RESOURCE_PATH=str(models), GZ_PARTITION=f"carttest{os.getpid()}",
               GZ_SIM_SYSTEM_PLUGIN_PATH=plug + os.pathsep + os.environ.get("GZ_SIM_SYSTEM_PLUGIN_PATH", ""),
               PYTHONPATH=plug + os.pathsep + os.environ.get("PYTHONPATH", ""))
    os.environ["GZ_PARTITION"] = env["GZ_PARTITION"]
    server = subprocess.Popen(
        ["gz", "sim", "-s", "-r", "-v", "1", "--physics-engine", ENGINES[engine], str(world)],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, preexec_fn=os.setsid)

    rows, state = [], {"t": 0.0, "x": 0.0, "z": 0.0, "pitch": 0.0, "roll": 0.0, "joints": {}}

    def on_odom(msg: Odometry):
        st = msg.header.stamp
        state["t"] = st.sec + st.nsec * 1e-9
        state["x"], state["z"] = msg.pose.position.x, msg.pose.position.z
        state["pitch"], state["roll"] = pitch_roll(msg.pose.orientation)
        j = state["joints"]
        rows.append((state["t"], state["x"], state["z"], state["pitch"], state["roll"],
                     j.get("left_rocker_joint", float("nan")), j.get("right_rocker_joint", float("nan")),
                     j.get("left_bogie_joint", float("nan")), j.get("right_bogie_joint", float("nan"))))

    def on_joints(msg: Model):
        for j in msg.joint:
            if j.axis1.position == j.axis1.position:
                state["joints"][j.name] = j.axis1.position

    node = Node()
    node.subscribe(Odometry, "/ground_truth", on_odom)
    node.subscribe(Model, "/joint_states", on_joints)
    pub = node.advertise("/cmd_vel", Twist)
    cmd = Twist()
    cmd.linear.x = speed

    start = time.time()
    try:
        while state["t"] < sim_seconds:
            if server.poll() is not None:
                raise RuntimeError("gz sim exited early:\n" + (server.stdout.read() or "")[-2000:])
            if time.time() - start > 600:
                raise RuntimeError(f"wall-clock timeout at sim t={state['t']:.1f}s")
            if state["x"] > 12.5:   # on the landing: done, stop before the far edge
                pub.publish(Twist())
                break
            if state["t"] > 2.0:   # let the cart settle on its wheels first
                pub.publish(cmd)
            time.sleep(0.05)
    finally:
        os.killpg(os.getpgid(server.pid), signal.SIGTERM)
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(os.getpgid(server.pid), signal.SIGKILL)

    stop_t = state["t"]
    rows = [r for r in rows if r[0] <= stop_t]   # ignore anything logged while shutting down
    if csv_path:
        with open(csv_path, "w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(["t", "x", "z", "pitch", "roll", "left_rocker", "right_rocker", "left_bogie", "right_bogie"])
            wr.writerows(rows)

    valid = [r for r in rows if r[5] == r[5] and r[6] == r[6]]
    settled = [r for r in valid if 1.5 < r[0] < 2.0]
    driving = [r for r in valid if r[0] >= 2.0]
    x_end = rows[-1][1] if rows else float("nan")
    bump = [r for r in driving if 1.7 < r[1] < 2.7]          # crossing the one-sided bump
    result = {
        "lip_m": lip, "torque_nm": torque, "engine": engine, "speed_cmd": speed,
        "differential": differential,
        "samples": len(rows), "sim_seconds": round(rows[-1][0], 2) if rows else 0,
        "wall_seconds": round(time.time() - start, 1),
        "x_end_m": round(x_end, 3),
        "passed_bump": x_end > 3.0, "passed_step": x_end > 6.6, "passed_ramp": x_end > 11.5,
        "rest_height_m": round(sum(r[2] for r in settled) / len(settled), 4) if settled else None,
        "rest_pitch_deg": round(math.degrees(sum(r[3] for r in settled) / len(settled)), 3) if settled else None,
        "mimic_error_max_deg": round(math.degrees(max((abs(r[5] + r[6]) for r in valid), default=float("nan"))), 3),
        "left_rocker_peak_on_bump_deg": round(math.degrees(max((abs(r[5]) for r in bump), default=0.0)), 2),
        "body_pitch_peak_on_bump_deg": round(math.degrees(max((abs(r[3]) for r in bump), default=0.0)), 2),
        "body_roll_peak_on_bump_deg": round(math.degrees(max((abs(r[4]) for r in bump), default=0.0)), 2),
        "body_pitch_peak_overall_deg": round(math.degrees(max((abs(r[3]) for r in driving), default=0.0)), 2),
        "avg_speed_mps": round((x_end - driving[0][1]) / (driving[-1][0] - driving[0][0]), 3) if len(driving) > 1 else None,
    }
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lip", type=float, default=0.04)
    ap.add_argument("--torque", type=float, default=1.13)
    ap.add_argument("--engine", choices=list(ENGINES), default="dart")
    ap.add_argument("--speed", type=float, default=0.6)
    ap.add_argument("--seconds", type=float, default=28.0)
    ap.add_argument("--csv", default=None)
    ap.add_argument("--differential", choices=["coupler", "mimic", "none"], default="coupler")
    ap.add_argument("--params", default=None, help="params file (default params/cart.yaml)")
    args = ap.parse_args()
    res = run(args.lip, args.torque, args.engine, args.speed, args.seconds, args.csv, args.differential,
              args.params)
    print(json.dumps(res, indent=2), flush=True)
    os._exit(0)  # gz-transport threads can abort a normal interpreter exit


if __name__ == "__main__":
    main()
