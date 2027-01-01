"""Fault injection: the real curb detector, 3D front clearance, obstacle tracker and safety monitor, run without ROS.

Fake rclpy classes pass the messages between the nodes; the test plays the sensors, the driver of the cart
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


class CloudMsg(Msg):
    """A PointCloud2 that one of the programs makes itself"""

    def __init__(self, **fields):
        super().__init__(**{"header": Msg(stamp=None, frame_id=""), **fields})


class Blank:
    """A message whose fields appear when they are used: lists for the ones that hold many."""

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        value = [] if name in ("detections", "markers", "results") else Blank()
        setattr(self, name, value)
        return value


class Marker(Blank):
    ADD, DELETEALL, CYLINDER, CUBE = range(4)


class World:
    """Topics, timers and the two clocks."""

    def __init__(self):
        self.t, self.ros_t, self.ros_runs = 500.0, 1000.0, True
        self.subs, self.timers, self.sent, self.params = {}, [], {}, {}
        self.publishers = {}                    # topic -> how many programs send it, if not one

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


def fake_ros(monkeypatch, world, names):
    """The nodes in `names`, loaded on fake rclpy classes that pass their messages through `world`."""
    class Node:
        def __init__(self, name):
            self.p = dict(world.params.get(name, {}))

        def declare_parameter(self, name, default):
            return Msg(value=self.p.setdefault(name, default))

        def get_parameter(self, name):
            return Msg(value=self.p[name])

        def create_subscription(self, _type, topic, cb, _qos):
            world.subs.setdefault(topic, []).append(cb)

        def create_publisher(self, _type, topic, _qos):
            return Msg(publish=lambda m: world.publish(topic, m))

        def count_publishers(self, topic):
            return world.publishers.get(topic, 1)

        def create_timer(self, _period, cb, clock=None):
            world.timers.append((clock is not None, cb))

        def get_clock(self):
            return Msg(now=lambda: Msg(nanoseconds=int(world.ros_t * 1e9)))

        def get_logger(self):
            return Msg(info=lambda *_, **k: None, warning=lambda *_, **k: None)

    def fake(name, **members):
        m = types.ModuleType(name)
        m.__dict__.update(members)
        monkeypatch.setitem(sys.modules, name, m)

    for pkg in ("rclpy", "geometry_msgs", "nav_msgs", "sensor_msgs", "std_msgs", "vision_msgs", "visualization_msgs"):
        fake(pkg)
    fake("rclpy.node", Node=Node)
    fake("rclpy.qos", qos_profile_sensor_data=0)
    fake("rclpy.clock", Clock=lambda clock_type: clock_type, ClockType=Msg(STEADY_TIME="steady"))
    fake("geometry_msgs.msg", Twist=Twist)
    fake("nav_msgs.msg", Odometry=Msg)
    fake("sensor_msgs.msg", LaserScan=Msg, PointCloud2=CloudMsg, PointField=type("PointField", (Msg,), {"FLOAT32": 7}), Range=Msg, Imu=Msg, Joy=Msg)
    fake("vision_msgs.msg", Detection3D=Blank, Detection3DArray=Blank, ObjectHypothesisWithPose=Blank)
    fake("visualization_msgs.msg", Marker=Marker, MarkerArray=Blank)
    fake("std_msgs.msg", Bool=Msg, Float32=Msg, String=Msg, Empty=Msg)
    nodes = {}
    for name in names:
        source = Path(core.__file__).with_name(f"{name}.py")
        nodes[name] = types.ModuleType(name)
        exec(compile(source.read_text(), str(source), "exec"), nodes[name].__dict__)
        nodes[name].time = Msg(monotonic=lambda: world.t)
    return nodes


@pytest.fixture
def cart(monkeypatch):
    world = World()
    return Cart(world, fake_ros(monkeypatch, world, ("curb_detector", "front_clearance", "safety_monitor", "lidar_obstacles")))


class Cart:
    def __init__(self, world, nodes):
        self.w, self.nodes, self.started = world, nodes, False
        self.sensors = {"scan": [9.0] * 319, "cloud": GROUND, "left": FLAT, "right": FLAT}
        self.late = {"scan": 0.0, "cloud": 0.0, "left": 0.0, "right": 0.0, "odom": 0.0}      # how old each message is when it arrives
        self.g, self.pictures = np.random.default_rng(4), None     # pictures: a hung 3D lidar sends these messages round and round, with new stamps
        self.stamp = lambda t: t                # ROS time on the sensors' clock
        self.pose = None                        # (x, y, yaw) of the cart in /odom; None: nobody publishes it
        self.odom_v = self.odom_w = 0.0
        world.params = {k: dict(v) for k, v in PARAMS.items()}

    def start(self):
        self.nodes["curb_detector"].CurbDetector()
        self.nodes["front_clearance"].FrontClearance()
        self.nodes["safety_monitor"].SafetyMonitor()
        self.started = True

    def header(self, sensor):
        t = max(self.stamp(self.w.ros_t - self.late[sensor]), 0.0)
        return Msg(stamp=Msg(sec=int(t), nanosec=int(t % 1 * 1e9)))

    def run(self, seconds, v=None, w=0.0, **sensors):
        """Drive for a while. v None: nobody sends commands. A sensor set to None sends nothing; a scan may be a
        function of time (s, since this run began).
        Returns the speed and yaw rate the motors were last told."""
        if not self.started:
            self.start()
        self.sensors.update(sensors)
        for i in range(round(seconds / DT)):
            self.w.step()
            if self.pose is not None:
                x, y, yaw = self.pose
                q = Msg(x=0.0, y=0.0, z=math.sin(yaw / 2), w=math.cos(yaw / 2))
                self.w.publish("/odom", Msg(pose=Msg(pose=Msg(position=Msg(x=x, y=y), orientation=q)),
                                            twist=Msg(twist=Msg(linear=Msg(x=self.odom_v), angular=Msg(z=self.odom_w))), header=self.header("odom")))
            if self.sensors["scan"] is not None and i % 2 == 0:
                scan = self.sensors["scan"]
                self.w.publish("/scan", Msg(ranges=scan(i * DT) if callable(scan) else scan, angle_min=-math.radians(115),
                                            angle_increment=math.radians(230) / 318, range_min=0.05,
                                            range_max=12.0, header=self.header("scan")))
            if self.sensors["cloud"] is not None and self.pictures and i % 4 == 0:
                self.w.publish("/lidar3d/points", Msg(**{**vars(self.pictures[i // 4 % len(self.pictures)]), "header": self.header("cloud")}))
            elif self.sensors["cloud"] is not None and i % 4 == 0:
                self.w.publish("/lidar3d/points", self._cloud(self.sensors["cloud"]))
            for side in ("left", "right"):
                if self.sensors[side] is not None:
                    self.w.publish(f"/tof/{side}", Msg(ranges=self.sensors[side], angle_min=0.0, angle_increment=0.0,
                                                        header=self.header(side)))
            if v is not None:
                self.w.publish("/cmd_vel_in", Twist(v, w))
        return self.told()

    def _cloud(self, pts):
        pts = np.asarray(pts, float).reshape(-1, 3)
        inv = (pts + self.g.normal(0, 1e-4, pts.shape) - [0, 0, 0.8]) @ sweep3d.rpy_matrix(0.0, 1.8326, 0.0)
        return Msg(fields=[Msg(name=n, offset=4 * k) for k, n in enumerate("xyz")], data=inv.astype("<f4").tobytes(),
                   point_step=12, width=len(inv), height=1, header=self.header("cloud"))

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


@pytest.mark.parametrize("loop", [1, 2, 7, 20])
def test_a_3d_lidar_that_sends_its_old_pictures_with_fresh_stamps_counts_as_silent(cart, loop):
    """The attack of 1 January 2027: somebody lies down in front of a cart whose 3D lidar hangs, too low for the 2D lidar. It drove into them 6 times of 6"""
    assert cart.run(5, v=0.55) == (0.55, 0.0)
    cart.pictures = [cart._cloud(GROUND) for _ in range(loop)]
    assert cart.run(loop * 0.2 + 0.7, v=0.55) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "no-data:3d-lidar"
    assert cart.run(5, v=0.55) == (0.0, 0.0)
    cart.pictures = None
    assert cart.run(2.5, v=0.55) == (0.55, 0.0)             # it lives again


def test_a_picture_that_came_twice_or_was_lost_once_stops_nothing(cart):
    """Every message twice, and now and then one old picture in place of a new one"""
    assert cart.run(5, v=0.55) == (0.55, 0.0)
    tell, last = cart.w.publish, [None]

    def twice(topic, message):
        if topic == "/lidar3d/points":
            tell(topic, message)
            message, last[0] = (last[0] if cart.g.random() < .2 and last[0] else message), message
        tell(topic, message)
    cart.w.publish = twice
    stops = len([m for m in cart.w.sent["/perception/stop"] if m.data])
    assert cart.run(60, v=0.55) == (0.55, 0.0)
    assert len([m for m in cart.w.sent["/perception/stop"] if m.data]) == stops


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
    cart.run(1, v=0.0, scan=[0.75] * 319)
    assert cart.run(1, v=0.4, w=1.2) == (0.0, 0.4)                      # blocked ahead: it may still turn away, slowly


def test_the_cart_without_the_3d_lidar_has_to_be_asked_for_and_says_so(cart):
    cart.w.params["safety_monitor"]["require_3d"] = False
    assert cart.run(5, v=0.8, cloud=None) == (0.8, 0.0)
    assert "clear3d_m=none(not-required)" in cart.last("/perception/safety")
    assert cart.run(1, v=0.8, scan=None) == (0.0, 0.0)                  # the others are still required


def test_the_3d_lidar_is_required_unless_told_otherwise(cart):
    del cart.w.params["safety_monitor"]["require_3d"]
    assert cart.run(5, v=0.8, cloud=None) == (0.0, 0.0)


# ---------------------------------------------------------------- close to an edge
LOWER = tuple((TOF_Z + 0.15) / math.sin(TOF_PITCH + k * TOF_OFF) for k in (1, -1))      # both zones on a curb's lower side


def test_a_curb_closer_than_both_spots_stays_a_drop(cart):
    cart.run(5, v=0.8)
    assert cart.run(1, v=0.8, left=EDGE) == (0.0, 0.0)
    assert cart.run(10, v=0.8, left=LOWER) == (0.0, 0.0)                # flat again, but 15 cm lower
    assert cart.last("/perception/curb").startswith("left=drop right=ok")


@pytest.mark.parametrize("sides", [("left",), ("right",), ("left", "right")])
def test_a_cart_switched_on_at_an_edge_does_not_take_it_for_flat_ground(cart, sides):
    assert cart.run(20, v=0.8, **dict.fromkeys(sides, LOWER)) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "no-data:" + ",".join(f"curb-{s}" for s in sides)
    assert cart.run(4, v=0.8, left=FLAT, right=FLAT) == (0.8, 0.0)      # rolled back by hand: now it calibrates


def test_at_an_edge_only_backing_straight_away_is_left(cart):
    cart.run(5, v=0.8)
    cart.run(1, v=0.8, right=LOWER)
    for command, told in (((0.0, 0.4), (0.0, 0.0)), ((0.0, -0.4), (0.0, 0.0)), ((0.4, 0.4), (0.0, 0.0)),
                          ((-0.8, 0.0), (-0.3, 0.0)), ((-0.05, 0.4), (-0.05, 0.0))):
        assert cart.run(1, *command) == told, command
    assert cart.run(0.5, w=0.4, v=0.0, right=FLAT) == (0.0, 0.0)        # one good look is not enough
    assert cart.run(1.5, w=0.4, v=0.0) == (0.0, 0.4)


@pytest.mark.parametrize("taped", [(0.02, 0.02), (0.05, FLAT[1]), (FLAT[0], 0.03)])
def test_a_covered_curb_sensor_stops_the_cart(cart, taped):
    assert cart.run(5, v=0.8) == (0.8, 0.0)
    assert cart.run(1, v=0.8, left=taped) == (0.0, 0.0)


def test_a_cart_switched_on_with_a_covered_curb_sensor_stays_still(cart):
    assert cart.run(10, v=0.8, right=(0.02, 0.02)) == (0.0, 0.0)


# ---------------------------------------------------------------- an open lawn, or a dead sensor?
def full_circle(front, rear=0.15):
    """A scan that starts at -115 deg and goes all the way round: 319 rays ahead, 180 onto the cart's own uprights."""
    return [front] * 319 + [rear] * 180


