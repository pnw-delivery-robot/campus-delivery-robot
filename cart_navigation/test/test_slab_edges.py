"""Edges between slabs are found in a made-up lidar's turns, and only those that need it become walls for the planner. SIMULATION ONLY: the
ground here is flat but for the edge, and the noise is a guess (0.012 m)."""
import math
from pathlib import Path

import numpy as np
import pytest
import yaml
from cart_navigation.edge_marks import LOW, ROOM, SHALLOW, EdgeMarks
from cart_navigation.settings import for_the_cart
from cart_navigation.slab_edges import Edge, SlabEdges

PACKAGE = Path(__file__).resolve().parents[1]
PARAMS = yaml.safe_load((PACKAGE.parent / "params/cart.yaml").read_text(encoding="utf-8"))
LIDAR = 0.8                                            # m above the ground
TURN = 0.2                                             # s


def turns(height: float, at: float = 5.0, left: float = 3.0, slope: float = 0.0, thing: bool = False, speed: float = 0.45, tilt: float = 0.01, seed: int = 1,
          stop: float = 0.4):
    """A cart that rolls towards an edge `at` metres ahead which reaches from the right border to `left` metres beside its line. Yields the points
    in base_link and the pose; stops `stop` metres before the edge. speed 0: it stands there for 16 s"""
    g = np.random.default_rng(seed)
    for k in range(int((at - stop) / (speed * TURN)) if speed else 80):
        x0 = k * speed * TURN if speed else at - stop
        down, round_ = g.uniform(.15, 1.2, 5000), g.uniform(-1.2, 1.2, 5000)
        ahead, side, sink = np.cos(down) * np.cos(round_), np.cos(down) * np.sin(round_), np.sin(down)
        r, beyond = LIDAR / sink, (LIDAR - height) / sink                      # on the ground before the edge, and on that behind it
        face, there = (at - x0) / ahead, beyond * side < left
        r = np.where(there & (x0 + beyond * ahead > at) & (x0 + r * ahead > at), beyond, np.where(there & (x0 + r * ahead > at), face, r))
        r = np.where(x0 + r * ahead > 4.0, (LIDAR + slope * (4.0 - x0)) / (sink + slope * ahead), r) if slope else r
        if thing:                                      # a box: whatever would land behind its front ends there
            hit = (3.2 - x0) / ahead
            r = np.where((hit > 0) & (hit < r) & (np.abs(hit * side - .8) < .3), hit, r)
        r = r + g.normal(0, .012, len(r))
        p = np.c_[r * np.cos(down) * np.cos(round_), r * np.cos(down) * np.sin(round_), LIDAR - r * np.sin(down)]
        p[:, 2] += tilt * p[:, 0]                      # nobody tells the software how the lidar is tilted
        yield p, (x0, 0.0, 0.0)


def found(**more) -> list[Edge]:
    finder = SlabEdges()
    for p, pose in turns(**more):
        finder.add(p, pose)
    return finder.edges


@pytest.mark.parametrize("height", [0.020, 0.035, -0.030])
def test_an_edge_is_found_with_its_place_and_height(height):
    edge, = found(height=height)
    assert edge.height == pytest.approx(height, abs=.004) and edge.x == pytest.approx(5.0, abs=.06) and abs(edge.normal) < math.radians(6)


@pytest.mark.parametrize("ground", [{}, {"slope": .083}, {"slope": -.083}, {"thing": True}, {"tilt": -.03}])
def test_level_ground_a_ramp_a_bin_and_a_tilted_lidar_are_no_edge(ground):
    """The sharp bend where a kerb ramp begins can look like an edge of 7 mm, more with the noise: too low to go round"""
    assert all(LOW + .002 > e.height > -SHALLOW and "slope" in ground for e in found(height=0.0, **ground))


def test_an_edge_that_is_no_longer_there_is_forgotten_by_a_cart_that_stands():
    finder = SlabEdges()
    for p, pose in turns(height=.040, at=5.0, stop=2.6):
        finder.add(p, pose)
    assert len(finder.edges) == 1
    for p, _ in turns(height=0.0, at=5.0, stop=2.6, speed=0.0, seed=2):
        finder.add(p, pose)
    assert finder.edges == []


def test_a_wheel_program_that_begins_anew_leaves_no_old_edge():
    finder = SlabEdges()
    for p, pose in turns(height=.040):
        finder.add(p, pose)
    assert len(finder.edges) == 1
    finder.add(p, (0.0, 0.0, 0.0))
    assert finder.edges == []


def test_it_says_where_the_edge_ends():
    edge, = found(height=.030, left=.3)
    assert edge.y + edge.left == pytest.approx(.3, abs=.2)


# ---- what becomes a wall
HERE = (0.0, 0.0, 0.0)


def walls(edge: Edge, half_walk: float = 1.35, stuck: bool = False, dt: float = .2, marks: EdgeMarks | None = None) -> np.ndarray:
    marks = marks or EdgeMarks(front=.13)
    return marks.walls([edge], HERE, lambda p: np.abs(p[:, 1]) < half_walk, stuck, dt)


def step(height: float, left: float = 1.6, right: float = -1.6, x: float = 2.5, normal: float = 0.0) -> Edge:
    return Edge(x, 0.0, normal, height, left, right, 30.0, True, True, 5)


