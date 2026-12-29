"""Keeps a record of every stop of the self-driving cart: what the sensors said, what happened next and, if switched on, two coarse photos.

It only listens. It publishes nothing, nobody waits for it, and it listens "best effort", so it cannot stop or slow the cart
(tests/stop_recorder_check.py). A program of its own at low priority; perception.launch.py starts it, stops:=false leaves it out.
Writes ~/cart_stops/0007_2027-01-20_14-03-05/. How to read it, who is in the photos and how they go away: docs/stop-recorder.md
Photos are off until someone starts it with stop_photos:=true.
"""
import math
import os
import time
from collections import deque
from contextlib import suppress

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.clock import Clock, ClockType
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import Image, LaserScan, NavSatFix
from std_msgs.msg import Bool, String

from cart_perception import core, stops

LISTEN = QoSProfile(depth=5, reliability=ReliabilityPolicy.BEST_EFFORT)
LAST_WORD = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)     # what was said before we started, too
STEADY = Clock(clock_type=ClockType.STEADY_TIME)
KEEP_EVERY = 0.25                       # m between the photos in memory
PICTURE_AGE = 1.0                       # s: an older picture is not "now"


class StopRecorder(Node):
    def __init__(self):
        super().__init__("stop_recorder")
        self.settings = {name: self.declare_parameter(name, default).value for name, default in (
            ("folder", "~/cart_stops"), ("photos", False), ("keep_photos_days", 120), ("after", 3.0),
            ("lidar_x", 0.0), ("lidar_y", 0.0), ("lidar_yaw", 0.0), ("front_x", 0.0), ("half_width", 0.27), ("margin", 0.15),
            ("body_x_min", 0.0), ("body_x_max", 0.0))}
        g = self.settings
        self.watch = stops.Watch(g["after"])
        self.shelf = stops.Shelf(os.path.expanduser(g["folder"]), g["keep_photos_days"])
        self.last, self.heard_at = {}, {}               # what goes into the record as it was at the stop
        self.photos = deque(maxlen=math.ceil(2 * stops.BACK / KEEP_EVERY))      # (metres travelled, 64 x 36 picture)
        self.folder, self.record, self.said = None, {}, None
        for topic, name in (("/perception/safety", "safety"), ("/drive/mode", "mode")):
            self.create_subscription(String, topic, lambda m, n=name: self.watch.hear(n, m.data, time.monotonic()), LISTEN)
        for topic, name in (("/cmd_vel_auto", "asked"), ("/cmd_vel", "sent")):
            self.create_subscription(Twist, topic, lambda m, n=name: self.watch.hear(n, (m.linear.x, m.angular.z), time.monotonic()), LISTEN)
        self.create_subscription(String, "/mission/state", lambda m: self.watch.hear("mission", m.data, time.monotonic()), LAST_WORD)
        self.create_subscription(Odometry, "/odom", self._odom, LISTEN)
        for topic, kind in (("/scan", LaserScan), ("/gps/fix", NavSatFix), ("/perception/drop_left", Bool), ("/perception/drop_right", Bool)):
            self.create_subscription(kind, topic, lambda m, t=topic: self._keep(t, m), LISTEN)
        if g["photos"]:
            self.create_subscription(Image, "/camera/image", lambda m: self._keep("/camera/image", m), LISTEN)
        # the steady clock: a timer on ROS time stands still with use_sim_time and no simulator
        self.create_timer(0.1, self._tick, clock=STEADY)
        self.create_timer(3600.0, lambda: self._disk(self.shelf.tidy), clock=STEADY)
        self._disk(self.shelf.tidy)

    def _keep(self, topic, m):
        self.last[topic], self.heard_at[topic] = m, time.monotonic()

    def _fresh(self, topic, age=stops.FRESH):
        return self.last[topic] if time.monotonic() - self.heard_at.get(topic, -math.inf) <= age else None

    def _odom(self, m):
        p, q, v = m.pose.pose.position, m.pose.pose.orientation, m.twist.twist
        heading = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        if all(map(math.isfinite, (p.x, p.y, heading, v.linear.x, v.angular.z))):
            self.watch.wheels(p.x, p.y, heading, v.linear.x, v.angular.z, time.monotonic())

    def _tick(self):
        what = self.watch.tick(time.monotonic())
        if what == "began":
            self._began()
        elif what == "over":
            self._over()
        elif self.settings["photos"] and self.watch.stop is None and (
                not self.photos or abs(self.watch.travelled - self.photos[-1][0]) >= KEEP_EVERY):
            picture = self._picture()
            if picture:
                self.photos.append((self.watch.travelled, picture))

    def _picture(self):
        """The camera's picture now, coarse, or None when the camera is silent or sends something else than colours."""
        m = self._fresh("/camera/image", PICTURE_AGE)
        if m is None or m.encoding not in ("rgb8", "bgr8") or len(m.data) < m.step * m.height:
            return None
        return stops.coarse(m.width, m.height, m.step, m.data, m.encoding[:3].upper())

    def _began(self):
        w, t, g = self.watch, time.monotonic(), self.settings
        # An old set of photos stays usable after a long stand, so the distance decides, not the clock.
        back = [(abs(w.travelled - at - stops.BACK), p, w.travelled - at) for at, p in self.photos]
        back = min(back, key=lambda b: b[0], default=None)
        pictures = {name: p for name, p in (("before", back and back[1]), ("now", self._picture() if g["photos"] else None)) if p}
        self.photos.clear()
        word = w.now("safety", t, "")
        fix = self._fresh("/gps/fix", 2.0)
        scan = self._fresh("/scan")
        self.record = {
            "why": w.stop["why"], "speed_before": round(w.speed, 2), "trip": w.now("mission", t, "", math.inf), "safety": word,
            "in_the_way": self._in_the_way(scan) if scan else "no scan",
            "drop_left": getattr(self._fresh("/perception/drop_left"), "data", None), "drop_right": getattr(self._fresh("/perception/drop_right"), "data", None),
            "gps": [round(fix.latitude, 6), round(fix.longitude, 6)] if fix and fix.status.status >= 0 else None,
            "wheels": "measured" if w.odom and t - w.odom[5] <= stops.FRESH else "added up from the commands",
            "photos": "off" if not g["photos"] else sorted(pictures) or "the camera was silent",
            "before_is_m_back": round(back[2], 1) if back else None,
            "over": None}
        self.folder = self._disk(self.shelf.save, self.record, pictures)

    def _in_the_way(self, scan):
        g = self.settings
        body = (g["body_x_min"], g["body_x_max"], g["half_width"])
        points = core.scan_to_points(scan.ranges, scan.angle_min, scan.angle_increment, (g["lidar_x"], g["lidar_y"], g["lidar_yaw"]), body=body)
        return stops.in_the_way(points, g["front_x"], g["half_width"] + g["margin"])

    def _over(self):
        if self.folder:
            self.record.update(over=self.watch.result, log=self.watch.log)
            self._disk(stops.write, self.folder / "stop.json", self.record)
        self.folder = None

    def finish(self):
        """Switched off in the middle of a stop: what is known so far is kept."""
        if self.watch.end("the cart was switched off", time.monotonic()):
            self._over()

    def _disk(self, do, *args):
        """A full or missing disk is told once and never ends the program."""
        try:
            out, problem = do(*args), None
        except FileNotFoundError:
            out, problem = None, None               # no stop was ever saved: nothing to tidy
        except OSError as e:
            out, problem = None, f"cannot keep this stop: {e}"
        if problem and problem != self.said:
            self.get_logger().warning(problem)
        self.said = problem
        return out


def main():
    os.nice(10)
    rclpy.init()
    node = StopRecorder()
    with suppress(KeyboardInterrupt, ExternalShutdownException):
        rclpy.spin(node)
    node.finish()


if __name__ == "__main__":
    main()
