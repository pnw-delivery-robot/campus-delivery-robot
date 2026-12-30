"""/tof/left and /tof/right from the cart's two curb sensors, Pololu 3415 (ST VL53L1X). NOT TESTED ON HARDWARE, see docs/curb-sensors.md.

    ros2 run cart_sensors tof --ros-args -p measure_flat:=true                   # first, once: the cart still on a flat floor, 10 s. Prints a line for params/cart.yaml
    ros2 run cart_sensors tof --ros-args -p measure_flat:=true -p seconds:=300.0  # the same in the sun: does it see well enough?
    ros2 run cart_sensors tof

In:  /odom       only to see whether the cart rolls while a spot looks too high (dirt on the sensor)
Out: /tof/left, /tof/right   sensor_msgs/LaserScan with two ranges, the near and the far spot on the ground in m, about 17 times a second, stamped with the time when
                             the near one's measurement began. inf: no light came back, which curb_detector takes for a drop
     /tof/state  "left=ok right=ok", or why a side is silent; at every change and once a second, kept for whoever comes late

The answer to every doubt about a sensor is "no ground" twice and then silence: the safety monitor stops the cart at the first and keeps it standing at the second.
"""
from __future__ import annotations

import os
import math
import time
from contextlib import suppress
from pathlib import Path

import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from nav_msgs.msg import Odometry
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String

from cart_perception import messages
from cart_sensors import i2c_bus, reset_pins
from cart_sensors.tof_core import OWN, Door, Flat, Mount, Pair, Rules, Side, expected, judge, sight
from cart_sensors.vl53l1x import ACROSS, FARTHEST, ZONES

LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
PINS = {"left": 25, "right": 12}                       # GPIO numbers of the reset wires in the wiring files of 30 December: the Pi's pins 22 and 32
AGAIN = 1.0                                            # s between two tries to open the bus and the pins
NO_WORD = 0.3                                          # s after which "ok" is no longer true
OLD = 0.2                                              # s
LISTEN = 0.02                                          # s between two looks for /odom while the sensors keep us busy
JUMP = 0.5                                             # s between two /odom that count as one movement
UNKNOWN = "nobody has measured it on a flat floor yet: measure_flat"


def cart() -> dict:
    """sensors.tof of params/cart.yaml. `flat` may be added there: flat: {left: top 0.447 0.667, right: top 0.447 0.667}, as measure_flat prints it"""
    return yaml.safe_load((Path(get_package_share_directory("cart_description")) / "params/cart.yaml").read_text())["sensors"]["tof"]


