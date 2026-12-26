"""Driving by hand, without ROS and without a pad: the rules alone, then the whole chain.

The chain: a person's thumbs -> a pad -> its radio link or cable -> the kernel's idea of the pad -> a model of
joy_node -> the real hand_drive node -> a model of twist_mux that reads the real twist_mux.yaml -> the real safety
monitor -> a cart that brakes. The models follow the source of joy_node and twist_mux (docs/drive-by-hand.md says
where). SIMULATION ONLY: no real pad, radio, kernel or ROS 2 here, and the cart's braking is a number from params.
"""
import math
import os
import random
import shutil
import tempfile
from pathlib import Path

import numpy as np
import pytest
import yaml

from cart_perception import hand, pads, sweep3d
from test_silence import EDGE, FLAT, GROUND, PARAMS, Cart, Msg, Twist, World, fake_ros

REPO = Path(__file__).resolve().parents[2]
CONFIG = REPO / "cart_bringup" / "config"
SEEDS = int(os.environ.get("HAND_SEEDS", 8))    # random runs of 400 events each; 40 passed on 25 Dec 2026 (2 minutes)
SUB = 0.01                                      # the pad, the link and the cart move in 10 ms steps
DRIVETRAIN = yaml.safe_load((REPO / "params" / "cart.yaml").read_text())["drivetrain"]
BRAKE, AUTO = DRIVETRAIN["max_decel"], DRIVETRAIN["service_speed"]
SPEED = hand.speeds(DRIVETRAIN)                 # as control.launch.py gives them to hand_drive
WALK, FULL, INCH = SPEED["walk_speed"], SPEED["full_speed"], SPEED["inch_speed"]
CLEAR = "clear clear_m=5.00 by=-"               # what the safety monitor says when every sensor is heard


# ================================================================ the rules alone (hand.HandDrive)
def pad_msg(enable=0, full=0, inch=0, resume=0, x=0.0, y=0.0, wobble=0.0):
    axes = [x, y, 0.0, wobble, 0.0, 0.0, 0.0, 0.0]
    buttons = [inch, 0, 0, 0, enable, full, 0, resume, 0, 0, 0]
    return axes, buttons


class Driver:
    """Feeds a HandDrive at 20 Hz like joy_node does, with a thumb that never holds perfectly still."""

    def __init__(self, **pad):
        self.d, self.t, self.n = hand.HandDrive(hand.Pad(**{**SPEED, **pad})), 100.0, 0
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


def test_it_starts_held_and_a_stick_without_the_dead_man_moves_nothing():
    d = Driver()
    assert d.run(1, y=1.0) == (None, True, False)
    assert d.d.state == "hold" and d.d.reason == "start"


def test_a_pad_switched_on_with_the_dead_man_already_held_does_not_drive():
    d = Driver()
    assert d.run(2, enable=1, y=1.0)[0] is None
    d.run(0.4)                                              # let go of everything
    assert d.run(0.5, enable=1, y=1.0) == ((WALK, 0.0), True, False)


def test_the_three_speeds_and_that_inch_wins():
    d = Driver()
    d.run(0.4)
    assert d.run(0.5, enable=1, y=1.0, x=0.5) == ((WALK, 0.4), True, False)
    assert d.run(0.5, enable=1, full=1, y=1.0)[0] == (FULL, 0.0)
    assert d.run(0.5, inch=1, y=1.0, x=-1.0) == ((INCH, -0.4), True, True)
    assert d.run(0.5, inch=1, enable=1, full=1, y=1.0) == ((INCH, 0.0), True, True)
    d.run(0.4)
    assert d.run(0.5, full=1, y=1.0)[0] is None             # the full-speed button alone is no dead-man


def test_letting_go_stops_and_holds_and_autonomy_needs_a_resume():
    d = Driver()
    d.run(0.4)
    d.d.resume(d.t)
    assert d.run(0.5) == (None, False, False)               # autonomy may drive
    assert d.run(0.5, enable=1, y=1.0) == ((WALK, 0.0), True, False)     # pressing the dead-man always wins
    assert d.run(0.3) == ((0.0, 0.0), True, False)          # zeros at first, so the stop does not wait for a timeout
    assert d.run(1.0) == (None, True, False)                # then quiet, and autonomy stays locked out
    assert d.d.reason == "released"
    assert d.run(0.1, resume=1) == (None, False, False)     # the pad's resume button
    assert d.d.state == "auto"


def test_resume_is_refused_while_the_dead_man_is_held():
    d = Driver()
    d.run(0.4)
    d.run(0.5, enable=1)
    assert d.d.resume(d.t) is False
    assert d.run(0.2, enable=1, resume=1)[1] is True
    assert d.d.state == "hand"


