#!/usr/bin/env python3
"""Curbs must stop the cart and curb ramps must let it through, in the campus world. Simulation only.

The raised ground of the campus is one collision mesh (tools/campus_ground.py). A mesh is only a skin:
if its curb faces do not hold, the cart ends up driving underneath the lawn without anyone noticing.
This test drives the cart straight at a curb from each of the four compass directions (it must stay on
the road) and straight up two curb ramps (it must arrive on the raised level).

    python tests/campus_curb_test.py                 # the cart of params/cart.yaml
    python tests/campus_curb_test.py --torque 2.29 --grip 0.5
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

import numpy as np
from gz.msgs10.boolean_pb2 import Boolean
from gz.msgs10.odometry_pb2 import Odometry
from gz.msgs10.pose_pb2 import Pose
from gz.msgs10.twist_pb2 import Twist
from gz.transport13 import Node

ROOT = Path(__file__).resolve().parents[1]
DIRS = {"north": (0, 1), "east": (1, 0), "south": (0, -1), "west": (-1, 0)}


def find_curbs(lv, near=(-70.0, -150.0)):
    """For each direction: a road point 1.5 m in front of a straight curb with no ramp around."""
    z, x0, y1, res = lv["z_mm"], float(lv["x0"]), float(lv["y1"]), float(lv["res"])
    car, up = z == 0, z >= 150

    def at(mask, x, y):
        c, r = int((x - x0) / res), int((y1 - y) / res)
        return bool(mask[r, c]) if 0 <= r < z.shape[0] and 0 <= c < z.shape[1] else False

    out = {}
    for name, (dx, dy) in DIRS.items():
        best = None
        for x in np.arange(near[0] - 150, near[0] + 150, 1.0):
            for y in np.arange(near[1] - 150, near[1] + 150, 1.0):
                ok = True
                for lat in (-1.5, -0.75, 0, 0.75, 1.5):
                    px, py = x - dy * lat, y + dx * lat
                    ok = ok and all(at(car, px - dx * b, py - dy * b) for b in (0.25, 1, 2, 3)) \
                        and all(at(up, px + dx * f, py + dy * f) for f in (0.25, 1, 2, 3))
                    if not ok:
                        break
                if ok:
                    d = math.hypot(x - near[0], y - near[1])
                    if best is None or d < best[0]:
                        best = (d, x, y)
        if best:   # (x, y) is on the curb line (within one cell); start 1.5 m back on the road
            start = [best[1] - dx * 1.5, best[2] - dy * 1.5]
            out[name] = {"start": start, "dir": [dx, dy], "curb_at_m": curb_distance(lv, start, (dx, dy), 1.5)}
    return out


def curb_distance(lv, start, direction, guess):
    """Metres from `start` along `direction` to the curb face, for the first of the cart's wheels to reach it.
    The face stands where the smoothed `raised` field crosses one half between cell centres (the ground meshes
    are cut there), which need not be on a cell edge since the outlines come from the aerial photo."""
    if "raised" not in lv.files:
        return guess
    f, x0, y1, res = lv["raised"].astype(np.float32), float(lv["x0"]), float(lv["y1"]), float(lv["res"])

    def at(x, y):                                              # bilinear between cell centres
        u, v = (x - x0) / res - 0.5, (y1 - y) / res - 0.5
        c, r = int(math.floor(u)), int(math.floor(v))
        a, b = u - c, v - r
        return float((1 - b) * ((1 - a) * f[r, c] + a * f[r, c + 1]) + b * ((1 - a) * f[r + 1, c] + a * f[r + 1, c + 1]))
    (sx, sy), (dx, dy) = start, direction
    first = None
    for lat in (-0.3, 0.0, 0.3):                               # across the cart's track
        for d in np.arange(0.0, 3.5, 0.01):
            if at(sx - dy * lat + dx * d, sy + dx * lat + dy * d) >= 0.5:
                first = d if first is None else min(first, d)
                break
    return guess if first is None else round(float(first), 3)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--torque", type=float, default=None, help="per-wheel torque cap, N.m (default: params sim_torque_limit)")
    ap.add_argument("--grip", type=float, default=None, help="tyre friction on every wheel (default: params)")
    ap.add_argument("--speed", type=float, default=0.6)
    ap.add_argument("--out", default=None, help="write the result JSON here")
    a = ap.parse_args()
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"campus_curb_{os.getpid()}"
    (tmp / "models").mkdir(parents=True, exist_ok=True)
    import yaml
    pp = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    if a.torque is None:
        a.torque = pp["drivetrain"]["motor"]["sim_torque_limit"]
    if a.grip is None:
        a.grip = pp["wheel"]["friction"]
    pp.setdefault("randomization", {})["wheel_friction"] = {"all": a.grip}
    (tmp / "params.yaml").write_text(yaml.safe_dump(pp))
    subprocess.run([sys.executable, str(ROOT / "tools/gen_model.py"), "--params", str(tmp / "params.yaml"),
                    "--out", str(tmp / "models/cart"), "--torque-limit", str(a.torque)], check=True, capture_output=True)
    subprocess.run([sys.executable, str(ROOT / "tools/gen_campus.py"), "--world", str(tmp / "world.sdf"),
                    "--graph", str(tmp / "graph.geojson"), "--no-map", "--ground-model-out", str(tmp / "models"),
                    "--rtf", "0", "--levels-out", str(tmp / "levels.npz"), "--truth-json", str(tmp / "truth.json")],
                   check=True, capture_output=True)
    lv = np.load(tmp / "levels.npz")
    truth = json.loads((tmp / "truth.json").read_text())
    cases = [dict(v, name=f"curb facing {k}", expect="stopped") for k, v in find_curbs(lv).items()]
    ramps = sorted(truth["ground"]["ramps"], key=lambda r: math.dist(r["bottom"], (-105, -265)))[:2]
    for i, r in enumerate(ramps):
        b, u = r["bottom"], r["uphill"]
        cases.append({"name": f"ramp {i + 1} at ({b[0]:.0f}, {b[1]:.0f})", "expect": "climbed",
                      "start": [b[0] - u[0] * 1.5, b[1] - u[1] * 1.5], "dir": u, "curb_at_m": 1.5})

    env = dict(os.environ, GZ_SIM_RESOURCE_PATH=str(tmp / "models"), GZ_PARTITION=f"curb{os.getpid()}",
               GZ_SIM_SYSTEM_PLUGIN_PATH=os.pathsep.join(      # the lawn's rolling resistance (plugins/terrain_drag.py)
                   [str(ROOT / "cart_gazebo/plugins")] + [p for p in [os.environ.get("GZ_SIM_SYSTEM_PLUGIN_PATH")] if p]))
    os.environ["GZ_PARTITION"] = env["GZ_PARTITION"]
    server = subprocess.Popen(["gz", "sim", "-s", "-r", "-v", "1", str(tmp / "world.sdf")], env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, preexec_fn=os.setsid)
    st = {"t": 0.0, "x": None, "y": 0.0, "z": 0.0}

    def on_odom(m: Odometry):
        st["t"] = m.header.stamp.sec + m.header.stamp.nsec * 1e-9
        st["x"], st["y"], st["z"] = m.pose.position.x, m.pose.position.y, m.pose.position.z

    node = Node()
    node.subscribe(Odometry, "/ground_truth", on_odom)
    pub = node.advertise("/cmd_vel", Twist)

    def wait_sim(dt, cmd=None):
        t0, w0 = st["t"], time.time()
        while st["t"] - t0 < dt and time.time() - w0 < 120:
            if cmd is not None:
                pub.publish(cmd)
            time.sleep(0.02)

    results = []
    try:
        w0 = time.time()
        while st["x"] is None and time.time() - w0 < 90:
            time.sleep(0.1)
        if st["x"] is None:
            raise RuntimeError("no /ground_truth from the simulation")
        for c in cases:
            (sx, sy), (dx, dy) = c["start"], c["dir"]
            yaw = math.atan2(dy, dx)
            req = Pose()
            req.name = "cart"
            req.position.x, req.position.y, req.position.z = sx, sy, 0.03
            req.orientation.z, req.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
            pub.publish(Twist())
            node.request("/world/pnw_hammond/set_pose", req, Pose, Boolean, 2000)
            wait_sim(2.0, Twist())
            go = Twist()
            go.linear.x = a.speed
            wait_sim(10.0, go)
            wait_sim(1.0, Twist())
            adv = (st["x"] - sx) * dx + (st["y"] - sy) * dy
            # stopped: the driven wheels are still on the road side of the curb. base_link is under their axle,
            # so the axle stops about one wheel radius short of the curb face.
            ok = (adv < c["curb_at_m"] - pp["wheel"]["radius"] + 0.03 and st["z"] < 0.08) if c["expect"] == "stopped" else \
                 (adv > c["curb_at_m"] + 1.8 and st["z"] > 0.13)
            results.append({"case": c["name"], "expect": c["expect"], "start": [round(sx, 1), round(sy, 1)],
                            "curb_at_m": round(c["curb_at_m"], 2),
                            "advance_m": round(adv, 2), "body_height_m": round(st["z"], 3), "pass": bool(ok)})
    finally:
        pub.publish(Twist())
        os.killpg(os.getpgid(server.pid), signal.SIGTERM)
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(os.getpgid(server.pid), signal.SIGKILL)
    res = {"note": "simulation only", "torque_nm": a.torque, "grip": a.grip, "speed_mps": a.speed,
           "curb_height_m": truth["ground"]["curb_height_m"], "cases": results,
           "all_pass": bool(results) and all(r["pass"] for r in results) and len(results) == 6}
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1), flush=True)
    os._exit(0 if res["all_pass"] else 1)


if __name__ == "__main__":
    main()
