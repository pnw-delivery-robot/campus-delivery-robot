#!/usr/bin/env python3
"""The ultrasonic sensors' program under real ROS 2, with two pretend sensors on a pretend serial port, and the safety monitor that listens to it. No hardware.

    colcon build --packages-select cart_description cart_perception cart_sensors && source install/setup.bash
    python tests/near_node_check.py

Expected on /near/ranges: some 16 messages a second for both together, stamped with when the sound went out; none from a sensor that is dead, disturbed or answers with a wrong sum,
while the other one goes on; the port can be pulled and comes back. Prints JSON; exit code 0 when all passed.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from contextlib import suppress
from pathlib import Path

import rclpy
from ament_index_python.packages import get_package_prefix
from cart_perception import messages
from cart_sensors.near_core import ANGLE, DISTURBED, NOTHING, REACH, WRITE, crc
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import Range
from std_msgs.msg import String

LIB = {p: Path(get_package_prefix(p)) / "lib" / p for p in ("cart_sensors", "cart_perception")}


class TwoSensors(threading.Thread):
    """Number 1 and number 2 on two wires. mm: what they measure; None: that one is dead"""

    def __init__(self, path: Path):
        super().__init__(daemon=True)
        self.path, self.mm, self.wrong_sum = path, {1: 500, 2: NOTHING}, False
        self.settings, self.fd = {}, -1
        self.plug()

    def plug(self) -> None:
        self.fd, self.other = os.openpty()
        self.path.unlink(missing_ok=True)
        self.path.symlink_to(os.ttyname(self.other))

    def pull(self) -> None:
        fd, self.fd = self.fd, -1
        self.path.unlink()
        os.close(self.other)
        os.close(fd)

    def run(self) -> None:
        while True:
            fd = self.fd
            with suppress(OSError):
                q = os.read(fd, 8) if fd >= 0 else b""
                mm = self.mm.get(q[0]) if len(q) == 8 and crc(q[:6]) == q[6:] else None
                if mm is not None:
                    if q[1] == WRITE:
                        self.settings[q[0], int.from_bytes(q[2:4], "big")] = q[5]
                        os.write(fd, q)
                        continue
                    time.sleep(.05)                    # the maker: 20 to 90 ms
                    a = bytes((q[0], 3, 2)) + mm.to_bytes(2, "big")
                    a += crc(a)
                    os.write(fd, a[:-1] + bytes([a[-1] ^ self.wrong_sum]))
                    continue
            time.sleep(.01)


class Ear:
    def __init__(self):
        self.node, self.got, self.word, self.safety = rclpy.create_node("near_node_check"), [], "", ""
        self.node.create_subscription(Range, "/near/ranges", self._range, qos_profile_sensor_data)
        self.node.create_subscription(String, "/near/state", lambda m: setattr(self, "word", m.data), QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        self.node.create_subscription(String, "/perception/safety", lambda m: setattr(self, "safety", m.data), 10)

    def _range(self, m: Range) -> None:
        age = self.node.get_clock().now().nanoseconds * 1e-9 - m.header.stamp.sec - m.header.stamp.nanosec * 1e-9
        self.got.append((m.header.frame_id, m.range, age))

    def hear(self, seconds: float) -> tuple[Counter, list]:
        self.got, until = [], time.monotonic() + seconds
        while time.monotonic() < until:
            rclpy.spin_once(self.node, timeout_sec=.02)
        return Counter(name for name, _, _ in self.got), self.got


def main() -> None:
    os.environ.update(messages.environment())
    rclpy.init()
    ear, out = Ear(), []
    check = lambda case, passed, **seen: out.append({"case": case, "pass": bool(passed), "state": ear.word, **seen})  # noqa: E731 - one short line
    with tempfile.TemporaryDirectory(prefix="near_check_") as folder:
        two = TwoSensors(Path(folder) / "near")
        two.start()
        programs = [subprocess.Popen([LIB["cart_sensors"] / "near", "--ros-args", "-p", f"port:={two.path}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL),
                    subprocess.Popen([LIB["cart_perception"] / "safety_monitor", "--ros-args", "-p", "near_names:=[near_1, near_2]",
                                      "-p", "near_poses:=[-0.444, 0.15, 3.1416, -0.444, -0.15, 3.1416]"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)]
        ear.hear(3.0)
        n, got = ear.hear(5.0)
        far = {name: {round(r, 3) for q, r, _ in got if q == name} for name in n}
        check("both speak in turn", 12 < sum(n.values()) / 5 < 21 and abs(n["near_1"] - n["near_2"]) < 3 and far == {"near_1": {.5}, "near_2": {float("inf")}},
              a_second=sum(n.values()) / 5, oldest_ms=round(1e3 * max(a for _, _, a in got)))
        check("widest cone, 1.5 m", two.settings == {(k, r): v for k in (1, 2) for r, v in ((ANGLE, 4), (REACH, 2))})
        check("one that never heard anything counts for nothing", "behind=nobody-looks" in ear.safety, safety=ear.safety[-40:])
        two.mm[2] = 300                                 # a hand in front of it
        ear.hear(1.0)
        two.mm[2] = NOTHING
        ear.hear(1.0)
        check("the safety monitor hears them", "behind=heard" in ear.safety, safety=ear.safety[-40:])
        two.mm[1] = None
        ear.hear(1.0)
        n, _ = ear.hear(3.0)
        check("one is dead: it is silent, the other goes on", n["near_1"] == 0 and n["near_2"] > 12 and "near_1=no answer" in ear.word, heard=dict(n))
        check("and the safety monitor knows that nobody looks there", "behind=nobody-looks" in ear.safety)
        two.mm[1], two.wrong_sum = 500, True
        ear.hear(1.0)
        n, _ = ear.hear(2.0)
        check("wrong sums: silence", not n and "not an answer" in ear.word)
        two.wrong_sum = False
        two.mm[1] = DISTURBED
        ear.hear(1.0)
        n, _ = ear.hear(2.0)
        check("another sound disturbs it: silence, never 'free'", n["near_1"] == 0 and n["near_2"] > 6)
        two.mm[1] = 500
        two.pull()
        ear.hear(1.0)
        n, _ = ear.hear(2.0)
        said = ear.word
        two.plug()
        ear.hear(3.0)
        back, _ = ear.hear(2.0)
        check("the port is pulled and comes back", not n and "port" in said and back["near_1"] > 6 and back["near_2"] > 6, said=said)
        for p in programs:
            p.kill()
    ok = all(r["pass"] for r in out) and len(out) == 9
    print(json.dumps({"all_pass": ok, "on": "a cloud computer, not the cart's", "cases": out}, indent=1))
    sys.stdout.flush()
    os._exit(0 if ok else 1)


if __name__ == "__main__":
    main()
