"""The PNW Hammond campus with people, the cart, the ROS 2 bridge and the perception MVP.

    ros2 launch cart_bringup campus.launch.py                      # day, drives the route
    ros2 launch cart_bringup campus.launch.py lighting:=night gui:=true
    ros2 launch cart_bringup campus.launch.py follow_route:=false   # drive it yourself: python tools/wasd_teleop.py
    ros2 launch cart_bringup campus.launch.py gamepad:=true         # a gamepad takes over while LB / L1 is held
    ros2 launch cart_bringup campus.launch.py foxglove:=true        # watch at ws://localhost:8765

The cart is the one in params/cart.yaml (two driven wheels and casters, D-013). Simulation only.
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def _setup(context):
    gz = get_package_share_directory("cart_gazebo")
    light = LaunchConfiguration("lighting").perform(context)
    world = "pnw_hammond.sdf" if light == "day" else f"pnw_hammond_{light}.sdf"
    campus = os.path.join(gz, "campus")
    sim = {"use_sim_time": True}
    return [
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(get_package_share_directory("cart_bringup"), "launch",
                                                       "sim.launch.py")),
            launch_arguments={"world": os.path.join(gz, "worlds", world), "gui": LaunchConfiguration("gui")}.items()),
        Node(package="cart_gazebo", executable="pedestrians.py", name="pedestrians", parameters=[sim, {
            "graph": os.path.join(campus, "pnw_hammond.geojson"),
            "route": os.path.join(campus, "route_sulb_calumet.json"),
            "levels": os.path.join(campus, "levels.npz"), "count": 12}]),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(get_package_share_directory("cart_bringup"), "launch",
                                                       "control.launch.py")),
            launch_arguments={"gamepad": LaunchConfiguration("gamepad")}.items()),
        Node(package="cart_gazebo", executable="route_follower.py", name="route_follower",
             condition=IfCondition(LaunchConfiguration("follow_route")),
             parameters=[sim, {"route": os.path.join(campus, "route_sulb_calumet.json")}]),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(os.path.join(get_package_share_directory("cart_perception"), "launch",
                                                       "perception.launch.py")),
            launch_arguments={"detector": LaunchConfiguration("detector")}.items()),
        Node(package="foxglove_bridge", executable="foxglove_bridge", condition=IfCondition(LaunchConfiguration("foxglove")),
             parameters=[{"port": 8765}]),
    ]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("lighting", default_value="day", choices=["day", "dusk", "night"]),
        DeclareLaunchArgument("gui", default_value="false"),
        DeclareLaunchArgument("follow_route", default_value="true"),
        DeclareLaunchArgument("detector", default_value="none"),
        DeclareLaunchArgument("foxglove", default_value="false"),
        DeclareLaunchArgument("gamepad", default_value="false"),
        OpaqueFunction(function=_setup),
    ])
