"""LiDAR obstacle detection and tracking.

/scan -> clusters -> obstacles (people, poles, bins, benches) tracked in the odom frame.
Publishes
    /perception/obstacles   vision_msgs/Detection3DArray, base_link, one per confirmed track
                            (id = track id, class "obstacle" or "moving", score 1.0)
    /perception/markers     visualization_msgs/MarkerArray for Foxglove / RViz
LiDAR detections are never dropped because another sensor disagrees (fusion rule).
"""
import math

import rclpy
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from vision_msgs.msg import Detection3D, Detection3DArray, ObjectHypothesisWithPose
from visualization_msgs.msg import Marker, MarkerArray

from cart_perception import core


class LidarObstacles(Node):
    def __init__(self):
        super().__init__("lidar_obstacles")
        for name, default in (("lidar_x", 0.275), ("lidar_y", 0.0), ("lidar_yaw", 0.0), ("cluster_gap", 0.35),
                              ("min_points", 2), ("max_width", 1.8), ("range_max", 12.0), ("gate", 0.9),
                              ("moving_speed", 0.4)):
            self.declare_parameter(name, default)
        p = lambda n: self.get_parameter(n).value  # noqa: E731
        self.mount = (p("lidar_x"), p("lidar_y"), p("lidar_yaw"))
        self.tracker = core.Tracker(gate=p("gate"))
        self.odom = (0.0, 0.0, 0.0)
        self.pub = self.create_publisher(Detection3DArray, "/perception/obstacles", 10)
        self.mpub = self.create_publisher(MarkerArray, "/perception/markers", 10)
        self.create_subscription(Odometry, "/odom", self._odom, 20)
        self.create_subscription(LaserScan, "/scan", self._scan, qos_profile_sensor_data)

    def _odom(self, m):
        q = m.pose.pose.orientation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        self.odom = (m.pose.pose.position.x, m.pose.pose.position.y, yaw)

    def _scan(self, scan):
        p = lambda n: self.get_parameter(n).value  # noqa: E731
        pts = core.scan_to_points(scan.ranges, scan.angle_min, scan.angle_increment, self.mount,
                                  max(scan.range_min, 0.05), min(scan.range_max, p("range_max")))
        clusters = core.segment(pts, p("cluster_gap"), p("min_points"))
        obs, structure = core.split_obstacles(clusters, p("max_width"))
        pose = self.odom
        t = scan.header.stamp.sec + scan.header.stamp.nanosec * 1e-9
        fixed = [(*core.to_fixed(c.x, c.y, pose), c.width) for c in obs]
        tracks = self.tracker.update(fixed, t)

        arr = Detection3DArray()
        arr.header.stamp, arr.header.frame_id = scan.header.stamp, "base_link"
        markers = MarkerArray()
        clear = Marker()
        clear.action = Marker.DELETEALL
        markers.markers.append(clear)
        for tr in tracks:
            bx, by = core.to_base(tr.x, tr.y, pose)
            d = Detection3D()
            d.header = arr.header
            d.id = str(tr.id)
            d.bbox.center.position.x, d.bbox.center.position.y, d.bbox.center.position.z = bx, by, 0.5
            d.bbox.center.orientation.w = 1.0
            d.bbox.size.x = d.bbox.size.y = max(tr.width, 0.15)
            d.bbox.size.z = 1.0  # a 2D LiDAR can't measure height
            h = ObjectHypothesisWithPose()
            h.hypothesis.class_id = "moving" if tr.speed > p("moving_speed") else "obstacle"
            h.hypothesis.score = 1.0
            h.pose.pose.position = d.bbox.center.position
            d.results.append(h)
            arr.detections.append(d)
            m = Marker()
            m.header = arr.header
            m.ns, m.id, m.type, m.action = "tracks", tr.id, Marker.CYLINDER, Marker.ADD
            m.pose.position.x, m.pose.position.y, m.pose.position.z = bx, by, 0.5
            m.pose.orientation.w = 1.0
            m.scale.x = m.scale.y = max(tr.width, 0.15)
            m.scale.z = 1.0
            moving = tr.speed > p("moving_speed")
            m.color.r, m.color.g, m.color.b, m.color.a = (1.0, 0.4, 0.1, 0.8) if moving else (0.2, 0.6, 1.0, 0.8)
            markers.markers.append(m)
        for i, c in enumerate(structure):
            m = Marker()
            m.header = arr.header
            m.ns, m.id, m.type, m.action = "structure", i, Marker.CUBE, Marker.ADD
            m.pose.position.x, m.pose.position.y, m.pose.position.z = c.x, c.y, 0.3
            m.pose.orientation.w = 1.0
            m.scale.x = m.scale.y = 0.2
            m.scale.z = 0.6
            m.color.r = m.color.g = m.color.b = 0.6
            m.color.a = 0.5
            markers.markers.append(m)
        self.pub.publish(arr)
        self.mpub.publish(markers)


def main():
    rclpy.init()
    rclpy.spin(LidarObstacles())
