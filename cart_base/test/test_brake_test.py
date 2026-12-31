"""The brake test before a trip, through the whole chain: pretend cart, motor board, stop circuit, relay K10. SIMULATION ONLY."""
import random

import pytest
from braked_cart import FAULTS, BrakedCart, one
from cart_base import wheels
from cart_base.brake_test import BrakeTest


def cart(seed=1, **board):
    c = BrakedCart(seed=seed, **board)
    return c.ready()


def drives(c, seconds=2.0):
    """How far it goes in that time when the autopilot asks for speed"""
    c.ask, begin = (.3, 0.0), c.board.way
    c.run(seconds)
    c.ask = (0.0, 0.0)
    return c.board.way - begin


@pytest.mark.parametrize("casters", ["straight", "any way"])
@pytest.mark.parametrize("fault", [f for f in FAULTS if f not in ("both hold", "one holds that and up to 1.4 N.m")])
def test_no_cart_with_a_bad_brake_passes(fault, casters):
    for n in range(4):
        r = one((fault, casters, 1000 + n))
        assert not r["passed"] and not r["drives"] and r["way"] < .1, r
        assert r["dead"] or r["words"].startswith("not tested: "), r


def test_good_brakes_pass_loaded_or_empty_up_or_down():
    for slope in (-1 / 12, 0, 1 / 12):
        for mass in (20.56, 25.56):
            c = cart(slope=slope)
            c.board.mass = mass
            assert c.start() == "hold, both. Press Start", (slope, mass, c.w.words())
            assert 0 < c.farthest < .09 and c.nearest > -.002, (slope, mass, c.farthest, c.nearest)
            assert not c.board.k10 and c.board.k4


def test_the_first_press_tests_and_the_second_drives():
    c = cart()
    c.start()
    assert c.held and c.who == "hold:asked" and not c.w.go
    c.run(1)
    c.who = "auto"
    c.run(.2)
    assert c.w.go and drives(c) > .3


def test_nothing_of_the_autopilot_gets_through_before_the_test():
    c = cart()
    c.w.__class__.wants_hold, kept = property(lambda w: False), c.w.__class__.wants_hold     # a hand_drive that does not lock
    try:
        c.who, c.ask = "auto", (.5, 0.0)
        c.run(40, lambda: c.w.passed_at)
        assert c.farthest < .09
        begin = c.board.way
        c.run(3)
        assert abs(c.board.way - begin) < .02 and not c.w.go
    finally:
        c.w.__class__.wants_hold = kept


def test_no_word_from_hand_drive_counts_as_driving_by_itself():
    c = cart()
    c.w.mode = lambda word: None
    c.run(1)
    assert drives(c) < .01


def test_a_person_drives_without_a_test_but_not_with_a_dead_brake():
    c = cart()
    c.who = "hand:walk"
    assert drives(c) > .3
    c.run(2)
    c.board.brake[1] = 0.1
    assert c.start().startswith("THE RIGHT BRAKE DOES NOT HOLD")
    c.who = "hand:walk"
    assert drives(c) < .01 and "RIGHT BRAKE" in c.w.words()
    c.w.reset()
    assert drives(c) < .01, "a reset mends no brake"
    c.board.brake[1] = 2.0                             # mended
    c.run(2)
    c.who = "hold:start"
    assert c.start().startswith("hold")
    c.who = "hand:walk"
    assert drives(c) > .3


def until_it_pushes(c, step, seconds=30):
    c.who = "auto"
    c.run(seconds, lambda: c.w.test and c.w.test.steps[0] == step and c.w.test.phase == "push")
    assert c.w.test


@pytest.mark.parametrize("step", [("open", 1), ("clamp", 0)])
def test_a_person_who_grabs_the_cart_has_it_at_once(step):
    c = cart()
    until_it_pushes(c, step)
    c.who = "hand:walk"
    assert drives(c, 1.5) > .15 and c.w.brakes == "not tested: somebody drove meanwhile"
    assert not c.board.k10 and c.w.driver.push is None and c.loop.running


@pytest.mark.parametrize("step", [("open", 0), ("clamp", 1), ("again", 0)])
def test_the_red_button_ends_it_and_the_next_start_tests_anew(step):
    c = cart()
    until_it_pushes(c, step)
    c.board.button = True
    c.run(1.5)
    assert c.board.clamped and not c.w.test and not c.board.k10 and c.w.driver.push is None and "not tested" in c.w.brakes
    c.board.button = False
    c.ask = (0.0, 0.0)
    c.run(30, lambda: c.loop.heartbeat.state == "press green")
    c.board.green = True; c.run(.3); c.board.green = False
    c.run(3)
    assert c.loop.running
    c.who = "hold:start"
    assert c.start().startswith("hold")