@pytest.mark.parametrize("held", [dict(enable=1, y=1.0), dict(enable=1, full=1, y=1.0), dict(inch=1, x=1.0)])
def test_a_pad_that_goes_quiet_stops_and_coming_back_held_does_not_resume(held):
    d = Driver()
    d.run(0.4)
    d.d.resume(d.t)
    assert d.run(1, **held)[0] != (0.0, 0.0)
    out = d.run(0.25, alive=False, **held)                  # joy_node silent: the pad was removed
    assert out == ((0.0, 0.0), True, False) and d.d.reason == "pad-lost"
    assert d.run(5, alive=False)[:2] == (None, True)        # autonomy does not get the cart
    assert d.run(3, **held)[0] is None                      # back, stick still held: nothing
    d.run(0.4)
    assert d.run(0.5, **held)[0] != (0.0, 0.0)              # let go, press again: drives


def test_a_frozen_pad_stops_within_the_still_timeout_and_needs_a_release():
    d = Driver()
    d.run(0.4)
    d.run(1, enable=1, y=0.8)
    t0 = d.t
    while d.run(0.05, enable=1, y=0.8, still=True)[0] != (0.0, 0.0):    # the link died: joy_node repeats the last state
        assert d.t - t0 < 0.4
    assert d.d.reason == "pad-frozen" and d.t - t0 >= 0.3
    assert d.run(3, enable=1, y=0.8)[0] is None             # the link is back, the thumb never left
    d.run(0.4)
    assert d.run(0.5, enable=1, y=0.8)[0] == (pytest.approx(0.8 * WALK), 0.0)


def test_holding_the_dead_man_with_the_stick_at_rest_is_not_a_frozen_pad():
    d = Driver()
    d.run(0.4)
    assert d.run(5, enable=1, still=True) == ((0.0, 0.0), True, False)
    assert d.d.state == "hand"


def test_on_a_cable_a_still_stick_keeps_driving():
    d = Driver(still_timeout=0.0)
    d.run(0.4)
    assert d.run(5, enable=1, y=1.0, still=True)[0] == (WALK, 0.0)


def test_late_messages_are_thrown_away():
    d = Driver()
    d.run(0.4)
    d.run(1, enable=1, y=1.0)
    assert d.run(0.3, enable=1, y=1.0, age=0.5)[0] == (0.0, 0.0)        # as good as silent
    assert d.d.reason == "pad-lost"
    d.run(0.2, age=0.5)                                     # a late "released" arms nothing
    assert d.run(1, enable=1, y=1.0, age=0.5)[0] is None


@pytest.mark.parametrize("axes,buttons", [([], []), ([0.0] * 8, [1] * 4), ([math.nan] * 8, [1] * 11), ([1.0], [1] * 11)])
def test_a_message_that_is_not_a_whole_pad_is_ignored(axes, buttons):
    d = hand.HandDrive(hand.Pad(**SPEED))
    for t in (0.6, 0.75, 0.9, 1.0):
        d.joy(*pad_msg(), 0.0, t)
    d.joy(*pad_msg(enable=1, y=1.0), 0.0, 1.05)
    assert d.state == "hand"
    for k in range(6):
        d.joy(axes, buttons, 0.0, 1.1 + 0.05 * k)
        out = d.tick(1.1 + 0.05 * k)
    assert out[0] == (0.0, 0.0) and d.state == "hold"


def test_the_keyboard_and_the_laptop_stop_button_lock_autonomy_out():
    d = Driver()
    d.d.resume(d.t)
    d.d.key(d.t)
    assert d.run(0.1)[1] is True and d.d.reason == "keyboard"
    d.d.resume(d.t)
    d.run(0.4)
    d.run(0.5, enable=1, y=1.0)
    d.d.ask_hold(d.t)
    assert d.run(1, enable=1, y=1.0)[0] is None             # the hand must let go and press again
    assert d.d.reason == "asked"


@pytest.mark.parametrize("before", [0.0, 1.0])
@pytest.mark.parametrize("zeros", [0.05, 0.1, 0.2])
def test_the_empty_state_joy_node_starts_a_pad_with_is_not_a_person_letting_go(before, zeros):
    """joy_node sets every button to 0 when it opens a pad; the pad's first report, with the thumb still on, comes after."""
    d = Driver()
    if before:                                              # it had driven before the link was lost; else the first start
        d.run(1)
        assert d.run(before, enable=1, y=0.8)[0] != (0.0, 0.0)
        d.run(1, alive=False)
    d.run(zeros)
    assert d.run(2, enable=1, y=0.8)[0] is None
    d.run(1, alive=False)
    d.run(zeros)
    d.run(1, resume=1)                                      # a stuck resume button does not start autonomy either
    assert d.d.state == "hold"


def test_the_dead_man_of_a_pad_that_was_not_let_go_first_still_stops_autonomy():
    d = Driver()
    d.d.resume(d.t)
    assert d.run(1, enable=1, y=1.0) == (None, True, False) or d.d.cmd == (0.0, 0.0)
    assert d.d.state == "hold" and d.d.reason == "let-go-first"


