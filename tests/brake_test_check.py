#!/usr/bin/env python3
"""The real programs `wheels` and `hand_drive` in real time with a pretend cart: does a press of Start test the brakes, and does it drive only when both hold? And without the remote stop neither.
NO HARDWARE: a pass says nothing about a real brake. The pretend cart is that of cart_base/test/braked_cart.py.

    colcon build --packages-select cart_base cart_sensors cart_description cart_perception && source install/setup.bash
    python tests/brake_test_check.py

This check stands in for the mux, the safety monitor and Nav2: Nav2 wants 0.4 m/s all the time. Prints JSON; exit code 0 when every case passes.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "cart_base/test"), str(ROOT / "tests")]
import broken_wires_check as wires  # noqa: E402 - the path is set above
import rclpy  # noqa: E402 - the path is set above
from braked_cart import BrakedBoard  # noqa: E402 - the path is set above
from cart_perception import messages  # noqa: E402 - the path is set above
from geometry_msgs.msg import Twist  # noqa: E402 - the path is set above
from rclpy.qos import DurabilityPolicy, QoSProfile  # noqa: E402 - the path is set above
from std_msgs.msg import Bool, Empty, String  # noqa: E402 - the path is set above
from std_srvs.srv import Trigger  # noqa: E402 - the path is set above
from wheels_node_check import case  # noqa: E402 - the path is set above

REMOTE = ("-p", "remote_stop:=true")


class Check:
    def __init__(self, folder):
        self.folder, self.results, self.programs, self.cart = folder, [], [], None
        os.environ.update(messages.environment())
        rclpy.init()
        self.node = n = rclpy.create_node("brake_test_check")
        self.cmd, self.safety, self.resume = (n.create_publisher(kind, name, 1) for kind, name in ((Twist, "/cmd_vel"), (String, "/perception/safety"), (Empty, "/drive/resume")))
        self.words, self.locked, self.unlocked = "", True, 0
        n.create_subscription(String, "/wheels/state", lambda m: setattr(self, "words", m.data), QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL))
        n.create_subscription(Bool, "/drive/auto_locked", self._lock, 1)

    def _lock(self, m):
        self.locked = m.data

    def begin(self, *extra, file=None, **board):
        """A new cart and new programs, the circuit tested, green pressed. Nobody drives. file: what the last brake test left; None: it passed"""
        self.end()
        self.cart, self.words = wires.Cart(self.folder, BrakedBoard, seed=5, **board), ""
        params = ["--ros-args", "-p", f"port:={self.cart.port}", "-p", "drive:=true", "-p", f"brake_file:={file or wires.tested(self.folder)}", *extra]
        env = {**os.environ, "PRETEND_PINS": str(self.cart.pins)}
        self.programs = [subprocess.Popen(command, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True) for command in (
            [sys.executable, wires.__file__, "--program", *params], [sys.executable, "-c", "from cart_perception.hand_drive import main; main()"])]
        self.run(60, lambda: "press the green button" in self.words)
        self.cart.do(lambda b: setattr(b, "green", True))
        self.run(.4)
        self.cart.do(lambda b: setattr(b, "green", False))
        self.run(3.5)
        return self.cart

    def end(self):
        for p in self.programs:
            p.kill()
            p.wait()
        if self.cart:
            self.cart.over = True

    def run(self, seconds, until=lambda: False):
        end, nxt = time.monotonic() + seconds, 0.0
        while time.monotonic() < end and not until():
            if time.monotonic() >= nxt:
                nxt = time.monotonic() + .05
                m = Twist()
                m.linear.x = 0.0 if self.locked else .4
                self.cmd.publish(m)
                self.safety.publish(String(data="clear"))
            rclpy.spin_once(self.node, timeout_sec=.005)

    def press(self):
        """Start, and what comes of it: waits until the test it may begin is over"""
        self.resume.publish(Empty())
        self.run(1.5)
        self.run(40, lambda: "testing" not in self.words)
        self.run(.5)

    def bench(self):
        """The test without a press of Start"""
        ask = self.node.create_client(Trigger, "/wheels/test_brakes")
        self.run(10, ask.service_is_ready)
        ask.call_async(Trigger.Request())
        self.run(1.5)
        self.run(40, lambda: "testing" not in self.words)
        self.run(.5)

    def case(self, name, passed, **more):
        self.results.append(case(name, passed, {**more, "state": self.words}))


def checks(c):
    b = c.begin(*REMOTE).b
    began = b.way
    c.run(2)
    c.case("before Start it stands", abs(b.way - began) < .003 and "brakes: not tested" in c.words)
    c.press()
    c.case("the first press tests: both hold, and the autopilot is locked again", "brakes: hold" in c.words and c.locked and 0 < b.way - began < .1 and b.k4 and not b.k10, way_m=b.way - began)
    began = b.way
    c.press()
    c.run(1)
    c.case("the second press drives", not c.locked and b.way - began > .5, way_m=b.way - began)
    b = c.begin(*REMOTE, slope=1 / 12).b
    c.cart.do(lambda b: b.brake.__setitem__(1, .2))
    began = b.way
    c.press()
    c.case("the right brake does not hold, down a ramp: found, and named", "THE RIGHT BRAKE DOES NOT HOLD" in c.words and c.locked and b.way - began < .1, way_m=b.way - began)
    c.run(1)                                           # a cart that has only just come to rest is not tested
    again = b.way
    c.press()
    c.case("another press tests again and does not drive either", "THE RIGHT BRAKE DOES NOT HOLD" in c.words and c.locked and .005 < b.way - again < .1, way_m=b.way - again)
    b = c.begin(*REMOTE, file=c.folder / "brakes.json").b
    c.cart.do(lambda b: b.brake.__setitem__(1, .2))
    c.case("the program starts again: the dead brake is not forgotten", "THE RIGHT BRAKE DOES NOT HOLD" in c.words and "Nothing drives" in c.words)
    c.begin(*REMOTE, file=c.folder / "not" / "there.json")
    new = "no test has shown yet" in c.words and "Nothing drives" in c.words
    c.press()
    c.case("a new computer without the file: nothing drives until a test passes, and that one is kept", new and "brakes: hold" in c.words and (c.folder / "not/there.json").exists())
    b = c.begin().b
    began = b.way
    c.press()
    c.case("without the remote stop Start neither tests nor drives", c.locked and "self-driving is off" in c.words and "brakes: not tested" in c.words and abs(b.way - began) < .003, way_m=b.way - began)
    c.bench()
    c.case("but the test itself can be asked for", "brakes: hold" in c.words and c.locked and .005 < b.way - began < .1, way_m=b.way - began)


def main():
    c = Check(Path(tempfile.mkdtemp(prefix="brake_test_")))
    try:
        checks(c)
    finally:
        c.end()
    good = len(c.results) == 9 and all(r["pass"] for r in c.results)
    print(json.dumps({"all_pass": good, "cases": c.results}, indent=1))
    sys.stdout.flush()
    os._exit(0 if good else 1)


if __name__ == "__main__":
    main()
