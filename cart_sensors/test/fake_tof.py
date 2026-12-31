"""Two made-up VL53L1X on one made-up I2C bus, and the ground in front of a made-up cart. The registers are those ST's driver uses; times, light and noise are ours.
Nothing here was recorded from a real chip, so a wrong reading of the maker's papers would pass here too."""
from __future__ import annotations

import math
import random
import struct
from collections.abc import Callable

Z, PITCH, OFFSET, TURN = 0.250, 0.4887, math.radians(6), 0.3142      # params/cart.yaml, checked in test_tof.py
FIRST, OVERHEAD, BOOT = 0x29, 0.004, 0.0012            # s: what a measurement takes besides its budget; until it answers after power on


class Clock:
    """A clock that only moves when somebody waits"""

    def __init__(self):
        self.now = 100.0

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.now += max(0.0, seconds)


def beam(down: float, ground: Callable[[float], float], z: float = Z) -> float:
    """m along a beam that looks `down` rad under level from z over the wheels' ground, until it meets ground(m ahead of the sensor). inf: it never does"""
    r, step = 0.0, .004
    while r < 6:
        r += step
        if z - r * math.sin(down) <= ground(r * math.cos(down)):
            return r - step / 2
    return math.inf


class FakeChip:
    def __init__(self, seed: int, turned: int = 0, tilt: float = 0.0, per_pad: float = 1.2):
        """turned: 0 to 3 quarter turns of the board; tilt: rad the bracket looks too far down; per_pad: degrees from one pad to the next"""
        self.noise, self.turned, self.tilt, self.per_pad = random.Random(seed), turned, tilt, per_pad
        self.ground: Callable[[float], float] = lambda _ahead: 0.0
        self.faults: set[str] = set()                  # dead, mute, frozen, dark, ones, zeros, loose, ready, dirt, zone
        self.on, self.address, self.woke = True, FIRST, 0.0
        self.reset(0.0)

    def reset(self, now: float) -> None:
        """Power on: the settings, its address and its zone are forgotten"""
        self.address, self.woke, self.memory, self.at = FIRST, now, bytearray(0x200), 0
        self.memory[0x10F:0x112], self.memory[0xDE:0xE0], self.memory[0xE5] = b"\xea\xcc\x10", b"\x02\x9d", 3
        self.began: float | None = None
        self.answers: dict[int, bytes] = {}

    def hold(self) -> None:
        if "loose" not in self.faults:
            self.on = False

    def let_go(self, now: float) -> None:
        if not self.on:
            self.on = True
            self.reset(now)

    def hears(self, address: int, now: float) -> bool:
        return self.on and address == self.address and now - self.woke > BOOT and "dead" not in self.faults

    # ---- what the bus does to it
    def write(self, data: bytes, now: float) -> None:
        self._go_on(now)
        self.at, data = struct.unpack(">H", data[:2])[0], data[2:]
        for i, value in enumerate(data):
            self._store(self.at + i, value, now)

    def _store(self, register: int, value: int, now: float) -> None:
        if register == 0x7F and "zone" in self.faults:
            return                                     # the write that says where to look is lost
        self.memory[register] = value
        if register == 0x01:
            self.address = value & 0x7F
        elif register == 0x86 and value & 1:
            self.memory[0x31] &= 0xFE
        elif register == 0x87:
            self.began = now if value & 0x40 else None
            self.zone, self.size = self.memory[0x7F], self.memory[0x80]          # read when a measurement begins, as ST says
            self.wait = 0.0

    def read(self, n: int, now: float) -> bytes:
        self._go_on(now)
        if "ready" in self.faults:
            self.memory[0x31] |= 1
        out = bytes(self.memory[self.at:self.at + n])
        return b"\xff" * n if "ones" in self.faults else bytes(n) if "zeros" in self.faults else out

    def _go_on(self, now: float) -> None:
        """Finishes what has had its time since the last call, and begins the next one by itself, as the chip does while nobody stops it"""
        while self.began is not None and "mute" not in self.faults:
            budget = {b"\x00\x51": .020}.get(bytes(self.memory[0x5E:0x60]), .100)
            if now < self.began + self.wait + budget + OVERHEAD:
                return
            done = self.began + self.wait
            self._measure()
            pause = struct.unpack(">I", self.memory[0x6C:0x70])[0] / 1.075 / 669 / 1000
            self.began, self.wait = done, max(pause, budget + OVERHEAD)
            self.zone, self.size = self.memory[0x7F], self.memory[0x80]

    def looks(self) -> float:
        """rad under level for the zone it uses now"""
        zone = self.zone
        row, column = (zone % 8, (zone - 128) // 8) if zone >= 128 else (8 + 7 - zone % 8, 15 - zone // 8)
        off = [row + 1 - 8, column - 8]                # pads from the middle, down the table and to the right
        if self.size == 0xFF:
            off = [0, 0]
        for _ in range(self.turned):
            off = [off[1], -off[0]]
        return PITCH + self.tilt - math.radians(self.per_pad * off[0])           # turned 0: the table's top looks down

    def _measure(self) -> None:
        r = beam(self.looks(), self.ground)
        if "dirt" in self.faults:
            r = .20
        light = min(60.0, .8 / r**2) if math.isfinite(r) else 0.0       # MCPS; the chip wants 1
        good = light > 1 and "dark" not in self.faults and r < 1.4
        mm = round(1000 * r + self.noise.gauss(0, 3)) if good else self.noise.randint(0, 3000)
        strength = max(0, round(128 * light + self.noise.gauss(0, 4)))
        raw = struct.pack(">BBBHHHHHhH", 9 if good else 4, 0, 0, 0x1000 + self.noise.randint(0, 9), strength, self.noise.randint(100, 160),
                          self.noise.randint(40, 90), 0, max(-9, mm), strength)
        if "frozen" not in self.faults or self.zone not in self.answers:         # stuck: each zone says what it said last
            self.answers[self.zone] = raw
        self.memory[0x89:0x89 + 17] = self.answers[self.zone]
        self.memory[0x31] |= 1


class FakeBus:
    """Both chips on the same two wires, at 400 kHz. Whatever two chips say at once comes out as the AND of both, as on the real wires"""

    def __init__(self, chips: dict[str, FakeChip], clock: Callable[[], float], sleep: Callable[[float], None]):
        self.chips, self.clock, self.sleep, self.hangs, self.bytes = chips, clock, sleep, False, 0

    def _who(self, address: int, n: int) -> list[FakeChip]:
        if self.hangs:
            self.sleep(.03)
            raise TimeoutError(110, "the wires hang")
        self.bytes += n + 1
        self.sleep((n + 1) * 9 / 4e5 + 5e-5)
        if not (who := [c for c in self.chips.values() if c.hears(address, self.clock())]):
            raise OSError(121, "Remote I/O error")
        return who

    def write(self, address: int, data: bytes) -> None:
        for chip in self._who(address, len(data)):
            chip.write(data, self.clock())

    def read(self, address: int, n: int) -> bytes:
        said = [chip.read(n, self.clock()) for chip in self._who(address, n)]
        return bytes(a & b for a, b in zip(said[0], said[-1]))

    def close(self) -> None:
        pass


class FakePins:
    def __init__(self, chips: dict[str, FakeChip], clock: Callable[[], float]):
        self.chips, self.clock = chips, clock
        for side in chips:
            self.hold(side)

    def hold(self, side: str) -> None:
        self.chips[side].hold()

    def let_go(self, side: str) -> None:
        self.chips[side].let_go(self.clock())
