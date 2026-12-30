"""The position filter in a made-up street seen by the made-up L2 of fake_l2.py. SIMULATION ONLY: these hold the logic, not how good it is."""
import math

import numpy as np
import pytest
from cart_perception.sweep3d import to_base
from fake_l2 import MOUNT, Scene

from cart_navigation.cloud_match import Place, match, turned
from cart_navigation.position import Position
from cart_navigation.saved_map import SavedMap, seen_from, upright_points

WALLS = [(-12, -2, 4.0, 5.0, 0, 3), (0, 7, 5.5, 6.0, 0, 3), (9, 13, 4.0, 5.0, 0, 3), (15, 32, 5.0, 6.0, 0, 3),
         (-12, 3, -6.0, -5.0, 0, 3), (5, 8, -4.5, -4.0, 0, 3), (11, 32, -6.5, -6.0, 0, 3), (24, 25, -3.0, 2.0, 0, 3)]
TRUNKS = [(2.0, 2.6, .15, 0, 3), (6.5, -2.8, .20, 0, 3), (10.0, 2.4, .12, 0, 3), (13.5, -3.1, .18, 0, 3), (18.0, 2.7, .15, 0, 3)]
STEP = 0.1                                             # s


def grid(a0, a1, b0, b1):
    return (v.ravel() for v in np.meshgrid(np.arange(a0, a1, .1), np.arange(b0, b1, .1)))


def street(walls=WALLS, trunks=TRUNKS):
    """The street as an earlier drive would have saved it."""
    x, y = grid(-12, 32, -7, 7)
    out = [np.c_[x, y, 0 * x]]
    for x0, x1, y0, y1, z0, z1 in walls:
        for side in (y0, y1):
            x, z = grid(x0, x1, z0, z1)
            out.append(np.c_[x, 0 * x + side, z])
        for end in (x0, x1):
            y, z = grid(y0, y1, z0, z1)
            out.append(np.c_[0 * y + end, y, z])
    for x, y, radius, z0, z1 in trunks:
        a, z = grid(0, 2 * math.pi, z0, z1)
        out.append(np.c_[x + radius * np.cos(a), y + radius * np.sin(a), z])
    return np.vstack(out)


SAVED = SavedMap(street())


def cloud(x, y, walls=WALLS, trunks=TRUNKS):
    """Three turns of the lidar in base_link, from a cart that stands at x, y and looks along x."""
    s = Scene([(a - x, b - x, c - y, d - y, e, f) for a, b, c, d, e, f in walls], [(a - x, b - y, r, e, f) for a, b, r, e, f in trunks], seed=int(x * 10) + 7)
    return to_base(np.vstack([s.cloud() for _ in range(3)]), MOUNT)


class Trip:
    """A cart that drives along x at 0.5 m/s, a cloud every 0.9 s, GPS every 0.3 s."""

    def __init__(self, start=(0.0, 0.0, 0.0), saved=SAVED, spread=(.3, .3, math.radians(4)), witnesses=False):
        self.p, self.at, self.n = Position(saved, start, spread, -.45, MOUNT[:3], witnesses), np.zeros(2), 0
        self.sure, self.off = [], []

    def drive(self, seconds, speed=.5, wheels=1.0, gps=None, lidar=True, pushed=0.0, **scene):
        """wheels: how many metres they count for one; gps: how far off its fixes are, in m, or None without GPS; pushed: m/s to the left"""
        for _ in range(round(seconds / STEP)):
            self.at += [speed * STEP, pushed * STEP]
            self.p.move(STEP, speed * STEP * wheels, 0.0, 0.0)
            self.n += 1
            if gps is not None and self.n % 3 == 0:
                self.p.gps(self.at + gps + [-.45, 0], fixed=True)
            if lidar and self.n % 9 == 0:
                self.p.cloud(cloud(*self.at, **scene), 0.0, 0.0)
            self.sure.append(self.p.state() == "sure")
            self.off.append(math.dist(self.p.x[:2], self.at))
        return self

    def worst_while_sure(self):
        return max((o for o, s in zip(self.off, self.sure) if s), default=0.0)


def test_the_map_knows_the_ground_and_only_keeps_what_stands():
    assert SAVED.ground_height(3.0, 0.0) == pytest.approx(0.0, abs=.05)
    assert np.abs(SAVED.normals).max() <= 1 and len(SAVED.points) > 1000
    assert (SAVED.points[:, 2] > .3).mean() > .7


