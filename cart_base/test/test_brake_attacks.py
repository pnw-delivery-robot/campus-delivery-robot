"""What a separate agent tried against the brake test: weak brakes that something helps, casters that swivel back, words in the wrong order. SIMULATION ONLY."""
import struct

import pytest
from braked_cart import KE, BrakedBoard, BrakedCart, R
from cart_base.brake_test import BrakeTest
from cart_base.roboclaw_core import Config, Driver, State
from conftest import CART
from fake_roboclaw import FakeRoboClaw
from test_brake_test import cart, drives, until_it_pushes
from wired_cart import SlowBoard


class Swivels(BrakedBoard):
    """Casters that a push on the other wheel turns back again. begins: how far each side's are turned away, 0 to 1"""
    begins = (.5, .5)

    def casters(self, i):
        self.turned = getattr(self, "turned", list(self.begins))
        return self.askew[i] * self.turned[i]

    def _step(self, dt):
        super()._step(dt)
        self.casters(0)
        for i in (0, 1):
            share = abs(self.v[i]) * dt / .02
            self.turned[i] -= share * self.turned[i]
            self.turned[1 - i] += share * (1 - self.turned[1 - i])


def test_casters_that_swivel_back_do_not_spoil_it():
    """Both sides open first and then both clamped: the push on the right wheel turned the left one's casters back, and 11 of 100 good carts were refused"""
    for seed in range(8):
        c = BrakedCart(seed=seed, board=Swivels).ready()
        c.board.askew = [.9, .9]
        assert c.start().startswith("hold"), (seed, c.w.words())


def helped(brake, by, kt=.83, gain=1.1, seed=1, slope=0.0):
    """A weak left brake, and something that helps it by some N.m while the brakes are clamped, and still a little afterwards"""
    c = cart(seed=seed, slope=slope)
    b = c.board
    b.kt[0], b.gain[0], b.stick, b.brake[0] = 1.03 * kt, gain, 1.0, brake
    was = c.w.tick

    def tick():
        was()
        if c.w.test and c.w.test.steps[0] == ("clamp", 0):
            b.held_by[0] = by
    c.w.tick = tick
    c.start()
    return c


def test_a_brake_below_what_the_ramp_needs_does_not_pass_with_a_little_help():
    """The weakest motor, a reading 10 % high, casters that hold 0.3 N.m more after the switch: a brake of 0.85 passed"""
    for seed in range(8):
        for slope in (-1 / 12, 0, 1 / 12):
            c = helped(.85, .3, seed=seed, slope=slope)
            assert c.w.passed_at is None, (seed, slope, c.w.words())


def test_an_old_word_of_the_autopilot_is_not_a_person():
    """Nav2's last command is still on its way when hand_drive has locked it: it neither drives the cart nor ends the test"""
    c = cart()
    c.who, c.ask = "auto", (.5, 0.0)
    c.run(1, lambda: c.who == "hold:asked")
    way = c.board.way
    c.run(.3)
    assert c.w.test and c.board.way - way < .01, c.w.words()
    c.ask = (0.0, 0.0)
    c.run(40, lambda: not c.w.test)
    assert c.w.brakes.startswith("hold")


def test_nor_when_the_test_could_not_begin():
    c = cart()
    c.safety = "obstacle"
    c.who, c.ask = "auto", (.5, 0.0)
    c.run(1, lambda: c.who == "hold:asked")
    way = c.board.way
    c.run(.35)
    assert c.board.way - way < .005 and not c.w.go


def test_while_it_is_locked_only_the_keyboard_drives():
    c = cart()
    assert drives(c) < .001, "not auto, and nobody at the gamepad or the keyboard: whose command is that?"
    c.run(1)
    c.who = "auto"
    c.run(1, lambda: c.who == "hold:asked")
    c.keys = True
    c.run(.1)
    assert c.w.test and drives(c) > .2 and c.w.brakes == "not tested: somebody drove meanwhile"


