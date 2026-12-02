"""Start the cart simulation.

    ros2 launch cart_bringup sim.launch.py                 # headless (default; works on every machine)
    ros2 launch cart_bringup sim.launch.py gui:=true       # with the Gazebo window (Linux, WSLg, macOS)
    ros2 launch cart_bringup sim.launch.py world:=/path/to/world.sdf

On macOS Gazebo cannot run the simulation and its window in one process, and there is no EGL for
--headless-rendering: there the server always runs on its own and gui:=true adds a separate `gz sim -g`.
"""
import os
import platform

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription
from launch.conditions import IfCondition, UnlessCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PythonExpression
from launch_ros.actions import Node


def generate_launch_description():
    gz_share = get_package_share_directory("cart_gazebo")
    default_world = os.path.join(gz_share, "worlds", "test_track.sdf")
    world = LaunchConfiguration("world")
    gui = LaunchConfiguration("gui")

    gz_launch = os.path.join(get_package_share_directory("ros_gz_sim"), "launch", "gz_sim.launch.py")
    mac = platform.system() == "Darwin"
    if mac:   # server alone, always; the window is a second process
        server = IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gz_launch),
            launch_arguments={"gz_args": PythonExpression(["'-s -r -v 2 ' + '", world, "'"]),
                              "on_exit_shutdown": "true"}.items())
        window = ExecuteProcess(cmd=["gz", "sim", "-g", "-v", "2"], output="screen", condition=IfCondition(gui))
        sims = [server, window]
    else:
        headless = IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gz_launch),
            launch_arguments={"gz_args": PythonExpression(["'-s -r --headless-rendering -v 2 ' + '", world, "'"]),
                              "on_exit_shutdown": "true"}.items(),
            condition=UnlessCondition(gui))
        with_gui = IncludeLaunchDescription(
            PythonLaunchDescriptionSource(gz_launch),
            launch_arguments={"gz_args": PythonExpression(["'-r -v 2 ' + '", world, "'"]),
                              "on_exit_shutdown": "true"}.items(),
            condition=IfCondition(gui))
        sims = [headless, with_gui]

    bridge = Node(
        package="ros_gz_bridge", executable="parameter_bridge", output="screen",
        parameters=[{"config_file": os.path.join(gz_share, "config", "bridge.yaml"), "use_sim_time": True}])

    return LaunchDescription([
        DeclareLaunchArgument("world", default_value=default_world),
        DeclareLaunchArgument("gui", default_value="false"),
        *sims, bridge,
    ])
