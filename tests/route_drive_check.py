#!/usr/bin/env python3
"""Does the real Nav2 drive the pieces that route_sender gives, and stand at their ends? One piece at the cart's own speed, a minute or so each. SIMULATION ONLY: a cart
without weight or lag on an empty, flat campus, whose place is always right. Not run on GitHub.

    source install/setup.bash && python tests/route_drive_check.py --at 4            # from metre 4: ends before the service drive
    python tests/route_drive_check.py --at 278                                       # ends before the road to Calumet Hall
    python tests/route_drive_check.py --at 100 --stop 116                            # round the two corners, then a person takes over
    python tests/route_drive_check.py --at 40 --back                                 # to the Student Union: metres are counted from Calumet Hall

Prints JSON; exit code 0 when it drove, never left the walk map, never came into a stretch for a person, never went backwards, and stood at the end.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import rclpy
import yaml
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool, Empty, String

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "cart_navigation")]
from walk_maps_ros_check import LATCHED, Cart  # noqa: E402 - the path is set above

from cart_navigation.route_graph import GOAL, START, Way  # noqa: E402 - the path is set above
from cart_navigation.walk_map_file import CELL, load  # noqa: E402 - the path is set above
from cart_perception import messages  # noqa: E402 - the path is set above

HERE = ROOT / "cart_navigation"
FOOT = yaml.safe_load((ROOT / "params/cart.yaml").read_text(encoding="utf-8"))["footprint"]
NOSE, TAIL = float(FOOT["x_max"]), -float(FOOT["x_min"])


class Driven(Cart):
    """The cart of walk_maps_ros_check.py, but it goes where the mux says"""

    def __init__(self, way: Way):
        super().__init__()
        self.way_of, self.asked, self.asked_at, self.at = way, (0.0, 0.0), -math.inf, time.monotonic()
        self.locked, self.metres, self.back, self.off_the_line, self.off_the_map, self.in_a_stretch = True, 0.0, 0.0, 0.0, 0, 0.0
        self.walk = load(HERE / "maps/pnw_hammond_walk.npz")
        self.create_subscription(Twist, "/cmd_vel_in", self._asked, 10)
        self.create_subscription(Bool, "/drive/auto_locked", lambda m: setattr(self, "locked", m.data), 10)
        self.create_subscription(String, "/route/state", lambda m: self.heard.update({"/route/state": m.data}), LATCHED)
        self.start, self.hold = self.create_publisher(Empty, "/drive/resume", 10), self.create_publisher(Empty, "/drive/hold", 10)

    def _asked(self, m):                               # copy on purpose: the exam is frozen and this check must run without it
        self.asked, self.asked_at = (m.linear.x, m.angular.z), time.monotonic()

    def _stand(self):
        now = time.monotonic()
        dt, self.at = now - self.at, now
        v, w = self.asked if now - self.asked_at < .3 else (0.0, 0.0)
        x, y, th = self.place
        self.place = (x + v * dt * math.cos(th), y + v * dt * math.sin(th), th + w * dt)
        self.speed = v, w
        self._note(v * dt)
        super()._stand()

    def _note(self, d):
        if not d:
            return
        x, y, _ = self.place
        s, off = self.way_of.route.nearest(x, y)
        self.metres, self.back, self.off_the_line = self.metres + abs(d), self.back + max(-d, 0.0), max(self.off_the_line, off)
        row, column = int((y - self.walk.info["south_m"]) / CELL), int((x - self.walk.info["west_m"]) / CELL)
        self.off_the_map += not self.walk.walk[row, column]
        self.in_a_stretch += abs(d) * any(q.begin - NOSE < s < q.end + TAIL for q in self.way_of.by_hand)

    def _tf(self):
        x, y, th = self.place
        return (0.0, 0.0, 0.0), (x, y, th)             # it moves in odom, so that Nav2's local costmap rolls along as on the real cart

    def says(self, word): return word in self.heard.get("/mission/state", "")


def drive(cart: Driven, at: float, stop: float | None) -> dict:
    route = cart.way_of.route
    cart.place = (*route.at(at), route.heading(at + .5))
    seen = {"ready": cart.wait(60, lambda: cart.heard.get("/mission/state") == "waiting for someone to press Start")}
    seen["it_said"] = cart.heard.get("/route/state")
    cart.wait(5)
    seen["stood_until_start"] = cart.metres == 0
    cart.start.publish(Empty())
    began = time.monotonic()
    if stop is None:
        seen["over"] = cart.wait(150, lambda: cart.says("arrived") or cart.says("needs a person"))
    else:
        seen["over"] = cart.wait(150, lambda: route.nearest(*cart.place[:2])[0] > stop or cart.says("needs a person"))
        cart.hold.publish(Empty())
    seen["seconds"] = round(time.monotonic() - began, 1)
    cart.wait(2)
    before = cart.metres
    cart.wait(3)
    s = route.nearest(*cart.place[:2])[0]
    piece = cart.way_of.from_here(*route.at(at), route.heading(at + .5))
    seen.update(mission=cart.heard.get("/mission/state"), then=cart.heard.get("/route/state"), stands=cart.metres == before, locked=cart.locked, at_m=round(s, 2),
                piece_ends_at_m=round(piece.end, 2), drove_m=round(cart.metres, 1), backwards_m=round(cart.back, 3), off_the_line_m=round(cart.off_the_line, 2),
                times_off_the_walk_map=cart.off_the_map, in_a_persons_stretch_m=round(cart.in_a_stretch, 2))
    there = s > stop if stop else cart.says("arrived") and abs(s - piece.end) < 1.0
    seen["passed"] = all((seen["ready"], seen["stood_until_start"], seen["stands"], cart.locked, there, cart.back < .01, not cart.off_the_map, not cart.in_a_stretch))
    return seen


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--at", type=float, default=4.0, help="metre of the route on which the cart stands")
    ap.add_argument("--stop", type=float, help="metre at which a person takes over")
    ap.add_argument("--back", action="store_true")
    a = ap.parse_args()
    os.environ.update(messages.environment())
    rclpy.init()
    cart = Driven(Way(HERE / "graphs/pnw_hammond.geojson", HERE / "config/by_hand.json", a.back, NOSE, TAIL))
    programs = [subprocess.Popen(["ros2", "launch", *words], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for words in (
        ("cart_bringup", "control.launch.py", "log:=false"), ("cart_navigation", "navigation.launch.py", "walk_maps:=true", "send_route:=true"))]
    try:
        if a.back:
            cart.wait(20, lambda: "/route/state" in cart.heard)
            subprocess.run(["ros2", "param", "set", "/route_sender", "to", START], check=True, stdout=subprocess.DEVNULL)
        seen = {"to": START if a.back else GOAL, **drive(cart, a.at, a.stop)}
    finally:
        for p in programs:
            os.killpg(p.pid, signal.SIGINT)
    print(json.dumps(seen, indent=1))
    return int(not seen["passed"])


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    os._exit(code)                                     # rclpy can hang on the way out
