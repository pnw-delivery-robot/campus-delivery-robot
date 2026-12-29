"""Start the perception MVP. Mount poses come from the installed copy of params/cart.yaml.

    ros2 launch cart_perception perception.launch.py [detector:=rfdetr] [lidar3d:=false]

use_sim_time:=true is for a simulator that publishes /clock; without one the safety monitor refuses to move.
"""
import math
import os

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.actions import Node


def generate_launch_description():
    params = yaml.safe_load(open(os.path.join(get_package_share_directory("cart_description"), "params", "cart.yaml")))
    s = params["sensors"]
    lid, cam, tof = s["lidar"]["pose"], s["camera"], s["tof"]["poses"][0]
    half_width = params["footprint"]["half_width"]
    front_x = params["footprint"]["x_max"]     # base_link is under the drive axle, so the cart is not centred on it
    sim = {"use_sim_time": LaunchConfiguration("use_sim_time")}
    fp = params["footprint"]
    # where the LiDAR is, and the cart's own outline so it does not take its brackets and wheels for obstacles
    mount = {"lidar_x": float(lid[0]), "lidar_y": float(lid[1]), "lidar_yaw": float(lid[5]),
             "body_x_min": float(fp["x_min"]), "body_x_max": float(fp["x_max"]), "body_half_width": float(fp["half_width"])}
    # forward 3D LiDAR (proposed, issue #23): present when params/cart.yaml has sensors.lidar3d
    l3 = s.get("lidar3d")
    body = params["body"]
    top = max(body["mast"]["z_max"] + 0.025, (l3["pose"][2] + 0.05) if l3 else 0.0) + 0.05     # the cart's height plus 5 cm
    has_3d = LaunchConfiguration("lidar3d")
    return LaunchDescription([
        DeclareLaunchArgument("use_sim_time", default_value="false"),
        DeclareLaunchArgument("detector", default_value="none"),
        # ai:=false leaves out the camera node (the Jetson's half): driving and stopping must not depend on it
        DeclareLaunchArgument("ai", default_value="true"),
        # lidar3d:=false runs the cart of D-015 (2D LiDAR and curb sensors only), for comparison: the safety monitor
        # then does not ask for the 3D LiDAR, and says "clear3d_m=none(not-required)" in /perception/safety
        DeclareLaunchArgument("lidar3d", default_value="true" if l3 else "false"),
        DeclareLaunchArgument("stops", default_value="true", description="keep a record of every stop (docs/stop-recorder.md)"),
        DeclareLaunchArgument("stop_photos", default_value="false", description="with two coarse photos: they show passers-by, ask Jih first"),
        Node(package="cart_perception", executable="stop_recorder", condition=IfCondition(LaunchConfiguration("stops")),
             respawn=True, respawn_delay=10.0,
             parameters=[sim, mount, {"front_x": float(front_x), "half_width": float(half_width),
                                      "photos": ParameterValue(LaunchConfiguration("stop_photos"), value_type=bool)}]),
        Node(package="cart_perception", executable="front_clearance", condition=IfCondition(has_3d),
             parameters=[sim, {"mount": [float(v) for v in (l3 or {"pose": [0.0] * 6})["pose"]],
                               "front_x": float(front_x), "half_width": float(half_width), "top": float(top),
                               "underside": float(body["frame"]["z_min"]),
                               "body_x_min": float(fp["x_min"]), "body_x_max": float(fp["x_max"]),
                               "body_half_width": float(fp["half_width"])}]),
        Node(package="cart_perception", executable="lidar_obstacles", parameters=[sim, mount, {"lidar_z": float(lid[2])}]),
        Node(package="cart_perception", executable="curb_detector",
             parameters=[sim, {"tof_z": float(tof[2]), "tof_pitch": float(tof[4]),
                               "zone_half": math.radians(s["tof"].get("zone_fov_deg", 15) / 2),
                               "zone_offset": math.radians(s["tof"].get("zone_offset_deg", 6))}]),
        Node(package="cart_perception", executable="camera_fusion", condition=IfCondition(LaunchConfiguration("ai")),
             parameters=[sim, {"cam_x": float(cam["pose"][0]), "cam_y": float(cam["pose"][1]),
                               "cam_z": float(cam["pose"][2]), "hfov": float(cam["hfov_deg"]) * 3.14159265 / 180,
                               "width": int(cam["width"]), "height": int(cam["height"]),
                               "detector": LaunchConfiguration("detector")}]),
        Node(package="cart_perception", executable="safety_monitor",
             parameters=[sim, mount, {"half_width": float(half_width), "front_x": float(front_x),
                                      "inch_speed": float(params["drivetrain"]["inch_speed"]),
                                      "creep_speed": float(params["drivetrain"]["creep_speed"]),
                                      "open_arc": math.radians(s["lidar"]["fov_deg"]),
                                      # no fresh 3D clearance means no driving, unless the 3D LiDAR was turned off by name
                                      "require_3d": ParameterValue(PythonExpression(["'", has_3d, "'.lower() not in ('false', '0')"]), value_type=bool)}]),
    ])
