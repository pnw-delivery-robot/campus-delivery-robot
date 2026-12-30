"""The simulated cart as the programs see it: the topics its drivers would publish, and the ones the exam listens to. SIMULATION ONLY.

Topics, frames and rates are those in cart_navigation/README.md and cart_perception/README.md. Stamps are this computer's clock.
"""
from __future__ import annotations

import array
import math
import time

import numpy as np
from geometry_msgs.msg import PoseStamped, PoseWithCovarianceStamped, TransformStamped, Twist
from nav_msgs.msg import OccupancyGrid, Odometry, Path
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from scipy.spatial import cKDTree
from sensor_msgs.msg import Imu, LaserScan, PointCloud2, PointField
from std_msgs.msg import Bool, Empty, String
from tf2_msgs.msg import TFMessage

from campus import Campus, Line

LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
CELL, WIDER = 0.05, 0.10                               # m: cells of the walk map; /walk_map_wide is so much wider on each side
DRIVER_TIMEOUT = 0.5                                   # s without a command after which a motor driver stops the wheels by itself


def quaternion(roll: float, pitch: float, yaw: float) -> tuple[float, float, float, float]:
    """x, y, z, w"""
    cr, sr, cp, sp, cy, sy = (f(a / 2) for a in (roll, pitch, yaw) for f in (math.cos, math.sin))
    return sr * cp * cy - cr * sp * sy, cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy, cr * cp * cy + sr * sp * sy