def test_an_open_lawn_is_not_a_dead_lidar(cart):
    assert cart.run(5, v=0.8, scan=full_circle(math.inf)) == (0.8, 0.0)
    near = full_circle(math.inf)
    near[158:161] = [0.6] * 3
    assert cart.run(0.2, v=0.8, scan=near) == (0.0, 0.0)                # and it still sees what comes


@pytest.mark.parametrize("scan", [
    full_circle(math.inf, math.inf), full_circle(math.nan, math.nan), full_circle(0.0, 0.0), full_circle(0.0),
    full_circle(math.nan), full_circle(-math.inf), full_circle(0.06, 0.06), full_circle(0.06), full_circle(0.02),
    [0.06] * 160 + [math.inf] * 159 + [0.15] * 180])                    # a hand over half of it
def test_a_dead_or_covered_lidar_is_still_found(cart, scan):
    assert cart.run(5, v=0.8) == (0.8, 0.0)
    assert cart.run(1, v=0.8, scan=scan) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "no-data:2d-lidar"


def test_an_open_lawn_needs_the_3d_lidar_too(cart):
    cart.w.params["safety_monitor"]["require_3d"] = False
    assert cart.run(5, v=0.8, scan=full_circle(math.inf), cloud=None) == (0.0, 0.0)


