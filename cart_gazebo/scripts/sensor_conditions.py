#!/usr/bin/env python3
"""SIMULATION ONLY: turn Gazebo's ideal position sensors into something closer to what the cart's own
sensors would report, so the position estimate is not flattered.

    /gps/fix (an RTK fix everywhere)  ->  /sensed/gps/fix   no fix under a roof, a delay before the fix comes
                                                             back, optionally a worse fix beside buildings
    /odom    (Gazebo's wheel odometry) ->  /sensed/odom      wheel-size and track-width error, noise
    /imu                               ->  /sensed/imu       turn rate only (bias, noise); no compass

Every number here is an ASSUMPTION, not a measurement of our parts: none of them is bought. They are
parameters so that a test can ask "what if the GPS is this bad".

gps modes:
  rtk       RTK fix (1.4 cm, the simulator's ideal fix) under open sky; nothing under a roof; `reacquire_s`
            without a fix after coming out from under one
  float     as rtk, but within `near_building_m` of a building the fix wanders (`float_sigma_m`)
  plain     no corrections anywhere: the fix wanders by `plain_sigma_m`
  none      no GPS at all
`outage_from_s` / `outage_for_s` take the fix away for a stretch of time in any mode.
"""
import json
import math
import random

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu, NavSatFix, NavSatStatus
from std_msgs.msg import String


def inside(x, y, poly):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def edge_distance(x, y, poly):
    best = math.inf
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        L2 = (x1 - x0) ** 2 + (y1 - y0) ** 2 or 1e-9
        t = max(0.0, min(1.0, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / L2))
        best = min(best, math.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)))
    return best


class Wander:
    """A slowly changing 2D error (first-order Gauss-Markov): what an uncorrected or float fix does."""

    def __init__(self, rng, tau):
        self.rng, self.tau, self.v = rng, tau, None

    def step(self, dt, sigma):
        if self.v is None:
            self.v = [self.rng.gauss(0, 1), self.rng.gauss(0, 1)]
        a = math.exp(-dt / self.tau)
        self.v = [a * v + math.sqrt(1 - a * a) * self.rng.gauss(0, 1) for v in self.v]
        return self.v[0] * sigma, self.v[1] * sigma


