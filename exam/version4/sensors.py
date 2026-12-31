"""The sensors of exam version 4: those of version 2, but each curb sensor looks where params/cart.yaml turns it. SIMULATION ONLY.

Version 2 read a curb sensor's place and how far it looks down, and not the last number of its pose, how far it is turned to the side. As long as that number was 0 this was right.
With it at 0 the readings here are those of version 2, to the last digit.
"""
from __future__ import annotations

import math

import numpy as np
import sensors_2
from sensors_2 import *  # noqa: F403 - everything else is version 2's, under its old name


class Sensors(sensors_2.Sensors):
    def __init__(self, params: dict, *rest):
        super().__init__(params, *rest)
        self.tof_out = [p[5] for p in params["sensors"]["tof"]["poses"]]         # rad to the left

    def tof(self) -> list[list[float]]:
        """[near, far] for the left and the right curb sensor"""
        out = []
        for i, (at, aside) in enumerate(zip(self.tof_at, self.tof_out)):
            down = np.array(self.tof_down[2 * i:2 * i + 2])
            r, _ = self._cast(at, np.c_[np.cos(down) * math.cos(aside), np.cos(down) * math.sin(aside), -np.sin(down)])
            r = r + self.g.normal(size=2) * self.plan["tof_noise"]
            out.append([float(q) if q < self.tof_far else math.inf for q in r])
        return out
