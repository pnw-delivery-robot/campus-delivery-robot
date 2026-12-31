"""Nav2's settings with the cart's own numbers filled in from params/cart.yaml. ROS-free, tested in test/test_settings.py.

config/nav2_cart.yaml holds what is Nav2's; the cart's speed and outline are written in params/cart.yaml and nowhere else."""
from __future__ import annotations

MARGIN = 0.15                                          # m beside the cart that the safety monitor keeps free, and so does the planner
TOUCH = 0.03                                           # m round the cart for Nav2's own collision check

# how the cart keeps its place when parked cars change and GPS lies: launch arguments, on since 31 Dec 2026 (Jih), see README.md
POSITION_SWITCHES = {"cars_out": True, "witnesses": True}
UNSURE_FOR = 90.0                                      # s the cart stands and waits for a sure position before it calls a person


def outline(x_min: float, x_max: float, half: float) -> str:
    return str([[x_max, half], [x_max, -half], [x_min, -half], [x_min, half]])


def hear_the_edges(nav2: dict) -> None:
    """Both costmaps take the walls of edge_guide.py for things. A wall that is no longer sent goes when the lidar next sees the ground there, so in
    somebody's shadow it stays until they leave. Silence stops the cart, as with the clouds: Nav2 would keep the last walls."""
    for name in ("local_costmap", "global_costmap"):
        layer = nav2[name][name]["ros__parameters"]["cloud_layer"]
        layer["observation_sources"] += " edges"
        layer["edges"] = {"topic": "/nav/edges", "data_type": "PointCloud2", "sensor_frame": "base_link", "expected_update_rate": 2.0,
                          "min_obstacle_height": 0.08, "max_obstacle_height": 1.0, "marking": True, "clearing": False,
                          "obstacle_max_range": 6.0, "obstacle_min_range": 0.0}


def for_the_cart(nav2: dict, params: dict, tree: str, slab_edges: bool = False) -> dict:
    """nav2: config/nav2_cart.yaml as read (changed in place and returned); tree: where nav2_cart_bt.xml is installed"""
    foot = params["footprint"]
    x_min, x_max, half = foot["x_min"], foot["x_max"], foot["half_width"]
    ros = "ros__parameters"
    nav2["controller_server"][ros]["FollowPath"]["vx_max"] = params["drivetrain"]["service_speed"]
    nav2["local_costmap"]["local_costmap"][ros]["footprint"] = outline(x_min, x_max, half)
    nav2["global_costmap"]["global_costmap"][ros]["footprint"] = outline(x_min, x_max, half + MARGIN)
    nav2["collision_monitor"][ros]["Approach"]["points"] = outline(x_min - TOUCH, x_max + TOUCH, half + TOUCH)
    nav2["bt_navigator"][ros]["default_nav_to_pose_bt_xml"] = tree
    if slab_edges:
        hear_the_edges(nav2)
    return nav2
