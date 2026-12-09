#!/usr/bin/env python3
"""Drive the cart from SULB to Calumet Hall in the generated campus world, following the walkway
route with a simple pure-pursuit controller on ground-truth pose (no Nav2, no SLAM yet).

Proves the campus world, the route graph and the cart work together, including going down and up the
curb ramps where the route crosses a drive. Simulation only: two flat ground levels, OSM footprints,
a guessed Calumet Hall, no pedestrians.

    python tests/campus_route_drive.py                       # day, no clutter
    python tests/campus_route_drive.py --clutter 80 --seed 3 --lighting dusk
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

from gz.msgs10.odometry_pb2 import Odometry
from gz.msgs10.twist_pb2 import Twist
from gz.transport13 import Node

ROOT = Path(__file__).resolve().parents[1]


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


class Pursuit:
    """Pure pursuit, as cart_gazebo/scripts/route_follower.py does it: aim at the point `lookahead` metres further
    along the route than the cart's own place on it (which never moves backwards). Until 9 Dec this test aimed at
    the next waypoint instead: after a corner it steered for a waypoint 35 m off and rode beside the line all the
    way, with its wheels over the edge of a 1.6 m sidewalk. On grass that now pulls the cart off."""

    def __init__(self, wps, lookahead, s0=0.0):
        self.wps, self.lookahead, self.s = wps, lookahead, s0
        self.cum = [0.0]
        for a, b in zip(wps[:-1], wps[1:]):
            self.cum.append(self.cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))

    def target(self, x, y):
        best = None
        for i, (a, b) in enumerate(zip(self.wps[:-1], self.wps[1:])):
            L = self.cum[i + 1] - self.cum[i]
            if L <= 0 or self.cum[i + 1] < self.s - 0.5 or self.cum[i] > self.s + 5.0:
                continue                                   # stay on the stretch of route we are on
            t = max(0.0, min(1.0, ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / (L * L)))
            sp = self.cum[i] + t * L
            if not self.s - 0.5 <= sp <= self.s + 5.0:
                continue
            d = math.hypot(x - a[0] - t * (b[0] - a[0]), y - a[1] - t * (b[1] - a[1]))
            if best is None or d < best[0]:
                best = (d, sp)
        if best:
            self.s = max(self.s, best[1])
        want = min(self.cum[-1], self.s + self.lookahead)
        for i in range(len(self.wps) - 1):
            if self.cum[i + 1] >= want and self.cum[i + 1] > self.cum[i]:
                a, b = self.wps[i], self.wps[i + 1]
                f = (want - self.cum[i]) / (self.cum[i + 1] - self.cum[i])
                return a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])
        return tuple(self.wps[-1])


def cross_track(p, wps):
    best = 1e9
    for a, b in zip(wps[:-1], wps[1:]):
        L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 or 1e-9
        t = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L2))
        best = min(best, math.hypot(p[0] - a[0] - t * (b[0] - a[0]), p[1] - a[1] - t * (b[1] - a[1])))
    return best


OFF_PATH_ALLOWED_M = 2.0     # metres of the drive that may lie on lawn before the test fails: the route is on paths


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--speed", type=float, default=0.9)
    ap.add_argument("--lookahead", type=float, default=1.5)
    ap.add_argument("--clutter", type=int, default=0)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--lighting", default="day")
    ap.add_argument("--params", default=None)
    ap.add_argument("--torque", type=float, default=None, help="per-wheel torque cap, N.m (default params)")
    ap.add_argument("--grip", type=float, default=None, help="tyre friction for every wheel")
    ap.add_argument("--wall-timeout", type=float, default=900)
    ap.add_argument("--detector", default=None, help="DART collision detector: fcl, bullet, ode or dart")
    ap.add_argument("--start-at", type=float, default=3.0, help="start this many metres along the route")
    ap.add_argument("--trace", default=None, help="write [sim time, x, y, z] once a second to this JSON file")
    a = ap.parse_args()

    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"campus_drive_{os.getpid()}"
    (tmp / "models").mkdir(parents=True, exist_ok=True)
    params = a.params or str(ROOT / "params/cart.yaml")
    if a.grip is not None:
        import yaml
        pp = yaml.safe_load(Path(params).read_text())
        pp.setdefault("randomization", {})["wheel_friction"] = {"all": a.grip}
        params = str(tmp / "params.yaml")
        Path(params).write_text(yaml.safe_dump(pp))
    extra = ["--torque-limit", str(a.torque)] if a.torque else []
    subprocess.run([sys.executable, str(ROOT / "tools/gen_model.py"), "--params", params,
                    "--out", str(tmp / "models/cart"), *extra], check=True, capture_output=True)
    subprocess.run([sys.executable, str(ROOT / "tools/gen_campus.py"), "--world", str(tmp / "world.sdf"),
                    "--graph", str(tmp / "graph.geojson"), "--no-map", "--ground-model-out", str(tmp / "models"), "--rtf", "0", "--clutter", str(a.clutter),
                    "--seed", str(a.seed), "--lighting", a.lighting, "--route-json", str(tmp / "route.json"),
                    "--spawn-at", str(a.start_at), *(["--collision-detector", a.detector] if a.detector else [])],
                   check=True, capture_output=True)
    route = json.loads((tmp / "route.json").read_text())
    wps = route["waypoints"]

    env = dict(os.environ, GZ_SIM_RESOURCE_PATH=str(tmp / "models"), GZ_PARTITION=f"campus{os.getpid()}",
               GZ_SIM_SYSTEM_PLUGIN_PATH=os.pathsep.join(      # the lawn's rolling resistance (plugins/terrain_drag.py)
                   [str(ROOT / "cart_gazebo/plugins")] + [p for p in [os.environ.get("GZ_SIM_SYSTEM_PLUGIN_PATH")] if p]))
    os.environ["GZ_PARTITION"] = env["GZ_PARTITION"]
    server = subprocess.Popen(["gz", "sim", "-s", "-r", "-v", "1", str(tmp / "world.sdf")], env=env,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, preexec_fn=os.setsid)
    st = {"t": 0.0, "x": None, "y": None, "yaw": 0.0, "z": 0.0, "zmin": 9.0, "zmax": -9.0, "pitch": 0.0}

    def on_odom(m: Odometry):
        st["t"] = m.header.stamp.sec + m.header.stamp.nsec * 1e-9
        st["x"], st["y"], st["yaw"] = m.pose.position.x, m.pose.position.y, yaw_of(m.pose.orientation)
        q = m.pose.orientation
        st["z"] = m.pose.position.z
        if st["t"] > 2.0:
            st["zmin"], st["zmax"] = min(st["zmin"], st["z"]), max(st["zmax"], st["z"])
            st["pitch"] = max(st["pitch"], abs(math.asin(max(-1.0, min(1.0, 2 * (q.w * q.y - q.z * q.x))))))

    node = Node()
    node.subscribe(Odometry, "/ground_truth", on_odom)
    pub = node.advertise("/cmd_vel", Twist)
    start, max_xte, xtes, travelled, last = time.time(), 0.0, [], 0.0, None
    trace = []
    pursuit = Pursuit(wps, a.lookahead, a.start_at if a.start_at > 3.0 else 0.0)
    goal = wps[-1]
    reached = False
    try:
        while True:
            if server.poll() is not None:
                raise RuntimeError("gz sim exited:\n" + (server.stdout.read() or "")[-1500:])
            if time.time() - start > a.wall_timeout:
                break
            time.sleep(0.02)
            if st["x"] is None or st["t"] < 1.0:
                continue
            p = (st["x"], st["y"])
            if not trace or st["t"] - trace[-1][0] >= 1.0:
                trace.append([round(st["t"], 1), round(p[0], 2), round(p[1], 2), round(st["z"], 3)])
            if last:
                travelled += math.hypot(p[0] - last[0], p[1] - last[1])
            last = p
            if math.hypot(goal[0] - p[0], goal[1] - p[1]) < 1.0:
                reached = True
                break
            tx, ty = pursuit.target(*p)
            err = math.atan2(ty - p[1], tx - p[0]) - st["yaw"]
            err = math.atan2(math.sin(err), math.cos(err))
            cmd = Twist()
            cmd.linear.x = a.speed * max(0.0, math.cos(err)) if abs(err) < 1.2 else 0.0
            cmd.angular.z = max(-1.5, min(1.5, 2.0 * err))
            pub.publish(cmd)
            xte = cross_track(p, wps)
            xtes.append(xte)
            max_xte = max(max_xte, xte)
    finally:
        pub.publish(Twist())
        os.killpg(os.getpgid(server.pid), signal.SIGTERM)
        try:
            server.wait(timeout=10)
        except subprocess.TimeoutExpired:
            os.killpg(os.getpgid(server.pid), signal.SIGKILL)
    res = {"route": f"{route['from']} -> {route['to']}", "route_length_m": route["length_m"],
           "reached_goal": reached, "sim_time_s": round(st["t"], 1), "wall_time_s": round(time.time() - start, 1),
           "distance_driven_m": round(travelled, 1),
           "avg_speed_mps": round(travelled / max(st["t"] - 1.0, 1e-3), 3),
           "max_cross_track_m": round(max_xte, 2),
           "body_height_range_m": [round(st["zmin"], 3), round(st["zmax"], 3)],
           "max_body_pitch_deg": round(math.degrees(st["pitch"]), 1),
           "mean_cross_track_m": round(sum(xtes) / max(len(xtes), 1), 3),
           "clutter": a.clutter, "seed": a.seed, "lighting": a.lighting, "torque_nm": a.torque, "grip": a.grip,
           "note": "simulation only"}
    # a path is not the grass beside it: where did the cart actually drive? (tools/campus_surface.py; None when
    # the built campus has no surface map)
    on_lawn = 0.0
    try:
        sys.path.insert(0, str(ROOT / "tools"))
        import campus_surface
        res["metres_driven_on"] = campus_surface.along(campus_surface.Surface(campus_surface.find_share()),
                                                       [(p[1], p[2]) for p in trace])
        on_lawn = res["metres_driven_on"].get("lawn", 0.0) + res["metres_driven_on"].get("building", 0.0)
        res["stayed_on_paths"] = on_lawn <= OFF_PATH_ALLOWED_M
    except (SystemExit, OSError, KeyError) as e:
        res["metres_driven_on"] = None
        res["stayed_on_paths"] = None
        print(f"no surface map: {e}", file=sys.stderr)
    if a.trace:
        Path(a.trace).write_text(json.dumps({"note": "simulation only", "columns": ["sim_time_s", "x_m", "y_m", "z_m"],
                                             "result": res, "trace": trace}))
    print(json.dumps(res, indent=1), flush=True)
    os._exit(0 if reached and on_lawn <= OFF_PATH_ALLOWED_M else 1)


if __name__ == "__main__":
    main()
