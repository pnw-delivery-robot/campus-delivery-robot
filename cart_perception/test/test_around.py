"""What stands round the cart, the short memory of it, and slowing down before it (around.py). Logic only, no ROS, no hardware."""
import math

import numpy as np
import pytest

from cart_perception import around

BODY = (-0.5035, 0.2565, 0.277)
TOP = 0.90


def ground(rng, slope=0.0, noise=0.012, n=9000):
    p = np.stack([rng.uniform(-0.3, 1.7, n), rng.uniform(-1.8, 1.8, n)], 1)
    return np.c_[p, slope * np.maximum(p[:, 0] - BODY[1], 0) + rng.normal(0, noise, n)]


def block(rng, x, y, half, low, high, n=60):
    return np.c_[rng.uniform(x - half, x + half, n), rng.uniform(y - half, y + half, n), rng.uniform(low, high, n)]


def seen(*parts):
    return around.near_things(np.concatenate(parts), BODY, TOP)


# ---------------------------------------------------------------- one cloud
@pytest.mark.parametrize("slope", [-1 / 12, 0.0, 1 / 12])
@pytest.mark.parametrize("noise", [0.008, 0.02])
def test_bare_ground_and_legal_ramps_hold_nothing(slope, noise):
    for seed in range(20):
        things, drops = seen(ground(np.random.default_rng(seed), slope, noise))
        assert len(things) == 0 and len(drops) == 0


@pytest.mark.parametrize("low, high", [(0.0, 0.12), (0.45, 0.50), (0.0, 0.85)])
def test_low_things_overhanging_things_and_people_are_found_where_they_are(low, high):
    rng = np.random.default_rng(1)
    things, _ = seen(ground(rng), block(rng, 0.8, 0.6, 0.06, low, high))
    assert len(things) and np.abs(things - (0.8, 0.6)).max() < 0.10


def test_a_wall_does_not_become_its_own_ground():
    rng = np.random.default_rng(2)
    p = ground(rng)
    wall = np.c_[rng.uniform(-0.3, 1.7, 2000), rng.uniform(0.60, 0.62, 2000), rng.uniform(0.0, 0.9, 2000)]
    things, _ = seen(p[p[:, 1] < 0.6], wall)
    assert len(things) > 20 and things[:, 1].min() > 0.5


@pytest.mark.parametrize("deep", [0.10, 0.13, 0.16])
@pytest.mark.parametrize("away", [0.40, 0.60, 0.95, 1.40])
def test_a_curb_down_beside_the_cart_is_a_drop_also_farther_away(deep, away):
    """Found by the attack of 31 Dec: more than 35 cm from the tyre no curb was found"""
    p = ground(np.random.default_rng(3), n=20000)
    p[p[:, 1] > away, 2] -= deep
    p = p[(p[:, 1] < away) | (p[:, 1] > away * (1 + deep / (0.8 - deep)))]               # the lidar, 0.8 m up, does not see the foot of the step
    _, drops = seen(p)
    beside = drops[np.abs(drops[:, 0]) < 0.25]
    assert len(beside) and away - 0.16 < beside[:, 1].min() < away + 0.03


def test_a_legal_ramp_down_and_grass_lower_than_the_walk_are_no_drops():
    p = ground(np.random.default_rng(4), n=20000)
    p[:, 2] -= np.maximum(p[:, 1] - 0.4, 0) / 12
    p[p[:, 1] < -0.6, 2] -= 0.04
    assert not len(seen(p)[1])


@pytest.mark.parametrize("at", [0.05, 0.3, 0.6, 1.0])
def test_the_top_of_a_ramp_is_no_drop_for_a_cart_whose_lidar_sits_a_little_crooked(at):
    """Found with the drives on ramps, 31 Dec: 1:12 down, 1.5 degrees of mounting error, and the lidar's lines leave cells empty"""
    p = ground(np.random.default_rng(6), n=2500)
    p[:, 2] -= np.maximum(p[:, 0] - at, 0) / 12 + math.radians(1.5) * np.abs(p[:, 1]) + math.radians(1.0) * np.maximum(p[:, 0], 0)
    assert not len(seen(p)[1])


