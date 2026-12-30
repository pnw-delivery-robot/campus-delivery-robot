"""/imu from the cart's tilt sensor, an Adafruit BNO085. NOT TESTED ON HARDWARE, see docs/tilt-sensor.md.

    ros2 run cart_sensors imu                                                    # over I2C, as the wiring is drawn
    ros2 run cart_sensors imu --ros-args -p reader:=rvc -p yaw_left:=1           # over one serial wire; 1 or -1 is found on the bench
    ros2 run cart_sensors imu --ros-args -p measure_level:=true                  # the cart standing still on a flat floor, 5 s

Out: /imu        sensor_msgs/Imu, 100 a second, stamped with the time of the measurement. Orientation in base_link axes; its yaw has no north,
                 starts at 0 with the chip and drifts slowly. With I2C also the turning rate (rad/s); acceleration (m/s2) has gravity in it
     /imu/state  "ok", or why nothing goes out; at every change and once a second, kept for whoever comes late

Silence is the answer to every doubt (imu_core.py): the wheels' program stops /odom without /imu, and the safety monitor stops the cart without /odom.
The program tries the sensor again every second by itself.
"""
from __future__ import annotations

import os
import math
import time
from contextlib import suppress
from pathlib import Path
from statistics import fmean

import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from rclpy.duration import Duration
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import Imu
from std_msgs.msg import String

from cart_perception import messages
from cart_sensors import imu_i2c, imu_rvc
from cart_sensors.imu_core import G, Gate, Reading, mounting, to_rpy

LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
SERIAL = "/dev/ttyAMA3"                                # the Pi 5's pin 21 (receive) with dtoverlay=uart3-pi5: 8 and 10 are the motor board's
AGAIN = 1.0                                            # s between two tries to open the sensor
USELESS = 2.0                                          # s open without one usable reading: open it anew
NO_WORD = 0.1                                          # s after which "ok" is no longer true
# Variances, from the data sheet's figure 6-14: 2.5 degrees off level when it moves, 3.1 degrees/s, 0.3 m/s2. A yaw without north can be anything
LEVEL_VAR, YAW_VAR, GYRO_VAR, ACCEL_VAR = math.radians(2.5)**2, math.pi**2, math.radians(3.1)**2, .3**2
MEASURE, STILL = 5.0, math.radians(0.3)                # s, and rad between the most and the least while measuring


def cart() -> dict:
    """sensors.imu of params/cart.yaml. level_deg and chip_deg may be added there once they are measured"""
    return yaml.safe_load((Path(get_package_share_directory("cart_description")) / "params/cart.yaml").read_text())["sensors"]["imu"]


