"""The GPS receiver on /gps. NOT TESTED ON HARDWARE: see cart_sensors/docs/gps.md before the first start.

    ros2 launch cart_sensors gps.launch.py port:=/dev/serial/by-id/usb-1a86_...

The three numbers of the check on campus belong here, in the repo, so that every start uses them: change them only with the new check's recording.
"""
from cart_perception import messages
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

DATUM_CHECKED, OFFSET_EAST, OFFSET_NORTH = "false", "0.0", "0.0"      # m to add to every fix. Not measured yet

ARGUMENTS = {"port": ("/dev/ttyACM0", str), "corrections_in": ("nad83", str), "record": ("", str), "replay": ("", str),
             "datum_checked": (DATUM_CHECKED, bool), "offset_east": (OFFSET_EAST, float), "offset_north": (OFFSET_NORTH, float)}


def generate_launch_description():
    return LaunchDescription([
        *messages.on_this_computer(),
        *(DeclareLaunchArgument(name, default_value=value) for name, (value, _) in ARGUMENTS.items()),
        Node(package="cart_sensors", executable="gps", output="screen", respawn=True, respawn_delay=2.0,
             parameters=[{name: ParameterValue(LaunchConfiguration(name), value_type=kind) for name, (_, kind) in ARGUMENTS.items()}]),
    ])
