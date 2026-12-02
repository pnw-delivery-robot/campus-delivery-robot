#!/usr/bin/env python3
"""Manual driving on top of autonomy, end to end, in the campus simulation.

Starts campus.launch.py with the route follower and a (faked) gamepad, then checks three things:
  1. the cart drives the route on its own, through the command mux and the safety monitor;
  2. while the gamepad's enable button is held with the stick pulled back, the cart reverses;
  3. after the gamepad goes quiet, the route follower has the cart again.
Simulation only. A real gamepad is not involved: this test publishes the /joy messages itself.

    python tests/campus_manual_override_check.py --out override.json     # about 4 minutes
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import rclpy
from nav_msgs.msg import Odometry
from sensor_msgs.msg import Joy
from std_msgs.msg import Float32


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    env = dict(os.environ, GZ_PARTITION=f"override{os.getpid()}")
    log = open(f"/tmp/override_{os.getpid()}.log", "w")
    launch = subprocess.Popen(["ros2", "launch", "cart_bringup", "campus.launch.py", "gamepad:=true"], env=env,
                              stdout=log, stderr=subprocess.STDOUT, preexec_fn=os.setsid)
    rclpy.init()
    n = rclpy.create_node("manual_override_check")
    st = {"t": None, "v": 0.0, "progress": None}

    def on_odom(m: Odometry):
        st["t"] = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
        st["v"] = m.twist.twist.linear.x

    n.create_subscription(Odometry, "/odom", on_odom, 10)
    n.create_subscription(Float32, "/route_follower/progress", lambda m: st.update(progress=m.data), 10)
    joy = n.create_publisher(Joy, "/joy", 10)

    def phase(sim_seconds, pad=None, wall=600):
        """Run for a stretch of simulated time; return the mean speed and the route progress at the end."""
        t0, w0, speeds = st["t"], time.time(), []
        while st["t"] - t0 < sim_seconds and time.time() - w0 < wall:
            if pad is not None:
                m = Joy()
                m.header.stamp = n.get_clock().now().to_msg()
                m.axes = [0.0, pad, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
                m.buttons = [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0]
                joy.publish(m)
            rclpy.spin_once(n, timeout_sec=0.05)
            if st["t"] - t0 > sim_seconds / 2:
                speeds.append(st["v"])
        return {"mean_speed_mps": round(sum(speeds) / max(len(speeds), 1), 2), "route_progress": round(st["progress"] or 0.0, 4)}

    res = {"note": "simulation only; the gamepad is faked as /joy messages"}
    try:
        w0 = time.time()
        while (st["t"] is None or st["progress"] is None or st["progress"] < 0.003) and time.time() - w0 < 420:
            rclpy.spin_once(n, timeout_sec=0.1)
        if st["t"] is None or st["progress"] is None:
            raise RuntimeError("the simulation or the route follower did not come up")
        res["1_autonomy"] = phase(8.0)
        res["2_gamepad_reverse"] = phase(6.0, pad=-1.0)
        res["3_autonomy_again"] = phase(10.0)
        res["checks"] = {
            "drives the route alone": res["1_autonomy"]["mean_speed_mps"] > 0.2,
            "gamepad reverses the cart": res["2_gamepad_reverse"]["mean_speed_mps"] < -0.2,
            "route progress resumes": res["3_autonomy_again"]["route_progress"] > res["2_gamepad_reverse"]["route_progress"]
            and res["3_autonomy_again"]["mean_speed_mps"] > 0.2,
        }
        res["all_pass"] = all(res["checks"].values())
    except Exception as e:  # noqa: BLE001
        res["error"], res["all_pass"] = str(e), False
    finally:
        os.killpg(os.getpgid(launch.pid), signal.SIGINT)
        time.sleep(3)
        try:
            os.killpg(os.getpgid(launch.pid), signal.SIGKILL)
        except ProcessLookupError:
            pass
    print(json.dumps(res, indent=1))
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1) + "\n")
    sys.stdout.flush()
    os._exit(0 if res["all_pass"] else 1)


if __name__ == "__main__":
    main()
