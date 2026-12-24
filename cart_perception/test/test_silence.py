"""Fault injection: the real curb detector, 3D front clearance and safety monitor, run together without ROS.

Fake rclpy classes pass the messages between the three nodes; the test plays the sensors, the driver of the cart
and the clocks, and reads what the motors were last told. Logic only: no hardware, no real ROS 2 executor.
"""
import math
import re
import sys
import types
from pathlib import Path

import numpy as np
import pytest

from cart_perception import core, sweep3d

DT = 0.05
TOF_Z, TOF_PITCH, TOF_OFF = 0.25, 0.4887, math.radians(6)
FLAT = (TOF_Z / math.sin(TOF_PITCH + TOF_OFF), TOF_Z / math.sin(TOF_PITCH - TOF_OFF))
EDGE = (FLAT[0], math.inf)                      # the far zone finds no ground
BLIND = (math.inf, math.inf)
OUTLINE = {"front_x": 0.13, "half_width": 0.27, "body_x_min": -0.505, "body_x_max": 0.13, "body_half_width": 0.27}
PARAMS = {"safety_monitor": {**OUTLINE, "lidar_x": 0.09, "require_3d": True}, "front_clearance": dict(OUTLINE)}
_RNG = np.random.default_rng(3)
GROUND = np.stack([_RNG.uniform(0.2, 3.0, 1500), _RNG.uniform(-0.42, 0.42, 1500), _RNG.normal(0, 0.01, 1500)], 1)


class Msg(types.SimpleNamespace):
    pass


class Twist:
    def __init__(self, v=0.0, w=0.0):
        self.linear, self.angular = Msg(x=v, y=0.0, z=0.0), Msg(x=0.0, y=0.0, z=w)


class World:
    """Topics, timers and the two clocks."""

    def __init__(self):
        self.t, self.ros_t, self.ros_runs = 500.0, 0.0, True
        self.subs, self.timers, self.sent, self.params = {}, [], {}, {}

    def publish(self, topic, m):
        self.sent.setdefault(topic, []).append(m)
        for cb in self.subs.get(topic, []):
            cb(m)

    def step(self):
        self.t += DT
        self.ros_t += DT if self.ros_runs else 0.0
        for steady, cb in self.timers:          # a timer on ROS time does not fire while ROS time stands still
            if steady or self.ros_runs:
                cb()


@pytest.fixture
def cart(monkeypatch):
    world = World()

    class Node:
        def __init__(self, name):
            self.p = dict(world.params.get(name, {}))

        def declare_parameter(self, name, default):
            self.p.setdefault(name, default)

        def get_parameter(self, name):
            return Msg(value=self.p[name])

        def create_subscription(self, _type, topic, cb, _qos):
            world.subs.setdefault(topic, []).append(cb)

        def create_publisher(self, _type, topic, _qos):
            return Msg(publish=lambda m: world.publish(topic, m))

        def create_timer(self, _period, cb, clock=None):
            world.timers.append((clock is not None, cb))

        def get_clock(self):
            return Msg(now=lambda: Msg(nanoseconds=int(world.ros_t * 1e9)))

        def get_logger(self):
            return Msg(info=lambda _: None, warning=lambda _: None)

    def fake(name, **members):
        m = types.ModuleType(name)
        m.__dict__.update(members)
        monkeypatch.setitem(sys.modules, name, m)

    for pkg in ("rclpy", "geometry_msgs", "nav_msgs", "sensor_msgs", "std_msgs"):
        fake(pkg)
    fake("rclpy.node", Node=Node)
    fake("rclpy.qos", qos_profile_sensor_data=0)
    fake("rclpy.clock", Clock=lambda clock_type: clock_type, ClockType=Msg(STEADY_TIME="steady"))
    fake("geometry_msgs.msg", Twist=Twist)
    fake("nav_msgs.msg", Odometry=Msg)
    fake("sensor_msgs.msg", LaserScan=Msg, PointCloud2=Msg)
    fake("std_msgs.msg", Bool=Msg, Float32=Msg, String=Msg)
    nodes = {}
    for name in ("curb_detector", "front_clearance", "safety_monitor"):
        source = Path(core.__file__).with_name(f"{name}.py")
        nodes[name] = types.ModuleType(name)
        exec(compile(source.read_text(), str(source), "exec"), nodes[name].__dict__)
        nodes[name].time = Msg(monotonic=lambda: world.t)
    return Cart(world, nodes)


