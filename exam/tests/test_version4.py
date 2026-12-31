"""Exam version 4: do the curb sensors look where params/cart.yaml turns them? Run: python -m pytest -q exam/tests/test_version4.py"""
from __future__ import annotations

import copy
import hashlib
import json
import math
import sys
from pathlib import Path

import campus as campus_2
import numpy as np
import pytest
import sensors as sensors_2
import trip
import yaml
from test_version3 import module

EXAM = Path(__file__).resolve().parents[1]
PARAMS = yaml.safe_load((EXAM.parent / "params" / "cart.yaml").read_text(encoding="utf-8"))
sys.modules["sensors_2"] = sensors_2                   # its name in the folder that compose.py makes
sensors_4 = module("sensors_4", EXAM / "version4" / "sensors.py")
compose = module("compose_4", EXAM / "version4" / "compose.py")


@pytest.fixture(scope="module")
def campus():
    return campus_2.Campus(trip.calm(3))


def turned(radians: float) -> dict:
    p = copy.deepcopy(PARAMS)
    for pose in p["sensors"]["tof"]["poses"]:
        pose[5] = math.copysign(radians, pose[1])
    return p


def readings(kind, params: dict, campus, side: float, metre: float = 292.0) -> np.ndarray:
    """What the curb sensors say on 40 places before the kerb ramp at metre 292.6"""
    s, out = kind(params, trip.calm(3)["sensors"], campus, None, 3), []
    for k in range(40):
        s.stand(*campus.line.at(metre - 4 + .1 * k, side), (0.0, 0.0), .5, .05 * k)
        out.append(s.tof())
    return np.array(out)


def test_looking_straight_ahead_it_says_what_version_2_says(campus):
    assert np.array_equal(readings(sensors_4.Sensors, turned(0.0), campus, .3), readings(sensors_2.Sensors, turned(0.0), campus, .3))
    assert np.array_equal(readings(sensors_2.Sensors, turned(0.0), campus, .3), readings(sensors_2.Sensors, turned(.3142), campus, .3))      # version 2 does not notice a turn


def test_a_turned_sensor_reads_the_ground_that_lies_there(campus):
    """On a plain floor the spot is where the turn says; the ramps of the campus are left out by standing on a level piece"""
    s = sensors_4.Sensors(turned(.3142), trip.calm(3)["sensors"] | {"tof_noise": 0.0}, campus, None, 3)
    hit = []
    s._cast = lambda at, rays: (hit.append(at + rays * (-at[2] / rays[:, 2])[:, None]) or -at[2] / rays[:, 2], None)
    s.tof()
    (left, right), away = hit, .3142
    assert left[:, 1] == pytest.approx(.150 + (left[:, 0] - .152) * math.tan(away)) and right[:, 1] == pytest.approx(-left[:, 1])
    assert left[1, 1] > PARAMS["footprint"]["half_width"] > left[0, 1]          # the far spot lies outside the cart, the near one in the tyre's way


def test_it_is_as_it_was_frozen():
    found = compose.parts()                            # stops if a file of version 2 has changed
    told = json.loads((EXAM / "version4" / "FROZEN.json").read_text(encoding="utf-8"))
    assert told["exam_version"] == 4 and told["seeds"] == [8700, 8799]
    assert told["files"] == {name: hashlib.sha256(found[name].read_bytes()).hexdigest() for name in told["files"]}
