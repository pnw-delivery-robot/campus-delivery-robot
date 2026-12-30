"""The kerb check gives one figure whichever computer runs it, and still fails a car park nothing shows (about a minute).

    python -m pytest -q tests/campus_kerb_same_test.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest
import shapely

sys.path.insert(0, str(Path(__file__).resolve().parent))
import campus_kerb_evidence_check as kerbs  # noqa: E402 - the path is set above


def begun_elsewhere(ring, rng, noise):
    """The same ring as another computer may write it: begun at another corner, one corner doubled, the last digits different."""
    c = shapely.get_coordinates(ring)[:-1]
    c = np.roll(c, rng.integers(len(c)), 0)
    k = rng.integers(1, len(c))
    c = np.insert(c, k, c[k] + (c[k - 1] - c[k]) / np.hypot(*(c[k - 1] - c[k])) * .001, 0)
    return shapely.LinearRing(c + rng.uniform(-noise, noise, c.shape))


def share(total, runs):
    return sum(q["length_m"] for q in runs if q["what"] == "guess") / total


@pytest.fixture(scope="module")
def campus():
    return kerbs.car_surface()


@pytest.fixture(scope="module")
def as_drawn(campus):
    return kerbs.read_kerbs(campus)


@pytest.mark.parametrize("seed", [3, 4, 5])
def test_the_figure_does_not_depend_on_where_a_kerb_begins(campus, as_drawn, seed):
    shape, osm = campus
    rng = np.random.default_rng(seed)
    # from the tidied lines, so that a seed means the same redrawing on every computer
    again = shapely.multipolygons([shapely.Polygon(begun_elsewhere(kerbs.tidy(p.exterior), rng, 1e-7),
                                                   [begun_elsewhere(kerbs.tidy(h), rng, 1e-7) for h in p.interiors]) for p in shapely.get_parts(shape)])
    assert share(*kerbs.read_kerbs((again, osm))) == pytest.approx(share(*as_drawn), abs=3e-4)       # of all kerbs, 5.5 m


def test_a_car_park_that_nothing_shows_fails(campus, as_drawn):
    shape, osm = campus
    lawn = shapely.box(279, 277, 319, 307)
    assert shape.distance(lawn) > 3, "the lawn is taken, pick another"
    assert share(*as_drawn) <= kerbs.LIMIT < share(*kerbs.read_kerbs((shapely.union(shape, lawn), osm)))


def test_the_listed_places_add_up_to_the_readings(campus, as_drawn):
    shape, osm = campus
    seen, read = kerbs.Sources(shape, osm), dict.fromkeys(("lidar", "straight", "guess"), 0.0)
    for ring in (kerbs.tidy(r) for r in shapely.get_rings(shapely.get_parts(shape)) if r.length >= 8):
        for b in range(kerbs.STARTS):
            for i, j, what in seen.read(ring, b * kerbs.APART / kerbs.STARTS)[1]:
                read[what] += (j - i) * kerbs.APART / kerbs.STARTS
    listed = {k: sum(q["length_m"] for q in as_drawn[1] if q["what"] == k) for k in read}
    assert listed == pytest.approx(read, abs=.1)
    assert all(0 < q["share"] <= 1 for q in as_drawn[1])


@pytest.mark.parametrize("metres, code", [(20.0, 0), (25.1, 1)])
def test_too_many_guesses_end_in_an_error(monkeypatch, metres, code):
    guess = dict(length_m=metres, frm=[0, 0], to=[1, 0], share=1.0, what="guess", where="drive")
    monkeypatch.setattr(kerbs, "read_kerbs", lambda: (1000.0, [guess]))
    monkeypatch.setattr(sys, "argv", ["campus_kerb_evidence_check.py"])
    assert kerbs.main() == code


def test_nothing_got_easier_to_pass():
    assert kerbs.LIMIT <= .025 and kerbs.STEP >= 5 and kerbs.SHORT <= 5 and kerbs.STRAIGHT <= .2 and kerbs.BESIDE >= 8


def test_a_ring_is_the_same_line_wherever_it_begins():
    rng = np.random.default_rng(1)
    ring = shapely.get_exterior_ring(shapely.Point(30, -20).buffer(12).union(shapely.box(0, -20, 30, 0)))
    want = shapely.get_coordinates(kerbs.tidy(ring))
    for _ in range(20):
        got = shapely.get_coordinates(kerbs.tidy(begun_elsewhere(ring, rng, 1e-9)))
        assert len(got) == len(want) and np.abs(got - want).max() < .0021


def test_a_stretch_is_whole_wherever_the_ring_begins():
    rng = np.random.default_rng(2)
    for _ in range(300):
        bad = np.repeat(rng.random(12) < .5, rng.integers(1, 20, 12))
        n = len(bad)
        want = {frozenset(np.arange(i, j) % n) for i, j in kerbs.stretches(bad)}
        turn = int(rng.integers(n))
        got = {frozenset((np.arange(i, j) + turn) % n) for i, j in kerbs.stretches(np.roll(bad, -turn))}
        assert got == want
    assert kerbs.stretches(np.ones(40, bool)) == [(0, 40)]
    assert kerbs.stretches(np.zeros(40, bool)) == []


def test_places_keep_every_metre():
    ring = shapely.box(0, 0, 10, 5).exterior
    m = round(kerbs.STARTS / kerbs.APART)                        # readings begin this many times a metre
    count = np.zeros(30 * m, int)
    count[:4 * m], count[28 * m:], count[10 * m:16 * m] = kerbs.STARTS, kerbs.STARTS, round(.4 * kerbs.STARTS)
    found = kerbs.places(ring, count)
    assert sorted(round(q[0], 2) for q in found) == [2.4, 6.0]
    assert sorted(q[3] for q in found) == [.4, 1.0]