@pytest.mark.parametrize("step", [("open", 0), ("clamp", 1)])
def test_a_thumb_on_the_dead_man_button_ends_it_before_the_stick_moves(step):
    c = cart()
    until_it_pushes(c, step)
    c.who = "hand:walk"
    way = c.board.way
    c.run(.5)
    assert not c.w.test and not c.board.k10 and c.w.driver.push is None and c.board.way - way < .01


def test_a_test_from_the_bench_takes_the_earlier_leave_to_drive_with_it():
    """/wheels/test_brakes while the autopilot has the cart: a test that ends without a result must not leave it driving on the old one"""
    c = cart()
    c.start(); c.run(1)
    c.who = "auto"
    c.run(1)
    assert c.w.go and c.w.test_brakes()[0]
    c.run(.5)
    c.safety = "obstacle"
    c.run(.3)
    assert not c.w.test and c.w.passed_at is None and not c.w.go and c.who == "hold:asked", "without the last two it drove on, untested"


def test_something_in_front_ends_the_push_at_once():
    """Not after the half second that a silent safety monitor is given"""
    c = cart()
    until_it_pushes(c, ("open", 0))
    c.safety = "obstacle clear_m=0.2"
    c.run(.1)
    assert not c.w.test and c.w.driver.push is None


class Tires(BrakedBoard):
    """The left brake creeps under load, some mm a second, or lets go after a while of it"""
    creeps, tires_after, loaded = 0.0, 99.0, 0.0

    def holds(self, i, dt):
        if i or not self.k10:
            return self.brake[i]
        self.loaded += dt * (self.current[0] > 1.5)
        if self.loaded > self.tires_after:
            return .1
        return min(self.brake[i], self.brake[i] * abs(self.v[i]) / self.creeps + .3) if self.creeps else self.brake[i]


@pytest.mark.parametrize("what", [dict(creeps=.004), dict(creeps=.006), dict(tires_after=.9)])
def test_a_brake_that_creeps_or_soon_lets_go_does_not_hold(what):
    c = BrakedCart(board=Tires).ready()
    vars(c.board).update(what)
    assert "LEFT BRAKE DOES NOT HOLD" in c.start()


def test_a_command_that_comes_before_the_word_of_the_start_is_not_a_person():
    """Start is pressed, and Nav2's first commands overtake hand_drive's word: they neither drive the cart nor make the test refuse a cart that rolls"""
    c = cart()
    c.ask = (.5, 0.0)
    c.run(.1)
    c.who = "auto"
    c.run(.3)
    assert c.w.test and c.w.brakes != "not tested: let the cart stand first, then press Start again", c.w.words()
    assert abs(c.board.way) < .01


# ---- each of these was planted in the code and not seen by the tests before
class Broken(BrakedBoard):
    """backwards: the push goes the wrong way. short: the left motor gets full voltage whatever is asked"""
    backwards = short = False

    def carry_out(self, cmd, p):
        super().carry_out(cmd, struct.pack(">h", -struct.unpack(">h", p)[0]) if self.backwards and cmd in (32, 33) else p)

    def _amps(self, i, dt):
        amps = super()._amps(i, dt)
        if self.short and not i and self.k4:
            amps = self.current[0] = (self.battery - KE * self.v[0] / R) / self.ohm[0]
        return amps


def test_a_relay_that_does_not_clamp_is_named_and_not_the_brake():
    c = cart()
    c.board.k10_works = [False, True]
    assert "relay K10" in c.start() and not c.w.bad


def test_a_relay_that_stays_in_is_named_too_and_nothing_drives_against_the_brakes():
    c = cart()
    c.loop.board.clamp = lambda on: setattr(c.board, "k10", c.board.k10 or on)
    assert "relay K10 does not let go" in c.start() and not c.w.bad
    c.run(1)
    assert not c.loop.running and c.w.passed_at is None


