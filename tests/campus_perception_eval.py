#!/usr/bin/env python3
"""SIMULATION ONLY. Run the campus with people, the cart driving SULB -> Calumet Hall, and the perception
MVP; score it against Gazebo ground truth.

    source install/setup.bash
    python tests/campus_perception_eval.py --lighting day --sim-seconds 240 --out runs/perception_day

Metrics (rules in the perception-eval skill):
- pedestrian recall within 3 m (and 3-8 m): people in the LiDAR's field of view and line of sight,
  matched to a track within 0.5 m; median position error of matches
- precision: tracks within 8 m that match nothing real (person, street furniture, building wall)
- safety: stops, minimum clearance between the cart footprint and any person, collisions
Saves a few annotated camera frames.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import signal
import statistics
import subprocess
import time
from pathlib import Path

import rclpy
import yaml
from geometry_msgs.msg import PoseArray
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image, LaserScan
from std_msgs.msg import Bool, Float32, String
from vision_msgs.msg import Detection3DArray

from ament_index_python.packages import get_package_share_directory

ROOT = Path(__file__).resolve().parents[1]

_FP = yaml.safe_load((Path(__file__).resolve().parents[1] / "params/cart.yaml").read_text())["footprint"]
CART_X = (_FP["x_min"], _FP["x_max"])   # base_link is under the drive axle: the footprint is not centred on it
CART_HALF_W = _FP["half_width"]
_LID = yaml.safe_load((Path(__file__).resolve().parents[1] / "params/cart.yaml").read_text())["sensors"]["lidar"]
LIDAR_X, FOV = _LID["pose"][0], math.radians(_LID["fov_deg"] / 2)   # where the LiDAR is and the arc it can see
PED_R = 0.2


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def to_base(x, y, pose):
    px, py, yaw = pose
    dx, dy = x - px, y - py
    return dx * math.cos(yaw) + dy * math.sin(yaw), -dx * math.sin(yaw) + dy * math.cos(yaw)


def rect_wall_dist(p, r):
    """Distance from point p to the outline of the rectangle r = (x0, y0, x1, y1)."""
    x0, y0, x1, y1 = r
    corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    return min(seg_dist(p, a, b) for a, b in zip(corners[:-1], corners[1:]))


def seg_dist(p, a, b):
    L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 or 1e-9
    t = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L2))
    return math.hypot(p[0] - a[0] - t * (b[0] - a[0]), p[1] - a[1] - t * (b[1] - a[1]))


class Recorder(Node):
    def __init__(self, truth, out):
        super().__init__("perception_eval")
        self.truth, self.out = truth, out
        self.cart = self.peds = self.scan = None
        self.stats = {"near": [0, 0], "far": [0, 0], "errors": [], "fp": 0, "det_real": 0, "frames": 0,
                      "ground_real": 0, "ground_fp": 0, "ground_person": 0}
        self.fp_log, self.pitch, self.roll = [], 0.0, 0.0
        self.min_clear, self.collisions, self.stop_time, self.status = math.inf, 0, 0.0, ""
        self.progress, self.saved, self.last_save, self.t, self.stopped = 0.0, 0, -100.0, 0.0, False
        self.near_now = False
        self.create_subscription(Odometry, "/ground_truth", self._cart, 20)
        self.create_subscription(PoseArray, "/sim/pedestrians", lambda m: setattr(self, "peds", m), 10)
        self.create_subscription(LaserScan, "/scan", lambda m: setattr(self, "scan", m), qos_profile_sensor_data)
        self.create_subscription(Detection3DArray, "/perception/obstacles", self._dets, 10)
        self.create_subscription(String, "/perception/safety", lambda m: setattr(self, "status", m.data), 10)
        self.create_subscription(Bool, "/perception/stop", lambda m: setattr(self, "stopped", m.data), 10)
        self.create_subscription(Float32, "/route_follower/progress", lambda m: setattr(self, "progress", m.data), 10)
        self.create_subscription(Image, "/perception/image_annotated", self._img, 2)

    def _cart(self, m):
        dt = 0.0
        t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
        if self.t:
            dt = max(0.0, t - self.t)
        self.t = t
        self.cart = (m.pose.pose.position.x, m.pose.pose.position.y, yaw_of(m.pose.pose.orientation))
        q = m.pose.pose.orientation
        self.pitch = math.asin(max(-1.0, min(1.0, 2 * (q.w * q.y - q.z * q.x))))
        self.roll = math.atan2(2 * (q.w * q.x + q.y * q.z), 1 - 2 * (q.x * q.x + q.y * q.y))
        if self.stopped:
            self.stop_time += dt
        if self.peds:
            for q in self.peds.poses:
                bx, by = to_base(q.position.x, q.position.y, self.cart)
                dx, dy = max(0.0, CART_X[0] - bx, bx - CART_X[1]), max(0.0, abs(by) - CART_HALF_W)
                clear = math.hypot(dx, dy) - PED_R
                self.min_clear = min(self.min_clear, clear)
                if clear < 0:
                    self.collisions += 1

    def _visible(self, bx, by):
        s = self.scan
        if s is None:
            return False
        lx, ly = bx - LIDAR_X, by
        b = math.atan2(ly, lx)
        i = round((b - s.angle_min) / s.angle_increment)
        if not 0 <= i < len(s.ranges):
            return False
        rng = math.hypot(lx, ly)
        window = [r for r in s.ranges[max(0, i - 3): i + 4] if r == r]
        return bool(window) and max(window) >= rng - 0.5

    def _dets(self, msg):
        if self.cart is None or self.peds is None:
            return
        self.stats["frames"] += 1
        dets = [(d.bbox.center.position.x, d.bbox.center.position.y) for d in msg.detections]
        label = {(d.bbox.center.position.x, d.bbox.center.position.y):
                 (d.results[0].hypothesis.class_id if d.results else "") for d in msg.detections}
        gts = [to_base(q.position.x, q.position.y, self.cart) for q in self.peds.poses]
        self.near_now = False
        for gx, gy in gts:
            r = math.hypot(gx - LIDAR_X, gy)
            if r < 0.4 or r > 8.0 or abs(math.atan2(gy, gx - LIDAR_X)) > FOV or not self._visible(gx, gy):
                continue
            band = "near" if r <= 3.0 else "far"
            best = min((math.dist((gx, gy), d) for d in dets), default=math.inf)
            self.stats[band][1] += 1
            if best <= 0.5:
                self.stats[band][0] += 1
                self.stats["errors"].append(best)
            if r <= 6.0:
                self.near_now = True
        # precision: does each detection within 8 m correspond to something real?
        for dx, dy in dets:
            if math.hypot(dx, dy) > 8.0:
                continue
            wx = self.cart[0] + dx * math.cos(self.cart[2]) - dy * math.sin(self.cart[2])
            wy = self.cart[1] + dx * math.sin(self.cart[2]) + dy * math.cos(self.cart[2])
            real = any(math.dist((dx, dy), g) <= 0.7 for g in gts)
            real = real or any(math.dist((wx, wy), (c["x"], c["y"])) <= c["radius"] + 0.6 for c in self.truth["clutter"])
            real = real or any(seg_dist((wx, wy), a, b) <= 1.0 for bl in self.truth["buildings"]
                               for a, b in zip(bl["pts"][:-1], bl["pts"][1:]))
            real = real or any(rect_wall_dist((wx, wy), r) <= 1.0     # walls behind a covered walkway, courtyard walls
                               for g in self.truth.get("ground_floor_walls", []) for r in g["rects"])
            real = real or any(seg_dist((wx, wy), a, b) <= 1.0          # free-standing and retaining walls
                               for w in self.truth.get("walls", []) for a, b in zip(w["line"][:-1], w["line"][1:]))
            ground = label[(dx, dy)] == "possible_ground"
            if ground:                       # the tracker's own label: tilted cart, track where the scan meets the ground
                self.stats["ground_real" if real else "ground_fp"] += 1
                self.stats["ground_person"] += any(math.dist((dx, dy), g) <= 0.7 for g in gts)   # the label's cost
            if real:
                self.stats["det_real"] += 1
            else:
                self.stats["fp"] += 1
                # where and when: to find out what the false tracks are (ground on a ramp? a curb? a tree?)
                self.fp_log.append({"t": round(self.t, 1), "progress": round(self.progress, 4),
                                    "base": [round(dx, 2), round(dy, 2)], "world": [round(wx, 1), round(wy, 1)],
                                    "pitch_deg": round(math.degrees(self.pitch), 2), "roll_deg": round(math.degrees(self.roll), 2)})

    def _img(self, m):
        if not self.near_now or self.saved >= 4 or self.t - self.last_save < 20.0:
            return
        from PIL import Image as PILImage
        PILImage.frombytes("RGB", (m.width, m.height), bytes(m.data)).save(self.out / f"camera_{self.saved}.png")
        self.saved += 1
        self.last_save = self.t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lighting", default="day")
    ap.add_argument("--sim-seconds", type=float, default=240)
    ap.add_argument("--wall-timeout", type=float, default=3600)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    out = Path(a.out or ROOT / f"runs/perception_{a.lighting}")
    out.mkdir(parents=True, exist_ok=True)
    truth = json.load(open(Path(get_package_share_directory("cart_gazebo")) / "campus" / "truth.json"))
    env = dict(os.environ, GZ_PARTITION=f"peval{os.getpid()}")
    launch = subprocess.Popen(["ros2", "launch", "cart_bringup", "campus.launch.py", f"lighting:={a.lighting}"],
                              env=env, stdout=open(out / "launch.log", "w"), stderr=subprocess.STDOUT,
                              preexec_fn=os.setsid)
    rclpy.init()
    rec = Recorder(truth, out)
    t0 = time.time()
    try:
        while time.time() - t0 < a.wall_timeout:
            rclpy.spin_once(rec, timeout_sec=0.05)
            if rec.t >= a.sim_seconds or rec.progress >= 0.995:
                break
    finally:
        os.killpg(os.getpgid(launch.pid), signal.SIGINT)
        time.sleep(5)
        try:
            os.killpg(os.getpgid(launch.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
    s = rec.stats
    rate = lambda k: round(s[k][0] / s[k][1], 3) if s[k][1] else None  # noqa: E731
    stops = int(rec.status.split("stops=")[-1]) if "stops=" in rec.status else None
    res = {
        "title": "SIMULATION ONLY - perception MVP on the PNW campus world",
        "lighting": a.lighting, "sim_seconds": round(rec.t, 1), "wall_seconds": round(time.time() - t0, 1),
        "route_progress": round(rec.progress, 3), "scored_scans": s["frames"],
        "pedestrian_recall_within_3m": rate("near"), "pedestrian_samples_within_3m": s["near"][1],
        "pedestrian_recall_3_to_8m": rate("far"), "pedestrian_samples_3_to_8m": s["far"][1],
        "median_position_error_m": round(statistics.median(s["errors"]), 3) if s["errors"] else None,
        "track_precision_within_8m": round(s["det_real"] / (s["det_real"] + s["fp"]), 3) if s["det_real"] + s["fp"] else None,
        "false_tracks_within_8m": s["fp"],
        "possible_ground_label": {
            "false_tracks_carrying_it": s["ground_fp"], "real_things_carrying_it": s["ground_real"],
            "of_those_people": s["ground_person"],
            "false_tracks_left_without_it": s["fp"] - s["ground_fp"],
            "precision_if_labelled_tracks_are_set_aside": (round((s["det_real"] - s["ground_real"]) / (s["det_real"] - s["ground_real"] + s["fp"] - s["ground_fp"]), 3)
                                                           if s["det_real"] - s["ground_real"] + s["fp"] - s["ground_fp"] else None)},
        "safety_stops": stops, "time_stopped_s": round(rec.stop_time, 1),
        "min_clearance_to_person_m": round(rec.min_clear, 2), "collision_samples": rec.collisions,
        "camera_frames_saved": rec.saved,
        "notes": ["ground truth from Gazebo; people are simplified shapes", "LiDAR is unaffected by lighting in sim",
                  "cart: params/cart.yaml (two driven wheels, two casters, D-013)"],
    }
    (out / "false_tracks.json").write_text(json.dumps(rec.fp_log) + "\n")
    (out / "metrics.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1), flush=True)
    os._exit(0)


if __name__ == "__main__":
    main()
