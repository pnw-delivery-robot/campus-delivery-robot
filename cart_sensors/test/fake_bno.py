"""A made-up BNO085, for both wires. Its bytes follow the data sheets; its movements and noise are ours. Nothing here was recorded from a real chip."""
from __future__ import annotations

import math
import random
import struct

from cart_sensors.imu_core import G, Reading, about, back, product, turn

GREETING = b"%Hillcrest Labs 10003608\r\n%SW Ver 3.2.x\r\n%(c) 2017 Hillcrest Laboratories, Inc.\r\n"


def attitude(yaw: float, pitch: float, roll: float):
    """rad, in the chip's own order: about z, then x, then y (imu_rvc.py)"""
    return product(product(about(2, yaw), about(0, pitch)), about(1, roll))


class Cart:
    """Where the chip points at time t: a slow curve on a slight slope, or standing still. Seeded noise on the acceleration."""

    def __init__(self, seed: int, moving: bool = True):
        self.noise, self.moving = random.Random(seed), moving

    def angles(self, t: float) -> tuple[float, float, float]:
        if not self.moving:
            return .4, .01, -.02
        return .5 * t, .03 + .02 * math.sin(3 * t), -.02 + .02 * math.sin(5 * t)

    def accel(self, t: float) -> tuple[float, float, float]:
        up = turn(back(attitude(*self.angles(t))), (0.0, 0.0, G))
        return tuple(v + self.noise.gauss(0, .3 if self.moving else .01) for v in up)

    def reading(self, i: int, start: float = 0.0) -> Reading:
        t = i / 100
        return Reading(start + t, i % 256, attitude(*self.angles(t)), None, self.accel(t))


def rvc(count: int, angles, accel) -> bytes:
    """One message of the serial mode. angles: yaw, pitch, roll in rad"""
    yaw = math.remainder(angles[0], 2 * math.pi)
    body = struct.pack("<B6h3x", count % 256, *(round(math.degrees(a) * 100) for a in (yaw, *angles[1:])), *(round(a / G * 1000) for a in accel))
    return b"\xaa\xaa" + body + bytes([sum(body) & 255])


class Clock:
    def __init__(self):
        self.t = 100.0

    def __call__(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += max(0.0, seconds)


class Hub:
    """The chip on the I2C bus: greeting, orders, a queue of parcels. stretches: with nothing to send it holds the clock, as the BNO085's data sheet says"""

    def __init__(self, cart: Cart, clock, sleep, stretches: bool = True):
        self.cart, self.clock, self.sleep, self.stretches = cart, clock, sleep, stretches
        self.queue, self.wanted, self.made, self.held = [], set(), 0, 0.0      # held: s that the bus was held up
        self.dead = self.half = False
        self.speed = 400000                            # bit/s of the bus
        self.counts = {}

    def reset(self) -> None:
        self.wanted, self.counts = set(), {}
        self.queue = [(0, bytes(276)), (1, b"\x01"), (2, b"\xf1\x00\x84" + bytes(13))]

    def _make(self) -> None:
        """What the chip measured until now"""
        now = int(self.clock() * 100)
        for i in range(max(self.made, now - 60) + 1, now + 1):               # its queue is not endless: our guess
            t = i / 100
            q, rate = attitude(*self.cart.angles(t)), (0.0, 0.0, .5 if self.cart.moving else 0.0)
            w, x, y, z = q
            for report, values, scale in ((8, (x, y, z, w), 16384), (2, rate, 512), (1, self.cart.accel(t), 256)):
                if report in self.wanted:
                    n = self.counts[report] = (self.counts.get(report, -1) + 1) % 256
                    numbers = struct.pack(f"<{len(values)}h", *(max(-32768, min(32767, round(v * scale))) for v in values))
                    self.queue.append((3, b"\xfb\x00\x00\x00\x00" + bytes([report, n, 3, 0]) + numbers))
        self.made = max(self.made, now)

    def read(self, n: int) -> bytes:
        self._make()
        if self.dead:
            self.sleep(.03)
            raise TimeoutError(110, "Connection timed out")
        if not self.queue and self.stretches:
            began = self.clock()
            while not self.queue and self.clock() - began < .03:
                self.sleep(.0005)
                self._make()
            self.held += self.clock() - began
            if not self.queue:
                raise TimeoutError(110, "Connection timed out")
        self.sleep(n * 9 / self.speed + .00005)
        if not self.queue:
            return bytes(n)
        channel, content = self.queue[0]
        parcel = struct.pack("<HBB", len(content) + 4, channel, 0) + content
        if n > 4:
            self.queue.pop(0)
            return parcel[:n // 2] if self.half else parcel[:n]
        return parcel[:n]

    def write(self, data: bytes) -> None:
        if self.dead:
            raise OSError(121, "Remote I/O error")
        if data[2] == 1 and data[4] == 1:
            self.reset()
        elif data[2] == 2 and data[4] == 0xFD and struct.unpack_from("<I", data, 9)[0] == 10000:
            self.made = self.made if self.wanted else int(self.clock() * 100)
            self.wanted.add(data[5])

    def close(self) -> None:
        pass
