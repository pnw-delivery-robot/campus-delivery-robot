"""The made-up cart, pad and Linux that test_hand.py, test_one_pad.py and test_doors.py drive by hand. No tests in here.

The chain: a person's thumbs -> a pad -> its radio link or cable -> the kernel's idea of the pad -> a model of
joy_node -> the real hand_drive node -> a model of twist_mux that reads the real twist_mux.yaml -> the real safety
monitor -> a cart that brakes. The models follow the source of joy_node and twist_mux (docs/drive-by-hand.md says
where). SIMULATION ONLY: no real pad, radio, kernel or ROS 2 here, and the cart's braking is a number from params.
"""
import math
import os
import random
import tempfile
from pathlib import Path
from typing import Any

import yaml

from cart_perception import hand, pads
from test_silence import Cart, Msg, Twist, World, fake_ros

REPO = Path(__file__).resolve().parents[2]
CONFIG = REPO / "cart_bringup" / "config"
SEEDS = int(os.environ.get("HAND_SEEDS", "8"))  # random runs of 400 events each; 40 passed on 25 Dec 2026 (2 minutes)
SUB = 0.01                                      # the pad, the link and the cart move in 10 ms steps
DRIVETRAIN = yaml.safe_load((REPO / "params" / "cart.yaml").read_text())["drivetrain"]
BRAKE, AUTO = DRIVETRAIN["max_decel"], DRIVETRAIN["service_speed"]
SPEED = hand.speeds(DRIVETRAIN)                 # as control.launch.py gives them to hand_drive
WALK, FULL, INCH, CREEP = (SPEED[f"{name}_speed"] for name in ("walk", "full", "inch", "creep"))
CLEAR = "clear clear_m=5.00 by=-"               # what the safety monitor says when every sensor is heard


# ================================================================ the rules alone (hand.HandDrive)
def pad_msg(enable=0, full=0, inch=0, resume=0, x=0.0, y=0.0, wobble=0.0, creep=0):
    axes = [x, y, 0.0, wobble, 0.0, 0.0, 0.0, 0.0]
    buttons = [inch, 0, creep, 0, enable, full, 0, resume, 0, 0, 0]
    return axes, buttons


class Driver:
    """Feeds a HandDrive at 20 Hz like joy_node does, with a thumb that never holds perfectly still."""

    def __init__(self, **pad):
        self.d, self.t, self.n = hand.HandDrive(hand.Pad(**{**SPEED, "creep_button": 2, **pad})), 100.0, 0
        self.d.safety(CLEAR, self.t)

    def run(self, seconds, alive=True, still=False, age=0.0, safety=CLEAR, **held):
        out = None
        for _ in range(round(seconds / 0.05)):
            self.t += 0.05
            self.n += 1
            if safety:
                self.d.safety(safety, self.t)
            if alive:
                self.d.joy(*pad_msg(wobble=0.0 if still else 0.001 * (self.n % 7), **held), age, self.t)
            out = self.d.tick(self.t)
        return out


# ================================================================ the whole chain
class Thumbs:
    """What the person does. A real thumb shakes a little; a stick pressed against its end stop reads constant."""

    def __init__(self, rng, bits=16):
        self.rng, self.steps = rng, 2 ** (bits - 1) - 1
        self.held = dict(enable=0, full=0, inch=0, resume=0, x=0.0, y=0.0, creep=0)

    def read(self):
        def stick(v):
            if abs(v) < 1.0 and v:
                v += self.rng.gauss(0.0, 0.004)
            return round(max(-1.0, min(1.0, v)) * self.steps) / self.steps
        return (stick(self.held["x"]), stick(self.held["y"]), self.held["enable"], self.held["full"], self.held["inch"],
                self.held["resume"], self.held["creep"])

    @property
    def let_go(self):
        h = self.held
        return not (h["enable"] or h["full"] or h["inch"] or h["creep"] or h["x"] or h["y"])


