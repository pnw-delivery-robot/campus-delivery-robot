#!/usr/bin/env python3
"""Drive the cart with W A S D from a terminal.

    ros2 launch cart_bringup control.launch.py use_sim_time:=false              # terminal 1 (on the cart)
    python tools/wasd_teleop.py                                                  # terminal 2 (on the cart too, by ssh from a laptop; keep it focused)

    W forward   S back   A turn left   D turn right   Q / E forward while turning
    Shift = faster   Space = stop and hold   R = go again (autonomy may drive)   X or Ctrl-C = quit
Hold a key to keep moving; let go and the cart stops after 0.4 s, and stays stopped.
Keys that come late over the Wi-Fi don't count (late_keys.py): when the laptop's terminal has not answered for 0.5 s the cart is told to stop, and it
drives again after you let go of the keys. Not inside tmux, screen or mosh: they answer for the laptop.

The commands go to /cmd_vel_key. The command mux (cart_bringup control.launch.py)
puts the keyboard above autonomy and below the gamepad, and the safety monitor still stops the cart for people
and curbs. With autonomy running, a held key takes over; afterwards the cart stays stopped until you press R
(hand_drive locks autonomy out, and /drive/resume lets it back in). The same after a sensor went silent: press R once,
when the sensor is back. An R pressed earlier or held down does not count. `--raw` sends straight to /cmd_vel (use it when
neither the mux nor perception is running; nothing protects you; the safety monitor, if it runs, sends zeros
against it). Through the monitor, reversing and turning are slower than asked (0.3 m/s, 0.4 rad/s).
On the real cart a keyboard is not an E-stop.
"""
import argparse
import errno
import math
import os
import select
import signal
import sys
import termios
import time
import tty
from contextlib import suppress
from pathlib import Path

import rclpy
import yaml
from geometry_msgs.msg import Twist
from std_msgs.msg import Empty
from rclpy.signals import SignalHandlerOptions

import late_keys
from cart_perception import messages

KEYS = {"w": (1, 0), "s": (-0.5, 0), "a": (0, 1), "d": (0, -1), "q": (1, 0.6), "e": (1, -0.6)}
FASTER = 1.5   # with Shift
QUIET = 0.1    # s of silence before "go again": a key command that arrives after it would lock autonomy out again
READY = "The keys drive."
LATE = "STOPPED: this terminal has not answered in 0.5 s, so a key press may be old. Let go of the keys; it drives again by itself once the answers come in time."


def write(fd, text):
    """What does not fit into a stalled link is left out. True: it went"""
    try:
        return os.write(fd, text) == len(text)
    except OSError:
        return False


def read(fd):
    """What has come, None when the terminal is gone"""
    try:
        return os.read(fd, 4096) or None
    except OSError as e:
        if e.errno == errno.EIO:
            return None
        raise


def terminal():
    """The terminal's file descriptor, or the end of the program with the reason"""
    if not sys.stdin.isatty():
        sys.exit("this needs a terminal: without one nobody can tell how old a key press is")
    if between := late_keys.someone_answers_for_the_laptop():
        sys.exit(f"not inside {between}: it runs on this computer and answers for the laptop, so a key that comes late over the Wi-Fi would look fresh. Start it in a plain ssh window")
    return sys.stdin.fileno()


def way_to_the_laptop(fd):
    """The terminal once more, for writing: a stalled link must not hold up the program. After `su` its name belongs to somebody else, and only /dev/tty opens"""
    for name in (os.ttyname(fd), "/dev/tty"):
        with suppress(OSError):
            return os.open(name, os.O_WRONLY | os.O_NOCTTY | os.O_NONBLOCK)
    sys.exit("this terminal can't be written to, so nobody can ask the laptop whether it is still there")


def key_by_key(fd):
    """No waiting for Enter, no echo, and Ctrl-S doesn't silence the program"""
    tty.setcbreak(fd)
    new = termios.tcgetattr(fd)
    new[0] &= ~termios.IXON
    termios.tcsetattr(fd, termios.TCSANOW, new)


