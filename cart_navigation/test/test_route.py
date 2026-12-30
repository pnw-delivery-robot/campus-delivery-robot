"""The route as a line, and the questions to a costmap. No ROS."""
import math
from types import SimpleNamespace as Bag

import numpy as np
import pytest

from cart_navigation.costmap_check import free, shows_map
from cart_navigation.route import Route

HAIRPIN = [(0, 0), (10, 0), (10, 1.5), (0, 1.5)]


@pytest.mark.parametrize("points", [[], [(1, 1)], [(0, 0), (0.1, 0)], [(0, 0), (math.nan, 3)]])
def test_what_is_no_route_is_refused(points):
    with pytest.raises(ValueError):
        Route(points)


def test_metres_along_the_route():
    r = Route([(0, 0), (4, 0), (4, 3)])
    assert r.length == pytest.approx(7.0, abs=.1)
    assert r.at(5.5) == pytest.approx((4, 1.5), abs=.06)
    assert r.heading(6) == pytest.approx(math.pi / 2)
    assert r.nearest(4.2, 2.0) == pytest.approx((6.0, .2), abs=.06)


def test_on_a_route_that_doubles_back_the_cart_is_looked_for_near_where_it_was():
    s, _ = Route(HAIRPIN).nearest(5.0, 0.8, start=4.5, end=6.0)        # the way back is as near, 11 m farther along
    assert s == pytest.approx(5.0, abs=.06)


def test_at_a_corner_the_cart_is_looked_for_on_the_leg_it_looks_along():
    r, up = Route([(0, 0), (30, 0), (30, 30)]), math.radians(75)
    assert r.nearest(29.2, .75)[0] == pytest.approx(29.2)                 # the leg before the corner is nearer
    assert r.nearest_along(29.2, .75, up, 0, 60, 1, 1) == pytest.approx(30.8, abs=.11)
    assert r.nearest_along(29.2, .75, 0, 0, 60, 1, 1) == pytest.approx(29.2)
    assert r.nearest_along(29.2, .75, math.pi, 0, 60, 1, 1) is None       # it looks back
    assert r.nearest_along(25, 1.2, 0, 0, 60, 1, 1) is None               # too far off
    assert r.nearest_along(29.2, .75, up, 0, 20, 1, 1) is None            # not between these metres


def test_no_goal_beyond_a_sharp_turn():
    r = Route(HAIRPIN)
    assert 9 < r.before_sharp_turn(6.0, 14.0) < 11.8
    assert r.before_sharp_turn(12.0, 20.0) == 20.0
    assert Route([(0, 0), (5, 0), (5, 9)]).before_sharp_turn(0.0, 8.0) == 8.0        # an ordinary corner


def grid(data, resolution=.1, x=0.0, y=0.0):
    a = np.asarray(data)
    return Bag(data=a.ravel().tolist(), info=Bag(resolution=resolution, width=a.shape[1], height=a.shape[0],
                                                 origin=Bag(position=Bag(x=x, y=y))))


def test_a_costmap_without_the_walk_map_is_noticed():
    walk = np.zeros((60, 60), int)
    walk[:10] = walk[-10:] = 100
    here = (0.0, 0.0, 0.0)
    assert shows_map(grid(walk), grid(walk), here) is True
    assert shows_map(grid(np.zeros((60, 60), int)), grid(walk), here) is False
    assert shows_map(grid(walk), grid(np.zeros((60, 60), int)), here) is None
    turned = grid(np.rot90(walk, -1), x=0.0, y=-6.0)                                 # the same walls, in a frame turned by 90 degrees
    assert shows_map(turned, grid(walk), (0.0, 0.0, math.pi / 2)) is True


def test_on_a_map_of_the_whole_campus_only_what_is_round_the_cart_counts():
    walk = np.zeros((1500, 1500), int)                                               # 150 m by 150 m, the cart in the middle of it
    walk[700:710, 700:760] = walk[750:760, 700:760] = 100
    walk[100:140] = 100                                                              # walls 60 m away: not on the costmap, not to be missed there
    near = walk[700:760, 700:760]
    assert shows_map(grid(near, x=70.0, y=70.0), grid(walk), (0.0, 0.0, 0.0)) is True
    assert shows_map(grid(np.zeros((60, 60), int), x=70.0, y=70.0), grid(walk), (0.0, 0.0, 0.0)) is False
    assert shows_map(grid(near), grid(walk), (300.0, 300.0, 0.0)) is None            # off the map


def test_room_for_a_goal():
    costmap = np.zeros((60, 60), int)
    costmap[20:30, 40:50] = 99
    assert not free(grid(costmap), (0.0, 0.0, 0.0), 4.5, 2.5)
    assert free(grid(costmap), (0.0, 0.0, 0.0), 1.0, 2.5)
    assert free(grid(costmap), (0.0, 0.0, 0.0), 99.0, 2.5)
