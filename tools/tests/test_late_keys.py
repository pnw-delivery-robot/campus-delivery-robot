"""Keys that come late don't drive: the rule of tools/late_keys.py, and the real tools/wasd_teleop.py behind a pretend laptop whose link is slow or stalls.

    cd tools && python -m pytest -q tests/test_late_keys.py

ROS is replaced by a few lines that write down what is published. No real Wi-Fi, no real laptop.
"""
import json
import os
import random
import select
import signal
import subprocess
import sys
import termios
import time
from contextlib import suppress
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
    def publish(self, m): log.write(json.dumps([time.monotonic(), self.topic_name, *([m.linear.x, m.angular.z] if hasattr(m, "linear") else [None, None])]) + "\\n")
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


def test_keys_a_third_of_a_second_apart_are_not_let_go():
    k = Keys()
    for i in range(30):
        k.ask(i * .3, lambda q: True)
        assert k.read(b"w" + OK, i * .3) == ""


def test_stop_and_quit_are_never_too_late():
    assert Keys().read(b"wW xr\x03X", 5.0) == " x\x03X"


@pytest.mark.parametrize("cut", range(1, 12))
def test_arrow_keys_are_no_letters_however_the_bytes_are_cut(cut):
    k = Keys()
    k.ask(1.0, lambda q: True)
    k.read(OK, 1.01)
    data = b"\x1b[A\x1b[1;5D\x1bOBw"
    assert k.read(data[:cut], 1.1) + k.read(data[cut:], 1.12) == "w"


@pytest.mark.parametrize("before", [b"\x1b", b"\x1b\x1b", b"\x1b[", b"\x1bO"])
def test_esc_takes_neither_the_answer_nor_the_next_key_with_it(before):
    k = Keys()
    k.ask(1.0, lambda q: True)
    k.read(before, 1.0)
    k.read(OK, 1.05)
    assert not k.waiting and k.fresh_to == 1.0
    assert k.read(b"\x1b", 1.1) + k.read(b" ", 1.2) + k.read(b"\x1b", 1.3) + k.read(b"x", 1.4) == " x"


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
class SlowLaptop(Laptop):
    """Its link needs a moment for the keys it has already picked up"""
    @staticmethod
    def _due(queue, now):
        yield from Laptop._due(queue, now)
        time.sleep(.05)


def test_a_closed_laptop_types_into_nobody_elses_file(tmp_path):
    """Before: a key still on its way went into the file that got the closed terminal's number, now and then a piece of the next test's pretend ROS. The program then ended with an error"""
    laptop = SlowLaptop()
    laptop.hold("w")
    time.sleep(.2)
    laptop.close()
    files = [(tmp_path / str(i)).open("w") for i in range(5)]
    time.sleep(.3)
    for file in files:
        file.close()
    assert [Path(file.name).read_text() for file in files] == [""] * 5


def with_pretend_ros(folder):
    """The environment for a program that finds ROS in `folder`"""
    for file, text in ROS.items():
        (folder / file).parent.mkdir(exist_ok=True)
        (folder / file).write_text(text)
    (folder / "published").touch()
    env = {k: v for k, v in os.environ.items() if k not in ("TMUX", "STY")}
    return {**env, "PUBLISHED": str(folder / "published"), "PYTHONPATH": f"{folder}:{ROOT / 'cart_perception'}"}


class Drive:
    def __init__(self, tmp_path, *options, **laptop):
        env = with_pretend_ros(tmp_path)
        self.log = tmp_path / "published"
        self.laptop = Laptop(**laptop)
        self.before = termios.tcgetattr(self.laptop.program)
        self.p = self.laptop.start(sys.executable, ROOT / "tools/wasd_teleop.py", *options, stdout=self.laptop.program, stderr=subprocess.PIPE, env=env)
        end = time.monotonic() + 20         # a busy computer takes its time to start it
        while not any(word in self.laptop.shown for word in (b"The keys drive", b"STOPPED")):
            if self.p.poll() is not None or time.monotonic() > end:
                self.laptop.close()
                pytest.fail(f"it did not start: {self.why_it_ended()}")
            time.sleep(.01)

    def why_it_ended(self):
        """Its exit code and what it wrote as an error. Without this a failure on GitHub can't be explained afterwards"""
        ran = "" if self.p.poll() is not None else "it still ran and was killed, "
        self.p.kill()
        self.p.wait()
        errors = self.p.stderr.read().decode(errors="replace")
        return f"{ran}exit code {self.p.returncode}, errors: {errors or 'none'}, on the screen: {self.laptop.shown[-300:]!r}"

    def all_sent(self):
        return [json.loads(line)[1:] for line in self.log.read_text().splitlines()]

    def wait(self, seconds):
        """The speeds that it sent meanwhile: (s since then, m/s)"""
        began = time.monotonic()
        time.sleep(seconds)
        return [(t - began, v) for t, topic, v, _ in map(json.loads, self.log.read_text().splitlines()) if t >= began and topic == "/cmd_vel_key"]

    def quit(self):
        self.laptop.up, self.laptop.delay, self.laptop.held = True, 0.0, ""
        self.laptop.press("x")
        with suppress(subprocess.TimeoutExpired):
            self.p.wait(10)
        after = termios.tcgetattr(self.laptop.program)
        self.laptop.close()
        assert (self.p.returncode, after) == (0, self.before), f"it did not end well, or left the terminal changed: {self.why_it_ended()}"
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
    speeds = [forward for _, forward, _ in d.all_sent()]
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


