"""The ultrasonic sensors' two wires, with a pretend sensor. The first answers are the maker's own examples."""
import math

import pytest

from cart_sensors.near_core import ANGLE, ANSWER, DISTURBED, NOTHING, REACH, Ring, ask, crc, metres, number, tell


def test_the_makers_own_examples():
    """wiki.dfrobot.com/sen0591: asking for the newest distance, its answer of 751 mm, and number 1 becoming number 5"""
    assert ask(1).hex(" ") == "01 03 01 01 00 01 d4 36"
    assert number(bytes.fromhex("01030202EFF8A8"), 1) == 751
    assert tell(1, 0x0200, 5).hex(" ") == "01 06 02 00 05 48 71".replace("02 00 05", "02 00 00 05")


@pytest.mark.parametrize("answer", ["", "01", "01030202EFF8A9", "02030202EFF8A8", "01830131F0", "01030202EFF8A8" * 2])
def test_a_broken_answer_is_no_distance(answer):
    with pytest.raises(ValueError, match="answer"):
        number(bytes.fromhex(answer), 1)


def test_what_a_number_means():
    assert metres(20) == 0.02 and metres(1600) == 1.6
    assert metres(1601) == metres(NOTHING) == math.inf
    for strange in (0x1388, 0x7FFF, 0x8000, 0xFFFC, 0xFFFF):         # a number that its sheet does not know is no free way
        with pytest.raises(ValueError, match="cannot measure"):
            metres(strange)
    for mm in (0, 19, DISTURBED):                      # "I don't know" is not "nothing there"
        with pytest.raises(ValueError):
            metres(mm)


class Wires:
    """Pretend sensors on two wires: address -> millimetres, or None for one that is dead"""

    def __init__(self, says):
        self.says, self.out, self.now, self.asked, self.settings = says, b"", 0.0, [], {}

    def flush_input(self):
        self.out = b""

    def write(self, q):
        assert crc(q[:-2]) == q[-2:]
        address, does, register, value = q[0], q[1], int.from_bytes(q[2:4], "big"), int.from_bytes(q[4:6], "big")
        if self.says.get(address) is None:
            return
        if does == 6:
            self.settings[address, register] = value
            self.out += q
            return
        self.asked.append((self.now, address))
        a = bytes((address, 3, 2)) + self.says[address].to_bytes(2, "big")
        self.out += a + crc(a)

    def read(self, n):
        self.now += .01
        got, self.out = self.out[:min(n, 3)], self.out[min(n, 3):]                     # it comes in pieces
        return got


def test_they_are_asked_in_turn_and_a_dead_one_stays_silent():
    wires = Wires({1: 500, 2: None, 3: NOTHING})
    ring = Ring(wires, ["rear", "left", "right"], lambda: wires.now)
    heard = [ring.next() for _ in range(6)]
    assert {k: v for k, v in wires.settings.items() if k[0] == 1} == {(1, ANGLE): 4, (1, REACH): 2}
    assert [h and h[:2] for h in heard] == [("rear", .5), None, ("right", math.inf)] * 2
    assert ring.why == {"rear": "ok", "left": "no answer", "right": "ok"}
    assert wires.now < 4 * ANSWER + .3                 # a dead one costs no more than its own time


def test_a_late_answer_does_not_count_for_the_next_sensor():
    wires = Wires({1: 300, 2: 900})
    ring = Ring(wires, ["rear", "left"], lambda: wires.now)
    wires.out = b"\x01\x03\x02\x02\xef\xf8\xa8"         # from before
    assert ring.next()[1] == .3
    assert ring.next()[1] == .9


def test_a_sensor_that_comes_to_life_later_is_set_up_first():
    wires = Wires({1: None})
    ring = Ring(wires, ["rear"], lambda: wires.now)
    assert ring.next() is None and not wires.settings
    wires.says[1] = 400
    assert ring.next()[1] == .4 and wires.settings == {(1, ANGLE): 4, (1, REACH): 2}
    wires.says[1], wires.settings = None, {}            # its power is gone for a moment
    ring.next()
    wires.says[1] = 400
    ring.next()
    assert len(wires.settings) == 2
