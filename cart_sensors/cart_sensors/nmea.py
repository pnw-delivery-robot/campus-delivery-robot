"""What a GPS receiver says: lines of text with a checksum ("NMEA"). ROS-free; tested in test/test_gps.py. Not tested on hardware.

In: the bytes as they come from the port, cut anywhere, with rubbish and corrections in between. Out: the fields of each whole, undamaged sentence.
"""
from __future__ import annotations

import math
import re
from functools import reduce
from operator import xor
from typing import NamedTuple

SENTENCE = re.compile(rb"\$([^$*\r\n]{5,250})\*([0-9A-Fa-f]{2})\r?$")
LONGEST = 1024                                         # bytes without a line's end that are kept: more is no text


class Gga(NamedTuple):
    """One fix, as the receiver gives it"""
    clock: float                                       # s of the day, UTC, when it was measured
    lat: float                                         # degrees, north and east are positive
    lon: float
    digits: tuple[str, str]                            # latitude and longitude as they were written
    quality: int                                       # 1 plain, 2 by satellite or rough corrections, 4 fixed, 5 float
    satellites: int
    height: float                                      # m above the ellipsoid; NaN when it does not say
    corrections_age: float                             # s; NaN when it does not say
    station: str                                       # which base station the corrections are from, or ""


def sentence(text: str) -> bytes:
    """`text` as the receiver wants to hear it: with $, checksum and line end"""
    return b"$%b*%02X\r\n" % (text.encode("ascii"), reduce(xor, text.encode("ascii")))


class Lines:
    """Puts the bytes together to sentences again"""
    def __init__(self):
        self.rest, self.damaged = b"", 0               # damaged: lines that were no whole sentence, since the start

    def feed(self, data: bytes) -> list[list[str]]:
        *lines, rest = (self.rest + data).split(b"\n")
        self.rest = rest[-LONGEST:]
        out = []
        for line in lines:
            m = SENTENCE.search(line)
            if m and reduce(xor, m[1]) == int(m[2], 16):
                out.append(m[1].decode("latin-1").split(","))
            elif line.strip():
                self.damaged += 1
        return out


def number(text: str) -> float:
    """NaN for anything that is no plain number, "nan" and "1e5" too"""
    return float(text) if re.fullmatch(r"-?\d+(\.\d*)?|-?\.\d+", text) else math.nan


def _degrees(text: str, side: str, sides: str, most: int) -> float:
    """"4135.0605", "N" -> 41.584342: the last two digits before the point begin the minutes"""
    value = number(text)
    if side not in tuple(sides) or not value >= 0:
        return math.nan
    whole, minutes = divmod(value, 100)
    if minutes >= 60 or whole + minutes / 60 > most:
        return math.nan
    return (whole + minutes / 60) * (1 if side == sides[0] else -1)


def day_seconds(text: str) -> float:
    """"123519.200" -> 45319.2"""
    if not re.fullmatch(r"\d{6}(\.\d*)?", text) or int(text[:2]) > 23 or int(text[2:4]) > 59 or int(text[4:6]) > 60:
        return math.nan
    return int(text[:2]) * 3600 + int(text[2:4]) * 60 + float(text[4:])


def read_gga(f: list[str]) -> Gga | None:
    """None: this sentence holds no place"""
    if len(f) < 15:
        return None
    clock, lat, lon, quality = day_seconds(f[1]), _degrees(f[2], f[3], "NS", 90), _degrees(f[4], f[5], "EW", 180), number(f[6])
    if not all(map(math.isfinite, (clock, lat, lon, quality))) or quality == 0:
        return None
    satellites = number(f[7])
    return Gga(clock, lat, lon, (f[2], f[4]), int(quality), int(satellites) if satellites >= 0 else 0, number(f[9]) + number(f[11]), number(f[13]), f[14])


def read_estimate(f: list[str]) -> tuple[float, float] | None:
    """How far off the receiver takes itself to be, east and north in m, from GST or Quectel's PQTMEPE. None: not such a sentence, or it says nothing"""
    if f[0] == "PQTMEPE" and len(f) == 7 and f[1] == "2":
        north, east = number(f[2]), number(f[3])
    elif f[0][2:] == "GST" and len(f) >= 9:
        north, east = number(f[6]), number(f[7])
    else:
        return None
    return (east, north) if east > 0 and north > 0 else None          # 0.0: older firmware writes too few digits, and no fix is perfect


def is_rtcm(data: bytes) -> bool:
    """Begins like a correction message (RTCM 3). Keeps text, such as an error page or a command, out of the receiver."""
    return len(data) > 5 and data[0] == 0xD3 and data[1] < 4
