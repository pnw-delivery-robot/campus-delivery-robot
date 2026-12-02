#!/usr/bin/env python3
"""One picture of ROS 2 and Gazebo running together on the campus. SIMULATION ONLY.

Starts the campus world (sensors on, people walking), the route follower and the perception nodes, waits until
the cart passes a camera standing beside the walkway, and saves a four-panel picture:
Gazebo from that camera, the cart's own camera with the LiDAR tracks drawn on it, the LiDAR scan from above,
and the ROS topics with their rates.

    source install/setup.bash && python tools/sim_dashboard.py --out docs/img/sim_dashboard.png

There is no window to photograph in a headless run: this is rendered by Gazebo's own cameras and drawn from
the ROS topics. For the real GUI run `ros2 launch cart_bringup campus.launch.py gui:=true` on your machine.
"""
import argparse
import math
import os
import signal
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
import rclpy
from ament_index_python.packages import get_package_share_directory
from geometry_msgs.msg import PoseArray
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from sensor_msgs.msg import Image, LaserScan
from std_msgs.msg import String
from vision_msgs.msg import Detection3DArray

from gz.msgs10.image_pb2 import Image as GzImage
from gz.transport13 import Node as GzNode

TARGET = (-61.8, 9.2)                 # a point on the route about 8 m from the start
CAM = "-58.6 4.6 1.7 0 0.27 2.16"     # beside the walkway, looking at that point


class Tap(Node):
    def __init__(self):
        super().__init__("sim_dashboard")
        self.t, self.pose, self.scan, self.img, self.peds, self.tracks = 0.0, None, None, None, [], []
        self.safety, self.curb, self.count = "", "", {}
        subs = [(Clock, "/clock", self._on_clock, 10), (Odometry, "/ground_truth", self._on_odom, 10),
                (LaserScan, "/scan", lambda m: self._set("scan", m, "/scan"), qos_profile_sensor_data),
                (Image, "/perception/image_annotated", lambda m: self._set("img", m, "/perception/image_annotated"), 2),
                (PoseArray, "/sim/pedestrians", lambda m: self._set("peds", [(p.position.x, p.position.y) for p in m.poses], "/sim/pedestrians"), 10),
                (Detection3DArray, "/perception/obstacles", lambda m: self._set("tracks", [(d.bbox.center.position.x, d.bbox.center.position.y) for d in m.detections], "/perception/obstacles"), 10),
                (String, "/perception/safety", lambda m: self._set("safety", m.data, "/perception/safety"), 10),
                (String, "/perception/curb", lambda m: self._set("curb", m.data, "/perception/curb"), 10),
                (LaserScan, "/tof/left", lambda m: self._n("/tof/left"), qos_profile_sensor_data),
                (Image, "/camera/image", lambda m: self._n("/camera/image"), qos_profile_sensor_data)]
        for typ, topic, cb, qos in subs:
            self.create_subscription(typ, topic, cb, qos)

    def _n(self, topic):
        self.count[topic] = self.count.get(topic, 0) + 1

    def _set(self, name, value, topic):
        setattr(self, name, value)
        self._n(topic)

    def _on_clock(self, m):
        self.t = m.clock.sec + m.clock.nanosec * 1e-9

    def _on_odom(self, m):
        q = m.pose.pose.orientation
        self.pose = (m.pose.pose.position.x, m.pose.pose.position.y,
                     math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z)))
        self._n("/ground_truth")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/img/sim_dashboard.png")
    ap.add_argument("--wall-timeout", type=float, default=900)
    a = ap.parse_args()
    gz_share = Path(get_package_share_directory("cart_gazebo"))
    campus = gz_share / "campus"
    world = (gz_share / "worlds/pnw_hammond_whatif.sdf").read_text()
    cam = f"""<model name="side_cam"><static>true</static><pose>{CAM}</pose><link name="l">
      <sensor name="side_cam" type="camera"><always_on>1</always_on><update_rate>4</update_rate><topic>side_cam/image</topic>
        <camera><horizontal_fov>1.15</horizontal_fov><image><width>960</width><height>600</height></image>
        <clip><near>0.1</near><far>800</far></clip></camera></sensor></link></model>
    <model name="ground">"""
    tmp = Path(tempfile.mkdtemp()) / "world.sdf"
    tmp.write_text(world.replace('<model name="ground">', cam, 1))
    env = dict(os.environ, GZ_PARTITION=f"dash{os.getpid()}")
    os.environ["GZ_PARTITION"] = env["GZ_PARTITION"]
    sim = ["--ros-args", "-p", "use_sim_time:=true"]
    route = str(campus / "route_sulb_calumet.json")
    cmds = [["ros2", "launch", "cart_bringup", "sim.launch.py", f"world:={tmp}", "gui:=false"],
            ["ros2", "run", "cart_gazebo", "pedestrians.py", *sim, "-p", f"graph:={campus / 'pnw_hammond.geojson'}",
             "-p", f"route:={route}", "-p", f"levels:={campus / 'levels.npz'}", "-p", "count:=12"],
            ["ros2", "run", "cart_gazebo", "route_follower.py", *sim, "-p", f"route:={route}"],
            ["ros2", "launch", "cart_perception", "perception.launch.py"]]
    log = open(f"/tmp/sim_dashboard_{os.getpid()}.log", "w")
    procs = [subprocess.Popen(c, env=env, stdout=log, stderr=subprocess.STDOUT, preexec_fn=os.setsid) for c in cmds]
    side = {}
    gz = GzNode()
    gz.subscribe(GzImage, "/side_cam/image", lambda m: side.__setitem__("img", m))
    rclpy.init()
    n = Tap()
    try:
        w0, t_first = time.time(), None
        while time.time() - w0 < a.wall_timeout:
            rclpy.spin_once(n, timeout_sec=0.1)
            if n.pose and t_first is None:
                t_first, c0 = n.t, dict(n.count)
            if n.pose and math.dist(n.pose[:2], TARGET) < 0.7 and n.img is not None and "img" in side and n.scan is not None:
                break
        else:
            raise SystemExit("the cart never reached the camera; see " + log.name)
        rates = {k: (n.count[k] - c0.get(k, 0)) / max(n.t - t_first, 1e-6) for k in sorted(n.count)}
        draw(n, side["img"], rates, a.out)
        print("wrote", a.out, "sim time", round(n.t, 1), "wall", round(time.time() - w0))
    finally:
        for p in procs:
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGINT)
            except ProcessLookupError:
                pass
        time.sleep(3)
        for p in procs:
            try:
                os.killpg(os.getpgid(p.pid), signal.SIGKILL)
            except ProcessLookupError:
                pass
    os._exit(0)