# ---------------------------------------------------------------- people walking in
def someone(x0, y0, vx, vy, start=0.0, r=0.15, far=9.0):
    """A person as the 2D LiDAR sees one, in front of walls all round; the cart stands at the origin."""
    angles = np.linspace(-math.radians(115), math.radians(115), 319)

    def scan(t):
        x, y = x0 + vx * max(t - start, 0.0) - 0.09, y0 + vy * max(t - start, 0.0)
        along = x * np.cos(angles) + y * np.sin(angles)
        off2 = r * r - (x * x + y * y - along ** 2)
        hit = (off2 > 0) & (along > 0)
        return np.where(hit, along - np.sqrt(np.maximum(off2, 0)), far).tolist()
    return scan


def first_stop(cart, seconds, **kw):
    """Run in small steps: (time, reason) when the cart is first told to stand still."""
    scan, n = kw.pop("scan"), round(seconds / 0.1)
    for i in range(n):
        if cart.run(0.1, scan=lambda t, i=i: scan(i * 0.1 + t), **kw) == (0.0, 0.0):
            return (i + 1) * 0.1, cart.last("/perception/safety").split()[0]
    return None


@pytest.mark.parametrize("command,x,away", [((0.55, 0.0), 1.5, 0.42 + 0.5), ((0.0, 0.4), 0.2, 0.8)], ids=["driving", "turning on the spot"])
def test_someone_walking_in_from_the_side_stops_the_cart_before_they_are_in_front(cart, command, x, away):
    cart.pose = (0.0, 0.0, 0.0)
    v, w = command
    cart.run(5, v=v, w=w, scan=someone(x, 3.0, 0, 0))
    t, why = first_stop(cart, 3, v=v, w=w, scan=someone(x, 3.0, 0, -1.2))
    assert why == "walking-in" and 3.0 - 1.2 * t > away                 # driving: half a metre outside the corridor


