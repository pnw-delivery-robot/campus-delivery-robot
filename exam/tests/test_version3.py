"""Exam version 3: do the sensors see the ground that the wheels feel? Run: python -m pytest -q exam/tests/test_version3.py"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import campus as campus_2
import numpy as np
import pytest
import trip

EXAM = Path(__file__).resolve().parents[1]


def module(name: str, file: Path):
    spec = importlib.util.spec_from_file_location(name, file)
    made = importlib.util.module_from_spec(spec)
    sys.modules[name] = made
    spec.loader.exec_module(made)
    return made


sys.modules["campus_2"] = campus_2                     # its name in the folder that compose.py makes
campus_3 = module("campus_3", EXAM / "version3" / "campus.py")
compose = module("compose", EXAM / "version3" / "compose.py")


def lips(*found: tuple) -> dict:
    return trip.changed(trip.calm(3), {"lips": [{"s": s, "height_mm": mm, "skew_deg": skew, "side": side} for s, mm, skew, side in found]})


def seen_and_felt(campus, start: float, end: float) -> tuple[np.ndarray, np.ndarray]:
    """Heights of the ground in m between two places on the route: straight down from half a metre up, and what the wheels are told"""
    s, side = np.meshgrid(np.arange(start, end, .013), np.arange(-1.1, 1.11, .11))
    p = np.array([campus.line.at(a, b)[:2] for a, b in zip(s.ravel(), side.ravel())])
    top = campus.heights.at(p[:, 0], p[:, 1]) + .5
    far, _ = campus.cast(np.c_[p, top], np.tile([0.0, 0.0, -1.0], (len(p), 1)))
    return top - far, campus.ground(p[:, 0], p[:, 1])


# a slab over the top of the first ramp down (the way of trip 7192), and two slabs 9 cm apart (trip 7137)
@pytest.mark.parametrize(("found", "start", "end", "old_fault"), [([(15.2, 39.0, 0.0, "all")], 14.5, 17.5, .05), ([(198.05, 29.1, 7.1, "all"), (198.14, 19.3, -2.0, "all")], 197.5, 200.5, .015)])
def test_what_the_sensors_see_is_what_the_wheels_feel(found, start, end, old_fault):
    seen, felt = seen_and_felt(campus_2.Campus(lips(*found)), start, end)
    assert np.abs(seen - felt).max() > old_fault       # version 2 fails this test, so the test can see the fault
    seen, felt = seen_and_felt(campus_3.Campus(lips(*found)), start, end)
    off = np.abs(seen - felt)
    assert np.median(off) < 1e-4 and (off > .003).mean() < .01      # only within one drawn cell of a joint


def test_a_slab_alone_on_level_ground_is_drawn_as_before():
    q = lips((140.0, 25.0, 10.0, "all"), (150.0, -20.0, 0.0, "left"))
    new, old = campus_3.Campus(q), campus_2.Campus(q)
    for a, b in zip(new.steps, old.steps, strict=True):
        z = float(old.heights.at(b.x, b.y))
        assert all(np.array_equal(p, r) for p, r in zip(a.wedge(z), b.wedge(z), strict=True))


def test_it_is_as_it_was_frozen():
    found = compose.parts()                            # stops if a file of version 2 has changed
    assert found["campus_2.py"] == EXAM / "campus.py"
    told = json.loads((EXAM / "version3" / "FROZEN.json").read_text(encoding="utf-8"))["files"]
    assert told == {name: hashlib.sha256(found[name].read_bytes()).hexdigest() for name in told}


def test_pairs_are_weighed_like_mcnemar():
    pairs = module("pairs", EXAM / "version3" / "pairs.py")
    assert pairs.luck(0, 0) == 1 and pairs.luck(3, 3) == 1
    assert pairs.luck(6, 0) == pytest.approx(2 / 64) and pairs.luck(1, 9) == pytest.approx(22 / 1024)


def test_a_comparison_without_a_plan_gives_no_verdict(tmp_path):
    pairs = module("pairs", EXAM / "version3" / "pairs.py")
    assert "No verdict" in pairs.standing(tmp_path, {}, [])[0]
    (tmp_path / "about.txt").write_text("seeds 8500 to 8501", encoding="utf-8")
    assert any("No verdict yet" in line and "trip-8501" in line for line in pairs.standing(tmp_path, {"trip-8500": {}}, []))
