"""Keys that come late don't drive: the rule of tools/late_keys.py, and the real tools/wasd_teleop.py behind a pretend laptop whose link is slow or stalls.

    cd tools && python -m pytest -q tests/test_late_keys.py

ROS is replaced by a few lines that write down what is published. No real Wi-Fi, no real laptop.
"""
import json
import os
import random
import subprocess
import sys
import termios
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "tests")]
from late_keys import ASK_EVERY, LATE, LET_GO, Keys, someone_answers_for_the_laptop  # noqa: E402 - found through the path above
from pretend_laptop import Laptop  # noqa: E402 - the same

OK = b"\x1b[0n"
ROS = {"rclpy/__init__.py": '''
import json, os, time
log = open(os.environ["PUBLISHED"], "a", buffering=1)
class Publisher:
    def __init__(self, topic): self.topic_name = topic
    def publish(self, m): log.write(json.dumps([time.monotonic(), self.topic_name, m.linear.x if hasattr(m, "linear") else None]) + "\\n")
class Node:
    def create_publisher(self, kind, topic, queue): return Publisher(topic)
    def destroy_node(self): pass
def init(**_): pass
def ok(): return True
def shutdown(): pass
def create_node(name): return Node()
''', "rclpy/signals.py": "class SignalHandlerOptions: NO = 0\n", "geometry_msgs/__init__.py": "", "std_msgs/__init__.py": "", "ament_index_python/__init__.py": "",
       "geometry_msgs/msg.py": '''
class V: x = y = z = 0.0
class Twist:
    def __init__(self): self.linear, self.angular = V(), V()
''', "std_msgs/msg.py": "class Empty: pass\n", "ament_index_python/packages.py": f"def get_package_share_directory(name): return {str(ROOT)!r} + '/' + name\n"}


# ---- the rule
class Link:
    """Keys on a link with a fixed delay each way: everything that the program sees, 20 rounds a second"""
    def __init__(self, delay):
        self.k, self.delay, self.t, self.way, self.drove = Keys(), delay, 0.0, [], []

    def run(self, seconds, key=b"", quiet=False):
        for _ in range(round(seconds * 20)):
            self.t += .05
            if key:
                self.way.append((self.t + self.delay, key, self.t))
            self.k.ask(self.t, lambda q: quiet or self.way.append((self.t + 2 * self.delay, OK, self.t)) or True)
            self.way.sort(key=lambda m: m[0])
            while self.way and self.way[0][0] <= self.t:
                _, data, typed = self.way.pop(0)
                self.drove += [self.t - typed for _ in self.k.read(data, self.t)]
        return self


def test_a_good_link_drives_and_a_held_key_goes_on():
    link = Link(.02).run(1)
    assert len(link.run(2, b"w").drove) >= 38


@pytest.mark.parametrize("delay", [.3, .6, 2.0])
def test_a_slow_link_never_drives(delay):
    assert Link(delay).run(3).run(5, b"w").drove == []


def test_a_terminal_that_never_answers_never_drives():
    link = Link(.02)
    assert link.run(1, quiet=True).run(3, b"w", quiet=True).drove == []


def test_a_link_that_gets_slow_stops_and_needs_the_keys_let_go():
    link = Link(.02).run(1).run(1, b"w")
    link.delay = .8
    link.run(3, b"w")
    n = len(link.drove)
    link.delay = .02
    assert len(link.run(3, b"w").drove) == n, "the key was never let go"
    assert len(link.run(LET_GO + .2).run(1, b"w").drove) > n + 15


def test_stop_and_quit_are_never_too_late():
    assert Keys().read(b"wW xr\x03X", 5.0) == " x\x03X"


@pytest.mark.parametrize("cut", range(1, 12))
def test_arrow_keys_are_no_letters_however_the_bytes_are_cut(cut):
    k = Keys()
    k.ask(1.0, lambda q: True)
    k.read(OK, 1.01)
    data = b"\x1b[A\x1b[1;5D\x1bOBw"
    assert k.read(data[:cut], 1.1) + k.read(data[cut:], 1.12) == "w"


def test_an_answer_nobody_asked_for_proves_nothing():
    """Somebody types or pastes ESC [ 0 n"""
    k = Keys()
    assert k.read(OK * 5 + b"w", 1.0) == "" and not k.may_drive(1.0)


class WildLink:
    """Delays that wander between 5 ms and 3 s, a held key that is let go for 2 s of every 5, a program that hangs. Both ways stay in order"""
    def __init__(self, seed):
        self.r, self.k, self.t, self.delay = random.Random(seed), Keys(), 0.0, .01
        self.way, self.back, self.end_there, self.end_back, self.ages = [], [], 0.0, 0.0, []

    def arrives(self, sent, not_before):
        return max(not_before, sent + self.r.uniform(.5, 1) * self.delay)

    def question(self, _):
        self.end_there = self.arrives(self.t, self.end_there)
        self.way.append(self.end_there)
        return True

    def laptop(self, what, at):
        self.end_back = self.arrives(at, self.end_back)
        self.back.append((self.end_back, what, at))

    def step(self):
        self.t += self.r.choice([.001, .01, .05, .05, .05]) if self.r.random() > .002 else self.r.uniform(.2, 3)
        if self.r.random() < .01:
            self.delay = 10 ** self.r.uniform(-2.3, .5)
        while self.way and self.way[0] <= self.t:
            self.laptop(OK, self.way.pop(0))
        if self.t % 5 < 3:
            self.laptop(b"w", self.t)
        while self.back and self.back[0][0] <= self.t:
            _, what, typed = self.back.pop(0)
            self.ages += [self.t - typed for _ in self.k.read(what, self.t)]
        self.k.ask(self.t, self.question)


