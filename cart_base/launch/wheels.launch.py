"""The motor board: /odom from wheels and gyro, and the motors if asked for. NOT TESTED ON HARDWARE.

    ros2 launch cart_base wheels.launch.py [port:=/dev/serial/by-id/usb-...] [drive:=true] [remote_stop:=true] [sign:="[1, -1]"]

It is not started again when it dies: a fault that a person has to look at would be forgotten that way.
"""
from cart_perception import messages
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    settings = {name: ParameterValue(LaunchConfiguration(name), value_type=kind) for name, kind in
                (("port", str), ("baud", int), ("sign", list[int]), ("drive", bool), ("stop_loop", bool), ("remote_stop", bool), ("cart_file", str), ("brake_file", str))}
    return LaunchDescription([
        *messages.on_this_computer(),
        DeclareLaunchArgument("port", default_value="/dev/ttyAMA0", description="the Pi's pins 8 and 10; over USB, on the bench, its name under /dev/serial/by-id/"),
        DeclareLaunchArgument("baud", default_value="115200"),
        DeclareLaunchArgument("sign", default_value="[1, 1]", description="left, right: -1 where the motor sits mirrored"),
        DeclareLaunchArgument("drive", default_value="false", description="true: the wheels obey /cmd_vel"),
        DeclareLaunchArgument("stop_loop", default_value="true", description="false: on the bench without the stop circuit. The motors then have no second way off"),
        DeclareLaunchArgument("remote_stop", default_value="false", description="true: the remote stop is in the stop circuit and was tried today, no bridge. Without it the cart does not drive itself"),
        DeclareLaunchArgument("cart_file", default_value="", description="empty: the installed copy of params/cart.yaml"),
        DeclareLaunchArgument("brake_file", default_value="", description="what the last brake test found; empty: ~/.cart/brakes.json. Without it nothing drives until a test passes"),
        Node(package="cart_base", executable="wheels", output="screen", parameters=[settings]),
    ])
