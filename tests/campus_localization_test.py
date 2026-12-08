#!/usr/bin/env python3
"""Does the cart reach Calumet Hall on its OWN idea of where it is? SIMULATION ONLY.

The route follower steers on /odometry/global (wheels + gyro + GPS, cart_bringup localization.launch.py)
instead of the simulator's true position, and this test compares the two the whole way. The sensors are
Gazebo's ideal ones made worse by cart_gazebo/scripts/sensor_conditions.py; every number in there is an
assumption. None of this says how the real receiver behaves beside the real buildings.

    python tests/campus_localization_test.py --case rtk --out rtk.json --plot rtk.png
    python tests/campus_localization_test.py --list

The cart here has only its IMU and GPS (nothing is rendered, so a case takes a few minutes): no LiDAR, no
safety monitor, nobody walking. It shows where the cart would go, not what it would stop for.
A pass needs: the true cart within 1.5 m of the goal, and never more than `--leave` metres off the route line.
`--until 60` is the short check CI runs: the first minute of the `door` case (blind under the roof, then the fix).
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

ROOT = Path(__file__).resolve().parents[1]

DOOR = (-40.0, 14.3, 180.0)        # a pickup point 9.5 m inside the Student Union's covered walkway, facing west

# asks: the question; door: start under the roof; gps etc.: sensor_conditions parameters; placed: how far off the
# cart really is from where it is told it is [m sideways, deg]; claims: how well it is told it knows that
# [m, deg]; source: estimate or truth; follower: route follower parameters
def case(asks, door=False, placed=(0, 0), claims=(0.3, 10), source="estimate", follower=None, **cond):
    return {"asks": asks, "door": door, "placed": placed, "claims": claims, "source": source,
            "follower": follower or {}, "cond": cond}


UNCHECKED = {"max_position_std": 1e9}      # the follower's own "am I sure enough" check switched off
CASES = {
    "truth": case("the follower on the simulator's true position (the baseline)", source="truth"),
    "rtk": case("RTK fix the whole way", gps="rtk"),
    "placed_wrong": case("RTK fix, cart put down 0.3 m off and 10 degrees wrong", placed=(0.3, 10), gps="rtk"),
    "float": case("fix wanders 0.4 m within 8 m of a building", gps="float"),
    "plain": case("no RTK corrections at all: fix wanders 1.5 m CEP", gps="plain"),
    "plain_unchecked": case("no RTK corrections, and the follower does not stop when unsure", gps="plain", follower=UNCHECKED),
    "outage_60s": case("RTK, then no fix for 60 s in the middle of the route", gps="rtk", outage_from_s=150.0, outage_for_s=60.0),
    "outage_120s": case("RTK, then no fix for 120 s in the middle of the route", gps="rtk", outage_from_s=150.0, outage_for_s=120.0),
    "no_gps": case("no GPS at all: wheels and gyro only", gps="none", claims=(0.05, 1)),
    "no_gps_unchecked": case("no GPS at all, and the follower does not stop when unsure", gps="none", claims=(0.05, 1),
                             follower=UNCHECKED),
    # a pickup under the Student Union's roof: about 13 m to the open end, then 10 s more before the fix is back
    "door": case("starts under the roof, put down exactly (told: within 0.05 m and 1 degree)", door=True, claims=(0.05, 1), gps="rtk"),
    "door_2deg": case("under the roof, 0.1 m off and 2 degrees wrong (told: within 0.1 m and 2 degrees)", door=True,
                      placed=(0.1, 2), claims=(0.1, 2), gps="rtk"),
    "door_5deg": case("under the roof, 0.2 m off and 5 degrees wrong (told: within 0.2 m and 5 degrees)", door=True,
                      placed=(0.2, 5), claims=(0.2, 5), gps="rtk"),
    "door_5deg_unchecked": case("the same, and the follower does not stop when unsure", door=True, placed=(0.2, 5),
                                claims=(0.2, 5), gps="rtk", follower=UNCHECKED),
}


def yaw_of(q):
    return math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))


def cross_track(p, wps):
    best = 1e9
    for a, b in zip(wps[:-1], wps[1:]):
        L2 = (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 or 1e-9
        t = max(0, min(1, ((p[0] - a[0]) * (b[0] - a[0]) + (p[1] - a[1]) * (b[1] - a[1])) / L2))
        best = min(best, math.hypot(p[0] - a[0] - t * (b[0] - a[0]), p[1] - a[1] - t * (b[1] - a[1])))
    return best


def pct(v, q):
    v = sorted(v)
    return v[min(len(v) - 1, int(q * len(v)))] if v else None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", default="rtk", choices=list(CASES))
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--out", default=None)
    ap.add_argument("--plot", default=None)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--rtf", type=float, default=4.0, help="simulation speed; 0 = as fast as it goes")
    ap.add_argument("--sim-timeout", type=float, default=700.0)
    ap.add_argument("--wall-timeout", type=float, default=900.0)
    ap.add_argument("--leave", type=float, default=0.8,
                    help="true distance from the route line that counts as off the walkway (a 1.6 m walk is 0.8 m either side)")
    ap.add_argument("--until", type=float, default=None,
                    help="stop after this many simulated seconds and judge what was driven so far (a short check "
                         "for CI): the cart must still be driving, on the route, with its estimate within 0.75 m")
    ap.add_argument("--full", action="store_true",
                    help="the whole cart instead: campus.launch.py with every sensor, the safety monitor and people "
                         "walking (slow: rendering). Only for cases that start on the route")
    ap.add_argument("--set", action="append", default=[], help="override a sensor_conditions parameter: name=value")
    a = ap.parse_args()
    if a.list:
        for k, v in CASES.items():
            print(f"{k:20s} {v['asks']}")
        return
    c = CASES[a.case]
    what, door, (off_m, off_deg), source, follower = c["asks"], c["door"], c["placed"], c["source"], c["follower"]
    cond = dict(c["cond"], seed=a.seed)
    for kv in a.set:
        k, v = kv.split("=")
        cond[k] = v if k == "gps" else float(v)

    tmp = Path(os.environ.get("TMPDIR", "/tmp")) / f"campus_loc_{os.getpid()}"
    (tmp / "models").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, GZ_PARTITION=f"loc{os.getpid()}",
               ROS_DOMAIN_ID=os.environ.get("ROS_DOMAIN_ID", str(100 + os.getpid() % 100)))
    os.environ["ROS_DOMAIN_ID"] = env["ROS_DOMAIN_ID"]
    logs = open(tmp / "nodes.log", "w")
    procs = []

    def start(cmd):
        procs.append(subprocess.Popen(cmd, env=env, stdout=logs, stderr=subprocess.STDOUT, preexec_fn=os.setsid))

    def params(d):
        out = []
        for k, v in d.items():
            out += ["-p", f"{k}:={v}"]
        return out

    if a.full:
        if door or off_m or off_deg or follower or set(cond) - {"gps", "seed"}:
            sys.exit("--full runs the installed campus as it is: use a case that only sets the GPS mode")
        from ament_index_python.packages import get_package_share_directory
        campus = Path(get_package_share_directory("cart_gazebo")) / "campus"
        route = json.loads((campus / "route_sulb_calumet.json").read_text())
        truth_file = campus / "truth.json"
        wps = route["waypoints"]
        told = route["start_pose"]
        start(["ros2", "launch", "cart_bringup", "campus.launch.py", f"gps:={cond.get('gps', 'rtk')}",
               f"pose:={source}"])
    else:
        py = sys.executable
        subprocess.run([py, str(ROOT / "tools/gen_model.py"), "--position-sensors", "--out", str(tmp / "models/cart")],
                       check=True, capture_output=True)
        spawn = ["--spawn-pose=" + ",".join(str(v) for v in DOOR)] if door else []
        subprocess.run([py, str(ROOT / "tools/gen_campus.py"), "--position-sensors", "--world", str(tmp / "world.sdf"),
                        "--graph", str(tmp / "graph.geojson"), "--no-map", "--ground-model-out", str(tmp / "models"),
                        "--rtf", str(a.rtf), "--route-json", str(tmp / "route.json"), "--truth-json", str(tmp / "truth.json"),
                        *spawn], check=True, capture_output=True)
        truth_file = tmp / "truth.json"
        route = json.loads((tmp / "route.json").read_text())
        if door:      # the way out from under the roof is part of the route to follow
            route["waypoints"].insert(0, [DOOR[0], DOOR[1]])
            (tmp / "route.json").write_text(json.dumps(route))
        wps = route["waypoints"]
        true_start = route["start_pose"]
        # what the cart is TOLD about its start: the true pose plus the placing error
        told = [true_start[0] - off_m * math.sin(true_start[2]), true_start[1] + off_m * math.cos(true_start[2]),
                true_start[2] + math.radians(off_deg)]
        (tmp / "bridge.yaml").write_text("\n".join(
            f"- {{ros_topic_name: {t}, gz_topic_name: {t}, ros_type_name: {r}, gz_type_name: {g}, direction: {d}}}"
            for t, r, g, d in [
                ("/clock", "rosgraph_msgs/msg/Clock", "gz.msgs.Clock", "GZ_TO_ROS"),
                ("/cmd_vel", "geometry_msgs/msg/Twist", "gz.msgs.Twist", "ROS_TO_GZ"),
                ("/odom", "nav_msgs/msg/Odometry", "gz.msgs.Odometry", "GZ_TO_ROS"),
                ("/ground_truth", "nav_msgs/msg/Odometry", "gz.msgs.Odometry", "GZ_TO_ROS"),
                ("/imu", "sensor_msgs/msg/Imu", "gz.msgs.IMU", "GZ_TO_ROS"),
                ("/gps/fix", "sensor_msgs/msg/NavSatFix", "gz.msgs.NavSat", "GZ_TO_ROS")]) + "\n")
        env["GZ_SIM_RESOURCE_PATH"] = str(tmp / "models")
        sim = ["-p", "use_sim_time:=true"]
        start(["gz", "sim", "-s", "-r", "-v", "1", str(tmp / "world.sdf")])
        start(["ros2", "run", "ros_gz_bridge", "parameter_bridge", "--ros-args", *sim, "-p", f"config_file:={tmp / 'bridge.yaml'}"])
        start(["ros2", "run", "cart_gazebo", "sensor_conditions.py", "--ros-args", *sim,
               *params(dict(cond, truth=str(tmp / "truth.json")))])
        start(["ros2", "launch", "cart_bringup", "localization.launch.py", f"route:={tmp / 'route.json'}",
               "start_pose:=" + ",".join(f"{v:.4f}" for v in told), f"start_pose_std:={c['claims'][0]},{c['claims'][1]}",
               "wheel_odom:=/sensed/odom", "imu:=/sensed/imu", "gps_fix:=/sensed/gps/fix"])
        start(["ros2", "run", "cart_gazebo", "route_follower.py", "--ros-args", *sim, "-p", f"route:={tmp / 'route.json'}",
               "-p", "output:=/cmd_vel", "-p", "pose_topic:=" + ("/odometry/global" if source == "estimate" else "/ground_truth"),
               *params(follower)])

    import rclpy
    from nav_msgs.msg import Odometry
    from rclpy.node import Node
    from std_msgs.msg import String

    rclpy.init()
    node = Node("localization_test", parameter_overrides=[rclpy.parameter.Parameter("use_sim_time", value=True)])
    st = {"truth": None, "est": None, "wheels": None, "gps": "", "state": "", "t": 0.0, "fixes": []}

    def on_truth(m):
        st["t"] = m.header.stamp.sec + m.header.stamp.nanosec * 1e-9
        st["truth"] = (m.pose.pose.position.x, m.pose.pose.position.y, yaw_of(m.pose.pose.orientation))

    def on_est(m):
        c = m.pose.covariance
        st["est"] = (m.pose.pose.position.x, m.pose.pose.position.y, yaw_of(m.pose.pose.orientation),
                     math.sqrt(max(c[0], c[7], 0.0)))

    def on_wheels(m):      # the wheels-only track, laid on the pose the cart was told it starts at
        x, y, th = m.pose.pose.position.x, m.pose.pose.position.y, yaw_of(m.pose.pose.orientation)
        c, s = math.cos(told[2]), math.sin(told[2])
        st["wheels"] = (told[0] + c * x - s * y, told[1] + s * x + c * y, told[2] + th)

    node.create_subscription(Odometry, "/ground_truth", on_truth, 10)
    node.create_subscription(Odometry, "/odometry/global", on_est, 10)
    node.create_subscription(Odometry, "/sensed/odom", on_wheels, 10)
    node.create_subscription(Odometry, "/odometry/gps", lambda m: st["fixes"].append(
        (round(m.pose.pose.position.x, 2), round(m.pose.pose.position.y, 2))), 10)
    node.create_subscription(String, "/sensed/gps/state", lambda m: st.update(gps=m.data), 10)
    node.create_subscription(String, "/route_follower/state", lambda m: st.update(state=m.data), 10)

    rows, wall0, last, stopped_since, why = [], time.time(), -1.0, None, "sim timeout"
    goal = wps[-1]
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        while True:
            rclpy.spin_once(node, timeout_sec=0.05)
            if any(p.poll() is not None for p in procs[:1 if a.full else 2]):
                why = "the simulator or the bridge exited"
                break
            if time.time() - wall0 > a.wall_timeout:
                why = "wall timeout"
                break
            if st["truth"] is None or st["est"] is None or st["t"] - last < 0.2:
                continue
            last = st["t"]
            if len(rows) % 100 == 0:
                print(f"t {st['t']:6.1f} s  wall {time.time() - wall0:5.0f} s  gps {st['gps']:5s} {st['state']:22s} "
                      f"error {math.hypot(st['est'][0] - st['truth'][0], st['est'][1] - st['truth'][1]):.2f} m  "
                      f"own std {st['est'][3]:.2f} m  to goal {math.hypot(st['truth'][0] - goal[0], st['truth'][1] - goal[1]):.0f} m",
                      file=sys.stderr, flush=True)
            rows.append({"t": round(st["t"], 2), "truth": st["truth"], "est": st["est"], "wheels": st["wheels"],
                         "gps": st["gps"], "state": st["state"]})
            if st["state"] == "arrived":
                why = "arrived"
                break
            if a.until and st["t"] >= a.until:
                why = f"checked the first {a.until:.0f} s"
                break
            if st["state"] in ("no position", "position too uncertain"):
                stopped_since = stopped_since or st["t"]
                if st["t"] - stopped_since > 20.0:
                    why = "stopped: " + st["state"]
                    break
            else:
                stopped_since = None
            if st["t"] > a.sim_timeout:
                break
    except (KeyboardInterrupt, Exception) as ex:      # still report what was recorded
        why = f"interrupted ({type(ex).__name__})"
    finally:
        for p in procs[::-1]:
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGINT)
            except ProcessLookupError:
                pass
        time.sleep(2)
        for p in procs:
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGKILL)
            except ProcessLookupError:
                pass

    if not rows:
        print(json.dumps({"case": a.case, "error": "no data: " + why, "log": str(tmp / "nodes.log")}))
        os._exit(2)
    err = [math.hypot(r["est"][0] - r["truth"][0], r["est"][1] - r["truth"][1]) for r in rows]
    herr = [abs(math.degrees(math.atan2(math.sin(r["est"][2] - r["truth"][2]), math.cos(r["est"][2] - r["truth"][2]))))
            for r in rows]
    xte = [cross_track(r["truth"][:2], wps) for r in rows]
    nofix = [r for r in rows if r["gps"] == "none"]
    dist = sum(math.hypot(b["truth"][0] - a_["truth"][0], b["truth"][1] - a_["truth"][1]) for a_, b in zip(rows[:-1], rows[1:]))
    dist_nofix = sum(math.hypot(b["truth"][0] - a_["truth"][0], b["truth"][1] - a_["truth"][1])
                     for a_, b in zip(rows[:-1], rows[1:]) if b["gps"] == "none")
    end = rows[-1]
    to_goal = math.hypot(end["truth"][0] - goal[0], end["truth"][1] - goal[1])
    wheels_end = (math.hypot(end["wheels"][0] - end["truth"][0], end["wheels"][1] - end["truth"][1])
                  if end["wheels"] else None)
    first_off = next((r["t"] for r, x in zip(rows, xte) if x > a.leave), None)
    res = {
        "case": a.case, "asks": what, "note": "simulation only; sensor errors are assumptions",
        "cart": "whole cart: every sensor, safety monitor, people walking" if a.full else "IMU and GPS only: no LiDAR, no safety monitor, no people",
        "pose_source": source, "sensor_conditions": cond, "follower": follower, "started_under_roof": door,
        "start_pose_error": {"sideways_m": off_m, "heading_deg": off_deg},
        "start_pose_told_std": {"m": c["claims"][0], "deg": c["claims"][1]},
        "ended": why, "sim_time_s": end["t"], "wall_time_s": round(time.time() - wall0, 1),
        "distance_driven_m": round(dist, 1), "route_length_m": route["length_m"],
        "true_distance_to_goal_m": round(to_goal, 2),
        "estimate_error_m": {"median": round(pct(err, 0.5), 3), "p95": round(pct(err, 0.95), 3), "max": round(max(err), 3)},
        "heading_error_deg": {"median": round(pct(herr, 0.5), 2), "p95": round(pct(herr, 0.95), 2), "max": round(max(herr), 2)},
        "true_distance_from_route_m": {"median": round(pct(xte, 0.5), 3), "p95": round(pct(xte, 0.95), 3), "max": round(max(xte), 3)},
        "left_walkway_at_s": first_off,
        "share_of_time_off_walkway": round(sum(1 for x in xte if x > a.leave) / len(xte), 3),
        "no_fix": {"time_s": round(len(nofix) * 0.2, 1), "distance_m": round(dist_nofix, 1),
                   "estimate_error_max_m": round(max([math.hypot(r["est"][0] - r["truth"][0], r["est"][1] - r["truth"][1])
                                                     for r in nofix], default=0.0), 3)},
        "own_uncertainty_max_m": round(max(r["est"][3] for r in rows), 3),
        "wheels_only_error_at_end_m": round(wheels_end, 2) if wheels_end is not None else None,
        "seed": a.seed,
    }
    if a.until:
        res["passed"] = bool(why.startswith("checked") and end["state"] == "driving" and dist > 0.5 * 0.85 * (a.until - 5)
                             and max(xte) <= a.leave and max(err) <= 0.75)
    else:
        res["passed"] = bool(why == "arrived" and to_goal < 1.5 and max(xte) <= a.leave)
    if a.out:
        Path(a.out).write_text(json.dumps(res, indent=1))
        Path(a.out).with_suffix(".trace.json").write_text(json.dumps({
            "note": "simulation only", "columns": ["t", "truth x y yaw", "estimate x y yaw std", "wheels x y yaw", "gps", "state"],
            "route": wps, "rows": [[r["t"], [round(v, 3) for v in r["truth"]], [round(v, 3) for v in r["est"]],
                                    [round(v, 3) for v in r["wheels"]] if r["wheels"] else None, r["gps"], r["state"]]
                                   for r in rows[::5]]}))
    if a.plot:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        truth = json.loads(Path(truth_file).read_text())
        fig, (m, e) = plt.subplots(1, 2, figsize=(13, 9), gridspec_kw={"width_ratios": [1, 1.25]})
        for b in truth["buildings"]:
            m.fill(*zip(*b["pts"]), color="#d9d4cc", zorder=0)
        for r in truth["roofed_areas"]:
            m.fill(*zip(*r["pts"]), color="#b9b2a6", zorder=0)
        m.plot(*zip(*wps), color="#888", lw=5, alpha=0.35, label="route (walkway line)")
        if st["fixes"]:
            m.plot(*zip(*st["fixes"][::3]), ".", color="#e9c46a", ms=3, label="GPS fixes as x, y")
        if rows[0]["wheels"]:
            m.plot([r["wheels"][0] for r in rows if r["wheels"]], [r["wheels"][1] for r in rows if r["wheels"]],
                   color="#9d4edd", lw=1, ls=":", label="wheels only")
        m.plot([r["est"][0] for r in rows], [r["est"][1] for r in rows], color="#e76f51", lw=1.2, label="the cart's estimate")
        m.plot([r["truth"][0] for r in rows], [r["truth"][1] for r in rows], color="#264653", lw=1.2, label="where it really was")
        m.set_aspect("equal")
        pad = 25
        m.set_xlim(min(p[0] for p in wps) - pad, max(p[0] for p in wps) + pad)
        m.set_ylim(min(p[1] for p in wps) - pad, max(p[1] for p in wps) + pad)
        m.set_xlabel("x east, m")
        m.set_ylabel("y north, m")
        m.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), fontsize=8, ncol=2)
        t = [r["t"] for r in rows]
        e.plot(t, err, color="#e76f51", label="estimate error, m")
        e.plot(t, xte, color="#264653", label="true distance from the route line, m")
        e.plot(t, [r["est"][3] for r in rows], color="#2a9d8f", ls="--", label="the estimate's own uncertainty, m")
        for r0, r1 in zip(rows[:-1], rows[1:]):
            if r1["gps"] != "rtk":
                e.axvspan(r0["t"], r1["t"], color={"none": "#000", "float": "#e9c46a", "plain": "#e9c46a"}.get(r1["gps"], "#fff"),
                          alpha=0.12, lw=0)
        e.axhline(a.leave, color="#999", lw=0.8)
        e.set_ylim(0, max(1.6, min(6.0, max(max(err), max(xte)) * 1.1)))
        e.set_xlabel("simulated time, s (dark = no fix, yellow = a worse fix)")
        e.legend(loc="upper left", fontsize=8)
        fig.suptitle(f"SIMULATION ONLY, case {a.case}: {what}\n"
                     f"ended: {why}; estimate error median {res['estimate_error_m']['median']} m, "
                     f"max {res['estimate_error_m']['max']} m; furthest from the route {res['true_distance_from_route_m']['max']} m",
                     fontsize=10)
        fig.tight_layout()
        fig.savefig(a.plot, dpi=110)
    print(json.dumps(res, indent=1), flush=True)
    print(f"logs: {tmp / 'nodes.log'}", file=sys.stderr)
    os._exit(0 if res["passed"] else 1)


if __name__ == "__main__":
    main()
