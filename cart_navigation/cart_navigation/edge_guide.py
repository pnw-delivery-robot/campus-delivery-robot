"""Shows the planner the edges between slabs that it should go round. Off unless navigation.launch.py is started with slab_edges:=true.

In:  /lidar3d/points, /odom, /walk_map (latched), tf; /cmd_vel_nav and /mission/state: has Nav2 a way?
Out: /nav/edges (sensor_msgs/PointCloud2, base_link): walls for Nav2's two costmaps alone. The collision monitor and the safety monitor don't
     hear them: an edge changes the way, never whether the cart may drive.
     /nav/edges_seen (std_msgs/String): what was found, for the recording
How the edges are found and what is done about them: slab_edges.py, edge_marks.py. If this program falls silent, Nav2 stops the cart
after 2 s, as when the clouds stop, and the launch file starts it again.
"""
from __future__ import annotations

import bisect
import math
from collections import deque
from contextlib import suppress

import numpy as np
import rclpy
from cart_perception.sweep3d import cloud_xyz, to_base
from geometry_msgs.msg import Twist
from nav_msgs.msg import OccupancyGrid, Odometry
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import PointCloud2
from std_msgs.msg import String
from tf2_ros import Buffer, TransformException, TransformListener

from cart_navigation.edge_marks import EdgeMarks
from cart_navigation.ground_points import cloud
from cart_navigation.slab_edges import SlabEdges

TOO_OLD = 0.15                                         # s between a cloud and the wheels' nearest word: such a cloud is not used
MOVING = 0.05                                          # m/s
NO_ORDER = 1.0                                         # s without an order to move after which Nav2 has no way
LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)


class EdgeGuide(Node):
    def __init__(self):
        super().__init__("edge_guide")
        self.mount = list(self.declare_parameter("mount", [0.0, 0.0, 0.8, 0.0, 1.8326, 0.0]).value)
        front = self.declare_parameter("front", 0.130).value
        climbs, drops = self.declare_parameter("climbs", 0.020).value, self.declare_parameter("drops", 0.024).value
        self.finder, self.marks = SlabEdges(), EdgeMarks(climbs, drops, front)
        self.odom: deque[tuple[float, float, float, float, float, float]] = deque(maxlen=100)     # t, x, y, heading, v, w
        self.walk: OccupancyGrid | None = None
        self.said, self.last, self.ordered, self.mission = "", None, -math.inf, ""
        self.pub, self.seen = self.create_publisher(PointCloud2, "/nav/edges", 1), self.create_publisher(String, "/nav/edges_seen", 10)
        self.tf = Buffer()
        self.tf_listener = TransformListener(self.tf, self)
        self.create_subscription(Odometry, "/odom", self._odom, 50)
        self.create_subscription(OccupancyGrid, "/walk_map", lambda m: setattr(self, "walk", m), LATCHED)
        self.create_subscription(Twist, "/cmd_vel_nav", self._order, 10)
        self.create_subscription(String, "/mission/state", lambda m: setattr(self, "mission", m.data), LATCHED)
        self.create_subscription(PointCloud2, "/lidar3d/points", self._cloud, qos_profile_sensor_data)

    def _odom(self, m):
        p, q, v = m.pose.pose.position, m.pose.pose.orientation, m.twist.twist
        self.odom.append((_seconds(m.header.stamp), p.x, p.y, 2 * math.atan2(q.z, q.w), v.linear.x, v.angular.z))

    def _now(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    def _order(self, m):
        if m.linear.x > MOVING:
            self.ordered = self._now()

    def _then(self, t: float):
        """What the wheels said at time t"""
        k = bisect.bisect([o[0] for o in self.odom], t)
        near = [self.odom[i] for i in (k - 1, k) if 0 <= i < len(self.odom)]
        best = min(near, key=lambda o: abs(o[0] - t), default=None)
        return best if best and abs(best[0] - t) < TOO_OLD else None

    def _cloud(self, m):
        n, o = m.width * m.height, self._then(_seconds(m.header.stamp))
        if n < 100 or o is None:
            return
        at = {f.name: f.offset for f in m.fields}
        name = "t" if "t" in at else "time" if "time" in at else None
        p = cloud_xyz(bytes(m.data), m.point_step, (at["x"], at["y"], at["z"]), n)
        good = np.isfinite(p).all(1)
        q = to_base(p[good], self.mount)
        if name:                                       # the cart has moved since each point was taken
            when = np.frombuffer(bytes(m.data), np.uint8).reshape(n, m.point_step)[good, at[name]:at[name] + 4].copy().view("<f4").reshape(-1)
            turned = o[5] * when
            q[:, 0], q[:, 1] = q[:, 0] - turned * q[:, 1] + o[4] * when, q[:, 1] + turned * q[:, 0]
        self.finder.add(q, o[1:4])
        self._tell(m.header.stamp, o)

    def _tell(self, stamp, o):
        now = self._now()
        dt, self.last = min(1.0, now - self.last) if self.last else 0.0, now
        stuck = abs(o[4]) < MOVING and now - self.ordered > NO_ORDER and self.mission.startswith("driving")
        walls = self.marks.walls(self.finder.edges, o[1:4], self._on_walk, stuck, dt)
        c, s = math.cos(o[3]), math.sin(o[3])
        dx, dy = walls[:, 0] - o[1], walls[:, 1] - o[2]
        self.pub.publish(cloud(np.c_[dx * c + dy * s, dy * c - dx * s, np.full(len(dx), .5)], stamp, "base_link"))
        said = "; ".join(f"{q.height * 1000:.0f} mm{' round' if any(q is w for w in self.marks.marked) else ''}" for q in self.finder.edges)
        if said != self.said:
            self.said = said
            self.seen.publish(String(data=said))
            self.get_logger().info(f"edges ahead: {said or 'none'}")

    def _on_walk(self, p: np.ndarray) -> np.ndarray:
        """p: points in odom. Without a walk map or a position nothing is known to be walk"""
        nothing = np.zeros(len(p), bool)
        if self.walk is None:
            return nothing
        try:
            t = self.tf.lookup_transform(self.walk.header.frame_id, "odom", rclpy.time.Time()).transform
        except TransformException:
            return nothing
        a, g = 2 * math.atan2(t.rotation.z, t.rotation.w), self.walk.info
        x = t.translation.x + p[:, 0] * math.cos(a) - p[:, 1] * math.sin(a) - g.origin.position.x
        y = t.translation.y + p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a) - g.origin.position.y
        i, j = np.floor(x / g.resolution).astype(int), np.floor(y / g.resolution).astype(int)
        inside = (i >= 0) & (j >= 0) & (i < g.width) & (j < g.height)
        cells = np.asarray(self.walk.data, np.int8).reshape(g.height, g.width) if inside.any() else None
        out = nothing.copy()
        if cells is not None:
            out[inside] = cells[j[inside], i[inside]] == 0
        return out


def _seconds(stamp) -> float:
    return stamp.sec + stamp.nanosec * 1e-9


def main():
    rclpy.init()
    with suppress(KeyboardInterrupt, ExternalShutdownException):      # the launch file ends it this way
        rclpy.spin(EdgeGuide())


if __name__ == "__main__":
    main()
