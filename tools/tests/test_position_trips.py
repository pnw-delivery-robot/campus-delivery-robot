"""The quick trips stand and call by route_feed's rules, and the planted faults are what they say. SIMULATION ONLY."""
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools" / "position_trips"), str(ROOT / "cart_navigation"), str(ROOT / "cart_perception")]

import cases
from cart_navigation.route import Route
from cart_navigation.settings import POSITION_SWITCHES, UNSURE_FOR
from drive import Standing, Switches

STRAIGHT = Route([(x, 0.0) for x in np.arange(0, 60, .5)])


def drive(standing, seconds, start=0.0, x=0.0, sure=True, speed=.5):
    """Asks every quarter of a second, as the trip does; -> how often it may go"""
    return [standing.may_go(start + t, np.array([x + speed * t, 0.0, 0.0]), sure) for t in np.arange(0, seconds, .25)]


def test_it_goes_while_it_is_sure_and_stands_at_once_when_not():
    s = Standing(STRAIGHT, 30.0)
    assert all(drive(s, 10)) and s.s == pytest.approx(4.9, abs=.3)
    assert not any(drive(s, 5, start=10, x=5, sure=False, speed=0)) and not s.end


@pytest.mark.parametrize("unsure_for", [30.0, 90.0])
def test_it_calls_a_person_after_as_long_as_it_was_told(unsure_for):
    s = Standing(STRAIGHT, unsure_for)
    drive(s, unsure_for - 1, sure=False, speed=0)
    assert not s.end
    drive(s, 3, start=unsure_for - 1, sure=False, speed=0)
    assert "not sure" in s.end


def test_sure_again_beside_the_route_it_calls():
    s = Standing(STRAIGHT, 30.0)
    drive(s, 5)
    drive(s, 5, start=5, x=2.5, sure=False, speed=0)
    for t in np.arange(10, 12, .25):
        s.may_go(t, np.array([2.5, 1.4, 0.0]), True)
    assert "not on the route" in s.end


def test_a_position_that_jumps_while_it_is_sure_ends_the_trip():
    s = Standing(STRAIGHT, 30.0)
    drive(s, 5)
    drive(s, 4, start=5, x=8.0)
    assert "jumped" in s.end


def test_there_are_124_attacks_with_names_of_their_own():
    names = [q[0] for q in cases.attacks()]
    assert len(names) == len(set(names)) == 124
    assert Counter(n.split(",")[0].split(" ")[0] for n in names) == {"GPS": 68, "pushed": 36, "wheels": 12, "gyro": 8}


def test_the_quick_trips_drive_what_the_cart_starts_with():
    assert vars(Switches()) == {**POSITION_SWITCHES, "unsure_for": UNSURE_FOR}
