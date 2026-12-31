"""/near/ranges from the ultrasonic sensors that look behind the cart, DFRobot SEN0591. NOT BOUGHT, NOT TESTED ON HARDWARE, see docs/near-sensors.md.

    ros2 run cart_sensors near
    ros2 run cart_sensors near --ros-args -p give_address:=2     # once for each sensor, that one alone on the wires: from the factory all are number 1

Out: /near/ranges  sensor_msgs/Range, one message for each sound, header.frame_id near_1 (left) or near_2, its number on the wires, stamped with when the sound went out.
                   inf: it heard no echo. Not a promise that nothing is there: thin poles and slanted boards answer badly
     /near/state   "near_1=ok near_2=ok", or why one is silent; at every change and once a second, kept for whoever comes late

A sensor that doesn't know says nothing. The safety monitor then takes the space behind for not looked at, never for free, and backs more slowly.
"""
from __future__ import annotations

import math
import os
import time
from contextlib import suppress

import rclpy
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import Range
from std_msgs.msg import String

from cart_perception import messages
from cart_sensors import near_core
from cart_sensors.cart_file import sensor
from cart_sensors.serial_port import SerialPort

LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
AGAIN = 1.0                                            # s between two tries to open the port


class NearNode(Node):
    def __init__(self):
        super().__init__("near", start_parameter_services=False)
        known = sensor("near")
        self.path = self.declare_parameter("port", known["port"]).value
        self.new_address = self.declare_parameter("give_address", 0).value
        self.names = [f"near_{k + 1}" for k in range(len(known["poses"]))]       # by their number on the wires
        self.ring, self.port, self.why = None, None, "starting"
        self.said, self.said_at = "", -math.inf
        self.state = self.create_publisher(String, "/near/state", LATCHED)
        self.pub = self.create_publisher(Range, "/near/ranges", qos_profile_sensor_data)
        self.message = Range(radiation_type=Range.ULTRASOUND, field_of_view=math.radians(known["cone_deg"]), min_range=float(known["range_min"]), max_range=float(known["range_max"]))

    def step(self) -> None:
        """One question and its answer, 0.12 s at most"""
        try:
            if self.ring is None:
                self.port = SerialPort(self.path, near_core.BAUD)
                self.ring = near_core.Ring(self.port, self.names)
            heard = self.ring.next()
        except OSError as e:
            if self.port:
                self.port.close()
            self.ring, self.port, self.why = None, None, f"the port does not work: {e}"
            until = time.monotonic() + AGAIN
            while rclpy.ok() and time.monotonic() < until:
                self.say_state()
                time.sleep(.05)
            return
        if heard:
            name, far, when = heard
            self.message.header.frame_id, self.message.range = name, far
            self.message.header.stamp = (self.get_clock().now() - Duration(seconds=time.monotonic() - when)).to_msg()
            self.pub.publish(self.message)
        self.say_state()

    def say_state(self) -> None:
        now = time.monotonic()
        word = " ".join(f"{n}={w}" for n, w in self.ring.why.items()) if self.ring else self.why
        if word != self.said or now - self.said_at > 1.0:
            self.state.publish(String(data=word))
            if word != self.said:
                self.get_logger().info(word)
            self.said, self.said_at = word, now

    def give_address(self) -> bool:
        """The one sensor on the wires, number 1 from the factory, gets another number"""
        port = SerialPort(self.path, near_core.BAUD)
        order = near_core.tell(1, near_core.ADDRESS, self.new_address)
        done = near_core.Ring(port, ["new"])._say(order, len(order)) == order
        port.close()
        print(f"It is number {self.new_address} now." if done else "It did not answer. Is it alone on the wires, and was it number 1?")
        return done


def main():
    os.environ.update(messages.environment())         # over this computer's own loopback only
    rclpy.init()
    node = NearNode()
    with suppress(KeyboardInterrupt):
        if node.new_address:
            raise SystemExit(0 if node.give_address() else 1)
        while rclpy.ok():
            node.step()


if __name__ == "__main__":
    main()