@pytest.mark.parametrize("name", ["resume_button", "inch_button", "full_button"])
def test_a_negative_button_number_means_no_such_button_not_the_last_one(name):
    d = Driver(**{name: -1})
    d.run(0.5)
    axes, buttons = pad_msg(y=1.0)
    buttons[-1] = 1
    for _ in range(4):
        d.t += 0.05
        d.d.joy(axes, buttons, 0.0, d.t)
    assert d.d.state == "hold" and d.d.tick(d.t)[0] is None


def test_an_axis_beyond_its_range_asks_for_no_more_than_full_stick():
    d = Driver()
    d.run(0.5)
    assert d.run(0.5, enable=1, y=5.0, x=-9.0)[0] == (WALK, -0.8)


# ================================================================ the whole chain
class Thumbs:
    """What the person does. A real thumb shakes a little; a stick pressed against its end stop reads constant."""

    def __init__(self, rng, bits=16):
        self.rng, self.steps = rng, 2 ** (bits - 1) - 1
        self.held = dict(enable=0, full=0, inch=0, resume=0, x=0.0, y=0.0)

    def read(self):
        def stick(v):
            if abs(v) < 1.0 and v:
                v += self.rng.gauss(0.0, 0.004)
            return round(max(-1.0, min(1.0, v)) * self.steps) / self.steps
        return (stick(self.held["x"]), stick(self.held["y"]), self.held["enable"], self.held["full"], self.held["inch"],
                self.held["resume"])

    @property
    def let_go(self):
        h = self.held
        return not (h["enable"] or h["full"] or h["inch"] or h["x"] or h["y"])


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
            x, y, enable, full, inch, resume = self.kernel
            dead = lambda v: 0.0 if abs(v) <= self.dz else (v - math.copysign(self.dz, v)) / (1 - self.dz)  # noqa: E731
            axes, buttons = pad_msg(enable, full, inch, resume, dead(x), dead(y))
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
        if live and max(live, key=live.get) == name:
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
            self.ros_t += SUB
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
        for steady, cb in self.timers:
            cb()

    def kill_hand_drive(self):
        self.timers = [(s, cb) for s, cb in self.timers if cb not in self.hand_cbs]
        for cbs in self.subs.values():
            cbs[:] = [cb for cb in cbs if cb not in self.hand_cbs]


@pytest.fixture
def rig(monkeypatch):
    return make_rig(monkeypatch)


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

    def unplug(self, which):
        shutil.rmtree(self.root / "sys/class/input" / self.here.pop(which))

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
                                  **SPEED, pad_link="usb" if usb else "bluetooth", input_root=folder.name)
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
    return hold(w, seconds, enable=0, full=0, inch=0, resume=0, x=0.0, y=0.0)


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


def test_the_rig_drives_at_the_three_speeds(rig):
    let_go(rig)
    assert hold(rig, 3, enable=1, y=0.9) == (pytest.approx(WALK * 0.8 / 0.9, abs=0.01), 0.0)
    assert mode(rig) == "hand:walk"
    assert hold(rig, 3, full=1, y=0.99) == (pytest.approx(FULL * 0.89 / 0.9, abs=0.01), 0.0)
    let_go(rig)
    assert hold(rig, 2, inch=1, y=0.99) == (pytest.approx(INCH * 0.89 / 0.9, abs=0.01), 0.0)
    assert rig.sent["/perception/safety"][-1].data.split()[-2] == "inch=on"


def test_before_this_change_a_dead_bluetooth_pad_drove_on_until_the_radio_gave_up(monkeypatch):
    """The defect, reproduced with the stock chain: 20 s (the Bluetooth default) at walking pace is 8 m."""
    w = make_rig(monkeypatch, stock=True, give_up=20.0)
    hold(w, 3, enable=1, y=0.9)
    zero, stood, metres = stop_after(w)
    assert 20.0 <= stood <= 21.0 and metres > 7.0


def test_before_this_change_a_dead_pad_handed_the_cart_to_autonomy(monkeypatch):
    w = make_rig(monkeypatch, stock=True, give_up=1.0)
    w.auto = AUTO
    hold(w, 3, enable=1, y=0.0)                 # a person holds the cart still against autonomy
    assert w.cart.told() == (0.0, 0.0)
    w.pad.set_link(False)
    w.cart.run(3)
    assert w.cart.told() == (AUTO, 0.0) and w.source == "autonomy"


@pytest.mark.parametrize("speed,stick,limit_s,limit_m", [("inch", 0.9, 0.50, 0.12), ("walk", 0.9, 0.50, 0.15),
                                                         ("full", 0.9, 0.70, 0.42)])
