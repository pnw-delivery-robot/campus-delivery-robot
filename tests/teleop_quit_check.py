#!/usr/bin/env python3
"""Does quitting the keyboard teleop always end with a stop command, and give the terminal back?

Runs tools/wasd_teleop.py on a pseudo-terminal (no simulator needed), holds W, then quits with Ctrl-C or X,
in both modes (through the mux, and --raw straight to /cmd_vel). Passes when, every time: the tool exits 0
without a traceback, a zero command arrives after the quit, and the terminal settings are restored.

    python tests/teleop_quit_check.py

Why: before 2026-12-02 Ctrl-C raised an error instead of sending the stop, and left the terminal without echo
(first seen on Jih's Mac). With --raw nothing else stops the cart, so the last word has to be "stop".
"""
from __future__ import annotations

import json
import os
import pty
import signal
import subprocess
import sys
import termios
import time

import rclpy
from geometry_msgs.msg import Twist

TOOL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "wasd_teleop.py")


def run(node, how: str, raw: bool) -> dict:
    topic = "/cmd_vel" if raw else "/cmd_vel_key"
    seen: list[tuple[float, float]] = []
    sub = node.create_subscription(Twist, topic, lambda m: seen.append((time.time(), m.linear.x)), 50)
    master, slave = pty.openpty()
    before = termios.tcgetattr(slave)
    p = subprocess.Popen([sys.executable, TOOL] + (["--raw"] if raw else []), stdin=slave, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, preexec_fn=os.setsid)
    t0 = time.time()
    while time.time() - t0 < 4.0:
        rclpy.spin_once(node, timeout_sec=0.05)
        if 1.5 < time.time() - t0 < 3.0:
            os.write(master, b"w")                     # hold W
    if how == "ctrl-c":
        os.killpg(p.pid, signal.SIGINT)                # what a terminal does on Ctrl-C
    else:
        os.write(master, b"x")
    t_quit = time.time()
    while time.time() - t_quit < 2.0:
        rclpy.spin_once(node, timeout_sec=0.05)
    try:
        out = p.communicate(timeout=5)[0].decode()
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out = "DID NOT EXIT"
    restored = termios.tcgetattr(slave) == before
    os.close(master), os.close(slave)
    node.destroy_subscription(sub)
    r = {"quit_with": how, "topic": topic, "exit_code": p.returncode, "traceback": "Traceback" in out or "DID NOT" in out,
         "drove_forward": max((v for _, v in seen), default=0.0) > 0.1,
         "stop_sent_after_quit": any(t > t_quit and v == 0.0 for t, v in seen),
         "last_command_is_stop": bool(seen) and seen[-1][1] == 0.0, "terminal_restored": restored}
    r["pass"] = (r["exit_code"] == 0 and not r["traceback"] and r["drove_forward"] and r["stop_sent_after_quit"]
                 and r["last_command_is_stop"] and r["terminal_restored"])
    return r


def main():
    rclpy.init()
    node = rclpy.create_node("teleop_quit_check")
    cases = [run(node, how, raw) for how in ("ctrl-c", "x") for raw in (False, True)]
    node.destroy_node()
    rclpy.shutdown()
    ok = all(c["pass"] for c in cases)
    print(json.dumps({"pass": ok, "cases": cases}, indent=1))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