class SensorConditions(Node):
    def __init__(self):
        super().__init__("sensor_conditions")
        d = self.declare_parameter
        d("truth", "")                 # truth.json of the campus world: roofs and building outlines
        d("gps", "rtk")
        d("antenna_x", -0.46)          # antenna position on the cart, to know what is above it
        d("reacquire_s", 10.0)         # time to get the RTK fix back after a roof (data sheet: converges in under 10 s)
        d("near_building_m", 8.0)
        d("float_sigma_m", 0.4)
        d("plain_sigma_m", 1.27)       # 1.5 m CEP (ZED-F9P data sheet, no corrections) is 1.27 m per axis
        d("wander_tau_s", 30.0)
        d("outage_from_s", -1.0)
        d("outage_for_s", 0.0)
        d("wheel_scale_error", 0.02)   # the wheels report 2 % more distance than was driven (tyre size, pressure)
        d("turn_scale_error", 0.02)    # and 2 % more turning (track width, where the tyres touch)
        d("wheel_noise", 0.01)         # m/s
        d("gyro_bias_dps", 0.0083)     # 0.5 deg/min: the heading drift SparkFun lists for the BNO08x without its compass
        d("gyro_noise_dps", 0.1)
        d("seed", 1)
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        self.g = g
        self.rng = random.Random(g("seed"))
        self.roofs, self.buildings = [], []
        if g("truth"):
            t = json.load(open(g("truth")))
            self.roofs = [r["pts"] for r in t.get("roofed_areas", [])]
            self.buildings = [b["pts"] for b in t.get("buildings", [])]
        self.truth = None              # x, y, yaw of the real cart: only to know what is above the antenna
        self.now = 0.0
        self.sky_since, self.covered = None, False
        self.wander = Wander(self.rng, g("wander_tau_s"))
        self.last_fix_t = None
        self.pose = [0.0, 0.0, 0.0]    # the wheels-only track
        self.last_odom_t = None
        self.state = ""
        self.pub_fix = self.create_publisher(NavSatFix, "/sensed/gps/fix", 10)
        self.pub_odom = self.create_publisher(Odometry, "/sensed/odom", 20)
        self.pub_imu = self.create_publisher(Imu, "/sensed/imu", 50)
        self.pub_state = self.create_publisher(String, "/sensed/gps/state", 10)
        self.create_subscription(Odometry, "/ground_truth", self._truth, 10)
        self.create_subscription(NavSatFix, "/gps/fix", self._fix, qos_profile_sensor_data)
        self.create_subscription(Odometry, "/odom", self._odom, 20)
        self.create_subscription(Imu, "/imu", self._imu, qos_profile_sensor_data)

    def _truth(self, m):
        q = m.pose.pose.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        self.truth = (m.pose.pose.position.x, m.pose.pose.position.y, yaw)

    # ---- GPS ---------------------------------------------------------------------------------
    def _gps_state(self, t):
        """'none', 'rtk', 'float' or 'plain' for the antenna's place and the time."""
        mode = self.g("gps")
        if mode == "none" or self.truth is None:
            return "none"
        x, y, yaw = self.truth
        ax, ay = x + self.g("antenna_x") * math.cos(yaw), y + self.g("antenna_x") * math.sin(yaw)
        if any(inside(ax, ay, r) for r in self.roofs) or any(inside(ax, ay, b) for b in self.buildings):
            self.covered, self.sky_since = True, None
            return "none"
        if self.sky_since is None:     # a cart that starts under open sky is taken to have its fix already
            self.sky_since = t if self.covered else -math.inf
        if 0 <= self.g("outage_from_s") <= t < self.g("outage_from_s") + self.g("outage_for_s"):
            return "none"
        if mode == "plain":
            return "plain"
        if t - self.sky_since < self.g("reacquire_s"):
            return "none"
        if mode == "float" and any(edge_distance(ax, ay, b) < self.g("near_building_m") for b in self.buildings):
            return "float"
        return "rtk"

    def _fix(self, m):
        t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
        dt = 0.2 if self.last_fix_t is None else max(1e-3, t - self.last_fix_t)
        state = self._gps_state(t)
        self.last_fix_t = t
        self.state = state
        self.pub_state.publish(String(data=state))
        out = NavSatFix()
        out.header = m.header
        out.header.frame_id = "gnss_link"
        out.status.service = NavSatStatus.SERVICE_GPS
        if state == "none":
            out.status.status = NavSatStatus.STATUS_NO_FIX
            out.latitude = out.longitude = out.altitude = math.nan
            out.position_covariance_type = NavSatFix.COVARIANCE_TYPE_UNKNOWN
            self.pub_fix.publish(out)
            return
        sigma = {"rtk": 0.014, "float": self.g("float_sigma_m"), "plain": self.g("plain_sigma_m")}[state]
        ex, ey = (0.0, 0.0) if state == "rtk" else self.wander.step(dt, sigma)
        out.status.status = {"rtk": NavSatStatus.STATUS_GBAS_FIX, "float": NavSatStatus.STATUS_SBAS_FIX,
                             "plain": NavSatStatus.STATUS_FIX}[state]
        out.latitude = m.latitude + ey / 111132.0
        out.longitude = m.longitude + ex / (111320.0 * math.cos(math.radians(m.latitude)))
        out.altitude = m.altitude
        # the receiver reports how good it thinks the fix is; here it is told the truth about that
        out.position_covariance = [sigma ** 2, 0.0, 0.0, 0.0, sigma ** 2, 0.0, 0.0, 0.0, (2 * sigma) ** 2]
        out.position_covariance_type = NavSatFix.COVARIANCE_TYPE_DIAGONAL_KNOWN
        self.pub_fix.publish(out)

    # ---- wheels ------------------------------------------------------------------------------
    def _odom(self, m):
        t = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
        v = m.twist.twist.linear.x * (1 + self.g("wheel_scale_error")) + self.rng.gauss(0, self.g("wheel_noise"))
        w = m.twist.twist.angular.z * (1 + self.g("turn_scale_error")) + self.rng.gauss(0, self.g("wheel_noise") * 2)
        if self.last_odom_t is not None:
            dt = max(0.0, min(0.5, t - self.last_odom_t))
            self.pose[2] += w * dt
            self.pose[0] += v * math.cos(self.pose[2]) * dt
            self.pose[1] += v * math.sin(self.pose[2]) * dt
        self.last_odom_t = t
        out = Odometry()
        out.header.stamp = m.header.stamp
        out.header.frame_id, out.child_frame_id = "odom", "base_link"
        out.pose.pose.position.x, out.pose.pose.position.y = self.pose[0], self.pose[1]
        out.pose.pose.orientation.z, out.pose.pose.orientation.w = math.sin(self.pose[2] / 2), math.cos(self.pose[2] / 2)
        out.twist.twist.linear.x, out.twist.twist.angular.z = v, w
        pc, tc = [0.0] * 36, [0.0] * 36
        for i in range(6):
            pc[i * 7], tc[i * 7] = 1e3, 1e3       # the pose is a running sum: nothing should fuse it
        tc[0], tc[7], tc[35] = 0.05 ** 2, 0.02 ** 2, 0.1 ** 2      # forward speed, sideways speed (none), turn rate
        out.pose.covariance, out.twist.covariance = pc, tc
        self.pub_odom.publish(out)

    # ---- IMU ---------------------------------------------------------------------------------
    def _imu(self, m):
        out = Imu()
        out.header = m.header
        out.header.frame_id = "imu_link"
        out.orientation_covariance[0] = -1.0       # no heading: Gazebo's is relative to the start, a compass beside
        out.angular_velocity = m.angular_velocity  # motors and steel is not to be trusted
        out.angular_velocity.z += math.radians(self.g("gyro_bias_dps") + self.rng.gauss(0, self.g("gyro_noise_dps")))
        s = math.radians(0.3) ** 2
        out.angular_velocity_covariance = [s, 0.0, 0.0, 0.0, s, 0.0, 0.0, 0.0, s]
        out.linear_acceleration = m.linear_acceleration
        out.linear_acceleration_covariance = [0.1, 0.0, 0.0, 0.0, 0.1, 0.0, 0.0, 0.0, 0.1]
        self.pub_imu.publish(out)


def main():
    rclpy.init()
    rclpy.spin(SensorConditions())


if __name__ == "__main__":
    main()
