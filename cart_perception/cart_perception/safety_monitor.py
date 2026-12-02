"""Safety monitor: the last check between any planner and the motors.

    /cmd_vel_in (planner, teleop, route follower) -> /cmd_vel (to the motors)
Forward speed is scaled down as the corridor ahead (cart width + margin) gets closer to the stopping
distance, and set to zero inside it or when a drop-off is seen. Turning in place stays allowed.
Uses the raw /scan points, not the tracker, so a clustering mistake can't hide an obstacle.
A second clearance comes from the forward 3D LiDAR (/perception/clear_3d, front_clearance node): the monitor
acts on the smaller of the two, so the 3D sensor can add a stop and can never remove one. With require_3d
the cart does not move while that clearance is missing or older than clear3d_timeout.
Publishes /perception/stop (Bool) and /perception/safety (String status).
"""
import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Bool, Float32, String

from cart_perception import core


class SafetyMonitor(Node):
    def __init__(self):
        super().__init__("safety_monitor")
        for name, default in (("lidar_x", 0.275), ("lidar_y", 0.0), ("lidar_yaw", 0.0), ("front_x", 0.325),
                              ("half_width", 0.265), ("margin", 0.15), ("decel", 0.8), ("react", 0.3),
                              ("buffer", 0.6), ("resume_after", 1.0),
                              ("body_x_min", 0.0), ("body_x_max", 0.0), ("body_half_width", 0.0),
                              ("require_3d", False), ("clear3d_timeout", 1.0)):
            self.declare_parameter(name, default)
        self.clear3d, self.clear3d_at = float("inf"), None
        self.create_subscription(Float32, "/perception/clear_3d", self._clear3d, 10)
        self.v = 0.0
        self.clear = float("inf")
        self.drop = False
        self.stopped_since = None
        self.clear_since = None
        self.stops = 0
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.stop_pub = self.create_publisher(Bool, "/perception/stop", 10)
        self.status_pub = self.create_publisher(String, "/perception/safety", 10)
        self.create_subscription(Odometry, "/odom", lambda m: setattr(self, "v", m.twist.twist.linear.x), 20)
        self.create_subscription(Bool, "/perception/drop_ahead", lambda m: setattr(self, "drop", m.data), 10)
        self.curb_limit = 99.0
        self.create_subscription(Float32, "/perception/curb_speed_limit", lambda m: setattr(self, "curb_limit", m.data), 10)
        self.create_subscription(LaserScan, "/scan", self._scan, qos_profile_sensor_data)
        self.create_subscription(Twist, "/cmd_vel_in", self._cmd, 10)

    def _scan(self, scan):
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        body = (g("body_x_min"), g("body_x_max"), g("body_half_width")) if g("body_half_width") > 0 else None
        pts = core.scan_to_points(scan.ranges, scan.angle_min, scan.angle_increment,
                                  (g("lidar_x"), g("lidar_y"), g("lidar_yaw")), body=body)
        self.clear = core.corridor_min_distance(pts, g("front_x"), g("half_width") + g("margin"))

    def _clear3d(self, m):
        self.clear3d, self.clear3d_at = m.data, self.get_clock().now().nanoseconds * 1e-9

    def _cmd(self, cmd):
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        now = self.get_clock().now().nanoseconds * 1e-9
        stop_d = core.stopping_distance(max(self.v, cmd.linear.x), g("decel"), g("react"), g("buffer"))
        fresh = self.clear3d_at is not None and now - self.clear3d_at <= g("clear3d_timeout")
        clear3d = self.clear3d if fresh else float("inf")
        no_3d = g("require_3d") and not fresh           # the sensor that guards the bucket is silent: do not drive
        clear = min(self.clear, clear3d)
        scale = 0.0 if no_3d else core.speed_scale(clear, stop_d, 2 * stop_d + 1.0)
        limit = 2 * stop_d + 1.0
        by = ("3d" if clear3d < self.clear else "2d") if clear < limit else "-"
        blocked = scale == 0.0 or self.drop
        if blocked:
            self.clear_since = None
            if self.stopped_since is None:
                self.stopped_since = now
                self.stops += 1
        elif self.stopped_since is not None:  # hold the stop until clear for resume_after seconds
            self.clear_since = self.clear_since or now
            if now - self.clear_since < g("resume_after"):
                blocked = True
            else:
                self.stopped_since = None
        out = Twist()
        out.angular.z = cmd.angular.z
        if cmd.linear.x <= 0:
            out.linear.x = cmd.linear.x  # reversing is the planner's call
        elif not blocked:
            out.linear.x = min(cmd.linear.x * scale, self.curb_limit)   # walking pace on ramps and near edges
        self.cmd_pub.publish(out)
        self.stop_pub.publish(Bool(data=blocked))
        reason = ("drop-off" if self.drop else "no-3d-lidar" if no_3d else
                  ("obstacle" if blocked else ("slow" if scale < 1 else "clear")))
        c3 = f"{clear3d:.2f}" if fresh else "none"
        self.status_pub.publish(String(data=f"{reason} clear_m={self.clear:.2f} clear3d_m={c3} by={by} stop_m={stop_d:.2f} "
                                             f"scale={scale:.2f} stops={self.stops}"))


def main():
    rclpy.init()
    rclpy.spin(SafetyMonitor())