# ---------------------------------------------------------------- memory
NOBODY = lambda x, y, by_3d: np.zeros(len(x), bool)  # noqa: E731 - no lidar looks at the place
STILL, NONE = (0.0, 0.0, 0.0), np.zeros((0, 2))


def kept_after(look_for, moves=0.0):
    a = around.Surroundings()
    for k in range(round(look_for / 0.1) + 1):
        a.look("thing", np.array([[0.5 + moves * k * 0.1, 0.5]]), STILL, k * 0.1, False, 0.0)
        a.forget(STILL, k * 0.1, 0.0, NOBODY)
    return a, look_for


def test_what_stood_still_is_remembered_beside_a_cart_that_has_driven_on():
    a, t = kept_after(1.5)
    pose = (1.0, 0.0, math.pi / 2)
    assert a.remembered("thing", pose, t + 60.0, 1.0)[0] == pytest.approx(np.array([[0.5, 0.5]]), abs=0.03)
    assert not len(a.remembered("drop", pose, t + 60.0, 1.0)[0])


def test_who_walks_by_or_stands_for_a_moment_is_not_remembered():
    for look_for, moves in ((3.0, 0.5), (0.6, 0.0)):
        a, t = kept_after(look_for, moves)
        assert len(a.remembered("thing", STILL, t + 0.5, 0.0)[0]) == 0


def test_a_look_at_the_empty_place_ends_the_memory_and_so_does_driving_far():
    a, t = kept_after(1.5)
    a.forget(STILL, t + 1.0, 0.0, lambda x, y, by_3d: np.ones(len(x), bool))
    assert not len(a.key)
    a, t = kept_after(1.5)
    a.forget(STILL, t + 9.0, 11.0, NOBODY)
    assert len(a.key)
    a.forget(STILL, t + 9.0, 13.0, NOBODY)
    assert not len(a.key)


@pytest.mark.parametrize("y", [0.5, 0.52, 0.54, 0.55, 0.56, 0.58])
def test_it_does_not_matter_where_in_the_grid_a_thing_stands(y):
    a = around.Surroundings()
    for k in range(15):
        a.look("thing", np.array([[0.55, y]]), STILL, k * 0.1, False, 0.0)
    assert len(a.remembered("thing", STILL, 3.0, 0.0)[0]) == 1


def test_a_curb_that_it_passes_at_full_speed_is_remembered_all_along():
    """Found on 31 Dec with the attack's drives: from a rolling cart each look puts the edge a few centimetres elsewhere, and it was kept only where the cart had stood"""
    a, rng = around.Surroundings(), np.random.default_rng(5)
    for k in range(40):
        x = 0.06 * k
        squares = np.arange(-0.25, 2.5, 0.10)           # base_link squares, as near_things gives them
        a.look("drop", np.c_[squares, rng.choice([-1.05, -1.15], len(squares))], (x, 0.0, 0.0), k * 0.1, True, x)
        a.forget((x, 0.0, 0.0), k * 0.1, x, NOBODY)
    along = a.remembered("drop", STILL, 6.0, 2.34)[0][:, 0]
    assert np.diff(np.sort(along[along < 2.2])).max() < 0.10


def test_places_far_from_where_odometry_began_keep_their_centimetre():
    a = around.Surroundings()
    at = (-320.0, 415.0, 2.0)
    for k in range(15):
        a.look("drop", np.array([[-0.4, -0.5], [0.3, 0.9]]), at, k * 0.1, True, 0.0)
    back = a.remembered("drop", at, 3.0, 0.0)[0]
    assert sorted(map(tuple, back)) == [pytest.approx(p, abs=0.03) for p in ((-0.4, -0.5), (0.3, 0.9))]


# ---------------------------------------------------------------- how long it can go on
def touch(p, v, w, watched=None):
    return around.until_touch(np.array([p], float), v, w, BODY, 0.05, 4.0, v > 0 if watched is None else watched)[0]


def test_until_touch_agrees_with_the_sum_by_hand():
    assert touch((-1.0, 0.0), -0.3, 0.0) == pytest.approx((1.0 - 0.5035 - 0.05) / 0.3, abs=0.1)
    corner = math.hypot(BODY[0], BODY[2])
    at = math.atan2(BODY[2], BODY[0]) + 0.5                                             # half a radian on from the rear left corner
    t = touch((corner * math.cos(at), corner * math.sin(at)), 0.0, 0.4)
    assert 0.6 < t < 1.25                                                               # 1.25 s to the corner itself, less the 5 cm


