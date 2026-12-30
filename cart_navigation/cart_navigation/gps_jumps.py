"""Was that jump in GPS the cart, or the receiver? ROS-free, tested in test/test_gps_jumps.py.

A receiver that claims centimetres can be metres off for a while. It then jumps away from the place, or jumps back to it. Between two fixes 0.2 s
apart the cart cannot move half a metre more than its wheels say, so a jump always means that GPS is wrong on one side of it. Which side is settled
once, by where the cart was up to 45 s ago and what wheels and gyro say it did since. If that does not settle it, nothing here does."""
from __future__ import annotations

import math
from collections import deque

import numpy as np

JUMP, TOGETHER = 0.35, 0.45                            # m more than the wheels say; s between two fixes of one piece
EVERY, OLDEST = 2.0, 45.0                              # s of driving between two places that are remembered, and how long: standing makes nothing older
OFF, PER_METRE = 0.25, 0.025                           # m that the remembered place can be off, and how much more for each metre driven
CLEARLY = 0.15                                         # m by which one side of a jump has to lie nearer to the remembered place
AWAY, BACK, AGAIN, UNSETTLED = "GPS jumped away", "GPS jumped back", "GPS agrees again", "GPS jumped, unsettled"


class GpsJumps:
    def __init__(self):
        self.places: deque[tuple[float, np.ndarray, np.ndarray, float]] = deque()      # (s driven, x y heading, the same by wheels and gyro alone, m driven)
        self.last: tuple[float, np.ndarray, np.ndarray] | None = None                  # (when, where GPS put the cart, wheels)
        self.wrong = False                             # GPS is off since its last jump

    def remember(self, moving: float, place: np.ndarray, wheels: np.ndarray, driven: float) -> None:
        """Call it while the place is sure."""
        if not self.places or moving - self.places[-1][0] >= EVERY:
            self.places.append((moving, place[:3].copy(), wheels.copy(), driven))

    def forget(self) -> None:
        """The cart was found somewhere else: what was remembered is wrong."""
        self.places.clear()

    def by_wheels(self, moving: float, wheels: np.ndarray, driven: float) -> tuple[np.ndarray, float] | None:
        """Where the oldest remembered place and the wheels since put the cart, and how far off that can be"""
        while self.places and moving - self.places[0][0] > OLDEST:
            self.places.popleft()
        if not self.places:
            return None
        _, place, then, m = self.places[0]
        return place[:2] + _in_map(wheels[:2] - then[:2], place[2] - then[2]), OFF + PER_METRE * (driven - m)

    def fix(self, t: float, moving: float, cart: np.ndarray, heading: float, wheels: np.ndarray, driven: float) -> str:
        """t, moving: s since the start, and s driven; cart: where a fix that claims centimetres puts the cart; heading: of the estimate.
        -> AWAY, BACK or UNSETTLED at a jump, AGAIN when it comes back after a gap where the wheels lead to, else nothing"""
        last, self.last = self.last, (t, cart.copy(), wheels.copy())
        if last is None:
            return ""
        if t - last[0] > TOGETHER:                     # nobody saw what happened in between
            self.wrong, known = False, self.by_wheels(moving, wheels, driven)
            return AGAIN if known is not None and math.dist(known[0], cart) <= known[1] else ""
        before = last[1] + _in_map(wheels[:2] - last[2][:2], heading - wheels[2])
        if math.dist(before, cart) < JUMP:
            return ""
        self.wrong, known = False, self.by_wheels(moving, wheels, driven)
        if known is None:
            return UNSETTLED
        place, off = known
        was, now = math.dist(before, place), math.dist(cart, place)
        if min(was, now) > off or abs(was - now) < CLEARLY:
            return UNSETTLED
        fitted = was < now
        self.wrong = fitted
        return AWAY if fitted else BACK


def _in_map(moved: np.ndarray, turn: float) -> np.ndarray:
    c, s = math.cos(turn), math.sin(turn)
    return np.array([c * moved[0] - s * moved[1], s * moved[0] + c * moved[1]])
