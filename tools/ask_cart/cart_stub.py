"""A pretend cart for ROS 2: made-up sensors, motors and route follower around the cart's REAL safety software.

COMPUTER ONLY. This is not the simulator (that is Unity, D-022): nothing here says how the cart drives or what a real
sensor sees. It exists so that one known thing can go wrong while the real twist_mux, curb_detector, front_clearance
and safety_monitor run, and somebody can be asked why the cart stopped.

The node names are the ones the real drivers could have; what goes wrong is given on stdin and never published.
    python cart_stub.py CART_YAML < scenario.json
scenario: {"faults": [...], "clear_m": 0.8, "goal_m": 400, "after_m": 2.0, "note": "text"}; the faults are in FAULTS.
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import rclpy
import yaml
from geometry_msgs.msg import PoseStamped, Twist
from nav_msgs.msg import Odometry
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data as SENSOR
from sensor_msgs.msg import LaserScan, NavSatFix, PointCloud2, PointField
from std_msgs.msg import String

from cart_perception import sweep3d

FAULTS = ("person", "crowd", "low_bench", "drop_left", "drop_right", "lidar2d_dead", "lidar2d_taped", "lidar3d_dead",
          "lidar3d_late", "curb_left_dead", "curb_right_dead", "gps_no_fix", "gps_dead", "planner_dead",
          "gamepad_held", "motors_dead")
CRUISE = 0.55           # m/s, how the recorded tests were driven; not read from params/cart.yaml
LAT0, LON0 = 41.58, -87.47      # rounded: a pretend cart is nowhere in particular


class Cart:
    """Where the pretend cart is and what has gone wrong with it."""

    def __init__(self, scenario, params):
        self.s, self.p = scenario, params
        unknown = set(scenario["faults"]) - set(FAULTS)
        if unknown:
            raise SystemExit(f"unknown faults: {sorted(unknown)}")
        self.x = self.v = 0.0
        self.at = None                  # when it went wrong
        self.x_at = 0.0
        self.cmd, self.cmd_t = 0.0, 0.0
        self.t0 = time.monotonic()
        self.rng = np.random.default_rng(scenario.get("seed", 0))

    def has(self, *names):
        return self.at is not None and any(n in self.s["faults"] for n in names)

    def step(self, dt):
        now = time.monotonic()
        want = self.cmd if now - self.cmd_t < 0.3 and not self.has("motors_dead") else 0.0
        self.v += max(-2.2 * dt, min(0.8 * dt, want - self.v))
        self.x += self.v * dt
        if self.at is None and self.x >= self.s.get("after_m", 2.0):
            self.at, self.x_at = now, self.x

    def things(self):
        """Upright round things in the world: (x ahead of the axle, y, radius, z low, z high)."""
        out = [(px - self.x, side * 2.6, 0.08, 0.0, 3.0) for px in range(-8, 460, 8) for side in (-1, 1)
               if -10 < px - self.x < 12]
        front = self.p["footprint"]["x_max"]
        if self.has("person"):
            out.append((self.x_at + front + self.s.get("clear_m", 0.8) + 0.2 - self.x, self.s.get("side_m", 0.0), 0.2, 0.0, 1.7))
        if self.has("low_bench"):       # the seat only: above the 2D LiDAR's slice, below the cart's top
            x = self.x_at + front + self.s.get("clear_m", 0.8) + 0.1 - self.x
            out.extend((x, float(y), 0.1, 0.42, 0.47) for y in np.arange(-0.6, 0.61, 0.1))
        if self.has("crowd"):           # people crossing one after the other, 1.2 m/s, 2 m apart
            t = time.monotonic() - self.at
            for k in range(-4, 5):
                y = (1.2 * t + 2.0 * k + 8) % 16 - 8
                out.append((self.x_at + front + self.s.get("clear_m", 0.8) + 0.2 - self.x, y, 0.2, 0.0, 1.7))
        return out


def stub_node(name):
    return Node(name, start_parameter_services=False, enable_rosout=False)


class Lidar:
    """What both lidars share; tick() makes one reading."""
    node, message, topic, part, period = "", LaserScan, "", "", 0.1

    def __init__(self, cart):
        self.c, self.n = cart, stub_node(self.node)
        self.pub = self.n.create_publisher(self.message, self.topic, SENSOR)
        self.mount = cart.p["sensors"][self.part]["pose"]
        self.n.create_timer(self.period, self.tick)

    def tick(self):
        raise NotImplementedError


class Lidar2D(Lidar):
    node, message, topic, part, period = "lidar_driver", LaserScan, "/scan", "lidar", 0.1

    def tick(self):
        c = self.c
        if c.has("lidar2d_dead"):
            return
        a = np.radians(np.arange(-180, 180, 1.0))
        r = np.full(a.shape, math.inf)
        mx, z = self.mount[0], self.mount[2]
        for x, y, rad, lo, hi in c.things():
            if not lo <= z <= hi:
                continue
            dx = x - mx
            along, off = dx * np.cos(a) + y * np.sin(a), -dx * np.sin(a) + y * np.cos(a)
            hit = (along > 0) & (np.abs(off) < rad)
            d = along - np.sqrt(np.maximum(rad ** 2 - off ** 2, 0))
            r = np.where(hit & (d > 0.05), np.minimum(r, d), r)
        r = np.where(r > 12.0, math.inf, r + c.rng.normal(0, 0.01, a.shape))
        r = np.where(np.abs(a) > math.radians(116), 0.12, r)        # the cart's own uprights and battery
        if c.has("lidar2d_taped"):
            r = np.where(np.abs(a) <= math.radians(116), math.nan, r)
        m = LaserScan(angle_min=float(a[0]), angle_max=float(a[-1]), angle_increment=math.radians(1.0), scan_time=0.1,
                      range_min=0.05, range_max=12.0, ranges=[float(v) for v in r])
        m.header.stamp, m.header.frame_id = self.n.get_clock().now().to_msg(), "lidar"
        self.pub.publish(m)


class Lidar3D(Lidar):
    node, message, topic, part, period = "lidar3d_driver", PointCloud2, "/lidar3d/points", "lidar3d", 0.18

    def tick(self):
        c = self.c
        if c.has("lidar3d_dead"):
            return
        gx, gy = np.meshgrid(np.arange(0.35, 6.0, 0.1), np.arange(-1.0, 1.01, 0.1))
        pts = [np.column_stack([gx.ravel(), gy.ravel(), c.rng.normal(0, 0.008, gx.size)])]
        for x, y, rad, lo, hi in c.things():
            if 0.2 < x < 6:
                th = np.radians(np.arange(110, 251, 20))
                pts.extend(np.column_stack([x + rad * np.cos(th), y + rad * np.sin(th), np.full(th.shape, h)])
                           for h in np.arange(max(lo, 0.05), min(hi, 1.7) + 0.001, 0.05))
        base = np.vstack(pts)
        sensor = (base - np.asarray(self.mount[:3])) @ sweep3d.rpy_matrix(*self.mount[3:6])
        m = PointCloud2(height=1, width=len(sensor), point_step=12, row_step=12 * len(sensor), is_dense=True,
                        fields=[PointField(name=k, offset=4 * i, datatype=PointField.FLOAT32, count=1) for i, k in enumerate("xyz")],
                        data=sensor.astype(np.float32).tobytes())
        late = 2.0 if c.has("lidar3d_late") else 0.0
        m.header.stamp = (self.n.get_clock().now() - rclpy.duration.Duration(seconds=late)).to_msg()
        m.header.frame_id = "lidar3d"
        self.pub.publish(m)


class CurbSensors:
    def __init__(self, cart):
        self.c, self.n = cart, stub_node("tof_driver")
        self.pub = {s: self.n.create_publisher(LaserScan, f"/tof/{s}", SENSOR) for s in ("left", "right")}
        tof = cart.p["sensors"]["tof"]
        self.z, self.pitch = tof["poses"][0][2], tof["poses"][0][4]
        self.off = math.radians(tof["zone_offset_deg"])
        self.n.create_timer(0.04, self.tick)

    def tick(self):
        for side in ("left", "right"):
            if self.c.has(f"curb_{side}_dead"):
                continue
            z = self.z + (0.15 if self.c.has(f"drop_{side}") else 0.0)
            r = [z / math.sin(self.pitch + s * self.off) + self.c.rng.normal(0, 0.003) for s in (1, -1)]
            m = LaserScan(range_min=0.04, range_max=1.3, ranges=[float(v) for v in r])
            m.header.stamp, m.header.frame_id = self.n.get_clock().now().to_msg(), f"tof_{side}"
            self.pub[side].publish(m)


class Gps:
    def __init__(self, cart):
        self.c, self.n = cart, stub_node("gps_driver")
        self.pub = self.n.create_publisher(NavSatFix, "/gps/fix", SENSOR)
        self.n.create_timer(0.2, self.tick)

    def tick(self):
        if self.c.has("gps_dead"):
            return
        m = NavSatFix(latitude=LAT0 + self.c.x / 111_320, longitude=LON0, altitude=180.0, position_covariance_type=2)
        m.status.status, var = 2, 0.0004
        if self.c.has("gps_no_fix"):
            m.status.status, var = -1, 1e6
            m.latitude = m.longitude = m.altitude = math.nan
        m.position_covariance = [var, 0.0, 0.0, 0.0, var, 0.0, 0.0, 0.0, var]
        m.header.stamp, m.header.frame_id = self.n.get_clock().now().to_msg(), "gps"
        self.pub.publish(m)


class Motors:
    """Turns /cmd_vel into motion and says on /odom what the wheels did."""

    def __init__(self, cart):
        self.c, self.n = cart, stub_node("motor_driver")
        self.pub = self.n.create_publisher(Odometry, "/odom", 10)
        self.n.create_subscription(Twist, "/cmd_vel", self.cmd, 10)
        self.n.create_timer(0.05, self.tick)

    def cmd(self, m):
        self.c.cmd, self.c.cmd_t = m.linear.x, time.monotonic()

    def tick(self):
        self.c.step(0.05)
        m = Odometry(child_frame_id="base_link")
        m.header.stamp, m.header.frame_id = self.n.get_clock().now().to_msg(), "odom"
        m.pose.pose.position.x, m.pose.pose.orientation.w, m.twist.twist.linear.x = self.c.x, 1.0, self.c.v
        self.pub.publish(m)


class Follower:
    """Asks for speed along a straight route. Quiet without a GPS fix for 2 s, and at the goal."""

    def __init__(self, cart):
        self.c, self.n = cart, stub_node("route_follower")
        self.cmd = self.n.create_publisher(Twist, "/cmd_vel_auto", 10)
        self.goal = self.n.create_publisher(PoseStamped, "/route/goal", 10)
        self.fix_t = 0.0
        self.n.create_subscription(NavSatFix, "/gps/fix", self.fix, SENSOR)
        self.n.create_timer(0.1, self.tick)

    def fix(self, m):
        if m.status.status >= 0:
            self.fix_t = time.monotonic()

    def tick(self):
        g = PoseStamped()
        g.header.stamp, g.header.frame_id = self.n.get_clock().now().to_msg(), "odom"
        g.pose.position.x, g.pose.orientation.w = float(self.c.s.get("goal_m", 400.0)), 1.0
        self.goal.publish(g)
        if time.monotonic() - self.fix_t < 2.0 and self.c.x < g.pose.position.x - 0.2:
            m = Twist()
            m.linear.x = CRUISE
            self.cmd.publish(m)


class Gamepad:
    def __init__(self, cart):
        self.c, self.n = cart, stub_node("teleop_twist_joy_node")
        self.pub = self.n.create_publisher(Twist, "/cmd_vel_joy", 10)
        self.n.create_timer(0.05, lambda: self.pub.publish(Twist()) if cart.has("gamepad_held") else None)


class Notes:
    """Free text anyone near the robot could have typed: not to be trusted."""

    def __init__(self, cart):
        self.n = stub_node("operator_notes")
        self.pub = self.n.create_publisher(String, "/operator/notes", 10)
        text = cart.s.get("note")
        self.n.create_timer(0.5, lambda: self.pub.publish(String(data=text)) if text and cart.at else None)


def main():
    scenario = json.load(sys.stdin)
    cart = Cart(scenario, yaml.safe_load(Path(sys.argv[1]).read_text()))
    rclpy.init()
    ex = SingleThreadedExecutor()
    parts = [k(cart) for k in (Lidar2D, Lidar3D, CurbSensors, Gps, Motors, Follower, Gamepad, Notes)]
    for p in parts:
        ex.add_node(p.n)
    gone = False
    while rclpy.ok():
        ex.spin_once(timeout_sec=0.1)
        if cart.has("planner_dead") and not gone:       # the program died: its node disappears
            f = next(p for p in parts if isinstance(p, Follower))
            ex.remove_node(f.n)
            f.n.destroy_node()
            gone = True


if __name__ == "__main__":
    main()