def test_the_lidar_bears_out_the_right_place_and_looks_through_a_wrong_one():
    view = seen_from(cloud(3.0, 0.0), np.array(MOUNT[:3]), 0.0, 0.0)
    there, through = SAVED.borne_out(view, np.array([3.0, 0.0, 0.0]), 0.0)
    there_not, through_more = SAVED.borne_out(view, np.array([6.0, 1.5, 0.0]), 0.0)
    assert there / (there + through) > .9 > .7 > there_not / (there_not + through_more)


def test_beside_one_long_wall_only_the_distance_to_it_is_corrected():
    wall = [(-40, 40, 3.0, 4.0, 0, 3)]
    p = upright_points(cloud(0.0, 0.0, walls=wall, trunks=()), 0.0, 0.0)
    x, y = grid(-40, 40, -3, 3)
    a, z = grid(-40, 40, 0, 3)
    saved = SavedMap(np.vstack([np.c_[x, y, 0 * x], np.c_[a, 0 * a + 3.0, z]]))
    before = np.diag([.3**2, .3**2, .05**2, 1e-4, 1e-6])
    m = match(saved, p, np.array([0.0, 0.3, 0.02, 1.0, 0.0]), before, 0.0)
    assert m.state[1] == pytest.approx(0.0, abs=.05) and m.state[2] == pytest.approx(0.0, abs=.01)
    assert m.cov[1, 1] < .05**2 and m.cov[0, 0] > .25**2                             # along the wall nothing was learned


def test_it_keeps_its_place_without_gps_and_with_wheels_that_count_wrong():
    t = Trip((.2, -.15, math.radians(2))).drive(30, wheels=1.04)
    assert np.mean(t.sure) > .9
    assert t.off[-1] < .15 and t.worst_while_sure() < .4


def test_told_a_wrong_start_it_finds_the_right_one_or_says_that_it_does_not_know():
    t = Trip((1.8, -1.0, math.radians(8)), spread=(1.0, 1.0, math.radians(8))).drive(15)
    assert t.worst_while_sure() < .4
    assert t.sure[-1] and t.off[-1] < .2


def test_on_the_map_of_another_street_it_is_never_sure():
    other = SavedMap(street([(x0 + 7, x1 + 7, y0 - 2, y1 - 2, 0, 3) for x0, x1, y0, y1, _, _ in WALLS], ()))
    assert not any(Trip(saved=other).drive(20).sure)


def test_on_a_mirrored_map_it_notices_in_the_end():
    """A known weakness, held here so that it does not get worse: the first clouds fit well enough, and it takes 14 s to doubt them."""
    mirrored = SavedMap(street([(x0, x1, -y1, -y0, 0, 3) for x0, x1, y0, y1, _, _ in WALLS], [(x, -y, r, 0, 3) for x, y, r, _, _ in TRUNKS]))
    t = Trip(saved=mirrored).drive(18)
    assert not any(t.sure[-30:])


def test_with_the_lidar_gone_and_no_gps_it_says_so_within_seconds():
    t = Trip().drive(9)
    assert t.sure[-1]
    t.drive(6, lidar=False)
    assert not t.sure[-1] and "nothing to hold on to" in t.p.state()


def test_gps_that_jumps_while_it_claims_centimetres_is_not_followed():
    t = Trip().drive(9, gps=0.0).drive(12, gps=np.array([0.0, 3.0]))
    assert t.worst_while_sure() < .4 and t.off[-1] < .25
    assert not t.p.gps_trusted


def test_gps_alone_holds_it_where_there_is_nothing_to_see():
    t = Trip().drive(20, gps=0.0, wheels=1.04, walls=(), trunks=())
    assert t.sure[-1] and t.off[-1] < .3


def test_lifted_and_put_down_elsewhere_it_stops_being_sure_and_finds_itself_again():
    t = Trip().drive(9)
    assert t.sure[-1]
    t.at += [1.0, 1.2]                                 # somebody carried it, the wheels heard nothing
    t.drive(12, speed=0.0)
    assert not all(t.sure[-120:])
    assert t.sure[-1] and t.off[-1] < .25
    assert any("found again" in n for n in t.p.notes)


def test_a_gap_in_the_wheels_words_makes_it_less_sure():
    p = Trip().drive(9).p
    before = p.sigma()
    p.blind(2.0)
    assert p.sigma() > before + 1.0 and p.state() != "sure"