def speeds(ch, walk, turn, top_speed):
    """What a key asks for"""
    lin, ang = KEYS.get(ch.lower(), (0, 0))
    cmd = Twist()
    cmd.linear.x = lin * min(walk * (FASTER if ch.isupper() else 1.0), top_speed)
    cmd.angular.z = ang * turn
    return cmd


def tell(terminal, told, fresh, running):
    """Say it when the keys begin or stop to count. Returns what was said last; the first answers take a moment, so not at once"""
    if fresh == told or not fresh and told is None and running < 2:
        return told
    return fresh if write(terminal, f"\r\n{READY if fresh else LATE}\r\n".encode()) else told


def give_back(fd, old, keys):
    if keys.waiting and select.select([fd], [], [], late_keys.LATE)[0]:      # the last answer belongs to us, not to the shell
        read(fd)
    with suppress(OSError, termios.error):                                  # the terminal is gone
        termios.tcflush(fd, termios.TCIFLUSH)                               # late keys are no commands for the shell either
        termios.tcsetattr(fd, termios.TCSANOW, old)


def main():
    cart = yaml.safe_load((Path(__file__).resolve().parents[1] / "params/cart.yaml").read_text())
    top_speed = cart["drivetrain"]["max_speed"]
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", action="store_true", help="publish to /cmd_vel, bypassing the safety monitor")
    ap.add_argument("--speed", type=float, default=round(top_speed / FASTER, 2),
                    help=f"m/s for W (Shift: {FASTER}x, never above the cart's {top_speed})")
    ap.add_argument("--turn", type=float, default=1.0, help="rad/s for A and D")
    a = ap.parse_args()
    fd = terminal()
    # Ctrl-C is handled here, not by rclpy: rclpy's handler shuts ROS down first, and then the stop
    # command below cannot be sent (and the terminal was left in raw mode).
    os.environ.update(messages.environment())
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = rclpy.create_node("wasd_teleop")
    pub = node.create_publisher(Twist, "/cmd_vel" if a.raw else "/cmd_vel_key", 10)
    resume = node.create_publisher(Empty, "/drive/resume", 10)
    old = termios.tcgetattr(fd)
    ask = way_to_the_laptop(fd)
    cmd, last, hold, go_again, keys, told, began = Twist(), -math.inf, False, math.inf, late_keys.Keys(), None, time.monotonic()
    try:
        key_by_key(fd)
        print(__doc__.split("\n\n")[1], "\npublishing to", pub.topic_name, flush=True)
        while rclpy.ok():
            now = time.monotonic()
            keys.ask(now, lambda question: write(ask, question))
            came = read(fd) if select.select([fd], [], [], 0.05)[0] else b""
            now = time.monotonic()
            if came is None:
                break
            for ch in keys.read(came, now):
                if ch in ("x", "X", "\x03"):
                    raise KeyboardInterrupt
                if ch in ("r", "R"):
                    last, hold, cmd, go_again = -math.inf, False, Twist(), min(go_again, now + QUIET)
                elif ch == " " or go_again == math.inf:         # Space takes the R back; other keys don't count until it went
                    cmd, last, hold, go_again = speeds(ch, a.speed, a.turn, top_speed), now, ch == " ", math.inf
            if now >= go_again:
                resume.publish(Empty())
                go_again = math.inf
            fresh = keys.may_drive(now)
            told = tell(ask, told, fresh, now - began)
            idle = now - last
            if idle > 0.4 or not fresh:
                cmd = Twist()
            # Go quiet a second after the last key. Space keeps sending zeros. Either way autonomy stays locked
            # out until R (hand_drive).
            if idle <= 1.0 or hold or a.raw:
                pub.publish(cmd)
    except KeyboardInterrupt:
        pass
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)    # a second Ctrl-C must not cut the stop short, or leave the terminal without echo
        try:
            for _ in range(3):  # the last word is always "stop"
                pub.publish(Twist())
                time.sleep(0.02)
        except Exception as e:  # ROS already gone: nothing left to stop through
            print("could not send the stop command:", e, file=sys.stderr)
        give_back(fd, old, keys)
        signal.signal(signal.SIGINT, signal.default_int_handler)
        with suppress(Exception):
            node.destroy_node()
            rclpy.shutdown()


if __name__ == "__main__":
    main()
