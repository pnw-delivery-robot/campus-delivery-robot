"""The parts of the truth layer (tools/truth_layer/) that can be checked without a generated campus."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from geo2d import point_in_ring  # noqa: E402 - after the path
from truth_layer.panels import clip_to_open_air, cut_facade_doors  # noqa: E402 - after the path
from truth_layer.shells import WALL_T, PolyRegion, build_walls, wall_edges  # noqa: E402 - after the path
from truth_layer.soup import Soup, TriList, subdivide_long  # noqa: E402 - after the path

# An L: the missing corner is x > 2, y > 2.
ELL = [(0, 0), (4, 0), (4, 2), (2, 2), (2, 4), (0, 4)]


def area(s: Soup) -> float:
    return float(np.linalg.norm(np.cross(s.P[:, 1] - s.P[:, 0], s.P[:, 2] - s.P[:, 0]), axis=1).sum() / 2)


def panel(x0: float, x1: float, z1: float, y: float = -0.02) -> Soup:
    """A front panel facing south, from the ground to z1."""
    a, b, c, d = (x0, y, 0.0), (x1, y, 0.0), (x1, y, z1), (x0, y, z1)
    return Soup([[a, b, c], [a, c, d]])


@pytest.mark.parametrize(("x", "y", "inside"), [(1, 1, True), (3, 1, True), (1, 3, True), (3, 3, False), (-1, 1, False), (5, 1, False)])
def test_point_in_ring(x: float, y: float, inside: bool) -> None:
    assert point_in_ring(x, y, ELL) is inside
    assert point_in_ring(x, y, [*ELL, ELL[0]]) is inside, "closing the ring must not change the answer"
    assert point_in_ring(x, y, ELL[::-1]) is inside, "nor must its direction"


def test_walls_have_the_volume_of_the_outline_less_the_room_inside() -> None:
    region, out = PolyRegion([(0, 0), (10, 0), (10, 6), (0, 6)]), TriList()
    walls, problems = wall_edges(region.loops(), WALL_T)
    build_walls(out, walls, 0.0, 3.0)
    P = out.soup().P
    volume = float(np.einsum("ij,ij->i", P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6)
    assert problems == []
    assert volume == pytest.approx(3.0 * (10 * 6 - (10 - 2 * WALL_T) * (6 - 2 * WALL_T)))


def test_a_door_takes_its_own_area_out_of_a_panel() -> None:
    door = ((5.0, 0.0), (0.0, -1.0), 0.9, 0.0, 2.1)
    out, cut = cut_facade_doors(panel(0, 10, 4), [door])
    assert cut == 1
    assert area(out) == pytest.approx(40 - 1.8 * 2.1)


def test_a_door_in_another_wall_leaves_the_panel_alone() -> None:
    before = panel(0, 10, 4)
    assert cut_facade_doors(before, [((5.0, 0.0), (0.0, 1.0), 0.9, 0.0, 2.1)]) == (before, 0)


def test_a_panel_is_cut_where_the_neighbour_stands() -> None:
    neighbour = {"id": "b", "zb": [0.0, 3.0], "regions": [PolyRegion([(6, -5), (12, -5), (12, 5), (6, 5)])], "bbox": (6, -5, 12, 5)}
    out, stats = clip_to_open_air(panel(0, 10, 4), [neighbour])
    assert area(out) == pytest.approx(40 - 4 * 3)
    assert stats["by_building"] == {"b": pytest.approx(12)}


def test_long_triangles_are_split_without_changing_the_surface() -> None:
    big = Soup([[(0, 0, 0), (400, 0, 0), (0, 300, 0)]])
    small = subdivide_long(big, 100.0)
    edges = small.P - np.roll(small.P, 1, axis=1)
    assert np.linalg.norm(edges, axis=2).max() <= 100.0
    assert area(small) == pytest.approx(area(big))
