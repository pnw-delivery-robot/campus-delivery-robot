"""The stop circuit as the motor program sees it: the pulses that hold relay K8 in, the pin that drops it at once, and what comes back. NEVER ON HARDWARE.

Drawing of 30 December 2026. While K8 is in, the motors have power and the brakes are open; when it lets go, both end, whatever the motor board does.
StopLoop.tick() runs right after the driver's own tick, in the same loop, so that a program that hangs, or has lost the motor board, or does not know
what a wheel does, stops pulsing by that alone. The rules for when: State.beat_ok (roboclaw_core.py), the brake coils (brake_watch.py) and the test of the
circuit before every start (heartbeat.py). A person at the green button starts it again, never this program.
"""
from __future__ import annotations

import fcntl
import math
import os
import struct
from contextlib import suppress
from pathlib import Path

from cart_base.brake_watch import WITHOUT_DRIVERS, CoilWatch
from cart_base.heartbeat import Heartbeat, Seen

PULSE, OFF, BEFORE, AFTER, TEST = 17, 27, 23, 24, 22   # GPIO numbers: the Pi's pins 11, 13, 16, 18 and 15
MISSED = 2                                             # readings in a row that may be missing before "not known" counts
FRESH = 0.07                                           # s after a tick within which again() may pulse
COILS_RISE = 0.5                                       # s after the green button before a brake coil is judged. A guess

GET_INFO, GET_LINE, GET_VALUES, SET_VALUES = 0x8044B401, 0xC250B407, 0xC010B40E, 0xC010B40F     # linux/gpio.h, version 2
INPUT, OUTPUT, NO_BIAS = 1 << 2, 1 << 3, 1 << 10
REQUEST = struct.Struct("=64I32sQI20xIIQQ216xII20xi")  # struct gpio_v2_line_request with one attribute
I2C_TIMEOUT, I2C_SLAVE = 0x0702, 0x0703                # linux/i2c-dev.h
CURRENT, AMPS = 0x01, 0.00125                          # INA260: its current register, and A per step


class Board:
    """The four pins and the two current sensors (INA260: 0x40 left, 0x41 right, on the Pi's pins 7 and 29). OSError when the pins can't be had"""

    def __init__(self, chip: str = "pinctrl-rp1", bus: str = "/dev/i2c-2"):
        fd = find_chip(chip)
        try:
            self.out = _lines(fd, (PULSE, OFF), OUTPUT, 0b11)            # OFF high: nothing moves until the circuit has been tested
            self.back = _lines(fd, (BEFORE, AFTER), INPUT | NO_BIAS, 0)
            self.k10 = _lines(fd, (TEST,), OUTPUT, 0)
        finally:
            os.close(fd)
        self.path, self.bus = bus, None

    def write(self, pulse: int, off: int) -> None:
        fcntl.ioctl(self.out, SET_VALUES, struct.pack("=QQ", pulse | off << 1, 0b11))

    def clamp(self, on: bool) -> None:
        """Relay K10: takes the current from both brake coils while the motors keep their power. It can only clamp"""
        fcntl.ioctl(self.k10, SET_VALUES, struct.pack("=QQ", int(on), 1))

    def read(self) -> tuple[bool, bool]:
        """12 V just before K8, and just after it"""
        answer = bytearray(struct.pack("=QQ", 0, 0b11))
        fcntl.ioctl(self.back, GET_VALUES, answer)
        bits = struct.unpack("=QQ", answer)[0]
        return bool(bits & 1), bool(bits & 2)

    def coils(self) -> tuple[float | None, float | None]:
        """A in the left and right brake coil; None for one that did not answer"""
        return self._amps(0x40), self._amps(0x41)

    def _amps(self, address: int) -> float | None:
        try:
            if self.bus is None:
                self.bus = os.open(self.path, os.O_RDWR)
                fcntl.ioctl(self.bus, I2C_TIMEOUT, 1)                       # x 10 ms: the pulses must not wait longer
            fcntl.ioctl(self.bus, I2C_SLAVE, address)
            os.write(self.bus, bytes([CURRENT]))
            return struct.unpack(">h", os.read(self.bus, 2))[0] * AMPS
        except (OSError, struct.error):
            return None

    def close(self) -> None:
        with suppress(OSError):
            self.write(1, 1)
            self.clamp(False)
        for fd in (self.out, self.back, self.k10, self.bus):
            if fd is not None:
                os.close(fd)


def _lines(chip: int, pins, flags: int, begin: int) -> int:
    asked = bytearray(REQUEST.pack(*pins, *[0] * (64 - len(pins)), b"stop loop", flags, 1 if flags & OUTPUT else 0, 2, 0, begin, (1 << len(pins)) - 1, len(pins), 0, 0))
    fcntl.ioctl(chip, GET_LINE, asked)
    return REQUEST.unpack(asked)[-1]


