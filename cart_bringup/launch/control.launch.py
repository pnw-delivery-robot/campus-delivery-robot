"""Who drives the cart: the command mux, and (optionally) a gamepad.

    ros2 launch cart_bringup control.launch.py                 # the mux only
    ros2 launch cart_bringup control.launch.py gamepad:=true   # plus joy + teleop_twist_joy

    /cmd_vel_joy  (gamepad, priority 100) --\\
    /cmd_vel_key  (keyboard, priority 90) ---+--> twist_mux --> /cmd_vel_in --> safety monitor --> /cmd_vel
    /cmd_vel_auto (route follower / Nav2) --/

Manual driving wins while a button or key is held; half a second after it stops, autonomy has the cart again.
The mux itself sends nothing when everyone is quiet: the safety monitor then stops the cart after 0.3 s.
The same file is meant for the real cart (use_sim_time:=true only with a simulator that publishes /clock).
The E-stop does not go through any of this: it cuts motor power.
"""
import os

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    cfg = os.path.join(get_package_share_directory("cart_bringup"), "config")
    with open(os.path.join(get_package_share_directory("cart_description"), "params", "cart.yaml"), encoding="utf-8") as f:
        top_speed = float(yaml.safe_load(f)["drivetrain"]["max_speed"])
    sim = {"use_sim_time": LaunchConfiguration("use_sim_time")}
    pad = IfCondition(LaunchConfiguration("gamepad"))
    return LaunchDescription([
        DeclareLaunchArgument("use_sim_time", default_value="false"),
        DeclareLaunchArgument("gamepad", default_value="false"),
        DeclareLaunchArgument("joy_dev", default_value="0", description="index of the gamepad (joy_node device_id)"),
        Node(package="twist_mux", executable="twist_mux", name="twist_mux",
             parameters=[os.path.join(cfg, "twist_mux.yaml"), sim],
             remappings=[("cmd_vel_out", "/cmd_vel_in"), ("cmd_vel_auto", "/cmd_vel_auto"),
                         ("cmd_vel_key", "/cmd_vel_key"), ("cmd_vel_joy", "/cmd_vel_joy")]),
        Node(package="joy", executable="joy_node", name="joy_node", condition=pad,
             parameters=[os.path.join(cfg, "gamepad.yaml"), {"device_id": LaunchConfiguration("joy_dev")}]),
        Node(package="teleop_twist_joy", executable="teleop_node", name="teleop_twist_joy_node", condition=pad,
             parameters=[os.path.join(cfg, "gamepad.yaml"), {"scale_linear_turbo.x": top_speed}], remappings=[("cmd_vel", "/cmd_vel_joy")]),
    ])