def test_without_odometry_the_prediction_is_off_says_so_and_the_corridor_still_stops_the_cart(cart):
    cart.run(5, v=0.55, scan=someone(1.5, 3.0, 0, 0))
    assert "predict=off" in cart.last("/perception/safety")
    assert first_stop(cart, 3, v=0.55, scan=someone(1.0, 3.0, 0, -1.2))[1] == "obstacle"


@pytest.mark.parametrize("command", [(0.55, 0.0), (-0.2, 0.0), (0.0, 0.3)])
def test_odometry_that_was_there_and_goes_quiet_stops_the_cart(cart, command):
    cart.pose = (0.0, 0.0, 0.0)
    assert cart.run(5, *command) == command
    assert "predict=on odom=ok" in cart.last("/perception/safety")
    cart.pose = None
    assert cart.run(0.4, *command) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "no-data:odom"
    assert "predict=off odom=silent" in cart.last("/perception/safety")
    cart.pose = (0.0, 0.0, 0.0)
    assert cart.run(0.8, *command) == (0.0, 0.0)                        # back, but not for a second yet
    assert cart.run(1.0, *command) == command


def test_odometry_that_never_came_lets_the_cart_drive_unless_it_is_required(cart):
    assert cart.run(5, v=0.55) == (0.55, 0.0)
    assert "predict=off odom=never-heard" in cart.last("/perception/safety")


