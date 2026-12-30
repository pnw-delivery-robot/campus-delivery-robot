"""The three rules of 30 December 2026 against stops for nothing: what they let pass, and what they must never let pass.

The drives behind them are in tests/false_stops; these tests hold the rules themselves. Simulation and made-up numbers only."""
import math

import numpy as np
from cart_perception import core, sweep3d

POSE = (0.0, 0.0, 0.0)
INF = math.inf


# ---- one curb sensor: readings without an answer
def lost(pattern, slopes=None, enough=3):
    gone = [c == "x" for c in pattern]
    slopes = slopes or [INF if g else 0.01 for g in gone[-3:]]
    return core.only_lost(slopes, gone, 0.0, core.RAMP_SLOPE + .035, enough)


def test_one_or_two_lost_readings_are_no_drop():
    assert lost("...x") and lost("..xx") and lost(".x.x")


def test_three_of_four_lost_readings_are_a_drop():
    assert not lost(".xxx") and not lost("xx.x") and not lost("x.xx") and not lost("xxxx")


def test_a_measured_fall_beside_a_lost_reading_is_a_drop():
    assert not lost("..x", [0.01, 0.40, INF])


def test_enough_2_is_main():
    assert lost("..x", enough=2) and not lost("x.x", enough=2) and not lost(".xx", enough=2)


# ---- 3D lidar: noise of the ground
def ground(sigma, seed=0, n=6000):
    g = np.random.default_rng(seed)
    return np.c_[g.uniform(.3, 3.0, n), g.uniform(-.5, .5, n), g.normal(0, sigma, n)]


def sweep(pts, sure=4.0):
    return sweep3d.sweep_clearance(pts, .2565, .277, sure_sigmas=sure)


def brick(height, seed=1, x=1.2, n=40):
    g = np.random.default_rng(seed)
    return np.c_[g.uniform(x, x + .1, n), g.uniform(-.1, .1, n), g.uniform(0, height, n)]


def test_noisy_ground_is_no_thing():
    clouds = [ground(.035, s) for s in range(20)]
    assert sum(sweep(c, sure=0)["kind"] == "thing" for c in clouds) >= 15       # main stops for it
    assert sum(sweep(c)["kind"] == "thing" for c in clouds) <= 3


def test_a_low_thing_on_noisy_ground_is_still_a_thing():
    for s in range(20):
        pts = np.r_[ground(.03, s), brick(.14, s) + [0, 0, 0]]
        assert sweep(pts)["clear_m"] < 1.1, s


def test_quiet_ground_changes_nothing():
    for s in range(5):
        pts = np.r_[ground(.012, s), brick(.10, s)]
        assert sweep(pts) == sweep(pts, sure=0)


def test_a_person_never_counts_as_noise():
    g = np.random.default_rng(3)
    person = np.c_[g.uniform(1.0, 1.2, 8), g.uniform(-.1, .1, 8), g.uniform(.3, .8, 8)]     # only eight returns, all well over the ground
    assert sweep(np.r_[ground(.045), person])["clear_m"] < 1.0


# ---- the near side of people beside
def track(sides, x=1.0, dt=.1):
    """Somebody whose nearest point was so far to the left, one value per scan, the newest last"""
    tr = core.Track(1, x, sides[-1] + .1, t_last=0.0, at=(x, sides[-1] + .1))
    for k, y in enumerate(sides):
        tr.near_side.append(((k - len(sides) + 1) * dt, x, y))
    return tr


def test_someone_who_keeps_to_the_side_does_not_come_nearer():
    assert core.coming_nearer(track([.70, .71, .69, .70, .71, .70, .69, .70]), POSE)[0] == 0


def test_someone_who_steps_in_comes_nearer_at_once():
    for v in (.4, .9):                                   # m/s, one scan after the first step
        speed, _, _ = core.coming_nearer(track([.70, .70, .70, .70, .70, .70 - v / 10]), POSE)
        assert speed > .9 * v, v
    for v in (.6, 1.0, 1.5):                             # two scans after it
        speed, edge, sure = core.coming_nearer(track([.9, .9, .9, .9, .9, .9 - v / 10, .9 - v / 5]), POSE)
        assert speed > .4 and edge < .9 and sure, v


def test_too_short_a_look_or_a_single_jump_is_left_to_the_tracks_own_speed():
    assert core.coming_nearer(track([.7, .7, .5]), POSE) is None
    assert core.coming_nearer(track([.7, .7, .7, .7, .7, .5]), POSE) is None


def test_near_side_is_the_point_nearest_to_the_cart():
    tr = core.Track(1, 1.0, .8, t_last=5.0, at=(1.0, .8))
    core.note_near_sides([tr], [(1.0, .95, 0), (1.1, .62, 0), (1.0, .1, 0)], POSE, 5.0)      # the last one is somebody else's
    assert tr.near_side[-1] == (5.0, 1.1, .62)
