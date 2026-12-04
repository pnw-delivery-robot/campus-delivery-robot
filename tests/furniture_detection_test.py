#!/usr/bin/env python3
"""Which campus furniture does the cart see, and does it stop for it?

One flat world with one lane per kind of furniture (tools/campus_furniture.py). For each kind the cart is put
down twice and drives 0.6 m/s through the perception stack:
  in the way: the item is 6 m straight ahead. Does the safety monitor stop the cart, and how close?
  beside:     the item is 1.3 m to the left of the cart's line. Is it reported as an obstacle?
Simulation only: simple shapes, a 2D LiDAR that sees only what crosses its scan plane, no camera detector.

    python tests/furniture_detection_test.py --out furniture.json      # about 15 minutes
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
import yaml
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rosgraph_msgs.msg import Clock
from std_msgs.msg import Bool, String
from vision_msgs.msg import Detection3DArray

from gz.msgs10.boolean_pb2 import Boolean
from gz.msgs10.pose_pb2 import Pose
from gz.transport13 import Node as GzNode

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import campus_furniture as cf  # noqa: E402

LANE, AHEAD, SIDE, SPEED = 7.0, 6.0, 1.3, 0.6


ACROSS = ("bench", "picnic_table", "bike_rack", "bicycle", "scooter", "recycling_station", "slab_bench")   # long side across the path


def test_yaw(kind: str) -> float:
    """How the item is turned in its lane: its own "test_yaw", else a quarter turn for the long kinds."""
    return cf.CATALOGUE[kind].get("test_yaw", math.pi / 2 if kind in ACROSS else 0.0)


def near_face(kind: str, half_width: float) -> float:
    """How far before the item's centre its first solid part is, counting only what is in the cart's swept width.
    Each part is sampled on a 2 cm grid and turned by the item's yaw, so it also holds for items set at an angle."""
    c, s = math.cos(test_yaw(kind)), math.sin(test_yaw(kind))
    near = None
    for p in cf.CATALOGUE[kind]["parts"]:
        cx, cy = p[1] * c - p[2] * s, p[1] * s + p[2] * c
        if p[0] == "cyl":                        # round: the same from every side
            r = p[4]
            pts = [(cx - math.sqrt(max(r * r - d * d, 0.0)), cy + d) for d in (r * (k / 50 - 1) for k in range(101))]
        else:
            hx, hy = p[4] / 2, p[5] / 2
            nx, ny = max(2, int(2 * hx / 0.02) + 1), max(2, int(2 * hy / 0.02) + 1)
            pts = [(cx + u * c - v * s, cy + u * s + v * c)
                   for u in (-hx + 2 * hx * i / (nx - 1) for i in range(nx))
                   for v in (-hy + 2 * hy * j / (ny - 1) for j in range(ny))]
        for x, y in pts:
            if abs(y) < half_width and (near is None or x < near):
                near = x
    return near if near is not None else 0.0


def world(kinds, lights="day") -> str:
    items = "".join(cf.sdf(k, k, AHEAD, LANE * i, 0.0, test_yaw(k))
                    for i, k in enumerate(kinds))
    return f"""<?xml version="1.0"?>
<sdf version="1.11">
  <world name="furniture">
    <physics name="1ms" type="ignored"><max_step_size>0.001</max_step_size><real_time_factor>0</real_time_factor></physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>
    <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>
    <light type="directional" name="sun"><cast_shadows>false</cast_shadows><pose>0 0 10 0 0 0</pose>
      <diffuse>0.9 0.9 0.9 1</diffuse><specular>0.2 0.2 0.2 1</specular><direction>-0.4 0.2 -0.9</direction></light>
    <model name="ground"><static>true</static><link name="link">
      <collision name="c"><geometry><plane><normal>0 0 1</normal><size>400 400</size></plane></geometry>
        <surface><friction><ode><mu>0.9</mu><mu2>0.9</mu2></ode></friction></surface></collision>
      <visual name="v"><geometry><plane><normal>0 0 1</normal><size>400 400</size></plane></geometry>
        <material><ambient>0.45 0.45 0.45 1</ambient><diffuse>0.45 0.45 0.45 1</diffuse></material></visual>
    </link></model>
    <model name="furniture"><static>true</static><link name="link">{items}</link></model>
    <include><uri>model://cart</uri><name>cart</name><pose>0 -20 0.02 0 0 0</pose></include>
  </world>
</sdf>
"""


