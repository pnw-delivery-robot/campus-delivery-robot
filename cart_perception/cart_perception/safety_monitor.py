"""Safety monitor: the last check between any planner and the motors. Silence means stop.

    /cmd_vel_in (planner, teleop, route follower) -> /cmd_vel (to the motors)
Forward speed is scaled down as the corridor ahead (cart width + margin) gets closer to the stopping
distance, and set to zero inside it or when a drop-off is seen. Turning in place stays allowed.
Uses the raw /scan points, not the tracker, so a clustering mistake can't hide an obstacle.
A second clearance comes from the forward 3D LiDAR (/perception/clear_3d, front_clearance node): the monitor
acts on the smaller of the two, so the 3D sensor can add a stop and can never remove one.

/cmd_vel is sent for every command and 20 times a second in between:
    zero when the last command is older than cmd_timeout;
    zero, turning and reversing too, while a required input is silent (never heard, too old, or almost empty):
        2d-lidar (/scan), 3d-lidar (/perception/clear_3d), curb-left, curb-right (/perception/drop_left, _right);
        require_3d:=false (perception.launch.py lidar3d:=false) is the only way to drive without one of them;
    zero while ROS time stands still (use_sim_time without a simulator).
It starts stopped, and moves only after resume_after seconds with nothing wrong. Ages are measured on the
computer's steady clock, by arrival.
Nothing looks behind the cart, so reversing and turning are slowed to reverse_limit and yaw_limit (PROVISIONAL:
chosen, not tested).
Publishes /perception/stop (Bool) and /perception/safety (String status; the first word is the reason, for
example "no-data:2d-lidar,curb-left").
"""
import math
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.clock import Clock, ClockType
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
                              ("require_3d", True), ("cmd_timeout", 0.3), ("scan_timeout", 0.4),
                              ("clear3d_timeout", 0.5), ("curb_timeout", 0.4), ("clock_timeout", 0.5),
                              ("scan_min_points", 10), ("reverse_limit", 0.3), ("yaw_limit", 0.4)):
            self.declare_parameter(name, default)
        self.seen = {}                          # input name -> when it last gave usable data
        self.clear = self.clear3d = 0.0         # not known yet is not clear
        self.drop = {"left": False, "right": False}
        self.curb_limit = 99.0
        self.v = 0.0
        self.cmd, self.cmd_at = None, 0.0
        self.ros_clock = core.ClockCheck()
        self.no_data = core.StopHold()          # stops everything
        self.blocked = core.StopHold()          # stops driving forward
        self.reported = None
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.stop_pub = self.create_publisher(Bool, "/perception/stop", 10)
        self.status_pub = self.create_publisher(String, "/perception/safety", 10)
        self.create_subscription(Float32, "/perception/clear_3d", self._clear3d, 10)
        self.create_subscription(Odometry, "/odom", self._odom, 20)
        for side in ("left", "right"):
            self.create_subscription(Bool, f"/perception/drop_{side}", lambda m, s=side: self._drop(s, m), 10)
        self.create_subscription(Float32, "/perception/curb_speed_limit", lambda m: setattr(self, "curb_limit", m.data), 10)
        self.create_subscription(LaserScan, "/scan", self._scan, qos_profile_sensor_data)
        self.create_subscription(Twist, "/cmd_vel_in", self._cmd, 10)
        # a timer on the node's own clock would never fire when simulated time stands still
        self.create_timer(0.05, self._update, clock=Clock(clock_type=ClockType.STEADY_TIME))

    def _scan(self, scan):
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        body = (g("body_x_min"), g("body_x_max"), g("body_half_width")) if g("body_half_width") > 0 else None
        pts = core.scan_to_points(scan.ranges, scan.angle_min, scan.angle_increment,
                                  (g("lidar_x"), g("lidar_y"), g("lidar_yaw")), body=body)
        clear = core.corridor_min_distance(pts, g("front_x"), g("half_width") + g("margin"))
        if len(pts) >= max(g("scan_min_points"), 1):
            self.clear, self.seen["2d-lidar"] = clear, time.monotonic()
        else:                                           # almost nothing came back: may add a stop, never end one
            self.clear = min(self.clear, clear)

    def _clear3d(self, m):
        if m.data >= 0:                                 # not NaN
            self.clear3d, self.seen["3d-lidar"] = m.data, time.monotonic()

    def _drop(self, side, m):
        self.drop[side], self.seen[f"curb-{side}"] = m.data, time.monotonic()

    def _odom(self, m):
        if math.isfinite(m.twist.twist.linear.x):
            self.v = m.twist.twist.linear.x

    def _cmd(self, cmd):
        ok = math.isfinite(cmd.linear.x) and math.isfinite(cmd.angular.z)
        self.cmd, self.cmd_at = cmd if ok else None, time.monotonic()
        self._update()

    def _update(self):
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        now = time.monotonic()
        timeouts = {"2d-lidar": g("scan_timeout"), "3d-lidar": g("clear3d_timeout"),
                    "curb-left": g("curb_timeout"), "curb-right": g("curb_timeout")}
        silent = core.silent_inputs(self.seen, timeouts, now)
        fresh_3d = "3d-lidar" not in silent
        clear3d = self.clear3d if fresh_3d else float("inf")
        if not g("require_3d"):
            silent = [n for n in silent if n != "3d-lidar"]
        clock_ok = self.ros_clock.update(self.get_clock().now().nanoseconds, now, g("clock_timeout"))
        no_data = self.no_data.update(bool(silent) or not clock_ok, now, g("resume_after"))

        has_cmd = self.cmd is not None and now - self.cmd_at <= g("cmd_timeout")
        v, w = core.limit_command(self.cmd.linear.x, self.cmd.angular.z, g("reverse_limit"), g("yaw_limit")) if has_cmd else (0.0, 0.0)
        stop_d = core.stopping_distance(max(self.v, v), g("decel"), g("react"), g("buffer"))
        limit = 2 * stop_d + 1.0
        clear = min(self.clear, clear3d)
        scale = core.speed_scale(clear, stop_d, limit)
        by = ("3d" if clear3d < self.clear else "2d") if clear < limit else "-"
        drop = any(self.drop.values())
        blocked = self.blocked.update(scale == 0.0 or drop, now, g("resume_after"))

        out = Twist()
        if not no_data:
            out.angular.z = w
            if v <= 0:
                out.linear.x = v  # reversing is the planner's call
            elif not blocked:
                out.linear.x = min(v * scale, self.curb_limit)   # walking pace on ramps and near edges
        self.cmd_pub.publish(out)
        self.stop_pub.publish(Bool(data=no_data or blocked))
        reason = ("clock-stopped" if not clock_ok else "no-data:" + ",".join(silent) if silent else
                  "drop-off" if drop else "obstacle" if scale == 0.0 else "resuming" if no_data or blocked else
                  "no-command" if not has_cmd else "slow" if scale < 1 else "clear")
        problem = reason if silent or not clock_ok else None
        if problem != self.reported:
            self.get_logger().warning(f"stopped: {problem}" if problem else "every required input is back")
            self.reported = problem
        c3 = (f"{clear3d:.2f}" if fresh_3d else "none") + ("" if g("require_3d") else "(not-required)")
        self.status_pub.publish(String(data=f"{reason} clear_m={self.clear:.2f} clear3d_m={c3} by={by} stop_m={stop_d:.2f} "
                                             f"scale={scale:.2f} stops={self.no_data.stops + self.blocked.stops}"))


def main():
    rclpy.init()
    rclpy.spin(SafetyMonitor())
