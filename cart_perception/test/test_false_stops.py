"""The two rules of 30 December 2026 against stops for nothing: what they let pass, and what they must never let pass.

The drives behind them are in tests/false_stops; these tests hold the rules themselves. Simulation and made-up numbers only."""
import math

import numpy as np
from cart_perception import core, sweep3d

POSE = (0.0, 0.0, 0.0)
INF = math.inf


# ---- one curb sensor: readings without an answer
def lone(pattern, other="....", slopes=None):
    gone = [c == "x" for c in pattern]
    slopes = slopes or [INF if g else 0.01 for g in gone[-3:]]
    return core.lone_losses(slopes, gone, [c == "x" for c in other], 0.0, core.RAMP_SLOPE + .035)


def test_a_lost_reading_here_and_there_is_no_drop():
    assert lone("...x") and lone(".x.x") and lone("..x.")


def test_two_in_a_row_are_a_drop():
    assert not lone("..xx") and not lone(".xx.") and not lone("xxxx")


def test_three_of_five_are_a_drop():
    assert not lone("x.x.x")                             # weeds over a ditch: some beams end on a leaf


def test_a_loss_on_both_sides_is_a_drop():
    assert not lone(".x.x", other="...x")                # a narrow slot across the path


def test_a_measured_fall_beside_a_lost_reading_is_a_drop():
    assert not lone(".x.x", slopes=[INF, 0.40, INF])


# ---- 3D lidar: noise of the ground
def ground(sigma, seed=0, n=6000):
    g = np.random.default_rng(seed)
    x = g.uniform(.3, 3.0, n)
    return np.c_[x, g.uniform(-.5, .5, n), g.normal(0, sigma, n) * .8 / np.hypot(x - .03, .8)]      # noise along the beam, seen from 0.8 m up


def sweep(pts, sure=4.0):
    return sweep3d.sweep_clearance(pts, .2565, .277, sure_sigmas=sure)


def brick(height, seed=1, x=1.2, n=40):
    g = np.random.default_rng(seed)
    return np.c_[g.uniform(x, x + .1, n), g.uniform(-.1, .1, n), g.uniform(0, height, n)]


def test_noisy_ground_is_no_thing():
    clouds = [ground(.045, s) for s in range(20)]
    assert sum(sweep(c, sure=0)["kind"] == "thing" for c in clouds) >= 15       # main stops for it
    assert sum(sweep(c)["kind"] == "thing" for c in clouds) <= 3


def test_a_low_thing_on_noisy_ground_is_still_a_thing():
    for s in range(20):
        pts = np.r_[ground(.03, s), brick(.14, s) + [0, 0, 0]]
        assert sweep(pts)["clear_m"] < 1.1, s


def test_a_hole_does_not_make_a_thin_stake_pass_as_noise():
    """Found by an attacker: the hole's low returns looked like noise, and a stake of 15 cm was gone"""
    for s in range(20):
        g = np.random.default_rng(100 + s)
        flat = ground(.012, s)
        flat[(np.abs(flat[:, 1]) < .14) & (np.abs(flat[:, 0] - 1.0) < .3), 2] -= .20
        stake = np.c_[g.uniform(1.0, 1.02, 5), g.uniform(.20, .22, 5), g.uniform(.09, .16, 5)]
        assert sweep(np.r_[flat, stake])["clear_m"] < .9, s


def test_what_earlier_clouds_said_about_the_noise_counts():
    """Uneven grass looks like a noisy lidar. The lidar was quiet on the pavement before, so what sticks out of the grass is a thing"""
    clouds = [ground(.045, s) for s in range(20)]
    assert all(sweep3d.sweep_clearance(c, .2565, .277, known_noise=.01) | {"noise_m": 0} == sweep(c, sure=0) | {"noise_m": 0} for c in clouds)


def test_quiet_ground_changes_nothing():
    for s in range(5):
        pts = np.r_[ground(.012, s), brick(.10, s)]
        new, main = sweep(pts), sweep(pts, sure=0)
        assert {k: new[k] for k in main} == main


def test_a_person_never_counts_as_noise():
    g = np.random.default_rng(3)
    person = np.c_[g.uniform(1.0, 1.2, 8), g.uniform(-.1, .1, 8), g.uniform(.3, .8, 8)]     # only eight returns, all well over the ground
    assert sweep(np.r_[ground(.045), person])["clear_m"] < 1.0
