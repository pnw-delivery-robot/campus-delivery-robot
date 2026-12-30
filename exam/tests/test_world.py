"""Does the world the exam simulates hang together? Run: python -m pytest -q exam/tests"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest
import yaml

EXAM = Path(__file__).resolve().parents[1]
import trip
from campus import Campus
from gps import Gps
from people import People
from sensors import Sensors

PARAMS = yaml.safe_load((EXAM.parent / "params" / "cart.yaml").read_text(encoding="utf-8"))
OUTLINE: tuple[float, float, float] = tuple(PARAMS["footprint"][k] for k in ("x_min", "x_max", "half_width"))


@pytest.fixture(scope="module")
def calm() -> Campus:
    return Campus(trip.calm(3))


def look_down(campus: Campus, s: float, side: float) -> float:
    x, y, _ = campus.line.at(s, side)
    return 1.5 - float(campus.cast(np.array([[x, y, 1.5]]), np.array([[0, 0, -1.0]]))[0][0])


def test_the_lidar_and_the_wheels_meet_the_same_ground(calm):
    """The two are built in different ways, and twice they were not the same: a cliff in place of each ramp, and a slab that hung over one."""
    for s in np.r_[np.arange(14, 19, .1), np.arange(56, 60, .1), np.arange(290, 303, .1), np.arange(1, 320, 7.0)]:
        for side in (-1.0, 0.0, 1.0):
            x, y, _ = calm.line.at(s, side)
            assert look_down(calm, s, side) == pytest.approx(float(calm.ground(x, y)), abs=.004), f"at {s:.1f} m, {side} m beside the line"


def test_nothing_of_the_campus_blocks_the_route(calm):
    z = [float(calm.heights.at(*calm.line.at(s)[:2])) for s in np.arange(0, trip.ROUTE, .05)]
    assert np.abs(np.diff(z)).max() < .010, "the route's line has a step in it"
    for s in np.arange(0, trip.ROUTE, .5):
        x, y, _ = calm.line.at(s)
        assert calm.solid.distance(np.array([[x, y, float(calm.heights.at(x, y)) + .5]]))[0] > .9, f"something stands on the line at {s:.1f} m"


def test_a_lip_is_there_for_wheels_and_lidar_alike():
    q = trip.changed(trip.calm(3), {"lips": [dict(s=140.0, height_mm=25, skew_deg=0, side="all"), dict(s=150.0, height_mm=-20, skew_deg=0, side="left")]})
    c = Campus(q)
    level = float(c.heights.at(*c.line.at(140.0)[:2]))
    assert look_down(c, 139.95, 0) == pytest.approx(level, abs=.002)
    assert look_down(c, 140.05, 0) == pytest.approx(level + .025, abs=.002)
    assert look_down(c, 149.95, .5) == pytest.approx(level + .020, abs=.002)          # down at 150: the slab before it stands high
    assert look_down(c, 149.95, -.5) == pytest.approx(level, abs=.002)
    x, y, _ = c.line.at(140.05)
    assert float(c.ground(x, y)) == pytest.approx(level + .025, abs=.002)


def test_the_route_and_its_ramp_feet_are_those_of_the_campus(calm):
    assert calm.line.length == pytest.approx(trip.ROUTE, abs=.05)
    for s, way in trip.RAMP_FEET:
        low, high = (float(calm.heights.at(*calm.line.at(s + way * d)[:2])) for d in (-.3, 1.0))
        assert low == pytest.approx(0.0, abs=.001) and high > .05


def test_the_same_seed_gives_the_same_trip_and_a_changed_guess_changes_only_its_part():
    assert trip.draw(3) == trip.draw(3)
    q = trip.guesses()
    q["lips"]["over_13_per_km"]["value"] = 40.0
    a, b = trip.draw(3), trip.draw(3, q)
    assert a["lips"] != b["lips"]
    assert {k: v for k, v in a.items() if k != "lips"} == {k: v for k, v in b.items() if k != "lips"}


def test_drawn_trips_hold_what_was_asked_for():
    trips = [trip.draw(s) for s in range(300)]
    for q in trips:
        assert sorted(p["seconds"] for p in q["gps"]["gaps"]) == [5, 10, 20, 40]
        ends = [(p["at_m"], p["at_m"] + .55 * p["seconds"]) for p in q["gps"]["gaps"]]
        assert all(b[0] > a[1] for a, b in zip(ends, ends[1:])) and ends[-1][1] < trip.ROUTE
    assert .4 < np.mean([len(q["gps"]["lies"]) for q in trips]) < .6
    assert .18 < np.mean([len(q["shoves"]) for q in trips]) < .32
    met = np.mean([sum(p["height_mm"] > 0 and abs(p["height_mm"]) > 13 for p in q["lips"]) for q in trips])
    assert 1.8 < met < 3.0                             # 15 per km, half of them up, and the ramps' feet


def test_an_unknown_field_is_refused():
    with pytest.raises(KeyError):
        trip.changed(trip.calm(1), {"gps": {"gap": []}})


def test_the_gps_does_what_the_trip_says():
    plan = {"wander_m": .03, "refix_s": 4.0, "sky_limit": .22, "gaps": [{"at_m": 10, "seconds": 5}],
            "lies": [{"at_m": 30, "seconds": 20, "offset_m": 3.0, "bearing_deg": 90, "growth_s": 10}]}
    g, words, off, at = Gps(plan, 1), [], [], np.array([-68.0, -100.0, 1.0])

    def open_sky(origins, _rays):
        return np.full(len(origins), np.inf), np.zeros(len(origins), bool)

    for k in range(400):                               # 80 s at 0.5 m/s
        fix = g.fix(k * .2, k * .1, at, open_sky)
        words.append(g.word)
        off.append(None if fix is None else (fix[0] - at[:2], fix[1]))
    assert words[:100] == ["fixed"] * 100 and all(np.hypot(*q[0]) < .25 and q[1] < .1 for q in off[:100])
    assert words[101:124] == ["gap"] * 23 and off[110] is None
    assert words[126:140] == ["float"] * 14 and off[130][1] > .1
    assert words[301:398] == ["lie"] * 97
    assert 1.0 < off[325][0][1] < 2.0 < 2.6 < off[390][0][1] < 3.4 and off[390][1] < .1       # it grows, and claims centimetres


def test_the_cart_does_not_see_itself_ahead_and_sees_the_ground():
    c = Campus(trip.calm(3))
    s = Sensors(PARAMS, {**trip.calm(3)["sensors"], "tilt_pitch_deg": 0.0, "tilt_roll_deg": 0.0}, c, None, 3)
    x, y, h = c.line.at(135.0)
    s.stand(x, y, h, (0.0, 0.0), 0.0, 0.0)
    p = np.vstack([s.l2() for _ in range(4)]) @ s.l2_turn.T + s.l2_at
    ahead = p[(p[:, 0] > .35) & (p[:, 0] < 3) & (np.abs(p[:, 1]) < .4)]
    assert len(ahead) > 300 and np.abs(ahead[:, 2]).max() < .08
    scan = s.c1()
    behind = np.abs(np.arange(500) - 250) * .72 > 116
    assert (scan[behind] < .5).all() and not (scan[np.abs(np.arange(500) - 250) * .72 < 114] < .5).any()
    near, far = s.tof()[0]
    down = PARAMS["sensors"]["tof"]["poses"][0]
    assert near == pytest.approx(down[2] / math.sin(down[4] + math.radians(6)), abs=.03) and far > near


def crowd(campus: Campus, at: float, width: float = 2.7, **people) -> People:
    campus.width = width
    q = trip.changed(trip.calm(3), {"people": people})
    trip.check(q)
    return People(q["people"], campus, OUTLINE, campus.line.at(at))


@pytest.mark.parametrize("at", [22.0, 106.5, 135.0, 152.0, 187.0, 284.0, 306.0])
@pytest.mark.parametrize("width", [2.4, 3.0])
def test_everybody_gets_past_a_standing_cart_and_round_every_corner(calm, at, width):
    """Twice people were trapped, at the bumper and on the inside of a corner, and the cart stood behind them until the trip was lost."""
    edge = width / 2 - .3
    for turned, beside in ((0.0, 0.0), (.4, .3), (-.4, -.5)):
        walkers = [dict(s=at - way * (7 + 1.5 * k), way=way, side_m=float(side), speed=1.3, looks=looks)
                   for way in (1, -1) for looks in (True, False) for k, side in enumerate(np.linspace(-edge, edge, 5))]
        p = crowd(calm, at, width, walkers=walkers, crossers=[dict(s=at + d, ahead_m=30.0, way=way, speed=1.3) for d in (0.0, .5) for way in (1, -1)])
        x, y, h = calm.line.at(at, beside)
        cart, near, gone = (x, y, h + turned), {id(q): 0.0 for q in p.all}, {id(q): False for q in p.all}
        for _ in range(20 * 32):
            p.step(cart, at)
            for gap, q in p.gaps():
                assert gap > .05, f"a {q.kind} touched a standing cart"
                near[id(q)] += .05 * (gap < .6 and q.kind != "beside")
                gone[id(q)] |= q.kind == "walker" and (q.s - at) * q.plan["way"] > 4
        assert max(near.values()) < 12, "somebody stayed at the cart"
        assert all(gone[id(q)] for q in p.all if q.kind == "walker"), "somebody never got past the cart"
        assert not any(q.here for q in p.all if q.kind == "crosser"), "somebody never got across"


def test_nobody_jumps(calm):
    p = crowd(calm, 135.0, walkers=[dict(s=s, way=way, side_m=side, speed=1.3, looks=True) for s in (95.0, 118.0, 290.0) for way in (1, -1) for side in (-1.0, 1.0)])
    for _ in range(20 * 20):
        old = [(q.x, q.y) for q in p.all[:-1]]
        p.step(p.line.at(60.0), 60.0)
        assert max(math.dist(a, (q.x, q.y)) for a, q in zip(old, p.all)) < .13      # 1.3 m/s, and up to twice that on the outside of a corner


def test_a_group_steps_aside_after_its_time(calm):
    p = crowd(calm, 137.5, groups=[dict(s=140.0, number=3, side_m=0.0, waits_s=5)])
    cart = p.line.at(137.5)
    for k in range(20 * 12):
        p.step(cart, 137.5)
        if k == 20 * 4:
            assert sum(abs(q.side) < .7 for q in p.all[:3]) == 3 and p.ahead() == "group"
    assert all(abs(q.side) > calm.width / 2 + .3 for q in p.all[:3]) and not p.ahead()


def test_the_one_beside_keeps_up_and_away(calm):
    p = crowd(calm, 90.0)
    for k in range(20 * 60):                           # round the two corners at 104 and 109 m
        s = 90.0 + .55 * k * .05
        p.step(p.line.at(s), s)
        assert p.gaps()[0][0] > .05
    assert p.gaps()[0][0] < 1.5


def test_nobody_stands_in_the_cart_at_the_start():
    for seed in range(300):
        assert all(q["s"] >= trip.QUIET_START for q in trip.draw(seed)["people"]["walkers"])


def test_the_walk_map_leaves_out_what_lies_behind_a_kerb(calm):
    calm.width = 3.0
    half = [calm.flush(s) for s in np.arange(0, trip.ROUTE, .1)]
    assert min(half) >= 1.2 and max(half) == 1.5
    for s in (15.6, 52.8):
        assert calm.flush(s) < 1.4


def test_a_piece_of_a_trip_does_not_start_with_all_that_came_before():
    q = trip.piece(trip.draw(3), 150.0, 200.0)
    assert q["gps"]["gaps"] and all(p["at_m"] >= 150 for p in q["gps"]["gaps"] + q["gps"]["lies"] + q["shoves"])


@pytest.mark.parametrize("patch", [{"lips": [{"s": 1, "heigth_mm": 5, "skew_deg": 0, "side": "all"}]}, {"sensors": {"dead": [{"sensor": "lidar3d", "at_m": 1, "seconds": 2}]}},
                                   {"things": [{"kind": "elephant", "s": 1, "side_m": 0, "turn_deg": 0}]}])
def test_a_misspelt_case_is_refused(patch):
    with pytest.raises((KeyError, ValueError)):
        trip.check(trip.changed(trip.calm(1), patch))


def test_nobody_stays_stuck_against_a_cart_that_stands():
    """Also at the corners of the walk: version 1 of the exam lost trips to a walker who stood there against the cart for minutes"""
    plain, outline = trip.calm(3), tuple(PARAMS["footprint"][k] for k in ("x_min", "x_max", "half_width"))
    campus = Campus(plain)
    for n, s in enumerate((60.0, 102.5, 103.0, 105.0, 108.0, 109.0, 110.5, 140.0)):
        for side, turn in ((-.9, .5), (-.45, 0.0), (0.0, -.25), (.45, .25), (.9, -.5)):
            x, y, h = campus.line.at(s, side)
            cart, seen = (x, y, h + turn), []
            plan = {"walkers": [dict(s=s - 6 * w, way=w, side_m=q, speed=1.3, looks=bool(n % 2)) for w in (1, -1) for q in (-.8, 0.0, .8)],
                    "crossers": [dict(s=s + .3, ahead_m=3.0, way=w, speed=1.2) for w in (1, -1)],
                    "groups": [dict(s=s + outline[1] + 2.0, number=2, side_m=side, waits_s=5.0)], "beside": plain["people"]["beside"]}
            p = People(plan, campus, outline, cart)
            for _ in range(500):
                p.step(cart, s)
                seen.append(min(g for g, _ in p.gaps()))
            assert all((q.s - s) * q.plan["way"] > 2 for q in p.all[:6]), f"a walker is stuck at {s} m"
            assert not any(q.here for q in p.all[6:8]) and all(abs(q.side) > campus.width / 2 + .7 for q in p.all[8:10]), f"somebody is stuck at {s} m"
            assert min(seen) >= min(0.0, seen[0]), "and nobody walks into the cart; where the walk bends, the group may be drawn into it"
