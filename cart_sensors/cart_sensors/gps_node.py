"""Where the cart's GPS receiver (Waveshare board with the Quectel LG290P, on USB) puts the antenna. The thinking is in gps_fix.py.
NOT TESTED ON HARDWARE: only with a pretend receiver.

Out: /gps          the antenna in campus metres, frame "map" (geometry_msgs/PoseWithCovarianceStamped), stamped with the time of the measurement; variance under
                   0.1 m2 only when it is known to centimetres. 5 a second, or nothing: silence means "I don't know"
     /gps/fix      latitude and longitude as the receiver gave them, with its own estimate (sensor_msgs/NavSatFix)
     /gps/state    one line for people, once a second (std_msgs/String): "fixed 0.02 m, 24 satellites, corrections 1.2 s old", "silent: no fix"
In:  /gps/corrections  RTCM 3 messages for the receiver (std_msgs/UInt8MultiArray), because only one program can hold the port. /rtcm takes the same
                   as rtcm_msgs/Message, the way the ready-made ntrip_client sends it, when that package is installed. Nothing sends either yet.
"""
from __future__ import annotations

import time
from contextlib import suppress
from typing import BinaryIO

import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from rclpy.time import Time
from sensor_msgs.msg import NavSatFix, NavSatStatus
from std_msgs.msg import String, UInt8MultiArray

from cart_sensors.gps_fix import Fix, Receiver
from cart_sensors.gps_replay import Replay
from cart_sensors.nmea import rtcm
from cart_sensors.serial_port import SerialPort

LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
UNKNOWN = 1e6                                          # variance of the height and the angles, which nobody measures here
LOOK = 0.04                                            # s between two looks at the port
BITE = 1000                                            # bytes written at one look, 25000 a second: a port takes only some thousand at once, and one that is full counts as lost
OLD = 20000                                            # bytes of corrections that wait: more is a backlog of old ones, worth nothing
STATUS = {4: NavSatStatus.STATUS_GBAS_FIX, 5: NavSatStatus.STATUS_GBAS_FIX, 2: NavSatStatus.STATUS_SBAS_FIX, 1: NavSatStatus.STATUS_FIX}
SATELLITES = NavSatStatus.SERVICE_GPS | NavSatStatus.SERVICE_GLONASS | NavSatStatus.SERVICE_COMPASS | NavSatStatus.SERVICE_GALILEO