def test_odometry_can_be_required(cart):
    cart.w.params["safety_monitor"]["require_odom"] = True
    assert cart.run(5, v=0.55) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "no-data:odom"
    cart.pose = (0.0, 0.0, 0.0)
    assert cart.run(2, v=0.55) == (0.55, 0.0)


@pytest.mark.parametrize("spoil", [lambda c: setattr(c, "pose", (math.nan, 0.0, 0.0)), lambda c: setattr(c, "odom_v", math.nan),
                                   lambda c: c.late.update(odom=3.0)], ids=["no place", "no speed", "too late"])
def test_odometry_that_says_nothing_usable_is_silent(cart, spoil):
    cart.pose = (0.0, 0.0, 0.0)
    cart.run(5, v=0.55)
    spoil(cart)
    assert cart.run(0.5, v=0.55) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "no-data:odom"


@pytest.mark.parametrize("walk", [(1.5, 3.0, 0, 0), (1.0, 1.6, 1.2, 0), (3.5, 1.2, -1.2, 0), (1.0, 1.0, 0, 1.2)])
def test_people_who_stand_pass_beside_or_walk_away_do_not_stop_it(cart, walk):
    cart.pose = (0.0, 0.0, 0.0)
    cart.run(5, v=0.55, scan=someone(walk[0], walk[1], 0, 0))
    assert first_stop(cart, 2, v=0.55, scan=someone(walk[0], walk[1], walk[2], walk[3])) is None


# ---------------------------------------------------------------- late data
@pytest.mark.parametrize("sensor,name", [("scan", "2d-lidar"), ("cloud", "3d-lidar"), ("left", None)])
def test_data_that_arrives_late_is_no_data(cart, sensor, name):
    cart.run(5, v=0.8)
    for late in (0.8, 3.0, 30.0):                                       # a queue that falls further and further behind
        cart.late[sensor] = late
        assert cart.run(0.25, v=0.8) == (0.0, 0.0)                      # at once, not after the timeout
        assert cart.run(2, v=0.8) == (0.0, 0.0)
        assert cart.last("/perception/safety").split()[0] == (f"no-data:{name}" if name else "drop-off")
    cart.late[sensor] = 0.0
    assert cart.run(3, v=0.8) == (0.8, 0.0)


@pytest.mark.parametrize("stamp", [lambda t: 0.0, lambda t: t + 1000.0], ids=["never set", "from the future"])
def test_stamps_that_make_no_sense_count_from_arrival(cart, stamp):
    cart.stamp = stamp
    assert cart.run(5, v=0.8) == (0.8, 0.0)
    assert cart.run(0.7, v=0.8, scan=None) == (0.0, 0.0)


def test_what_the_cart_drove_since_the_scan_is_taken_off(cart):
    ahead = [2.0] * 319
    fresh = cart.run(5, v=0.8, scan=ahead)[0]
    cart.late["scan"] = 0.3
    assert 0 < cart.run(2, v=0.8, scan=ahead)[0] < fresh - 0.05


def test_the_real_carts_launch_files_run_on_real_time():
    root = Path(__file__).resolve().parents[2]
    for f in ("cart_perception/launch/perception.launch.py", "cart_bringup/launch/control.launch.py"):
        assert re.search(r'DeclareLaunchArgument\("use_sim_time", default_value="false"\)', (root / f).read_text()), f


# ---------------------------------------------------------------- the 2D LiDAR is the one that must never be missing
def test_a_2d_lidar_that_never_spoke_means_no_movement_at_all(cart):
    for command in ((0.55, 0.0), (0.55, 0.3), (0.0, 0.4), (0.0, -0.4), (-0.3, 0.0)):
        cart.run(4, *command, scan=None)
    assert {(m.linear.x, m.angular.z) for m in cart.w.sent["/cmd_vel"]} == {(0.0, 0.0)}


@pytest.mark.parametrize("sensor,limit", [("scan", 0.4), ("cloud", 0.5), ("left", 0.4), ("right", 0.4), ("odom", 0.3)])
def test_how_long_after_the_last_message_the_motors_are_told_to_stop(cart, sensor, limit):
    cart.pose = (0.0, 0.0, 0.0)
    assert cart.run(5, v=0.55) == (0.55, 0.0)
    if sensor == "odom":
        cart.pose = None
    else:
        cart.sensors[sensor] = None
    quiet = {"scan": DT, "cloud": 3 * DT}.get(sensor, 0.0)              # since its last message, when run() ended
    driving = True
    while driving and quiet < 1:
        driving = cart.run(DT, v=0.55) != (0.0, 0.0)
        quiet += DT
    assert limit - 0.001 < quiet < limit + DT + 0.001                   # the limit, and at most one step of 0.05 s
    assert cart.run(5, v=0.55) == (0.0, 0.0)


