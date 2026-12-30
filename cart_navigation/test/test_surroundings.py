"""What stands round the cart bears out the wheels, or does not. SIMULATION ONLY, seen by the made-up L2 of fake_l2.py."""
import numpy as np
from cart_perception.sweep3d import to_base
from fake_l2 import MOUNT, Scene

from cart_navigation.saved_map import upright_faces
from cart_navigation.surroundings import Surroundings

CARS = [(x, x + 1.8, side, side + 4.4, 0, 1.6) for x in range(-12, 40, 3) for side in (4.0, -8.4)]


def drive(clouds, forward=.5, wheels=.5, aside=0.0, boxes=CARS, moves=0.0):
    """A cloud a second. forward, aside: how far the cart moves in that time; wheels: how far they say; moves: how far everything else does"""
    s = Surroundings()
    for k in range(clouds):
        x, y = forward * k - moves * k, aside * k
        scene = Scene([(a - x, b - x, c - y, d - y, e, f) for a, b, c, d, e, f in boxes], seed=k)
        p, n = upright_faces(to_base(np.vstack([scene.cloud() for _ in range(3)]), MOUNT), 0.0, 0.0)
        s.cloud(float(k), p, n, np.array([wheels * k, 0.0, 0.0]), wheels * k)
    return s


def test_past_parked_cars_the_wheels_are_borne_out():
    s = drive(16)
    assert s.held_since is not None and s.held_since < 3
    assert np.hypot(*(s.at[:2] - [7.5, 0.0])) < .15


def test_wheels_that_spin_are_found_out():
    s = drive(12, forward=0.0)
    assert s.moved_at > 0 and np.hypot(*s.at[:2]) < .6                                 # the wheels say 5.5 m


def test_a_cart_pushed_aside_is_found_out():
    s = drive(12, aside=.25)
    assert s.moved_at > 0 and np.hypot(*(s.at[:2] - [5.5, 2.75])) < .3


def test_past_parked_cars_nothing_is_found_out_when_nothing_happens():
    assert drive(16).moved_at < 0


def test_on_an_open_lawn_nothing_is_said():
    s = drive(8, boxes=())
    assert s.held_since is None
    assert np.allclose(s.place(np.array([3.5, 0.0, 0.0]))[:2], [3.5, 0.0])                 # and the wheels go on alone