def find_chip(label: str, folder: Path = Path("/dev")) -> int:
    seen = []
    for path in sorted(folder.glob("gpiochip*")):
        fd = os.open(path, os.O_RDWR)
        info = bytearray(68)                           # struct gpiochip_info: name, label, number of lines
        fcntl.ioctl(fd, GET_INFO, info)
        found = info[32:64].split(b"\0")[0].decode()
        if found == label:
            return fd
        os.close(fd)
        seen.append(found)
    raise OSError(f"no pins called {label} here, only {seen or 'none'}")


class Last:
    """A reading that may be missing twice in a row; then it is None"""

    def __init__(self):
        self.value, self.missed = None, 0

    def __call__(self, value):
        self.missed = self.missed + 1 if value is None else 0
        if value is not None or self.missed > MISSED:
            self.value = value
        return self.value


class StopLoop:
    def __init__(self, board, heartbeat: Heartbeat | None = None):
        self.board, self.heartbeat = board, heartbeat or Heartbeat()
        self.coils, self.alarm = CoilWatch(WITHOUT_DRIVERS), ""
        self.stopped, self.volts, self.battery, self.amps, self.coils_now = Last(), Last(), Last(), (Last(), Last()), (None, None)
        self.running_since, self.at, self.why, self.changed = None, None, "", -math.inf
        self.test, self.clamped, self.switched_at = False, False, -math.inf            # test: the brake test wants both brakes clamped

    @property
    def running(self) -> bool:
        return self.heartbeat.state == "running"

    def tick(self, t: float, s, allowed: bool = True) -> None:
        """s: the State of the driver's tick just before. allowed: False keeps the circuit open"""
        self.coils_now = amps = tuple(last(a) for last, a in zip(self.amps, self.board.coils()))
        seen = Seen(*self.board.read(), self.volts(s.volts), self.stopped(s.stopped), amps, self.battery(s.battery))
        self.alarm = self.alarm or self._brakes(t, amps)
        ok = allowed and s.beat_ok and not self.alarm
        self.why = "" if ok else self.alarm or (s.fault or "no good answer from the motor board" if allowed else "drive is false")
        self.board.write(self.heartbeat.update(t, ok, seen), self.heartbeat.off)
        self.running_since = None if not self.running else t if self.running_since is None else self.running_since
        self._relay(t)
        self.at = self.changed = t

    def _relay(self, t: float) -> None:
        """K10, only while the circuit is closed: with it open the brakes are clamped anyway"""
        if (wanted := self.test and self.running) != self.clamped:
            self.board.clamp(wanted)
            self.clamped, self.switched_at = wanted, t

    def again(self, t: float, every: float = 0.0) -> None:
        """One more change of the pin between two ticks: K8 then forgives 50 ms of delay and not 25. Only while the last tick is fresh and was good.
        every: s that the last change must be ago"""
        if self.at is not None and 0 <= t - self.at < FRESH and self.heartbeat.beating and t - self.changed >= every:
            self.board.write(self.heartbeat.turn(), self.heartbeat.off)
            self.changed = t

    def cut(self) -> None:
        self.at, self.test = None, False
        self.board.write(1, 1)

    def _brakes(self, t: float, amps) -> str:
        """While the cart may drive both coils carry current, or a brake drags and the other wheel pulls the cart round"""
        if self.running_since is None or self.clamped or t - max(self.running_since, self.switched_at) < COILS_RISE:     # clamped: brake_test.py looks
            self.coils.bad = [None, None]
            return ""
        return self.coils.update(t, (True, True), amps)

    def reset(self) -> None:
        """A person's act, after looking at the reason"""
        self.alarm = ""
        self.coils = CoilWatch(WITHOUT_DRIVERS)
        if self.heartbeat.state == "fault":
            self.heartbeat.reset()

    def words(self) -> str:
        h = self.heartbeat
        last = f". Before that: {h.last}" if h.last else ""
        if h.state == "fault":
            return f"stop circuit: {h.reason}. A person looks, then calls /wheels/reset{last}"
        if h.waits:
            return "stop circuit open, but a brake coil still has current: S5 held or stuck, or both K9 and K11, or its sensor is silent" + last
        if h.state == "loop open":
            return "stop circuit open: " + (self.why or "red button, radio stop, battery, or a relay") + last
        return "stop circuit closed" if self.running else f"press the green button (K8 let go in {h.let_go:.2f} s){last}" if h.state == "press green" else "testing the stop circuit"