@pytest.mark.parametrize("phase", range(5))
def test_link_lost_with_the_stick_held_stops_the_cart(monkeypatch, speed, stick, limit_s, limit_m, phase):
    """Battery dead or out of range, the radio not noticing for 20 s: the frozen-pad rule has to do it."""
    w = make_rig(monkeypatch, seed=phase, give_up=20.0)
    w.auto = AUTO
    let_go(w)
    hold(w, 3, y=stick, **SPEEDS[speed])
    zero, stood, metres = stop_after(w, phase)  # lose the link at every point of the 50 ms cycle
    assert zero <= 0.36 and stood <= limit_s and metres <= limit_m, (zero, stood, metres)
    assert mode(w) == "hold:pad-frozen"
    w.cart.run(25)                              # the radio gives up, the pad disappears: still held, autonomy shut out
    assert w.cart.told() == (0.0, 0.0) and w.speed == 0.0
    w.pad.set_link(True)
    w.cart.run(5)                               # the link is back, the thumb never left the stick
    assert w.cart.told() == (0.0, 0.0) and mode(w).startswith("hold:")
    let_go(w)
    assert hold(w, 2, y=stick, **SPEEDS[speed])[0] > 0.2


def test_a_flickering_link_never_restarts_the_cart(rig):
    let_go(rig)
    hold(rig, 2, enable=1, y=0.8)
    rig.pad.set_link(False)
    rig.cart.run(1)
    for _ in range(20):                         # up for 100 ms, down for 150 ms
        rig.pad.set_link(True)
        rig.cart.run(0.1)
        assert rig.speed == 0.0
        rig.pad.set_link(False)
        rig.cart.run(0.15)
    assert rig.cart.told() == (0.0, 0.0)


@pytest.mark.parametrize("usb", [False, True])
def test_a_pad_that_disappears_stops_the_cart_and_autonomy_does_not_take_it(monkeypatch, usb):
    """A pulled cable, a pad switched off, or a radio that does notice: joy_node goes silent."""
    w = make_rig(monkeypatch, usb=usb, give_up=0.0)
    w.auto = AUTO
    let_go(w)
    hold(w, 3, enable=1, y=1.0 if usb else 0.9)
    zero, stood, metres = stop_after(w)
    assert zero <= 0.30 and stood <= 0.50 and metres <= 0.15, (zero, stood, metres)
    assert mode(w) == "hold:pad-lost"
    w.cart.run(5)
    assert w.cart.told() == (0.0, 0.0)
    w.pad.set_link(True)
    w.cart.run(3)
    assert w.cart.told() == (0.0, 0.0)          # plugged back in with the stick held
    let_go(w)
    w.publish("/drive/resume", Msg())
    w.cart.run(2)
    assert w.cart.told() == (AUTO, 0.0) and w.source == "autonomy"


def test_over_bluetooth_a_stick_against_its_end_stop_stops_too_and_on_a_cable_it_does_not(monkeypatch):
    """The price of the frozen-pad rule, said out loud."""
    w = make_rig(monkeypatch)
    let_go(w)
    assert hold(w, 3, enable=1, y=1.0) == (0.0, 0.0) and mode(w) == "hold:pad-frozen"
    w = make_rig(monkeypatch, usb=True)
    let_go(w)
    assert hold(w, 10, enable=1, y=1.0) == (WALK, 0.0)


def test_messages_that_arrive_late_do_not_drive(monkeypatch):
    w = make_rig(monkeypatch, delay=0.4)
    let_go(w, 1)
    assert hold(w, 3, enable=1, y=0.9) == (0.0, 0.0)
    w = make_rig(monkeypatch)
    let_go(w)
    hold(w, 2, enable=1, y=0.9)
    w.pad.delay = 0.4                           # the link starts to lag
    w.cart.run(1.5)
    assert w.cart.told() == (0.0, 0.0) and w.speed == 0.0
    w.pad.delay = 0.0
    w.cart.run(2)
    assert w.cart.told() == (0.0, 0.0)          # and catching up restarts nothing


def test_hand_over_between_autonomy_and_a_person(rig):
    rig.auto = AUTO
    rig.cart.run(2)
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:start"      # autonomy never starts by itself
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    assert rig.cart.told() == (AUTO, 0.0) and mode(rig) == "auto"
    let_go(rig)
    assert hold(rig, 2, enable=1, y=0.0) == (0.0, 0.0) and rig.source == "gamepad"   # the dead-man alone takes it
    assert hold(rig, 2, y=-0.5)[0] < 0
    let_go(rig, 3)
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:released"   # and letting go does not give it back
    hold(rig, 0.5, enable=1)
    rig.publish("/drive/resume", Msg())
    rig.cart.run(1)
    assert mode(rig) == "hand:walk"                                         # refused while the dead-man is held
    let_go(rig)
    hold(rig, 0.2, resume=1)
    rig.cart.run(2)
    assert rig.cart.told() == (AUTO, 0.0) and mode(rig) == "auto"


def test_the_keyboard_takes_the_cart_and_autonomy_waits_for_a_resume(rig):
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    rig.key = 0.5
    rig.cart.run(2)
    assert rig.cart.told() == (0.5, 0.0) and rig.source == "keyboard"
    rig.key = None
    rig.cart.run(3)
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:keyboard"
    let_go(rig)
    assert hold(rig, 2, enable=1, y=0.9)[0] > 0.3                           # the pad is above the keyboard
    rig.key = 0.5
    rig.cart.run(1)
    assert rig.source == "gamepad"