class Probe(Node):
    def __init__(self):
        super().__init__("furniture_test")
        self.t, self.x, self.y, self.yaw, self.v, self.safety, self.dets = 0.0, None, 0.0, 0.0, 0.0, "", []
        self.create_subscription(Clock, "/clock", lambda m: setattr(self, "t", m.clock.sec + m.clock.nanosec * 1e-9), 10)
        self.create_subscription(Odometry, "/ground_truth", self._odom, 10)
        self.create_subscription(String, "/perception/safety", lambda m: setattr(self, "safety", m.data), 10)
        self.create_subscription(Detection3DArray, "/perception/obstacles", self._dets, 10)
        self.drop = False
        self.create_subscription(Bool, "/perception/drop_ahead", lambda m: setattr(self, "drop", m.data), 10)
        self.pub = self.create_publisher(Twist, "/cmd_vel_in", 10)

    def _odom(self, m):
        q = m.pose.pose.orientation
        self.x, self.y, self.v = m.pose.pose.position.x, m.pose.pose.position.y, m.twist.twist.linear.x
        self.yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))

    def _dets(self, m):
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        self.dets = [(self.x + d.bbox.center.position.x * c - d.bbox.center.position.y * s,
                      self.y + d.bbox.center.position.x * s + d.bbox.center.position.y * c) for d in m.detections]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--kinds", default=None, help="comma-separated subset of kinds")
    ap.add_argument("--side", type=float, default=SIDE, help="how far to the side the second pass goes by (m)")
    ap.add_argument("--lidar3d", default="auto", help="false = run perception without the forward 3D LiDAR (the cart of D-015)")
    a = ap.parse_args()
    kinds = a.kinds.split(",") if a.kinds else list(cf.CATALOGUE)
    cart = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    front, plane = cart["footprint"]["x_max"], cart["sensors"]["lidar"]["pose"][2]
    half_w = cart["footprint"]["half_width"]
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"furniture_{os.getpid()}"
    tmp.mkdir(parents=True, exist_ok=True)
    (tmp / "furniture.sdf").write_text(world(kinds))
    env = dict(os.environ, GZ_PARTITION=f"furn{os.getpid()}")
    os.environ["GZ_PARTITION"] = env["GZ_PARTITION"]
    log = open(tmp / "launch.log", "w")
    procs = [subprocess.Popen(["ros2", "launch", "cart_bringup", "sim.launch.py", f"world:={tmp / 'furniture.sdf'}", "gui:=false"],
                              env=env, stdout=log, stderr=subprocess.STDOUT, preexec_fn=os.setsid),
             subprocess.Popen(["ros2", "launch", "cart_perception", "perception.launch.py"]
                              + ([] if a.lidar3d == "auto" else [f"lidar3d:={a.lidar3d}"]),
                              env=env, stdout=log, stderr=subprocess.STDOUT, preexec_fn=os.setsid)]
    rclpy.init()
    n, gz = Probe(), GzNode()

    def spin_sim(dt, cmd=None, wall=300):
        t0, w0 = n.t, time.time()
        while n.t - t0 < dt and time.time() - w0 < wall:
            if cmd is not None:
                n.pub.publish(cmd)
            rclpy.spin_once(n, timeout_sec=0.05)

    rows = []
    try:
        w0 = time.time()
        while (n.x is None or not n.safety) and time.time() - w0 < 300:
            n.pub.publish(Twist())          # the safety monitor reports its state when it is given a command
            rclpy.spin_once(n, timeout_sec=0.2)
        if n.x is None or not n.safety:
            raise RuntimeError("simulation or safety monitor did not come up")
        for i, k in enumerate(kinds):
            ox, oy, r = AHEAD, LANE * i, cf.CATALOGUE[k]["radius"]
            row = {"kind": k, "scan_plane_m": plane, "what_the_plane_meets": cf.crossing(k, plane)}
            for mode, y0 in (("in_the_way", oy), ("beside", oy - a.side)):
                req = Pose()
                req.name = "cart"
                req.position.x, req.position.y, req.position.z = 0.0, y0, 0.02
                req.orientation.w = 1.0
                gz.request("/world/furniture/set_pose", req, Pose, Boolean, 3000)
                spin_sim(2.5, Twist())
                go = Twist()
                go.linear.x = SPEED
                first, reasons, x_max, t0, drop_seen = None, set(), 0.0, n.t, False
                by, seen3d, seen2d = set(), None, None
                limit = 11.0 if mode == "in_the_way" else 13.0
                while n.t - t0 < limit:
                    spin_sim(0.1, go)
                    x_max = max(x_max, n.x)
                    reasons.add(n.safety.split(" ")[0])
                    drop_seen |= n.drop
                    f = dict(kv.split("=", 1) for kv in n.safety.split(" ")[1:] if "=" in kv)
                    if n.safety.split(" ")[0] in ("slow", "obstacle") and f.get("by", "-") != "-":
                        by.add(f["by"])
                    gap_now = round(ox + near_face(k, half_w) - (n.x + front), 2)
                    if seen3d is None and f.get("clear3d_m", "none") not in ("none", "inf"):
                        seen3d = gap_now          # how far the item was when the 3D clearance first became finite
                    if seen2d is None and f.get("clear_m", "inf") != "inf":
                        seen2d = gap_now
                    if first is None and any(math.hypot(dx - ox, dy - oy) <= r + 0.5 for dx, dy in n.dets):
                        first = round(math.hypot(ox - n.x, oy - n.y), 2)
                    if mode == "beside" and n.x > ox + 1.5:
                        break
                res = {"reported_as_obstacle": first is not None, "first_reported_at_m": first, "safety_states": sorted(reasons),
                       "last_safety_message": n.safety, "cart_reached_x_m": round(x_max, 2),
                       "slowed_or_stopped_by": sorted(by), "in_3d_clearance_from_m": seen3d, "in_2d_corridor_from_m": seen2d}
                if mode == "in_the_way":
                    gap = ox + near_face(k, half_w) - (x_max + front)      # front of the tyres to the first solid part
                    lidar = bool(by) or "slow" in reasons or "clear_m=inf" not in n.safety
                    res.update(gap_to_item_m=round(gap, 2), curb_sensors_fired=bool(drop_seen),
                               outcome=("drove into or under it" if gap <= 0.03 else
                                        "stopped by the 3D LiDAR" if lidar and by == {"3d"} else
                                        "stopped by both LiDARs" if lidar and by == {"2d", "3d"} else
                                        "stopped by the LiDAR" if lidar else
                                        "stopped by the curb sensors" if drop_seen else "stopped, cause not logged"))
                row[mode] = res
                spin_sim(0.3, Twist())
            rows.append(row)
            print(json.dumps(row), flush=True)
    finally:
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
    res = {"note": "simulation only", "speed_mps": SPEED, "passing_beside_at_m": a.side, "kinds": rows,
           "summary": {o: [r["kind"] for r in rows if r["in_the_way"]["outcome"] == o]
                       for o in ("stopped by the LiDAR", "stopped by both LiDARs", "stopped by the 3D LiDAR", "stopped by the curb sensors", "stopped, cause not logged",
                                 "drove into or under it")}}
    res["summary"]["not_reported_beside"] = [r["kind"] for r in rows if not r["beside"]["reported_as_obstacle"]]
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps(res["summary"]), flush=True)
    os._exit(0)


if __name__ == "__main__":
    main()
