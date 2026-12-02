#!/usr/bin/env python3
"""Who wins: autonomy, keyboard or gamepad? Checks the command mux and the gamepad mapping without a simulator
and without a real gamepad (the pad is faked as /joy messages).

    ros2 launch cart_bringup control.launch.py gamepad:=false use_sim_time:=false   # started by this test
    python tests/teleop_mux_check.py

Expected on /cmd_vel_in: autonomy's command when nobody else speaks; the keyboard's while it speaks; the
gamepad's while the enable button is held, above both; nothing from the gamepad without the enable button;
autonomy again half a second after the others go quiet.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time

import rclpy
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Joy


def main():
    env = dict(os.environ)
    procs = [subprocess.Popen(["ros2", "launch", "cart_bringup", "control.launch.py", "use_sim_time:=false"], env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=os.setsid),
             # the gamepad half without joy_node: this test plays the pad
             subprocess.Popen(["ros2", "run", "teleop_twist_joy", "teleop_node", "--ros-args", "-r", "__node:=teleop_twist_joy_node",
                               "--params-file", _cfg("gamepad.yaml"), "-r", "cmd_vel:=/cmd_vel_joy"], env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=os.setsid)]
    rclpy.init()
    n = rclpy.create_node("teleop_mux_check")
    got = {"v": None, "w": None, "t": 0.0}
    n.create_subscription(Twist, "/cmd_vel_in", lambda m: got.update(v=m.linear.x, w=m.angular.z, t=time.time()), 10)
    pubs = {t: n.create_publisher(Twist, t, 10) for t in ("/cmd_vel_auto", "/cmd_vel_key")}
    joy_pub = n.create_publisher(Joy, "/joy", 10)

    def twist(v, w=0.0):
        m = Twist()
        m.linear.x, m.angular.z = v, w
        return m

    def pad(enable=False, turbo=False, stick_y=0.0, stick_x=0.0):
        m = Joy()
        m.header.stamp = n.get_clock().now().to_msg()
        m.axes = [stick_x, stick_y, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        m.buttons = [0, 0, 0, 0, int(enable), int(turbo), 0, 0, 0, 0, 0]
        return m

    def run(seconds, auto=None, key=None, joy=None):
        """Publish the given sources at 20 Hz for a while; return the last /cmd_vel_in seen in the final 0.3 s."""
        end = time.time() + seconds
        while time.time() < end:
            if auto is not None:
                pubs["/cmd_vel_auto"].publish(twist(*auto))
            if key is not None:
                pubs["/cmd_vel_key"].publish(twist(*key))
            if joy is not None:
                joy_pub.publish(pad(**joy))
            rclpy.spin_once(n, timeout_sec=0.05)
        return (round(got["v"], 2), round(got["w"], 2)) if got["v"] is not None and time.time() - got["t"] < 0.3 else None

    results = []

    def check(name, value, want):
        ok = value is not None and want is not None and abs(value[0] - want[0]) < 0.02 and abs(value[1] - want[1]) < 0.02
        results.append({"case": name, "cmd_vel_in": value, "expected": want, "pass": bool(ok)})

    try:
        t0 = time.time()
        while run(0.5, auto=(0.3, 0.0)) is None and time.time() - t0 < 40:     # wait for the mux to come up
            pass
        check("autonomy alone", run(1.0, auto=(0.3, 0.0)), (0.3, 0.0))
        check("keyboard over autonomy", run(1.0, auto=(0.3, 0.0), key=(0.55, 0.0)), (0.55, 0.0))
        check("gamepad, enable held, stick forward: over both", run(1.5, auto=(0.3, 0.0), key=(0.55, 0.0), joy=dict(enable=True, stick_y=1.0)), (0.4, 0.0))
        check("gamepad, full-speed button, stick forward", run(1.5, auto=(0.3, 0.0), joy=dict(enable=True, turbo=True, stick_y=1.0)), (0.85, 0.0))
        check("gamepad, enable held, stick left: turns left", run(1.5, auto=(0.3, 0.0), joy=dict(enable=True, stick_x=1.0)), (0.0, 0.8))
        check("gamepad stick without the enable button: ignored", run(1.5, auto=(0.3, 0.0), joy=dict(enable=False, stick_y=1.0)), (0.3, 0.0))
        check("everyone else quiet again: autonomy", run(1.5, auto=(0.3, 0.0)), (0.3, 0.0))
    finally:
        for p in procs:
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGINT)
            except ProcessLookupError:
                pass
    res = {"all_pass": all(r["pass"] for r in results) and len(results) == 7, "cases": results}
    print(json.dumps(res, indent=1))
    sys.stdout.flush()
    os._exit(0 if res["all_pass"] else 1)


def _cfg(name):
    from ament_index_python.packages import get_package_share_directory
    return os.path.join(get_package_share_directory("cart_bringup"), "config", name)


if __name__ == "__main__":
    main()