def test_a_point_that_is_inside_the_room_behind_already_still_stops_the_way_towards_it():
    for y in (0.0, 0.2, BODY[2] - 0.005, BODY[2] + 0.02):             # near its side edge too: found on 31 Dec with somebody lying there
        p = np.array([[-0.55, y]])
        assert around.until_touch(p, -0.3, 0.0, BODY, 0.05, 1.0, False, 0.10)[0] == 0.0
        assert around.until_touch(p, 0.3, 0.0, BODY, 0.05, 1.0, False, 0.10)[0] == math.inf


def test_straight_on_is_left_to_the_corridor_but_not_for_an_edge():
    assert touch((1.0, 0.0), 0.5, 0.0) == math.inf and touch((1.0, 0.0), 0.5, 0.0, watched=False) < 1.6


def test_inside_the_margin_only_the_way_towards_it_is_blocked():
    beside = (-0.3, BODY[2] + 0.02)
    assert touch(beside, 0.0, -0.3) == 0.0 and touch(beside, 0.0, 0.3) == math.inf
    assert touch(beside, -0.3, 0.0) == math.inf and touch(beside, 0.3, 0.0, watched=False) == math.inf


def test_slowing_down_leaves_room_to_stop():
    for speed, wait, a, left in ((0.6, 0.3, 0.48, 0.9), (0.3, 0.3, 0.48, 0.5), (0.2, 0.3, 0.48, 0.05)):
        k = around.slow_down(left, speed, wait, a)
        assert 0 < k <= 1 and k * speed * wait + (k * speed) ** 2 / (2 * a) <= left * speed + 1e-9
    assert around.slow_down(math.inf, 0.5, 0.3, 0.5) == 1.0 and around.slow_down(0.0, 0.5, 0.3, 0.5) == pytest.approx(0.0, abs=1e-9)


def test_a_cart_that_crawls_keeps_its_distance_too():
    """Found by the attack of 31 Dec: under 3 mm/s nothing counted as closer"""
    for v in (-0.3, -0.03, -0.003):
        assert touch((-0.56, 0.0), v, 0.0) < 0.02 / -v + 1e-6


# ---------------------------------------------------------------- the guard
class Backing:
    """A cart that backs towards something it has passed, on a guard alone"""

    def __init__(self, place=(-1.3, 0.0)):
        self.g = around.Guard(BODY, 0.8, 0.3, 0.05, 0.10, 1.0)
        self.t, self.x, self.v = 0.0, 0.0, 0.0
        for _ in range(15):                             # it is seen for a while, and then never again
            self.g.scan(np.array([place]), STILL, self.t, NOBODY)
            self.step(0.0)
        self.speeds = []

    def step(self, v, inch=False):
        self.t += 0.1
        self.v = self.g.limit(v, 0.0, self.t, (self.x, 0.0, 0.0), inch, asked=v != 0)[0]
        self.x += self.v * 0.1
        self.g.rolled(self.v, 0.0, 0.1)

    def run(self, seconds, v, inch=False):
        for _ in range(round(seconds * 10)):
            self.step(v, inch)
            self.speeds.append(-self.v)


def test_it_slows_down_in_steps_and_stops_before_what_it_remembers():
    c = Backing()
    c.run(12.0, -0.3)
    assert c.v == 0.0 and 0.05 < 1.3 + c.x - 0.5035 < 0.25
    between = [q for q in c.speeds if 0 < q < 0.29]
    assert len(between) >= 3 and between == sorted(between, reverse=True)


def test_forward_stays_free_and_only_a_persons_word_empties_the_place():
    c = Backing()
    c.run(12.0, -0.3)
    c.run(5.0, -0.3, inch=True)                         # the inch button while pulling on changes nothing
    c.run(1.5, 0.0, inch=True)                          # nor does letting go for a moment, as everybody does who inches
    c.run(2.0, -0.3, inch=True)
    c.run(5.0, 0.0)                                     # nor a long rest without the button
    c.run(2.0, -0.3)
    assert c.v == 0.0
    c.run(1.5, 0.3)
    assert c.v == pytest.approx(0.3)
    c.run(4.0, -0.3)
    assert c.v == 0.0
    c.run(3.2, 0.0, inch=True)                          # 3 s of holding it and asking for nothing do
    c.run(2.5, -0.3, inch=True)
    assert c.v == pytest.approx(-0.15)
    c.run(4.0, -0.3, inch=True)
    assert c.v == pytest.approx(-0.3)


