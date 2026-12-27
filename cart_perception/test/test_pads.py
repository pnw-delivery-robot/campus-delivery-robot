"""tools/check_pad.py and joy_node's numbering, with a made-up pad and a made-up person. No hardware, no ROS."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from cart_perception import pads
from hand_rig import CONFIG, REPO, Linux

spec = importlib.util.spec_from_file_location("check_pad", REPO / "tools" / "check_pad.py")
check_pad = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check_pad)

STICK, TRIGGER, HAT = (-32768, 32767, 16, 128, 0), (0, 255, 0, 0, 0), (-1, 1, 0, 0, 0)
A, SQUARE, LB, RB, START, X, Y, LT, HAT_X = 0x130, 0x133, 0x136, 0x137, 0x13B, 0, 1, 2, 16
XPAD = pads.Numbers([0x130, 0x131, 0x133, 0x134, LB, RB, 0x13A, START, 0x13C, 0x13D, 0x13E],
                    {X: STICK, Y: STICK, LT: TRIGGER, 3: STICK, 4: STICK, 5: TRIGGER, HAT_X: HAT, 17: HAT})
REST = {X: 0, Y: 0, LT: 0, 3: 0, 4: 0, 5: 0}


def test_the_numbers_are_those_of_the_usual_xbox_pad():
    assert [XPAD.buttons[c] for c in (A, SQUARE, LB, RB, START)] == [0, 2, 4, 5, 7]
    assert [XPAD.axes[c] for c in (X, Y, LT, 3, 4, 5)] == [0, 1, 2, 3, 4, 5] and HAT_X not in XPAD.axes
    assert (XPAD.n_buttons, XPAD.n_axes) == (11, 8)
    assert XPAD.value(Y, -32768) == 1.0 and XPAD.value(X, 32767) == -1.0


def test_codes_below_the_joystick_range_come_last_and_an_analogue_hat_is_two_axes():
    n = pads.Numbers([0x9E, 0x130, 0x120], {0: STICK, 1: STICK, 16: STICK, 17: STICK})
    assert n.buttons == {0x120: 0, 0x130: 1, 0x9E: 2} and n.axes == {0: 0, 1: 1, 16: 2, 17: 3} and n.n_axes == 4


class Person:
    """Does what it is told, or something from `wrong` first."""

    def __init__(self, wrong=None, numbers=XPAD, does=None):
        self.t, self.queue, self.said, self.numbers = 0.0, [], [], numbers
        self.wrong = dict(wrong or {})
        self.does = {"LB": self.press(LB), "RB": self.press(RB), "A": self.press(A), "X": self.press(SQUARE), "Start": self.press(START),
                     "UP": self.push(Y, -32768), "LEFT:": self.push(X, -32768), **(does or {})}

    @staticmethod
    def press(*codes):
        return [[(1, c, 1)] for c in codes] + [[(1, c, 0)] for c in codes]

    @staticmethod
    def push(code, to, back=0):
        return [[(3, code, to // 2)], [(3, code, to)], [(3, code, back)]]

    def poll(self, seconds):
        self.t += seconds
        return self.queue.pop(0) if self.queue else []

    def say(self, text):
        self.said.append(text)
        if "Again" in text or "Another one" in text or text.startswith(("Press", "Push")):
            if text.startswith(("Press", "Push")):
                word = text.split()[1]
                self.now = "UP" if " UP" in text else "LEFT:" if "to the LEFT" in text else word
            todo = self.wrong.get(self.now) or [self.does[self.now]]
            # after a mistake the tool first waits for everything to be let go
            self.queue += ([[]] * 14 if not text.startswith(("Press", "Push")) else []) + todo.pop(0)

    def walk(self):
        return check_pad.Walk(self.numbers, REST, self.poll, self.say, lambda: self.t).everything()


RIGHT = {"enable_button": 4, "full_button": 5, "inch_button": 0, "creep_button": 2, "resume_button": 7, "axis_linear": 1, "axis_angular": 0}


def test_the_walk_finds_every_number():
    assert Person().walk() == RIGHT


@pytest.mark.parametrize("where,mistake,says", [
    ("RB", Person.press(LB), "already has another job"), ("A", Person.press(A, RB), "more than one"),
    ("LB", Person.push(LT, 255), "a stick or a trigger"), ("UP", Person.push(LT, 255), "a trigger, not a stick"),
    ("UP", Person.push(Y, 32767), "opposite"), ("LEFT:", Person.push(Y, -32768), "other direction"),
    ("UP", [[(3, X, -32768), (3, Y, -32768)], [(3, X, 0), (3, Y, 0)]], "diagonally")])
def test_a_mistake_is_said_and_asked_again(where, mistake, says):
    p = Person(wrong={where: [mistake]})
    assert p.walk() == RIGHT and any(says in s for s in p.said)


@pytest.mark.parametrize("does,says", [({"A": []}, "No button seen"), ({"A": [[(1, A, 1)]]}, "No button seen"),
                                       ({"UP": Person.push(Y, 32767)}, "No clean movement"), ({"A": [[(0, 3, 0)]]}, "missed some")])
def test_a_pad_that_does_not_fit_gives_no_numbers(does, says):
    with pytest.raises(check_pad.GiveUp, match=says):
        Person(does=does).walk()


def test_writing_changes_only_its_own_lines_and_the_cart_reads_them_back(tmp_path):
    path = tmp_path / "gamepad.yaml"
    path.write_text((CONFIG / "gamepad.yaml").read_text())
    before = path.read_text().splitlines()
    values = dict(RIGHT, resume_button=9, device_name='A "strange": name # 1', pad_name="Flydigi Vader 5 Pro", pad_id="0005:37d7:2401", pad_uniq="", pad_checked=True)
    check_pad.write(path, values)
    y = yaml.safe_load(path.read_text())
    got = {**y["hand_drive"]["ros__parameters"], **y["joy_node"]["ros__parameters"]}
    assert {k: got[k] for k in values} == values
    changed = [b for a, b in zip(before, path.read_text().splitlines()) if a != b]
    assert len(changed) == 6 and all("[check_pad" in line for line in changed)
    path.write_text("nothing: here\n")
    with pytest.raises(check_pad.GiveUp):
        check_pad.write(path, values)
    assert path.read_text() == "nothing: here\n"


def test_the_file_in_the_repo_lets_no_pad_drive_until_checked():
    y = yaml.safe_load((CONFIG / "gamepad.yaml").read_text())["hand_drive"]["ros__parameters"]
    assert not y["pad_checked"] or y["pad_name"] and y["pad_id"]


def test_a_mouse_and_a_motion_sensor_are_no_pads(tmp_path):
    linux = Linux(tmp_path)
    linux.plug("mine")
    linux.plug("twin", keys=(0x110, 0x111, 0x130))
    linux.plug("other", keys=())
    assert [p.event for p in pads.present(tmp_path)] == ["event3"] and pads.present(Path(tmp_path, "none")) == []


def test_a_pad_with_a_quote_in_its_name_can_be_written_twice(tmp_path):
    f = tmp_path / "gamepad.yaml"
    f.write_text((CONFIG / "gamepad.yaml").read_text())
    for name in ('Pad "7" \\ one', 'Pad "8"', "Plain"):
        check_pad.write(f, {"pad_name": name})
        assert yaml.safe_load(f.read_text())["hand_drive"]["ros__parameters"]["pad_name"] == name


@pytest.mark.parametrize("system,says", [("linux", "This computer sees no gamepad"), ("win32", "only works on Linux"), ("darwin", "only works on Linux")])
def test_without_ros_without_a_pad_and_not_on_linux_it_says_so_in_a_sentence(system, says):
    """A plain Python with nothing installed; `fcntl` does not exist on Windows."""
    code = (f"import sys, runpy; sys.platform = {system!r}; sys.modules.update(fcntl=None) if {system!r} == 'win32' else None; "
            f"sys.argv = ['check_pad.py', '--list']; sys.path.insert(0, {str(REPO / 'cart_perception')!r}); from cart_perception import pads; "
            f"pads.present = lambda: []; runpy.run_path({str(REPO / 'tools/check_pad.py')!r}, run_name='__main__')")
    out = subprocess.run([sys.executable, "-I", "-S", "-c", code], capture_output=True, text=True, check=False)
    assert out.returncode == 1 and says in out.stdout + out.stderr and "Traceback" not in out.stderr
