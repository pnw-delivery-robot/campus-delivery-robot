"""The 20 Hz motor loop of cart_base with a pretend RoboClaw, and how late each turn came. NEVER ON HARDWARE.

    python motor_loop.py OUT        # run.py starts it. Writes OUT/motor.txt: "when seconds-between-two-turns"

No program on main joins cart_base to ROS yet. This stands in for it: the same Driver, the pulse for relay K8 in the same loop, as
heartbeat.py asks. The USB line's waiting is a sleep of WIRE seconds a turn: a guess, 8 questions and answers at about 1 ms each.
"""
import sys
import time
from contextlib import suppress
from pathlib import Path

import rclpy
import yaml
from geometry_msgs.msg import Twist
from rclpy.clock import Clock, ClockType
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "cart_base"), str(REPO / "cart_base" / "test")]
from cart_base.roboclaw_core import Config, Driver  # noqa: E402 - found through the path above
from fake_roboclaw import FakeRoboClaw  # noqa: E402 - found through the path above

TURN, WIRE = 0.05, 0.008


class MotorLoop(Node):
    def __init__(self, out: Path):
        super().__init__("motor_loop")
        self.claw = FakeRoboClaw()
        self.driver = Driver(self.claw, Config.from_params(yaml.safe_load((REPO / "params" / "cart.yaml").read_text(encoding="utf-8"))))
        self.driver.start()
        self.file, self.last, self.pin = out.open("w", encoding="utf-8"), None, 0
        self.create_subscription(Twist, "/cmd_vel", lambda m: self.driver.command(m.linear.x, m.angular.z, time.monotonic()), 10)
        self.create_timer(TURN, self._turn, clock=Clock(clock_type=ClockType.STEADY_TIME))

    def _turn(self):
        now = time.monotonic()
        between = TURN if self.last is None else now - self.last
        self.claw.step(between)
        self.driver.tick(now)
        self.claw.log.clear()                          # the pretend RoboClaw keeps every message it ever got
        time.sleep(WIRE)
        self.pin = 1 - self.pin
        self.file.write(f"{now:.4f} {between:.4f}\n")
        self.last = now


def main():
    rclpy.init()
    loop = MotorLoop(Path(sys.argv[1]) / "motor.txt")
    with suppress(KeyboardInterrupt, ExternalShutdownException):      # run.py ends it this way
        rclpy.spin(loop)
    loop.file.close()


if __name__ == "__main__":
    main()
