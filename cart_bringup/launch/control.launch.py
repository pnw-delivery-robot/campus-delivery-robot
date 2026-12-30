"""Who drives the cart: the command mux, hand_drive, and (optionally) a gamepad. Also the logger.

    ros2 launch cart_bringup control.launch.py                               # mux and hand_drive, no pad
    ros2 launch cart_bringup control.launch.py gamepad:=true                 # plus joy_node: a pad over Bluetooth or a dongle
    ros2 launch cart_bringup control.launch.py gamepad:=true pad_link:=usb   # a pad on a USB cable

    /joy -> hand_drive -> /cmd_vel_joy  (gamepad, priority 100) --\\
                          /cmd_vel_key  (keyboard, priority 90) ---+--> twist_mux --> /cmd_vel_in --> safety monitor --> /cmd_vel
                          /cmd_vel_auto (Nav2, simulation only) --/      ^ lock: /drive/auto_locked (hand_drive)

A person always wins: holding a dead-man button on the pad, or a key, takes the cart. Afterwards the cart stays
stopped; autonomy is locked out until someone says so (Start on the pad, R on the keyboard, /drive/resume). It also
starts locked, and locks again when a required sensor goes silent.
Only the pad named in config/gamepad.yaml can move the cart, after tools/check_pad.py has checked its buttons. A pad that is switched off, out of range or out of battery stops the cart and never hands it to
autonomy; when it comes back, everything must be let go for 0.3 s and the button pressed again (docs/drive-by-hand.md).
pad_link:=bluetooth (the default) also stops when nothing on the pad changes for 0.3 s while it asks for motion.
Use pad_link:=usb only for a cable, never for a wireless dongle, and only with a pad that is not paired over Bluetooth.
The mux itself sends nothing when everyone is quiet: the safety monitor then stops the cart after 0.3 s.
The logger writes small topics to ~/cart_logs (docs/cart-log.md); nothing waits for it. log:=false leaves it out.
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

from cart_perception import hand, messages


def generate_launch_description():
    cfg = os.path.join(get_package_share_directory("cart_bringup"), "config")
    with open(os.path.join(get_package_share_directory("cart_description"), "params", "cart.yaml"), encoding="utf-8") as f:
        speeds = hand.speeds(yaml.safe_load(f)["drivetrain"])
    pad_settings = LaunchConfiguration("pad_settings")
    sim = {"use_sim_time": LaunchConfiguration("use_sim_time")}
    pad = IfCondition(LaunchConfiguration("gamepad"))
    return LaunchDescription([
        *messages.without_shared_memory(),
        DeclareLaunchArgument("use_sim_time", default_value="false"),
        DeclareLaunchArgument("gamepad", default_value="false"),
        DeclareLaunchArgument("pad_settings", default_value=os.path.join(cfg, "gamepad.yaml"),
                              description="which gamepad may drive, and its buttons (tools/check_pad.py writes it)"),
        DeclareLaunchArgument("pad_link", default_value="bluetooth", choices=["bluetooth", "usb"],
                              description="usb: pulling the cable removes the pad at once, so the frozen-pad stop is off"),
        DeclareLaunchArgument("log", default_value="true", description="write ~/cart_logs (docs/cart-log.md)"),
        DeclareLaunchArgument("log_folder", default_value="~/cart_logs"),
        Node(package="cart_bringup", executable="cart_log.py", name="cart_log", output="screen",
             condition=IfCondition(LaunchConfiguration("log")), respawn=True, respawn_delay=10.0,
             arguments=["--folder", LaunchConfiguration("log_folder")]),
        Node(package="twist_mux", executable="twist_mux", name="twist_mux",
             parameters=[os.path.join(cfg, "twist_mux.yaml"), sim],
             remappings=[("cmd_vel_out", "/cmd_vel_in"), ("cmd_vel_auto", "/cmd_vel_auto"),
                         ("cmd_vel_key", "/cmd_vel_key"), ("cmd_vel_joy", "/cmd_vel_joy"),
                         ("drive/auto_locked", "/drive/auto_locked")]),
        # always on: it is also what lets autonomy drive, and what holds the cart after the keyboard
        Node(package="cart_perception", executable="hand_drive", name="hand_drive",
             parameters=[pad_settings, sim, speeds, {"pad_link": LaunchConfiguration("pad_link")}]),
        # The name keeps joy_node on one pad; with an empty one it would take the first it sees, and hand_drive then ignores it.
        # SDL_JOYSTICK_HIDAPI=0: SDL reads pads through Linux's own driver. Its hidraw drivers number buttons differently and
        # depend on the SDL version, and hand_drive could not see which pad is open.
        Node(package="joy", executable="joy_node", name="joy_node", condition=pad,
             parameters=[pad_settings], additional_env={"SDL_JOYSTICK_HIDAPI": "0"}),
    ])