def test_the_laptop_stop_button_holds_the_cart(rig):
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    rig.publish("/drive/hold", Msg())
    rig.cart.run(2)
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:asked"


def test_if_hand_drive_dies_the_mux_locks_autonomy_out(rig):
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    assert rig.cart.told() == (AUTO, 0.0)
    rig.kill_hand_drive()
    rig.cart.run(1.5)
    assert rig.cart.told() == (0.0, 0.0)


def test_two_programs_sending_joy_drive_nothing(rig):
    """An idle pad's messages between a dead pad's repeated ones look like a thumb that presses again and again."""
    let_go(rig)
    rig.pad.present, rig.pad.link, rig.pad.down_at = False, False, rig.t
    rig.publishers["/joy"] = 2
    for _ in range(40):
        for held in ({}, dict(enable=1, y=1.0)):
            axes, buttons = pad_msg(**held)
            stamp = Msg(sec=int(rig.ros_t), nanosec=int(rig.ros_t % 1 * 1e9))
            rig.publish("/joy", Msg(axes=axes, buttons=buttons, header=Msg(stamp=stamp)))
        rig.cart.run(0.05)
        assert rig.speed == 0.0
    rig.publishers.clear()
    rig.pad.set_link(True)
    let_go(rig)
    assert hold(rig, 1, enable=1, y=0.9)[0] > 0.2


def test_random_pads_links_and_people_never_break_the_rules(monkeypatch):
    """Random thumbs, link drops, lag and resumes. Whenever the pad's command is not zero, a report from the real pad
    changed something within the last 0.36 s; after a pad stop nothing moves until the person was seen to let go;
    autonomy's command reaches the monitor only after a resume that came later than the last person."""
    moved = stops = 0
    for seed in range(SEEDS):
        w = make_rig(monkeypatch, seed=seed, give_up=random.Random(seed).choice([0.0, 0.5, 2.0, 20.0]))
        rng, w.auto = random.Random(1000 + seed), AUTO
        for _ in range(400):
            r = rng.random()
            if r < 0.25:
                w.thumbs.held.update(enable=rng.choice([0, 1, 1]), full=rng.choice([0, 0, 1]), inch=rng.choice([0, 0, 1]),
                                     x=rng.choice([0.0, 0.0, 0.5, -1.0]), y=rng.choice([0.0, 0.6, 0.9, 1.0, -0.7]))
            elif r < 0.35:
                w.thumbs.held.update(enable=0, full=0, inch=0, x=0.0, y=0.0)
            elif r < 0.45:
                w.pad.set_link(not w.pad.link)
            elif r < 0.50:
                w.pad.delay = rng.choice([0.0, 0.0, 0.1, 0.5])
            elif r < 0.56:
                w.publish("/drive/resume", Msg())
            n0, w.source, t_run = len(w.trace), None, w.t
            w.cart.run(rng.choice([0.05, 0.1, 0.3, 1.0]))
            pad_stops = [t for t, what in w.modes if what.startswith("hold:pad")]
            for t, cmd, _ in w.trace[n0:]:
                if cmd != 0.0:
                    assert t - w.pad.real_change_at <= 0.36, (seed, t)
                    assert not pad_stops or w.pad.let_go_seen_at > pad_stops[-1] or pad_stops[-1] > t - 0.06, (seed, t)
            if w.source == "autonomy":          # hand_drive said "auto" at some point of this run
                said = [what for t, what in w.modes if t <= t_run][-1:] + [what for t, what in w.modes if t > t_run]
                assert "auto" in said, (seed, w.t)
        moved += w.dist > 1.0
        stops += len([1 for _, what in w.modes if what.startswith("hold:pad")])
    assert moved >= 0.7 * SEEDS and stops >= 2 * SEEDS      # the runs did drive, and did lose pads


# ================================================================ go again: a silent sensor ends autonomy
@pytest.mark.parametrize("word", ["no-data:2d-lidar", "no-data:curb-left,curb-right", "clock-stopped", None])
def test_after_a_silent_sensor_autonomy_waits_for_a_press_made_after_it_came_back(word):
    d = Driver()
    d.run(0.4)
    assert d.d.resume(d.t)
    assert d.run(1)[1] is False
    d.run(0.7, safety=word)                                 # None: the safety monitor itself is silent
    assert d.d.state == "hold" and d.d.status(d.t).startswith("hold:sensor-silent")
    d.run(0.2, safety=word, resume=1)                       # pressed too early
    d.run(0.2, safety=word)
    assert d.run(5)[1] is True                              # it is back; nobody pressed since
    assert d.d.status(d.t).startswith("hold:press-start")
    assert d.run(0.1, resume=1)[1] is False                 # now it counts
    assert d.d.state == "auto"


def test_a_button_held_down_while_the_sensor_comes_back_does_not_count():
    d = Driver()
    d.run(0.4)
    d.d.resume(d.t)
    d.run(0.3, safety="no-data:3d-lidar")
    d.run(1, safety="no-data:3d-lidar", resume=1)
    assert d.run(5, resume=1)[1] is True                    # still the same press
    d.run(0.2)
    assert d.run(0.1, resume=1)[1] is False                 # let go, pressed anew


