"""The program `wheels`: the motor board as ROS topics. The thinking is in wheels.py and odometry.py. NOT TESTED ON HARDWARE, see README.md.

In:  /imu           the tilt sensor's orientation and yaw rate (sensor_msgs/Imu, 100 Hz)
     /cmd_vel       only with drive:=true, from the safety monitor and nobody else (geometry_msgs/Twist)
     /drive/mode    only with drive:=true, hand_drive's word on who drives: by itself only after the brake test (std_msgs/String)
     /cmd_vel_key   only with drive:=true: that somebody drives from the keyboard, not what it says (geometry_msgs/Twist)
     /perception/safety   only with drive:=true: the brake test pushes only with nothing in front (std_msgs/String)
     /drive/auto_locked  from hand_drive: without remote_stop:=true the wheels obey only while the autopilot is locked out (by_hand.py)
Out: /odom          distance by the wheels, heading by the gyro, 20 Hz (nav_msgs/Odometry, odom -> base_link), stamped when the counts were read
     /tf            the same as a transform
     /wheels/state  what it does, or why it says nothing; kept for whoever comes late, repeated every second (std_msgs/String)
     /drive/hold    locks the autopilot again when somebody lets it in without the remote stop, or without a good brake test, which then begins (std_msgs/Empty)
Asks: /wheels/reset (std_srvs/Trigger): a person ends a fault, cart standing still
      /wheels/test_brakes (std_srvs/Trigger): the brake test without a press of Start, for the bench
When in doubt it sends no /odom and no /tf: the safety monitor then stops the cart after 0.3 s.
"""
from __future__ import annotations

import math
import os
import re
import signal
import time
from contextlib import suppress
from pathlib import Path

import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from cart_sensors.serial_port import SerialPort
from geometry_msgs.msg import TransformStamped, Twist
from nav_msgs.msg import Odometry
from rcl_interfaces.msg import ParameterDescriptor
from rclpy.clock import Clock, ClockType
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
from rclpy.time import Time
from sensor_msgs.msg import Imu
from std_msgs.msg import Bool, Empty, String
from std_srvs.srv import Trigger
from tf2_msgs.msg import TFMessage

from cart_base.brake_memory import BrakeMemory
from cart_base.by_hand import WHY, ByHand
from cart_base.odometry import NOT_MEASURED
from cart_base.roboclaw_core import Config
from cart_base.stop_loop import Board, StopLoop
from cart_base.wheels import Wheels

LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
IMU = QoSProfile(depth=50, reliability=ReliabilityPolicy.BEST_EFFORT)       # half a second: a silent board holds the loop up for some 0.1 s
SD_V, SD_W, SD_SIDE = .03, .02, .02                    # m/s, rad/s, m/s: guesses. SIDE: the tyres hold, so it hardly slides sideways


