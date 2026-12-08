#!/usr/bin/env python3
"""Drive the SULB -> Calumet Hall route with pure pursuit. A stand-in for Nav2's path follower.

Where the cart is comes from `pose_topic`: /odometry/global, the cart's own estimate from wheels, gyro and GPS
(cart_bringup localization.launch.py), or /ground_truth, the simulator's true position (simulation only).
The cart stops when the estimate is older than `pose_timeout` seconds or less sure than `max_position_std`
metres: an estimate that has drifted would steer it off the walkway without anything noticing.

The target is the point `lookahead` metres further along the route than the cart's projection onto
it (the projection never moves backwards). Publishes /cmd_vel_auto (the command mux passes it to /cmd_vel_in unless a person is driving; the safety monitor turns that into
/cmd_vel), /route_follower/progress (0..1) and /route_follower/state ("driving", "arrived", "no position",
"position too uncertain").
"""
import json
import math

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from std_msgs.msg import Float32, String


class RouteFollower(Node):
    def __init__(self):
        super().__init__("route_follower")
        self.declare_parameter("route", "")
        self.declare_parameter("speed", 0.9)
        self.declare_parameter("lookahead", 1.5)
        self.declare_parameter("output", "/cmd_vel_auto")
        self.declare_parameter("pose_topic", "/ground_truth")
        self.declare_parameter("pose_timeout", 0.5)
        self.declare_parameter("max_position_std", 0.75)
        self.wps = json.load(open(self.get_parameter("route").value))["waypoints"]
        self.cum = [0.0]
        for a, b in zip(self.wps[:-1], self.wps[1:]):
            self.cum.append(self.cum[-1] + math.dist(a, b))
        self.s, self.pose, self.pose_t, self.std = None, None, None, 0.0
        self.pub = self.create_publisher(Twist, self.get_parameter("output").value, 10)
        self.prog = self.create_publisher(Float32, "/route_follower/progress", 10)
        self.state = self.create_publisher(String, "/route_follower/state", 10)
        self.create_subscription(Odometry, self.get_parameter("pose_topic").value, self._odom, 10)
        self.create_timer(0.05, self._tick)

    def _odom(self, m):
        q = m.pose.pose.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        self.pose = (m.pose.pose.position.x, m.pose.pose.position.y, yaw)
        self.pose_t = self.get_clock().now()
        c = m.pose.covariance          # x and y variance; the simulator's true position carries zeros
        self.std = math.sqrt(max(c[0], c[7], 0.0))

    def _project(self, x, y):
        best = (math.inf, 0.0)
        for i, (a, b) in enumerate(zip(self.wps[:-1], self.wps[1:])):
            L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 or 1e-9
            t = max(0.0, min(1.0, ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / L2))
            d = math.hypot(x - a[0] - t * (b[0] - a[0]), y - a[1] - t * (b[1] - a[1]))
            s = self.cum[i] + t * math.sqrt(L2)
            if self.s is not None and (s < self.s - 0.5 or s > self.s + 5.0):
                continue  # stay on the stretch of route we are on
            best = min(best, (d, s))
        return best[1] if best[0] < math.inf else self.s

    def _point(self, s):
        s = max(0.0, min(self.cum[-1], s))
        for i in range(len(self.wps) - 1):
            if self.cum[i + 1] >= s:
                a, b = self.wps[i], self.wps[i + 1]
                L = self.cum[i + 1] - self.cum[i] or 1e-9
                f = (s - self.cum[i]) / L
                return a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])
        return tuple(self.wps[-1])

    def _tick(self):
        if self.pose is None:
            return
        age = (self.get_clock().now() - self.pose_t).nanoseconds * 1e-9
        if age > self.get_parameter("pose_timeout").value:
            return self._stop("no position")
        if self.std > self.get_parameter("max_position_std").value:
            return self._stop("position too uncertain")
        x, y, yaw = self.pose
        s = self._project(x, y)
        self.s = s if self.s is None else max(self.s, s)
        self.prog.publish(Float32(data=float(self.s / self.cum[-1])))
        cmd = Twist()
        arrived = self.cum[-1] - self.s <= 0.8
        if not arrived:
            tx, ty = self._point(self.s + self.get_parameter("lookahead").value)
            err = math.atan2(ty - y, tx - x) - yaw
            err = math.atan2(math.sin(err), math.cos(err))
            v = self.get_parameter("speed").value
            cmd.linear.x = v * max(0.0, math.cos(err)) if abs(err) < 1.0 else 0.0
            cmd.angular.z = max(-1.5, min(1.5, 2.0 * err))
        self.pub.publish(cmd)
        self.state.publish(String(data="arrived" if arrived else "driving"))

    def _stop(self, why):
        self.pub.publish(Twist())
        self.state.publish(String(data=why))


def main():
    rclpy.init()
    rclpy.spin(RouteFollower())


if __name__ == "__main__":
    main()
