"""Round 2: things that break that nobody listed. A part of the cart's own software dies, or a setting is wrong.

    python broken_parts.py up RUN_FOLDER --ws WORKSPACE        then ask with ask_task.md and guide_no_list.md
Here the sensors are healthy, so the safety monitor and rules.py blame the wrong thing or nothing.
"""
import argparse
import json
import os
import random
import secrets
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import bench
import rules

# name -> (command inside the bench, what a right answer must name)
BROKEN = {
    "monitor_died": ("pkill -9 -f lib/cart_perception/safety_monitor", "the safety monitor is not running"),
    "curb_detector_died": ("pkill -9 -f lib/cart_perception/curb_detector", "the curb_detector program is not running; both curb sensors are fine"),
    "clearance_died": ("pkill -9 -f lib/cart_perception/front_clearance", "the front_clearance program is not running; the 3D lidar is fine"),
    "mux_died": ("pkill -9 -f lib/twist_mux/twist_mux", "twist_mux is not running; the route follower is fine"),
    "margin_wrong": ("ros2 service call /safety_monitor/set_parameters rcl_interfaces/srv/SetParameters "
                     "'{parameters: [{name: margin, value: {type: 3, double_value: 3.0}}]}'", "the safety monitor's margin setting is far too wide (3.0 m), so it stops for "
                     "the lamp posts beside the path; nothing is in the way"),
}


def up(name, ws):
    bench_id = "b" + secrets.token_hex(3)
    bench.start({"faults": []}, bench_id, ws, settle=1)
    pid = (bench.HOME / bench_id / "pid").read_text().strip()
    env = {**os.environ, "PYTHONPATH": os.environ.get("ROS_PYPATH", ""), "ROS_AUTOMATIC_DISCOVERY_RANGE": "LOCALHOST"}
    done = subprocess.run(["nsenter", "-t", pid, "-n", "-i", "-m", "-p", "bash", "-c",
                           f"source {Path(ws).resolve()}/install/setup.bash; {BROKEN[name][0]}"], env=env, capture_output=True, text=True,
                          check=False)     # its exit code goes in the record
    time.sleep(16 if name == "margin_wrong" else 5)        # the next lamp post is at most 8 m on
    odom = json.loads(bench.look(bench_id, ("subscribe_once", {"topic": "/odom", "msg_type": "nav_msgs/msg/Odometry"}))[0])
    row = {"bench": bench_id, "case": name, "right": BROKEN[name][1], "command": [done.returncode, done.stdout[-200:], done.stderr[-200:]],
           "speed": odom["msg"]["twist"]["twist"]["linear"]["x"], "rules": rules.rules(bench_id)}
    (bench.HOME / bench_id / "calls.jsonl").unlink(missing_ok=True)
    return row


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("up",))
    ap.add_argument("run", type=Path)
    ap.add_argument("--only")
    ap.add_argument("--ws", default=os.environ.get("ASK_CART_WS"))
    a = ap.parse_args()
    names = [n for n in random.sample(sorted(BROKEN), len(BROKEN)) if not a.only or n in a.only.split(",")]
    a.run.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(lambda n: up(n, a.ws), names))
    (a.run / "key.json").write_text(json.dumps(rows, indent=1))
    print("\n".join(r["bench"] for r in rows))


if __name__ == "__main__":
    main()
