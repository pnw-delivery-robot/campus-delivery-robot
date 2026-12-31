"""What small ultrasonic sensors at the back and the sides of the made-up cart would say. SIMULATION ONLY: no such sensor was ever held.

From the maker's sheet (DFRobot SEN0591, a DYP A22 on RS485, read 31 Dec 2026): a cone of about 60 degrees at its widest setting, 2 cm to 3 m,
1 cm + 0.3 %, a reading in 20 to 90 ms at the 1.5 m setting. That a wide board answers only when it stands square to the sensor is physics.
GUESSED, nobody publishes them: how much narrower the cone is for poles and cloth, how often an echo is missed, how often one is made up.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

HIGH, LOW = 0.36, 0.28                                 # m: on the rear top rail under the cargo box, or between the two rear rails
#               x      y     yaw in degrees
LAYOUTS = {
    "one, middle": (HIGH, [(-.475, 0.0, 180)]),
    "one, middle, low": (LOW, [(-.475, 0.0, 180)]),
    "two, straight back": (.352, [(-.444, .15, 180), (-.444, -.15, 180)]),
    "two, 20 out": (HIGH, [(-.465, .15, 160), (-.465, -.15, -160)]),
    "two, 35 out": (HIGH, [(-.465, .16, 145), (-.465, -.16, -145)]),
    "three, corners 60 out": (HIGH, [(-.475, 0.0, 180), (-.45, .19, 120), (-.45, -.19, -120)]),
    "four, back and sides": (HIGH, [(-.465, .15, 180), (-.465, -.15, 180), (-.33, .215, 100), (-.33, -.215, -100)]),
    "three, two at the sides": (HIGH, [(-.475, 0.0, 180), (-.33, .215, 100), (-.33, -.215, -100)]),
}


@dataclass
class Day:
    """How well they hear. cone: share of the 30 degrees to either side that is left"""
    hard: tuple = (1.0, .98)                           # (cone, chance of an echo each time): boxes, bins, legs of furniture over 4 cm
    cloth: tuple = (.75, .90)                          # people: a study of clothes on a box missed none within 2 m
    thin: tuple = (.65, .80)                           # poles under 4 cm
    edge: tuple = (.5, .5)                             # the corner of a box that does not stand square to the sensor
    made_up: float = .005                              # share of readings that are nothing: rain, another sensor's sound


DAYS = {"sheet": Day(), "bad": Day((.75, .9), (.5, .6), (.4, .4), (.3, .2), .04)}


class Ears:
    """Asked one after the other, so that none hears another one's sound"""

    def __init__(self, layout: str, day: str, seed: int):
        self.at = [(x, y, math.radians(a)) for x, y, a in LAYOUTS[layout][1]]
        self.z = LAYOUTS[layout][0]
        self.names = [f"near{k}" for k in range(len(self.at))]
        self.day, self.g = DAYS[day], np.random.default_rng([seed, 79])

    def ping(self, k: int, cart: tuple, things: list, t: float) -> float:
        """Metres to the nearest thing that sensor k hears, inf: nothing"""
        x, y, a = self.at[k]
        c, s = math.cos(cart[2]), math.sin(cart[2])
        ear, look = (cart[0] + x * c - y * s, cart[1] + x * s + y * c), cart[2] + a
        best = float(self.g.uniform(.05, 1.5)) if self.g.random() < self.day.made_up else math.inf
        for q in things:
            d, bearing, kind = self._from(q, ear, t)
            cone, chance = getattr(self.day, kind)
            up = d * math.tan(math.radians(30) * cone)
            off = abs(math.remainder(bearing - look, math.tau))
            if q.z1 > max(.02, self.z - up) and q.z0 < self.z + up and off < math.radians(30) * cone and self.g.random() < chance:
                best = min(best, max(0.0, d * float(self.g.normal(1, .003)) + float(self.g.normal(0, .004))))
        return best if .02 < best < 1.5 else math.inf      # closer than 2 cm it hears nothing. A guess: the sheet does not say what comes then

    @staticmethod
    def _from(q, ear: tuple, t: float) -> tuple[float, float, str]:
        """(distance, bearing, how it answers)"""
        px, py = q.at(t)
        cloth = q.who.startswith(("person", "child"))
        dx, dy = px - ear[0], py - ear[1]
        if q.r:
            return max(0.0, math.hypot(dx, dy) - q.r), math.atan2(dy, dx), "cloth" if cloth else "thin" if q.r < .02 else "hard"
        c, s = math.cos(q.yaw), math.sin(q.yaw)
        u, v = -dx * c - dy * s, dx * s - dy * c           # the ear, seen from the box
        nu, nv = max(-q.a, min(q.a, u)), max(-q.b, min(q.b, v))
        square = (abs(u) < q.a) != (abs(v) < q.b)
        ex, ey = (nu - u) * c - (nv - v) * s, (nu - u) * s + (nv - v) * c
        small = min(q.a, q.b) < .02 and max(q.a, q.b) < .04 or q.z1 - q.z0 < .04
        return math.hypot(ex, ey), math.atan2(ey, ex), "cloth" if cloth else "thin" if small else "hard" if square else "edge"
