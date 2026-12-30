"""Parked cars are no landmarks. SIMULATION ONLY."""
import json
from pathlib import Path

import numpy as np
import pytest

from cart_navigation.car_parks import HIGH, CarParks
from cart_navigation.saved_map import SavedMap

HERE = Path(__file__).parents[1]
SHAPE = [(0, 0), (20, 0), (20, 10), (10, 10), (10, 20), (0, 20), (0, 0)]                   # an L, closed as in the campus data


def test_inside_beside_and_far_from_an_outline():
    parks = CarParks([SHAPE], grown=1.0)
    p = np.array([(5, 5, 1.), (15, 15, 1.), (20.5, 5, 1.), (22, 5, 1.), (-50, 5, 1.), (900, 900, 1.), (5, 5, HIGH + .1)])
    assert parks.hold(p, 0.0).tolist() == [True, False, True, False, False, False, False]


def test_the_height_counts_from_the_ground_there():
    assert CarParks([SHAPE]).hold(np.array([(5, 5, 4.0)]), 3.0).all()


def test_no_outline_is_an_error_and_not_an_empty_campus():
    with pytest.raises(ValueError, match="no car parks"):
        CarParks([])


def test_a_car_leaves_the_map_and_the_lamp_post_over_it_stays():
    a, z = (v.ravel() for v in np.meshgrid(np.arange(0, 4, .1), np.arange(0, 6, .1)))
    ground = np.stack(np.meshgrid(np.arange(-5, 25, .2), np.arange(-5, 25, .2), [0.0]), -1).reshape(-1, 3)
    wall = np.c_[a + 3, 0 * a + 5, z]                                                       # 6 m high, in the car park
    full, thinner = SavedMap(np.vstack([ground, wall])), SavedMap(np.vstack([ground, wall]), CarParks([SHAPE]))
    assert (full.points[:, 2] < HIGH - .3).any()
    assert len(thinner.points) > 50 and (thinner.points[:, 2] > HIGH - .3).all()
    assert len(thinner.points) == len(thinner.normals)


def test_the_outlines_are_those_of_the_campus_map():
    campus = HERE.parent / "worlds_src" / "pnw_hammond_osm.json"
    assert json.loads((HERE / "config" / "car_parks.json").read_text(encoding="utf-8"))["outlines"] == json.loads(campus.read_text(encoding="utf-8"))["parking"]
