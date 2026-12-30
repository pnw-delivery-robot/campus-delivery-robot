"""The route half of tests/campus_buildings_check.py has to notice a bad route: for weeks it was given none and said "pass"."""
import json
import subprocess
import sys
from pathlib import Path

import campus_buildings_check as check
import pytest

SULB, CALUMET = [[0, 0], [10, 0], [10, 10], [0, 10]], [[0, 90], [10, 90], [10, 100], [0, 100]]
COLUMN, STEPS = {"x": 12.0, "y": 50.0, "size_m": 0.4}, {"kind": "steps", "from": [30, 40], "to": [30, 44], "width_m": 3}
BENCH = ("campus", {"kind": "bench", "at": [-20, 50]})
GOOD = [[12, 5], [16, 20], [16, 80], [12, 95]]


def faults(waypoints, length=None):
    length = sum(check.math.dist(p, q) for p, q in zip(waypoints[:-1], waypoints[1:])) if length is None else length
    route = {"from": "SULB", "to": "Calumet Hall", "length_m": round(length, 1), "waypoints": waypoints}
    return check.route_faults(route, [SULB, CALUMET], [(18, 45, 22, 55)], [COLUMN], [([5, 60], [8, 60], 0.3)], [STEPS], [BENCH])[1]


def test_a_good_route_passes():
    assert faults(GOOD) == []


@pytest.mark.parametrize(("over", "word"), [([20, 50], "through a wall"), ([12, 50], "from the column"), ([6, 60], "from the wall"), ([30, 42], "over the steps"),
                                            ([-20, 50], "from the placed bench")])
def test_a_route_bent_through_something_fails(over, word):
    assert any(word in f for f in faults([*GOOD[:2], over, *GOOD[2:]]))


def test_a_route_cut_short_fails():
    whole = sum(check.math.dist(p, q) for p, q in zip(GOOD[:-1], GOOD[1:]))
    assert any("part of it is missing" in f for f in faults(GOOD[:2], whole))
    assert any("away from Calumet Hall" in f for f in faults(GOOD[:2]))
    assert faults([]) and faults(GOOD[:1])


def test_a_route_that_was_asked_for_and_is_not_there_is_an_error(tmp_path):
    for text in (None, "{"):
        file = tmp_path / "route.json"
        if text:
            file.write_text(text)
        done = subprocess.run([sys.executable, Path(check.__file__), "--route", str(file)], capture_output=True, text=True, check=False)
        assert done.returncode == 1 and "can't be read" in done.stderr, json.dumps(done.stdout[-200:])