# ---------------------------------------------------------------- turning beside something
def poles(*places, r=0.03, far=9.0):
    """What the 2D LiDAR sees of thin poles at (x, y), with walls far away; it sees nothing behind its 230 degrees."""
    one = [someone(x, y, 0, 0, r=r, far=far)(0) for x, y in places]
    return [min(rays) for rays in zip(*one)]


BESIDE = (0.0, -0.40)       # right of the right tyre, 10 cm clear: the rear right corner comes round to it in a left turn


def test_no_turn_that_swings_the_rear_corner_into_a_pole(cart):
    assert cart.run(5, v=0.0, w=0.4) == (0.0, 0.4)
    assert cart.run(0.2, v=0.0, w=0.4, scan=poles(BESIDE)) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "too-close-to-turn"
    assert "turn=left-blocked" in cart.last("/perception/safety")


def test_beside_a_pole_the_other_turn_and_straight_driving_stay_free(cart):
    cart.run(5, v=0.0, w=0.4, scan=poles(BESIDE))
    assert cart.run(1, v=0.0, w=-0.4) == (0.0, -0.4)
    assert cart.run(1, v=-0.3) == (-0.3, 0.0)
    assert cart.run(1, v=0.55) == (0.55, 0.0)
    assert cart.run(1, v=0.0, w=0.4) == (0.0, 0.0)
    assert cart.run(2, v=0.0, w=0.4, scan=poles((3.0, 3.0))) == (0.0, 0.4)


def test_left_and_right_are_mirror_images(cart):
    cart.run(5, v=0.0, scan=poles((0.0, 0.40)))
    assert cart.run(1, v=0.0, w=-0.4) == (0.0, 0.0)
    assert "turn=right-blocked" in cart.last("/perception/safety")
    assert cart.run(1, v=0.0, w=0.4) == (0.0, 0.4)


def test_a_curve_that_would_touch_stops_the_cart_and_a_curved_reverse_goes_straight(cart):
    cart.run(5, v=0.0, scan=poles(BESIDE))
    assert cart.run(1, v=0.05, w=0.4) == (0.0, 0.0)
    assert cart.last("/perception/stop") is True
    assert cart.run(1, v=-0.05, w=0.4) == (-0.05, 0.0)                  # as at a drop-off
    assert cart.run(2, v=0.55, w=0.05) == (0.55, 0.05)                  # a gentle curve passes it


def test_a_turn_stays_refused_for_a_second_after_the_pole_is_gone(cart):
    cart.run(5, v=0.0, w=0.4, scan=poles(BESIDE))
    assert cart.run(0.8, v=0.0, w=0.4, scan=[9.0] * 319) == (0.0, 0.0)
    assert cart.run(1, v=0.0, w=0.4) == (0.0, 0.4)


# ---------------------------------------------------------------- old values
@pytest.mark.parametrize("bad", [math.nan, -1.0, -math.inf])
def test_a_curb_speed_limit_that_is_no_speed_never_speeds_the_cart_up_or_turns_it_round(cart, bad):
    cart.run(5, v=0.8)
    cart.w.subs["/perception/curb"] = []
    limit = cart.w.subs["/perception/curb_speed_limit"][0]
    cart.w.subs["/perception/curb_speed_limit"] = []                    # from now on only what this test sends
    for _ in range(20):
        limit(Msg(data=0.4))
        assert cart.run(DT, v=0.8) == (0.4, 0.0)
    for _ in range(40):
        limit(Msg(data=bad))
        assert cart.run(DT, v=0.8) == (0.4, 0.0)


def test_a_curb_speed_limit_that_stops_coming_leaves_walking_pace(cart):
    assert cart.run(5, v=0.8) == (0.8, 0.0)
    assert "curb_limit=none" in cart.last("/perception/safety")
    cart.w.subs["/perception/curb_speed_limit"] = []
    assert cart.run(0.6, v=0.8) == (0.5, 0.0)
    assert "curb_limit=0.50(old)" in cart.last("/perception/safety")


