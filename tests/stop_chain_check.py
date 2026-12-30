#!/usr/bin/env python3
"""Can another program hold up the programs that stop the cart? In real time, with the cart's own launch files and a pretend cart. NOT TESTED ON HARDWARE.

    source install/setup.bash && python tests/stop_chain_check.py                          # about two minutes, one JSON line, exit code 1 if it can
    python tests/stop_chain_check.py --newcomers 300 --crash --burn 6 --local              # more of them, a third crash as they begin to listen, 6 busy loops

The pretend cart drives (tools/ask_cart/cart_stub.py: lidars, curb sensors, wheels, route) while one program after another comes, begins to listen to the
topics that a stop goes through, and leaves. Every message of these topics is timed where it arrives, and:

  1. no program of the cart may have Fast DDS's shared memory open (cart_perception/messages.py says why). This one fails at once and every time;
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


def with_shared_memory(groups: list[int]) -> list[str]:
    """Which programs of these process groups have a piece of Fast DDS's shared memory open"""
    found = []
    for p in Path("/proc").iterdir():
        if p.name.isdigit():
            try:
                if os.getpgid(int(p.name)) in groups and "/dev/shm/fastrtps_" in (p / "maps").read_text(encoding="utf-8"):
                    found.append(next(w for w in reversed((p / "cmdline").read_bytes().decode().split("\0")) if w.startswith("/") and "/lib/" in w).split("/")[-1])
            except (OSError, StopIteration):
                continue
    return sorted(set(found))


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
    os.environ["ROS_AUTOMATIC_DISCOVERY_RANGE"] = "LOCALHOST" if args.local else "SUBNET"
    plain = dict(os.environ)                           # for the newcomers and the launch files, which have to see to it themselves
    ours = {**plain, **messages.for_this_computer()}
    os.environ.update(ours)                            # this check must not be held up either
    params = ROOT / "params" / "cart.yaml"
    started, logs = [], Path(tempfile.mkdtemp(prefix="stop_chain_"))

    def start(words, env, told=None):
        started.append(subprocess.Popen(words, env=env, stdin=subprocess.PIPE if told else subprocess.DEVNULL, stdout=(logs / f"{len(started)}.txt").open("w"), stderr=subprocess.STDOUT,
                                        start_new_session=True))
        if told:
            started[-1].stdin.write(told.encode())
            started[-1].stdin.close()

    start(["ros2", "launch", "cart_perception", "perception.launch.py", "ai:=false"], plain)
    start(["ros2", "launch", "cart_bringup", "control.launch.py", "log:=false"], plain)
    start([sys.executable, str(ROOT / "tools/ask_cart/cart_stub.py"), str(params)], ours, json.dumps({"faults": [], "goal_m": 1e6}))
    burners = [subprocess.Popen([sys.executable, "-c", "while True: pass"]) for _ in range(args.burn)]
    rclpy.init()
    ear, executor = Ear(), SingleThreadedExecutor()
    executor.add_node(ear)

    def spin(seconds, until=lambda: False):
        end = time.monotonic() + seconds
        while time.monotonic() < end and not until():
            executor.spin_once(timeout_sec=.05)
        return until()

    out, k, running = {}, 0, []
    try:
        for _ in range(40):                            # the lock wants one press once everything has been heard
            if ear.speed > .1:
                break
            ear.resume.publish(Empty())
            spin(1.5, lambda: ear.speed > .1)
        out["drives"] = ear.speed > .1
        spin(3)
        out["with_shared_memory"] = with_shared_memory([p.pid for p in started[:2]])
        ear.on, began = True, time.monotonic()
        while out["drives"] and (k < args.newcomers or running):
            running = [p for p in running if p.poll() is None]
            if k < args.newcomers and len(running) < args.together:
                words = [sys.executable, __file__, "--newcomer", str(k)] + (["--crash"] if args.crash and k % 3 == 0 else [])
                running.append(subprocess.Popen(words, env=plain, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
                k += 1
            spin(.1)
        spin(1)
        out["seconds"] = round(time.monotonic() - began)
        silences = [(a, b, t) for a, b, t in ear.silences if not any(c < b and a < d for c, d in ear.late)]
        long = [(round(b - a, 3), t) for a, b, t in silences if b - a - CHAIN[t][1] > LONGEST]
        silent = [t for t in CHAIN if time.monotonic() - ear.last.get(t, -math.inf) > 1]
        moments = sorted(a for a, b, t in silences if b - a - CHAIN[t][1] > LONGEST)
        out |= {"newcomers": k, "silences": len(long), "moments": sum(i == 0 or m - moments[i - 1] > .5 for i, m in enumerate(moments)), "longest": sorted(long)[-6:],
                "longest_at_all_s": max((round(b - a, 3) for a, b, _ in silences), default=0.0), "check_itself_late": len(ear.late), "silent_topics": silent}
        out["ok"] = out["drives"] and not out["with_shared_memory"] and not long and not silent
    finally:
        for p in burners + running:
            p.kill()
        for p in started:
            os.killpg(p.pid, signal.SIGINT)
        time.sleep(1.5)
        for p in started:
            if p.poll() is None:
                os.killpg(p.pid, signal.SIGKILL)
    print(json.dumps(out), flush=True)
    os._exit(not out.get("ok"))                        # rclpy can hang on the way out


if __name__ == "__main__":
    sys.exit(main())
