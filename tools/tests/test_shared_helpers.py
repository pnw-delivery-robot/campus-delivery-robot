"""The small helpers that several campus tools share: tools/xy_args.py and tools/masks.py (geo2d.py: test_truth_layer.py)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from masks import morph  # noqa: E402 - after the path
from xy_args import pair, protect  # noqa: E402 - after the path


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
