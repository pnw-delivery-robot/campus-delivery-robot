"""Drives a made-up cart with the real stop programs: curb_detector, front_clearance and safety_monitor, run without ROS. SIMULATION ONLY.

The programs come from any copy of the repository (`code`), so two versions meet the same walk, the same noise and the same people. They run on
the fake ROS classes of cart_perception/test/test_silence.py; the parameters are the ones perception.launch.py gives them.
"""
from __future__ import annotations

import heapq
import math
import sys
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pytest
import yaml
from truth import Truth
from world import Noise, Scene, World

HERE = Path(__file__).resolve().parent
DT, PARTS, CLOUD_EVERY = .05, 4, 1 / 5.55              # s; pieces of one turn of the L2, each taken from where the cart then stands; s a turn


@dataclass
class Motion:
    """The cart's body. decel: what it really brakes; delay: s from the monitor's word to the wheels"""
    speed: float = .55
    accel: float = .8
    decel: float = 1.5
    delay: float = .10
    wander: float = .06                                # rad/s, how much the steering plays to and fro
    odom: bool = True
    odom_scale: float = 1.0
    turn: float = 0.0                                  # rad/s asked for all the time, for a drive in a curve


@dataclass
class Stop:
    t: float
    x: float
    why: str                                           # the first word of /perception/safety
    by: str                                            # 2d, 3d, curb-left, curb-right, odom...
    kind: str                                          # what the 3D check called it (thing, step); what the curb sensor sent (lost, late, slope)
    real: str = ""                                     # what is really there; empty: nothing, a false stop
    clear: float = math.inf                            # true free metres ahead in the lane that the monitor keeps


@dataclass
class Result:
    metres: float = 0.0
    seconds: float = 0.0
    standing: float = 0.0                              # s that the cart stood
    stops: list[Stop] = field(default_factory=list)
    smallest: float = math.inf                         # least air between the cart and anything, while it moved by itself
    dropped: float = 0.0                               # how far a wheel went down over an edge
    held: float = 0.0                                  # s that it had stood without a break when the drive ended
    first: float = math.inf                            # when it stopped first, s
    hit_at: float = -1.0                               # the cart's speed when it touched something; -1: it did not


def load(code: Path, names: tuple[str, ...]):
    """The stop programs of one copy of the repository on fake ROS classes -> (their world, the modules by name)"""
    for name in [m for m in sys.modules if m.split(".")[0] in ("cart_perception", "test_silence")]:
        del sys.modules[name]
    for folder in (HERE.parents[1] / "cart_perception" / "test", code / "cart_perception"):
        sys.path[:] = [str(folder), *[p for p in sys.path if p != str(folder)]]
    import test_silence                                # noqa: PLC0415 - which cart_perception it imports is chosen just above
    world = test_silence.World()
    with pytest.MonkeyPatch.context() as patch:
        nodes = test_silence.fake_ros(patch, world, names)
    assert Path(nodes["safety_monitor"].core.__file__).is_relative_to(code)
    return test_silence, world, nodes


def node_params(params: dict) -> dict:
    """What perception.launch.py gives each program"""
    s, f, body = params["sensors"], params["footprint"], params["body"]
    outline = {"body_x_min": f["x_min"], "body_x_max": f["x_max"], "body_half_width": f["half_width"], "front_x": f["x_max"], "half_width": f["half_width"]}
    top = max(body["mast"]["z_max"] + .025, s["lidar3d"]["pose"][2] + .05) + .05
    tof = s["tof"]
    return {"safety_monitor": {**outline, "lidar_x": s["lidar"]["pose"][0], "lidar_y": 0.0, "lidar_yaw": 0.0, "open_arc": math.radians(s["lidar"]["fov_deg"]),
                               "require_3d": True},
            "front_clearance": {**outline, "mount": [float(q) for q in s["lidar3d"]["pose"]], "top": top, "underside": body["frame"]["z_min"]},
            "curb_detector": {"tof_z": tof["poses"][0][2], "tof_pitch": tof["poses"][0][4], "zone_half": math.radians(tof["zone_fov_deg"] / 2),
                              "zone_offset": math.radians(tof["zone_offset_deg"])}}


