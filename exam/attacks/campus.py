"""The campus of exam version 3 with two more things that can stand or lie on it: a parked car and a person who lies on the ground. SIMULATION ONLY."""
from __future__ import annotations

import campus_2
import campus_3
from campus_3 import *  # noqa: F403 - everything else is version 3's, under its old name
from campus_3 import box

ordinary_thing = campus_2.thing


def thing(kind: str, x: float, y: float, turn: float, z: float) -> list:
    """Sizes are ordinary ones, not measured"""
    if kind == "lying person":
        return [box(x, y, 1.7, .40, turn, z, z + .22)]
    if kind == "car":
        return [box(x, y, 4.4, 1.8, turn, z + .25, z + .85), box(x, y, 2.4, 1.5, turn, z + .85, z + 1.45)]
    return ordinary_thing(kind, x, y, turn, z)


campus_2.thing = thing                                 # Campus builds what stands on the walk with this


class Campus(campus_3.Campus):
    def __init__(self, trip: dict):
        super().__init__(trip)
        self.attack, self.seed = trip["attack"], trip["seed"]      # people.py and sensors.py look here