class WheelsNode(Node):
    def __init__(self):
        super().__init__("wheels")
        port = self.declare_parameter("port", "/dev/ttyAMA0").value         # the Pi's pins 8 and 10, as the wiring of 30 December has it
        baud = self.declare_parameter("baud", 115200).value                 # has to be what is saved in the board; USB takes any
        sign = tuple(self.declare_parameter("sign", [1, 1]).value)          # left, right; -1 where the motor sits mirrored
        drive = self.declare_parameter("drive", False).value
        cart = self.declare_parameter("cart_file", "").value or Path(get_package_share_directory("cart_description")) / "params/cart.yaml"
        if len(sign) != 2 or any(s not in (1, -1) for s in sign):
            raise ValueError(f"sign is {sign}, but it has to be two numbers, each 1 or -1")
        cfg = Config.from_params(yaml.safe_load(Path(cart).read_text()), sign=sign)
        loop = StopLoop(Board()) if self.declare_parameter("stop_loop", True).value else None        # false: on the bench, without that circuit
        self.by_hand = ByHand(self.declare_parameter("remote_stop", False, ParameterDescriptor(read_only=True)).value)      # `ros2 param set` would change nothing
        kept = self.declare_parameter("brake_file", "").value or "~/.cart/brakes.json"         # what the last brake test found: a restart must not forget it
        self.wheels = Wheels(lambda: SerialPort(port, baud), cfg, self._clocks, drive, loop, BrakeMemory(kept))
        self.said, self.said_at = "", -math.inf
        self.odom = self.create_publisher(Odometry, "/odom", 20)
        self.tf = self.create_publisher(TFMessage, "/tf", 20)
        self.state = self.create_publisher(String, "/wheels/state", LATCHED)
        self.create_subscription(Imu, "/imu", self._imu, IMU)
        self.create_service(Trigger, "/wheels/reset", self._reset)
        if drive:
            self.create_subscription(Twist, "/cmd_vel", self._command, 1)
            self.create_subscription(Bool, "/drive/auto_locked", self._lock, 10)
            self.create_subscription(String, "/drive/mode", self._mode, 1)
            self.create_subscription(Twist, "/cmd_vel_key", lambda _: self.wheels.key(), 1)
            self.create_subscription(String, "/perception/safety", lambda m: self.wheels.safety(m.data), 1)
            self.hold, self.held_at = self.create_publisher(Empty, "/drive/hold", 10), -math.inf
            self.create_service(Trigger, "/wheels/test_brakes", self._test_brakes)
        self.get_logger().warning(
            f"NEVER TESTED ON HARDWARE. drive is {str(drive).lower()}: " + ("THE WHEELS OBEY /cmd_vel. " if drive else "/cmd_vel is not listened to, the wheels are told to stand. ")
            + f"{self.by_hand.words(-math.inf) if self.by_hand.may_drive_itself else WHY}. " + ("" if loop else "NO STOP LOOP: this program can't cut the motors and does not see a brake coil that fails. ")
            + "NOT CONNECTED: the roll watch. Wheels in the air, a hand on the red button.")
        # the steady clock: one that is set right, or stands still, must not hold up the stop
        self.create_timer(0.025, self._tick, clock=Clock(clock_type=ClockType.STEADY_TIME))
        self.half = False

    def _clocks(self) -> tuple[float, float]:
        return self.get_clock().now().nanoseconds * 1e-9, time.monotonic()

    # ---- what comes in
    def _imu(self, m):
        q = m.orientation
        known, has_rate = m.orientation_covariance[0] != -1, m.angular_velocity_covariance[0] != -1      # -1: "I don't have this", by the message's own rules
        self.wheels.turn(m.header.stamp.sec + m.header.stamp.nanosec * 1e-9, (q.x, q.y, q.z, q.w) if known else (0.0,) * 4,
                         m.angular_velocity.z if has_rate else None)
        self._send()

    def _command(self, m):
        self.wheels.command(*self.by_hand.allows(m.linear.x, m.angular.z, time.monotonic()))

    def _lock(self, m):
        now = time.monotonic()
        ask = self.by_hand.lock(m.data, now)
        if self.by_hand.closed(now):
            self.wheels.command(*self.by_hand.allows(0.0, 0.0, now))
        if ask:
            self.hold.publish(Empty())
            self.get_logger().warning(WHY)

    def _reset(self, _, answer):
        answer.success, answer.message = self.wheels.reset()
        self.get_logger().warning(f"a person asked for a reset: {answer.message}")
        return answer

    def _mode(self, m):
        """Without the remote stop a press of Start is refused above, so it begins no brake test either"""
        self.wheels.mode(m.data if self.by_hand.may_drive_itself else m.data.replace("auto", "hold", 1))

    def _test_brakes(self, _, answer):
        answer.success, answer.message = self.wheels.test_brakes()
        return answer

    def _untested(self):
        """hand_drive needs a moment to answer. A second ask could take the cart from a person who just grabbed it"""
        if self.wheels.wants_hold and time.monotonic() - self.held_at > .3:
            self.held_at = time.monotonic()
            self.hold.publish(Empty())

    def _tick(self):
        self.half = not self.half
        if self.half:
            self.wheels.between()
            return
        self.wheels.tick()
        self._untested()
        self._send()
        now = time.monotonic()
        words = " | ".join(filter(None, (self.wheels.words(), self.by_hand.words(now) if self.wheels.drive else "")))
        kind = re.sub(r"[-+.\d]+", "", words)            # without its numbers: "silent for 1.2 s" and "for 1.3 s" are one message
        if kind != self.said or now - self.said_at >= 1:
            if kind != self.said:
                self.get_logger().info(words)
            self.said, self.said_at = kind, now
            self.state.publish(String(data=words))

    # ---- what goes out
    def _send(self):
        for p in self.wheels.odometry.take():
            o = Odometry()
            o.header.stamp, o.header.frame_id, o.child_frame_id = Time(nanoseconds=round(p.stamp * 1e9)).to_msg(), "odom", "base_link"
            o.pose.pose.position.x, o.pose.pose.position.y = p.x, p.y
            o.pose.pose.orientation.z, o.pose.pose.orientation.w = math.sin(p.heading / 2), math.cos(p.heading / 2)
            o.twist.twist.linear.x, o.twist.twist.angular.z = p.v, p.w
            o.pose.covariance = diagonal(p.sd_way**2, p.sd_way**2, NOT_MEASURED, NOT_MEASURED, NOT_MEASURED, p.sd_heading**2)
            o.twist.covariance = diagonal(SD_V**2, SD_SIDE**2, NOT_MEASURED, NOT_MEASURED, NOT_MEASURED, SD_W**2)
            t = TransformStamped(header=o.header, child_frame_id="base_link")
            t.transform.translation.x, t.transform.translation.y, t.transform.rotation = p.x, p.y, o.pose.pose.orientation
            self.odom.publish(o)
            self.tf.publish(TFMessage(transforms=[t]))


def diagonal(*d) -> list[float]:
    """The 6 x 6 covariance of a message"""
    return [float(d[i // 7]) if i % 7 == 0 else 0.0 for i in range(36)]


def go_first() -> str:
    """Before every ordinary program on this computer: K8 lets go when the pulses are late. "" or why not"""
    try:
        os.sched_setscheduler(0, os.SCHED_FIFO, os.sched_param(20))
    except (PermissionError, OSError) as e:
        return f"no real-time priority ({e}): other programs can hold up the pulses, and the cart then stops for nothing"
    return ""


def main():
    rclpy.init()
    node = WheelsNode()
    if why := go_first():
        node.get_logger().warning(why)
    asked = False
    try:
        with suppress(KeyboardInterrupt, ExternalShutdownException):      # the launch file ends it this way
            rclpy.spin(node)
        asked = True
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)    # a second Ctrl-C must not cut the stop short
        if not asked:                                   # it fell over something of its own: the brakes first
            node.wheels.cut()
        for _ in range(16 if asked else 0):             # 0.4 s: down from top speed at the driver's own ramp. Killed hard: K8 without pulses, and the board's timeout
            node.wheels.stop() if _ % 2 == 0 else node.wheels.between()
            time.sleep(0.025)
        node.wheels.port.close()
        if node.wheels.loop:
            node.wheels.loop.board.close()
        node.wheels.memory.wait()                       # last: a card that hangs must not keep the relay's pin


if __name__ == "__main__":
    main()
