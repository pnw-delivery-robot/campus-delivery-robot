"""The small helpers that several campus tools share: tools/geo2d.py, tools/xy_args.py and tools/masks.py."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from geo2d import point_in_ring  # noqa: E402 - after the path
from masks import morph  # noqa: E402 - after the path
from xy_args import pair, protect  # noqa: E402 - after the path

# An L: the missing corner is x > 2, y > 2.
ELL = [(0, 0), (4, 0), (4, 2), (2, 2), (2, 4), (0, 4)]


@pytest.mark.parametrize(("x", "y", "inside"), [(1, 1, True), (3, 1, True), (1, 3, True), (3, 3, False), (-1, 1, False), (5, 1, False)])
def test_point_in_ring(x: float, y: float, inside: bool) -> None:
    assert point_in_ring(x, y, ELL) is inside
    assert point_in_ring(x, y, [*ELL, ELL[0]]) is inside, "closing the ring must not change the answer"
    assert point_in_ring(x, y, ELL[::-1]) is inside, "nor must its direction"


def test_a_negative_place_survives_the_command_line() -> None:
    args = protect(["--at", "-72,-261.2", "-v", "--size=3,4", "7,8"])
    assert [args[0], args[2], args[3]] == ["--at", "-v", "--size=3,4"]
    assert (pair(args[1]), pair(args[4])) == ((-72.0, -261.2), (7.0, 8.0))


def test_growing_and_shrinking_a_mask() -> None:
    dot = np.zeros((7, 7), bool)
    dot[3, 3] = True
    grown = morph(dot, 1, True)
    assert grown.sum() == 9
    assert (morph(grown, 1, False) == dot).all()
    assert morph(dot, 0, True) is dot
