#!/usr/bin/env python3
"""SIMULATION ONLY. Under a building: does the cart drive along a covered walkway without stopping for the
ceiling, the columns or the furniture beside its lane, and does it stop for furniture in its lane?

Campus world, sensors on, the curb detector, both LiDARs and the safety monitor in the loop (no route follower,
nobody walking). The cart is put under a roof and told to drive straight at 0.9 m/s:
  - Student Union, covered walkway on the north side, in the lane along the window wall, heading for the open
    west end: it must get out from under the roof;
  - Gyte, open floor under the south wing, in the lane between the tables and the north columns: it must get
    through;
  - the service drive west of the Student Union, down the marked walking lane with a chest-high wall 3.1 m
    to one side and the dock walls' ends to the other: it must get through;
  - Gyte, the same floor down the middle, where a picnic table stands: it must stop before the table.
The places and sizes are those of worlds_src/pnw_hammond_building_details.yaml, most of which are estimates.

    source install/setup.bash && python tests/campus_covered_walkway_test.py --out runs/covered.json

Slow: the sensors render at about 0.2x real time on 2 cores, so this takes around 10 minutes.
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

import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rosgraph_msgs.msg import Clock
from std_msgs.msg import String

from gz.msgs10.boolean_pb2 import Boolean
from gz.msgs10.pose_pb2 import Pose
from gz.transport13 import Node as GzNode

# name, start (x, y), heading (dx, dy), metres to drive, what must happen
CASES = [
    {"name": "Student Union: out of the covered walkway by its west end", "start": (-28.0, 13.7), "dir": (-1, 0),
     "drive_m": 27.0, "expect": "through"},
    {"name": "Gyte: along the open floor between the tables and the north columns", "start": (-26.0, 85.7), "dir": (-1, 0),
     "drive_m": 30.0, "expect": "through"},
    {"name": "Service drive: down the walking lane between the screen wall and the dock walls", "start": (-73.6, 9.0), "dir": (0, -1),
     "drive_m": 26.0, "expect": "through"},
    {"name": "Gyte: down the middle of the open floor, a picnic table in the way", "start": (-30.0, 83.75), "dir": (-1, 0),
     "drive_m": 30.0, "expect": "stopped"},
    # not under a roof: the route's own line down the main walk, past the lamp post 2.1 m to its left and the
    # 13 stall signs 4 m to its left (placed 9 Dec 2026). Things that stand beside the path must not stop the cart.
    {"name": "Main walk: past the lamp post and the stall signs beside the car park", "start": (-68.0, -128.0), "dir": (0, -1),
     "drive_m": 30.0, "expect": "through"},
]


class Probe(Node):
    def __init__(self):
        super().__init__("covered_walkway_test")
        self.x = self.y = self.z = None
        self.t = 0.0
        self.safety = ""
        self.create_subscription(Odometry, "/ground_truth", self._odom, 10)
        self.create_subscription(Clock, "/clock", lambda m: setattr(self, "t", m.clock.sec + m.clock.nanosec * 1e-9), 10)
        self.create_subscription(String, "/perception/safety", lambda m: setattr(self, "safety", m.data), 10)
        self.pub = self.create_publisher(Twist, "/cmd_vel_in", 10)

    def _odom(self, m):
        p = m.pose.pose.position
        self.x, self.y, self.z = p.x, p.y, p.z


def field(msg: str, key: str):
    for tok in msg.split():
        if tok.startswith(key + "="):
            try:
                return float(tok.split("=", 1)[1])
            except ValueError:
                return None
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--speed", type=float, default=0.9)
    ap.add_argument("--out", default=None)
    ap.add_argument("--lidar3d", default="true", help="false = without the forward 3D LiDAR")
    a = ap.parse_args()
    share = Path(get_package_share_directory("cart_gazebo"))
    truth = json.loads((share / "campus/truth.json").read_text())
    if not truth.get("roofed_areas"):
        print(json.dumps({"all_pass": False, "error": "this campus has no roofed areas (built with --no-details?)"}))
        sys.exit(1)
    things = [c for c in truth["clutter"] if c["kind"] != "tree"]
    env = dict(os.environ, GZ_PARTITION=f"cov{os.getpid()}")
    os.environ["GZ_PARTITION"] = env["GZ_PARTITION"]
    log = open(f"/tmp/covered_walkway_test_{os.getpid()}.log", "w")
    procs = [subprocess.Popen(["ros2", "launch", "cart_bringup", "sim.launch.py",
                               f"world:={share / 'worlds/pnw_hammond.sdf'}", "gui:=false"],
                              env=env, stdout=log, stderr=subprocess.STDOUT, preexec_fn=os.setsid),
             subprocess.Popen(["ros2", "launch", "cart_perception", "perception.launch.py", f"lidar3d:={a.lidar3d}"],
                              env=env, stdout=log, stderr=subprocess.STDOUT, preexec_fn=os.setsid)]
    rclpy.init()
    n, gz = Probe(), GzNode()

    def spin_sim(dt, cmd=None, wall=600):
        t0, w0 = n.t, time.time()
        while n.t - t0 < dt and time.time() - w0 < wall:
            if cmd is not None:
                n.pub.publish(cmd)
            rclpy.spin_once(n, timeout_sec=0.05)

    results = []
    try:
        w0 = time.time()
        while (n.x is None or not n.safety) and time.time() - w0 < 400:     # the monitor reports once commands arrive
            n.pub.publish(Twist())
            rclpy.spin_once(n, timeout_sec=0.2)
        if n.x is None or not n.safety:
            raise RuntimeError(f"did not come up: ground truth {'ok' if n.x is not None else 'missing'}, "
                               f"safety monitor {'ok' if n.safety else 'silent'}")
        for c in CASES:
            (sx, sy), (dx, dy) = c["start"], c["dir"]
            yaw = math.atan2(dy, dx)
            req = Pose()
            req.name = "cart"
            req.position.x, req.position.y, req.position.z = sx, sy, 0.18
            req.orientation.z, req.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
            gz.request("/world/pnw_hammond/set_pose", req, Pose, Boolean, 3000)
            spin_sim(4.0, Twist())
            go = Twist()
            go.linear.x = a.speed
            adv, states, by, t0 = 0.0, [], set(), n.t
            min_scale, last = 1.0, n.safety
            limit = c["drive_m"] / a.speed * 1.6 + 6.0
            still = 0.0
            while n.t - t0 < limit and adv < c["drive_m"]:
                before = adv
                spin_sim(0.2, go)
                adv = (n.x - sx) * dx + (n.y - sy) * dy
                s = n.safety.split(" ")[0] if n.safety else ""
                if s and (not states or states[-1] != s):
                    states.append(s)
                sc = field(n.safety, "scale")
                if sc is not None:
                    min_scale = min(min_scale, sc)
                for tok in n.safety.split():
                    if tok.startswith("by=") and tok != "by=-":
                        by.add(tok[3:])
                last = n.safety
                still = still + 0.2 if adv - before < 0.01 else 0.0
                if still > 6.0:                      # standing: stopped for good
                    break
            spin_sim(0.5, Twist())
            off_line = abs((n.x - sx) * dy - (n.y - sy) * dx)
            # the nearest thing in the lane ahead of where the cart ended (0.42 m: half the cart plus its margin)
            ahead = []
            for th in things:
                rx, ry = th["x"] - n.x, th["y"] - n.y
                along, across = rx * dx + ry * dy, abs(rx * dy - ry * dx)
                if along > 0 and across < th["radius"] + 0.42:
                    ahead.append((along - th["radius"], th["kind"]))
            ahead.sort()
            r = {"case": c["name"], "expect": c["expect"], "start": [sx, sy], "advance_m": round(adv, 2),
                 "wanted_m": c["drive_m"], "off_line_m": round(off_line, 2), "safety_states": states,
                 "slowed_or_stopped_by": sorted(by), "lowest_speed_scale": round(min_scale, 2), "last_safety_message": last,
                 "next_thing_in_the_lane": None if not ahead else {"kind": ahead[0][1], "edge_at_m": round(ahead[0][0], 2)}}
            if c["expect"] == "through":
                r["pass"] = bool(adv >= c["drive_m"] and off_line < 0.5)
            else:
                r["pass"] = bool(adv < c["drive_m"] - 1.0 and ahead and 0.3 < ahead[0][0] < 2.5)
            results.append(r)
            print(json.dumps(r), flush=True)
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
    res = {"note": "simulation only; places and sizes under the roofs are mostly estimates", "speed_mps": a.speed,
           "lidar3d": a.lidar3d, "cases": results, "all_pass": len(results) == len(CASES) and all(r["pass"] for r in results)}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps({"all_pass": res["all_pass"], "cases": len(results)}), flush=True)
    os._exit(0 if res["all_pass"] else 1)


if __name__ == "__main__":
    main()