def tilt(pitch):
    return Msg(orientation=Msg(x=0.0, y=math.sin(pitch / 2), z=0.0, w=math.cos(pitch / 2)))


def kinds(cart):
    return [d.results[0].hypothesis.class_id for d in cart.w.sent["/perception/obstacles"][-1].detections]


def test_an_old_tilt_does_not_turn_an_obstacle_into_ground(cart):
    cart.w.params["lidar_obstacles"] = {**OUTLINE, "lidar_x": 0.09}
    cart.start()
    cart.nodes["lidar_obstacles"].LidarObstacles()
    cart.run(1, scan=poles((3.0, 0.0), r=0.15, far=math.inf))
    for _ in range(10):
        cart.w.publish("/imu", tilt(0.08))
        cart.run(DT)
    assert kinds(cart) == ["possible_ground"]
    cart.run(1)                                                         # the IMU has gone quiet
    assert kinds(cart) == ["obstacle"]
    cart.w.publish("/imu", tilt(math.nan))
    cart.run(2 * DT)
    assert kinds(cart) == ["obstacle"]


def test_an_obstacle_is_told_in_every_scan_while_odometry_goes_and_comes_back(cart):
    cart.start()
    cart.nodes["lidar_obstacles"].LidarObstacles()
    cart.pose = (0.0, 0.0, 0.0)
    cart.run(2, scan=poles((3.0, 0.5), r=0.15, far=math.inf))
    ids = []
    for pose in (None, (5.0, 2.0, 1.0)):                                # it drove on while nobody told
        cart.pose = pose
        for _ in range(20):
            cart.run(2 * DT)
            (d,) = cart.w.sent["/perception/obstacles"][-1].detections
            assert math.dist((d.bbox.center.position.x, d.bbox.center.position.y), (3.0, 0.5)) < 0.2
            assert d.results[0].hypothesis.class_id == "obstacle"
            ids.append(d.id)
    assert len(set(ids)) == 1


# ---------------------------------------------------------------- half a picture, and things right at the bumper
@pytest.mark.parametrize("scan", [
    [2.0] * 30, [2.0] * 140, [2.0] * 118 + [math.nan] * 83 + [2.0] * 118, [2.0] * 118 + [0.0] * 83 + [2.0] * 118,
    [2.0] * 155 + [math.nan] * 9 + [2.0] * 155], ids=["only the right", "half", "nothing ahead", "zeros ahead", "tape ahead"])
def test_a_scan_that_misses_part_of_the_view_is_no_scan_however_many_points_it_has(cart, scan):
    assert cart.run(5, v=0.55) == (0.55, 0.0)
    assert cart.run(1, v=0.55, scan=scan) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "no-data:2d-lidar"


@pytest.mark.parametrize("angles", [(math.nan, 0.01), (-2.0, math.nan), (-2.0, math.inf), (-2.0, 0.0)])
def test_a_scan_without_usable_angles_is_no_scan(cart, angles):
    cart.run(5, v=0.55)
    cart.sensors["scan"] = None
    for _ in range(12):
        cart.w.publish("/scan", Msg(ranges=[9.0] * 319, angle_min=angles[0], angle_increment=angles[1], header=cart.header("scan")))
        cart.run(DT, v=0.55)
    assert cart.told() == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "no-data:2d-lidar"


@pytest.mark.parametrize("r", [0.03, 0.06])
@pytest.mark.parametrize("nose", [0.13, 0.2565])
def test_a_leg_against_the_bumper_stops_the_cart_and_leaves_reverse(cart, nose, r):
    cart.w.params["safety_monitor"].update(front_x=nose, body_x_max=nose)
    cart.run(5, v=0.0)
    assert cart.run(3, v=0.55, scan=poles((nose + r, 0.0), r=r)) == (0.0, 0.0)
    assert cart.last("/perception/safety").split()[0] == "obstacle"
    assert cart.run(1, v=-0.3) == (-0.3, 0.0)


def test_a_hand_on_the_lidar_stops_the_cart_beside_walls_too(cart):
    cart.w.params["safety_monitor"].update(front_x=0.2565, body_x_max=0.2565)
    assert cart.run(5, v=0.55) == (0.55, 0.0)
    assert cart.run(0.2, v=0.55, scan=[9.0] * 120 + [0.06] * 80 + [9.0] * 119) == (0.0, 0.0)
