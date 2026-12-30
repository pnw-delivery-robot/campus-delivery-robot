"""The BNO085 over I2C, as the wiring is drawn: the chip's own protocol, SHTP and SH-2. Linux only. Not tested on hardware.

BNO08X data sheet v1.17 (1.3, 5.2) and SH-2 Reference Manual v1.9 (6.5, 7.2). Each parcel: length (2 bytes, the 4 of the head included), channel,
counter, content. We ask for three sums, 100 times a second each: orientation without the compass (steel and motors would bend it), turning
rate, acceleration with gravity.

THE BUS. "If the BNO085 is polled and it has no data to send it will stretch the clock until it has data to send" (data sheet, 1.2.2.2): a question
at the wrong moment holds up the curb sensors on the same two wires. The line that says when data is ready (INT) is not wired, so we wait most of
the time between two sums and only then ask. I2C_TIMEOUT below ends a stretch that never ends. The timeout is the bus's, so it holds for the
curb sensors' program too.
"""
from __future__ import annotations

import fcntl
import os
import struct
import time

from cart_sensors.imu_core import Reading

PATH, ADDRESS = "/dev/i2c-1", 0x4A                     # the Pi's pins 3 and 5; Adafruit's board as it comes (DI not joined)
I2C_TIMEOUT, I2C_SLAVE = 0x0702, 0x0703                # linux/i2c-dev.h
TIMEOUT = 3                                            # x 10 ms for one question; the kernel's own is 1 s
PERIOD_US = 10000
LATENCY = 0.0066                                       # s, typical, from the movement to "data is ready" (figure 6-15, 100 Hz)
REST = 0.006                                           # s from one full set until we ask again: until then the bus is the curb sensors'
RETRY = 0.001                                          # s until the next question when the chip had nothing
WAITED = 0.0015                                        # s: a head that took longer was waited for, so nothing older lies in the chip
BEHIND = 0.03                                          # s without such a wait: the chip holds a queue, and what comes out first is old
FAILS = 5                                              # questions in a row that fail before we give the bus up: single failures are common on I2C
TOGETHER = 0.03                                        # s: rate and acceleration older than this do not belong to the orientation
BIGGEST = 1024                                         # bytes: the greeting has about 280
ORIENTATION, GYRO, ACCEL = 0x08, 0x02, 0x01            # report numbers
SIZES = {0xFB: 5, 0xFA: 5, ORIENTATION: 12, GYRO: 10, ACCEL: 10}
RESET = bytes([5, 0, 1, 0, 1])                         # channel 1, "reset"


class I2cBus:
    def __init__(self, path: str = PATH, address: int = ADDRESS):
        self.fd = os.open(path, os.O_RDWR)
        try:
            fcntl.ioctl(self.fd, I2C_SLAVE, address)
            fcntl.ioctl(self.fd, I2C_TIMEOUT, TIMEOUT)
        except OSError:
            os.close(self.fd)
            raise

    def read(self, n: int) -> bytes:
        return os.read(self.fd, n)

    def write(self, data: bytes) -> None:
        os.write(self.fd, data)

    def close(self) -> None:
        os.close(self.fd)


def ask_for(report: int) -> bytes:
    """Set Feature (figure 78): this report, continuously, every PERIOD_US"""
    return struct.pack("<BBBHIII", 0xFD, report, 0, 0, PERIOD_US, 0, 0)