def test_a_coil_that_loses_its_wire_after_the_test_still_stops_the_cart():
    c = cart()
    assert c.start().startswith("hold")
    c.run(1)
    c.board.coils = lambda: (0.0, .41)
    c.run(.5)
    assert not c.loop.running and "left brake coil" in c.w.words()


def test_a_push_that_goes_backwards_ends_at_once():
    c = BrakedCart(board=Broken, slope=-1 / 12).ready()
    c.board.backwards = True
    assert "backwards" in c.start() and c.nearest > -.02


def test_it_never_wanders_off():
    """A board that pushes both wheels, a hand that keeps it from settling: whatever it is, after 9 cm it is over"""
    t = BrakeTest()
    s = State(wheel_rad=(0.0, 0.0), speed=(0.0, 0.0), amps=(0.0, 0.0), duty=(0.0, 0.0), volts=13.0)
    t.update(0.0, s, (.4, .4))
    s.wheel_rad = (0.0, .95)
    t.update(.05, s, (.4, .4))
    assert "9 cm" in t.result


@pytest.mark.parametrize("step", [("open", 0), ("open", 1), ("again", 0)])
def test_a_motor_that_runs_away_during_a_push_loses_its_power(step):
    c = BrakedCart(board=Broken).ready()
    until_it_pushes(c, step)
    c.board.short, way = True, c.board.way
    c.run(.25)
    assert not c.board.k4, c.w.words()
    c.run(2)
    assert abs(c.board.way - way) < .16 and c.w.driver.fault and c.w.passed_at is None


def test_the_motor_that_holds_is_watched_and_the_push_ends_with_a_fault():
    d = Driver(FakeRoboClaw(saved_timeout=3), Config.from_params(CART))
    d.start()
    d.push = (0, .1)
    for i in range(20):
        d.link.port.step(.05)
        d.link.port.stuck_amps = [None, 5.0]            # the right motor takes what no command explains
        s = d.tick(i * .05)
    assert s.fault.startswith("right") and not s.beat_ok and d.push is None


def test_right_after_green_it_waits_until_the_coils_have_their_current():
    c = BrakedCart()
    c.run(60, lambda: c.loop.heartbeat.state == "press green")
    c.board.green = True; c.run(1.2); c.board.green = False
    assert c.loop.running and c.w.driver.started
    c.who = "auto"
    c.run(.2)
    assert not c.w.test and "a moment after green" in c.w.brakes


def test_a_program_that_ends_pushes_no_more():
    c = cart()
    until_it_pushes(c, ("open", 0))
    c.board.log.clear()
    c.w.stop()
    assert {32, 33}.isdisjoint(cmd for _, cmd, _ in c.board.log)


def test_a_slow_board_does_not_make_the_pulses_late():
    """The push takes one message more than driving: the relay that lets go soonest, a board that thinks 7 ms"""
    c = BrakedCart(seed=3, board=type("Slow", (SlowBoard, BrakedBoard), {}), k8=(.09, .02))
    c.board.thinks = .007
    assert c.ready().start().startswith("hold") and c.loop.running


def test_a_brake_that_was_found_stays_named_and_a_press_without_a_test_says_why():
    c = cart()
    c.board.brake[1] = .1
    c.start()
    c.w.test_brakes()                                   # it has only just come to rest
    assert "RIGHT BRAKE" in c.w.brakes and "let the cart stand first" in c.w.brakes
    c.run(1)
    c.who, c.safety = "hold:start", "obstacle"
    c.start()
    assert "RIGHT BRAKE" in c.w.brakes and "something is in front" in c.w.brakes


def test_a_refused_ask_leaves_a_good_test_and_its_words():
    c = cart()
    c.start(); c.run(1)
    c.who = "auto"
    drives(c, .5)
    assert not c.w.test_brakes()[0] and c.w.go and c.w.brakes.startswith("hold")
