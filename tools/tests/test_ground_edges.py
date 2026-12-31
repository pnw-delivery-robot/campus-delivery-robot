"""The raised ground reaches the grid's rim, and an askew ramp's warning strip is a rectangle inside the ramp."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import shapely

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[1] / "unity_look")]
import campus_ground as cg  # noqa: E402 - the path is set above
import ground  # noqa: E402 - the path is set above
from shapely.geometry import box  # noqa: E402 - with the imports it belongs to


def cut(raised: np.ndarray):
    g = cg.Ground.__new__(cg.Ground)
    g.raised, g._cut = raised.astype(np.float32), None
    return cg._cut(g)


def test_a_lawn_ends_at_the_models_edge_without_a_kerb() -> None:
    rects, car, polys, _, walls = cut(np.ones((cg.H, cg.W)))
    assert not car and not polys and not walls
    assert rects == [(cg.X0, cg.X0 + cg.W * cg.RES, cg.Y1 - cg.H * cg.RES, cg.Y1)]


def test_a_kerb_that_crosses_the_edge_goes_on_straight() -> None:
    c, r = np.meshgrid(np.arange(cg.W), np.arange(cg.H))
    *_, walls = cut(np.clip(0.5 + 0.2 * (c - 700.2 - 0.3 * r), 0, 1))      # raised east of an askew line
    x, y = np.array([(w[0], w[1]) for w in walls] + [(w[2], w[3]) for w in walls]).T
    east = cg.X0 + (700.7 + 0.3 * ((cg.Y1 - y) / cg.RES - 0.5)) * cg.RES
    assert y.max() == cg.Y1 and y.min() == cg.Y1 - cg.H * cg.RES
    assert np.abs(x - east).max() < 0.02


def test_the_strip_of_an_askew_ramp_is_square() -> None:
    t, n, L = np.array([1.0, 0.0]), np.array([0.0, 1.0]), 1.8
    foot, foot_b = np.array([0.0, 0.0]), np.array([3.0, 0.0])
    lean = np.array([1.8, 1.8])                                     # the sides follow a walk 45 degrees off the kerb
    a, b, c, d = np.array(cg._square_strip((foot, foot + lean, foot_b + lean, foot_b), t, n, L))
    assert abs((b - a) @ (d - a)) < 1e-6 and np.allclose(c - b, d - a)
    assert a[0] >= 0.659 and d[0] <= 3.051                          # inside the leaning sides at every height of the strip


def test_a_ramp_too_narrow_for_a_square_strip_is_refused() -> None:
    t, n, lean = np.array([1.0, 0.0]), np.array([0.0, 1.0]), np.array([1.8, 1.8])
    foot, foot_b = np.array([0.0, 0.0]), np.array([0.5, 0.0])
    with pytest.raises(SystemExit):
        cg._square_strip((foot, foot + lean, foot_b + lean, foot_b), t, n, 1.8)


def test_concrete_reaches_the_kerb_beside_it() -> None:
    lane = box(20, 0, 20.2, 5)                                      # as narrow, but away from any pad: it stays asphalt
    street = shapely.union(box(0, 0, 10, 10), lane)                 # a kerb along y = 0
    pads = ground.pads_to_the_kerb(street, box(2, 0.2, 6, 5))       # drawn 20 cm short of it
    assert pads.covers(box(2.2, 0.01, 5.8, 5))
    assert not pads.intersects(lane)
    assert pads.bounds[0] > 1.7 and pads.bounds[2] < 6.3 and pads.bounds[3] < 5.01


def test_a_drawn_lawn_replaces_the_maps_inside_its_box_only() -> None:
    inp = SimpleNamespace(extra={"ground": {"drawn_lawns": [{"within": box(0, 0, 4, 4).exterior.coords, "lawn": box(1, 0, 4, 3).exterior.coords}]}})
    pav = ground.drawn_lawns(inp, box(2, 2, 6, 6))
    assert not pav.intersects(shapely.Point(2.5, 2.5))              # the maps had paving here, the drawing lawn
    assert pav.contains(shapely.Point(0.5, 0.5)) and pav.contains(shapely.Point(2.5, 3.5))   # the rest of the box is paving
    assert pav.contains(shapely.Point(5, 5)) and not pav.intersects(shapely.Point(5, 1))     # outside the box nothing changes
    assert ground.drawn_lawns(SimpleNamespace(extra={"ground": {}}), box(0, 0, 1, 1)).equals(box(0, 0, 1, 1))
