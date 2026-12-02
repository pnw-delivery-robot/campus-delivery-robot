#!/usr/bin/env python3
"""Move the simulated people (ped_0 .. ped_N-1) along the campus walkways. Simulation only.

Half of them walk the SULB <-> Calumet Hall route (so the cart meets them head-on), the rest wander
the walkway graph. Some stop for a while (people waiting, talking). They step aside when the cart is
close. Positions are set with Gazebo's set_pose_vector service, using sim time.

Publishes the ground truth for the perception evaluation:
    /sim/pedestrians   geometry_msgs/PoseArray, frame "map" (the campus frame = Gazebo world frame)

Parameters: graph (GeoJSON), route (route JSON from gen_campus.py), levels (surface height grid from
gen_campus.py --levels-out: people stand on the raised walkways and step down to road level at crossings),
count, world, seed, rate.
"""
from __future__ import annotations

import json
import math
import random

import rclpy
from geometry_msgs.msg import Pose, PoseArray
from nav_msgs.msg import Odometry
from rclpy.node import Node

from gz.msgs10.boolean_pb2 import Boolean
from gz.msgs10.pose_v_pb2 import Pose_V
from gz.transport13 import Node as GzNode


class Levels:
    """Surface height (m) at a point, from the grid gen_campus.py writes. Flat zero without a file."""

    def __init__(self, path):
        self.z = None
        if path:
            import numpy as np
            d = np.load(path)
            self.z, self.x0, self.y1, self.res = d["z_mm"], float(d["x0"]), float(d["y1"]), float(d["res"])

    def height(self, x, y):
        if self.z is None:
            return 0.0
        c, r = int((x - self.x0) / self.res), int((self.y1 - y) / self.res)
        return float(self.z[r, c]) / 1000.0 if 0 <= r < self.z.shape[0] and 0 <= c < self.z.shape[1] else 0.0


def polyline_length(pts):
    return sum(math.dist(a, b) for a, b in zip(pts[:-1], pts[1:]))


def point_at(pts, s):
    """Point and heading at arc length s along pts (clamped)."""
    for a, b in zip(pts[:-1], pts[1:]):
        L = math.dist(a, b)
        if s <= L or b is pts[-1]:
            f = 0.0 if L == 0 else max(0.0, min(1.0, s / L))
            return (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])), math.atan2(b[1] - a[1], b[0] - a[0])
        s -= L
    return tuple(pts[-1]), 0.0


class Walker:
    def __init__(self, rng, polyline, loop, speed, offset):
        self.rng, self.pts, self.loop = rng, polyline, loop
        self.L = polyline_length(polyline)
        self.s = rng.uniform(0, self.L)
        self.dir = rng.choice((1, -1))
        self.speed, self.offset, self.side = speed, offset, 0.0
        self.pause = 0.0

    def step(self, dt):
        if self.pause > 0:
            self.pause -= dt
            return
        if self.rng.random() < dt / 40.0:        # about once every 40 s, stop for 2-6 s
            self.pause = self.rng.uniform(2, 6)
        self.s += self.dir * self.speed * dt
        if self.s > self.L or self.s < 0:
            if self.loop:
                self.dir *= -1
                self.s = max(0.0, min(self.L, self.s))
            else:
                return "end"

    def pose(self):
        (x, y), h = point_at(self.pts, self.s)
        if self.dir < 0:
            h += math.pi
        off = self.offset + self.side
        return x - math.sin(h) * off, y + math.cos(h) * off, h


class Pedestrians(Node):
    def __init__(self):
        super().__init__("pedestrians")
        self.declare_parameter("graph", "")
        self.declare_parameter("route", "")
        self.declare_parameter("levels", "")
        self.declare_parameter("count", 12)
        self.declare_parameter("world", "pnw_hammond")
        self.declare_parameter("seed", 7)
        self.declare_parameter("rate", 10.0)
        g = self.get_parameter
        self.rng = random.Random(g("seed").value)
        self.levels = Levels(g("levels").value)
        graph = json.load(open(g("graph").value))
        route = json.load(open(g("route").value))["waypoints"]
        self.edges = [f["geometry"]["coordinates"][0] for f in graph["features"]
                      if f["geometry"]["type"] == "MultiLineString"]
        self.by_start = {}
        for f in graph["features"]:
            if f["geometry"]["type"] == "MultiLineString":
                self.by_start.setdefault(f["properties"]["startid"], []).append(f)
        n = g("count").value
        near_route = [f for f in graph["features"] if f["geometry"]["type"] == "MultiLineString"
                      and min(math.dist(p, q) for p in f["geometry"]["coordinates"][0][::3] for q in route[::5]) < 120]
        self.walkers = []
        for i in range(n):
            speed = self.rng.uniform(0.9, 1.4)
            if i % 2 == 0:  # route walkers: the cart meets these
                self.walkers.append(Walker(self.rng, route, True, speed, self.rng.uniform(-0.6, 0.6)))
            else:
                f = self.rng.choice(near_route)
                self.walkers.append(self._graph_walker(f, speed))
        self.world = g("world").value
        self.gz = GzNode()
        self.pub = self.create_publisher(PoseArray, "/sim/pedestrians", 10)
        self.cart = None
        self.create_subscription(Odometry, "/ground_truth", self._on_cart, 10)
        self.last = None
        self.create_timer(1.0 / g("rate").value, self._tick)
        self.get_logger().info(f"{n} pedestrians on {self.world} (simulation only)")

    def _graph_walker(self, feature, speed):
        w = Walker(self.rng, feature["geometry"]["coordinates"][0], False, speed, self.rng.uniform(-0.5, 0.5))
        w.s, w.dir, w.feature = 0.0, 1, feature
        return w

    def _on_cart(self, msg):
        self.cart = (msg.pose.pose.position.x, msg.pose.pose.position.y)

    def _tick(self):
        now = self.get_clock().now().nanoseconds * 1e-9
        dt = 0.0 if self.last is None else max(0.0, min(0.5, now - self.last))
        self.last = now
        req, arr = Pose_V(), PoseArray()
        arr.header.frame_id = "map"
        arr.header.stamp = self.get_clock().now().to_msg()
        for i, w in enumerate(self.walkers):
            if w.step(dt) == "end":  # graph walker reached a node: continue on a random next edge
                nxt = self.by_start.get(w.feature["properties"]["endid"]) or [w.feature]
                f = self.rng.choice(nxt)
                self.walkers[i] = w = self._graph_walker(f, w.speed)
            x, y, h = w.pose()
            if self.cart:  # step aside when the cart is close (people do)
                d = math.dist((x, y), self.cart)
                target = 1.3 if d < 3.0 else 0.0
                w.side += max(-0.5 * dt, min(0.5 * dt, target * (1 if w.offset >= 0 else -1) - w.side))
            p = req.pose.add()
            p.name = f"ped_{i}"
            p.position.x, p.position.y, p.position.z = x, y, self.levels.height(x, y)
            p.orientation.z, p.orientation.w = math.sin(h / 2), math.cos(h / 2)
            q = Pose()
            q.position.x, q.position.y = x, y
            q.orientation.z, q.orientation.w = math.sin(h / 2), math.cos(h / 2)
            arr.poses.append(q)
        self.gz.request(f"/world/{self.world}/set_pose_vector", req, Pose_V, Boolean, 200)
        self.pub.publish(arr)


def main():
    rclpy.init()
    rclpy.spin(Pedestrians())


if __name__ == "__main__":
    main()