class PadAndJoyNode:
    """The pad, its link, the kernel and joy_node (ros-drivers/joystick_drivers, branch ros2, joy/src/joy.cpp).

    The kernel keeps the last report while the link is down. joy_node publishes on a change and repeats the last state
    every 50 ms for as long as the device exists; its stamp is the time of sending, not of the report. The device goes
    away `give_up` seconds after the link died (the radio's supervision timeout; at once for a pulled cable) and
    comes back with the link."""

    def __init__(self, world, thumbs, give_up=20.0, delay=0.0, deadzone=0.1):
        self.w, self.thumbs, self.give_up, self.delay, self.dz = world, thumbs, give_up, delay, deadzone
        self.link, self.down_at, self.present = True, None, True
        self.kernel = thumbs.read()
        self.sent, self.sent_at, self.queue = None, -math.inf, []
        self.real_change_at = world.t          # the last time a report from the pad changed the kernel's state
        self.let_go_seen_at = world.t          # the last time such a report showed everything let go

    def without_dead_zone(self, v):
        return 0.0 if abs(v) <= self.dz else (v - math.copysign(self.dz, v)) / (1 - self.dz)

    def set_link(self, up):
        if up and not self.link:
            self.present = True
        if not up and self.link:
            self.down_at = self.w.t
        self.link = up

    def step(self):
        w = self.w
        if self.link:
            now = self.thumbs.read()
            if now != self.kernel:
                self.kernel, self.real_change_at = now, w.t
            if self.thumbs.let_go:
                self.let_go_seen_at = w.t
        elif w.t - self.down_at >= self.give_up:
            self.present = False
        if self.present and (self.kernel != self.sent or w.t - self.sent_at >= 0.05 - 1e-9):
            x, y, enable, full, inch, resume, creep = self.kernel
            axes, buttons = pad_msg(enable, full, inch, resume, self.without_dead_zone(x), self.without_dead_zone(y), creep=creep)
            t = w.ros_t
            m = Msg(axes=axes, buttons=buttons, header=Msg(stamp=Msg(sec=int(t), nanosec=int(t % 1 * 1e9))))
            self.queue.append((w.t + self.delay, m))
            self.sent, self.sent_at = self.kernel, w.t
        while self.queue and self.queue[0][0] <= w.t + 1e-9:
            w.publish("/joy", self.queue.pop(0)[1])


class Mux:
    """twist_mux (ros-teleop/twist_mux, topic_handle.hpp): a command goes out when it arrives and no fresher source
    of higher priority exists; sources below the highest lock that is true OR SILENT are shut out."""

    def __init__(self, world, config):
        self.w, self.stamp, self.lock = world, {}, {}
        self.topics, self.locks = config["topics"], config.get("locks", {})
        for name, h in self.topics.items():
            world.subs.setdefault("/" + h["topic"], []).append(lambda m, n=name: self._twist(n, m))
        for name, h in self.locks.items():
            world.subs.setdefault("/" + h["topic"], []).append(lambda m, n=name: self._lock(n, m))

    def _expired(self, name, h):
        return h["timeout"] > 0 and self.w.ros_t - self.stamp.get(name, 0.0) > h["timeout"]

    def _lock(self, name, m):
        self.stamp[name], self.lock[name] = self.w.ros_t, m.data

    def _twist(self, name, m):
        self.stamp[name] = self.w.ros_t
        locked = max((h["priority"] for n, h in self.locks.items() if self._expired(n, h) or self.lock.get(n)), default=0)
        live = {n: h["priority"] for n, h in self.topics.items() if not self._expired(n, h) and h["priority"] >= locked}
        if live and max(live, key=lambda n: live[n]) == name:
            self.w.source = name
            self.w.publish("/cmd_vel_in", m)


