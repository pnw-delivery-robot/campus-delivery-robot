"""Where the cart is on the campus map, as ROS topics. The thinking is in position.py; SIMULATION ONLY so far, see README.md.

In:  /odom            wheels and gyro (nav_msgs/Odometry)
     /imu             roll and pitch (sensor_msgs/Imu)
     /gps             the receiver's fix in metres on the campus map (geometry_msgs/PoseWithCovarianceStamped); x variance under 0.1: it claims centimetres
     /lidar3d/points  the 3D lidar, in its own frame (sensor_msgs/PointCloud2), stamped with the time of its last point
Out: map -> odom      on /tf
     /position/state  "sure", or "unsure: " and why; kept for whoever comes late. route_feed stands still while it isn't "sure"
     /position/pose   the same place with how sure it is
Nothing publishes /odom, /imu or /gps on the real cart yet.
"""
from __future__ import annotations

import math
import time
from collections import deque
from contextlib import suppress
from pathlib import Path

import numpy as np
import rclpy
from ament_index_python.packages import get_package_share_directory
from cart_perception.sweep3d import cloud_xyz, to_base
from geometry_msgs.msg import PoseWithCovarianceStamped, TransformStamped
from nav_msgs.msg import Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import Imu, PointCloud2
from std_msgs.msg import String
from tf2_msgs.msg import TFMessage

from cart_navigation.car_parks import CarParks
from cart_navigation.cloud_match import turned
from cart_navigation.position import HEADING, Position
from cart_navigation.saved_map import SavedMap
from cart_navigation.settings import POSITION_SWITCHES

LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
CLOUDS = 5                                             # turns of the lidar put together: one alone has holes
TURN = 0.18                                            # s for one turn of the L2, for a cloud without a time on each point
FIXED = 0.1                                            # m2: a smaller variance is a receiver that claims centimetres
STALE = 0.5                                            # s: a cloud or a gap in /odom beyond this is no use


def seconds(stamp) -> float:
    return stamp.sec + stamp.nanosec * 1e-9


def roll_pitch(q) -> tuple[float, float] | None:
    if not .9 < q.w**2 + q.x**2 + q.y**2 + q.z**2 < 1.1:
        return None                                    # nonsense, NaN too
    return (math.atan2(2 * (q.w * q.x + q.y * q.z), 1 - 2 * (q.x**2 + q.y**2)), math.asin(max(-1, min(1, 2 * (q.w * q.y - q.z * q.x)))))


def heading(q) -> float:
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y**2 + q.z**2))


