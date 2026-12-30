#!/usr/bin/env python3
"""The walk map under real ROS 2 and Nav2, no simulator: is it sent, do the costmaps and route_feed take it, does the planner find ways on it?

    colcon build && source install/setup.bash
    python tests/walk_maps_ros_check.py [--json out.json]        # about a minute and a half; takes the ROS domain of the shell

Starts cart_navigation/launch/navigation.launch.py with walk_maps:=true. This script plays the cart that stands at one place of the route
after another on flat, empty ground: tf, /odom, the lidar's points as ground_points would send them, the safety monitor's word. It asks Nav2's
planner for the next PIECE metres from each place, and lays the cart's outline along every answer. Then the sender alone gets a file that is
damaged and one that is missing. Before that the sender is killed once: the launch file has to start it again. Prints JSON; exit code 0 if everything holds. SIMULATION ONLY, nothing drives.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import TransformStamped
from nav2_msgs.action import ComputePathToPose
from nav_msgs.msg import OccupancyGrid, Odometry
from rclpy.action import ActionClient
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
from sensor_msgs.msg import PointCloud2, PointField
from std_msgs.msg import String
from tf2_msgs.msg import TFMessage

from cart_navigation.costmap_check import shows_map
from cart_navigation.route import Route
from cart_navigation.route_graph import line_of  # noqa: E402 - the path is set above
from cart_navigation.walk_map_file import load, occupancy
from cart_perception import messages

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tests"), str(ROOT / "tools")]
import walk_map as wm  # noqa: E402 - the path is set above
import walk_maps_check as wc  # noqa: E402 - the path is set above

LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
PIECE, EVERY = 8.0, 20.0                               # m: as far ahead as route_feed asks; and from how far apart
SETTLES = 1.6                                          # s after a jump, until the global costmap (2 Hz) shows the new place


class Cart(Node):
    """A cart that only stands."""

    def __init__(self):
        super().__init__("walk_maps_ros_check")
        self.place, self.speed, self.unanswered = (0.0, 0.0, 0.0), (0.0, 0.0), 0
        self.tf, self.odom = self.create_publisher(TFMessage, "/tf", 20), self.create_publisher(Odometry, "/odom", 20)
        self.clouds = [self.create_publisher(PointCloud2, f"/nav/{n}", qos_profile_sensor_data) for n in ("points", "points_plan")]
        self.safety = self.create_publisher(String, "/perception/safety", 10)
        self.heard: dict[str, object] = {}
        for name, qos in (("/walk_map", LATCHED), ("/walk_map_wide", LATCHED), ("/local_costmap/costmap", 1), ("/global_costmap/costmap", 1)):
            self.create_subscription(OccupancyGrid, name, lambda m, n=name: self.heard.update({n: m}), qos)
        for name in ("/walk_map/state", "/mission/state"):
            self.create_subscription(String, name, lambda m, n=name: self.heard.update({n: m.data}), LATCHED)
        self.planner = ActionClient(self, ComputePathToPose, "/compute_path_to_pose")
        r = np.arange(-6, 6.01, .15)
        x, y = np.meshgrid(r, r)
        self.ground = np.c_[x.ravel(), y.ravel(), np.zeros(x.size)].astype("<f4")
        self.spinner = SingleThreadedExecutor()        # its own and for good: rclpy.spin_once takes the node in and out every time
        self.spinner.add_node(self)
        self.create_timer(.05, self._stand)
        self.create_timer(.15, self._see)

    def _stand(self):
        now = self.get_clock().now().to_msg()
        t = [TransformStamped(), TransformStamped()]
        for q, parent, child in zip(t, ("map", "odom"), ("odom", "base_link")):
            q.header.stamp, q.header.frame_id, q.child_frame_id = now, parent, child
        for q, (x, y, th) in zip(t, self._tf()):
            q.transform.translation.x, q.transform.translation.y = x, y
            q.transform.rotation.z, q.transform.rotation.w = math.sin(th / 2), math.cos(th / 2)
        self.tf.publish(TFMessage(transforms=t))
        o = Odometry()
        o.header.stamp, o.header.frame_id, o.child_frame_id, o.pose.pose.orientation.w = now, "odom", "base_link", 1.0
        o.twist.twist.linear.x, o.twist.twist.angular.z = self.speed
        self.odom.publish(o)
        self.safety.publish(String(data="clear"))

    def _tf(self):
        """map -> odom, odom -> base_link: a cart that only stands jumps from place to place in the first"""
        return self.place, (0.0, 0.0, 0.0)

    def _see(self):
        m = PointCloud2()
        m.header.stamp, m.header.frame_id = self.get_clock().now().to_msg(), "base_link"
        m.height, m.width, m.point_step, m.row_step, m.is_dense = 1, len(self.ground), 12, 12 * len(self.ground), True
        m.fields = [PointField(name=n, offset=4 * i, datatype=PointField.FLOAT32, count=1) for i, n in enumerate("xyz")]
        m.data = self.ground.tobytes()
        for pub in self.clouds:
            pub.publish(m)

    def wait(self, seconds: float, until=lambda: False) -> bool:
        end = time.monotonic() + seconds
        while time.monotonic() < end and not until():
            self.spinner.spin_once(timeout_sec=.05)
        return bool(until())

    def way(self, goal: tuple[float, float, float]) -> tuple[np.ndarray, str]:
        """Nav2's way from where the cart stands: (n, 2) places, or none and why"""
        g = ComputePathToPose.Goal()
        g.goal.header.frame_id, g.goal.pose.position.x, g.goal.pose.position.y = "map", goal[0], goal[1]
        g.goal.pose.orientation.z, g.goal.pose.orientation.w = math.sin(goal[2] / 2), math.cos(goal[2] / 2)
        sent = self.planner.send_goal_async(g)
        if not self.wait(5, sent.done):                # seen in 1 of 20 questions here, at any place; the planner never heard them. Counted, and asked again
            self.unanswered += 1
            sent = self.planner.send_goal_async(g)
        if not self.wait(5, sent.done) or not sent.result().accepted:
            return np.zeros((0, 2)), "refused" if sent.done() else "no answer to the question"
        answer = sent.result().get_result_async()
        if not self.wait(8, answer.done):
            return np.zeros((0, 2)), "no answer in 8 s"
        r = answer.result().result
        return np.array([(q.pose.position.x, q.pose.position.y) for q in r.path.poses]).reshape(-1, 2), f"error {r.error_code} {r.error_msg}"