def test_the_persons_word_holds_for_that_place_alone_and_never_for_an_edge():
    g = around.Guard(BODY, 0.8, 0.3, 0.05, 0.10, 0.0)
    things, edge = np.array([[-0.60, 0.0], [-1.40, 0.0]]), np.array([[-0.60, 0.2]])
    for k in range(15):
        g.cloud(things, edge, STILL, k * 0.1)
    assert g.limit(-0.3, 0.0, 3.0, STILL)[0] == 0.0
    g.spot = things[:1]
    for k in range(40):
        g.limit(0.0, 0.0, 3.0 + k * 0.1, STILL, inch=True, asked=False)
    left = g.around.remembered("thing", STILL, 8.0, 0.0)[0]
    assert left == pytest.approx(things[1:], abs=0.03)
    assert g.limit(-0.3, 0.0, 8.0, STILL)[0] == 0.0 and g.why == "edge-remembered"


def test_a_stop_by_the_monitor_is_no_letting_go():
    """Found by the attack of 31 Dec: a second without the 3D lidar, and the cart went on into the chair that it remembered"""
    c = Backing()
    c.run(12.0, -0.3, inch=True)
    for _ in range(60):
        c.t += 0.1
        c.g.limit(0.0, 0.0, c.t, (c.x, 0.0, 0.0), True, asked=True)
    c.run(3.0, -0.3, inch=True)
    assert c.v == 0.0


def test_without_odometry_for_a_moment_and_after_it_starts_anew_the_memory_is_there():
    c = Backing()
    c.run(2.0, -0.3)
    for _ in range(8):
        c.t += 0.1
        c.g.scan(NONE, None, c.t, NOBODY)
    new = (5.0, -3.0, 1.0)
    c.g.move((c.x, 0.0, 0.0), new)
    p = c.g.around.remembered("thing", new, c.t, c.g.way)[0]
    assert p == pytest.approx(np.array([[-1.3 - c.x, 0.0]]), abs=0.05)


def test_a_silent_3d_lidar_has_not_seen_that_a_place_is_empty():
    g = around.Guard(BODY, 0.8, 0.3, 0.05, 0.10, 0.0)
    everywhere = lambda x, y, by_3d: np.ones(len(x), bool)  # noqa: E731 - as if it looked there
    for k in range(15):
        g.cloud(np.array([[1.0, 0.8]]), NONE, STILL, k * 0.1)
    for k in range(15, 60):
        g.scan(NONE, STILL, k * 0.1, everywhere)
    assert len(g.around.key) == 1
    g.cloud(NONE, NONE, STILL, 6.0)
    g.scan(NONE, STILL, 6.0, everywhere)
    assert not len(g.around.key)


def test_a_shaking_thumb_does_not_make_a_turn_into_backing():
    """12 cm behind the middle is free for a turn on the spot, whether the stick says 0 or a hair less"""
    for v in (0.0, -0.002):
        g, w = around.Guard(BODY, 0.8, 0.3, 0.05, 0.10, 0.0), 0.0
        for k in range(30):
            g.scan(np.array([[-0.63, 0.0]]), STILL, k * 0.1, NOBODY)
            w = g.limit(v, 0.4, k * 0.1, STILL)[1]
        assert w == pytest.approx(0.4)


def test_what_a_sensor_sees_now_is_not_overruled():
    c = Backing()
    c.run(12.0, -0.3)
    c.run(1.0, 0.0)
    for _ in range(20):
        c.t += 0.1
        c.g.scan(np.array([[-0.60, 0.0]]), (c.x, 0.0, 0.0), c.t, NOBODY)
        assert c.g.limit(-0.3, 0.0, c.t, (c.x, 0.0, 0.0), True)[0] == 0.0


