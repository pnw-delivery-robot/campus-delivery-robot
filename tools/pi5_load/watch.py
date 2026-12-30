"""Writes down when the cart's programs said what: OUT/heard.txt, "when name value" by the steady clock.

    python watch.py OUT        # run.py starts it. Its own lateness counts as the cart's, so the delays come out a little too long
"""
import sys
import time
from contextlib import suppress
from pathlib import Path

import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped, Twist
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import Bool, Float32, String

LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)


class Watch(Node):
    def __init__(self, out: Path):
        super().__init__("load_test_watch")
        self.file, self.said = out.open("w", encoding="utf-8"), {}
        self.create_subscription(Bool, "/perception/stop", lambda m: self._write("stop", int(m.data)), 50)
        self.create_subscription(Twist, "/cmd_vel", lambda m: self._write("cmd", round(m.linear.x, 3)), 50)
        self.create_subscription(Float32, "/perception/clear_3d", lambda m: self._write("clear3d", round(m.data, 2)), 50)
        self.create_subscription(PoseWithCovarianceStamped, "/position/pose", lambda _: self._write("place", ""), 50)
        self.create_subscription(String, "/perception/safety", lambda m: self._changed("safety", m.data.split(" ")[0]), 50)
        self.create_subscription(Bool, "/drive/auto_locked", lambda m: self._changed("locked", int(m.data)), 50)
        self.create_subscription(String, "/mission/state", lambda m: self._changed("mission", m.data), LATCHED)
        self.create_subscription(String, "/position/state", lambda m: self._changed("position", m.data), LATCHED)

    def _write(self, name, value):
        self.file.write(f"{time.monotonic():.4f} {name} {value}\n")

    def _changed(self, name, value):
        if self.said.get(name) != value:
            self.said[name] = value
            self._write(name, value)


def main():
    rclpy.init()
    watch = Watch(Path(sys.argv[1]) / "heard.txt")
    with suppress(KeyboardInterrupt, ExternalShutdownException):      # run.py ends it this way
        rclpy.spin(watch)
    watch.file.close()                                 # rclpy can crash on the way out, and the last lines would be gone


if __name__ == "__main__":
    main()
