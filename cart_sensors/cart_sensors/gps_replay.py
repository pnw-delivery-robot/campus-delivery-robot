"""A recording of a GPS receiver's bytes, played back as if it were the port. ROS-free; tested in test/test_gps.py.

It has read(), write() and close() like serial_port.SerialPort. The bytes come out at the pace of the receiver's own clock, gaps and rubbish included.
"""
from __future__ import annotations

import re
import time
from collections.abc import Callable
from itertools import pairwise
from pathlib import Path

from cart_sensors.nmea import day_seconds

GGA = re.compile(rb"\$G[A-Z]GGA,(\d{6}(?:\.\d*)?),")
LONGEST_GAP = 3600.0                                   # s: a longer one, or time running backwards, is another recording behind the first


class Replay:
    def __init__(self, path: str, clock: Callable[[], float] = time.monotonic):
        data = Path(path).read_bytes()
        marks = [(m.start(), day_seconds(m[1].decode())) for m in GGA.finditer(data)]
        if not marks:
            raise ValueError(f"{path}: no GGA sentence with a time in it")
        ends = [q[0] for q in marks[1:]] + [len(data)]
        due, self.parts = 0.0, [(0.0, data[:ends[0]])]                               # (s after the start, bytes)
        for (a, b), at, end in zip(pairwise(marks), ends, ends[1:]):
            step = (b[1] - a[1]) % 86400
            due += step if step < LONGEST_GAP else .2
            self.parts.append((due, data[at:end]))
        self.clock, self.began, self.next = clock, clock(), 0

    @property
    def over(self) -> bool:
        return self.next == len(self.parts)

    def read(self, n: int) -> bytes:
        """All that is due, whatever n says"""
        del n
        out, now = b"", self.clock() - self.began
        while not self.over and self.parts[self.next][0] <= now:
            out += self.parts[self.next][1]
            self.next += 1
        return out

    def write(self, data: bytes) -> None:
        """A recording does not listen"""

    def close(self) -> None:
        """Nothing is open"""
