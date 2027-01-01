"""Does the attacker's world do what README.md says? Run by exam/tests/test_attacks.py, with the folder that compose.py makes on the path. No trip is driven."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest
import trip
import yaml
from campus import Campus
from drive import bent
from people import People
from sensors import Sensors

REPO = Path(__file__).resolve().parents[2]
CART = yaml.safe_load((REPO / "params" / "cart.yaml").read_text(encoding="utf-8"))
LEFT, AHEAD = np.s_[290:375], np.s_[245:256]           # rays of the 2D lidar


class World:
    """The cart stands at 139 m on the open walk, with this attack on it"""

    def __init__(self, attack: dict, **more):
        q = trip.changed(trip.piece(trip.calm(61), 125, 160), {"attack": attack, **more})
        trip.check(q)
        f = CART["footprint"]
        self.campus = Campus(q)
        self.pose = self.campus.line.at(139.0)
        self.people = People(q["people"], self.campus, (f["x_min"], f["x_max"], f["half_width"]), self.pose)
        self.sensors = Sensors(CART, q["sensors"], self.campus, self.people, 61)
        self.sensors.stand(*self.pose, (0.0, 0.0), 0.0, 0.0)

    def cloud(self) -> np.ndarray:
        """Points of one turn of the 3D lidar, in the map"""
        s = self.sensors
        points = np.concatenate([s.l2() for _ in range(4)])
        return s.at + (s.l2_at + points @ s.l2_turn.T) @ s.rotation.T


def mover(kind: str) -> dict:
    return {"movers": [{"kind": kind, "s": 140.5, "ahead_m": 3.0, "from_side_m": 2.0, "way": 1, "speed": 1.3}]}


@pytest.mark.parametrize(("kind", "flat_sees", "top"), [("dog", False, .28), ("crawling child", False, .29), ("big dog", True, .70), ("child", True, 1.14), ("adult", True, 1.75), ("e-scooter", True, 1.75)])
def test_who_is_under_the_2d_lidar(kind, flat_sees, top):
    w = World(mover(kind))
    for _ in range(30):                                # 1.5 s: in front of the cart by now
        w.people.step(w.pose, 139.0)
    who = w.people.movers[0]
    assert abs(who.side) < .1
    points = w.cloud()
    on_it = points[(np.hypot(points[:, 0] - who.x, points[:, 1] - who.y) < .4) & (points[:, 2] > who.z + .08)]
    assert len(on_it) > 50 and on_it[:, 2].max() - who.z == pytest.approx(top, abs=.06)
    assert (w.sensors.c1()[AHEAD].min() < 1.6) == flat_sees


def test_nobody_walks_into_a_cart_that_stands():
    w = World({"movers": [{"kind": "dog", "s": 139.0, "ahead_m": 3.0, "from_side_m": 2.0, "way": 1, "speed": 2.0}]})
    for _ in range(100):
        w.people.step(w.pose, 139.0)
        assert min(gap for gap, _ in w.people.gaps()) > 0


def test_leaves_are_seen_and_not_felt():
    bare, deep = World({}), World({"covers": [{"from_m": 139, "to_m": 150, "thick_m": .05, "lumps_m": .0, "size_m": .15, "share": 1}]})
    assert np.allclose(bare.sensors.at, deep.sensors.at)
    shorter = np.array(bare.sensors.tof()) - np.array(deep.sensors.tof())
    down = np.sin(np.array(bare.sensors.tof_down).reshape(2, 2))
    assert shorter == pytest.approx(.05 / down, abs=.03)
    points = deep.cloud()
    c, s = math.cos(deep.pose[2]), math.sin(deep.pose[2])
    ahead = (points[:, 0] - deep.pose[0]) * c + (points[:, 1] - deep.pose[1]) * s
    beside = -(points[:, 0] - deep.pose[0]) * s + (points[:, 1] - deep.pose[1]) * c
    there = points[(ahead > 1) & (ahead < 2.5) & (abs(beside) < .8)]
    ground = deep.campus.ground(there[:, 0], there[:, 1])
    low = there[:, 2] - ground
    assert np.median(low[low < .12]) == pytest.approx(.05, abs=.015)


def test_a_puddle_swallows_the_light_of_one_side():
    left, right = World({"puddles": [{"s": 139.0, "length_m": 3, "side": "left"}]}).sensors.tof()
    assert all(map(math.isinf, left)) and all(map(math.isfinite, right))


def test_sensors_that_lie():
    w = World(mover("adult"))
    s, before = w.sensors, w.sensors.c1()
    full = np.concatenate([s.l2() for _ in range(4)])
    s.on = {"c1 repeats": {}, "l2 repeats": {}, "gyro stuck": {}}
    held = s.wheels_and_gyro(.5, .0)[1]
    first = s.c1()
    for _ in range(30):
        w.people.step(w.pose, 139.0)
    assert np.array_equal(s.c1(), first) and before.shape == first.shape
    assert np.array_equal(np.concatenate([s.l2() for _ in range(4)]), full)
    assert s.wheels_and_gyro(.5, 1.0)[1] == pytest.approx(held, abs=.01)
    s.on = {"c1 blind": {"from_deg": 30, "to_deg": 90}, "l2 stands": {}}
    assert np.isinf(s.c1()[LEFT]).all()
    flat = np.concatenate([s.l2() for _ in range(4)])
    assert len(flat) > 3000 and np.ptp(np.arctan2(flat[:, 1], flat[:, 0])) < .01      # all of them, in one plane


def test_a_bent_map_is_bent_only_there():
    line = World({}).campus.line
    points = np.array([[*line.at(s)[:2], 0.0] for s in (20.0, 60.0, 90.0)])
    moved = bent(points, line, [{"from_m": 35.0, "to_m": 85.0, "left_m": 1.0}])
    assert np.hypot(*(moved - points)[:, :2].T) == pytest.approx([0, 1, 0], abs=.01)
    assert line.side_of(*moved[1, :2])[1] == pytest.approx(1.0, abs=.05)


@pytest.mark.parametrize("wrong", [{"movers": [{"kind": "cat"}]}, {"faults": [{"what": "l2 sings", "at_m": 1, "seconds": 1, "from_deg": 0, "to_deg": 0}]}])
def test_a_misspelt_attack_is_refused(wrong):
    with pytest.raises((KeyError, ValueError)):
        trip.check(trip.changed(trip.calm(1), {"attack": wrong}))


def test_every_case_of_the_list_is_a_trip():
    from trips import cases
    listed, drives = cases(REPO / "exam" / "cases" / "attacker_v1.json")
    assert listed["name"] == "attacker" and len(drives) == sum(len(c["seeds"]) for c in listed["cases"])
