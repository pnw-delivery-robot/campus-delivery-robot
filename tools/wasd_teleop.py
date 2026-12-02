#!/usr/bin/env python3
"""Drive the cart with W A S D from a terminal. Works with the Gazebo window open or headless.

    ros2 launch cart_bringup campus.launch.py gui:=true follow_route:=false     # terminal 1
    python tools/wasd_teleop.py                                                  # terminal 2 (keep it focused)

    W forward   S back   A turn left   D turn right   Q / E forward while turning
    Shift = faster   Space = stop   X or Ctrl-C = quit
Hold a key to keep moving; let go and the cart stops after 0.4 s.

By default the commands go to /cmd_vel_in, through the safety monitor: the cart still stops for people and
curbs. `--raw` sends them straight to /cmd_vel (use it when perception is not running; nothing protects you).
Simulation first: on the real cart a keyboard is not an E-stop.
"""
import argparse
import select
import sys
import termios
import time
import tty

import rclpy
from geometry_msgs.msg import Twist

KEYS = {"w": (1, 0), "s": (-0.5, 0), "a": (0, 1), "d": (0, -1), "q": (1, 0.6), "e": (1, -0.6)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", action="store_true", help="publish to /cmd_vel, bypassing the safety monitor")
    ap.add_argument("--speed", type=float, default=0.8, help="m/s for W (Shift: 1.5x)")
    ap.add_argument("--turn", type=float, default=1.0, help="rad/s for A and D")
    a = ap.parse_args()
    rclpy.init()
    node = rclpy.create_node("wasd_teleop")
    pub = node.create_publisher(Twist, "/cmd_vel" if a.raw else "/cmd_vel_in", 10)
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd) if sys.stdin.isatty() else None
    if old:
        tty.setcbreak(fd)
    print(__doc__.split("\n\n")[1], "\npublishing to", pub.topic_name, flush=True)
    cmd, last = Twist(), 0.0
    try:
        while rclpy.ok():
            if select.select([sys.stdin], [], [], 0.05)[0]:
                ch = sys.stdin.read(1)
                if ch in ("x", "X", "\x03", ""):
                    break
                fast = 1.5 if ch.isupper() else 1.0
                lin, ang = KEYS.get(ch.lower(), (0, 0))
                cmd = Twist()
                cmd.linear.x, cmd.angular.z = lin * a.speed * fast, ang * a.turn
                last = time.time()
            if time.time() - last > 0.4:
                cmd = Twist()
            pub.publish(cmd)
    finally:
        pub.publish(Twist())
        if old:
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