class Cart:
    def __init__(self, world, nodes):
        self.w, self.nodes, self.started = world, nodes, False
        self.sensors = {"scan": [9.0] * 319, "cloud": GROUND, "left": FLAT, "right": FLAT}
        world.params = {k: dict(v) for k, v in PARAMS.items()}

    def start(self):
        self.nodes["curb_detector"].CurbDetector()
        self.nodes["front_clearance"].FrontClearance()
        self.nodes["safety_monitor"].SafetyMonitor()
        self.started = True

    def run(self, seconds, v=None, w=0.0, **sensors):
        """Drive for a while. v None: nobody sends commands. A sensor set to None sends nothing.
        Returns the speed and yaw rate the motors were last told."""
        if not self.started:
            self.start()
        self.sensors.update(sensors)
        for i in range(round(seconds / DT)):
            self.w.step()
            if self.sensors["scan"] is not None and i % 2 == 0:
                self.w.publish("/scan", Msg(ranges=self.sensors["scan"], angle_min=-math.radians(115),
                                            angle_increment=math.radians(230) / 318))
            if self.sensors["cloud"] is not None and i % 4 == 0:
                self.w.publish("/lidar3d/points", self._cloud(self.sensors["cloud"]))
            for side in ("left", "right"):
                if self.sensors[side] is not None:
                    self.w.publish(f"/tof/{side}", Msg(ranges=self.sensors[side], angle_min=0.0, angle_increment=0.0))
            if v is not None:
                self.w.publish("/cmd_vel_in", Twist(v, w))
        return self.told()

    @staticmethod
    def _cloud(pts):
        inv = (np.asarray(pts, float).reshape(-1, 3) - [0, 0, 0.8]) @ sweep3d.rpy_matrix(0.0, 1.8326, 0.0)
        return Msg(fields=[Msg(name=n, offset=4 * k) for k, n in enumerate("xyz")], data=inv.astype("<f4").tobytes(),
                   point_step=12, width=len(inv), height=1)

    def told(self):
        m = self.w.sent["/cmd_vel"][-1]
        return round(m.linear.x, 3), round(m.angular.z, 3)

    def last(self, topic):
        return self.w.sent[topic][-1].data


def test_healthy_cart_drives_and_still_stops_for_an_obstacle_and_a_drop(cart):
    assert cart.run(5, v=0.8) == (0.8, 0.0)
    assert cart.run(1, v=0.8, scan=[0.6] * 319) == (0.0, 0.0)
    assert cart.run(3, v=0.8, scan=[9.0] * 319) == (0.8, 0.0)
    assert cart.run(1, v=0.8, left=EDGE) == (0.0, 0.0)


# A: never heard; B: gone quiet while driving; I: messages with nothing in them. K, L: one dead curb sensor.
@pytest.mark.parametrize("sensor,name", [("scan", "2d-lidar"), ("cloud", "3d-lidar"), ("left", "curb-left"), ("right", "curb-right")])
@pytest.mark.parametrize("command", [(0.8, 0.0), (-0.2, 0.0), (0.0, 0.3)])
def test_a_sensor_that_never_spoke_keeps_the_cart_still(cart, sensor, name, command):
    assert cart.run(5, *command, **{sensor: None}) == (0.0, 0.0)
    assert cart.last("/perception/stop") is True
    assert cart.last("/perception/safety").split()[0] == f"no-data:{name}"


@pytest.mark.parametrize("sensor,name", [("scan", "2d-lidar"), ("cloud", "3d-lidar"), ("left", "curb-left"), ("right", "curb-right")])
def test_a_sensor_that_goes_quiet_stops_the_cart_until_it_is_back(cart, sensor, name):
    good = cart.sensors[sensor]
    assert cart.run(5, v=0.8) == (0.8, 0.0)
    assert cart.run(0.7, v=0.8, **{sensor: None}) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == f"no-data:{name}"
    assert cart.run(0.8, v=0.8, **{sensor: good}) == (0.0, 0.0)         # not at the first message
    assert cart.run(1.5, v=0.8) == (0.8, 0.0)


@pytest.mark.parametrize("sensor,name,empty", [
    ("scan", "2d-lidar", [math.inf] * 319), ("scan", "2d-lidar", [math.nan] * 319), ("scan", "2d-lidar", []),
    ("scan", "2d-lidar", [math.inf] * 315 + [9.0] * 4), ("scan", "2d-lidar", [0.06] * 319),        # covered: it sees only the cart
    ("cloud", "3d-lidar", np.zeros((0, 3))), ("cloud", "3d-lidar", GROUND[:20])])
def test_an_empty_or_almost_empty_reading_is_no_reading(cart, sensor, name, empty):
    assert cart.run(5, v=0.8) == (0.8, 0.0)
    assert cart.run(1, v=0.8, **{sensor: empty}) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == f"no-data:{name}"


