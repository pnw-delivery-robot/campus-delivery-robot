"""What a separate agent tried against the brake test: weak brakes that something helps, casters that swivel back, words in the wrong order. SIMULATION ONLY."""
import pytest
from braked_cart import BrakedBoard, BrakedCart
from test_brake_test import cart, drives, until_it_pushes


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


def test_the_keyboard_has_the_cart_half_a_second_after_the_lock():
    c = cart()
    c.who = "auto"
    c.run(1, lambda: c.who == "hold:asked")
    c.run(.6)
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
