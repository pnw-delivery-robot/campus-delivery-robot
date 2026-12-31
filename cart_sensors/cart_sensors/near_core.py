"""The ultrasonic sensors that look behind the cart: what goes over their two wires. No ROS. NOT TESTED ON HARDWARE, see docs/near-sensors.md.

DFRobot SEN0591 (a DYP A22): Modbus RTU over RS485, 115200 baud, 8 bits, no parity, one stop bit (wiki.dfrobot.com/sen0591, read 31 Dec 2026).
All hang on the same two wires and only the one that is asked makes a sound, so none hears another one's.
"""
from __future__ import annotations

import math
import struct
import time

BAUD = 115200
READ, WRITE = 3, 6
NEWEST = 0x0101                                        # the distance of one sound, mm: it measures when it is asked, 20 to 90 ms at the 1.5 m setting
ADDRESS, ANGLE, REACH = 0x0200, 0x0208, 0x021F         # settings
WIDEST, REACH_150 = 4, 2                               # about 60 degrees; hears up to 1.5 m
NEAREST, FARTHEST, LONGEST = 0.02, 1.60, 3.20           # m: what it can hear, what the cart asks for, and more than its sheet promises at any setting
NOTHING, DISTURBED = 0xFFFD, 0xFFFE                    # GUESS: the maker's other sheets have FFFE for another one's sound. First hour with the part: see what it says to open air
ANSWER = 0.12                                          # s to wait for one


def crc(data: bytes) -> bytes:
    """Modbus' own sum, low byte first"""
    c = 0xFFFF
    for b in data:
        c ^= b
        for _ in range(8):
            c = c >> 1 ^ (0xA001 if c & 1 else 0)
    return struct.pack("<H", c)


def ask(address: int, register: int = NEWEST) -> bytes:
    q = struct.pack(">BBHH", address, READ, register, 1)
    return q + crc(q)


def tell(address: int, register: int, value: int) -> bytes:
    """Changes a setting; the sensor says the same bytes back"""
    q = struct.pack(">BBHH", address, WRITE, register, value)
    return q + crc(q)


def number(answer: bytes, address: int) -> int:
    """What the sensor answered to ask(). ValueError when that is not an answer of this sensor"""
    if len(answer) != 7 or answer[:3] != bytes((address, READ, 2)) or crc(answer[:5]) != answer[5:]:
        raise ValueError("no answer" if not answer else f"not an answer: {answer.hex(' ')}")
    return int.from_bytes(answer[3:5], "big")


def metres(mm: int) -> float:
    """inf: it heard no echo. ValueError: it says that it doesn't know"""
    if mm == DISTURBED or mm < NEAREST * 1000:
        raise ValueError("another sound disturbs it" if mm == DISTURBED else f"it says {mm} mm, which it cannot measure")
    if mm != NOTHING and mm > LONGEST * 1000:
        raise ValueError(f"it says {mm} mm, which it cannot measure")
    return mm / 1000 if mm <= FARTHEST * 1000 else math.inf


class Ring:
    """Asks one after the other. port: write(), read(n), flush_input(), as in serial_port.py"""

    def __init__(self, port, names: list[str], clock=time.monotonic):
        """The first name is the sensor with address 1, the next one 2"""
        self.port, self.names, self.clock = port, names, clock
        self.turn, self.why = 0, dict.fromkeys(names, "starting")
        self.set_up: set[str] = set()

    def _settle(self, k: int) -> bool:
        """Widest cone, 1.5 m, before the first question and after every silence: its sheet does not say whether it keeps a setting without power"""
        orders = [tell(k + 1, register, value) for register, value in ((ANGLE, WIDEST), (REACH, REACH_150))]
        return all(self._say(order, 8) == order for order in orders)

    def _say(self, order: bytes, size: int) -> bytes:
        self.port.flush_input()                        # a late answer to an older question must not count for this one
        self.port.write(order)
        out, until = b"", self.clock() + ANSWER
        while len(out) < size and self.clock() < until:
            out += self.port.read(size - len(out))
        return out

    def next(self) -> tuple[str, float, float] | None:
        """(name, metres or inf, when the sound went out by clock()), or None and .why says why"""
        k = self.turn
        self.turn = (k + 1) % len(self.names)
        name, when = self.names[k], self.clock()
        if name not in self.set_up:
            if not self._settle(k):
                self.why[name] = "no answer"
                return None
            self.set_up.add(name)
            when = self.clock()
        try:
            far = metres(number(self._say(ask(k + 1), 7), k + 1))
        except ValueError as e:
            self.why[name] = str(e)
            if self.why[name] == "no answer":
                self.set_up.discard(name)
            return None
        self.why[name] = "ok"
        return name, far, when