class TofNode(Node):
    def __init__(self):
        super().__init__("tof", start_parameter_services=False)
        known = cart()
        ask = lambda name, value: self.declare_parameter(name, value).value
        self.bus_path = ask("bus", i2c_bus.PATH)
        self.gpio = {side: ask(f"reset_{side}", pin) for side, pin in PINS.items()}
        self.measuring, self.seconds = ask("measure_flat", False), ask("seconds", 10.0)
        said = {side: ask(side, str(known.get("flat", {}).get(side, ""))) for side in OWN}       # "top 0.447 0.667": which part sees the near spot, near, far
        pose, offset = known["poses"][0], math.radians(known["zone_offset_deg"])
        self.seat = pose[2], pose[4], offset           # height, pitch, and half the angle between the two spots
        self.rules, self.why = {}, dict.fromkeys(OWN, "starting")
        for side, text in said.items():
            self.rules[side], self.why[side] = self._rules(text)
        self.bus, self.pins, self.listened = None, None, 0.0
        self.good_at = dict.fromkeys(OWN, -math.inf)
        self.way, self.rolled_at, self.said, self.said_at = 0.0, -math.inf, "", -math.inf
        self.state = self.create_publisher(String, "/tof/state", LATCHED)
        self.pub, self.message = {}, {}
        for side in OWN if not self.measuring else ():
            self.pub[side] = self.create_publisher(LaserScan, f"/tof/{side}", qos_profile_sensor_data)
            self.message[side] = LaserScan(angle_min=-offset, angle_max=offset, angle_increment=2 * offset, range_min=.04, range_max=FARTHEST)
            self.message[side].header.frame_id = f"tof_{side}"
        self.create_subscription(Odometry, "/odom", self._odom, qos_profile_sensor_data)

    def _rules(self, text: str) -> tuple[Rules | None, str]:
        """None, and why: that side stays silent until somebody starts the program with other numbers"""
        if not text:
            return None, UNKNOWN
        try:
            return Rules(Mount(Flat.from_text(text), *self.seat)), "starting"
        except (ValueError, ZeroDivisionError) as e:
            return None, f"its flat floor is wrong: {e}"

    def _odom(self, m: Odometry) -> None:
        now, speed = time.monotonic(), m.twist.twist.linear.x
        if now - self.rolled_at < JUMP and math.isfinite(speed):
            self.way += max(0.0, speed) * (now - self.rolled_at)
        self.rolled_at = now

    # ---- the sensors
    def open(self) -> bool:
        try:
            self.pins = self.pins or reset_pins.ResetPins(self.gpio)
            self.bus = i2c_bus.I2cBus(self.bus_path)
        except OSError as e:
            self.why = dict.fromkeys(OWN, f"the Pi's side does not work: {e}")
            return False
        door = Door()
        zones = {side: tuple(ZONES) if self.measuring else (rules.mount.flat.zone, ACROSS[rules.mount.flat.zone]) for side, rules in self.rules.items() if self.measuring or rules}
        self.sides = {side: Side(side, self.bus, self.pins, door, z) for side, z in zones.items()}
        self.next = {side: (0.0, s.run()) for side, s in self.sides.items()}
        return True

    def step(self) -> None:
        """Lets the side go on whose time has come, or waits for it, 0.05 s at most"""
        if not self.next:
            rclpy.spin_once(self, timeout_sec=.05)
            return
        side = min(self.next, key=lambda s: self.next[s][0])
        due, run = self.next[side]
        wait = due - time.monotonic()
        if wait > .004 or time.monotonic() - self.listened > LISTEN:
            rclpy.spin_once(self, timeout_sec=max(0.0, min(wait - .002, .05)))
            self.listened = time.monotonic()
        elif wait > 0:
            time.sleep(wait)
        else:
            self.next[side] = time.monotonic() + next(run), run

    # ---- out
    def publish(self) -> None:
        for name, side in self.sides.items():
            while side.rounds:
                when, echoes = side.rounds.pop(0)
                if pair := self.rules[name].pair(when, echoes, self.way):
                    self._send(name, pair)
            self.why[name] = self.rules[name].why or side.why

    def _send(self, name: str, pair: Pair) -> None:
        m, age = self.message[name], time.monotonic() - pair.when
        if age > OLD:                                  # the computer stood still since
            return
        m.header.stamp = (self.get_clock().now() - Duration(seconds=age)).to_msg()
        m.ranges = [pair.near, pair.far]
        self.pub[name].publish(m)
        if self.sides[name].proof == 0:
            self.good_at[name] = time.monotonic()

    def say_state(self) -> None:
        now = time.monotonic()
        word = " ".join(f"{s}={'ok' if now - self.good_at[s] < NO_WORD else self.why[s]}" for s in OWN)
        if word != self.said or now - self.said_at > 1.0:
            self.state.publish(String(data=word))
            if word != self.said:
                self.get_logger().info(word)
            self.said, self.said_at = word, now

    def run(self) -> None:
        while rclpy.ok():
            if self.bus is None and not self.open():
                self.say_state()
                rclpy.spin_once(self, timeout_sec=AGAIN)
                continue
            self.step()
            self.publish()
            self.say_state()

    # ---- the flat floor
    def measure(self) -> bool:
        """Prints the line for params/cart.yaml. False when a side could not be measured"""
        if not self.open():
            print(self.why["left"])
            return False
        until = time.monotonic() + self.seconds
        while rclpy.ok() and time.monotonic() < until:
            self.step()
        said = {name: self._floor(side) for name, side in self.sides.items()}
        flats, lines = {n: f for n, (f, _) in said.items() if f}, [f"  {n}: {text}" for n, (_, text) in said.items()]
        print("\n".join(([f"flat: {{{', '.join(f'{n}: {f}' for n, f in flats.items())}}}"] if flats else []) + lines))
        return len(flats) == len(OWN)

    def _floor(self, side: Side) -> tuple[Flat | None, str]:
        rounds, should = [echoes for _, echoes in side.rounds], expected(*self.seat)
        if not rounds:
            return None, f"refused, {side.why}"
        try:
            flat = judge(rounds, *self.seat)
        except ValueError as e:
            return None, f"refused, {e}\n" + "\n".join(f"    {zone}: {sight(rounds, zone)}" for zone in ZONES)
        near, far = (sight(rounds, zone) for zone in (flat.zone, ACROSS[flat.zone]))
        return flat, (f"{len(rounds)} rounds; the drawing says {should[0]:.3f} and {should[1]:.3f} m; sees well enough here: {'yes' if near.enough and far.enough else 'NO'}\n"
                      f"    near: {near}\n    far: {far}")


def main():
    os.environ.update(messages.environment())       # over this computer's own loopback only: nobody who listens can hold it up
    rclpy.init()
    node = TofNode()
    with suppress(KeyboardInterrupt):                  # the launch file ends it this way
        if node.measuring:
            raise SystemExit(0 if node.measure() else 1)
        node.run()


if __name__ == "__main__":
    main()