def test_an_ordinary_stop_needs_no_press_and_does_not_end_autonomy():
    d = Driver()
    d.run(0.4)
    d.d.resume(d.t)
    for word in ("obstacle clear_m=0.4", "walking-in", "drop-off", "resuming", "slow", "no-command"):
        assert d.run(2, safety=word)[1] is False
    assert d.d.state == "auto"


def test_the_r_key_counts_like_start_and_a_key_held_down_like_a_button_held_down():
    d = Driver()
    d.d.resume(d.t)
    d.run(0.3, safety="no-data:2d-lidar")
    assert not d.d.ask_resume(d.t)                          # too early
    d.run(0.5, safety="no-data:2d-lidar")                   # the terminal starts repeating a held key after about half a second
    for _ in range(40):
        assert not d.d.ask_resume(d.t)
        d.run(0.05)                                         # the sensor is back, the key still down
    d.run(1.1)
    assert d.d.ask_resume(d.t) and d.run(0.1)[1] is False
    assert d.d.ask_resume(d.t)                              # once more changes nothing


def test_with_no_word_from_the_safety_monitor_autonomy_never_starts():
    d = hand.HandDrive(hand.Pad(**SPEED))
    assert not d.resume(1.0) and d.tick(1.0)[1] is True


def test_the_whole_chain_after_a_lidar_drop_out(rig):
    """The cart itself: stops, stays, ignores the early and the held press, goes on a new one, and never through a thing."""
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    assert rig.cart.told() == (AUTO, 0.0)
    rig.cart.run(1, scan=None)                              # the 2D LiDAR goes silent
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:sensor-silent"
    let_go(rig)
    hold(rig, 1, resume=1)                                  # Start, too early
    assert rig.cart.told() == (0.0, 0.0)
    rig.cart.run(5, scan=[9.0] * 319)                       # back, Start still held
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:press-start"
    let_go(rig)
    rig.cart.run(5)
    assert rig.cart.told() == (0.0, 0.0)
    rig.cart.sensors["scan"] = [0.5] * 319                  # someone stands in front: a press does not move it into them
    hold(rig, 0.2, resume=1)
    let_go(rig, 3)
    assert mode(rig) == "auto" and rig.cart.told() == (0.0, 0.0)
    rig.cart.sensors["scan"] = [9.0] * 319                  # they step aside: an ordinary stop, it goes by itself
    rig.cart.run(3)
    assert rig.cart.told() == (AUTO, 0.0)


def test_driving_by_hand_after_a_drop_out_needs_no_start_and_leaves_autonomy_waiting(rig):
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    rig.cart.run(1, scan=None)
    let_go(rig)
    assert hold(rig, 1, enable=1, y=0.9) == (0.0, 0.0)      # the safety monitor holds a hand-driven cart too while it is blind
    rig.cart.sensors["scan"] = [9.0] * 319
    let_go(rig)
    assert hold(rig, 3, enable=1, y=0.9)[0] > 0.3           # back: the person drives, no Start
    let_go(rig, 3)
    assert rig.cart.told() == (0.0, 0.0)
    hold(rig, 0.2, resume=1)
    rig.cart.run(2)
    assert rig.cart.told() == (AUTO, 0.0)


def test_the_safety_monitor_dying_locks_autonomy_out(rig):
    rig.auto = AUTO
    rig.publish("/drive/resume", Msg())
    rig.cart.run(2)
    rig.subs["/perception/safety"].clear()                  # hand_drive hears nothing more from it
    rig.cart.run(1)
    assert mode(rig) == "hold:sensor-silent" and rig.cart.told() == (0.0, 0.0)


# ================================================================ one controller only
def why(w):
    return w.sent["/drive/pad"][-1].data


@pytest.mark.parametrize("setting,says", [(dict(), "pad_name is empty"), (dict(pad_name="Test pad", pad_checked=True), "'Test pad' is not here"),
                                          (dict(pad_name="Test", pad_checked=True), "'Test' is not here"),
                                          (dict(pad_name="Test Pad"), "are not checked"),
                                          (dict(pad_name="Test Pad", pad_checked=True, pad_id="0003:1234:0001"), "another connection"),
                                          (dict(pad_name="Test Pad", pad_checked=True, pad_uniq="aa:bb:cc:00:00:02"), "not the one paired")])