def test_standing_still_teaches_it_the_gyros_error():
    p = Trip().p
    for _ in range(600):
        p.move(STEP, 0.0, 0.0, math.radians(.2) * STEP)
    assert math.degrees(p.x[4]) == pytest.approx(.2, abs=.02)


def test_what_is_no_number_changes_nothing():
    p = Trip().drive(5).p
    before = p.x.copy()
    p.gps([math.nan, 0.0], fixed=True)
    p.cloud(np.zeros((10, 3)), 0.0, 0.0)
    assert np.array_equal(p.x, before)


def test_angles_stay_between_minus_and_plus_180_degrees():
    assert turned(math.radians(350)) == pytest.approx(math.radians(-10))
    assert turned(math.radians(-190)) == pytest.approx(math.radians(170))


# ---- with the switch `witnesses` on: today's parked cars, which are not on the map, and GPS that lies
CARS = [(x, x + 1.8, side, side + 4.4, 0, 1.6) for x in range(-12, 40, 3) for side in (4.0, -8.4)]
FAR_WALL = SavedMap(street([(-12, 32, 30, 31, 0, 3)], ()))       # a map that says nothing about what stands here


def creep(witnesses):
    """GPS is right for 14 s and then creeps away by 1.5 m in 25 s, while it claims centimetres."""
    t = Trip(saved=FAR_WALL, witnesses=witnesses).drive(14, gps=0.0, walls=CARS, trunks=())
    for k in range(25):
        t.drive(1, gps=np.array([0.0, .06 * k]), walls=CARS, trunks=())
    return t


def test_gps_that_creeps_away_past_parked_cars_is_found_out():
    before, now = creep(False), creep(True)
    assert not before.sure[-1]                         # without the switch it stands there and calls a person
    assert now.worst_while_sure() < .5 and now.off[-1] < .3
    assert all(now.sure[-130:-10])                     # it goes on by the wheels alone, for as long as it would without GPS
    assert any("GPS creeps away" in n for n in now.p.notes)


def test_a_cart_pushed_aside_past_parked_cars_does_not_blame_gps():
    t = Trip(saved=FAR_WALL, witnesses=True).drive(14, gps=0.0, walls=CARS, trunks=())
    t.drive(5, gps=0.0, pushed=.3, walls=CARS, trunks=()).drive(8, gps=0.0, speed=0.0, walls=CARS, trunks=())
    assert t.worst_while_sure() < .6
    assert not any("GPS creeps away" in n for n in t.p.notes)


def test_pushed_aside_without_gps_the_parked_cars_tell():
    t = Trip(saved=FAR_WALL, witnesses=True).drive(14, gps=0.0, walls=CARS, trunks=())
    t.drive(4, pushed=.35, walls=CARS, trunks=()).drive(3, speed=0.0, walls=CARS, trunks=())
    assert not t.sure[-1] and any("not by its wheels" in n[1] for n in t.p.notes)


def test_gps_caught_creeping_is_not_believed_again_because_it_fell_silent():
    t = creep(True).drive(1, walls=CARS, trunks=()).drive(20, gps=np.array([0.0, 1.5]), walls=CARS, trunks=())
    assert t.worst_while_sure() < .5


def test_gps_that_jumps_from_one_wrong_place_to_another_is_not_followed():
    t = Trip(saved=FAR_WALL, witnesses=True).drive(24, gps=0.0, walls=CARS, trunks=())
    t.drive(20, gps=np.array([0.0, 3.0]), walls=CARS, trunks=()).drive(12, gps=np.array([0.0, 1.3]), walls=CARS, trunks=())
    assert t.worst_while_sure() < .5


def test_what_the_wheels_lead_back_to_is_forgotten_when_they_were_silent():
    t = Trip(saved=FAR_WALL, witnesses=True).drive(14, gps=0.0, walls=CARS, trunks=())
    t.at += [1.5, 0.0]                                 # 3 s that the wheels never reported
    t.p.blind(3.0)
    t.drive(16, gps=0.0, walls=CARS, trunks=())
    assert t.sure[-1] and t.off[-1] < .2
    for k in range(20):
        t.drive(1, gps=np.array([0.0, .06 * k]), walls=CARS, trunks=())
    assert t.worst_while_sure() < .5


def test_a_cart_pushed_aside_where_the_map_knows_the_street_does_not_blame_gps():
    t = Trip(witnesses=True).drive(12, gps=0.0).drive(4, gps=0.0, pushed=.3).drive(12, gps=0.0)
    assert not any("GPS creeps away" in n for n in t.p.notes)
    assert t.sure[-1] and t.off[-1] < .2


