#!/usr/bin/env python3
"""Can another program hold up the programs that stop the cart? In real time, with the cart's own launch files and a pretend cart. NOT TESTED ON HARDWARE.

    source install/setup.bash && python tests/stop_chain_check.py                          # about two minutes, one JSON line, exit code 1 if it can
    python tests/stop_chain_check.py --newcomers 300 --crash --burn 6 --local              # more of them, a third crash as they begin to listen, 6 busy loops

The pretend cart drives (tools/ask_cart/cart_stub.py: lidars, curb sensors, wheels, route) while one program after another comes, begins to listen to the
topics that a stop goes through, and leaves. Every message of these topics is timed where it arrives, and:

  1. no program of the cart may have Fast DDS's shared memory open, or a socket that reaches beyond this computer (cart_perception/messages.py says why both). These two fail
     at once and every time. That a jammed radio does no harm then was tried by hand with a pretend one, not here: it needs root;
  2. no topic may stay silent for LONGEST seconds. That is what it is about, whatever the reason: without the fix about one newcomer in 20 does it, for 1/3 s.
     A silence during which this check itself was held up says nothing and is counted apart.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import rclpy
from geometry_msgs.msg import Twist
from rclpy.context import Context
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from std_msgs.msg import Bool, Empty, Float32, String

from cart_perception import messages

ROOT = Path(__file__).resolve().parents[1]
# topic: its message, and how often it comes, s. In the order in which a stop goes through them
CHAIN = {"/perception/clear_3d": (Float32, .18), "/perception/drop_left": (Bool, .04), "/drive/auto_locked": (Bool, .05), "/cmd_vel_in": (Twist, .05), "/cmd_vel": (Twist, .05),
         "/perception/safety": (String, .05)}
LONGEST = 0.25                                         # s beyond a topic's own rhythm. The wheels give up on /cmd_vel after 0.3 s; Fast DDS sleeps 0.333 s at a time
OWN = 0.1                                              # s that this check's own clock may be late


def newcomer(seed: int, crash: bool) -> None:
    """A program that starts, looks round for a while, begins to listen, and ends or crashes. It uses shared memory, as anything on a laptop or in a terminal does"""
    luck = random.Random(seed)
    context = Context()
    context.init()
    node = Node(f"newcomer_{seed}", context=context)
    time.sleep(luck.uniform(0, 2))
    kept = [node.create_subscription(kind, topic, lambda _: None, 10) for topic, (kind, _) in CHAIN.items()]
    time.sleep(luck.uniform(0, .02) if crash else .8)
    if crash and kept:
        os.kill(os.getpid(), signal.SIGKILL)
    node.destroy_node()
    context.shutdown()
    os._exit(0)


class Ear(Node):
    """Times what arrives, and its own lateness"""

    def __init__(self):
        super().__init__("stop_chain_check")
        self.last, self.silences, self.late, self.on, self.speed = {}, [], [], False, 0.0
        for topic, (kind, _) in CHAIN.items():
            self.create_subscription(kind, topic, lambda m, t=topic: self._heard(t, m), qos_profile_sensor_data)
        self.resume = self.create_publisher(Empty, "/drive/resume", 10)
        threading.Thread(target=self._own, daemon=True).start()

    def _heard(self, topic, m):
        now, was = time.monotonic(), self.last.get(topic)
        if topic == "/cmd_vel":
            self.speed = m.linear.x
        if self.on and was and now - was - CHAIN[topic][1] > OWN:
            self.silences.append((was, now, topic))
        self.last[topic] = now

    def _own(self):
        last = time.monotonic()
        while True:
            time.sleep(.01)
            now = time.monotonic()
            if now - last > OWN:
                self.late.append((last, now))
            last = now


def look_inside(roots: list[int]) -> dict[str, list[str]]:
    """The programs under these ones, and those with a piece of Fast DDS's shared memory open or a UDP socket on another address than 127.0.0.1.
    239.255.0.1 is the address at which programs find each other; with the cart's setting they listen to it on the loopback only"""
    udp = [line.split() for line in Path("/proc/net/udp").read_text(encoding="utf-8").splitlines()[1:]]
    beyond = {f"socket:[{q[9]}]" for q in udp if q[1].split(":")[0] not in ("0100007F", "0100FFEF")}
    out = {"programs": set(), "with_shared_memory": set(), "beyond_this_computer": set()}
    parents = {int(p.parent.name): int(p.read_text(encoding="utf-8").rsplit(")", 1)[1].split()[1]) for p in Path("/proc").glob("[0-9]*/stat")}
    family = set(roots)
    while more := {pid for pid, parent in parents.items() if parent in family} - family:
        family |= more
    for p in Path("/proc").iterdir():
        if p.name.isdigit() and int(p.name) in family:
            try:
                words = (p / "cmdline").read_bytes().decode().split("\0")
                name = next((w for w in words if "/lib/cart_" in w or "/lib/twist_mux" in w), " ".join(words[1:4])).split("/")[-1]
                out["programs"].add(name)
                if "/dev/shm/fastrtps_" in (p / "maps").read_text(encoding="utf-8"):
                    out["with_shared_memory"].add(name)
                if beyond & {os.readlink(f) for f in (p / "fd").iterdir()}:
                    out["beyond_this_computer"].add(name)
            except OSError:                            # ended meanwhile
                continue
    return {k: sorted(v) for k, v in out.items()}


