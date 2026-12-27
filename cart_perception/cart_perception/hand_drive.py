"""Driving by hand: the gamepad's commands, and the lock that keeps autonomy out until a person lets it back in.

    /joy (joy_node)  ->  /cmd_vel_joy (Twist, the mux's highest priority)
                         /drive/auto_locked (Bool, 20 Hz: the mux's lock on autonomy; if this node dies the mux
                                             locks autonomy by itself after half a second)
                         /drive/inch (Bool, 20 Hz: the safety monitor's short distances, while the inch button is held)
                         /drive/creep (Bool, 20 Hz: a person creeps the cart along while a LiDAR is silent, creep button held)
                         /drive/mode (String: "hand:walk", "hold:pad-lost", "auto", ... for people and the laptop)
                         /drive/pad (String: whether this pad may drive, why not, and which pads are here)
    /perception/safety (String) -> a silent required sensor ends autonomy, until a person says "go again" (hand.py, rule 5)
    /drive/resume (Empty): autonomy may drive again     /drive/hold (Empty): stop and hold (a laptop button; NOT an E-stop)
    /cmd_vel_key (Twist): the keyboard drove, so autonomy waits for a resume as well

It replaces teleop_twist_joy, which keeps driving on a repeated last message and hands the cart to autonomy as soon
as the pad goes quiet. The rules are in cart_perception/hand.py, which pad may drive in cart_perception/pads.py: the one
in gamepad.yaml, once tools/check_pad.py has checked its buttons. From any other pad every message is thrown away.
Time is the computer's steady clock.
"""
import time

import rclpy
from geometry_msgs.msg import Twist
from rclpy.clock import Clock, ClockType
from rclpy.node import Node
from sensor_msgs.msg import Joy
from std_msgs.msg import Bool, Empty, String

from cart_perception import core, hand, pads


class HandDriveNode(Node):
    def __init__(self):
        super().__init__("hand_drive")
        defaults = hand.Pad()
        values = {}
        for name, default in vars(defaults).items():
            default = list(default) if isinstance(default, tuple) else default
            value = self.declare_parameter(name, default).value
            values[name] = tuple(value) if isinstance(default, list) else value
        if self.declare_parameter("pad_link", "bluetooth").value == "usb":
            values["still_timeout"] = 0.0       # a pulled cable removes the pad at once; nothing can freeze unseen
        self.drive = hand.HandDrive(hand.Pad(**values))
        self.gate = pads.Gate(**{key: self.declare_parameter(name, default).value for name, key, default in (
            ("pad_name", "name", ""), ("pad_uniq", "uniq", ""), ("pad_id", "id", ""), ("pad_checked", "checked", False),
            ("input_root", "root", "/"))})      # input_root: a made-up /sys and /proc, for the tests
        self.pad_ok, self.pad_why, self.looked_at, self.joy_at = False, None, -1e9, -1e9
        self.age = core.DataAge()
        self.said, self.crowd = None, False
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel_joy", 10)
        self.lock_pub = self.create_publisher(Bool, "/drive/auto_locked", 10)
        self.inch_pub = self.create_publisher(Bool, "/drive/inch", 10)
        self.creep_pub = self.create_publisher(Bool, "/drive/creep", 10)
        self.mode_pub = self.create_publisher(String, "/drive/mode", 10)
        self.why_pub = self.create_publisher(String, "/drive/pad", 10)
        self.create_subscription(Joy, "/joy", self._joy, 10)
        self.create_subscription(String, "/perception/safety", lambda m: self.drive.safety(m.data, time.monotonic()), 10)
        self.create_subscription(Twist, "/cmd_vel_key", lambda _: self.drive.key(time.monotonic()), 10)
        self.create_subscription(Empty, "/drive/resume", self._resume, 10)
        self.create_subscription(Empty, "/drive/hold", lambda _: self.drive.ask_hold(time.monotonic()), 10)
        # the steady clock: a timer on ROS time stands still with use_sim_time and no simulator
        self.create_timer(0.05, self._tick, clock=Clock(clock_type=ClockType.STEADY_TIME))

    def _look(self, now):
        """Which pad is behind /joy? Twice a second, and before the first message after a gap is believed."""
        self.looked_at = now
        self.pad_ok, why = self.gate.look()
        self.drive.refused = not self.pad_ok
        if why != self.pad_why:
            self.get_logger().info(why)
            self.pad_why = why
        self.why_pub.publish(String(data=why))

    def _joy(self, m):
        # Two joy_nodes (the launch file started twice, say) take turns on /joy. A dead pad's repeated "held" between an
        # idle pad's "let go" would look like a thumb pressing again and again, so with two of them no pad drives.
        crowd = self.count_publishers("/joy") > 1
        if crowd != self.crowd:
            self.get_logger().warning("more than one program sends /joy: no pad may drive" if crowd else "one /joy sender again")
            self.crowd = crowd
        if crowd:
            return
        now = time.monotonic()
        if now - self.joy_at > self.drive.pad.joy_timeout:
            self._look(now)
        self.joy_at = now
        if not self.pad_ok:
            return
        age = self.age.update(m.header.stamp, self.get_clock().now().nanoseconds * 1e-9)
        self.drive.joy(m.axes, m.buttons, age, now)
        self._tick()

    def _resume(self, _):
        now = time.monotonic()
        if not self.drive.ask_resume(now):
            self.get_logger().warning("not yet: a required sensor is silent. Press again when it is back" if not self.drive.sensors(now) else
                                      "resume refused: someone drives by hand, or the key was held down (let go, wait a second, press once)")

    def _tick(self):
        now = time.monotonic()
        if now - self.looked_at >= 0.5:
            self._look(now)
        cmd, locked, inch = self.drive.tick(now)
        if cmd is not None:
            out = Twist()
            out.linear.x, out.angular.z = float(cmd[0]), float(cmd[1])
            self.cmd_pub.publish(out)
        self.lock_pub.publish(Bool(data=locked))
        self.inch_pub.publish(Bool(data=inch))
        self.creep_pub.publish(Bool(data=self.drive.creeping))
        status = self.drive.status(now)
        self.mode_pub.publish(String(data=status))
        if status != self.said:
            self.get_logger().info(status)
            self.said = status


def main():
    rclpy.init()
    rclpy.spin(HandDriveNode())