def draw(n, side, rates, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(2, 2, figsize=(15, 9.6))
    ax[0, 0].imshow(np.frombuffer(side.data, np.uint8).reshape(side.height, side.width, 3))
    ax[0, 0].set_title("Gazebo: the cart on the walkway south of SULB (a camera placed in the world)", fontsize=10, loc="left")
    ax[0, 1].imshow(np.frombuffer(bytes(n.img.data), np.uint8).reshape(n.img.height, n.img.width, 3))
    ax[0, 1].set_title("ROS 2: /perception/image_annotated (the cart's camera with LiDAR tracks drawn on it)", fontsize=10, loc="left")
    for a_ in (ax[0, 0], ax[0, 1]):
        a_.axis("off")
    px, py, yaw = n.pose
    s = n.scan
    ang = s.angle_min + np.arange(len(s.ranges)) * s.angle_increment
    r = np.array(s.ranges)
    ok = np.isfinite(r)
    lx = 0.275 + r[ok] * np.cos(ang[ok])
    ly = r[ok] * np.sin(ang[ok])
    b = ax[1, 0]
    b.scatter(px + lx * math.cos(yaw) - ly * math.sin(yaw), py + lx * math.sin(yaw) + ly * math.cos(yaw), s=5, color="#e63946", label="/scan (RPLIDAR C1, 240°)")
    if n.peds:
        b.scatter(*zip(*n.peds), s=60, facecolors="none", edgecolors="#1d7fbf", label="/sim/pedestrians (ground truth)")
    if n.tracks:
        b.scatter(*zip(*n.tracks), s=40, marker="x", color="#111", label="/perception/obstacles (tracks)")
    b.add_patch(plt.Rectangle((px - 0.33, py - 0.27), 0.66, 0.54, angle=math.degrees(yaw), rotation_point=(px, py), color="#2a9d8f", label="cart (/ground_truth)"))
    b.set_xlim(px - 11, px + 11)
    b.set_ylim(py - 7.5, py + 7.5)
    b.set_aspect("equal")
    b.grid(alpha=0.25)
    b.legend(fontsize=8, loc="upper right")
    b.set_xlabel("x east (m)")
    b.set_ylabel("y north (m)")
    b.set_title("ROS 2: LiDAR scan, tracks and people from above", fontsize=10, loc="left")
    t = ax[1, 1]
    t.axis("off")
    lines = [f"sim time {n.t:6.1f} s        ROS 2 Jazzy + Gazebo Harmonic, headless", "",
             "topic                              rate in sim time"]
    lines += [f"{k:34s} {v:6.1f} Hz" for k, v in rates.items()]
    lines += ["", "/perception/safety:", "  " + n.safety, "/perception/curb:", "  " + n.curb, "",
              "SIMULATION ONLY. What-if cart (stall torque, grip 0.5)."]
    t.text(0.0, 1.0, "\n".join(lines), family="monospace", fontsize=9.5, va="top")
    t.set_title("ROS 2: topics while it drives", fontsize=10, loc="left")
    fig.tight_layout()
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=110)


if __name__ == "__main__":
    main()