class CartPosition(Node):
    def __init__(self):
        super().__init__("cart_position")
        saved = self.declare_parameter("map", "").value                    # a .npz with `points`, (N, 3) in campus metres
        start = self.declare_parameter("start", [0.0, 0.0, 0.0]).value     # x, y, heading, within 0.3 m and 4 degrees
        antenna_x = self.declare_parameter("antenna_x", 0.0).value
        self.mount = list(self.declare_parameter("mount", [0.0, 0.0, 0.8, 0.0, 1.8326, 0.0]).value)
        cars_out, witnesses = (bool(self.declare_parameter(name, on).value) for name, on in POSITION_SWITCHES.items())
        car_parks = CarParks.read(Path(get_package_share_directory("cart_navigation"), "config", "car_parks.json")) if cars_out else None
        with np.load(saved) as f:
            self.position = Position(SavedMap(f["points"], car_parks), start, (.3, .3, math.radians(4)), antenna_x, self.mount[:3], witnesses)
        self.get_logger().info(f"parked cars left out: {cars_out}; GPS, wheels and surroundings as witnesses: {witnesses}")
        self.odom: deque[tuple[float, float, float, float]] = deque(maxlen=80)               # (when, x, y, heading)
        self.roll_pitch, self.clouds = (0.0, 0.0), []
        self.word, self.count, self.took = "", 0, deque(maxlen=200)
        self.tf = self.create_publisher(TFMessage, "/tf", 20)
        self.state = self.create_publisher(String, "/position/state", LATCHED)
        self.pose = self.create_publisher(PoseWithCovarianceStamped, "/position/pose", 10)
        self.create_subscription(Odometry, "/odom", self._odom, 20)
        self.create_subscription(Imu, "/imu", self._imu, qos_profile_sensor_data)
        self.create_subscription(PoseWithCovarianceStamped, "/gps", self._gps, 10)
        self.create_subscription(PointCloud2, "/lidar3d/points", self._cloud, qos_profile_sensor_data)

    # ---- what comes in
    def _imu(self, m):
        self.roll_pitch = roll_pitch(m.orientation) or self.roll_pitch

    def _odom(self, m):
        t, p = seconds(m.header.stamp), m.pose.pose
        x, y, th = p.position.x, p.position.y, heading(p.orientation)
        if not np.isfinite([x, y, th]).all():
            return
        if self.odom:
            t0, x0, y0, th0 = self.odom[-1]
            dt = t - t0
            if -STALE < dt <= 0:
                return                                 # the same message again, or an older one
            if not 0 < dt < STALE:
                self.odom.clear()
                self.clouds = []
                self.odom.append((t, x, y, th))
                self.position.blind(min(abs(dt), 60.0))
                return
            th = th0 + turned(th - th0)
            middle, dx, dy = (th0 + th) / 2, x - x0, y - y0
            self.position.move(dt, dx * math.cos(middle) + dy * math.sin(middle), -dx * math.sin(middle) + dy * math.cos(middle), th - th0)
        self.odom.append((t, x, y, th))
        self._tell(m.header.stamp)

    def _odom_at(self, t):
        """x, y, heading of /odom at time t, straight between two messages; along the last axis"""
        o = np.array(self.odom)
        return np.stack([np.interp(t, o[:, 0], o[:, i]) for i in (1, 2, 3)], -1)

    def _gps(self, m):
        if not self.odom:
            return
        then, now, p = self._odom_at(seconds(m.header.stamp)), np.array(self.odom[-1][1:]), m.pose.pose.position
        d, turn = now[:2] - then[:2], self.position.x[HEADING] - now[2]
        c, s = math.cos(turn), math.sin(turn)          # driven since the fix, in the map's directions
        self.position.gps([p.x + c * d[0] - s * d[1], p.y + s * d[0] + c * d[1]], m.pose.covariance[0] < FIXED)

    def _points(self, m):
        """The cloud's good points in base_link and the time of each, or None when the message is no cloud."""
        n, at = m.width * m.height, {f.name: f.offset for f in m.fields}
        if len(self.odom) < 5 or n < 100 or not {"x", "y", "z"} <= at.keys() or len(m.data) != n * m.point_step:
            return None
        data, stamp = bytes(m.data), seconds(m.header.stamp)
        p = cloud_xyz(data, m.point_step, (at["x"], at["y"], at["z"]), n)
        when = at.get("t", at.get("time"))
        t = stamp + (np.linspace(-TURN, 0, n) if when is None else cloud_xyz(data, m.point_step, (when, when, when), n)[:, 0])
        good = np.isfinite(p).all(1) & np.isfinite(t)
        if good.sum() < 100 or abs(stamp - self.odom[-1][0]) > STALE:
            return None                                # too late, or a clock of its own: no use, and the state says so before long
        return to_base(p[good], self.mount), t[good]

    def _cloud(self, m):
        points = self._points(m)
        if points is None:
            return
        self.clouds.append((points[0], self._odom_at(points[1])))
        if len(self.clouds) < CLOUDS:
            return
        began, now, moved = time.perf_counter(), np.array(self.odom[-1][1:]), []
        for p, o in self.clouds:                       # every point to where the cart is now
            c, s = np.cos(o[:, 2]), np.sin(o[:, 2])
            x, y = c * p[:, 0] - s * p[:, 1] + o[:, 0] - now[0], s * p[:, 0] + c * p[:, 1] + o[:, 1] - now[1]
            c, s = math.cos(now[2]), math.sin(now[2])
            moved.append(np.c_[c * x + s * y, -s * x + c * y, p[:, 2]])
        self.clouds = []
        self.position.cloud(np.vstack(moved), *self.roll_pitch)
        self.took.append((time.perf_counter() - began) * 1e3)

    # ---- what goes out
    def _tell(self, stamp):
        x, y, th = (float(v) for v in self.position.x[:3])
        _, ox, oy, oth = self.odom[-1]
        turn = th - oth
        c, s = math.cos(turn), math.sin(turn)
        t = TransformStamped()
        t.header.stamp, t.header.frame_id, t.child_frame_id = stamp, "map", "odom"
        t.transform.translation.x, t.transform.translation.y = x - c * ox + s * oy, y - s * ox - c * oy
        t.transform.rotation.z, t.transform.rotation.w = math.sin(turn / 2), math.cos(turn / 2)
        self.tf.publish(TFMessage(transforms=[t]))
        p = PoseWithCovarianceStamped()
        p.header.stamp, p.header.frame_id = stamp, "map"
        p.pose.pose.position.x, p.pose.pose.position.y = x, y
        p.pose.pose.orientation.z, p.pose.pose.orientation.w = math.sin(th / 2), math.cos(th / 2)
        cov = np.zeros((6, 6))
        cov[:2, :2], cov[5, 5] = self.position.cov[:2, :2], self.position.cov[HEADING, HEADING]
        p.pose.covariance = cov.ravel().tolist()
        self.pose.publish(p)
        self._say(self.position.state())

    def _say(self, word):
        f, self.count = self.position, self.count + 1
        if word != self.word or self.count % 5 == 0:   # again and again, so that route_feed can tell a dead program from a quiet one
            self.state.publish(String(data=word))
        if word != self.word or word != "sure" and self.count % 250 == 0:
            gps = f"{np.round(f.gps_off[1], 2)} m off, {f.t - f.gps_off[0]:.1f} s ago" if f.gps_off else "never"
            self.get_logger().info(f"{word}. Spread {f.sigma():.2f} m and {math.degrees(math.sqrt(f.cov[HEADING, HEADING])):.1f} deg; {f.fit:.0%} of "
                                   f"{f.upright} upright points fit; GPS {gps}, {f.gps_agreed} agreed; slowest cloud {max(self.took, default=0):.0f} ms")
        self.word = word
        for note in f.notes:
            self.get_logger().info(str(note))
        f.notes = []


def main():
    rclpy.init()
    with suppress(KeyboardInterrupt, ExternalShutdownException):      # the launch file ends it this way
        rclpy.spin(CartPosition())


if __name__ == "__main__":
    main()
