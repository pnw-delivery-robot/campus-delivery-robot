#!/usr/bin/env python3
"""The cart struggles on grass and does not on the path. Simulation only.

Jih, 9 Dec: "the main idea is that the cart stay on path, if it deviates then yes, it should struggle."
Until then a walk and the lawn beside it were one collision surface: the cart drove on grass as on concrete.
Now the lawn is its own surface, a little higher than the walk, and every wheel on it is held
back by rolling resistance (`ground.turf` in worlds_src/pnw_hammond_extra.yaml, cart_gazebo/plugins/terrain_drag.py).
This drives the same command five times beside the main walk:

  on the walk            the reference
  on the lawn            must get clearly less far in the same time, but must still move
  off the walk           from the walk straight at the lawn: reported, it may be stopped by the lip or get on
  back onto the walk     from the lawn to the walk: must arrive (the cart is not trapped on the grass)
  one side on the lawn   along the walk's edge with the right wheels on the grass: reported, the grass pulls that side

    colcon build --packages-select cart_gazebo && source install/setup.bash
    python tests/campus_grass_test.py --torque 2.26 --grip 0.5

2.26 N.m a wheel is what the motors can sustain, the same as the route drive. With the simulator's default cap
(4.59, half of stall) the cart does not slow on this lawn: it only works harder, above what the motors sustain.

The numbers for grass are estimates chosen to make leaving the path cost something. They are not measured on
PNW's lawns and say nothing about the real cart on real grass.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from gz.msgs10.boolean_pb2 import Boolean
from gz.msgs10.odometry_pb2 import Odometry
from gz.msgs10.pose_pb2 import Pose
from gz.msgs10.twist_pb2 import Twist
from gz.transport13 import Node

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
LAWN_AT_MOST, LAWN_AT_LEAST = 0.75, 0.05      # share of the walk's distance the cart may / must cover on the lawn
# beside the main walk south of the car park's pads: walk x -70.0 to -66.0, lawn to the west (2023 aerial)
CASES = [
    {"name": "on the walk", "start": [-68.0, -196.0], "dir": [0, -1], "seconds": 10.0},
    {"name": "on the lawn", "start": [-73.5, -196.0], "dir": [0, -1], "seconds": 10.0},
    {"name": "off the walk", "start": [-68.6, -212.0], "dir": [-1, 0], "seconds": 10.0},
    {"name": "back onto the walk", "start": [-73.5, -226.0], "dir": [1, 0], "seconds": 20.0},
    {"name": "one side on the lawn", "start": [-69.9, -202.0], "dir": [0, -1], "seconds": 10.0},
]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--torque", type=float, default=None, help="per-wheel torque cap, N.m (default: params sim_torque_limit)")
    ap.add_argument("--grip", type=float, default=None, help="tyre friction on every wheel (default: params)")
    ap.add_argument("--speed", type=float, default=0.6)
    ap.add_argument("--no-turf", action="store_true", help="the campus as before 9 Dec, to see the difference")
    ap.add_argument("--out", default=None, help="write the result JSON here")
    a = ap.parse_args()
    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"campus_grass_{os.getpid()}"
    (tmp / "models").mkdir(parents=True, exist_ok=True)
    import yaml
    pp = yaml.safe_load((ROOT / "params/cart.yaml").read_text())
    if a.torque is None:
        a.torque = pp["drivetrain"]["motor"]["sim_torque_limit"]
    if a.grip is None:
        a.grip = pp["wheel"]["friction"]
    pp.setdefault("randomization", {})["wheel_friction"] = {"all": a.grip}
    (tmp / "params.yaml").write_text(yaml.safe_dump(pp))
    subprocess.run([sys.executable, str(ROOT / "tools/gen_model.py"), "--params", str(tmp / "params.yaml"),
                    "--out", str(tmp / "models/cart"), "--torque-limit", str(a.torque)], check=True, capture_output=True)
    subprocess.run([sys.executable, str(ROOT / "tools/gen_campus.py"), "--world", str(tmp / "world.sdf"),
                    "--graph", str(tmp / "graph.geojson"), "--no-map", "--ground-model-out", str(tmp / "models"),
                    "--rtf", "0", "--levels-out", str(tmp / "levels.npz"), "--truth-json", str(tmp / "truth.json")]
                   + (["--no-turf"] if a.no_turf else []), check=True, capture_output=True)
    extra = yaml.safe_load((ROOT / "worlds_src/pnw_hammond_extra.yaml").read_text())
    import campus_ground
    turf = dict(campus_ground.TURF, **(extra.get("ground", {}).get("turf") or {}))
    env = dict(os.environ, GZ_SIM_RESOURCE_PATH=str(tmp / "models"), GZ_PARTITION=f"grass{os.getpid()}",
               GZ_SIM_SYSTEM_PLUGIN_PATH=os.pathsep.join(
                   [str(ROOT / "cart_gazebo/plugins")] + [p for p in [os.environ.get("GZ_SIM_SYSTEM_PLUGIN_PATH")] if p]))
    os.environ["GZ_PARTITION"] = env["GZ_PARTITION"]
    log = open(tmp / "server.log", "w")
    server = subprocess.Popen(["gz", "sim", "-s", "-r", "-v", "1", str(tmp / "world.sdf")], env=env,
                              stdout=log, stderr=subprocess.STDOUT, text=True, preexec_fn=os.setsid)
    st = {"t": 0.0, "x": None, "y": 0.0, "z": 0.0}

    def on_odom(m: Odometry):
        st["t"] = m.header.stamp.sec + m.header.stamp.nsec * 1e-9
        st["x"], st["y"], st["z"] = m.pose.position.x, m.pose.position.y, m.pose.position.z

    node = Node()
    node.subscribe(Odometry, "/ground_truth", on_odom)
    pub = node.advertise("/cmd_vel", Twist)

    def wait_sim(dt, cmd=None):
        t0, w0 = st["t"], time.time()
        while st["t"] - t0 < dt and time.time() - w0 < 180:
            if cmd is not None:
                pub.publish(cmd)
            time.sleep(0.02)

    results = []
    try:
        w0 = time.time()
        while st["x"] is None and time.time() - w0 < 90:
            time.sleep(0.1)
        if st["x"] is None:
            raise RuntimeError("no /ground_truth from the simulation")
        for c in CASES:
            (sx, sy), (dx, dy) = c["start"], c["dir"]
            yaw = math.atan2(dy, dx)
            req = Pose()
            req.name = "cart"
            req.position.x, req.position.y, req.position.z = sx, sy, 0.15 + 0.06
            req.orientation.z, req.orientation.w = math.sin(yaw / 2), math.cos(yaw / 2)
            pub.publish(Twist())
            node.request("/world/pnw_hammond/set_pose", req, Pose, Boolean, 2000)
            wait_sim(2.0, Twist())
            z0 = st["z"]
            go = Twist()
            go.linear.x = a.speed
            wait_sim(c["seconds"], go)
            wait_sim(1.0, Twist())
            adv = (st["x"] - sx) * dx + (st["y"] - sy) * dy
            side = -(st["x"] - sx) * dy + (st["y"] - sy) * dx
            results.append({"case": c["name"], "start": c["start"], "seconds": c["seconds"], "advance_m": round(adv, 2),
                            "sideways_m": round(side, 2), "end": [round(st["x"], 2), round(st["y"], 2)],
                            "body_height_at_start_m": round(z0, 3), "body_height_at_end_m": round(st["z"], 3)})
    finally:
        pub.publish(Twist())
        os.killpg(os.getpgid(server.pid), signal.SIGTERM)
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(os.getpgid(server.pid), signal.SIGKILL)
    log.close()
    said = [ln.strip() for ln in (tmp / "server.log").read_text(errors="replace").splitlines() if "terrain_drag" in ln]
    by = {r["case"]: r for r in results}
    res = {"note": "simulation only: the grass numbers are estimates, not measurements of PNW's lawns",
           "torque_nm": a.torque, "grip": a.grip, "speed_mps": a.speed, "turf": None if a.no_turf else turf, "rolling_resistance_plugin": said, "cases": results}
    if len(results) == len(CASES):
        walk, lawn = by["on the walk"]["advance_m"], by["on the lawn"]["advance_m"]
        res["lawn_over_walk"] = round(lawn / walk, 2) if walk > 0 else None
        res["walk_is_easy"] = walk >= 0.8 * a.speed * 10.0
        res["lawn_is_hard"] = walk > 0 and LAWN_AT_LEAST * walk <= lawn <= LAWN_AT_MOST * walk
        res["gets_back"] = by["back onto the walk"]["end"][0] >= -70.0 + 0.3      # its middle is over the walk again
        res["left_the_walk"] = by["off the walk"]["end"][0] <= -70.6
        res["pulled_towards_the_lawn_m"] = -by["one side on the lawn"]["sideways_m"]      # driving south, the lawn is to the west
        res["all_pass"] = bool(res["walk_is_easy"] and res["lawn_is_hard"] and res["gets_back"])
    else:
        res["all_pass"] = False
    if a.no_turf:
        res["all_pass"] = None       # a comparison run, not a check
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1), flush=True)
    os._exit(0 if res["all_pass"] in (True, None) else 1)


if __name__ == "__main__":
    main()
