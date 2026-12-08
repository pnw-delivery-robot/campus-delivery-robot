"""Where the cart is: wheel odometry, the gyro and GPS fused by robot_localization (config/localization.yaml).

    ros2 launch cart_bringup localization.launch.py route:=/path/route.json
    ros2 launch cart_bringup localization.launch.py datum:=41.5843,-87.4741 start_pose:=-55.5,12.9,-2.64

Publishes /odometry/global (the cart in the map frame, with its own uncertainty), /odometry/local and the
transforms map -> odom -> base_link. The map frame is the campus frame: x east, y north, origin at `datum`.

The cart has no compass it can trust, so it must be TOLD where it starts and which way it faces
(`start_pose`: x, y in metres, heading in radians, 0 = east), and how well that is known (`start_pose_std`:
metres, degrees). In the simulator the route file carries the pose. Out in the open the GPS corrects a rough
start within a few metres of driving; under a roof nothing does, and 1 degree of heading is 0.35 m sideways
after 20 m.
Meant for the real cart too: there the topics are the drivers' own (/odom, /imu, /gps/fix).
"""
import json
import math
import os

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _static(parent, child, pose, sim):
    x, y, z, roll, pitch, yaw = (str(float(v)) for v in pose)
    return Node(package="tf2_ros", executable="static_transform_publisher", name=f"tf_{child}", parameters=[sim],
                arguments=["--x", x, "--y", y, "--z", z, "--roll", roll, "--pitch", pitch, "--yaw", yaw,
                           "--frame-id", parent, "--child-frame-id", child])


def _setup(context):
    arg = lambda n: LaunchConfiguration(n).perform(context)  # noqa: E731
    cfg = os.path.join(get_package_share_directory("cart_bringup"), "config", "localization.yaml")
    cart = yaml.safe_load(open(os.path.join(get_package_share_directory("cart_description"), "params", "cart.yaml")))
    route = json.load(open(arg("route"))) if arg("route") else {}
    datum = [float(v) for v in arg("datum").split(",")] if arg("datum") else route.get("origin_latlon")
    start = [float(v) for v in arg("start_pose").split(",")] if arg("start_pose") else route.get("start_pose")
    if not datum or not start:
        raise RuntimeError("localization.launch.py needs datum and start_pose, or a route file that has both")
    sim = {"use_sim_time": arg("use_sim_time") == "true"}
    topics = {"odom0": arg("wheel_odom"), "imu0": arg("imu")}
    state = [0.0] * 15
    state[0], state[1], state[5] = start[0], start[1], start[2]
    std_m, std_deg = (float(v) for v in arg("start_pose_std").split(","))
    init = [0.0] * 225
    for i in range(15):
        init[i * 16] = 1e-9
    init[0] = init[16] = std_m ** 2
    init[5 * 16] = math.radians(std_deg) ** 2
    init[6 * 16] = init[7 * 16] = init[11 * 16] = 0.01
    s = cart["sensors"]
    return [
        _static("base_link", "imu_link", s["imu"]["pose"], sim),
        _static("base_link", "gnss_link", s["gnss"]["antenna_pose"], sim),
        Node(package="robot_localization", executable="ekf_node", name="ekf_odom", parameters=[cfg, sim, topics],
             remappings=[("odometry/filtered", "/odometry/local"), ("set_pose", "/ekf_odom/set_pose")]),
        Node(package="robot_localization", executable="ekf_node", name="ekf_map",
             parameters=[cfg, sim, topics, {"initial_state": state, "initial_estimate_covariance": init}],
             remappings=[("odometry/filtered", "/odometry/global"), ("set_pose", "/ekf_map/set_pose")]),
        Node(package="robot_localization", executable="navsat_transform_node", name="navsat_transform",
             parameters=[cfg, sim, {"datum": [datum[0], datum[1], 0.0]}],
             remappings=[("imu", arg("imu")), ("gps/fix", arg("gps_fix")), ("odometry/filtered", "/odometry/global"),
                         ("odometry/gps", "/odometry/gps")]),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("use_sim_time", default_value="true"),
        DeclareLaunchArgument("route", default_value="", description="route JSON with start_pose and origin_latlon"),
        DeclareLaunchArgument("datum", default_value="", description="lat,lon of the map frame's origin"),
        DeclareLaunchArgument("start_pose", default_value="", description="x,y,heading: where the cart is put down"),
        DeclareLaunchArgument("start_pose_std", default_value="0.3,10",
                              description="how well the start pose is known: metres, degrees (one standard deviation)"),
        DeclareLaunchArgument("wheel_odom", default_value="/odom"),
        DeclareLaunchArgument("imu", default_value="/imu"),
        DeclareLaunchArgument("gps_fix", default_value="/gps/fix"),
        OpaqueFunction(function=_setup),
    ])