class Cart:
    """The launch files of the cart, the pretend rest of it, and this check's ear"""

    def __init__(self, plain: dict[str, str], burn: int):
        """plain: the environment of the newcomers and the launch files, which have to see to it themselves"""
        self.started, self.logs = [], Path(tempfile.mkdtemp(prefix="stop_chain_"))
        ours = {**plain, **messages.environment()}
        os.environ.update(ours)                        # this check must not be held up either
        self._start(["ros2", "launch", "cart_perception", "perception.launch.py", "ai:=false"], plain)
        self._start(["ros2", "launch", "cart_bringup", "control.launch.py", f"log_folder:={self.logs / 'cart_logs'}"], plain)
        self.launched = [p.pid for p in self.started]
        self._start([sys.executable, str(ROOT / "tools/ask_cart/cart_stub.py"), str(ROOT / "params" / "cart.yaml")], ours, json.dumps({"faults": [], "goal_m": 1e6}))
        self.others = [subprocess.Popen([sys.executable, "-c", "while True: pass"]) for _ in range(burn)]
        rclpy.init()
        self.ear, self.executor = Ear(), SingleThreadedExecutor()
        self.executor.add_node(self.ear)

    def _start(self, words, env, told=None):
        with (self.logs / f"{len(self.started)}.txt").open("w") as out:
            p = subprocess.Popen(words, env=env, stdin=subprocess.PIPE if told else subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, start_new_session=True)
        self.started.append(p)
        if told:
            p.stdin.write(told.encode())
            p.stdin.close()

    def spin(self, seconds, until=lambda: False):
        end = time.monotonic() + seconds
        while time.monotonic() < end and not until():
            self.executor.spin_once(timeout_sec=.05)

    def drives(self) -> bool:
        """The lock wants one press of Start once everything has been heard"""
        for _ in range(40):
            if self.ear.speed > .1:
                self.spin(3)
                return True
            self.ear.resume.publish(Empty())
            self.spin(1.5, lambda: self.ear.speed > .1)
        return False

    def visited(self, newcomers: int, together: int, crash: bool, plain: dict[str, str]) -> None:
        running, k = [], 0
        while k < newcomers or running:
            running = [p for p in running if p.poll() is None]
            if k < newcomers and len(running) < together:
                words = [sys.executable, __file__, "--newcomer", str(k)] + (["--crash"] if crash and k % 3 == 0 else [])
                running.append(subprocess.Popen(words, env=plain, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
                self.others.append(running[-1])
                k += 1
            self.spin(.1)
        self.spin(1)

    def end(self):
        for p in self.others:
            p.kill()
        for p in self.started:
            os.killpg(p.pid, signal.SIGINT)
        time.sleep(1.5)
        for p in self.started:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)


def silences(ear: Ear) -> dict:
    """What the ear says about the time in which the newcomers came. A silence during which this check itself was late says nothing"""
    heard = [(a, b, t) for a, b, t in ear.silences if not any(c < b and a < d for c, d in ear.late)]
    long = sorted((a, b, t) for a, b, t in heard if b - a - CHAIN[t][1] > LONGEST)
    return {"silences": len(long), "moments": sum(i == 0 or q[0] - long[i - 1][0] > .5 for i, q in enumerate(long)), "longest": sorted((round(b - a, 3), t) for a, b, t in long)[-6:],
            "longest_at_all_s": max((round(b - a, 3) for a, b, _ in heard), default=0.0), "check_itself_late_s": round(sum(b - a for a, b in ear.late), 1),
            "silent_topics": [t for t in CHAIN if time.monotonic() - ear.last.get(t, -math.inf) > 1]}


def passes(out: dict) -> bool:
    if not out["drives"] or out["with_shared_memory"] or out["beyond_this_computer"]:
        return False
    return not out["silences"] and not out["silent_topics"] and out["check_itself_late_s"] < .05 * out["seconds"]         # too busy to hear anything is no pass


def main() -> int:
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--newcomers", type=int, default=60)
    a.add_argument("--together", type=int, default=4, help="so many at a time")
    a.add_argument("--crash", action="store_true", help="every third one is killed as it begins to listen")
    a.add_argument("--burn", type=int, default=0, help="so many busy loops beside it")
    a.add_argument("--local", action="store_true", help="as with ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST")
    a.add_argument("--newcomer", type=int, help=argparse.SUPPRESS)
    args = a.parse_args()
    if args.newcomer is not None:
        newcomer(args.newcomer, args.crash)
    plain = {**os.environ, "ROS_AUTOMATIC_DISCOVERY_RANGE": "LOCALHOST" if args.local else "SUBNET", "RMW_IMPLEMENTATION": ""}      # empty: as good as not there
    cart = Cart(plain, args.burn)
    try:
        out = {"drives": cart.drives(), **look_inside(cart.launched), "newcomers": args.newcomers}
        cart.ear.on, began = True, time.monotonic()
        if out["drives"]:
            cart.visited(args.newcomers, args.together, args.crash, plain)
        out |= {"seconds": round(time.monotonic() - began), **silences(cart.ear)}
        out["ok"] = passes(out)
    finally:
        cart.end()
    print(json.dumps(out), flush=True)
    os._exit(not out["ok"])                            # rclpy can hang on the way out


if __name__ == "__main__":
    sys.exit(main())
