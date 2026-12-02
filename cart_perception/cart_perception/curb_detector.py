"""Curb and drop-off detection from the two downward-pitched TF-Luna sensors.

    /tof/left, /tof/right (LaserScan, 1 beam) -> rolling median -> ok / rise / drop
Publishes
    /perception/curb         std_msgs/String  e.g. "left=ok right=drop" (+ ranges)
    /perception/drop_ahead   std_msgs/Bool    true while either side sees a drop (the safety monitor stops)
"""
import math
from collections import deque
from statistics import median

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool, String

from cart_perception import core


class CurbDetector(Node):
    def __init__(self):
        super().__init__("curb_detector")
        self.declare_parameter("tof_z", 0.2)
        self.declare_parameter("tof_pitch", 0.5236)
        self.declare_parameter("threshold", 0.045)
        self.declare_parameter("window", 7)
        self.declare_parameter("calibrate_samples", 60)
        z, pitch = self.get_parameter("tof_z").value, self.get_parameter("tof_pitch").value
        self.geometric = core.tof_expected_range(z, pitch)
        # Auto-zero: the first samples (cart standing on flat ground at start-up) set each sensor's flat-ground
        # range, which absorbs mounting tolerance and how low the cart sits. Falls back to geometry.
        self.cal = {"left": [], "right": []}
        self.expected_side = {"left": self.geometric, "right": self.geometric}
        self.expected = self.geometric
        w = self.get_parameter("window").value
        self.buf = {"left": deque(maxlen=w), "right": deque(maxlen=w)}
        self.state = {"left": "ok", "right": "ok"}
        self.pub = self.create_publisher(String, "/perception/curb", 10)
        self.drop = self.create_publisher(Bool, "/perception/drop_ahead", 10)
        for side in ("left", "right"):
            self.create_subscription(LaserScan, f"/tof/{side}", lambda m, s=side: self._tof(s, m),
                                     qos_profile_sensor_data)

    def _tof(self, side, m):
        r = m.ranges[0] if m.ranges else math.inf
        r = r if r == r else math.inf
        n_cal = self.get_parameter("calibrate_samples").value
        if len(self.cal[side]) < n_cal:
            if math.isfinite(r):
                self.cal[side].append(r)
            if len(self.cal[side]) == n_cal:
                med = median(self.cal[side])
                if abs(med - self.geometric) < 0.06:   # plausible flat ground: use it
                    self.expected_side[side] = med
                self.get_logger().info(f"{side} ToF flat-ground range {self.expected_side[side]:.3f} m "
                                       f"(geometry {self.geometric:.3f} m)")
            return
        self.buf[side].append(r)
        med = median(self.buf[side])
        self.state[side] = core.classify_tof(med, self.expected_side[side], self.get_parameter("threshold").value)
        if side == "right":  # publish once per pair
            msg = " ".join(f"{s}={self.state[s]}" for s in ("left", "right"))
            rng = " ".join(f"{s}_m={median(self.buf[s]):.3f}" for s in ("left", "right") if self.buf[s])
            exp = " ".join(f"{s}_expected_m={self.expected_side[s]:.3f}" for s in ("left", "right"))
            self.pub.publish(String(data=f"{msg} {rng} {exp}"))
            self.drop.publish(Bool(data="drop" in self.state.values()))


def main():
    rclpy.init()
    rclpy.spin(CurbDetector())
