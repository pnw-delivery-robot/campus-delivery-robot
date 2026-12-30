"""The programs under test, started by their own launch files from main, as somebody beside the real cart would start them."""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def generate_launch_description():
    def start(package: str, name: str, **arguments):
        source = PythonLaunchDescriptionSource(os.path.join(get_package_share_directory(package), "launch", f"{name}.launch.py"))
        return IncludeLaunchDescription(source, launch_arguments=arguments.items())

    return LaunchDescription([
        DeclareLaunchArgument("map"), DeclareLaunchArgument("start"),
        start("cart_bringup", "control", log="false"),
        start("cart_perception", "perception", ai="false"),
        start("cart_navigation", "navigation"),
        start("cart_navigation", "position", map=LaunchConfiguration("map"), start=LaunchConfiguration("start")),
    ])
