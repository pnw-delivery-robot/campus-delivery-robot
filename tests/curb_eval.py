#!/usr/bin/env python3
"""SIMULATION ONLY. Curb / step detection on the test track. NOT RE-RUN since the curb sensors became
two-zone VL53L1X (2026-12-01): its 3 cm steps are below what the slope test flags by design, and the
constants below are for the old pose. Use tests/campus_drop_test.py for curbs and ramps.

Drives straight over the test track (bump under the left wheels at x=2, a full-width step up at x=4
and down at x=6, a 1:12 ramp at x=8) with the curb detector running, and reports where each event was
first flagged relative to the obstacle, i.e. how much warning the ToF geometry gives.

    source install/setup.bash && python tests/curb_eval.py --out runs/curb
"""
import argparse
import json
import os
import signal
import subprocess
import time
from pathlib import Path

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from std_msgs.msg import String

ROOT = Path(__file__).resolve().parents[1]
EVENTS = {"bump_left_up": (2.0 - 0.15, "left", "rise"), "step_up": (4.0, None, "rise"),
          "step_down": (6.0, None, "drop"), "ramp_start": (8.0, None, "rise")}
FRONT_WHEEL_X = 0.25 + 0.075   # front of the front tyre, base_link
TOF_REACH = 0.292 + 0.2 / 0.5774   # where the ToF beam meets flat ground (x 0.292, z 0.2, 30 deg): 0.638 m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--speed", type=float, default=0.5)
    ap.add_argument("--out", default=str(ROOT / "runs/curb"))
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, GZ_PARTITION=f"curb{os.getpid()}")
    procs = [subprocess.Popen(cmd, env=env, stdout=open(out / f"{name}.log", "w"), stderr=subprocess.STDOUT,
                              preexec_fn=os.setsid) for name, cmd in (
        ("sim", ["ros2", "launch", "cart_bringup", "sim.launch.py"]),
        ("curb", ["ros2", "run", "cart_perception", "curb_detector", "--ros-args", "-p", "use_sim_time:=true"]))]
    rclpy.init()
    n = Node("curb_eval")
    st = {"x": None, "t": 0.0}
    log = []

    def on_gt(m):
        st["x"] = m.pose.pose.position.x
        st["t"] = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9

    def on_curb(m):
        if st["x"] is not None:
            parts = dict(kv.split("=") for kv in m.data.split() if "=" in kv)
            log.append((st["x"], parts.get("left"), parts.get("right"), parts.get("left_m"), parts.get("right_m")))

    n.create_subscription(Odometry, "/ground_truth", on_gt, 10)
    n.create_subscription(String, "/perception/curb", on_curb, 50)
    pub = n.create_publisher(Twist, "/cmd_vel", 10)
    cmd = Twist()
    cmd.linear.x = a.speed
    t0 = time.time()
    try:
        while time.time() - t0 < 900:
            rclpy.spin_once(n, timeout_sec=0.02)
            if st["x"] is not None and st["t"] > 3.0:
                pub.publish(cmd)
            if st["x"] is not None and st["x"] > 9.0:
                break
    finally:
        pub.publish(Twist())
        for p in procs:
            os.killpg(os.getpgid(p.pid), signal.SIGINT)
        time.sleep(3)
    res = {"title": "SIMULATION ONLY - ToF curb detection on the test track", "speed_mps": a.speed,
           "max_possible_warning_m": round(TOF_REACH - FRONT_WHEEL_X, 3), "events": {}}
    for name, (x_obs, side, want) in EVENTS.items():
        first = next((r for r in log if r[0] > x_obs - TOF_REACH - 0.15 and r[0] < x_obs + 0.5 and
                      ((side or "left") == "left" and r[1] == want or (side or "right") == "right" and r[2] == want)),
                     None)
        if first:
            warn = x_obs - (first[0] + FRONT_WHEEL_X)
            res["events"][name] = {"flagged": True, "cart_x": round(first[0], 3),
                                   "warning_before_front_tyre_m": round(warn, 3)}
        else:
            res["events"][name] = {"flagged": False}
    flat = [r for r in log if 0.5 < r[0] < 1.05]   # before the beam reaches the bump at 1.85 m
    res["false_flags_on_flat_ground"] = sum(1 for r in flat if r[1] != "ok" or r[2] != "ok")
    res["flat_samples"] = len(flat)
    (out / "curb.json").write_text(json.dumps(res, indent=1))
    with open(out / "curb_log.csv", "w") as f:
        f.write("cart_x,left,right,left_m,right_m\n")
        for r in log:
            f.write(",".join(str(v) for v in r) + "\n")
    print(json.dumps(res, indent=1), flush=True)
    os._exit(0)


if __name__ == "__main__":
    main()