class CartNode(Node):
    def __init__(self):
        super().__init__("simulated_cart")
        make, sensor = self.create_publisher, qos_profile_sensor_data
        self.tf, self.odom, self.imu = make(TFMessage, "/tf", 20), make(Odometry, "/odom", 20), make(Imu, "/imu", sensor)
        self.gps, self.cloud = make(PoseWithCovarianceStamped, "/gps", 10), make(PointCloud2, "/lidar3d/points", sensor)
        self.scan, self.tof = make(LaserScan, "/scan", sensor), [make(LaserScan, f"/tof/{side}", sensor) for side in ("left", "right")]
        self.maps = [make(OccupancyGrid, name, LATCHED) for name in ("/walk_map", "/walk_map_wide")]
        self.route, self.start = make(Path, "/route", LATCHED), make(Empty, "/drive/resume", 10)
        self.asked, self.asked_at = (0.0, 0.0), -math.inf
        self.words = {"mission": "", "position": "", "safety": ""}
        self.locked, self.believed = True, None
        self.create_subscription(Twist, "/cmd_vel", self._asked, 10)
        self.create_subscription(String, "/mission/state", lambda m: self._word("mission", m), LATCHED)
        self.create_subscription(String, "/position/state", lambda m: self._word("position", m), LATCHED)
        self.create_subscription(String, "/perception/safety", lambda m: self._word("safety", m), 10)
        self.create_subscription(Bool, "/drive/auto_locked", lambda m: setattr(self, "locked", m.data), 10)
        self.create_subscription(PoseWithCovarianceStamped, "/position/pose", self._pose, 10)

    def strangers(self) -> list[str]:
        """Topics of the cart's own hardware on which somebody else speaks too: another drive is on this ROS domain"""
        return [p.topic_name for p in (self.odom, self.gps, self.cloud, self.route) if self.count_publishers(p.topic_name) > 1]

    # ---- what the programs say
    def _asked(self, m: Twist) -> None:
        self.asked, self.asked_at = (m.linear.x, m.angular.z), time.monotonic()

    def _word(self, name: str, m: String) -> None:
        self.words[name] = m.data

    def _pose(self, m: PoseWithCovarianceStamped) -> None:
        self.believed = (m.pose.pose.position.x, m.pose.pose.position.y)

    def command(self) -> tuple[float, float]:
        v, w = self.asked if time.monotonic() - self.asked_at < DRIVER_TIMEOUT else (0.0, 0.0)
        return (v, w) if math.isfinite(v) and math.isfinite(w) else (0.0, 0.0)

    # ---- what the sensors say
    def _stamped(self, m, frame: str):
        m.header.stamp, m.header.frame_id = self.get_clock().now().to_msg(), frame
        return m

    def say_odom(self, place: list[float], v: float, w: float) -> None:
        x, y, th = place
        o = self._stamped(Odometry(), "odom")
        o.child_frame_id = "base_link"
        o.pose.pose.position.x, o.pose.pose.position.y = x, y
        o.pose.pose.orientation.z, o.pose.pose.orientation.w = math.sin(th / 2), math.cos(th / 2)
        o.twist.twist.linear.x, o.twist.twist.angular.z = v, w
        self.odom.publish(o)
        t = TransformStamped(header=o.header, child_frame_id="base_link")
        t.transform.translation.x, t.transform.translation.y, t.transform.rotation = x, y, o.pose.pose.orientation
        self.tf.publish(TFMessage(transforms=[t]))

    def say_level(self, roll: float, pitch: float) -> None:
        m, q = self._stamped(Imu(), "imu"), quaternion(roll, pitch, 0.0)
        m.orientation.x, m.orientation.y, m.orientation.z, m.orientation.w = q
        self.imu.publish(m)

    def say_gps(self, fix: tuple[np.ndarray, float]) -> None:
        m = self._stamped(PoseWithCovarianceStamped(), "map")
        m.pose.pose.position.x, m.pose.pose.position.y = float(fix[0][0]), float(fix[0][1])
        m.pose.covariance[0] = m.pose.covariance[7] = fix[1]
        self.gps.publish(m)

    def say_cloud(self, parts: list[np.ndarray], apart: float) -> None:
        """parts: the quarters of a turn, `apart` seconds between them; the stamp is that of the last one"""
        p = np.vstack([np.c_[q, np.full(len(q), (i + 1 - len(parts)) * apart)] for i, q in enumerate(parts)]).astype("<f4")
        m = self._stamped(PointCloud2(), "lidar3d")
        m.height, m.width, m.point_step, m.row_step, m.is_dense = 1, len(p), 16, 16 * len(p), True
        m.fields = [PointField(name=name, offset=4 * i, datatype=PointField.FLOAT32, count=1) for i, name in enumerate("xyzt")]
        m.data = array.array("B", p.tobytes())
        self.cloud.publish(m)

    def say_scan(self, ranges: np.ndarray, step: float) -> None:
        m = self._stamped(LaserScan(), "lidar")
        m.angle_min, m.angle_max, m.angle_increment = -math.pi, -math.pi + step * (len(ranges) - 1), step
        m.range_min, m.range_max, m.ranges = .05, 12.0, array.array("f", ranges.astype("<f4").tobytes())
        self.scan.publish(m)

    def say_tof(self, ranges: list[float], side: int) -> None:
        m = self._stamped(LaserScan(), "tof")
        m.ranges = ranges
        self.tof[side].publish(m)

    # ---- once: the walk and the route
    def say_walk(self, campus: Campus, off: float) -> None:
        """The walkway as a map: free within half a width of the route line, less where a kerb is nearer. off: how far the map lies beside the walk"""
        line, along = campus.line, np.arange(-3.0, campus.line.length + 3.0, .05)
        p, half = np.array([line.at(s, off)[:2] for s in along]), np.array([campus.flush(s) for s in along])
        low = p.min(0) - 4
        nx, ny = np.ceil((p.max(0) + 4 - low) / CELL).astype(int)
        x, y = np.meshgrid(low[0] + (np.arange(nx) + .5) * CELL, low[1] + (np.arange(ny) + .5) * CELL)
        far, k = cKDTree(p).query(np.c_[x.ravel(), y.ravel()], distance_upper_bound=3.0)
        half = np.r_[half, 0.0][k]                      # one more: what cKDTree answers for cells too far away
        for pub, wider in zip(self.maps, (0.0, WIDER)):
            m = self._stamped(OccupancyGrid(), "map")
            m.info.resolution, m.info.width, m.info.height = CELL, int(nx), int(ny)
            m.info.origin.position.x, m.info.origin.position.y, m.info.origin.orientation.w = float(low[0]), float(low[1]), 1.0
            m.data = array.array("b", np.where(far > half + wider, 100, 0).astype(np.int8).tobytes())
            pub.publish(m)

    def say_route(self, line: Line, from_m: float, to_m: float, off: float) -> None:
        r = self._stamped(Path(), "map")
        for s in np.r_[np.arange(from_m, to_m - .25, .5), to_m]:
            q = PoseStamped()
            q.pose.position.x, q.pose.position.y, _ = line.at(s, off)
            r.poses.append(q)
        self.route.publish(r)
