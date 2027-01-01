"""Forward 3D LiDAR -> how far the cart can drive before it meets something.

    /lidar3d/points (PointCloud2, sensor frame)  ->  /perception/clear_3d (Float32, metres ahead of the cart's
                                                     front; inf when the swept volume is clear; not sent for
                                                     an empty or almost empty cloud, nor for the very same
                                                     picture again (a frozen lidar), so the monitor stops;
                                                     NaN for one older than max_age: it stops at once)
                                                     /perception/clear_3d_near (the same for the narrow
                                                     corridor of inching by hand: the cart's width + inch_margin)
                                                     /perception/front_3d (String, for people and tests)
                                                     /perception/near_3d (PointCloud2 in base_link: what stands round
                                                     the cart, z = 1, and where the ground is gone, z = -1; around.py)
Runs on the robot computer (numpy only). The safety monitor takes the smaller of this and the 2D LiDAR's
corridor distance, so this node can only add stops. Logic and its limits: cart_perception/sweep3d.py.
"""
import math

import numpy as np
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import PointCloud2, PointField
from std_msgs.msg import Float32, String

from cart_perception import around, core, sweep3d


class FrontClearance(Node):
    def __init__(self):
        super().__init__("front_clearance")
        # Defaults only: perception.launch.py passes the mount and the cart's outline from params/cart.yaml (sensors.lidar3d, footprint).
        # They repeat the params of 25 Dec 2026 (anti-tip arms and bumper out to 0.2565), so that a node started by hand does not
        # take the cart's own nose for an obstacle.
        for name, default in (("mount", [0.03, 0.0, 0.8, 0.0, 1.8326, 0.0]), ("front_x", 0.2565), ("half_width", 0.277),
                              ("margin", 0.15), ("top", 0.90), ("x_far", 6.0), ("h_min", 0.08), ("step_min", 0.04),
                              ("min_points", 3), ("min_cloud", 100), ("underside", 0.185),
                              ("body_x_min", -0.5035), ("body_x_max", 0.2565), ("body_half_width", 0.277),
                              ("max_age", 0.5), ("inch_margin", 0.05)):
            self.declare_parameter(name, default)
        self.age, self.repeats = core.DataAge(), core.Repeats()
        self.pub = self.create_publisher(Float32, "/perception/clear_3d", 10)
        self.near_pub = self.create_publisher(Float32, "/perception/clear_3d_near", 10)
        self.spub = self.create_publisher(String, "/perception/front_3d", 10)
        self.round_pub = self.create_publisher(PointCloud2, "/perception/near_3d", 10)
        self.create_subscription(PointCloud2, "/lidar3d/points", self._cloud, qos_profile_sensor_data)

    def _cloud(self, m):
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        if self.age.update(m.header.stamp, self.get_clock().now().nanoseconds * 1e-9) > g("max_age"):
            self.pub.publish(Float32(data=math.nan))
            self.near_pub.publish(Float32(data=math.nan))
            return
        off = {f.name: f.offset for f in m.fields}
        xyz = sweep3d.cloud_xyz(bytes(m.data), m.point_step, (off["x"], off["y"], off["z"]), m.width * m.height)
        if self.repeats.old(xyz.tobytes()):             # not a new picture: the lidar counts as silent. One message that came twice does no harm
            self.spub.publish(String(data=f"the same picture again, not counted. returns={len(xyz)}"))
            return
        pts = sweep3d.to_base(xyz, list(g("mount")))
        def sweep(margin):
            return sweep3d.sweep_clearance(pts, g("front_x"), g("half_width"), margin, g("top"),
                                           (g("body_x_min"), g("body_x_max"), g("body_half_width")), g("x_far"),
                                           h_min=g("h_min"), step_min=g("step_min"), min_points=g("min_points"),
                                           underside=g("underside"), min_cloud=g("min_cloud"))
        res = sweep(g("margin"))
        if res["kind"] != "no-data":
            self._round(pts, m.header.stamp, g)         # first: if this fails, nothing goes out, and the safety monitor stops the cart for a silent 3D lidar
            near = sweep(min(g("inch_margin"), g("margin")))
            # an almost empty narrow corridor: NaN, and the monitor uses the wide one
            self.near_pub.publish(Float32(data=math.nan if near["kind"] == "no-data" else float(near["clear_m"])))
            self.pub.publish(Float32(data=float(res["clear_m"])))
        self.spub.publish(String(data=f"{res['kind']} clear_m={res['clear_m']:.2f} points={res['points']} "
                                      f"above_ground={res['obstacle_points']} returns={len(pts)}"))

    def _round(self, pts, stamp, g):
        """For curves, turning and backing: the safety monitor looks where the cart would go"""
        things, drops = around.near_things(pts, (g("body_x_min"), g("body_x_max"), g("body_half_width")), g("top"), g("h_min"), g("min_points"))
        xyz = np.concatenate([np.c_[things, np.ones(len(things))], np.c_[drops, -np.ones(len(drops))]]).astype("<f4")
        out = PointCloud2(height=1, width=len(xyz), point_step=12, row_step=12 * len(xyz), is_dense=True, data=xyz.tobytes())
        out.header.stamp, out.header.frame_id = stamp, "base_link"
        out.fields = [PointField(name=n, offset=4 * i, datatype=PointField.FLOAT32, count=1) for i, n in enumerate("xyz")]
        self.round_pub.publish(out)


def main():
    rclpy.init()
    rclpy.spin(FrontClearance())