def memory_mb(name: str) -> float:
    """What a program holds in memory now"""
    pids = subprocess.run(["pgrep", "-f", f"lib/[a-z0-9_]+/{name}"], capture_output=True, text=True, check=False).stdout.split()
    if not pids:
        return math.nan
    return round(int((Path("/proc") / pids[0] / "statm").read_text(encoding="ascii").split()[1]) * os.sysconf("SC_PAGE_SIZE") / 1e6, 1)


def planned(cart: Cart, route: Route, walk: wc.Map, foot: dict) -> list[dict]:
    out = []
    for s in [*np.arange(0.5, route.length - PIECE, EVERY), route.length - PIECE]:
        cart.place = (*route.at(s), route.heading(s + .6))
        cart.wait(SETTLES)
        end = route.before_sharp_turn(s, min(s + PIECE, route.length))
        path, why = cart.way((*route.at(end), route.heading(end)))
        row = {"from_m": round(float(s), 1), "to_m": round(float(end), 1), "found": len(path) > 1}
        if len(path) > 1:
            p = wc.poses([tuple(q) for q in path[np.r_[True, np.hypot(*np.diff(path, axis=0).T) > 1e-3]].tolist()])
            row["starts_off_the_cart_m"] = round(math.dist(path[0], cart.place[:2]), 2)
            row["way_m"] = round(float(p[-1, 0]), 1)
            row["least_share_of_the_cart_on_walkway"] = round(float(wc.covered(walk, p, (foot["x_min"], foot["x_max"]), foot["half_width"]).min()), 3)
        else:
            row["why"] = why
        out.append(row)
    return out


