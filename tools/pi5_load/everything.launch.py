"""Everything the robot computer runs on the cart, started by its own launch files, the logger and the Route Server too."""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription  # pyright: ignore[reportAttributeAccessIssue] - ROS's launch, which is not installed where this check runs
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    given = {n: LaunchConfiguration(n) for n in ("map", "start", "logs", "graph")}
    its_own = [("cart_bringup", "control", {"log": "true", "log_folder": given["logs"]}), ("cart_perception", "perception", {"ai": "false"}),
               ("cart_navigation", "navigation", {}), ("cart_navigation", "position", {"map": given["map"], "start": given["start"]})]
    return LaunchDescription([
        *(DeclareLaunchArgument(n) for n in given),
        *(IncludeLaunchDescription(PythonLaunchDescriptionSource(os.path.join(get_package_share_directory(package), "launch", f"{name}.launch.py")),
                                   launch_arguments=told.items()) for package, name, told in its_own),
        # No launch file on main starts the Route Server yet. Settings: .claude/skills/routing-interface
        Node(package="nav2_route", executable="route_server", name="route_server", parameters=[{
            "graph_filepath": given["graph"], "route_frame": "map", "base_frame": "base_link", "max_iterations": 0,
            "edge_cost_functions": ["DistanceScorer", "DynamicEdgesScorer"],
            "DistanceScorer": {"plugin": "nav2_route::DistanceScorer"}, "DynamicEdgesScorer": {"plugin": "nav2_route::DynamicEdgesScorer"}}]),
        Node(package="nav2_lifecycle_manager", executable="lifecycle_manager", name="lifecycle_manager_route",
             parameters=[{"autostart": True, "node_names": ["route_server"]}]),
    ])