def test_something_in_front_ends_it_and_so_does_a_silent_safety_monitor():
    for word in ("obstacle clear_m=0.2", "no-data:2d-lidar", "walking-in", "resuming", "drop-off", ""):
        c = cart()
        until_it_pushes(c, ("open", 1))
        c.safety, way = word, c.board.way
        c.run(1.5)
        assert not c.w.test and "in front" in c.w.brakes and c.board.way - way < .03, word
    c = cart()
    c.safety = "no-data:3d-lidar"
    assert "in front" in c.start() and c.farthest < .001


def test_an_old_test_and_a_stop_since_do_not_count():
    c = cart()
    c.start()
    c.w.passed_at -= wheels.OLD
    c.run(1)
    assert "too old" in c.w.brakes
    held = c.held
    c.who = "auto"
    c.run(.3)
    assert c.w.test and c.held > held
    c.run(30, lambda: not c.w.test)
    assert c.w.passed_at
    c.board.button = True; c.run(1); c.board.button = False
    assert c.w.passed_at is None and "open since" in c.w.brakes


def test_a_stop_on_the_way_asks_for_a_new_test():
    c = cart()
    c.start(); c.run(1)
    c.who = "auto"
    assert drives(c) > .3 and c.w.go
    c.board.button = True; c.run(1.5); c.board.button = False
    assert not c.w.go
    c.run(30, lambda: c.loop.heartbeat.state == "press green")
    c.board.green = True; c.run(.3); c.board.green = False
    c.run(3)
    c.who = "auto"
    c.run(.2)
    assert c.w.test and not c.w.go


def test_it_waits_until_the_cart_is_ready():
    c = BrakedCart()
    c.who = "auto"
    c.run(1)
    assert c.w.brakes == "not tested: press the green button first" and c.held
    c = cart()
    c.who, c.ask = "hand:walk", (.4, 0.0)
    c.run(2)
    c.who = "auto"
    c.run(.2)
    assert "let the cart stand first" in c.w.brakes and not c.w.test


def test_a_wheel_sensor_that_dies_while_the_brakes_are_clamped_is_no_pass():
    c = cart()
    c.board.brake[0] = 0.1
    until_it_pushes(c, ("open", 0))
    c.run(20, lambda: c.w.test.steps[0][0] == "clamp")
    c.board.counts_dead.add("left")
    c.run(30, lambda: not c.w.test)
    assert c.w.passed_at is None and c.farthest < .15


def test_somebody_who_leans_on_the_cart_from_the_push_on_makes_no_bad_brake_good():
    """The casters or a hand begin to hold it while the brakes are clamped: the push afterwards shows it. A hand that lets go before that is NOT seen"""
    g = random.Random(3)
    for n in range(6):
        c = cart(seed=n)
        c.board.brake[0] = 0.1
        until_it_pushes(c, ("open", 0))
        c.run(20, lambda c=c: c.w.test.steps[0][0] == "clamp")
        c.board.held_by[0] = g.uniform(2, 5)
        c.run(30, lambda c=c: not c.w.test)
        assert c.w.passed_at is None, c.w.words()


def test_the_program_ends_in_the_middle_of_it():
    c = cart()
    until_it_pushes(c, ("clamp", 0))
    c.w.stop()
    c.w.stop()
    assert c.w.driver.push is None and not c.board.k10


def test_a_missing_reading_is_no_pass():
    for lose in (lambda b: setattr(b, "i2c_dead", True), lambda b: setattr(b, "mute", True)):
        c = cart()
        until_it_pushes(c, ("clamp", 0))
        lose(c.board)
        c.run(3)
        assert c.w.passed_at is None and not c.w.test


def test_without_the_stop_circuit_there_is_no_test_and_no_driving_by_itself():
    c = cart()
    c.w.loop = None
    ok, why = c.w.test_brakes()
    assert not ok and "no stop circuit" in why
    c.who = "auto"
    c.run(.5)
    assert drives(c) < .01


def test_it_does_not_run_for_ever():
    t = BrakeTest()
    t.t0 = 0.0
    t.update(t.l.all + 1, None, (0, 0))
    assert t.result == "it took too long"