def with_a_bad_file(cart: Cart, file: Path) -> dict:
    """The sender alone with a file that is no good: what it says, and whether it sent anything"""
    cart.heard.clear()
    p = subprocess.Popen(["ros2", "run", "cart_navigation", "walk_maps", "--ros-args", "-p", f"map:={file}"], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    cart.wait(15, lambda: "/walk_map/state" in cart.heard)
    cart.wait(2)
    stop(p)
    return {"says": cart.heard.get("/walk_map/state", ""), "sent": "/walk_map" in cart.heard or "/walk_map_wide" in cart.heard}


def killed_and_back(cart: Cart) -> bool:
    """The sender is killed: does the launch file start it again, and do both maps come once more?"""
    before = subprocess.run(["pgrep", "-f", "lib/cart_navigation/walk_maps"], capture_output=True, text=True, check=False).stdout.split()
    for n in ("/walk_map", "/walk_map_wide"):
        cart.heard.pop(n, None)
    for pid in before:
        if (Path("/proc") / pid / "environ").read_bytes().split(b"ROS_DOMAIN_ID=")[-1].split(b"\0")[0] == os.environ.get("ROS_DOMAIN_ID", "").encode():
            os.kill(int(pid), signal.SIGKILL)          # only ours: somebody else on this computer may run one in another domain
    return cart.wait(20, lambda: "/walk_map" in cart.heard and "/walk_map_wide" in cart.heard)


def stop(p: subprocess.Popen) -> None:
    os.killpg(p.pid, signal.SIGINT)
    try:
        p.wait(10)
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()


def as_the_file_says(m: OccupancyGrid | None, free: np.ndarray, info: dict) -> bool:
    return (m is not None and m.header.frame_id == "map" and (m.info.height, m.info.width) == free.shape and math.isclose(m.info.resolution, wc.CELL, rel_tol=1e-6)
            and (m.info.origin.position.x, m.info.origin.position.y) == (info["west_m"], info["south_m"])
            and np.array_equal(np.asarray(m.data, np.int8), occupancy(free).ravel()))


def all_as_it_should_be(results: dict) -> bool:
    """What has to hold for exit code 0"""
    ways = results["planner"]
    return (all(results["sent_as_in_the_file"].values()) and list(results["shown_by"].values()) == [True, True]
            and "walk map" not in str(results["route_feed"]) and all(w["found"] for w in ways) and results["killed_and_back"]
            and all(not results[k]["sent"] and results[k]["says"].startswith("no walk map") for k in ("damaged_file", "no_file")))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    maps = load(wm.MAP, wm.GRAPH)
    foot = yaml.safe_load((Path(get_package_share_directory("cart_description")) / "params/cart.yaml").read_text(encoding="utf-8"))["footprint"]
    graph = json.loads(wm.GRAPH.read_text(encoding="utf-8"))
    route = Route(line_of(graph, wm.shortest(graph)))
    os.environ.update(messages.environment())       # as the launch files do it: this check has to hear the cart's programs
    rclpy.init()
    cart = Cart()
    cart.place = (*route.at(0.5), route.heading(1.0))
    started, results = time.monotonic(), {}
    log = tempfile.NamedTemporaryFile("w+", prefix="walk_maps_", suffix=".log", delete=False)  # noqa: SIM115 - kept, to look into
    nav = subprocess.Popen(["ros2", "launch", "cart_navigation", "navigation.launch.py", "walk_maps:=true"], start_new_session=True, stdout=log, stderr=log)
    try:
        cart.wait(60, lambda: "/walk_map_wide" in cart.heard and "/walk_map" in cart.heard)
        results["sent_as_in_the_file"] = {n: as_the_file_says(cart.heard.get(n), free, maps.info) for n, free in (("/walk_map", maps.walk), ("/walk_map_wide", maps.wide))}
        results["heard_after_s"] = round(time.monotonic() - started, 1)
        cart.wait(60, lambda: "/global_costmap/costmap" in cart.heard and "/local_costmap/costmap" in cart.heard and cart.planner.server_is_ready())
        cart.wait(4)
        results["shown_by"] = {n: shows_map(cart.heard[f"/{n}_costmap/costmap"], cart.heard[w], cart.place if n == "local" else (0.0, 0.0, 0.0))
                               for n, w in (("local", "/walk_map"), ("global", "/walk_map_wide")) if f"/{n}_costmap/costmap" in cart.heard}
        results["state"], results["route_feed"] = cart.heard.get("/walk_map/state"), cart.heard.get("/mission/state")
        results["planner"] = planned(cart, route, wc.Map(maps.walk, maps.info), foot)
        results["questions_the_planner_never_heard"] = cart.unanswered
        results["memory_MB"] = {n: memory_mb(n) for n in ("walk_maps", "planner_server", "controller_server", "route_feed")}
        results["killed_and_back"] = killed_and_back(cart)
    finally:
        stop(nav)
    with tempfile.TemporaryDirectory() as d:
        damaged = Path(d) / "walk.npz"
        damaged.write_bytes(wm.MAP.read_bytes()[:-3000])
        results["damaged_file"], results["no_file"] = with_a_bad_file(cart, damaged), with_a_bad_file(cart, Path(d) / "none.npz")
    ways = results["planner"]
    results["ways_found"] = f"{sum(w['found'] for w in ways)} of {len(ways)}"
    results["passed"] = all_as_it_should_be(results)
    results = {"simulation_only": True, "computer": "not a Raspberry Pi", "log": log.name, **results}
    print(json.dumps(results, indent=1))
    if a.json:
        a.json.write_text(json.dumps(results, indent=1))
    cart.destroy_node()
    rclpy.shutdown()
    return 0 if results["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
