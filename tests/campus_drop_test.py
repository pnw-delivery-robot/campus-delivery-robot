#!/usr/bin/env python3
"""SIMULATION ONLY. With perception running, the cart must stop before a curb and must not stop at a curb ramp.

Campus world, sensors on, the curb detector and the safety monitor in the loop (no route follower, nobody
walking). The cart is put on the raised ground 1.8 m from the edge of a car surface and told to drive
straight at 0.9 m/s:
  - at two curbs with no ramp: the front tyres must stay on the raised ground, and the stop reason is "drop-off";
  - at two curb ramps: it must drive down to road level without a drop-off stop.

    source install/setup.bash && python tests/campus_drop_test.py --out runs/drop.json

Slow: the sensors render at about 0.2x real time on 2 cores, so this takes around 6 minutes.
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

import numpy as np
import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rosgraph_msgs.msg import Clock
from std_msgs.msg import String

from gz.msgs10.boolean_pb2 import Boolean
from gz.msgs10.pose_pb2 import Pose
from gz.transport13 import Node as GzNode

DIRS = ((0, 1), (1, 0), (0, -1), (-1, 0))
BACK = 1.8
# front of the driven tyres, ahead of base_link (which is under their axle): the first thing to reach a drop
FRONT_TYRE = yaml.safe_load((Path(__file__).resolve().parents[1] / "params/cart.yaml").read_text())["wheel"]["radius"]


def pick(lv, truth, near=(-70.0, -150.0)):
    z, x0, y1, res = lv["z_mm"], float(lv["x0"]), float(lv["y1"]), float(lv["res"])
    things = [(c["x"], c["y"]) for c in truth["clutter"]] + [tuple(p) for p in truth["pedestrian_starts"]]
    boxes = [(min(p[0] for p in b["pts"]) - 4, max(p[0] for p in b["pts"]) + 4,
              min(p[1] for p in b["pts"]) - 4, max(p[1] for p in b["pts"]) + 4) for b in truth["buildings"]]

    def level(x, y):
        c, r = int((x - x0) / res), int((y1 - y) / res)
        return int(z[r, c]) if 0 <= r < z.shape[0] and 0 <= c < z.shape[1] else -1

    def clear(x, y, d=5.0):
        return all(math.hypot(x - tx, y - ty) > d for tx, ty in things) and \
            not any(a <= x <= b and c <= y <= e for a, b, c, e in boxes)

    cases = []
    for dx, dy in DIRS:                     # (dx, dy) points from the raised ground to the road
        best = None
        for x in np.arange(near[0] - 120, near[0] + 120, 1.0):
            for y in np.arange(near[1] - 120, near[1] + 120, 1.0):
                ok = all(level(x - dx * b - dy * lat, y - dy * b + dx * lat) == 150 for b in (0.25, 1, 2, 3) for lat in (-1.5, 0, 1.5)) \
                    and all(level(x + dx * f - dy * lat, y + dy * f + dx * lat) == 0 for f in (0.25, 1, 2, 3) for lat in (-1.5, 0, 1.5)) \
                    and clear(x - dx * BACK, y - dy * BACK) and clear(x, y)
                if ok and (best is None or math.hypot(x - near[0], y - near[1]) < best[0]):
                    best = (math.hypot(x - near[0], y - near[1]), x, y)
        if best:
            cases.append({"name": f"curb, driving {'north east south west'.split()[DIRS.index((dx, dy))]}", "expect": "stopped",
                          "start": [best[1] - dx * BACK, best[2] - dy * BACK], "dir": [dx, dy]})
    cases = cases[:2]
    ramps = [r for r in truth["ground"]["ramps"]
             if clear(r["bottom"][0] + r["uphill"][0] * 3.6, r["bottom"][1] + r["uphill"][1] * 3.6, 6.0) and clear(*r["bottom"], 6.0)
             and level(r["bottom"][0] + r["uphill"][0] * 3.6, r["bottom"][1] + r["uphill"][1] * 3.6) == 150
             and all(level(r["bottom"][0] - r["uphill"][0] * f, r["bottom"][1] - r["uphill"][1] * f) == 0 for f in (1, 2, 3))]
    ramps.sort(key=lambda r: math.dist(r["bottom"], near))
    for r in ramps[:2]:
        b, u, L = r["bottom"], r["uphill"], r["length_m"]
        cases.append({"name": f"ramp at ({b[0]:.0f}, {b[1]:.0f})", "expect": "passed",
                      "start": [b[0] + u[0] * (L + BACK), b[1] + u[1] * (L + BACK)], "dir": [-u[0], -u[1]], "ramp_m": L})
    return cases


class Probe(Node):
    def __init__(self):
        super().__init__("drop_test")
        self.t, self.x, self.y, self.z, self.safety, self.curb = 0.0, None, 0.0, 0.0, "", ""
        self.create_subscription(Clock, "/clock", lambda m: setattr(self, "t", m.clock.sec + m.clock.nanosec * 1e-9), 10)
        self.create_subscription(Odometry, "/ground_truth", self._odom, 10)
        self.create_subscription(String, "/perception/safety", lambda m: setattr(self, "safety", m.data), 10)
        self.create_subscription(String, "/perception/curb", lambda m: setattr(self, "curb", m.data), 10)
        self.pub = self.create_publisher(Twist, "/cmd_vel_in", 10)

    def _odom(self, m):
        self.x, self.y, self.z = m.pose.pose.position.x, m.pose.pose.position.y, m.pose.pose.position.z


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--speed", type=float, default=0.9)
    ap.add_argument("--out", default=None)
    ap.add_argument("--ai", default="true", help="false = without the camera node, the Jetson's half (D-015)")
    a = ap.parse_args()
    share = Path(get_package_share_directory("cart_gazebo"))
    lv, truth = np.load(share / "campus/levels.npz"), json.loads((share / "campus/truth.json").read_text())
    cases = pick(lv, truth)
    env = dict(os.environ, GZ_PARTITION=f"drop{os.getpid()}")
    os.environ["GZ_PARTITION"] = env["GZ_PARTITION"]
    log = open(f"/tmp/drop_test_{os.getpid()}.log", "w")
    procs = [subprocess.Popen(["ros2", "launch", "cart_bringup", "sim.launch.py",
                               f"world:={share / 'worlds/pnw_hammond.sdf'}", "gui:=false"],
                              env=env, stdout=log, stderr=subprocess.STDOUT, preexec_fn=os.setsid),
             subprocess.Popen(["ros2", "launch", "cart_perception", "perception.launch.py", f"ai:={a.ai}"],
                              env=env, stdout=log, stderr=subprocess.STDOUT, preexec_fn=os.setsid)]
    rclpy.init()
    n, gz = Probe(), GzNode()

    def spin_sim(dt, cmd=None, wall=400):
        t0, w0 = n.t, time.time()
        while n.t - t0 < dt and time.time() - w0 < wall:
            if cmd is not None:
                n.pub.publish(cmd)
            rclpy.spin_once(n, timeout_sec=0.05)

    results = []
    try:
        w0 = time.time()
        while (n.x is None or not n.curb) and time.time() - w0 < 300:      # sim up, curb detector calibrated
            rclpy.spin_once(n, timeout_sec=0.2)
        if n.x is None or not n.curb:
            raise RuntimeError("simulation or curb detector did not come up")
        for c in cases:
            (sx, sy), (dx, dy) = c["start"], c["dir"]
            yaw = math.atan2(dy, dx)
            req = Pose()
            req.name = "cart"
            req.position.x, req.position.y, req.position.z = sx, sy, 0.18
            req.orientation.z, req.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
            gz.request("/world/pnw_hammond/set_pose", req, Pose, Boolean, 3000)
            spin_sim(3.0, Twist())
            go = Twist()
            go.linear.x = a.speed
            adv_max, reasons, t0 = 0.0, set(), n.t
            while n.t - t0 < 8.0:
                spin_sim(0.1, go)
                adv_max = max(adv_max, (n.x - sx) * dx + (n.y - sy) * dy)
                reasons.add(n.safety.split(" ")[0] if n.safety else "")
            spin_sim(0.5, Twist())
            if c["expect"] == "stopped":       # the front of the driven tyres never reached the edge
                ok = adv_max + FRONT_TYRE <= BACK + 0.02 and n.z > 0.12 and "drop-off" in reasons
                margin = BACK - adv_max - FRONT_TYRE
            else:
                ok = n.z < 0.03 and adv_max > BACK + c["ramp_m"] + 0.5 and "drop-off" not in reasons
                margin = None
            results.append({"case": c["name"], "expect": c["expect"], "start": [round(sx, 1), round(sy, 1)],
                            "advance_m": round(adv_max, 2), "body_height_m": round(n.z, 3),
                            "front_tyre_to_edge_m": None if margin is None else round(margin, 2),
                            "safety_states_seen": sorted(r for r in reasons if r), "last_curb_msg": n.curb[:90], "pass": bool(ok)})
            print(json.dumps(results[-1]), flush=True)
    finally:
        n.pub.publish(Twist())
        for p in procs:
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGINT)
            except ProcessLookupError:
                pass
        time.sleep(3)
        for p in procs:
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGKILL)
            except ProcessLookupError:
                pass
    res = {"note": "simulation only", "speed_mps": a.speed, "cases": results,
           "all_pass": len(results) == 4 and all(r["pass"] for r in results)}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps({"all_pass": res["all_pass"], "cases": len(results)}), flush=True)
    os._exit(0 if res["all_pass"] else 1)


if __name__ == "__main__":
    main()