class Rig:
    def __init__(self, code: Path, params: dict, scene: Scene, noise: Noise, motion: Motion, seed: int, extra: dict | None = None):
        self.ts, self.w, self.nodes = load(code, ("curb_detector", "front_clearance", "safety_monitor"))
        self.w.params = node_params(params)
        for name, values in (extra or {}).items():
            self.w.params[name].update(values)
        self.world, self.noise, self.m = World(params, scene, noise, seed), noise, motion
        f = params["footprint"]
        self.truth = Truth(self.world, (f["x_min"], f["x_max"], f["half_width"]), self.w.params["front_clearance"]["top"])
        self.g = np.random.default_rng([seed, 78])
        self.x = self.y = self.yaw = self.v = self.turning = 0.0
        self.odom, self.sway, self.t, self.parts, self.turned = [0.0, 0.0, 0.0], 0.0, 0.0, [], 0
        self.mail: list = []                           # (when it arrives, a number, topic, message)
        self.told: list = []                           # (when, speed, yaw rate) as the monitor sent them
        half, back = params["drivetrain"]["track_width"] / 2, params["caster"]["pin_x"] - params["caster"]["trail"]
        self.wheels = [(0.0, half), (0.0, -half), (back, params["caster"]["pin_y"]), (back, -params["caster"]["pin_y"])]
        self.out, self.was, self.stood = Result(), False, 0.0
        self.curb = {"left": deque(maxlen=5), "right": deque(maxlen=5)}      # what the last readings were
        self.nodes["curb_detector"].CurbDetector()
        self.nodes["front_clearance"].FrontClearance()
        self.monitor = self.nodes["safety_monitor"].SafetyMonitor()

    # ---- messages
    def _send(self, topic: str, taken: float, **fields) -> None:
        late = (self.noise.late if topic in ("/scan", "/lidar3d/points") else self.noise.curb_late) + self.g.exponential(self.noise.jitter)
        t = self.w.ros_t - (self.t - taken)
        fields["header"] = self.ts.Msg(stamp=self.ts.Msg(sec=int(t), nanosec=int(t % 1 * 1e9)))
        heapq.heappush(self.mail, (taken + late, len(self.mail) + self.g.random(), topic, self.ts.Msg(**fields)))

    def _sense(self, tick: int, v: float, w: float) -> None:
        world, msg = self.world, self.ts.Msg
        if tick % 2 == 0:
            self._send("/scan", self.t, ranges=[float(r) for r in world.c1()], angle_min=-math.pi, angle_increment=math.radians(.72), range_min=.05, range_max=12.0)
        for side, ranges in zip(("left", "right"), world.tof()):
            self._send(f"/tof/{side}", self.t, ranges=ranges, angle_min=0.0, angle_increment=0.0)
        while self.t >= self.turned * CLOUD_EVERY / PARTS:
            self.parts.append(world.l2(PARTS))
            self.turned += 1
            if len(self.parts) == PARTS:
                cloud, self.parts = np.concatenate(self.parts), []
                self._send("/lidar3d/points", self.t, data=cloud.tobytes(), fields=[msg(name=n, offset=4 * k) for k, n in enumerate("xyz")],
                           point_step=12, width=len(cloud), height=1)
        if self.m.odom:
            o = self.odom
            d = v * self.m.odom_scale * DT
            o[0], o[1], o[2] = o[0] + d * math.cos(o[2]), o[1] + d * math.sin(o[2]), o[2] + w * DT + math.radians(.04) * DT * self.g.normal()
            q = msg(x=0.0, y=0.0, z=math.sin(o[2] / 2), w=math.cos(o[2] / 2))
            self._send("/odom", self.t, pose=msg(pose=msg(position=msg(x=o[0], y=o[1]), orientation=q)),
                       twist=msg(twist=msg(linear=msg(x=v * self.m.odom_scale), angular=msg(z=w))))

    # ---- one tick
    def _drive(self) -> tuple[float, float]:
        """The motors do what the monitor said `delay` ago"""
        want_v, want_w = 0.0, 0.0
        for at, v, w in reversed(self.told):
            if at <= self.t - self.m.delay:
                want_v, want_w = v, w
                break
        self.v += max(-self.m.decel * DT, min(self.m.accel * DT, want_v - self.v))
        self.turning += max(-2.0 * DT, min(2.0 * DT, want_w - self.turning))
        self.x, self.y = self.x + self.v * DT * math.cos(self.yaw), self.y + self.v * DT * math.sin(self.yaw)
        self.yaw += self.turning * DT
        return self.v, self.turning

    def _steer(self) -> float:
        """Along the line y = 0, or for ever round in a curve"""
        if self.m.turn:
            return self.m.turn
        self.sway += -self.sway * DT / 1.0 + self.m.wander * math.sqrt(2 * DT / 1.0) * self.g.normal()
        return max(-.4, min(.4, -.6 * self.y - 1.2 * self.yaw + self.sway))

    def _note(self) -> None:
        last = lambda topic: self.w.sent[topic][-1].data if topic in self.w.sent else ""  # noqa: E731 - one short line, used twice below
        status, stopped = last("/perception/safety"), bool(last("/perception/stop"))
        if stopped and not self.was and status:
            why = status.split()[0]
            by = next((q[3:] for q in status.split() if q.startswith("by=")), "-")
            kind = last("/perception/front_3d").split()[0] if by == "3d" and why == "obstacle" else ""
            if why == "drop-off":
                sides = [s for s in ("left", "right") if self.monitor.drop[s]]
                by, words = "curb sensor", [q for s in sides for q in list(self.curb[s])[-3:]]
                kind = next((q for q in ("late", "lost") if q in words), "slope")
            self.out.stops.append(Stop(round(self.t, 2), round(self.x, 2), why, by, kind, *self._really(why)))
        self.was = stopped
        if self.v < .01:
            self.out.standing, self.stood = self.out.standing + DT, self.stood + DT
            self.out.first = min(self.out.first, self.t)
        else:
            self.stood = 0.0

    def _really(self, why: str) -> tuple[str, float]:
        """What there is to stop for, looked at now and as long ago as the data may be old: a person in front is never a false stop"""
        g = self.monitor.get_parameter
        speed = self.m.speed
        reach = speed * speed / (2 * g("decel").value) + speed * g("react").value + g("buffer").value + .10
        reach = max(reach, .90)
        found, nearest = "", math.inf
        for ago in (0.0, .1, .2, .3, .4, .5):
            t, cart = max(0.0, self.world.t - ago), (self.x - self.v * ago * math.cos(self.yaw), self.y, self.yaw)
            free, name = self.truth.in_front(cart, t, g("margin").value + .02)
            nearest = min(nearest, free)
            if free <= reach:
                found = name
            elif not found and self.truth.meets(cart, self.v, self.turning, t, g("look_ahead").value + .2, g("side_margin").value + .03):
                found = "walks in"
            elif not found and self.truth.edge_ahead(cart, 1.2, .05) < math.inf:
                found = "edge"
        if not found and why.startswith("no-data"):
            found = ""
        return found, round(nearest, 2)

    def _deliver(self) -> None:
        """Every message whose time has come"""
        while self.mail and self.mail[0][0] <= self.t + 1e-9:
            _, _, topic, message = heapq.heappop(self.mail)
            if topic.startswith("/tof/"):
                lost = "lost" if math.inf in message.ranges else "slope"
                self.curb[topic[5:]].append("late" if self.w.ros_t - message.header.stamp.sec - message.header.stamp.nanosec * 1e-9 > .3 else lost)
            self.w.publish(topic, message)

    def _measure_air(self, v: float, w: float) -> None:
        if v > .02 or abs(w) > .05:
            air = self.truth.gap((self.x, self.y, self.yaw), self.world.t)
            self.out.smallest = min(self.out.smallest, air)
            if air <= .005 and v > .05:
                self.out.hit_at = max(self.out.hit_at, round(v, 2))

    def run(self, metres: float, seconds: float, started: float = 3.5) -> Result:
        """Until the bumper has gone so many metres or so many seconds are over. The first `started` seconds the cart stands and its sensors warm up."""
        tick = 0
        while self.t < seconds + started and self.x < metres:
            self.w.t, self.w.ros_t, self.t = self.w.t + DT, self.w.ros_t + DT, self.t + DT
            v, w = self._drive()
            self.world.stand(self.x, self.y, self.yaw, v, self.t - started if self.t > started else 0.0)
            for q in self.world.scene.things:
                if q.when_x is not None and q.starts == math.inf and self.x >= q.when_x:
                    q.starts = self.world.t
            self._sense(tick, v, w)
            self._deliver()
            go = self.t > started
            if not go:
                self.was = "/perception/stop" in self.w.sent and self.w.sent["/perception/stop"][-1].data
            self.w.publish("/cmd_vel_in", self.ts.Twist(self.m.speed if go else 0.0, self._steer() if go else 0.0))
            for _, timer in self.w.timers:
                timer()
            cmd = self.w.sent["/cmd_vel"][-1]
            self.told.append((self.t, cmd.linear.x, cmd.angular.z))
            del self.told[:-40]
            for topic, sent in self.w.sent.items():
                if len(sent) > 50 and topic != "/perception/front_3d":
                    del sent[:-5]
            if go:
                self._note()
                self._measure_air(v, w)
                self.out.dropped = min(self.out.dropped, self.truth.wheel_over((self.x, self.y, self.yaw), self.wheels))
            tick += 1
        self.out.metres, self.out.seconds, self.out.held = self.x, self.t - started, self.stood
        return self.out


def read_params(path: Path) -> dict:
    return yaml.safe_load(path.read_text())
