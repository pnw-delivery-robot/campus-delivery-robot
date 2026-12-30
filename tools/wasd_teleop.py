#!/usr/bin/env python3
"""Drive the cart with W A S D from a terminal.

    ros2 launch cart_bringup control.launch.py use_sim_time:=false              # terminal 1 (on the cart)
    python tools/wasd_teleop.py                                                  # terminal 2 (on the cart too, by ssh from a laptop; keep it focused)

    W forward   S back   A turn left   D turn right   Q / E forward while turning
    Shift = faster   Space = stop and hold   R = go again (autonomy may drive)   X or Ctrl-C = quit
Hold a key to keep moving; let go and the cart stops after 0.4 s, and stays stopped.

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
import os
import select
import sys
import termios
import time
import tty
from pathlib import Path

import rclpy
import yaml
from geometry_msgs.msg import Twist
from std_msgs.msg import Empty
from rclpy.signals import SignalHandlerOptions

from cart_perception import messages

KEYS = {"w": (1, 0), "s": (-0.5, 0), "a": (0, 1), "d": (0, -1), "q": (1, 0.6), "e": (1, -0.6)}
FASTER = 1.5   # with Shift


def main():
    cart = yaml.safe_load((Path(__file__).resolve().parents[1] / "params/cart.yaml").read_text())
    top_speed = cart["drivetrain"]["max_speed"]
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", action="store_true", help="publish to /cmd_vel, bypassing the safety monitor")
    ap.add_argument("--speed", type=float, default=round(top_speed / FASTER, 2),
                    help=f"m/s for W (Shift: {FASTER}x, never above the cart's {top_speed})")
    ap.add_argument("--turn", type=float, default=1.0, help="rad/s for A and D")
    a = ap.parse_args()
    # Ctrl-C is handled here, not by rclpy: rclpy's handler shuts ROS down first, and then the stop
    # command below cannot be sent (and the terminal was left in raw mode).
    os.environ.update(messages.environment())
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = rclpy.create_node("wasd_teleop")
    pub = node.create_publisher(Twist, "/cmd_vel" if a.raw else "/cmd_vel_key", 10)
    resume = node.create_publisher(Empty, "/drive/resume", 10)
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd) if sys.stdin.isatty() else None
    if old:
        tty.setcbreak(fd)
    print(__doc__.split("\n\n")[1], "\npublishing to", pub.topic_name, flush=True)
    cmd, last, hold = Twist(), 0.0, False
    try:
        while rclpy.ok():
            if select.select([sys.stdin], [], [], 0.05)[0]:
                ch = sys.stdin.read(1)
                if ch in ("x", "X", "\x03", ""):
                    break
                if ch in ("r", "R"):
                    # go quiet first: a key command arriving after the resume would lock autonomy out again
                    last, hold, cmd = 0.0, False, Twist()
                    time.sleep(0.1)
                    resume.publish(Empty())
                    continue
                fast = FASTER if ch.isupper() else 1.0
                lin, ang = KEYS.get(ch.lower(), (0, 0))
                cmd = Twist()
                cmd.linear.x = lin * min(a.speed * fast, top_speed)
                cmd.angular.z = ang * a.turn
                last, hold = time.time(), ch == " "
            idle = time.time() - last
            if idle > 0.4:
                cmd = Twist()
            # Go quiet a second after the last key. Space keeps sending zeros. Either way autonomy stays locked
            # out until R (hand_drive).
            if idle <= 1.0 or hold or a.raw:
                pub.publish(cmd)
    except KeyboardInterrupt:
        pass
    finally:
        if old:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        try:
            for _ in range(3):  # the last word is always "stop"
                pub.publish(Twist())
                time.sleep(0.02)
            node.destroy_node()
            rclpy.shutdown()
        except Exception as e:  # ROS already gone: nothing left to stop through
            print("could not send the stop command:", e, file=sys.stderr)


if __name__ == "__main__":
    main()