@pytest.mark.parametrize("height", [.022, .045, .120, -.026, -.045])
def test_an_edge_is_a_wall_only_with_level_walk_beside_it(height):
    """Over the whole walk the cart meets it as it does without this program: until 31 December it stood before it for good"""
    marks = EdgeMarks(front=.13)
    assert not any(len(walls(step(height), marks=marks)) for _ in range(20))
    beside = walls(step(height, left=.2))
    assert len(beside) and beside[:, 1].max() < .25 and beside[:, 1].min() < -1.8


@pytest.mark.parametrize("height", [.015, -.018])
def test_a_low_edge_is_nothing(height):
    assert len(walls(step(height, left=.2))) == 0


@pytest.mark.parametrize(("height", "patience"), [(.022, 8), (-.026, 8), (.045, 10), (-.040, 10)])
def test_without_a_way_it_drives_over_it_after_all_and_waits_longer_at_a_high_one(height, patience):
    marks, edge = EdgeMarks(front=.13), step(height, left=.2)
    there = [len(walls(edge, stuck=True, marks=marks)) > 0 for _ in range(5 * patience + 5)]
    assert all(there[:5 * patience - 2]) and not any(there[-4:])
    assert not any(len(walls(edge, marks=marks)) for _ in range(20))       # it moves: over that edge it goes now


def test_the_wall_comes_back_when_lifting_it_gave_no_way():
    marks, edge = EdgeMarks(front=.13), step(.022, left=.2)
    there = [len(walls(edge, stuck=True, marks=marks)) > 0 for _ in range(150)]      # 30 s behind somebody who stands in the way
    assert there[0] and not there[45] and not there[75] and there[90] and not there[-15]


def test_short_orders_in_between_do_not_keep_the_wall_for_ever():
    """The planner finds a gap that the controller can't drive: 4 s without a way, 2 s of orders, and so on"""
    marks, edge = EdgeMarks(front=.13), step(.045, left=.2)
    there = [len(walls(edge, stuck=k % 30 < 20, marks=marks)) > 0 for k in range(100)]
    assert all(there[:60]) and not any(there[-20:])


def test_an_edge_it_goes_over_is_no_wall_again_when_the_cart_turns():
    marks, askew = EdgeMarks(front=.13), step(.022, left=.2, normal=math.radians(30))
    for _ in range(45):
        walls(askew, stuck=True, marks=marks)
    marks.walls([askew], (0.0, 0.0, -.4), lambda p: np.abs(p[:, 1]) < 1.35, False, .2)
    assert not len(walls(askew, marks=marks))


def test_a_stop_for_a_person_lifts_no_wall():
    marks, edge = EdgeMarks(front=.13), step(.022, left=.2)
    assert all(len(walls(edge, stuck=False, marks=marks)) for _ in range(150))


def test_an_edge_that_turns_out_to_cross_the_whole_walk_is_no_wall_any_more():
    """From far off it looks shorter than it is"""
    marks, e = EdgeMarks(front=.13), step(.030, left=.2)
    assert len(walls(e, marks=marks))
    e.level_left = e.level_right = False
    assert len(walls(e, marks=marks))                  # only hidden for a moment
    e.y, e.left, e.right = .3, .2, -1.6                 # its end is .3 m farther, and so is the middle it is measured from
    assert not len(walls(e, marks=marks))


def test_no_new_wall_right_in_front_of_the_bumper_or_along_the_way():
    assert len(walls(step(.045, left=.2, x=.90))) == 0 and len(walls(step(.045, left=.2, normal=math.radians(70)))) == 0


def test_beside_the_edge_the_cart_has_room_with_the_planners_margins():
    assert 2 * (PARAMS["footprint"]["half_width"] + .15) < ROOM


def test_the_costmaps_hear_the_walls_only_when_asked():
    def nav2():
        return yaml.safe_load((PACKAGE / "config/nav2_cart.yaml").read_text(encoding="utf-8"))
    layers = [n for on in (False, True) for n in _sources(for_the_cart(nav2(), PARAMS, "tree", on))]
    assert layers == [False, False, True, True]


def _sources(s: dict) -> list[bool]:
    out = []
    for name in ("local_costmap", "global_costmap"):
        layer = s[name][name]["ros__parameters"]["cloud_layer"]
        out.append("edges" in layer["observation_sources"].split() and layer["edges"]["topic"] == "/nav/edges" and not layer["edges"]["clearing"])
    monitor = s["collision_monitor"]["ros__parameters"]
    assert "/nav/edges" not in str(monitor)            # an edge changes the way, never whether the cart may drive
    return out


def test_turns_without_ground_after_some_with_ground_are_no_crash():
    finder, g = SlabEdges(), np.random.default_rng(0)
    for k in range(10):
        finder.add(np.c_[g.uniform(.3, 5.4, 3000), g.uniform(-1.6, 1.6, 3000), g.normal(0, .01, 3000)], (k * .09, 0, 0))
    for k in range(100):
        finder.add(np.c_[np.full(400, 1.0), g.uniform(-1, 1, 400), g.uniform(.3, 1, 400)], (.9 + k * .09, 0, 0))
    assert finder.edges == [] or finder.edges[0].x < 9
