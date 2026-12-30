"""How the cart's programs pass messages to each other: over this computer's own loopback, never through shared memory and never over wifi.

    return LaunchDescription([*messages.on_this_computer(), Node(...), ...])        # first in every launch file of the cart

WHY. A program sends to every listener itself, one after the other, and waits while one of them can't be reached. Two things made it wait too long:

* SHARED MEMORY, the default of ROS 2 Jazzy's messaging (Fast DDS 2.14). Before it writes to a program that has just begun to listen, it checks that program's memory, and sleeps
  1/3 s at a time, for up to 1 s a newcomer, when it has not moved since the last check. Meanwhile it holds the lock that every other message of the topic needs. In Fast DDS:
  SharedMemGlobal.hpp, healthy_check(). A program that started or crashed so silenced the safety monitor and all other stop programs for up to 2 s.
* WIFI. A laptop that listens over a jammed radio fills the sender's buffer, and the safety monitor then stood still until the radio was free again. Programs started before and after
  wifi came or went lost each other. The cart leaves the wifi's reach on every trip.

The wheels give up on the last command after 0.3 s, so the cart does stop, but late and for nothing. tests/stop_chain_check.py shows the first in real time.

So another computer hears nothing of the cart directly. From a laptop: `ssh` to the cart and look there, or run a bridge ON the cart (foxglove_bridge): a jammed radio then holds
up the bridge, not the cart. A second computer on the cart (a Jetson) needs a way of its own that can't hold up a stop program; nobody has made one yet.
"""
from __future__ import annotations

import os
from collections.abc import Mapping

FAST_DDS = ("", "rmw_fastrtps_cpp", "rmw_fastrtps_dynamic_cpp")          # empty or missing: ROS takes the first


def settings(env: Mapping[str, str], file: str) -> dict[str, str]:
    """What to add to the environment `env`. SYSTEM_DEFAULT means "what the file says": told LOCALHOST or SUBNET, ROS itself adds shared memory or the network"""
    if env.get("RMW_IMPLEMENTATION", "") not in FAST_DDS:
        raise RuntimeError(f"RMW_IMPLEMENTATION is {env['RMW_IMPLEMENTATION']}. The cart's stop programs were only tried with rmw_fastrtps_cpp: nobody knows what can hold up this one")
    old_name = {"ROS_LOCALHOST_ONLY": "0"} if "ROS_LOCALHOST_ONLY" in env else {}
    return {**old_name, "ROS_AUTOMATIC_DISCOVERY_RANGE": "SYSTEM_DEFAULT", "FASTRTPS_DEFAULT_PROFILES_FILE": file}


def environment(env: Mapping[str, str] = os.environ) -> dict[str, str]:
    """For a program that is started without a launch file of the cart: os.environ.update(messages.environment()) before rclpy.init()"""
    from ament_index_python.packages import get_package_share_directory
    return settings(env, os.path.join(get_package_share_directory("cart_perception"), "config", "this_computer_only.xml"))


def on_this_computer() -> list:
    from launch.actions import SetEnvironmentVariable
    return [SetEnvironmentVariable(name, value) for name, value in environment().items()]