def test_an_almost_empty_scan_can_still_add_a_stop(cart):
    cart.run(5, v=0.8)
    near = [math.inf] * 319
    near[158:161] = [0.6] * 3
    assert cart.run(0.05, v=0.8, scan=near) == (0.0, 0.0)


def test_f_commands_that_stop_coming_end_in_a_zero(cart):
    assert cart.run(5, v=0.8) == (0.8, 0.0)
    assert cart.run(0.25) == (0.8, 0.0)
    assert cart.run(0.1) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "no-command"
    n = len(cart.w.sent["/cmd_vel"])
    cart.run(1)
    assert len(cart.w.sent["/cmd_vel"]) - n == 20                       # and it keeps saying so


def test_zero_is_sent_from_the_start_before_anyone_speaks(cart):
    assert cart.run(0.5, scan=None, cloud=None, left=None, right=None) == (0.0, 0.0)
    assert cart.last("/perception/stop") is True


def test_g_a_command_that_is_not_a_number_is_a_stop(cart):
    cart.run(5, v=0.8)
    assert cart.run(0.1, v=math.nan) == (0.0, 0.0)
    assert cart.run(0.1, v=0.8, w=math.inf) == (0.0, 0.0)


def test_h_the_cart_does_not_move_while_ros_time_stands_still(cart):
    cart.w.ros_runs = False                                             # use_sim_time without a simulator
    assert cart.run(5, v=0.8) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "clock-stopped"
    cart.w.ros_runs = True
    assert cart.run(3, v=0.8) == (0.8, 0.0)
    cart.w.ros_runs = False
    assert cart.run(1, v=0.8) == (0.0, 0.0)


def test_h_a_dead_3d_lidar_is_noticed_while_ros_time_stands_still(cart):
    cart.w.ros_runs = False
    cart.run(1, v=0.8)
    assert cart.run(2, v=0.8, cloud=None) == (0.0, 0.0)


def test_j_curb_sensors_blind_from_switch_on_are_reported_and_stop_the_cart(cart):
    assert cart.run(20, v=0.8, left=BLIND, right=BLIND) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "no-data:curb-left,curb-right"
    assert cart.last("/perception/curb").startswith("left=calibrating right=calibrating")
    assert cart.last("/perception/drop_ahead") is True


def test_k_a_dead_left_curb_sensor_is_not_called_ok(cart):
    cart.run(5, v=0.8, left=None)
    assert cart.last("/perception/curb").startswith("left=silent right=ok")
    assert cart.last("/perception/drop_ahead") is True


def test_l_a_drop_seen_on_the_left_is_told_with_the_right_sensor_dead(cart):
    cart.run(5, v=0.8)
    cart.run(1, v=0.8, right=None, left=EDGE)
    assert cart.last("/perception/curb").startswith("left=drop right=silent")
    assert cart.last("/perception/drop_ahead") is True


def test_a_curb_sensor_that_sends_zeros_is_a_drop_not_a_wall(cart):
    cart.run(5, v=0.8)
    assert cart.run(1, v=0.8, left=(0.0, 0.0)) == (0.0, 0.0)
    assert cart.last("/perception/curb").startswith("left=drop")


def test_d_e_reversing_and_turning_are_slow_because_nothing_looks_behind(cart):
    cart.run(5, v=0.8)
    assert cart.run(1, v=-0.8) == (-0.3, 0.0)
    assert cart.run(1, v=0.0, w=-1.2) == (0.0, -0.4)
    assert cart.run(1, v=0.4, w=0.8) == (0.2, 0.4)                      # the same curve, slower
    cart.run(1, v=0.0, scan=[0.6] * 319)
    assert cart.run(1, v=0.4, w=1.2) == (0.0, 0.4)                      # blocked ahead: it may still turn away, slowly


def test_the_cart_without_the_3d_lidar_has_to_be_asked_for_and_says_so(cart):
    cart.w.params["safety_monitor"]["require_3d"] = False
    assert cart.run(5, v=0.8, cloud=None) == (0.8, 0.0)
    assert "clear3d_m=none(not-required)" in cart.last("/perception/safety")
    assert cart.run(1, v=0.8, scan=None) == (0.0, 0.0)                  # the others are still required


def test_the_3d_lidar_is_required_unless_told_otherwise(cart):
    del cart.w.params["safety_monitor"]["require_3d"]
    assert cart.run(5, v=0.8, cloud=None) == (0.0, 0.0)


def test_the_real_carts_launch_files_run_on_real_time():
    root = Path(__file__).resolve().parents[2]
    for f in ("cart_perception/launch/perception.launch.py", "cart_bringup/launch/control.launch.py"):
        assert re.search(r'DeclareLaunchArgument\("use_sim_time", default_value="false"\)', (root / f).read_text()), f
