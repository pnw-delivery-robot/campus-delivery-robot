"""Sends what is walkway on the campus: /walk_map and /walk_map_wide, once, from the file tools/walk_map.py made. NOT TESTED ON HARDWARE.

Parameters: map, graph (files; by default the ones installed with this package)
Out: /walk_map, /walk_map_wide (nav_msgs/OccupancyGrid, latched: 0 walkway, 100 not), /walk_map/state (String, latched): "sent: ..." or "no walk map: ..."

It checks the file first. If it is missing, damaged, for another frame or cell size, empty, or made from another route graph than the installed one,
nothing is sent: route_feed then waits for "the walk map", calls a person after 40 s, and never starts a trip.
It has to keep running: a latched message is gone when its sender ends, and then a program that starts later never gets it. It uses no processor time.
Snow, building works and parked things are not in the map: the lidar and the safety monitor have to see those.
"""
from __future__ import annotations

import array
import ctypes
from contextlib import suppress
from pathlib import Path

import rclpy
from ament_index_python.packages import get_package_share_directory
from nav_msgs.msg import OccupancyGrid
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from std_msgs.msg import String

from cart_navigation.walk_map_file import CELL, FRAME, load, occupancy

LATCHED = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)


def give_memory_back() -> None:
    """To the system, what reading and packing took: 50 of 155 MB, and this program has nothing more to do. Only the C library of Linux can do it."""
    with suppress(OSError, AttributeError):
        ctypes.CDLL("libc.so.6").malloc_trim(0)


class WalkMapSender(Node):
    def __init__(self):
        super().__init__("walk_maps")
        share = Path(get_package_share_directory("cart_navigation"))
        file = Path(self.declare_parameter("map", str(share / "maps" / "pnw_hammond_walk.npz")).value)
        graph = Path(self.declare_parameter("graph", str(share / "graphs" / "pnw_hammond.geojson")).value)
        self.state = self.create_publisher(String, "/walk_map/state", LATCHED)
        self.maps = [self.create_publisher(OccupancyGrid, name, LATCHED) for name in ("/walk_map", "/walk_map_wide")]
        try:
            walk, wide, info = load(file, graph)
        except ValueError as e:
            self.get_logger().error(f"no walk map: {e}")
            self.state.publish(String(data=f"no walk map: {e}"))
            return
        for pub, free in zip(self.maps, (walk, wide)):
            m = OccupancyGrid()
            m.header.stamp, m.header.frame_id = self.get_clock().now().to_msg(), FRAME
            m.info.map_load_time, m.info.resolution = m.header.stamp, CELL
            m.info.height, m.info.width = free.shape
            m.info.origin.position.x, m.info.origin.position.y, m.info.origin.orientation.w = float(info["west_m"]), float(info["south_m"]), 1.0
            m.data = array.array("b", occupancy(free).tobytes())
            pub.publish(m)
        word = f"sent: {walk.shape[1]} by {walk.shape[0]} cells, {walk.sum() * CELL ** 2:.0f} m2 of walkway, campus {str(info.get('campus_commit'))[:7]}"
        self.get_logger().info(word)
        self.state.publish(String(data=word))


def main():
    rclpy.init()
    with suppress(KeyboardInterrupt, ExternalShutdownException):      # the launch file ends it this way
        node = WalkMapSender()
        give_memory_back()
        rclpy.spin(node)


if __name__ == "__main__":
    main()