def test_without_odometry_it_goes_by_what_is_seen_now():
    g = around.Guard(BODY, 0.8, 0.3, 0.05, 0.10, 1.0)
    turned = {}
    for k in range(60):
        way = 0.4 if k < 30 else -0.4
        g.cloud(np.array([[-0.3, 0.33]]), NONE, None, k * 0.1)
        turned[way] = g.limit(0.0, way, k * 0.1, None)[1]
    assert not len(g.around.key) and turned == {0.4: 0.4, -0.4: 0.0}


def test_a_lidar_that_went_silent_leaves_nothing_that_moves_along_with_the_cart():
    g = around.Guard(BODY, 0.8, 0.3, 0.05, 0.10, 1.0)
    g.scan(np.array([[-0.65, 0.0]]), None, 0.0, NOBODY)
    g.cloud(np.array([[-0.65, 0.0]]), NONE, None, 0.0)
    v = [g.limit(-0.2, 0.0, k * 0.1, None, memory=False)[0] for k in range(20)]
    assert v[:7] == [0.0] * 7 and v[-1] == pytest.approx(-0.2)


# ---------------------------------------------------------------- the ultrasonic sensors behind
EARS = {"left": (-0.444, 0.15, math.pi), "right": (-0.444, -0.15, math.pi)}


class Listening(Backing):
    """Backs with two ultrasonic sensors and nothing remembered. far(x): what each of them says when the cart is there"""

    def __init__(self, far):
        self.g, self.far = around.Guard(BODY, 0.8, 0.3, 0.05, 0.10, 1.0, around.Echoes(EARS)), far
        self.g.echoes.proven = set(EARS)                # somebody held a hand in front of each
        self.t = self.x = self.v = 0.0
        self.speeds = []
        self.run(1.5, 0.0)                              # a stop ends when the way was free for a second, also the one at the start
        self.speeds = []

    def step(self, v, inch=False):
        self.g.scan(NONE, (self.x, 0.0, 0.0), self.t, NOBODY)
        for name in EARS:
            far = self.far(self.x, name)
            if far is not None:
                self.g.echo(name, far, (self.x, 0.0, 0.0), self.t)
        super().step(v, inch)


def board(x):
    """A wide board 1.2 m behind the axle, square to the way"""
    return 1.2 - 0.444 + x


def test_it_stops_before_something_that_only_the_ultrasonic_sensors_hear():
    c = Listening(lambda x, _: board(x) if board(x) < 1.5 else math.inf)
    c.run(10.0, -0.3)
    assert c.v == 0.0 and 0.05 < 1.2 + c.x - 0.5035 < 0.25 and c.g.why.startswith("echo")
    c.run(2.0, 0.3)
    assert c.v == pytest.approx(0.3)                    # away from it, at once


def test_a_low_thing_that_leaves_the_cone_as_the_cart_comes_closer_still_stops_it():
    c = Listening(lambda x, _: board(x) if board(x) > 0.40 else math.inf)
    c.run(10.0, -0.3)
    assert c.v == 0.0 and 1.2 + c.x - 0.5035 > 0.05


def test_a_shelf_that_leaves_the_cone_is_not_forgotten_for_the_wall_behind_it():
    c = Listening(lambda x, _: board(x) if board(x) > 0.40 else board(x) + 0.80)
    c.run(10.0, -0.3)
    assert c.v == 0.0 and 1.2 + c.x - 0.5035 > 0.05


def test_who_steps_away_behind_a_standing_cart_leaves_the_way_free():
    there = [True]
    c = Listening(lambda x, _: board(x) if there[0] else math.inf)
    c.run(10.0, -0.3)
    assert c.v == 0.0
    there[0] = False
    c.run(3.0, -0.3)
    assert c.v == pytest.approx(-0.3)


def test_one_made_up_echo_stops_nothing():
    said = iter([math.inf] * 12 + [0.1] + [math.inf] * 200)
    c = Listening(lambda _x, _: next(said))
    c.run(5.0, -0.3)
    assert min(c.speeds[12:]) == pytest.approx(0.3)


