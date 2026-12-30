"""How the cart's programs pass messages to each other: over the network code of the same computer, never through shared memory.

    return LaunchDescription([*messages.without_shared_memory(), Node(...), ...])        # first in every launch file of the cart

WHY. ROS 2 Jazzy's messaging (Fast DDS 2.14) puts messages into shared memory. Before it writes to a program that has just started to listen, it checks that
program's memory, and sleeps 1/3 s at a time, for up to 1 s, when the newcomer has not moved since the last check. Meanwhile it holds the lock that every
other message of that topic needs. So a program that starts, or crashes, or a laptop that looks in, can hold up the safety monitor for 1/3 s or longer, and the
cart drives on with the last command until the wheels give up on it (0.3 s). In Fast DDS: SharedMemGlobal.hpp, healthy_check(); tests/stop_chain_check.py shows it.
Only the sender's own setting counts: a newcomer may use shared memory, a program without it never looks there.
"""
from __future__ import annotations

import os
from collections.abc import Mapping

LAPTOPS_CAN_LISTEN = {"FASTDDS_BUILTIN_TRANSPORTS": "UDPv4"}


def settings(env: Mapping[str, str], this_computer_only: str) -> dict[str, str]:
    """What to add to the environment `env`. ROS adds shared memory by itself when it is told LOCALHOST, whatever else is set: then the same is done with the
    file `this_computer_only` in its place."""
    alone = env.get("ROS_LOCALHOST_ONLY") == "1" or env.get("ROS_AUTOMATIC_DISCOVERY_RANGE", "").upper() == "LOCALHOST"
    if not alone:
        return LAPTOPS_CAN_LISTEN
    old_name = {"ROS_LOCALHOST_ONLY": "0"} if "ROS_LOCALHOST_ONLY" in env else {}
    return {**old_name, "ROS_AUTOMATIC_DISCOVERY_RANGE": "SYSTEM_DEFAULT", "FASTRTPS_DEFAULT_PROFILES_FILE": this_computer_only}


def for_this_computer(env: Mapping[str, str] = os.environ) -> dict[str, str]:
    if env.get("RMW_IMPLEMENTATION", "rmw_fastrtps_cpp") != "rmw_fastrtps_cpp":
        return {}                                      # another messaging library: nothing here is about it, and its LOCALHOST has to stay
    from ament_index_python.packages import get_package_share_directory
    return settings(env, os.path.join(get_package_share_directory("cart_perception"), "config", "this_computer_only.xml"))


def without_shared_memory() -> list:
    from launch.actions import SetEnvironmentVariable
    return [SetEnvironmentVariable(name, value) for name, value in for_this_computer().items()]
