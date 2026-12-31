"""Where the cart is on the campus map. SIMULATION ONLY so far: see README.md before you start this near a real cart.

    ros2 launch cart_navigation position.launch.py map:=/path/to/campus_cloud.npz start:="[12.0, 3.5, 1.57]"

map: a .npz with `points`, (N, 3) in campus metres, from an earlier drive. start: x, y (m) and heading (rad), within 0.3 m and 4 degrees.
cars_out:=false, witnesses:=false: without the two things that keep the place when parked cars change and GPS lies, see README.md.
Needs: /odom, /imu, /lidar3d/points, and /gps in campus metres. Nothing in this repo gives /odom, /imu and /gps on the real cart yet.
"""
import os

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from cart_navigation.settings import POSITION_SWITCHES
from cart_perception import messages


def generate_launch_description():
    with open(os.path.join(get_package_share_directory("cart_description"), "params", "cart.yaml"), encoding="utf-8") as f:
        sensors = yaml.safe_load(f)["sensors"]
    return LaunchDescription([
        *messages.on_this_computer(),
        DeclareLaunchArgument("map"),
        DeclareLaunchArgument("start"),
        DeclareLaunchArgument("use_sim_time", default_value="false"),
        *(DeclareLaunchArgument(name, default_value=str(on).lower()) for name, on in POSITION_SWITCHES.items()),
        Node(package="cart_navigation", executable="cart_position", output="screen",
             parameters=[{"map": ParameterValue(LaunchConfiguration("map"), value_type=str),
                          "start": ParameterValue(LaunchConfiguration("start"), value_type=list[float]),
                          **{name: ParameterValue(LaunchConfiguration(name), value_type=bool) for name in POSITION_SWITCHES},
                          "use_sim_time": LaunchConfiguration("use_sim_time"),
                          "antenna_x": float(sensors["gnss"]["antenna_pose"][0]),
                          "mount": [float(v) for v in sensors["lidar3d"]["pose"]]}]),
    ])
