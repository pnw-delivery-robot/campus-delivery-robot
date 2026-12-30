"""The BNO085 over one serial wire: its "UART-RVC" mode, made for robot vacuum cleaners. Not tested on hardware.

The chip speaks by itself, 100 times a second, 19 bytes at 115200 baud, and takes no orders (BNO08X data sheet v1.17, 1.2.5):
AA AA, a counter, yaw, pitch, roll (0.01 degree), acceleration x, y, z (0.001 g), 3 bytes we don't read, a sum over the 16 bytes before it.
Low byte first. It has no turning rate. After a reset it says a few lines of text that begin with %, and its yaw is 0 again.

PITCH AND ROLL. The data sheet's words say pitch turns about y and roll about x. Its own example message says the other way round: roll 20.85
degrees goes with -0.371 g along x. The maker's program (github.com/ceva-dsp/sh2, euler.c) agrees with the example, and so do we: yaw about z,
then pitch about x, then roll about y. To be checked on the bench (docs/tilt-sensor.md), and imu_core.py stays silent when gravity says otherwise.

WHICH WAY YAW COUNTS IS OPEN. The same euler.c gives a yaw that FALLS when the chip turns left, as a compass does; the data sheet's words and its example (0.01
degree) don't settle it. NOTHING HERE CAN NOTICE IF IT IS TAKEN WRONGLY: gravity says nothing about yaw, and the cart would believe that it turns right when
it turns left. So this reader refuses to start until somebody has turned the board by hand and says which way it counts (yaw_left, 1 or -1).
"""
from __future__ import annotations

import math
import struct
import time

from cart_sensors.imu_core import G, Reading, about, product
from cart_sensors.serial_port import SerialPort

BAUD, SIZE, PERIOD = 115200, 19, 0.01
NOT_CHECKED = "nobody has checked yet which way yaw counts: turn the board left by hand and start with yaw_left:=1 if yaw grows, -1 if it falls"
HEAD = b"\xaa\xaa"
FIELDS = struct.Struct("<B6h")
LATENCY = 0.0066 + SIZE * 10 / BAUD                    # s from the movement to the last byte: the data sheet's typical 6.6 ms for this sum at 100 Hz (figure 6-15; for this mode a guess) and the wire
STALL = 0.1                                            # s between two looks at the port: whatever waits there now may be old


class Parser:
    """Bytes in any pieces -> what the chip said, in order: (counter, q, acceleration) or a sentence about a restart"""

    def __init__(self, yaw_left: int):
        """yaw_left: 1 when yaw grows while the board, lying flat, is turned left; -1 when it falls. ValueError otherwise"""
        if yaw_left not in (1, -1):
            raise ValueError(NOT_CHECKED)
        self.yaw_left = yaw_left
        self.rest, self.text, self.bad = b"", b"", 0   # bad: messages with a wrong sum or impossible angles

    def feed(self, data: bytes) -> list[tuple | str]:
        out, buf = [], self.rest + data
        while True:
            at = buf.find(HEAD)
            skipped = buf[:at] if at >= 0 else buf[:-1]
            if skipped and self._is_greeting(skipped):
                out.append("the chip started anew")
            buf = buf[len(skipped):]
            if at < 0 or len(buf) < SIZE:
                break
            message = self._message(buf[:SIZE])
            if message:
                out.append(message)
            else:
                self.bad += 1
            buf = buf[SIZE if message else 1:]         # a wrong one may only have begun at the wrong place
        self.rest = buf
        return out

    def _is_greeting(self, skipped: bytes) -> bool:
        self.text = (self.text + skipped)[-80:]
        found = b"%Hillcrest" in self.text or b"%SW Ver" in self.text
        if found:
            self.text = b""
        return found

    def _message(self, m: bytes) -> tuple | None:
        if sum(m[2:18]) & 255 != m[18]:
            return None
        count, yaw, pitch, roll, *accel = FIELDS.unpack_from(m, 2)
        if abs(yaw) > 18000 or abs(pitch) > 9000 or abs(roll) > 18000:
            return None
        z, x, y = (math.radians(a / 100) for a in (yaw, pitch, roll))
        return count, product(product(about(2, self.yaw_left * z), about(0, x)), about(1, y)), tuple(a * G / 1000 for a in accel)


class RvcReader:
    def __init__(self, path: str, yaw_left: int):
        """OSError when the port is missing or taken"""
        self.parser, self.looked = Parser(yaw_left), time.monotonic()
        self.port, self.wait = SerialPort(path, BAUD, wait=.02), .02

    def read(self) -> list[Reading | str]:
        """What came since the last call, waiting 0.02 s at most. OSError when the port is gone"""
        data = self.port.read(SIZE - len(self.parser.rest) if len(self.parser.rest) < SIZE else SIZE)
        self.port.wait = 0.0                           # and all that is there already: only the last one is new
        data += self.port.read(4096)
        self.port.wait = self.wait
        now = time.monotonic()
        late, self.looked = now - self.looked > STALL, now
        if late:                                       # the computer stood still: the port holds the oldest bytes and dropped the newest
            self.port.flush_input()
            self.parser.rest = b""
            return []
        said = self.parser.feed(data)
        when, out = now - LATENCY, []
        for s in reversed(said):
            if isinstance(s, tuple):
                count, q, accel = s
                out.append(Reading(when, count, q, None, accel))
                when -= PERIOD
            else:
                out.append(s)
        return out[::-1]

    def close(self) -> None:
        self.port.close()