class I2cReader:
    def __init__(self, bus, clock=time.monotonic, sleep=time.sleep):
        """bus: I2cBus, or a pretend one. Starts the chip anew: 0.3 s. OSError when it does not answer"""
        self.bus, self.clock, self.sleep = bus, clock, sleep
        self.sent, self.latest, self.came = 0, {}, set()
        self.bad = self.failed = 0                     # parcels that made no sense; questions in a row without an answer
        self.next = self.dry = 0.0                     # when to ask again; when the chip last had nothing for us
        self.waits = 0                                 # how often it had nothing since we fell behind
        bus.write(RESET)
        sleep(.3)
        self._order()

    def _order(self) -> None:
        for report in (ORIENTATION, GYRO, ACCEL):
            content = ask_for(report)
            self.bus.write(struct.pack("<HBB", len(content) + 4, 2, self.sent) + content)
            self.sent = (self.sent + 1) % 256

    def read(self) -> list[Reading | str]:
        """What one parcel held, often nothing. Waits 0.05 s at most. OSError when the bus fails"""
        if self.next > (now := self.clock()):
            self.sleep(self.next - now)
        try:
            out = self._ask()
        except OSError:
            self.bad, self.failed, self.next = self.bad + 1, self.failed + 1, self.clock() + RETRY
            if self.failed >= FAILS:
                raise
            return []
        self.failed = 0
        return out

    def _ask(self) -> list[Reading | str]:
        began = self.clock()
        head = self.bus.read(4)
        now = self.clock()
        length, channel, _ = struct.unpack("<HBB", head)
        length &= 0x7FFF                               # the top bit: this goes on from the read before
        if length == 0x7FFF:
            raise OSError("the bus says only ones: the chip is gone or upside down")
        if now - self.dry > BEHIND:                    # also when the computer stood still in the middle of a question
            self.waits, self.came = 0, set()
        if length <= 4 or now - began > WAITED:
            self.waits, self.dry = self.waits + 1, now
        if length <= 4:
            self.next = now + RETRY
            return []
        if length > BIGGEST or channel > 5:
            self.bad += 1
            return []
        parcel = self.bus.read(length)
        if len(parcel) != length or (parcel[0] | parcel[1] << 8) & 0x7FFF != length or parcel[2] != channel:
            self.bad += 1                              # half a parcel, or two mixed up
            return []
        return self._open(channel, parcel[4:], now)

    def _open(self, channel: int, content: bytes, now: float) -> list[Reading | str]:
        if channel in (0, 1) or channel == 2 and content[0] == 0xF1 and content[2:3] == b"\x84":
            self.latest = {}                           # its greeting, "reset complete" or "initialized": it has forgotten what we asked for
            self._order()
            return ["the chip started anew"]
        return self._reports(content, now) if channel == 3 else []

    def _reports(self, content: bytes, now: float) -> list[Reading | str]:
        out, at, ago = [], 0, 0
        while at < len(content):
            report = content[at]
            size = SIZES.get(report, len(content))     # one we did not ask for: we cannot know where it ends
            piece = content[at:at + size]
            if report not in SIZES or len(piece) < size:
                self.bad += 1
                break
            at += size
            if report in (0xFB, 0xFA):                 # 0.0001 s before "data is ready"
                ago += struct.unpack_from("<i", piece, 1)[0] * (1 if report == 0xFB else -1)
                continue
            late = ago + ((piece[2] >> 2) << 8 | piece[3])
            when = now - LATENCY - max(0, late) * 1e-4
            numbers = struct.unpack_from("<4h" if report == ORIENTATION else "<3h", piece, 4)
            if report in self.came or len(self.came) == 2:
                self.came, self.next = set(), self.dry + REST        # a full set, or one of the three is missing
            else:
                self.came.add(report)
            self.latest[report] = (when, numbers)
            if report == ORIENTATION:
                x, y, z, w = (v / 16384 for v in numbers)
                out.append(Reading(when, piece[1], (w, x, y, z), self._with(GYRO, when, 512), self._with(ACCEL, when, 256)))
        return out if self.waits > 1 else []           # the first wait may have been the computer's own

    def _with(self, report: int, when: float, scale: int):
        then, numbers = self.latest.get(report, (-1.0, None))
        return tuple(v / scale for v in numbers) if numbers and abs(when - then) < TOGETHER else None

    def close(self) -> None:
        self.bus.close()