def test_esc_does_not_switch_the_keys_off(drive):
    d = drive(delay=.02)
    d.laptop.press("\x1b")
    d.wait(.5)
    d.laptop.hold("w")
    assert last_push(d.wait(1)) > .5


def test_every_key_does_what_the_help_says(drive):
    d = drive(delay=.02)
    asked = {}
    for key in "wsadqeW":
        n = len(d.all_sent())
        d.laptop.press(key)
        d.wait(.3)
        asked[key] = next((v, w) for _, v, w in d.all_sent()[n:] if v or w)
        d.wait(.4)
    walk, fast = asked["w"][0], asked["W"][0]
    assert 0 < walk < fast and asked["w"][1] == 0
    assert asked == {"w": (walk, 0), "s": (-walk / 2, 0), "a": (0, 1), "d": (0, -1), "q": (walk, .6), "e": (walk, -.6), "W": (fast, 0)}


def test_space_goes_on_sending_stop_and_a_let_go_key_goes_quiet(drive):
    d = drive(delay=.02)
    d.laptop.press("w")
    d.wait(1.3)
    assert d.wait(.5) == []
    d.laptop.press(" ")
    d.wait(1.3)
    held = d.wait(.5)
    assert len(held) > 5 and not any(v for _, v in held)


def test_r_lets_the_autopilot_in_and_no_old_key_drives_behind_it(drive):
    """Before: each R waited 0.1 s, and a W behind a row of them drove 0.9 s after it was pressed"""
    d = drive(delay=.02)
    d.laptop.up = False
    d.laptop.press("rrrrrrrrrw")
    d.wait(.3)
    d.laptop.up = True
    n = len(d.all_sent())
    assert last_push(d.wait(1)) == 0
    assert ["/drive/resume", None, None] in d.all_sent()[n:]
    d.laptop.press("r ")
    n = len(d.all_sent())
    d.wait(.5)
    assert not any(topic == "/drive/resume" for topic, _, _ in d.all_sent()[n:]), "Space takes it back"


def test_a_laptop_that_reads_nothing_does_not_hold_up_the_program(drive):
    """The way to the laptop is full: a question that waits for room would leave the last speed standing"""
    d = drive(delay=.02)
    d.laptop.hold("w")
    d.wait(.5)
    d.laptop.fill()
    d.wait(1)
    sent = d.wait(1)
    assert not any(v for _, v in sent)
    d.laptop.press("x")
    assert d.p.wait(3) == 0


def test_ctrl_s_does_not_silence_it(drive):
    d = drive(delay=.02)
    d.laptop.press("\x13")
    d.wait(.3)
    d.laptop.hold("w")
    assert last_push(d.wait(1)) > .5


@pytest.mark.parametrize("gap", [.01, .05, .1, .2])
def test_ctrl_c_twice_ends_with_a_stop_and_an_intact_terminal(tmp_path, gap):
    d = Drive(tmp_path, delay=.02)
    d.laptop.hold("w")
    d.wait(.5)
    d.p.send_signal(signal.SIGINT)
    time.sleep(gap)
    d.p.send_signal(signal.SIGINT)
    with suppress(subprocess.TimeoutExpired):
        d.p.wait(5)
    assert d.p.poll() == 0, d.why_it_ended()
    d.laptop.hold("")
    assert termios.tcgetattr(d.laptop.program) == d.before
    assert d.all_sent()[-1] == ["/cmd_vel_key", 0.0, 0.0]
    d.laptop.close()


@pytest.mark.parametrize("why, laptop", [("tmux", True), ("terminal", False)])
def test_it_refuses_where_nobody_can_tell_how_old_a_key_is(tmp_path, why, laptop):
    screen = Laptop()
    env = {**with_pretend_ros(tmp_path), "TMUX": "/tmp/x"}
    p = subprocess.run([sys.executable, ROOT / "tools/wasd_teleop.py"], stdin=screen.program if laptop else subprocess.DEVNULL, env=env, capture_output=True, text=True, timeout=20, check=False)
    screen.close()
    assert p.returncode == 1 and p.stderr.startswith(("not inside tmux", "this needs a terminal")) and why in p.stderr


def test_the_answers_stop_while_the_keys_go_on(drive):
    d = drive(delay=.02)
    d.laptop.hold("w")
    d.wait(1)
    d.laptop.answers = False
    assert last_push(d.wait(2)) < .75, "0.5 s and a round or two, not 0.4 s more"


def test_a_terminal_that_is_gone_ends_it_with_a_stop(tmp_path):
    d = Drive(tmp_path, delay=.02)
    d.laptop.hold("w")
    d.wait(.5)
    d.laptop.close()
    os.close(d.laptop.program)
    with suppress(subprocess.TimeoutExpired):
        d.p.wait(3)
    assert d.p.poll() == 0, d.why_it_ended()
    assert d.all_sent()[-1] == ["/cmd_vel_key", 0.0, 0.0]


def test_late_keys_are_no_commands_for_the_shell(tmp_path):
    laptop = Laptop()
    p = laptop.start(sys.executable, "-c", "import time, termios, wasd_teleop as w; old = termios.tcgetattr(0); w.key_by_key(0); time.sleep(1); w.give_back(0, old, w.late_keys.Keys())",
                     env=with_pretend_ros(tmp_path), cwd=ROOT / "tools")
    time.sleep(.6)
    laptop.press("reboot\n")
    assert p.wait(5) == 0
    assert not select.select([laptop.program], [], [], .2)[0]
    laptop.close()
