#!/usr/bin/env python3
"""ROS 2 side check: with the sim launched, drive 5 s at 0.5 m/s and confirm odometry moves
and every sensor topic delivers at roughly its configured rate. Exit code 0 = pass.

    ros2 launch cart_bringup sim.launch.py &   # then:
    python tests/ros_drive_check.py
"""
import sys
import time

import rclpy
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Image, Imu, JointState, LaserScan, NavSatFix, PointCloud2

# Pass bar is 60 % of the configured rate; the camera's is 50 % because software rendering on a
# 2-core CPU (CI, cloud agents) reaches ~8 of 15 Hz. Below 90 % prints WARN either way.
MIN_FRACTION = {"/camera/image": 0.5}
EXPECT = {"/odom": (Odometry, 50), "/imu": (Imu, 100), "/scan": (LaserScan, 10),
          "/camera/image": (Image, 15), "/joint_states": (JointState, None),
          "/tof/left": (LaserScan, 25), "/tof/right": (LaserScan, 25),     # VL53L1X: two zones from 50 Hz
          "/gps/fix": (NavSatFix, 5),                                      # ZED-F9P antenna on the mast (ideal RTK fix)
          "/lidar3d/points": (PointCloud2, 5.55)}                          # proposed forward 3D LiDAR: one cloud per revolution


class Check(Node):
    def __init__(self):
        super().__init__("cart_drive_check", parameter_overrides=[rclpy.parameter.Parameter("use_sim_time", value=True)])
        self.count = {t: 0 for t in EXPECT}
        self.x = None
        self.scan_valid = 0
        self.tof = {}
        self.fix = None
        for topic, (typ, _) in EXPECT.items():
            self.create_subscription(typ, topic, lambda m, t=topic: self.on(t, m), qos_profile_sensor_data)
        self.pub = self.create_publisher(Twist, "/cmd_vel", 10)

    def on(self, topic, msg):
        self.count[topic] += 1
        if topic == "/odom":
            self.x = msg.pose.pose.position.x
        if topic == "/scan":
            self.scan_valid = sum(1 for r in msg.ranges if msg.range_min < r < msg.range_max)
        if topic == "/gps/fix":
            self.fix = (msg.latitude, msg.longitude)
        if topic.startswith("/tof/") and msg.ranges:
            self.tof[topic] = msg.ranges[0]


def spin_for(node, seconds, cmd=None):
    end = time.time() + seconds
    while time.time() < end:
        if cmd is not None:
            node.pub.publish(cmd)
        rclpy.spin_once(node, timeout_sec=0.05)


def main():
    rclpy.init()
    n = Check()
    spin_for(n, 3.0)                       # discovery
    for t in n.count:
        n.count[t] = 0
    t0, x0 = n.get_clock().now(), n.x
    spin_for(n, 4.0)
    sim_dt = (n.get_clock().now() - t0).nanoseconds * 1e-9
    ok = True
    print(f"sim time elapsed in 4.0 s wall: {sim_dt:.2f} s (real-time factor {sim_dt / 4.0:.2f})")
    for topic, (_, rate) in EXPECT.items():
        hz = n.count[topic] / sim_dt if sim_dt > 0 else 0
        good = n.count[topic] > 0 and (rate is None or hz > MIN_FRACTION.get(topic, 0.6) * rate)
        warn = good and rate is not None and hz < 0.9 * rate
        ok &= good
        tag = "FAIL" if not good else ("WARN" if warn else "OK  ")
        print(f"{tag} {topic:15} {hz:6.1f} Hz (sim time)" + (f", expected {rate}" if rate else ""))
    print(f"LiDAR returns in last scan: {n.scan_valid}")
    for t, r in sorted(n.tof.items()):   # 30 deg down from 0.20 m: flat ground at ~0.40 m
        print(f"ToF {t}: {r:.2f} m (steepest ray of the VL53L1X fan; flat ground expected ~0.38 m)")
    cmd = Twist()
    cmd.linear.x = 0.5
    x_start, fix_start = n.x, n.fix
    t_start, w_start = n.get_clock().now(), time.time()
    while (n.get_clock().now() - t_start).nanoseconds * 1e-9 < 5.0 and time.time() - w_start < 120:   # 5 s of SIM time:
        n.pub.publish(cmd)                                                # a slow machine must not fail the drive
        rclpy.spin_once(n, timeout_sec=0.05)
    spin_for(n, 1.0, Twist())
    moved = (n.x or 0) - (x_start or 0)
    good = moved > 1.8
    ok &= good
    print(f"{'OK  ' if good else 'FAIL'} drove {moved:.2f} m in 5 s of sim time at 0.5 m/s command (odometry)")
    if fix_start and n.fix:   # the test track runs east: the GPS must report the same distance as the odometry
        import math
        east = (n.fix[1] - fix_start[1]) * math.cos(math.radians(fix_start[0])) * 111320
        north = (n.fix[0] - fix_start[0]) * 110574
        good = abs(math.hypot(east, north) - moved) < 0.15
        ok &= good
        print(f"{'OK  ' if good else 'FAIL'} GPS moved {east:.2f} m east, {north:.2f} m north (odometry {moved:.2f} m); "
              f"fix {n.fix[0]:.6f}, {n.fix[1]:.6f}")
    n.destroy_node()
    rclpy.shutdown()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