class ImuNode(Node):
    def __init__(self):
        super().__init__("imu", start_parameter_services=False)
        known = cart()
        ask = lambda name, value: self.declare_parameter(name, value).value
        kind = ask("reader", "i2c")                    # i2c or rvc
        port, bus = ask("port", SERIAL), ask("bus", imu_i2c.PATH)
        yaw_left = ask("yaw_left", int(known.get("yaw_left", 0)))       # rvc only: 1 or -1 once somebody has turned the board by hand; 0 keeps it silent
        chip = ask("chip_deg", [float(v) for v in known.get("chip_deg", (0, 0, 0))])          # roll, pitch, yaw of the chip's x, y, z seen from the cart's
        level = ask("level_deg", [float(v) for v in known.get("level_deg", (0, 0))])          # roll, pitch from measure_level
        self.measuring = ask("measure_level", False)
        if kind not in ("i2c", "rvc"):
            raise SystemExit(f"reader is i2c or rvc, not {kind}")
        self.open = (lambda: imu_i2c.I2cReader(imu_i2c.I2cBus(bus))) if kind == "i2c" else lambda: imu_rvc.RvcReader(port, yaw_left)
        self.reader, self.why, self.said, self.said_at = None, "starting", "", -math.inf
        self.good_at = -math.inf                       # when the last one went out
        self.state = self.create_publisher(String, "/imu/state", LATCHED)
        self.pub = None if self.measuring else self.create_publisher(Imu, "/imu", qos_profile_sensor_data)
        self.message = Imu()
        self.message.header.frame_id = "imu"
        self.message.orientation_covariance[[0, 4, 8]] = LEVEL_VAR, LEVEL_VAR, YAW_VAR
        try:
            if kind == "rvc":
                imu_rvc.Parser(yaw_left)
            base = mounting(known["pose"], [math.radians(v) for v in chip], [0.0, 0.0] if self.measuring else [math.radians(v) for v in level])
        except (ValueError, TypeError) as e:
            self.gate, self.why = None, str(e)         # it stays silent and says so until somebody starts it with other numbers
        else:
            self.gate = Gate(base, time.monotonic())

    # ---- in
    def readings(self) -> list[Reading]:
        """The readings that may go out, after waiting 0.05 s at most (1 s without a sensor)"""
        if self.gate is None:
            self._pause(AGAIN)
            return []
        now = time.monotonic()
        if self.reader is None:
            try:
                self.reader, self.opened = self.open(), time.monotonic()
            except OSError as e:
                self.why = f"no tilt sensor: {e}"
                self._pause(AGAIN)
                return []
            self.gate.restart("just opened", time.monotonic())
        elif now - max(self.good_at, self.opened) > USELESS:
            self._drop(f"nothing usable for {USELESS:.0f} s ({self.gate.why or 'no word from the chip'})")
            return []
        out = []
        try:
            for item in self.reader.read():
                now = time.monotonic()
                if isinstance(item, str):
                    self.gate.restart(item, now)
                elif good := self.gate.take(item, now):
                    out.append(good)
        except OSError as e:
            self._drop(f"lost the tilt sensor: {e}")
        else:
            self.why = self.gate.why or "no word from the chip"
        return out

    def _drop(self, why: str) -> None:
        self.reader.close()
        self.reader, self.why = None, why
        self._pause(AGAIN)

    def _pause(self, seconds: float) -> None:
        self.say_state()
        until = time.monotonic() + seconds
        while rclpy.ok() and time.monotonic() < until:
            time.sleep(.05)

    # ---- out
    def publish(self, r: Reading) -> None:
        m = self.message
        m.header.stamp = (self.get_clock().now() - Duration(seconds=time.monotonic() - r.when)).to_msg()
        m.orientation.w, m.orientation.x, m.orientation.y, m.orientation.z = r.q
        for vector, values, spread, var in ((m.angular_velocity, r.gyro, m.angular_velocity_covariance, GYRO_VAR),
                                            (m.linear_acceleration, r.accel, m.linear_acceleration_covariance, ACCEL_VAR)):
            vector.x, vector.y, vector.z = values or (0.0, 0.0, 0.0)
            spread[0] = var if values else -1.0        # -1: "we don't have this", as sensor_msgs/Imu asks for
            spread[4] = spread[8] = var if values else 0.0
        self.pub.publish(m)
        self.good_at = time.monotonic()

    def say_state(self) -> None:
        now = time.monotonic()
        word = "ok" if now - self.good_at < NO_WORD else self.why
        if word != self.said or now - self.said_at > 1.0:
            self.state.publish(String(data=word))
            if word != self.said:
                self.get_logger().info(word)
            self.said, self.said_at = word, now

    def run(self) -> None:
        while rclpy.ok():
            for r in self.readings():
                self.publish(r)
            self.say_state()

    # ---- the tilt zero
    def measure(self) -> bool:
        """Prints the numbers to put into params/cart.yaml. False when the cart moved, or no reading came for 20 s"""
        got, began = [], time.monotonic()
        while rclpy.ok() and time.monotonic() - began < 20 and not (got and got[-1].when - got[0].when > MEASURE):
            more = self.readings()
            self.good_at = time.monotonic() if more else self.good_at
            got += more
            self.say_state()
        if len(got) < 2 or got[-1].when - got[0].when < MEASURE:
            print("Not enough readings:", self.why)
            return False
        print(report := level_report(got))
        return report.startswith("level_deg")


def longest_repeat(got: list[Reading]) -> float:
    """s, the longest time without any change in the numbers"""
    longest, since = 0.0, got[0].when
    for a, b in zip(got, got[1:]):
        since = since if a[2:] == b[2:] else b.when
        longest = max(longest, b.when - since)
    return longest


def level_report(got: list[Reading]) -> str:
    angles = [to_rpy(r.q) for r in got]
    if max(max(a) - min(a) for a in list(zip(*angles))[:2]) > STILL or math.dist(angles[0], angles[-1]) > 2 * STILL:
        return "It moved while measuring. Nobody touches the cart; then once more."
    roll, pitch = (math.degrees(fmean(a)) for a in list(zip(*angles))[:2])
    if max(abs(roll), abs(pitch)) > 5:
        return f"Refused: roll {roll:.2f}, pitch {pitch:.2f} degrees. Over 5 the board is mounted wrongly or the floor slopes."
    x, y, z = (fmean(a) / G for a in zip(*(r.accel or (math.nan,) * 3 for r in got)))
    return (f"level_deg: [{roll:.2f}, {pitch:.2f}]\n"
            f"  gravity itself says roll {math.degrees(math.atan2(y, z)):.2f}, pitch {math.degrees(math.atan2(-x, z)):.2f} degrees and {math.hypot(x, y, z):.3f} g\n"
            f"  {(len(got) - 1) / (got[-1].when - got[0].when):.1f} readings a second; the same numbers for {longest_repeat(got):.2f} s at most (over 1.0 s stops the cart)")


def main():
    os.environ.update(messages.environment())       # over this computer's own loopback only: nobody who listens can hold it up
    rclpy.init()
    node = ImuNode()
    with suppress(KeyboardInterrupt):                  # the launch file ends it this way
        if node.measuring:
            raise SystemExit(0 if node.measure() else 1)
        node.run()


if __name__ == "__main__":
    main()
