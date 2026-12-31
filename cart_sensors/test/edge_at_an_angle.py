"""Does the cart stop in time at an edge that it meets at an angle? Sums on paper: straight flat ground, the made-up beam, curb_detector's own rules, no real sensor and no real brake.

    python test/edge_at_an_angle.py

Each sensor stands 0.15 m from the middle and looks straight ahead (TURN 0), but the tyre that goes over first stands 0.28 m from the middle. The flatter the angle, the later the news:
at 75 degrees off square the tyre is at the edge, beyond that over it. Turned OUTWARD they catch it, but miss holes in the casters' track.
"""
from __future__ import annotations

import math
import random
import sys
from pathlib import Path
from statistics import median

if __name__ == "__main__":
    import conftest  # noqa: F401 - it finds the packages

sys.path.append(str(Path(__file__).resolve().parents[2] / "cart_perception"))
from cart_perception import core as stop  # noqa: E402 - the path comes first
from cart_sensors import tof_core as core  # noqa: E402 - the same
from cart_sensors import vl53l1x  # noqa: E402 - the same
from fake_tof import OFFSET, PITCH, TURN, Z, beam  # noqa: E402 - the same

SENSOR_X, SENSOR_Y, TYRE = 0.152, 0.150, 0.277         # m from under the axle's middle (params/cart.yaml)
SPEED, BRAKE = 0.55, 0.8                               # m/s; m/s2 as cart_perception assumes, measured by nobody
OUTWARD = 0.3142                                       # rad, 18 degrees: tried on 31 Dec 2026
ROUND, LATE = 0.054, 0.10                              # s between two pairs; from the last measurement to the motors: read, sent, decided at the monitor's next 0.05 s, sent


def left_over(degrees: float, drop: float, seed: int, tilt: float = 0.0, turn: float = TURN) -> float:
    """m from the tyre that is first to the edge when the cart stands. Negative: it is over. tilt: rad the cart's nose is down; turn: rad each sensor looks outward"""
    rng, tan = random.Random(seed), math.tan(math.radians(degrees))
    down = PITCH + OFFSET, PITCH - OFFSET
    rules = core.Rules(core.Mount(core.Flat("top", *core.expected(Z, PITCH, OFFSET)), Z, PITCH, OFFSET))
    near, slopes = 1.5 + rng.random() * SPEED * ROUND, []
    while near > 0:                                    # near: the first tyre to the edge, straight ahead
        edge = (near + (TYRE - SENSOR_Y) * tan - SENSOR_X) / (math.cos(turn) + math.sin(turn) * tan)     # along the sensor's own line over the ground
        reads = [beam(a + tilt, lambda x, e=edge: 0.0 if x < e else -drop) for a in down]
        echoes = [vl53l1x.Echo(r + rng.gauss(0, .005) if r < vl53l1x.FARTHEST else None, b"") for r in reads]
        if pair := rules.pair(0.0, echoes, 0.0):
            slope = stop.tof_slope(pair.near, pair.far, Z, PITCH, OFFSET)
            low = stop.tof_near_height(pair.near, Z, PITCH, OFFSET) < -.08
            slopes = [*slopes[-2:], math.inf if slope is None or low else slope]
            if len(slopes) == 3 and stop.classify_slope(None if median(slopes) == math.inf else median(slopes)) == "drop":
                return near - SPEED * LATE - SPEED**2 / 2 / BRAKE
        near -= SPEED * ROUND
    return -math.inf


def worst(degrees: float, drop: float, tilt: float = 0.0, turn: float = TURN) -> float:
    return min(left_over(degrees, drop, seed, tilt, turn) for seed in range(12))


if __name__ == "__main__":
    for look in (TURN, OUTWARD):
        print(f"looking {math.degrees(look):.0f} degrees outward\ndegrees off square on | m left at a drop of 10 cm | 12 cm | 15 cm")
        for angle in (0, 30, 45, 60, 70, 75, 80, 85, 87):
            print(f"{angle:5} | " + " | ".join(f"{worst(angle, d, turn=look):.2f}" for d in (.10, .12, .15)))