class StockTeleop:
    """teleop_twist_joy as it was configured before (ros2/teleop_twist_joy, joyCallback): for comparison only."""

    def __init__(self, world):
        self.w, self.sent_disable = world, False
        world.subs.setdefault("/joy", []).append(self._joy)

    def _joy(self, m):
        b = m.buttons
        if len(b) > 5 and (b[5] or b[4]):
            v, w = (0.85, 1.2) if b[5] else (0.4, 0.8)
            self.w.publish("/cmd_vel_joy", Twist(m.axes[1] * v, m.axes[0] * w))
            self.sent_disable = False
        elif not self.sent_disable:
            self.w.publish("/cmd_vel_joy", Twist())
            self.sent_disable = True


class Rig(World):
    pad: Any                                    # the parts, put in by make_rig
    cart: Any
    linux: Any
    folder: Any
    key: Any
    later: Any

    def __init__(self, seed=0, brake=BRAKE):
        super().__init__()
        self.rng = random.Random(seed)
        self.thumbs = Thumbs(self.rng)
        self.pad = None
        self.auto = None                        # the speed autonomy asks for, 20 times a second; None: silent
        self.key = None                         # the same for the keyboard
        self.brake, self.speed, self.dist, self.source = brake, 0.0, 0.0, None
        self.hand_cbs = []                      # hand_drive's callbacks, to be able to kill it
        self.trace = []                         # (t, hand's command, speed) every 10 ms
        self.modes = []                         # (t, first word of /drive/mode) at every change
        self.later = None                       # (sub-step, what to do) inside the next 50 ms step

    def publish(self, topic, m):
        if topic == "/drive/mode" and (not self.modes or self.modes[-1][1] != m.data.split()[0]):
            self.modes.append((self.t, m.data.split()[0]))
        super().publish(topic, m)

    def step(self):
        for i in range(round(0.05 / SUB)):
            self.t += SUB
            self.ros_t += SUB if self.ros_runs else 0.0
            if self.later and self.later[0] == i:
                self.later[1]()
                self.later = None
            if self.pad:
                self.pad.step()
            told = self.sent.get("/cmd_vel", [None])[-1]
            want = told.linear.x if told else 0.0
            rate = 1.0 if want > self.speed else self.brake
            self.speed += max(-rate * SUB, min(rate * SUB, want - self.speed))
            self.dist += self.speed * SUB
            joy = self.sent.get("/cmd_vel_joy", [None])[-1]
            self.trace.append((self.t, joy.linear.x if joy else 0.0, self.speed))
        if self.auto is not None:
            self.publish("/cmd_vel_auto", Twist(self.auto))
        if self.key is not None:
            self.publish("/cmd_vel_key", Twist(self.key))
        for _, cb in self.timers:
            cb()

    def kill_hand_drive(self):
        self.timers = [(s, cb) for s, cb in self.timers if cb not in self.hand_cbs]
        for cbs in self.subs.values():
            cbs[:] = [cb for cb in cbs if cb not in self.hand_cbs]


PADS = {"mine": ("Test Pad", "0005:1234:0001", "aa:bb:cc:00:00:01"), "twin": ("Test Pad", "0005:1234:0001", "aa:bb:cc:00:00:02"),
        "other": ("Some Other Pad", "0003:045e:028e", "")}


class Linux:
    """A made-up /sys and /proc: which pads are here and which one joy_node has open."""

    def __init__(self, root):
        self.root, self.here = Path(root), {}
        (self.root / "proc/77/fd").mkdir(parents=True)
        (self.root / "proc/77/comm").write_text("joy_node\n")
        (self.root / "proc/12").mkdir()
        (self.root / "proc/12/comm").write_text("bash\n")
        (self.root / "proc/version").write_text("made up\n")

    def plug(self, which, name=None, keys=range(0x130, 0x13F), axes=(0, 1, 2, 3, 4, 5, 16, 17)):
        """Returns the event name."""
        n = 3 + len(self.here)
        title, id, uniq = PADS[which]
        d = self.root / f"sys/class/input/event{n}/device"
        for sub in ("id", "capabilities"):
            (d / sub).mkdir(parents=True)
        for file, text in (("name", name or title), ("uniq", uniq), *zip(("id/bustype", "id/vendor", "id/product"), id.split(":")),
                           ("capabilities/key", self.words(keys)), ("capabilities/abs", self.words(axes))):
            (d / file).write_text(text + "\n")
        self.here[which] = f"event{n}"
        return f"event{n}"

    @staticmethod
    def words(codes):
        n, out = sum(1 << c for c in codes), []
        while n or not out:
            out.insert(0, f"{n & (1 << pads.WORD) - 1:x}")
            n >>= pads.WORD
        return " ".join(out)

    def open(self, *which):
        for old in (self.root / "proc/77/fd").iterdir():
            old.unlink()
        for i, name in enumerate(which):
            (self.root / f"proc/77/fd/{i + 3}").symlink_to(f"/dev/input/{self.here[name]}")


