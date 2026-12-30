#!/usr/bin/env python3
"""Who wins: autonomy, keyboard or gamepad? Checks the command mux, its lock and hand_drive under real ROS 2,
without a simulator and without a real gamepad (the pad is faked as /joy messages).

    ros2 launch cart_bringup control.launch.py use_sim_time:=false   # started by this test (mux + hand_drive)
    python tests/teleop_mux_check.py

Expected on /cmd_vel_in: nothing from autonomy until it is resumed; the keyboard's command while it speaks, and
nothing from autonomy afterwards until a resume; the gamepad's while a dead-man button is held on a pad that was
let go first, above both; nothing from the stick alone; zero, then nothing, when the pad goes silent with the
stick held, and nothing when it comes back still held; nothing from autonomy when hand_drive is killed.
The safety monitor is faked too (/perception/safety): after a silent sensor autonomy waits for a new resume. hand_drive
is given a made-up /sys and /proc, in which joy_node has the one checked pad open, and later another one.
The same rules run without ROS, with a model of the mux, in cart_perception/test/test_hand.py.
"""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import rclpy
import yaml
from geometry_msgs.msg import Twist
from sensor_msgs.msg import Joy
from std_msgs.msg import Empty, String

from cart_perception import messages

ROOT = Path(__file__).resolve().parents[1]
FULL = yaml.safe_load((ROOT / "params/cart.yaml").read_text())["drivetrain"]["max_speed"]
WALK = round(FULL / 1.5, 2)
CREEP = yaml.safe_load((ROOT / "params/cart.yaml").read_text())["drivetrain"]["creep_speed"]


def fake_linux(root):
    """One Bluetooth pad that joy_node has open, and settings in which it is the checked one. Returns the settings file."""
    for event, name in (("event5", "Test Pad"), ("event6", "Another Pad")):
        d = root / "sys/class/input" / event / "device"
        for sub in ("id", "capabilities"):
            (d / sub).mkdir(parents=True)
        for file, text in (("name", name), ("uniq", ""), ("id/bustype", "0005"), ("id/vendor", "1234"), ("id/product", "0001"),
                           ("capabilities/key", "7fdb000000000000 0 0 0 0"), ("capabilities/abs", "3003f")):
            (d / file).write_text(text + "\n")
    (root / "proc/77/fd").mkdir(parents=True)
    (root / "proc/77/comm").write_text("joy_node\n")
    (root / "proc/77/fd/3").symlink_to("/dev/input/event5")
    y = yaml.safe_load((ROOT / "cart_bringup/config/gamepad.yaml").read_text())
    y["hand_drive"]["ros__parameters"].update(pad_name="Test Pad", pad_id="0005:1234:0001", pad_checked=True, input_root=str(root),
                                              enable_button=4, full_button=5, inch_button=0, creep_button=2, resume_button=7, axis_linear=1, axis_angular=0)
    (root / "gamepad.yaml").write_text(yaml.safe_dump(y))
    return root / "gamepad.yaml"


