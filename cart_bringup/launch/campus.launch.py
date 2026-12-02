"""The PNW Hammond campus with people, the cart, the ROS 2 bridge and the perception MVP.

    ros2 launch cart_bringup campus.launch.py                      # what-if cart, day, drives the route
    ros2 launch cart_bringup campus.launch.py lighting:=night gui:=true
    ros2 launch cart_bringup campus.launch.py follow_route:=false   # drive it yourself on /cmd_vel_in
    ros2 launch cart_bringup campus.launch.py foxglove:=true        # watch at ws://localhost:8765

cart:=whatif (default) uses stall torque and lower grip, the only setting at which the cart turns in
simulation (RG-D7). cart:=params uses params/cart.yaml as is (it will not turn). Simulation only.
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
    cart, light = LaunchConfiguration("cart").perform(context), LaunchConfiguration("lighting").perform(context)
    if cart == "params":
        world = "pnw_hammond.sdf"
    else:
        world = "pnw_hammond_whatif.sdf" if light == "day" else f"pnw_hammond_whatif_{light}.sdf"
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
        DeclareLaunchArgument("cart", default_value="whatif", choices=["whatif", "params"]),
        DeclareLaunchArgument("lighting", default_value="day", choices=["day", "dusk", "night"]),
        DeclareLaunchArgument("gui", default_value="false"),
        DeclareLaunchArgument("follow_route", default_value="true"),
        DeclareLaunchArgument("detector", default_value="none"),
        DeclareLaunchArgument("foxglove", default_value="false"),
        OpaqueFunction(function=_setup),
    ])