class GpsNode(Node):
    def __init__(self):
        super().__init__("gps")
        self.path = self.declare_parameter("port", "/dev/ttyACM0").value              # better its name under /dev/serial/by-id: the motor board is a ttyACM too
        self.baud = self.declare_parameter("baud", 460800).value                      # what the board comes with
        self.replay = self.declare_parameter("replay", "").value                      # a file of raw bytes instead of the port
        record = self.declare_parameter("record", "").value                           # write the raw bytes to this file as well
        corrections_in = self.declare_parameter("corrections_in", "nad83").value      # how the base stations count: "nad83" (InCORS) or "itrf"
        checked = self.declare_parameter("datum_checked", False).value                # true once the offset was measured on campus: docs/gps.md
        offset = [self.declare_parameter(name, 0.0).value for name in ("offset_east", "offset_north")]       # m to add to every fix
        self.receiver = Receiver(corrections_in, checked, (offset[0], offset[1]))
        self.record: BinaryIO | None = open(record, "ab") if record else None         # noqa: SIM115 - open as long as the program runs
        self.port: SerialPort | Replay | None = None
        self.waiting = b""                             # for the receiver, whole messages one behind the other
        self.trouble, self.try_at, self.told_at, self.kind = "the port is not open yet", 0.0, 0.0, ""
        self.gps = self.create_publisher(PoseWithCovarianceStamped, "/gps", 10)
        self.fix = self.create_publisher(NavSatFix, "/gps/fix", 10)
        self.state = self.create_publisher(String, "/gps/state", LATCHED)
        self.create_subscription(UInt8MultiArray, "/gps/corrections", lambda m: self._correct(bytes(m.data)), 20)
        with suppress(ImportError):
            from rtcm_msgs.msg import Message  # noqa: PLC0415 - not installed on every computer
            self.create_subscription(Message, "/rtcm", lambda m: self._correct(bytes(m.message)), 20)
        self.create_timer(LOOK, self._look)

    # ---- the port
    def _look(self) -> None:
        now = time.monotonic()
        if self.port is None and now >= self.try_at:
            self._open()
        try:
            data = self.port.read(65536) if self.port else b""
            at, computer = time.monotonic(), self.get_clock().now()
            for fix in self.receiver.hear(data, at, computer.nanoseconds * 1e-9):
                self._send(fix, computer)
            self._write(self.receiver.wants(at))
            self._feed()
        except OSError as e:
            data = b""
            self._lost(e)
        self._keep(data)
        self._tell(now)

    def _open(self) -> None:
        self.try_at = time.monotonic() + 1
        try:
            self.port = Replay(self.replay) if self.replay else SerialPort(self.path, self.baud, wait=0)
        except OSError as e:
            self.trouble = f"the port does not open: {e}"
            return
        self.receiver.restarted()
        self.waiting = b""

    def _lost(self, e: OSError) -> None:
        self.trouble = f"the port is gone: {e}"
        if self.port:
            with suppress(OSError):
                self.port.close()
        self.port = None

    def _write(self, data: bytes) -> None:
        if data and self.port:
            self.waiting += data

    def _feed(self) -> None:
        """A bite of what waits, so that a burst of corrections does not fill the port up"""
        bite, self.waiting = self.waiting[:BITE], self.waiting[BITE:]
        if bite and self.port:
            self.port.write(bite)

    def _correct(self, data: bytes) -> None:
        good = rtcm(data)
        if len(good) < len(data):
            self.get_logger().warning("not all that came on the corrections topic is whole RTCM 3 messages: the rest is thrown away", throttle_duration_sec=10)
        if len(self.waiting) + len(good) > OLD:
            self.get_logger().warning("corrections come faster than the receiver takes them: the old ones are thrown away", throttle_duration_sec=10)
            self.waiting = b""
        self._write(good)

    def _keep(self, data: bytes = b"") -> None:
        """Into the recording. A full disk ends the recording, never the program"""
        if self.record is None:
            return
        try:
            self.record.write(data) if data else self.record.flush()
        except OSError as e:
            self.get_logger().error(f"the recording ends here: {e}")
            record, self.record = self.record, None
            with suppress(OSError):
                record.close()

    # ---- what goes out
    def _send(self, f: Fix, now: Time) -> None:
        stamp = Time(nanoseconds=max(0, now.nanoseconds - round(f.age * 1e9)), clock_type=now.clock_type).to_msg()
        p = PoseWithCovarianceStamped()
        p.header.stamp, p.header.frame_id = stamp, "map"
        p.pose.pose.position.x, p.pose.pose.position.y, p.pose.pose.orientation.w = f.x, f.y, 1.0
        for i, var in enumerate((*f.var, UNKNOWN, UNKNOWN, UNKNOWN, UNKNOWN)):
            p.pose.covariance[7 * i] = var
        n = NavSatFix()
        n.header.stamp, n.header.frame_id = stamp, "gps"
        n.latitude, n.longitude, n.altitude = f.raw.lat, f.raw.lon, f.raw.height
        n.status.status, n.status.service = STATUS[f.raw.quality], SATELLITES
        if f.own:
            n.position_covariance[0], n.position_covariance[4] = f.own[0]**2, f.own[1]**2
            n.position_covariance[8] = UNKNOWN
            n.position_covariance_type = NavSatFix.COVARIANCE_TYPE_APPROXIMATED
        self.gps.publish(p)
        self.fix.publish(n)

    def _tell(self, now: float) -> None:
        word = self.receiver.state(now)
        if self.port is None:
            word = f"silent: {self.trouble}"
        elif isinstance(self.port, Replay) and self.port.over and word.startswith("silent"):
            word = "silent: the recording is over"
        if isinstance(self.port, Replay):
            word += " (A RECORDING, not the receiver)"
        kind = word.split()[0]
        if kind == self.kind and now - self.told_at < 1:
            return
        if kind != self.kind:
            self.get_logger().info(word)
        self.kind, self.told_at = kind, now
        self.state.publish(String(data=word))
        self._keep()


def main():
    rclpy.init()
    with suppress(KeyboardInterrupt, ExternalShutdownException):
        rclpy.spin(GpsNode())


if __name__ == "__main__":
    main()
