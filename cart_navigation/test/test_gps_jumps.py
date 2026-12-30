"""Which side of a jump in GPS is wrong. SIMULATION ONLY: these hold the logic, not how often a receiver lies."""
import numpy as np

from cart_navigation.gps_jumps import AGAIN, AWAY, BACK, UNSETTLED, GpsJumps


class Drive:
    """A cart that drives along x at 0.5 m/s, a fix every 0.2 s"""

    def __init__(self, turned=0.0):
        """turned: the wheels' own frame against the map, rad"""
        self.j, self.t, self.turned, self.words = GpsJumps(), 0.0, turned, []

    def go(self, seconds, gps=(0.0, 0.0), fixes=True, sure=True, pushed=(0.0, 0.0)):
        for _ in range(round(seconds / .2)):
            self.t += .2
            m, c, s = .5 * self.t, np.cos(self.turned), np.sin(self.turned)
            wheels, place = np.array([c * m, -s * m, -self.turned]), np.array([m, 0.0, 0.0])
            if sure:
                self.j.remember(self.t, place, wheels, m)
            if fixes and (word := self.j.fix(self.t, self.t, place[:2] + gps + pushed, 0.0, wheels, m)):
                self.words.append(word)
        return self


def test_a_steady_receiver_is_never_judged():
    assert not Drive(turned=1.0).go(60).words


def test_a_jump_away_and_back_is_settled_once_each():
    d = Drive(turned=2.0).go(20).go(20, gps=(0.0, 2.0))
    assert d.words == [AWAY] and d.j.wrong
    d.go(20)
    assert d.words == [AWAY, BACK] and not d.j.wrong


def test_a_small_jump_far_from_the_remembered_place_is_settled_by_which_side_lies_nearer():
    assert Drive().go(50).go(10, gps=(0.0, .7)).go(5).words == [AWAY, BACK]


def test_a_receiver_that_crept_away_and_jumps_back_is_believed_after_the_jump():
    d = Drive().go(20)
    for k in range(40):
        d.go(.4, gps=(0.0, k / 40), sure=k < 10)
    d.go(4, sure=False)
    assert d.words == [BACK] and not d.j.wrong


def test_without_a_remembered_place_nothing_is_settled():
    d = Drive().go(20, sure=False).go(2, gps=(0.0, 2.0), sure=False)
    assert d.words == [UNSETTLED] and not d.j.wrong


def test_pushed_while_gps_was_off_nobody_is_believed():
    """GPS comes back, but not to where the wheels lead: somebody moved the cart."""
    d = Drive().go(20).go(10, gps=(0.0, 3.0), sure=False).go(2, pushed=(0.0, 1.4), sure=False)
    assert d.words == [AWAY, UNSETTLED] and not d.j.wrong


def test_after_a_gap_it_is_back_only_where_the_wheels_lead():
    assert Drive().go(20).go(5, fixes=False, sure=False).go(2, sure=False).words == [AGAIN]
    assert not Drive().go(20).go(5, fixes=False, sure=False).go(2, gps=(2.0, 0.0), sure=False).words
