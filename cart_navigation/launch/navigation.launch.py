"""Nav2 round things on the campus route. SIMULATION ONLY so far: see README.md before you start this near a real cart.

    ros2 launch cart_navigation navigation.launch.py            # with control.launch.py and perception.launch.py running
    ros2 launch cart_navigation navigation.launch.py slab_edges:=true      # goes round edges between slabs where there is room

Needs: /lidar3d/points, /odom, tf map -> odom (cart_position, once it is fed) and odom -> base_link (cart_base),
/walk_map and /walk_map_wide (what is walkway; the wide one 0.10 m wider on each side), and /route.
walk_maps:=true sends the two maps of the campus from maps/, send_route:=true the route (route_sender.py). Off by default, because every simulator here sends its own.
Nothing moves before a route comes in, and then only through twist_mux and the safety monitor.
"""
import os
import tempfile

import yaml
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue

from cart_navigation.settings import for_the_cart
from cart_perception import messages

NAV2 = (("nav2_controller", "controller_server"), ("nav2_planner", "planner_server"), ("nav2_behaviors", "behavior_server"),
        ("nav2_bt_navigator", "bt_navigator"), ("nav2_collision_monitor", "collision_monitor"),
        ("nav2_lifecycle_manager", "lifecycle_manager"))


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return yaml.safe_load(f)


def programs(context):
    config = os.path.join(get_package_share_directory("cart_navigation"), "config")
    params = read(get_package_share_directory("cart_description"), "params", "cart.yaml")
    foot, lidar = params["footprint"], params["sensors"]["lidar3d"]["pose"]
    edges = {"true": True, "false": False}[LaunchConfiguration("slab_edges").perform(context).lower()]      # anything else is an error, not "off"
    with tempfile.NamedTemporaryFile("w", prefix="nav2_cart_", suffix=".yaml", delete=False, encoding="utf-8") as f:
        yaml.safe_dump(for_the_cart(read(config, "nav2_cart.yaml"), params, os.path.join(config, "nav2_cart_bt.xml"), edges), f)
    sim = {"use_sim_time": LaunchConfiguration("use_sim_time")}
    return [
        Node(package="cart_navigation", executable="walk_maps", parameters=[sim], condition=IfCondition(LaunchConfiguration("walk_maps")),
             respawn=True, respawn_delay=3.0),         # a latched map is gone with its sender: a Nav2 that is reset later would never get it
        Node(package="cart_navigation", executable="route_sender", output="screen", parameters=[sim, {"nose": float(foot["x_max"]), "tail": -float(foot["x_min"])}],
             condition=IfCondition(LaunchConfiguration("send_route")), respawn=True, respawn_delay=3.0),
        Node(package="cart_navigation", executable="ground_points",
             parameters=[sim, {"mount": [float(v) for v in lidar],
                               "body": [float(foot[k]) for k in ("x_min", "x_max", "half_width")]}]),
        Node(package="cart_navigation", executable="route_feed", respawn=LaunchConfiguration("send_route"), respawn_delay=3.0,     # route_sender locks first
             parameters=[sim, {"unsure_for": ParameterValue(LaunchConfiguration("unsure_for"), value_type=float)}]),
        *([Node(package="cart_navigation", executable="edge_guide", respawn=True,
                parameters=[sim, {"mount": [float(v) for v in lidar], "front": float(foot["x_max"]),
                                  "climbs": float(LaunchConfiguration("edge_climbs").perform(context)),
                                  "drops": float(LaunchConfiguration("edge_drops").perform(context))}])] if edges else []),
        *(Node(package=package, executable=executable, parameters=[f.name, sim],
               remappings=[("cmd_vel", "cmd_vel_nav")] if executable == "controller_server" else [])
          for package, executable in NAV2),
    ]


def generate_launch_description():
    return LaunchDescription([
        *messages.on_this_computer(),
        DeclareLaunchArgument("use_sim_time", default_value="false"),
        DeclareLaunchArgument("walk_maps", default_value="false"),
        DeclareLaunchArgument("send_route", default_value="false"),
        DeclareLaunchArgument("unsure_for", default_value="30.0"),       # s the cart stands and waits for a sure position before it calls a person
        DeclareLaunchArgument("slab_edges", default_value="false"),      # true: go round edges between slabs (edge_guide.py). Never on the real cart yet
        DeclareLaunchArgument("edge_climbs", default_value="0.020"),     # m, the step up the cart takes at its usual speed: CAD's simulation of the
                                                                         # cart in params/cart.yaml. The trip exam's cart is the one before it: 0.028
        DeclareLaunchArgument("edge_drops", default_value="0.040"),      # m, the step down over the whole walk it takes: at 0.050 it neither tips
                                                                         # nor hangs in simulation (docs/reports/2026-12-30-slab-edges/steps_down.py)
        OpaqueFunction(function=programs),
    ])
