"""Ordinary code, which has to pass without one finding."""

import math


def braking_distance(speed: float, deceleration: float) -> float:
    """Metres to a stop from `speed` (m/s)."""
    if deceleration <= 0:
        raise ValueError("deceleration must be positive")
    return speed**2 / (2 * deceleration)


def heading(start: tuple[float, float], end: tuple[float, float]) -> float:
    return math.atan2(end[1] - start[1], end[0] - start[0])


print(braking_distance(1.0, 2.5), heading((0, 0), (1, 1)))