def test_a_pad_that_is_not_the_checked_one_moves_nothing_and_the_keyboard_still_does(monkeypatch, setting, says):
    w = make_rig(monkeypatch, setting=setting)
    w.auto = AUTO
    let_go(w)
    assert hold(w, 2, enable=1, y=0.9) == (0.0, 0.0)
    hold(w, 0.5, enable=0, y=0.0, resume=1)                 # nor does its Start
    assert mode(w) == "hold:start" and w.sent["/drive/mode"][-1].data.split()[1] == "pad=refused"
    assert says in why(w) and "Pads here: 'Test Pad' over Bluetooth." in why(w) and "aa:bb" not in why(w)
    w.key = 0.3
    w.cart.run(2)
    assert w.cart.told() == (0.3, 0.0)
    w.key = None
    w.cart.run(1)
    w.publish("/drive/resume", Msg())                       # the keyboard's R
    w.cart.run(1)
    hold(w, 1, enable=1, y=0.9)
    assert mode(w) == "auto"                                # and the wrong pad's dead-man is not listened to either


def test_the_right_pad_drives_whatever_else_is_plugged_in(rig):
    rig.linux.plug("other")
    let_go(rig)
    assert hold(rig, 2, enable=1, y=0.9)[0] > 0.3 and "may drive" in why(rig) and "Some Other Pad" in why(rig)


def test_joy_node_moving_to_another_pad_while_driving_stops_the_cart(rig):
    rig.linux.plug("other")
    let_go(rig)
    assert hold(rig, 2, enable=1, y=0.9)[0] > 0.3
    rig.linux.open("other")                                 # /joy goes on without a gap
    rig.cart.run(1)
    assert rig.cart.told() == (0.0, 0.0) and mode(rig) == "hold:pad-lost" and "listens to another" in why(rig)


def test_two_pads_of_the_same_model(monkeypatch):
    w = make_rig(monkeypatch)
    w.linux.plug("twin")
    let_go(w)
    assert hold(w, 2, enable=1, y=0.9) == (0.0, 0.0) and "Two gamepads" in why(w)
    mine = dict(pad_name="Test Pad", pad_checked=True, pad_uniq="AA:BB:CC:00:00:01")
    w = make_rig(monkeypatch, setting=mine)
    w.linux.plug("twin")
    let_go(w)
    assert hold(w, 2, enable=1, y=0.9)[0] > 0.3             # joy_node has mine
    w.linux.open("twin")
    w.cart.run(1)
    assert w.cart.told() == (0.0, 0.0) and "not the one paired" in why(w)


def test_a_pad_joy_node_has_not_opened_or_no_joy_node(rig):
    rig.linux.open()
    let_go(rig)
    assert hold(rig, 1, enable=1, y=0.9) == (0.0, 0.0) and "has not opened it" in why(rig)
    (rig.linux.root / "proc/77/comm").write_text("other\n")
    rig.cart.run(1)
    assert "gamepad:=true" in why(rig)


# ================================================================ inching through a door
LIDAR_X, FRONT_X = PARAMS["safety_monitor"]["lidar_x"], PARAMS["safety_monitor"]["front_x"]


def doorway(width, ahead, off=0.0, person=None):
    """What the 2D LiDAR sees: a wall `ahead` metres in front of the cart's nose with an opening `width` wide, whose
    middle lies `off` metres to the left; `person` = (x ahead of the nose, y, radius) stands somewhere."""
    out = []
    for i in range(319):
        a = -math.radians(115) + i * math.radians(230) / 318
        r = 9.0
        if math.cos(a) > 1e-3:
            hit = (FRONT_X + ahead - LIDAR_X) / math.cos(a)
            if abs(hit * math.sin(a) - off) >= width / 2:
                r = hit
        if person:
            px, py, pr = FRONT_X + person[0] - LIDAR_X, person[1], person[2]
            along = px * math.cos(a) + py * math.sin(a)
            across = abs(-px * math.sin(a) + py * math.cos(a))
            if along > 0 and across <= pr:
                r = min(r, along - math.sqrt(pr * pr - across * across))
        out.append(r)
    return out


@pytest.mark.parametrize("width,off,through", [(0.80, 0.0, True), (0.80, 0.07, True), (0.80, 0.10, False),
                                               (0.90, 0.12, True), (0.90, 0.15, False), (0.60, 0.0, False)])
def test_inching_goes_through_a_door_the_outdoor_distances_stop_at(rig, width, off, through):
    let_go(rig)
    rig.cart.sensors["scan"] = doorway(width, 0.5, off)
    assert hold(rig, 3, enable=1, y=0.9) == (0.0, 0.0)          # walking pace, outdoor distances: stopped
    assert rig.sent["/perception/safety"][-1].data.split()[0] == "obstacle"
    let_go(rig)
    v = hold(rig, 3, inch=1, y=0.9)[0]
    assert v == pytest.approx(0.267, abs=0.01) if through else 0.0 < v < 0.06    # creeps up to a frame in its way
    rig.cart.sensors["scan"] = doorway(width, 0.2, off)
    rig.cart.run(2)
    assert rig.cart.told()[0] == (pytest.approx(0.267, abs=0.01) if through else 0.0)   # and stops 0.25 m before it


