"""Safety monitor: the last check between any planner and the motors. Silence means stop.

    /cmd_vel_in (planner, teleop, route follower) -> /cmd_vel (to the motors)
Forward speed is scaled down as the corridor ahead (cart width + margin) gets closer to the stopping
distance, and set to zero inside it or when a drop-off is seen. Turning in place stays allowed, except:
    at a drop-off, where it would swing a wheel over the edge. Only backing away in a straight line is left;
    while someone is about to walk into the cart.
Uses the raw /scan points, not the tracker, so a clustering mistake can't hide an obstacle.
People walking in from the side: core.Tracker follows what moves in /scan, and the cart stops when one of them and
the cart, both going on as they do, would touch within look_ahead seconds. This only ever adds a stop. It needs
/odom; without it (nothing publishes it yet) the status says predict=off and all else works as before.
A second clearance comes from the forward 3D LiDAR (/perception/clear_3d, front_clearance node): the monitor
acts on the smaller of the two, so the 3D sensor can add a stop and can never remove one.

/cmd_vel is sent for every command and 20 times a second in between:
    zero when the last command is older than cmd_timeout;
    zero, turning and reversing too, while a required input is silent (never heard, too old, or almost empty):
        2d-lidar (/scan), 3d-lidar (/perception/clear_3d), curb-left, curb-right (/perception/drop_left, _right);
        require_3d:=false (perception.launch.py lidar3d:=false) is the only way to drive without one of them;
    zero while ROS time stands still (use_sim_time without a simulator).
It starts stopped, and moves only after resume_after seconds with nothing wrong. Silence is measured on the
computer's steady clock, from arrival. A scan older than max_age by its time stamp is no scan (core.DataAge; if the
clocks do not agree, arrival counts), and what the cart has driven since a measurement is taken off the clearance.
An almost empty scan is an open lawn, not a dead sensor, only if core.empty_scan_alive says so AND the 3D LiDAR is
required, so that something else still looks ahead.
Nothing looks behind the cart, so reversing and turning are slowed to reverse_limit and yaw_limit (PROVISIONAL:
chosen, not tested).
Inching by hand (/drive/inch, sent by hand_drive while a person holds the pad's inch button): the cart is held to
inch_speed, and the corridor is the cart's width plus inch_margin with the stop distance down to inch_min, so that it
can be walked through a door and up to a bench. It still stops for whatever is in that corridor, for a drop-off, for
someone walking in and for a silent sensor; it only stops closer. Without that word for inch_timeout, or without a
fresh narrow 3D reading, the outdoor distances apply. Autonomy never gets the short distances from this node's side:
nothing but hand_drive sends the word.
Publishes /perception/stop (Bool) and /perception/safety (String status; the first word is the reason, for
example "no-data:2d-lidar,curb-left").
"""
import math
import time
from collections import deque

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
                              ("scan_min_points", 10), ("reverse_limit", 0.3), ("yaw_limit", 0.4),
                              ("max_age", 0.5), ("open_arc", math.radians(230)), ("scan_min_own", 30),
                              ("look_ahead", 1.8), ("side_margin", 0.12), ("odom_timeout", 0.3),
                              ("inch_speed", 0.3), ("inch_margin", 0.05), ("inch_buffer", 0.15), ("inch_min", 0.25),
                              ("inch_timeout", 0.3)):
            self.declare_parameter(name, default)
        self.seen = {}                          # input name -> when it last gave usable data
        self.clear = self.clear3d = 0.0         # not known yet is not clear
        self.near = self.near3d = 0.0           # the same for the narrow corridor of inching by hand
        self.near3d_at = self.inch_at = -math.inf
        self.age, self.scan_at = core.DataAge(), 0.0    # scan_at: when the last scan was measured
        self.poses = deque(maxlen=100)          # (when, (x, y, yaw)) from /odom
        self.tracker, self.tracks = core.Tracker(confirm=4), []
        self.drop = {"left": False, "right": False}
        self.curb_limit = 99.0
        self.v = 0.0
        self.cmd, self.cmd_at = None, 0.0
        self.ros_clock = core.ClockCheck()
        self.no_data = core.StopHold()          # stops everything
        self.blocked = core.StopHold()          # stops driving forward
        self.edge = core.StopHold()             # stops turning, near a drop-off
        self.person = core.StopHold()           # stops turning, while someone walks in
        self.reported = None
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.stop_pub = self.create_publisher(Bool, "/perception/stop", 10)
        self.status_pub = self.create_publisher(String, "/perception/safety", 10)
        self.create_subscription(Float32, "/perception/clear_3d", self._clear3d, 10)
        self.create_subscription(Float32, "/perception/clear_3d_near", self._near3d, 10)
        self.create_subscription(Bool, "/drive/inch", self._inch, 10)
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
        now = time.monotonic()
        age = self.age.update(scan.header.stamp, self.get_clock().now().nanoseconds * 1e-9)
        if age > g("max_age"):
            self.seen.pop("2d-lidar", None)             # too late to act on: silent from now on
            return
        body = (g("body_x_min"), g("body_x_max"), g("body_half_width")) if g("body_half_width") > 0 else None
        mount = (g("lidar_x"), g("lidar_y"), g("lidar_yaw"))
        pts = core.scan_to_points(scan.ranges, scan.angle_min, scan.angle_increment, mount, body=body)
        clear = core.corridor_min_distance(pts, g("front_x"), g("half_width") + g("margin"))
        near = core.corridor_min_distance(pts, g("front_x"), g("half_width") + min(g("inch_margin"), g("margin")))
        self._track(pts, now - age)
        if len(pts) >= max(g("scan_min_points"), 1) or body and g("require_3d") and core.empty_scan_alive(
                scan.ranges, scan.angle_min, scan.angle_increment, mount, body, g("open_arc"), g("scan_min_own")):
            self.clear, self.near, self.seen["2d-lidar"], self.scan_at = clear, near, now, now - age
        else:                                           # almost nothing came back: may add a stop, never end one
            self.clear, self.near = min(self.clear, clear), min(self.near, near)

    def _pose(self, t):
        """Where the cart was at time t by /odom, or None without a fresh one."""
        at, pose = min(self.poses, key=lambda p: abs(p[0] - t), default=(-math.inf, None))
        return pose if abs(at - t) <= self.get_parameter("odom_timeout").value else None

    def _track(self, pts, t):
        pose = self._pose(t)
        if pose is None:                                # standing things would seem to move with the cart
            self.tracker.tracks, self.tracks = [], []
            return
        self.tracks = self.tracker.update([(*core.to_fixed(c.x, c.y, pose), c.width) for c in core.segment(pts)], t)

    def _walking_in(self, v, w, now):
        """Would someone who moves touch the cart, driving as asked or, once stopped, still turning?"""
        g = lambda n: self.get_parameter(n).value  # noqa: E731
        pose = self._pose(now)
        if pose is None or not self.tracks or v < 0:
            return False
        things = core.moving_things(self.tracks, pose, now - self.tracker.t)
        body = (g("body_x_min"), g("body_x_max"), g("half_width"))
        return any(core.time_to_touch(things, s, w, body, g("side_margin"), g("look_ahead")) < math.inf
                   for s in {v, 0.0} if s or w)

    def _clear3d(self, m):
        if m.data >= 0:
            self.clear3d, self.seen["3d-lidar"] = m.data, time.monotonic()
        else:                                           # NaN: the cloud came too late
            self.seen.pop("3d-lidar", None)

    def _near3d(self, m):
        if m.data >= 0:
            self.near3d, self.near3d_at = m.data, time.monotonic()
        else:
            self.near3d_at = -math.inf

    def _inch(self, m):
        self.inch_at = time.monotonic() if m.data else -math.inf

    def _drop(self, side, m):
        self.drop[side], self.seen[f"curb-{side}"] = m.data, time.monotonic()

    def _odom(self, m):
        p, q = m.pose.pose.position, m.pose.pose.orientation
        pose = (p.x, p.y, math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)))
        if all(map(math.isfinite, pose)):
            self.poses.append((time.monotonic(), pose))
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
        clear3d, clear3d_at = self.clear3d if fresh_3d else float("inf"), self.seen.get("3d-lidar", now)
        if not g("require_3d"):
            silent = [n for n in silent if n != "3d-lidar"]
        clock_ok = self.ros_clock.update(self.get_clock().now().nanoseconds, now, g("clock_timeout"))
        no_data = self.no_data.update(bool(silent) or not clock_ok, now, g("resume_after"))

        has_cmd = self.cmd is not None and now - self.cmd_at <= g("cmd_timeout")
        v, w = core.limit_command(self.cmd.linear.x, self.cmd.angular.z, g("reverse_limit"), g("yaw_limit")) if has_cmd else (0.0, 0.0)
        inch = now - self.inch_at <= g("inch_timeout")          # a person inches the cart along by hand
        clear_2d = self.clear
        if inch:
            v = min(v, g("inch_speed"))
            clear_2d = self.near
            # Two messages, so a command can fall between them: the narrow one counts while it is fresh, by its own age.
            if fresh_3d and now - self.near3d_at <= g("clear3d_timeout"):
                clear3d, clear3d_at = self.near3d, self.near3d_at   # else the wide one stays: it may stop for a door frame
        speed = max(self.v, v, 0.0)
        stop_d = (core.stopping_distance(speed, g("decel"), g("react"), g("inch_buffer"), g("inch_min")) if inch else
                  core.stopping_distance(speed, g("decel"), g("react"), g("buffer")))
        limit = 2 * stop_d + 1.0
        clear2d = clear_2d - speed * (now - self.scan_at)       # driven on since it was measured
        clear3d -= speed * (now - clear3d_at)
        clear = min(clear2d, clear3d)
        scale = core.speed_scale(clear, stop_d, limit)
        by = ("3d" if clear3d < clear2d else "2d") if clear < limit else "-"
        drop = any(self.drop.values())
        walking_in = self._walking_in(v, w, now)
        blocked = self.blocked.update(scale == 0.0 or drop or walking_in, now, g("resume_after"))
        edge = self.edge.update(drop, now, g("resume_after"))
        person = self.person.update(walking_in, now, g("resume_after"))

        out = Twist()
        if not no_data:
            out.angular.z = 0.0 if edge or person and v >= 0 else w
            if v <= 0:
                out.linear.x = v  # reversing is the planner's call
            elif not blocked:
                out.linear.x = min(v * scale, self.curb_limit)   # walking pace on ramps and near edges
        self.cmd_pub.publish(out)
        self.stop_pub.publish(Bool(data=no_data or blocked))
        reason = ("clock-stopped" if not clock_ok else "no-data:" + ",".join(silent) if silent else
                  "drop-off" if drop else "obstacle" if scale == 0.0 else "walking-in" if walking_in else "resuming" if no_data or blocked else
                  "no-command" if not has_cmd else "slow" if scale < 1 else "clear")
        problem = reason if silent or not clock_ok else None
        if problem != self.reported:
            self.get_logger().warning(f"stopped: {problem}" if problem else "every required input is back")
            self.reported = problem
        c3 = (f"{clear3d:.2f}" if fresh_3d else "none") + ("" if g("require_3d") else "(not-required)")
        self.status_pub.publish(String(data=f"{reason} clear_m={self.clear:.2f} clear3d_m={c3} by={by} stop_m={stop_d:.2f} "
                                             f"scale={scale:.2f} predict={'off' if self._pose(now) is None else 'on'} inch={'on' if inch else 'off'} stops={self.no_data.stops + self.blocked.stops}"))


def main():
    rclpy.init()
    rclpy.spin(SafetyMonitor())