def make_rig(monkeypatch, seed=0, stock=False, usb=False, setting=None, **pad):
    w = Rig(seed)
    folder = tempfile.TemporaryDirectory()
    monkeypatch.setattr(w, "folder", folder, raising=False)     # goes away with the rig
    w.linux = Linux(folder.name)
    w.linux.plug("mine")
    w.linux.open("mine")
    nodes = fake_ros(monkeypatch, w, ("curb_detector", "front_clearance", "safety_monitor", "hand_drive"))
    cart = Cart(w, nodes)
    w.params["hand_drive"] = dict(yaml.safe_load((CONFIG / "gamepad.yaml").read_text())["hand_drive"]["ros__parameters"],
                                  **SPEED, creep_button=2, pad_link="usb" if usb else "bluetooth", input_root=folder.name)
    w.params["hand_drive"].update(dict(pad_name="Test Pad", pad_checked=True) if setting is None else setting)
    mux = yaml.safe_load((CONFIG / "twist_mux.yaml").read_text())["twist_mux"]["ros__parameters"]
    if stock:
        mux.pop("locks")
        StockTeleop(w)
    else:
        before = [cb for cbs in w.subs.values() for cb in cbs] + [cb for _, cb in w.timers]
        nodes["hand_drive"].HandDriveNode()
        w.hand_cbs = [cb for cb in [c for cbs in w.subs.values() for c in cbs] + [c for _, c in w.timers] if cb not in before]
    Mux(w, mux)
    w.pad = PadAndJoyNode(w, w.thumbs, **pad)
    w.cart = cart
    cart.run(2.0)                               # the sensors come up, the monitor's start-up hold ends
    return w


def hold(w, seconds, **held):
    w.thumbs.held.update(held)
    w.cart.run(seconds)
    return w.cart.told()


def let_go(w, seconds=0.5):
    return hold(w, seconds, enable=0, full=0, inch=0, resume=0, creep=0, x=0.0, y=0.0)


def mode(w):
    return w.sent["/drive/mode"][-1].data.split()[0]


def stop_after(w, phase=0, limit=30.0):
    """Cut the link `phase` hundredths of a second into the 50 ms cycle and run until the cart stands. Returns (seconds
    until the hand's command was zero, seconds until the cart stood, metres driven), all counted from the cut."""
    n0 = len(w.trace)
    w.later = (phase, lambda: w.pad.set_link(False))
    w.cart.run(0.05)
    t0 = w.pad.down_at
    while w.speed > 0 and w.t - t0 < limit:
        w.cart.run(0.05)
    after = [(t, cmd, v) for t, cmd, v in w.trace[n0:] if t > t0 + 1e-9]
    zero_at = next((t for t, cmd, _ in after if cmd == 0.0), math.inf)
    stood_at = next((t for t, _, v in after if v == 0.0), math.inf)
    return round(zero_at - t0, 2), round(stood_at - t0, 2), round(sum(v for _, _, v in after) * SUB, 2)


SPEEDS = {"inch": dict(inch=1), "walk": dict(enable=1), "full": dict(enable=1, full=1)}