def test_inching_still_stops_for_a_person_a_drop_and_a_silent_sensor(rig):
    let_go(rig)
    assert hold(rig, 3, inch=1, y=0.9)[0] == pytest.approx(0.267, abs=0.01)
    rig.cart.sensors["scan"] = doorway(9.0, 8.0, person=(0.6, 0.0, 0.15))
    rig.cart.run(1)
    assert 0.0 < rig.cart.told()[0] < 0.1                       # creeping: someone 0.45 m ahead
    rig.cart.sensors["scan"] = doorway(9.0, 8.0, person=(0.38, 0.0, 0.15))
    rig.cart.run(1)
    assert rig.cart.told() == (0.0, 0.0)                        # stopped with 0.23 m left
    rig.cart.sensors["scan"] = doorway(9.0, 8.0, person=(0.6, 0.45, 0.15))
    rig.cart.run(2)
    assert 0.0 < rig.cart.told()[0] < 0.1                       # someone 3 cm beside the cart's side: still in its way
    rig.cart.sensors["scan"] = doorway(9.0, 8.0, person=(0.6, 0.50, 0.15))
    rig.cart.run(2)
    assert rig.cart.told()[0] > 0.2                             # 8 cm beside it: passed at 0.27 m/s. Outdoors: 15 cm
    rig.cart.run(1, left=EDGE)
    assert rig.cart.told() == (0.0, 0.0)                        # a stair or a dock edge
    rig.cart.run(3, left=FLAT)
    assert rig.cart.told()[0] > 0.2
    rig.cart.run(1, scan=None)
    assert rig.cart.told() == (0.0, 0.0)


def test_the_short_distances_end_with_the_inch_button_and_autonomy_never_has_them(rig):
    rig.auto = 0.3
    rig.cart.sensors["scan"] = doorway(0.80, 0.5)
    rig.publish("/drive/resume", Msg())
    rig.cart.run(3)
    assert rig.cart.told() == (0.0, 0.0) and rig.source == "autonomy"
    let_go(rig)
    assert hold(rig, 3, inch=1, y=0.9)[0] > 0.02
    hold(rig, 0.2, inch=0, enable=1)                            # the thumb slips from inch to the walking dead-man
    rig.cart.run(1)
    assert rig.cart.told() == (0.0, 0.0)


def test_the_3d_lidar_also_has_a_narrow_corridor(rig):
    posts = [[0.13 + 0.5, s * 0.40, z] for s in (-1, 1) for z in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6)]
    cloud = np.vstack([GROUND, np.array(posts)])
    wide = sweep3d.sweep_clearance(cloud, 0.13, 0.27, 0.15, body=(-0.505, 0.13, 0.27))
    near = sweep3d.sweep_clearance(cloud, 0.13, 0.27, 0.05, body=(-0.505, 0.13, 0.27))
    assert wide["clear_m"] == pytest.approx(0.5) and near["clear_m"] == math.inf
    let_go(rig)
    rig.cart.sensors["cloud"] = cloud
    assert hold(rig, 3, enable=1, y=0.9) == (0.0, 0.0)
    let_go(rig)
    assert hold(rig, 3, inch=1, y=0.9)[0] > 0.2


def test_a_command_between_the_two_3d_readings_does_not_stop_the_inching_cart(rig):
    """They are two topics: a command can arrive after one and before the other. A stop would last a second."""
    posts = [[0.13 + 0.2, s * 0.40, z] for s in (-1, 1) for z in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6)]
    let_go(rig)
    rig.cart.sensors["cloud"] = np.vstack([GROUND, np.array(posts)])
    for topic in ("/perception/clear_3d", "/perception/clear_3d_near"):
        rig.subs[topic].append(lambda m: rig.publish("/cmd_vel_in", rig.sent["/cmd_vel_in"][-1]))
    assert hold(rig, 3, inch=1, y=0.9)[0] > 0.2
    rig.subs["/perception/clear_3d_near"].clear()               # the narrow reading stops coming: the wide one counts
    rig.cart.run(1)
    assert rig.cart.told() == (0.0, 0.0)


# ================================================================ the numbers for docs/drive-by-hand.md
def test_print_time_and_distance_to_stop(monkeypatch, capsys):
    rows = []
    for brake in (BRAKE, 0.8):
        for speed in SPEEDS:
            worst = (0.0, 0.0, 0.0)
            for seed in range(10):
                w = make_rig(monkeypatch, seed=seed, give_up=20.0)
                w.brake = brake
                let_go(w)
                hold(w, 3 + 0.01 * seed, y=0.9, **SPEEDS[speed])
                w.thumbs.held["y"] = 0.999                  # all but pinned: the fastest a moving thumb can ask for
                w.cart.run(1.0)
                worst = max(worst, stop_after(w, seed % 5), key=lambda r: r[1])
            rows.append((brake, speed, *worst))
    with capsys.disabled():
        print("\nlink lost with the stick held, Bluetooth, the radio silent (SIMULATION ONLY)")
        print("brake m/s2  speed  command zero after s  cart stands after s  metres")
        for r in rows:
            print(f"{r[0]:>9}  {r[1]:>5}  {r[2]:>20}  {r[3]:>19}  {r[4]:>6}")
    assert all(r[2] <= 0.36 for r in rows)
