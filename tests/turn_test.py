#!/usr/bin/env python3
"""Can the cart turn? Skid-steer turning test on flat ground.

A six-wheel skid-steer cart turns by scrubbing its front and rear tyres sideways. If the motors can't
overcome that scrub, the cart can't pivot or follow tight curves. This test commands (v, w) on flat
ground and measures the yaw rate the cart actually reaches. Simulation only (DART contact model;
real tyre scrub depends on tread, inflation and surface).

    python tests/turn_test.py --torque 1.13 --grip 0.9 --v 0 --w 1.0
    python tests/turn_test.py --grid            # torque x grip x command table, JSON
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def one(torque, grip, v, w, seconds=8.0):
    from gz.msgs10.odometry_pb2 import Odometry
    from gz.msgs10.twist_pb2 import Twist
    from gz.transport13 import Node
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"turn_{os.getpid()}_{torque}_{grip}_{v}_{w}"
    (tmp / "models").mkdir(parents=True, exist_ok=True)
    p = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    p["randomization"] = {"wheel_friction": {f"{s}_{q}": grip for s in ("left", "right")
                                             for q in ("front", "middle", "rear")}}
    (tmp / "p.yaml").write_text(yaml.safe_dump(p))
    subprocess.run([sys.executable, str(ROOT / "tools/gen_model.py"), "--params", str(tmp / "p.yaml"),
                    "--out", str(tmp / "models/cart"), "--torque-limit", str(torque)], check=True, capture_output=True)
    world = (ROOT / "tools/gen_world.py")
    subprocess.run([sys.executable, str(world), "--rtf", "0", "--out", str(tmp / "w.sdf")], check=True,
                   capture_output=True)
    s = (tmp / "w.sdf").read_text()
    # flat ground only: move the cart away from the obstacles
    s = s.replace("<pose>0 0 0.01 0 0 0</pose></include>", "<pose>-20 0 0.01 0 0 0</pose></include>")
    (tmp / "w.sdf").write_text(s)
    plug = str(ROOT / "cart_gazebo/plugins")
    part = f"turn{os.getpid()}{int(time.time() * 1000) % 100000}"
    env = dict(os.environ, GZ_SIM_RESOURCE_PATH=str(tmp / "models"), GZ_PARTITION=part,
               GZ_SIM_SYSTEM_PLUGIN_PATH=plug + os.pathsep + os.environ.get("GZ_SIM_SYSTEM_PLUGIN_PATH", ""),
               PYTHONPATH=plug + os.pathsep + os.environ.get("PYTHONPATH", ""))
    os.environ["GZ_PARTITION"] = part
    srv = subprocess.Popen(["gz", "sim", "-s", "-r", "-v", "1", str(tmp / "w.sdf")], env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, preexec_fn=os.setsid)
    st = {"t": 0.0, "yaw": None, "x": 0.0, "y": 0.0}
    log = []

    def cb(m: Odometry):
        q = m.pose.orientation
        st["t"] = m.header.stamp.sec + m.header.stamp.nsec * 1e-9
        st["yaw"] = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        st["x"], st["y"] = m.pose.position.x, m.pose.position.y
        log.append((st["t"], st["yaw"], st["x"], st["y"]))

    node = Node()
    node.subscribe(Odometry, "/ground_truth", cb)
    pub = node.advertise("/cmd_vel", Twist)
    cmd = Twist()
    cmd.linear.x, cmd.angular.z = v, w
    t0 = time.time()
    try:
        while st["t"] < 2.0 + seconds and time.time() - t0 < 300:
            if st["t"] > 2.0:
                pub.publish(cmd)
            time.sleep(0.02)
    finally:
        os.killpg(os.getpgid(srv.pid), signal.SIGTERM)
    seg = [r for r in log if r[0] > 4.0]  # after 2 s of commanding
    if len(seg) < 2:
        return {"error": "no data"}
    unwrap, total = seg[0][1], 0.0
    for r in seg[1:]:
        d = math.atan2(math.sin(r[1] - unwrap), math.cos(r[1] - unwrap))
        total += d
        unwrap = r[1]
    dt = seg[-1][0] - seg[0][0]
    dist = sum(math.hypot(b[2] - a[2], b[3] - a[3]) for a, b in zip(seg[:-1], seg[1:]))
    yr = total / dt
    return {"torque_nm": torque, "grip": grip, "cmd_v": v, "cmd_w": w, "yaw_rate": round(yr, 3),
            "yaw_rate_fraction": round(yr / w, 2) if w else None, "speed": round(dist / dt, 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--torque", type=float, default=1.13)
    ap.add_argument("--grip", type=float, default=0.9)
    ap.add_argument("--v", type=float, default=0.0)
    ap.add_argument("--w", type=float, default=1.0)
    ap.add_argument("--grid", action="store_true")
    a = ap.parse_args()
    if a.grid:
        rows = []
        for tq, g, (v, w) in itertools.product((0.56, 1.13, 2.26), (0.5, 0.9), ((0.0, 0.8), (0.6, 0.4))):
            r = one(tq, g, v, w)
            rows.append(r)
            print(json.dumps(r), flush=True)
    else:
        print(json.dumps(one(a.torque, a.grip, a.v, a.w)), flush=True)
    os._exit(0)


if __name__ == "__main__":
    main()
