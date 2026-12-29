"""The 3D lidar's clouds as heights over the local ground, for Nav2.

In:  /lidar3d/points (sensor_msgs/PointCloud2, sensor frame)
Out: /nav/points        base_link, z = height over the ground: for Nav2's controller and collision monitor
     /nav/points_plan   the same for the planner alone, without what stands right beside the cart: the person who walks along would
                        otherwise block the start of every plan. Everybody else still sees that person.
     /lidar3d/no_snow   the raw cloud without falling snow, in the sensor frame. The safety monitor does NOT use it (README.md)
A covered or dead lidar (under 100 points) is answered with silence, which stops the cart.
"""
from __future__ import annotations

from contextlib import suppress

import numpy as np
import rclpy
from cart_perception.sweep3d import cloud_xyz, to_base
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import PointCloud2, PointField

from cart_navigation.local_ground import LocalGround
from cart_navigation.snow import SnowFilter

BESIDE, ALONG = 0.30, 0.15                             # m next to the cart, and past its two ends


def cloud(points: np.ndarray, stamp, frame: str) -> PointCloud2:
    m = PointCloud2(height=1, width=len(points), point_step=12, row_step=12 * len(points), is_dense=True)
    m.header.stamp, m.header.frame_id = stamp, frame
    m.fields = [PointField(name=k, offset=4 * i, datatype=PointField.FLOAT32, count=1) for i, k in enumerate("xyz")]
    m.data = points.astype("<f4").tobytes()
    return m


class GroundPoints(Node):
    def __init__(self):
        super().__init__("ground_points")
        self.mount = mount = list(self.declare_parameter("mount", [0.0, 0.0, 0.8, 0.0, 1.8326, 0.0]).value)
        x0, x1, half = self.declare_parameter("body", [-0.505, 0.130, 0.270]).value           # x_min, x_max, half width
        density = self.declare_parameter("points_per_sr", 0.0).value                          # 0: the Unitree L2
        self.body = (x0, x1, half)
        self.snow = SnowFilter(mount, self.body, density or None)
        self.ground = LocalGround(self.body, tuple(mount[:3]), density or 1900.0)
        self.pub, self.plan, self.no_snow = (self.create_publisher(PointCloud2, t, qos_profile_sensor_data)
                                             for t in ("/nav/points", "/nav/points_plan", "/lidar3d/no_snow"))
        self.create_subscription(PointCloud2, "/lidar3d/points", self._cloud, qos_profile_sensor_data)

    def _cloud(self, m):
        if m.width * m.height < 100:
            return
        at = {f.name: f.offset for f in m.fields}
        p = cloud_xyz(bytes(m.data), m.point_step, (at["x"], at["y"], at["z"]), m.width * m.height)
        p = self.snow.run(p[np.isfinite(p).all(1)])
        self.no_snow.publish(cloud(p, m.header.stamp, m.header.frame_id))
        q = self.ground.run(to_base(p, self.mount))
        self.pub.publish(cloud(q, m.header.stamp, "base_link"))
        x0, x1, half = self.body
        beside = (q[:, 0] > x0 - ALONG) & (q[:, 0] < x1 + ALONG) & (np.abs(q[:, 1]) < half + BESIDE)
        self.plan.publish(cloud(q[~beside], m.header.stamp, "base_link"))


def main():
    rclpy.init()
    with suppress(KeyboardInterrupt, ExternalShutdownException):      # the launch file ends it this way
        rclpy.spin(GroundPoints())


if __name__ == "__main__":
    main()
