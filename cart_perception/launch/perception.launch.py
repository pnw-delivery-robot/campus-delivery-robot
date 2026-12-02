"""Start the perception MVP. Mount poses come from the installed copy of params/cart.yaml.

    ros2 launch cart_perception perception.launch.py [detector:=rfdetr] [use_sim_time:=true]
"""
import math
import os

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    params = yaml.safe_load(open(os.path.join(get_package_share_directory("cart_description"), "params", "cart.yaml")))
    s = params["sensors"]
    lid, cam, tof = s["lidar"]["pose"], s["camera"], s["tof"]["poses"][0]
    half_width = params["drivetrain"]["track_width"] / 2 + params["wheel"]["width"] / 2
    front_x = params["envelope"]["length"] / 2 if "envelope" in params else 0.325
    sim = {"use_sim_time": LaunchConfiguration("use_sim_time")}
    mount = {"lidar_x": float(lid[0]), "lidar_y": float(lid[1]), "lidar_yaw": float(lid[5])}
    return LaunchDescription([
        DeclareLaunchArgument("use_sim_time", default_value="true"),
        DeclareLaunchArgument("detector", default_value="none"),
        Node(package="cart_perception", executable="lidar_obstacles", parameters=[sim, mount]),
        Node(package="cart_perception", executable="curb_detector",
             parameters=[sim, {"tof_z": float(tof[2]), "tof_pitch": float(tof[4]),
                               "zone_half": math.radians(s["tof"].get("zone_fov_deg", 15) / 2),
                               "zone_offset": math.radians(s["tof"].get("zone_offset_deg", 6))}]),
        Node(package="cart_perception", executable="camera_fusion",
             parameters=[sim, {"cam_x": float(cam["pose"][0]), "cam_y": float(cam["pose"][1]),
                               "cam_z": float(cam["pose"][2]), "hfov": float(cam["hfov_deg"]) * 3.14159265 / 180,
                               "width": int(cam["width"]), "height": int(cam["height"]),
                               "detector": LaunchConfiguration("detector")}]),
        Node(package="cart_perception", executable="safety_monitor",
             parameters=[sim, mount, {"half_width": float(half_width), "front_x": float(front_x)}]),
    ])