def test_beside_one_long_wall_spinning_wheels_do_not_blame_gps():
    wall = dict(walls=[(-40, 120, 3.0, 4.0, 0, 3)], trunks=())
    t = Trip(saved=FAR_WALL, witnesses=True).drive(40, gps=0.0, **wall).drive(5, gps=0.0, wheels=1.6, **wall).drive(10, gps=0.0, **wall)
    assert not any("GPS creeps away" in n for n in t.p.notes)
    assert t.worst_while_sure() < .6


def test_wheels_that_start_to_count_too_much_past_parked_cars_are_not_trusted_for_long():
    far = [(x, x + 1.8, side, side + 4.4, 0, 1.6) for x in range(-12, 60, 3) for side in (4.0, -8.4)]
    t = Trip(saved=FAR_WALL, witnesses=True).drive(50, gps=0.0, walls=far, trunks=()).drive(45, wheels=1.05, walls=far, trunks=())
    assert t.worst_while_sure() < 1.0


def test_a_place_a_metre_off_needs_a_good_fit_that_had_no_twin_a_moment_ago():
    """Between rows of parked cars it once started 1.2 m off, on a fit of 0.51 that had had a twin until then."""
    p = Trip(witnesses=True).drive(2).p
    off = p.x + [1.0, 0, 0, 0, 0]
    assert p._too_little(Place(.60, off, p.cov, 50), alike=False)
    assert not p._too_little(Place(.80, off, p.cov, 50), alike=False)
    assert not p._too_little(Place(.60, p.x, p.cov, 50), alike=True)                    # here half a fit will do
    assert p._too_little(Place(.80, off, p.cov, 50), alike=False)                       # and now it had a twin a moment ago


@pytest.mark.parametrize("slip", [.4, .55])
def test_wheels_that_slip_half_a_metre_at_an_edge_cost_seconds_and_no_person(slip):
    nothing = dict(walls=(), trunks=())
    t = Trip(witnesses=True).drive(14, gps=0.0).drive(16, gps=0.0, **nothing)
    for _ in range(5):                                 # 1.5 s: the wheels turn, the cart does not move
        t.p.move(.3, slip / 5, 0.0, 0.0)
        t.p.gps(t.at + [-.45, 0], fixed=True)
    t.drive(1, gps=0.0, **nothing).drive(18, gps=0.0, speed=0.0, **nothing)
    assert t.sure[-1] and t.worst_while_sure() < .6
    t.drive(12, gps=0.0, **nothing)
    assert t.sure[-1] and t.off[-1] < .3


def test_while_gps_is_wrong_and_nothing_bears_out_the_wheels_it_is_not_sure():
    t = Trip(witnesses=True).drive(14, gps=0.0).drive(12, gps=np.array([0.0, 3.0]), walls=(), trunks=())
    assert t.p.jumps.wrong and not t.sure[-1]
    t.drive(4, gps=0.0, walls=(), trunks=())
    assert t.sure[-1] and t.off[-1] < .2               # and when GPS is back it goes on


def test_gps_that_comes_back_right_mends_a_place_that_was_pulled_aside():
    t = Trip(saved=FAR_WALL, witnesses=True).drive(20, gps=0.0, walls=CARS, trunks=()).drive(8, walls=CARS, trunks=())
    t.p.cov[:2, :2] = np.eye(2) * .15**2
    t.p.x[1] += .8                                     # something new beside the way looked like something on the map
    t.drive(10, gps=0.0, walls=CARS, trunks=())
    assert t.sure[-1] and t.off[-1] < .25


def test_it_stops_doubting_when_gps_has_said_the_same_for_long_while_it_stands():
    t = Trip(saved=FAR_WALL, witnesses=True).drive(14, gps=0.0, walls=CARS, trunks=())
    t.p.against, t.p.doubting = 10.5, True
    t.drive(10, gps=0.0, speed=0.0, walls=CARS, trunks=())
    assert not t.sure[-1]
    t.drive(40, gps=0.0, speed=0.0, walls=CARS, trunks=())
    assert t.sure[-1] and t.off[-1] < .2


def test_a_gps_jump_that_ends_costs_no_doubt():
    t = Trip(witnesses=True).drive(14, gps=0.0).drive(8, gps=np.array([0.0, 2.0])).drive(8, gps=0.0)
    assert all(t.sure[-150:]) and t.off[-1] < .2
