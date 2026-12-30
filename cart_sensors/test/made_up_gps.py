"""A made-up LG290P: sentences as it would send them along the campus route. No hardware, no ROS; the same seed gives the same bytes.

It says nothing about how good a real receiver is: the size of the errors is taken from the exam's guesses.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from cart_sensors.gps_fix import ORIGIN, PER_DEGREE
from cart_sensors.nmea import sentence

ROOT = Path(__file__).resolve().parents[2]
WALK = (-52.5, 13.5), (-66.9, 5.3), (-73.4, -10.8), (-73.4, -30.3), (-68.0, -89.2), (-68.0, -268.1), (-76.9, -289.8)       # m: the stops of docs/survey/
SPEED = 0.55                                           # m/s
NOON = 12 * 3600.0


def along(seconds: float, walk=WALK, speed: float = SPEED) -> np.ndarray:
    """Where the cart is after so many seconds; it stands at the end"""
    left = seconds * speed
    for a, b in zip(np.array(walk, float), np.array(walk[1:], float)):
        long = np.hypot(*(b - a))
        if left <= long:
            return a + (b - a) * left / long
        left -= long
    return np.array(walk[-1], float)


def _angle(degrees: float, width: int) -> str:
    whole = int(abs(degrees))
    return f"{whole:0{width}d}{(abs(degrees) - whole) * 60:011.8f}"


def clock_text(utc: float) -> str:
    ms = round(utc * 1000) % 86400000
    return f"{ms // 3600000:02d}{ms // 60000 % 60:02d}{ms // 1000 % 60:02d}.{ms % 1000:03d}"


def epoch(utc: float, place, quality: int = 4, own: float | None = .014, age: float = 1.2, satellites: int = 24, station: str = "0123") -> bytes:
    """One fix: GGA, GST and PQTMEPE. place: x, y as the map formula reads them, without any shift"""
    lon, lat = ORIGIN[1] + place[0] / PER_DEGREE[0], ORIGIN[0] + place[1] / PER_DEGREE[1]
    at, since = clock_text(utc), f"{age:.1f},{station}" if quality in (4, 5) else ","
    if quality == 0:
        return sentence(f"GNGGA,{at},,,,,0,00,99.99,,M,,M,,") + sentence(f"GNGST,{at},,,,,,,")
    out = sentence(f"GNGGA,{at},{_angle(lat, 2)},N,{_angle(lon, 3)},W,{quality},{satellites},0.60,181.250,M,-33.900,M,{since}")
    if own is not None:
        out += sentence(f"GNGST,{at},0.9,{own:.3f},{own:.3f},0.0,{own:.3f},{own:.3f},{2 * own:.3f}")
        out += sentence(f"PQTMEPE,2,{own:.3f},{own:.3f},{2 * own:.3f},{own * math.sqrt(2):.3f},{own * math.sqrt(6):.3f}")
    return out


def drive(seconds: float, rate: float = 5, seed: int = 1, noise: float = .014, start: float = NOON, **more) -> list[tuple[float, np.ndarray, bytes]]:
    """(UTC, where it really is, bytes) of each fix"""
    g = np.random.default_rng(seed)
    times = np.arange(round(seconds * rate)) / rate
    return [((start + t) % 86400, along(t), epoch(start + t, along(t) + g.normal(size=2) * noise, **more)) for t in times]


def origin_of_the_map() -> tuple[float, float]:
    lat, lon = json.loads((ROOT / "worlds_src/pnw_hammond_osm.json").read_text(encoding="utf-8"))["origin_latlon"]
    return lat, lon
