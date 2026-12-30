#!/usr/bin/env python3
"""The real GPS program under real ROS 2, with a pretend LG290P on a pretend USB port. NOT hardware: no real receiver has spoken to it.

    python tests/gps_node_check.py                     # needs ROS 2 only; about a minute

The pretend receiver (cart_sensors/test/made_up_gps.py) drives the campus route, measures 10 times a second, and gives no error estimates until it is told to,
because a real one forgets its settings with its power. Prints JSON; exit code 0 when every case passes.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import suppress
from pathlib import Path

import numpy as np
import rclpy
from cart_perception import messages
from geometry_msgs.msg import PoseWithCovarianceStamped
from rclpy.qos import DurabilityPolicy, QoSProfile
from sensor_msgs.msg import NavSatFix
from std_msgs.msg import String, UInt8MultiArray

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "cart_sensors"), str(ROOT / "cart_sensors/test")]

from made_up_gps import along, epoch  # noqa: E402 - found only after the line above
from processor_time import cpu  # noqa: E402 - found only after the line above

LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
TRAVEL = .07                                           # s from the measurement to the first byte
OFFSET = .25, -.4                                      # m, as if measured on campus


class PretendReceiver:
    def __init__(self, path: Path):
        self.path, self.g, self.port, self.told = path, np.random.default_rng(7), None, b""
        self.estimates, self.frozen, self.next, self.last = False, False, 0.0, b""

    def plug_in(self):
        self.port, computers_end = os.openpty()
        os.set_blocking(self.port, False)
        self.path.unlink(missing_ok=True)
        self.path.symlink_to(os.ttyname(computers_end))
        os.close(computers_end)
        self.told, self.estimates, self.next = b"", False, (int(time.time() * 10) + 1) / 10

    def pull_out(self):
        os.close(self.port)
        self.path.unlink()
        self.port = None

    def run(self):
        """Says what is due, and hears what it is told"""
        if self.port is None:
            return
        with suppress(OSError):                        # nobody has the port open, or there is nothing to hear
            self.told += os.read(self.port, 9999)
        self.estimates = self.estimates or b"PQTMEPE,1,2*1D\r\n" in self.told
        if time.time() < self.next + TRAVEL:
            return
        utc = self.next
        self.next += .1
        said = epoch(utc % 86400, self.where(utc) - OFFSET + self.g.normal(size=2) * .01, own=.014 if self.estimates else None)
        self.last = self.last if self.frozen else said
        with suppress(OSError):                        # nobody reads
            os.write(self.port, self.last)

    @staticmethod
    def where(utc: float) -> np.ndarray:
        return along((utc - BEGAN) % 600)


BEGAN = time.time()


class Check:
    def __init__(self):
        self.dir = Path(tempfile.mkdtemp(prefix="gps_check_"))
        self.receiver, self.results = PretendReceiver(self.dir / "gps"), []
        os.environ.update(messages.environment())       # as the launch files do it: this check has to hear the cart's programs
        rclpy.init()
        self.node = rclpy.create_node("gps_node_check")
        self.gps, self.fix, self.words = [], [], []
        self.node.create_subscription(PoseWithCovarianceStamped, "/gps", lambda m: self.gps.append((time.time(), m)), 10)
        self.node.create_subscription(NavSatFix, "/gps/fix", self.fix.append, 10)
        self.node.create_subscription(String, "/gps/state", lambda m: self.words.append(m.data), LATCHED)
        self.corrections = self.node.create_publisher(UInt8MultiArray, "/gps/corrections", 10)
        self.program: subprocess.Popen | None = None

    def start(self, **settings):
        self.stop()
        words = [w for name, value in settings.items() for w in ("-p", f"{name}:={value}")]
        env = {**os.environ, "PYTHONPATH": f"{ROOT / 'cart_sensors'}:{os.environ.get('PYTHONPATH', '')}"}
        self.gps.clear()                               # what the last program sent is no sign that this one is up
        self.program = subprocess.Popen([sys.executable, "-m", "cart_sensors.gps_node", "--ros-args", *words], env=env)

    def stop(self, how=signal.SIGINT) -> int | None:
        if self.program is None:
            return None
        self.program.send_signal(how)
        code = self.program.wait(10)
        self.program = None
        return code

    def run(self, seconds: float):
        """-> what came on /gps and /gps/state meanwhile"""
        self.gps.clear(), self.fix.clear(), self.words.clear()
        self.until(lambda: False, seconds)
        return list(self.gps), list(self.words)

    def until(self, done, seconds: float = 15) -> bool:
        end = time.time() + seconds
        while time.time() < end:
            self.receiver.run()
            rclpy.spin_once(self.node, timeout_sec=.01)
            if done():
                return True
        return False

    def case(self, name: str, ok, **numbers):
        self.results.append({"case": name, "pass": bool(ok), **numbers})


def stamp(m) -> float:
    return m.header.stamp.sec + m.header.stamp.nanosec * 1e-9


def off(m) -> float:
    """m from where the pretend antenna was at the time that the message is stamped with"""
    return float(np.hypot(*(PretendReceiver.where(stamp(m)) - (m.pose.pose.position.x, m.pose.pose.position.y))))


def claims(m) -> bool:
    return m.pose.covariance[0] < .1


def plugged_in(c: Check) -> None:
    c.until(lambda: c.words)
    gps, words = c.run(1.5)
    c.case("no receiver there: silence, and it says why", not gps and words[-1].startswith("silent: the port does not open"), state=words[-1])
    c.receiver.plug_in()
    c.until(lambda: c.gps and claims(c.gps[-1][1]))
    c.case("plugged in: it asks for the error estimates by itself, and then claims centimetres", c.receiver.estimates and c.gps)


def a_good_stretch(c: Check) -> None:
    before = cpu(c.program.pid)
    gps, words = c.run(10)
    percent = round((cpu(c.program.pid) - before) * 10, 1)
    c.case("5 fixes a second from a receiver that measures 10", 48 <= len(gps) <= 52 and abs(len(c.fix) - len(gps)) <= 1, fixes=len(gps))
    worst, late = max(off(m) for _, m in gps), max(at - stamp(m) for at, m in gps)
    c.case("each lies where the antenna was at the time of its stamp", worst < .05 and late < .3, worst_m=round(worst, 3), oldest_s=round(late, 3))
    c.case("frame map, variance under 0.1", all(claims(m) and m.header.frame_id == "map" for _, m in gps), variance=round(gps[-1][1].pose.covariance[0], 4))
    c.case("the state says it in words", words[-1] == "fixed 0.02 m, 24 satellites, corrections 1.2 s old", state=words[-1], cpu_percent=percent)


def corrections(c: Check) -> None:
    c.receiver.told = b""
    rtcm = bytes.fromhex("D300133ED7D30202980EDEEF34B4BD62AC0941986F33360B98")
    for data in (b"$PQTMRESTOREPAR*13\r\n", b"\xd3\x00\x13$PQTMRESTOREPAR*13\r\n" + bytes(3), rtcm):
        c.corrections.publish(UInt8MultiArray(data=data))
    c.run(1)
    c.case("corrections go through to the receiver, text does not, dressed up or not", rtcm in c.receiver.told and b"RESTORE" not in c.receiver.told)
    c.receiver.told = b""
    c.corrections.publish(UInt8MultiArray(data=rtcm * 600))          # the network was away, and now 15 kB come at once
    gps, words = c.run(2)
    c.case("a burst of corrections goes through whole, and the port is not lost over it", c.receiver.told == rtcm * 600 and len(gps) >= 9
           and all(claims(m) for _, m in gps), bytes=len(c.receiver.told), state=words[-1])


def frozen_and_pulled_out(c: Check) -> None:
    c.receiver.frozen = True
    c.run(.5)
    gps, words = c.run(2.5)
    c.case("the receiver repeats itself: silence", not gps and words[-1].startswith("silent"), state=words[-1])
    c.receiver.frozen = False
    c.until(lambda: c.gps)
    c.receiver.pull_out()
    c.run(.3)
    gps, words = c.run(2)
    c.case("the cable is pulled: silence", not gps and "silent" in words[-1], state=words[-1])
    c.receiver.plug_in()
    back = time.time()
    c.gps.clear()
    c.until(lambda: c.gps and claims(c.gps[-1][1]))
    took = time.time() - back
    c.case("and plugged in again: it goes on, asks again, and claims nothing for 5 s", not claims(c.gps[0][1]) and c.receiver.estimates and took > 4.5,
           first_fix_s=round(c.gps[0][0] - back, 1), centimetres_s=round(took, 1))


def killed_and_held_up(c: Check, settings: dict) -> None:
    c.stop(signal.SIGKILL)
    c.start(**settings)
    c.gps.clear()
    c.until(lambda: c.gps and claims(c.gps[-1][1]))
    c.case("the program is killed and started: the same", not claims(c.gps[0][1]) and off(c.gps[-1][1]) < .05, unsure=sum(not claims(m) for _, m in c.gps))
    c.program.send_signal(signal.SIGSTOP)
    c.run(3)
    c.program.send_signal(signal.SIGCONT)
    gps, _ = c.run(2)
    worst = max(off(m) for _, m in gps)
    c.case("the computer hangs for 3 s: what comes then is stamped with its own time", worst < .05 and len(gps) >= 9, worst_m=round(worst, 3), fixes=len(gps))


def full_disk(c: Check, settings: dict) -> None:
    c.start(**{**settings, "record": "/dev/full"})
    c.until(lambda: c.gps)
    gps, _ = c.run(3)
    c.case("the disk is full while it records: the fixes go on", c.program.poll() is None and len(gps) >= 13, fixes=len(gps))


def not_checked_and_played_back(c: Check, settings: dict) -> None:
    c.start(**{**settings, "datum_checked": "false"})
    c.until(lambda: c.gps)
    gps, words = c.run(8)
    c.case("map offset not checked: fixes, but none claims centimetres", len(gps) > 30 and not any(claims(m) for _, m in gps), state=words[-1])
    code = c.stop()
    c.case("Ctrl-C ends it cleanly", code == 0, code=code)
    c.receiver.pull_out()
    recording = settings.pop("record")
    c.start(**settings, replay=recording)
    c.until(lambda: c.gps)
    gps, words = c.run(12)
    c.case("the recording that it made, played back, and the state says what it is", len(gps) > 40 and any(claims(m) for _, m in gps)
           and "A RECORDING" in words[-1], fixes=len(gps), state=words[-1])


def main() -> int:
    c = Check()
    settings = dict(port=c.dir / "gps", datum_checked="true", offset_east=OFFSET[0], offset_north=OFFSET[1], record=c.dir / "walk.nmea")
    try:
        c.start(**settings)
        plugged_in(c)
        a_good_stretch(c)
        corrections(c)
        frozen_and_pulled_out(c)
        killed_and_held_up(c, settings)
        full_disk(c, settings)
        not_checked_and_played_back(c, settings)
    finally:
        c.stop()
    passed = all(r["pass"] for r in c.results) and len(c.results) == 17
    print(json.dumps({"all_pass": passed, "cases": c.results}, indent=1))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
