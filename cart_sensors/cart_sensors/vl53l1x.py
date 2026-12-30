"""One curb sensor's chip, the ST VL53L1X, over I2C: one measurement at a time, with a part of its receiver. Not tested on hardware.

ST publishes no list of the chip's registers, only its driver. The numbers here are those of ST's "ultra lite driver" as Adafruit's library carries them (adafruit_vl53l1x
1.2.9, MIT, Copyright 2017 Scott Shawcroft and 2021 Carter Nelson for Adafruit Industries). The meaning of the result block and of the states is from ST's bigger driver, by memory: a guess.

ONE MEASUREMENT AT A TIME. The chip can also measure without a pause while we move the part of the receiver it uses for the next one. Then a program that comes a few ms late gets
the far spot's distance under the near spot's name, and nothing in the answer tells (it happened to others: forum.pololu.com/t/24867). Here the chip stands
still while its part is changed, and the part is read back with every answer. Price: some ms for each start.
"""
from __future__ import annotations

import struct
from typing import NamedTuple

FIRST = 0x29                                           # every chip answers here after power on or a reset
BOOT = 0.0025                                          # s from letting the reset wire go until it may be asked; the data sheet's 1.2 ms and the slow rise of the wire
BUDGET_MS = 20                                         # 15 is possible, but then a wall at 2.3 m often counts as a good short distance (ST community 39377)
REST_MS = 200                                          # it would begin the next one by itself after this; we have stopped it long before
FARTHEST = 1.3                                         # m, short mode
GOOD = (9, 19)                                         # measured; measured, but not checked for an echo of the pulse before (see tof_core.py why that is enough)
ADDRESS, LOOPS, WARM, PAD, CLEAR, MODE, READY, RESULT, CLOCK, BOOTED, MODEL = 0x01, 0x08, 0x0B, 0x7F, 0x86, 0x87, 0x31, 0x89, 0xDE, 0xE5, 0x10F
SETTINGS = bytes.fromhex(                              # registers 0x2D to 0x87 as ST sets them
    "0000000102000208000810010100000000ff000f0000000000200b0000020a2100000500000000c8000038ff01000800"
    "0001cc0f01f10d0168008008b8000000000f8900000000000000010f0d0e0e000002c7ff9b000000010000")
SHORT_20MS = {0x4B: "14", 0x5E: "0051", 0x60: "07", 0x61: "006e", 0x63: "05", 0x69: "38", 0x78: "0705", 0x7A: "0606"}       # near things, 20 ms
LIMITS = {0x30: "01", 0x46: "20", 0x64: "01680080"}    # as in SETTINGS: ready means a new answer, and how much noise and how little light still count as good


class Fault(Exception):
    """The sensor cannot be believed any more; the text is for people"""


class Echo(NamedTuple):
    distance: float | None                             # m; None: nothing good came back
    raw: bytes                                         # everything the chip said: distance, strength of the light, noise

    @property
    def light(self) -> float:
        """Million counts a second that came back. The chip wants 1.0 at least (its setting 0x66)"""
        return int.from_bytes(self.raw[15:17], "big") / 128


def pad(row: int, column: int) -> int:
    """The number of a receiver pad; row 0 is the top one in ST's table, seen with the chip's pin 1 at the bottom right"""
    return 128 + 8 * column + row if row < 8 else 127 - 8 * column - (row - 8)


# The four parts we use, each 16 pads by 6 at one edge of the receiver: its middle pad ("right above" the true middle, ST) and its size. Their middles are ten pads
# apart, 12 degrees if the 27 degrees of the whole receiver run from corner to corner. Not the smallest part of 4 x 4 pads, which the placement study took: with it ST reaches
# 0.45 m on dark grey (17 %) in the dark, and our far spot is 0.67 m away. 8 x 8 pads reach 1.19 m, and these are half as many again (data sheet, table 9)
FLAT_WISE, UPRIGHT = 0x5F, 0xF5                        # height - 1, width - 1
ZONES = {"top": bytes([pad(2, 8), FLAT_WISE]), "right": bytes([pad(7, 13), UPRIGHT]), "bottom": bytes([pad(12, 8), FLAT_WISE]), "left": bytes([pad(7, 3), UPRIGHT])}
ACROSS = {"top": "bottom", "bottom": "top", "left": "right", "right": "left"}


class Chip:
    def __init__(self, bus, address: int):
        self.bus, self.address = bus, address

    def write(self, register: int, data: bytes, address: int | None = None) -> None:
        self.bus.write(address or self.address, struct.pack(">H", register) + data)

    def read(self, register: int, n: int, address: int | None = None) -> bytes:
        address = address or self.address
        self.bus.write(address, struct.pack(">H", register))
        data = self.bus.read(address, n)
        if len(data) != n:
            raise OSError(f"{len(data)} bytes instead of {n}")
        return data

    def answers(self, address: int) -> bool:
        try:
            self.read(MODEL, 1, address)
        except OSError:
            return False
        return True

    # ---- once after each reset
    def booted(self) -> bool:
        """At the first address. False while it does not answer yet"""
        try:
            return bool(self.read(BOOTED, 1, FIRST)[0] & 1)
        except OSError:
            return False

    def move_in(self) -> None:
        """From the first address to its own, so that the other sensor can use the first"""
        self._is_one(FIRST)
        self.write(ADDRESS, bytes([self.address]), FIRST)
        self._is_one(self.address)
        if self.answers(FIRST):
            raise Fault("two sensors answered at once: a reset wire is loose")

    def _is_one(self, address: int) -> None:
        model = self.read(MODEL, 2, address)
        if model != b"\xea\xcc":
            raise Fault(f"not a VL53L1X: it says {model.hex()}")

    def settle(self) -> None:
        """Before the first measurement, which only warms it up"""
        self.write(0x2D, SETTINGS)
        self.write(MODE, b"\x40")

    def tune(self) -> None:
        """After it: near things, 20 ms"""
        self.write(MODE, b"\0")
        self.write(CLEAR, b"\1")
        self.write(LOOPS, b"\x09")
        self.write(WARM, b"\0")
        clock = int.from_bytes(self.read(CLOCK, 2), "big") & 0x3FF
        wanted = {r: bytes.fromhex(v) for r, v in (SHORT_20MS | LIMITS).items()} | {0x6C: struct.pack(">I", int(clock * REST_MS * 1.075))}
        for register, value in wanted.items():
            self.write(register, value)
        if not clock or any(self.read(r, len(v)) != v for r, v in wanted.items()):
            raise Fault("it does not keep its settings")

    # ---- one measurement
    def start(self, zone: bytes) -> None:
        self.write(MODE, b"\0")                        # after a failure it may still be at work
        self.write(CLEAR, b"\1")
        self.write(PAD, zone)
        if self.ready():
            raise Fault("it has an answer before it was asked")
        self.write(MODE, b"\x40")

    def ready(self) -> bool:
        return bool(self.read(READY, 1)[0] & 1)

    def take(self, zone: bytes) -> Echo:
        self.write(MODE, b"\0")
        raw = self.read(RESULT, 17)
        if self.read(PAD, 2) != zone:
            raise Fault("it forgot which way to look")
        metres = struct.unpack_from(">h", raw, 13)[0] / 1000
        return Echo(metres if raw[0] & 0x1F in GOOD and 0 < metres <= FARTHEST else None, raw)