def test_a_silent_sensor_is_not_a_free_way():
    """It counts as nobody looking: slower where that is asked for, and what a lidar remembers still stops the cart"""
    g = around.Guard(BODY, 0.8, 0.3, 0.05, 0.10, 1.0, around.Echoes(EARS))
    g.echoes.proven = set(EARS)
    for k in range(20):
        g.echo("left", math.inf, STILL, k * 0.1)
        g.limit(-0.3, 0.0, k * 0.1, STILL)
    assert not g.echoes.listening(1.9) and g.limit(-0.3, 0.0, 1.9, STILL)[0] == pytest.approx(-0.2)
    g.echo("right", math.inf, STILL, 1.95)
    assert g.echoes.listening(2.0) and g.limit(-0.3, 0.0, 2.0, STILL)[0] == pytest.approx(-0.3)
    assert not g.echoes.listening(3.0)


def test_echoes_never_free_what_a_lidar_saw():
    c = Backing()
    c.g.echoes = around.Echoes(EARS)
    for _ in range(120):
        for name in EARS:
            c.g.echo(name, math.inf, (c.x, 0.0, 0.0), c.t)
        c.step(-0.3)
    assert c.v == 0.0


def test_without_odometry_the_newest_echo_still_stops_the_cart():
    g = around.Guard(BODY, 0.8, 0.3, 0.05, 0.10, 1.0, around.Echoes(EARS))
    for k in range(40):
        g.echo("left", math.inf if k < 20 else 0.15, None, k * 0.1)
        v = g.limit(-0.3 if k % 20 < 15 else 0.3, 0.0, k * 0.1, None)[0]
        assert k not in (14, 34) or v == pytest.approx(-0.2 if k == 14 else 0.0)         # free before it was heard: at 0.2, for the right one says nothing


@pytest.mark.parametrize("speed", [0.2, 0.4, 0.7, 1.0, 1.5])
def test_somebody_who_walks_up_from_behind_is_heard(speed):
    """Found by the review of 31 Dec: from 0.4 m/s on no two readings were alike, and the cart backed on"""
    x, sees = [-3.5], []
    c = Listening(lambda at, _: at - x[0] - 0.444 if at - x[0] - 0.444 < 1.5 else math.inf)
    x[0] = -1.9
    for _ in range(60):
        x[0] += speed * 0.1
        c.step(-0.3)
        sees.append((-x[0] + c.x - 0.5035, c.v))
        if sees[-1][0] < 0.05:
            break
    assert abs(sees[-1][1]) < 0.12, sees


def test_a_sensor_that_says_the_same_number_while_the_cart_rolls_is_broken_and_traps_nobody():
    c = Listening(lambda _x, name: 0.12 if name == "left" else math.inf)
    c.run(3.0, -0.3)
    assert c.v == 0.0                                   # it could be true
    c.run(1.0, 0.3)
    assert c.g.echoes.stuck == {"left"} and not c.g.echoes.listening(c.t)
    c.run(3.0, -0.3)
    assert c.v == pytest.approx(-0.2)                   # nobody looks there: slowly


def test_a_person_can_overrule_an_echo_until_the_sensor_says_something_else():
    says = [0.12]
    c = Listening(lambda _x, name: says[0] if name == "left" else math.inf)
    c.run(3.0, -0.3)
    assert c.v == 0.0
    c.run(3.5, 0.0, inch=True)
    c.run(2.0, -0.3, inch=True)
    assert c.v < -0.1
    says[0] = 0.05
    c.run(1.0, -0.3, inch=True)
    assert c.v == 0.0


def test_a_sensor_that_has_heard_nothing_yet_is_not_listening():
    e = around.Echoes(EARS)
    for k in range(30):
        for name in EARS:
            e.hear(name, math.inf, STILL, k * 0.1, 0.0, 0.0)
    assert not e.listening(2.9)
    for name in EARS:
        e.hear(name, 0.3, STILL, 3.0, 0.0, 0.0)
        e.hear(name, math.inf, STILL, 3.1, 0.0, 0.0)
    assert e.listening(3.1)


def test_a_turn_before_a_round_thing_does_not_make_the_sensor_a_broken_one():
    g = around.Guard(BODY, 0.8, 0.3, 0.05, 0.10, 1.0, around.Echoes(EARS))
    for k in range(40):
        g.rolled(0.0, 0.4, 0.1)
        g.echo("left", 0.5, None, k * 0.1)
    assert not g.echoes.stuck
