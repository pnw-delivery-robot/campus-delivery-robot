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
        x, y = x0 + r * ahead, r * side
        r = np.where(x > 4.0, (LIDAR + slope * (4.0 - x0)) / (sink + slope * ahead), r) if slope else r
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
    marks = marks or EdgeMarks(climbs=.028, drops=.024, front=.13)
    return marks.walls([edge], HERE, lambda p: np.abs(p[:, 1]) < half_walk, stuck, dt)


def step(height: float, left: float = 1.6, right: float = -1.6, x: float = 2.5, normal: float = 0.0) -> Edge:
    return Edge(x, 0.0, normal, height, left, right, 30.0, True, True, 5)


def test_an_edge_the_cart_can_take_is_a_wall_only_with_level_walk_beside_it():
    assert len(walls(step(.022))) == 0
    beside = walls(step(.022, left=.2))
    assert len(beside) and beside[:, 1].max() < .25 and beside[:, 1].min() < -1.8


@pytest.mark.parametrize("height", [.045, -.040])
def test_an_edge_it_cannot_take_is_a_wall_with_or_without_room_beside_it(height):
    y = np.sort(walls(step(height))[:, 1])
    assert y[0] < -1.35 and y[-1] > 1.35 and np.diff(y).max() < .06
    y = walls(step(height, left=.3, right=-.3), half_walk=1.0)[:, 1]
    assert np.abs(y).max() < .7                        # a low thing on the walk: what is hidden beside it is no wall


@pytest.mark.parametrize("height", [.012, -.018])
def test_a_low_edge_is_nothing(height):
    assert len(walls(step(height, left=.2))) == 0


def test_without_a_way_it_drives_over_what_it_can_take_and_not_over_the_rest():
    for height, can in ((.022, True), (.045, False)):
        marks, edge = EdgeMarks(climbs=.028, drops=.024, front=.13), step(height, left=.2)
        assert len(walls(edge, marks=marks))
        for _ in range(45):                            # 9 s
            left = walls(edge, stuck=True, marks=marks)
        assert (len(left) == 0) is can
        assert (len(walls(edge, marks=marks)) == 0) is can                     # it moves: over that edge it goes now


def test_the_wall_comes_back_when_lifting_it_gave_no_way():
    marks, edge = EdgeMarks(climbs=.028, drops=.024, front=.13), step(.022, left=.2)
    there = [len(walls(edge, stuck=True, marks=marks)) > 0 for _ in range(150)]      # 30 s behind somebody who stands in the way
    assert there[0] and not there[45] and there[80] and not there[-15]


def test_a_stop_for_a_person_lifts_no_wall():
    marks, edge = EdgeMarks(climbs=.028, drops=.024, front=.13), step(.022, left=.2)
    assert all(len(walls(edge, stuck=False, marks=marks)) for _ in range(150))


def test_no_new_wall_right_in_front_of_the_bumper_or_along_the_way():
    assert len(walls(step(.045, x=.30))) == 0 and len(walls(step(.045, normal=math.radians(70)))) == 0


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


def test_an_edge_that_turns_out_too_high_is_a_wall_even_after_it_was_to_be_driven_over():
    marks, e = EdgeMarks(.028, .024, .13), Edge(2.5, 0.0, 0.0, .025, .2, -1.7, 30.0, True, False)
    for stuck in [True] * 45 + [False]:
        marks.walls([e], (0, 0, 0), lambda p: np.abs(p[:, 1]) < 1.3, stuck, .2)
    assert marks.taken and not len(marks.walls([e], (0, 0, 0), lambda p: np.abs(p[:, 1]) < 1.3, False, .2))
    e.height = .045
    assert len(marks.walls([e], (0, 0, 0), lambda p: np.abs(p[:, 1]) < 1.3, False, .2))


def test_an_edge_over_the_whole_walk_is_a_wall_only_while_it_reads_too_high():
    marks, e = EdgeMarks(.028, .024, .13), Edge(2.5, 0.0, 0.0, .031, 1.7, -1.7, 30.0, False, False)
    assert len(marks.walls([e], (0, 0, 0), lambda p: np.abs(p[:, 1]) < 1.3, False, .2))
    e.height = .025
    assert not len(marks.walls([e], (0, 0, 0), lambda p: np.abs(p[:, 1]) < 1.3, False, .2))


def test_turns_without_ground_after_some_with_ground_are_no_crash():
    finder, g = SlabEdges(), np.random.default_rng(0)
    for k in range(10):
        finder.add(np.c_[g.uniform(.3, 5.4, 3000), g.uniform(-1.6, 1.6, 3000), g.normal(0, .01, 3000)], (k * .09, 0, 0))
    for k in range(100):
        finder.add(np.c_[np.full(400, 1.0), g.uniform(-1, 1, 400), g.uniform(.3, 1, 400)], (.9 + k * .09, 0, 0))
    assert finder.edges == [] or finder.edges[0].x < 9
