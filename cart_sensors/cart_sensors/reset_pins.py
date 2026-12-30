"""The reset wires (XSHUT) of the two curb sensors, on two pins of the Pi. Linux only. Not tested on hardware.

A pin is only ever pulled low or let go, never driven high: the sensor's own board pulls the wire up to 2.8 V, and that input takes no more ("not level-shifted",
Pololu 3415). Through the kernel's own interface (linux/gpio.h, version 2), so no library is needed.
"""
from __future__ import annotations

import fcntl
import os
import struct
from pathlib import Path

GET_INFO, GET_LINE, SET_VALUES = 0x8044B401, 0xC250B407, 0xC010B40F
OUTPUT, OPEN_DRAIN, NO_BIAS = 1 << 3, 1 << 6, 1 << 10
VALUES = 2                                             # the attribute that says how the lines begin
LABEL = "pinctrl-rp1"                                  # the Pi 5's pins; which /dev/gpiochip that is changed between kernels
REQUEST = struct.Struct("=64I32sQI20xIIQQ216xII20xi")  # struct gpio_v2_line_request with one attribute


class ResetPins:
    def __init__(self, pins: dict[str, int]):
        """pins: side -> GPIO number. All of them are pulled low at once: both sensors off"""
        self.sides, self.fd = list(pins), -1
        chip = find_chip()
        try:
            asked = bytearray(REQUEST.pack(*pins.values(), *[0] * (64 - len(pins)), b"curb sensors", OUTPUT | OPEN_DRAIN | NO_BIAS, 1, VALUES, 0,
                                           0, (1 << len(pins)) - 1, len(pins), 0, 0))
            fcntl.ioctl(chip, GET_LINE, asked)
        finally:
            os.close(chip)
        self.fd = REQUEST.unpack(asked)[-1]

    def _set(self, side: str, high: int) -> None:
        bit = 1 << self.sides.index(side)
        fcntl.ioctl(self.fd, SET_VALUES, struct.pack("=QQ", bit * high, bit))

    def hold(self, side: str) -> None:
        """Off"""
        self._set(side, 0)

    def let_go(self, side: str) -> None:
        """The board's own resistor switches the sensor on"""
        self._set(side, 1)

    def close(self) -> None:
        os.close(self.fd)


def find_chip(folder: Path = Path("/dev")) -> int:       # copy on purpose: the stop circuit has its own, so that no change for the curb sensors ever reaches it
    seen = []
    for path in sorted(folder.glob("gpiochip*")):
        fd = os.open(path, os.O_RDWR)
        info = bytearray(68)                           # struct gpiochip_info: name, label, number of lines
        fcntl.ioctl(fd, GET_INFO, info)
        label = info[32:64].split(b"\0")[0].decode()
        if label == LABEL:
            return fd
        os.close(fd)
        seen.append(label)
    raise OSError(f"no pins called {LABEL} here, only {seen or 'none'}")