def main():
    env = dict(os.environ)
    os.environ.update(messages.environment())    # this check plays the safety monitor: it must not be held up either
    linux = Path(tempfile.mkdtemp(prefix="mux_check_"))
    settings = fake_linux(linux)
    procs = [subprocess.Popen(["ros2", "launch", "cart_bringup", "control.launch.py", "use_sim_time:=false", "log:=false", f"pad_settings:={settings}"], env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=os.setsid)]
    rclpy.init()
    n = rclpy.create_node("teleop_mux_check")
    got = {"v": None, "w": None, "t": 0.0}
    mode = {"now": None}
    n.create_subscription(Twist, "/cmd_vel_in", lambda m: got.update(v=m.linear.x, w=m.angular.z, t=time.time()), 10)
    n.create_subscription(String, "/drive/mode", lambda m: mode.update(now=m.data.split()[0]), 10)
    pubs = {t: n.create_publisher(Twist, t, 10) for t in ("/cmd_vel_auto", "/cmd_vel_key")}
    joy_pub = n.create_publisher(Joy, "/joy", 10)
    safety_pub = n.create_publisher(String, "/perception/safety", 10)
    safety = {"says": "clear"}
    resume_pub = n.create_publisher(Empty, "/drive/resume", 10)
    count = [0]

    def twist(v, w=0.0):
        m = Twist()
        m.linear.x, m.angular.z = v, w
        return m

    def pad(enable=False, turbo=False, inch=False, start=False, creep=False, stick_y=0.0, stick_x=0.0):
        count[0] += 1
        m = Joy()
        m.header.stamp = n.get_clock().now().to_msg()
        # a real thumb is never perfectly still: something changes in every message (hand_drive's frozen-pad rule)
        m.axes = [stick_x, stick_y, 0.0, 0.001 * (count[0] % 7), 0.0, 0.0, 0.0, 0.0]
        m.buttons = [int(inch), 0, int(creep), 0, int(enable), int(turbo), 0, int(start), 0, 0, 0]
        return m

    def run(seconds, auto=None, key=None, joy=None, frozen=None):
        """Publish the given sources at 20 Hz for a while; return the last /cmd_vel_in seen in the final 0.3 s.
        frozen: a /joy message repeated unchanged, as joy_node does for a pad whose link died."""
        end = time.time() + seconds
        while time.time() < end:
            safety_pub.publish(String(data=safety["says"]))
            if auto is not None:
                pubs["/cmd_vel_auto"].publish(twist(*auto))
            if key is not None:
                pubs["/cmd_vel_key"].publish(twist(*key))
            if joy is not None:
                joy_pub.publish(pad(**joy))
            if frozen is not None:
                frozen.header.stamp = n.get_clock().now().to_msg()
                joy_pub.publish(frozen)
            rclpy.spin_once(n, timeout_sec=0.05)
        return (round(got["v"], 2), round(got["w"], 2)) if got["v"] is not None and time.time() - got["t"] < 0.3 else None

    def resume(auto=(0.3, 0.0)):
        resume_pub.publish(Empty())
        return run(1.0, auto=auto)

    results = []

    def check(name, value, want, says=None):
        ok = value == want if None in (value, want) else abs(value[0] - want[0]) < 0.02 and abs(value[1] - want[1]) < 0.02
        ok = ok and (says is None or mode["now"] == says)
        results.append({"case": name, "cmd_vel_in": value, "expected": want, "mode": mode["now"],
                        "expected_mode": says, "pass": bool(ok)})

    A = (0.3, 0.0)
    try:
        t0 = time.time()
        while mode["now"] is None and time.time() - t0 < 40:                    # wait for hand_drive to come up
            run(0.5, auto=A)
        run(1.0, auto=A)
        check("at start autonomy is locked out", run(1.5, auto=A), None, "hold:start")
        check("resumed: autonomy alone", resume(), A, "auto")
        # taking the cart from autonomy, hand_drive first says zero for 0.5 s, and that holds the mux for another 0.5 s
        check("keyboard over autonomy", run(1.6, auto=A, key=(0.55, 0.0)), (0.55, 0.0))
        check("keyboard quiet: autonomy does not come back", run(1.5, auto=A), None, "hold:keyboard")
        check("resumed again: autonomy", resume(), A, "auto")
        check("a pad that shows up with the dead-man already held: does not drive, but stops autonomy",
              run(1.5, auto=A, joy=dict(enable=True, stick_y=1.0)), None, "hold:let-go-first")
        run(0.6, auto=A, joy={})                                                # let go of everything
        check("gamepad, dead-man held, stick forward: over both",
              run(1.5, auto=A, key=(0.55, 0.0), joy=dict(enable=True, stick_y=1.0)), (WALK, 0.0), "hand:walk")
        check("gamepad, full-speed button too", run(1.5, auto=A, joy=dict(enable=True, turbo=True, stick_y=1.0)), (FULL, 0.0), "hand:full")
        check("gamepad, dead-man held, stick left: turns left", run(1.5, auto=A, joy=dict(enable=True, stick_x=1.0)), (0.0, 0.8), "hand:walk")
        check("gamepad, inch button: slow", run(1.5, auto=A, joy=dict(inch=True, stick_y=1.0)), (0.3, 0.0), "hand:inch")
        check("dead-man let go, stick still forward: stopped, autonomy stays out",
              run(1.5, auto=A, joy=dict(enable=False, stick_y=1.0)), None, "hold:released")
        check("resumed: autonomy", resume(), A, "auto")
        run(0.6, auto=A, joy={})
        run(1.0, auto=A, joy=dict(enable=True, stick_y=1.0))
        stuck = pad(enable=True, stick_y=1.0)
        check("link dead, last state repeated: zero within half a second", run(0.5, auto=A, frozen=stuck), (0.0, 0.0), "hold:pad-frozen")
        check("and autonomy does not take the cart", run(1.5, auto=A, frozen=stuck), None, "hold:pad-frozen")
        check("pad silent: still held", run(1.0, auto=A), None, "hold:pad-frozen")
        check("pad back with the stick held: nothing", run(1.5, auto=A, joy=dict(enable=True, stick_y=1.0)), None, "hold:pad-frozen")
        run(0.6, auto=A, joy={})
        check("let go and pressed again: drives", run(1.0, auto=A, joy=dict(enable=True, stick_y=1.0)), (WALK, 0.0), "hand:walk")
        check("pad silent with the stick held: zero", run(0.6, auto=A), (0.0, 0.0), "hold:pad-lost")
        check("resumed from the laptop: autonomy", resume(), A, "auto")
        safety["says"] = "no-data:2d-lidar"
        check("a sensor goes silent: autonomy is out", run(1.0, auto=A, joy={}), None, "hold:sensor-silent")
        check("Start and R while it is silent: nothing", (run(0.5, auto=A, joy=dict(start=True)), resume_pub.publish(Empty()), run(0.5, auto=A, joy={}))[2],
              None, "hold:sensor-silent")
        check("the creep button while a LiDAR is silent: slow", run(1.0, auto=A, key=(0.55, 0.0), joy=dict(creep=True, stick_y=1.0)), (CREEP, 0.0), "hand:creep")
        safety["says"] = "no-data:2d-lidar,curb-left"
        run(0.6, auto=A, joy={})
        check("the creep button while a curb sensor is silent too: nothing", run(1.0, auto=A, joy=dict(creep=True, stick_y=1.0)), None)
        safety["says"] = "no-data:2d-lidar"                                     # hand_drive has to hear it before the press: a press counts for what is silent then
        run(0.6, auto=A, joy={})
        check("only the LiDAR is silent again, pressed anew: slow", run(0.6, auto=A, joy=dict(creep=True, stick_y=1.0)), (CREEP, 0.0), "hand:creep")
        safety["says"] = "clear"
        check("the LiDAR is back with the creep button held: over", run(1.0, auto=A, joy=dict(creep=True, stick_y=1.0)), None, "hold:lidar-back")
        run(0.6, auto=A, joy={})
        run(0.6, auto=A, joy=dict(start=True))                                  # autonomy has the cart when the next one goes silent
        safety["says"] = "no-data:2d-lidar"
        run(1.0, auto=A, joy={})
        safety["says"] = "clear"
        check("the sensor is back: autonomy waits", run(1.5, auto=A, joy={}), None, "hold:press-start")
        check("Start pressed now: autonomy", run(1.0, auto=A, joy=dict(start=True)), A, "auto")
        run(0.6, auto=A, joy={})
        (linux / "proc/77/fd/3").unlink()
        (linux / "proc/77/fd/3").symlink_to("/dev/input/event6")
        run(0.6, auto=A, joy={})
        check("joy_node listens to another pad: its dead-man does nothing", run(1.5, auto=A, joy=dict(enable=True, stick_y=1.0)), A, "auto")
        subprocess.run(["pkill", "-9", "-g", str(os.getpgid(procs[0].pid)), "-f", "hand_drive"], check=False)    # ours only
        check("hand_drive killed: the mux locks autonomy out by itself", run(2.0, auto=A), None)
    finally:
        for p in procs:
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGINT)
            except ProcessLookupError:
                pass
    res = {"all_pass": all(r["pass"] for r in results) and len(results) == 29, "cases": results}
    print(json.dumps(res, indent=1))
    sys.stdout.flush()
    os._exit(0 if res["all_pass"] else 1)


if __name__ == "__main__":
    main()
