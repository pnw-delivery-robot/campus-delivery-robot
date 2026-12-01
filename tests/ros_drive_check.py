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
from sensor_msgs.msg import Image, Imu, JointState, LaserScan

EXPECT = {"/odom": (Odometry, 50), "/imu": (Imu, 100), "/scan": (LaserScan, 10),
          "/camera/image": (Image, 15), "/joint_states": (JointState, None)}


class Check(Node):
    def __init__(self):
        super().__init__("cart_drive_check", parameter_overrides=[rclpy.parameter.Parameter("use_sim_time", value=True)])
        self.count = {t: 0 for t in EXPECT}
        self.x = None
        self.scan_valid = 0
        for topic, (typ, _) in EXPECT.items():
            self.create_subscription(typ, topic, lambda m, t=topic: self.on(t, m), qos_profile_sensor_data)
        self.pub = self.create_publisher(Twist, "/cmd_vel", 10)

    def on(self, topic, msg):
        self.count[topic] += 1
        if topic == "/odom":
            self.x = msg.pose.pose.position.x
        if topic == "/scan":
            self.scan_valid = sum(1 for r in msg.ranges if msg.range_min < r < msg.range_max)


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
        good = n.count[topic] > 0 and (rate is None or hz > 0.6 * rate)
        ok &= good
        print(f"{'OK  ' if good else 'FAIL'} {topic:15} {hz:6.1f} Hz (sim time)" + (f", expected {rate}" if rate else ""))
    print(f"LiDAR returns in last scan: {n.scan_valid}")
    cmd = Twist()
    cmd.linear.x = 0.5
    x_start = n.x
    spin_for(n, 5.0, cmd)
    spin_for(n, 1.0, Twist())
    moved = (n.x or 0) - (x_start or 0)
    good = moved > 1.0
    ok &= good
    print(f"{'OK  ' if good else 'FAIL'} drove {moved:.2f} m in 5 s at 0.5 m/s command (odometry)")
    n.destroy_node()
    rclpy.shutdown()
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
