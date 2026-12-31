#!/usr/bin/env python3
"""Without the remote stop the cart does not drive itself: the real hand_drive, mux, safety monitor and `wheels` on a pretend motor board. NO HARDWARE.

    source install/setup.bash && python tests/by_hand_only_check.py

An autopilot asks for 0.3 m/s all the time. A person drives with the keyboard's topic, presses Start again and again, hand_drive is killed; then the same Start with
remote_stop:=true, which now wants tested brakes: that it does drive itself after the test is in brake_test_check.py. Prints JSON; exit code 0 when every case passes.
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

from geometry_msgs.msg import Twist
from std_msgs.msg import Empty, String
from wheels_node_check import Check

AUTOPILOT, KEYS = .3, .25                   # m/s. Faster, the pretend walls, which move with the cart, look like people walking in


class Chain(Check):
    """The world of wheels_node_check.py, but the commands go through the mux: the autopilot's always, the keyboard's while `keys`"""

    def __init__(self, folder):
        super().__init__(folder)
        n, self.keys, self.mode, self.fastest, self.last = self.node, False, "", 0.0, None
        self.to = {name: n.create_publisher(Twist, name, 10) for name in ("/cmd_vel_auto", "/cmd_vel_key")}
        self.start_button = n.create_publisher(Empty, "/drive/resume", 10)
        n.create_subscription(String, "/drive/mode", lambda m: setattr(self, "mode", m.data.split()[0]), 10)

    def _rest(self):
        self.pub["/cmd_vel_in"].publish = lambda _: None            # the mux sends it here
        self.pub["/drive/mode"].publish = lambda _: None            # and hand_drive this
        super()._rest()
        self.fastest = max(self.fastest, self.board.place()[3])
        for name, v, on in (("/cmd_vel_auto", AUTOPILOT, True), ("/cmd_vel_key", KEYS, self.keys)):
            if on:
                m = Twist()
                m.linear.x = v
                self.to[name].publish(m)

    def drives(self, seconds):
        """The fastest wheel and the way in that time"""
        self.fastest, x = 0.0, self.board.place()[0]
        self.run(seconds)
        return self.fastest, self.board.place()[0] - x

    def press_start(self):
        self.start_button.publish(Empty())

    def up(self, *extra):
        self.words.clear()
        wheels = self.start("ros2", "launch", "cart_base", "wheels.launch.py", f"port:={self.board.link}", "stop_loop:=false", "drive:=true", *extra)
        self.run(30, lambda: self.mode and self.words and "motors: ready" in self.words[-1])
        self.run(1.5)
        return wheels


def pid(launch, program):
    """Of the program itself, below `ros2 launch`"""
    return int(subprocess.run(["pgrep", "-g", str(launch.pid), "-f", f"lib/.*/{program}"], capture_output=True, text=True, check=True).stdout.split()[0])


def checks(c):
    c.start("ros2", "run", "cart_perception", "safety_monitor", "--ros-args", "-p", "require_odom:=true")
    c.start("ros2", "launch", "cart_bringup", "control.launch.py", "log:=false")
    wheels = c.up()
    c.case("it says so", "self-driving is off" in c.words[-1], state=c.words[-1])
    fast, way = c.drives(2)
    c.case("nobody drives: it stands", fast < .01, fastest=fast, mode=c.mode)
    c.keys = True
    fast, way = c.drives(3)
    c.case("a person drives with the keys", way > .5 and fast > .9 * KEYS, metres=way, fastest=fast)
    c.keys = False
    c.run(1.5)

    c.drives(0)
    x, modes = c.board.place()[0], set()
    for _ in range(12):                     # hand_drive counts two presses within a second as one
        c.press_start()
        c.run(1.3)
        modes.add(c.mode)
    way = c.board.place()[0] - x
    c.case("Start pressed 12 times: the wheels hardly turn, and the autopilot is locked out again each time", c.fastest < .1 and way < .05 and modes == {"hold:asked"},
           fastest=c.fastest, metres_in_all=way, modes=sorted(modes))
    c.keys = True
    fast, way = c.drives(3)
    c.case("and the person drives on", way > .5, metres=way)

    hand_drive = pid(c.procs[1], "hand_drive")
    os.kill(hand_drive, signal.SIGSTOP)
    c.run(.6)
    held_up = c.board.place()[3]
    os.kill(hand_drive, signal.SIGCONT)
    c.run(1.5)
    fast, way = c.drives(3)
    c.case("hand_drive hangs for 0.6 s while a person holds a key: it stops, then drives on", held_up < .02 and way > .5, speed_meanwhile=held_up, metres=way)

    c.stood = None
    os.kill(hand_drive, signal.SIGKILL)
    at = time.monotonic()
    c.run(2)
    took = c.stood - at if c.stood else 99.0
    c.case("hand_drive is killed while the person drives: it stands", took < .65 and c.board.place()[3] == 0, stands_after_s=took, state=c.words[-1])

    c.keys = False
    for p in (wheels, c.procs[1]):
        os.killpg(p.pid, signal.SIGINT)
        p.wait(10)
    alone = c.start("ros2", "run", "cart_base", "wheels", "--ros-args", "-p", f"port:={c.board.link}", "-p", "stop_loop:=false", "-p", "drive:=true")
    c.words.clear()
    c.run(20, lambda: c.words)
    c.case("started without its launch file it says no too", "self-driving is off" in c.words[-1], state=c.words[-1])
    os.killpg(alone.pid, signal.SIGINT)
    alone.wait(10)

    c.mode = ""
    c.start("ros2", "launch", "cart_bringup", "control.launch.py", "log:=false")
    c.up("remote_stop:=true")
    c.press_start()
    fast, way = c.drives(4)
    c.case("with the remote stop it would, but not with brakes it can't test: no stop circuit here", way < .05 and c.mode == "hold:asked" and "MAY DRIVE ITSELF" in c.words[-1]
           and "no stop circuit" in c.words[-1], metres=way, mode=c.mode, state=c.words[-1])


def main():
    c = Chain(Path(tempfile.mkdtemp(prefix="by_hand_check_")))
    try:
        checks(c)
    finally:
        for sig, wait in ((signal.SIGINT, 1.5), (signal.SIGKILL, 0)):
            for p in c.procs:
                with suppress(ProcessLookupError):
                    os.killpg(p.pid, sig)
            time.sleep(wait)
    good = len(c.results) == 9 and all(r["pass"] for r in c.results)
    print(json.dumps({"all_pass": good, "cases": c.results}, indent=1))
    sys.stdout.flush()
    os._exit(0 if good else 1)


if __name__ == "__main__":
    main()