@pytest.mark.parametrize("seed", range(30))
def test_whatever_the_link_does_no_key_that_drives_is_older_than_the_limit(seed):
    link = WildLink(seed)
    while link.t < 120:
        link.step()
    assert len(link.ages) > 50, "it hardly drove: the test shows nothing"
    assert max(link.ages) <= LATE + 1e-9, f"a key {max(link.ages):.2f} s old drove the cart"


def test_who_answers_for_the_laptop(tmp_path):
    def process(pid, name, parent):
        (tmp_path / str(pid)).mkdir(exist_ok=True)
        (tmp_path / str(pid) / "stat").write_text(f"{pid} ({name}) S {parent} 1 1")
    process(os.getpid(), "python3", 50)
    process(50, "bash", 40)
    process(40, "sshd", 1)
    assert someone_answers_for_the_laptop(tmp_path, {}) == ""
    for name, says in (("tmux: server", "tmux"), ("screen", "screen"), ("SCREEN", "screen"), ("mosh-server", "mosh-server")):
        process(40, name, 1)
        assert someone_answers_for_the_laptop(tmp_path, {}) == says
    assert someone_answers_for_the_laptop(tmp_path / "none", {"TMUX": "/tmp/x"}) == "tmux"


# ---- the real program
class Drive:
    def __init__(self, tmp_path, *options, **laptop):
        for file, text in ROS.items():
            (tmp_path / file).parent.mkdir(exist_ok=True)
            (tmp_path / file).write_text(text)
        self.log = tmp_path / "published"
        self.log.touch()
        self.laptop = Laptop(**laptop)
        self.before = termios.tcgetattr(self.laptop.program)
        env = {k: v for k, v in os.environ.items() if k not in ("TMUX", "STY")}
        self.p = self.laptop.start(sys.executable, ROOT / "tools/wasd_teleop.py", *options, stdout=self.laptop.program, stderr=subprocess.PIPE,
                                   env={**env, "PUBLISHED": str(self.log), "PYTHONPATH": f"{tmp_path}:{ROOT / 'cart_perception'}"})
        self.wait(1.5)

    def wait(self, seconds):
        """The speeds that it sent meanwhile: (s since then, m/s)"""
        began = time.monotonic()
        time.sleep(seconds)
        return [(t - began, v) for t, topic, v in map(json.loads, self.log.read_text().splitlines()) if t >= began and topic == "/cmd_vel_key"]

    def quit(self):
        self.laptop.up, self.laptop.delay, self.laptop.held = True, 0.0, ""
        self.laptop.press("x")
        self.p.wait(10)
        after = termios.tcgetattr(self.laptop.program)
        self.laptop.close()
        assert (self.p.returncode, after) == (0, self.before), "it did not end well, or left the terminal changed"
        return True


def last_push(sent):
    return max((t for t, v in sent if v > 0), default=0.0)


@pytest.fixture
def drive(tmp_path):
    made = []
    yield lambda *options, **laptop: made.append(Drive(tmp_path, *options, **laptop)) or made[-1]
    assert all(d.quit() for d in made)


def test_it_drives_over_a_good_link_and_stops_when_let_go(drive):
    d = drive(delay=.02)
    d.laptop.hold("w")
    assert sum(v > 0 for _, v in d.wait(1.5)) > 20
    d.laptop.hold("")
    assert last_push(d.wait(1.5)) < .6


def test_a_link_that_turns_slow_while_driving(drive):
    """Before: the cart drove on for as long as the keys were late, 1.5 s here"""
    d = drive(delay=.02)
    d.laptop.hold("w")
    d.wait(1)
    d.laptop.delay = 1.5
    d.wait(1)
    d.laptop.hold("")
    assert last_push(d.wait(3)) == 0, "it was told to stop before the hand went off the key"
    assert b"STOPPED" in d.laptop.shown


def test_the_keys_saved_up_in_a_stall_do_nothing(drive):
    """Before: 0.4 s of driving with nobody at the keys"""
    d = drive(delay=.02)
    d.laptop.hold("w")
    d.wait(1)
    d.laptop.up = False
    assert last_push(d.wait(2)) < .6
    d.laptop.hold("")
    d.laptop.up = True
    assert last_push(d.wait(1.5)) == 0
    d.laptop.hold("w")
    assert last_push(d.wait(1)) > .5, "after letting go it drives again by itself"


def test_a_terminal_that_does_not_answer_is_told_so(drive):
    d = drive(answers=False)
    d.laptop.hold("w")
    assert last_push(d.wait(2)) == 0 and b"STOPPED" in d.laptop.shown


def test_raw_sends_zeros_while_the_keys_are_late(tmp_path):
    d = Drive(tmp_path, "--raw", delay=1.0)
    d.laptop.hold("w")
    d.wait(3)
    speeds = [json.loads(line)[2] for line in d.log.read_text().splitlines()]
    assert len(speeds) > 40 and set(speeds) == {0.0}
    assert d.quit()


def test_the_question_waits_for_its_answer():
    k, sent = Keys(), []
    for i in range(100):
        k.ask(i * .05, lambda q: sent.append(q) or True)
    assert len(sent) == 1
    k.read(OK, 5.0)
    k.ask(5.0 + ASK_EVERY, lambda q: sent.append(q) or True)
    assert len(sent) == 2
