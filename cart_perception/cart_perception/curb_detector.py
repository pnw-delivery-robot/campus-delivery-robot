"""Curb and drop-off detection from the two downward-pitched VL53L1X sensors, each read as two zones.

    /tof/left, /tof/right  (LaserScan: the real driver sends [near, far]; the simulator sends a fan of rays)
        -> near and far zone readings -> two ground points -> slope ahead -> ok / rise / drop
A legal curb ramp (1:12) is "ok" in both directions; a curb falls away far more steeply. One range alone
cannot tell them apart (issue #16, docs/reports/2026-12-02-placement).
Close to an edge (under about 0.5 m) both points lie on the lower ground, which is flat: then the near point's height
tells, more than drop_height below the wheels is a drop.
Publishes
    /perception/curb         std_msgs/String  e.g. "left=ok right=drop left_slope=0.01 right_slope=0.48"; a side can
                                              also be "calibrating" or "silent"
    /perception/drop_left, /perception/drop_right
                             std_msgs/Bool    true while that side sees a drop. Sent for each reading of that sensor
                                              once it is calibrated, so a dead or never calibrated one goes quiet and
                                              the safety monitor stops
    /perception/drop_ahead   std_msgs/Bool    true while either side sees a drop or cannot tell
    /perception/curb_speed_limit  std_msgs/Float32  m/s: walking pace while the ground ahead slopes at all
                                                    (a ramp, or the first sign of an edge), otherwise no limit
"""
import math
import time
from collections import deque
from statistics import median

import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool, Float32, String

from cart_perception import core


class CurbDetector(Node):
    def __init__(self):
        super().__init__("curb_detector")
        self.declare_parameter("tof_z", 0.25)
        self.declare_parameter("tof_pitch", 0.4887)
        self.declare_parameter("zone_half", math.radians(7.5))
        self.declare_parameter("zone_offset", math.radians(6.0))
        self.declare_parameter("slope_limit", core.RAMP_SLOPE + 0.035)
        self.declare_parameter("caution_slope", 0.04)       # half a legal ramp: slow down from here
        self.declare_parameter("caution_speed", 0.5)
        self.declare_parameter("window", 3)
        self.declare_parameter("lone_losses", True)         # two answers lost with a good one between them are no drop (core.lone_losses); False: as until 30 Dec 2026
        self.declare_parameter("calibrate_samples", 30)
        self.declare_parameter("silent_after", 0.4)
        self.declare_parameter("drop_height", 0.08)         # core.tof_near_height: a legal ramp stays above it
        self.declare_parameter("start_height", 0.04)        # stricter while calibrating: that is done on flat ground
        self.declare_parameter("covered_range", 0.10)       # nothing real is this close; a 15 cm curb face reads 0.18
        self.declare_parameter("max_age", 0.3)              # an older measurement is no reading: a drop
        # Auto-zero: the first samples (cart standing on flat ground at start-up) set each sensor's flat-ground
        # slope, which absorbs mounting tolerance. Kept only if it is small; otherwise zero. Readings of lower ground
        # do not count: a cart switched on at an edge never finishes, stays silent, and has to be rolled back by hand.
        self.cal = {"left": [], "right": []}
        self.zero = {"left": 0.0, "right": 0.0}
        w = self.get_parameter("window").value
        self.buf = {"left": deque(maxlen=w), "right": deque(maxlen=w)}
        self.lost = {"left": deque(maxlen=5), "right": deque(maxlen=5)}     # did that reading come back without an answer?
        self.state = {"left": "calibrating", "right": "calibrating"}
        self.age = {"left": core.DataAge(), "right": core.DataAge()}
        self.seen = {}
        self.pub = self.create_publisher(String, "/perception/curb", 10)
        self.drop = self.create_publisher(Bool, "/perception/drop_ahead", 10)
        self.side_drop = {s: self.create_publisher(Bool, f"/perception/drop_{s}", 10) for s in ("left", "right")}
        self.limit = self.create_publisher(Float32, "/perception/curb_speed_limit", 10)
        for side in ("left", "right"):
            self.create_subscription(LaserScan, f"/tof/{side}", lambda m, s=side: self._tof(s, m),
                                     qos_profile_sensor_data)

    def _tof(self, side, m):
        g = lambda name: self.get_parameter(name).value  # noqa: E731
        late = self.age[side].update(m.header.stamp, self.get_clock().now().nanoseconds * 1e-9) > g("max_age")
        near, far = (math.inf, math.inf) if late else core.tof_zone_ranges(list(m.ranges), m.angle_min, m.angle_increment, g("zone_half"), g("zone_offset"))
        if min(near, far) < g("covered_range"):         # tape, mud or a hand on the sensor: it cannot see the ground
            near = far = math.inf
        slope = core.tof_slope(near, far, g("tof_z"), g("tof_pitch"), g("zone_offset"))
        self.seen[side] = time.monotonic()
        height = core.tof_near_height(near, g("tof_z"), g("tof_pitch"), g("zone_offset"), self.zero[side])
        n_cal = g("calibrate_samples")
        if len(self.cal[side]) < n_cal:
            if height < -g("start_height"):
                self.get_logger().warning(f"{side} ToF: ground {-height:.2f} m below the wheels, not calibrating here",
                                          throttle_duration_sec=5.0)
            elif slope is not None and math.isfinite(slope):
                self.cal[side].append(slope)
            if len(self.cal[side]) == n_cal:
                med = median(self.cal[side])
                if abs(med) < 0.05:                    # plausible flat ground: use it
                    self.zero[side] = med
                self.get_logger().info(f"{side} ToF flat-ground slope offset {self.zero[side]:+.3f}")
        else:
            # no far reading, or lower ground right ahead, sorts as the steepest drop
            self.buf[side].append(math.inf if slope is None or height < -g("drop_height") else slope)
            med = median(self.buf[side])
            self.state[side] = core.classify_slope(None if med == math.inf else med, self.zero[side], g("slope_limit"))
            low = math.isfinite(near) and height < -g("drop_height")
            self.lost[side].append(slope is None and not late and not low)     # a late reading or low ground is no chance loss
            if self.state[side] == "drop" and g("lone_losses") and core.lone_losses(
                    self.buf[side], self.lost[side], self.lost["right" if side == "left" else "left"], self.zero[side], g("slope_limit")):
                self.state[side] = "ok"
            self.side_drop[side].publish(Bool(data=self.state[side] == "drop"))
        self._report(g)

    def _report(self, g):
        """Both sides together, after a reading of either: one dead sensor does not silence the other."""
        silent = core.silent_inputs(self.seen, dict.fromkeys(("left", "right"), g("silent_after")), time.monotonic())
        state = {s: "silent" if s in silent else self.state[s] for s in ("left", "right")}
        msg = " ".join(f"{s}={state[s]}" for s in ("left", "right"))
        val = " ".join(f"{s}_slope={median(self.buf[s]):+.3f}" for s in ("left", "right") if self.buf[s])
        self.pub.publish(String(data=f"{msg} {val}".strip()))
        self.drop.publish(Bool(data=any(x in ("drop", "calibrating", "silent") for x in state.values())))
        steep = max((abs(median(self.buf[s]) - self.zero[s]) for s in ("left", "right") if self.buf[s]), default=0.0)
        self.limit.publish(Float32(data=g("caution_speed") if steep > g("caution_slope") else 99.0))


def main():
    rclpy.init()
    rclpy.spin(CurbDetector())
