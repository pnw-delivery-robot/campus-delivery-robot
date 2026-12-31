"""Without the remote stop only a person moves the wheels: the rules, and a pretend chain in which everything that could go wrong goes wrong at random."""
import math
import random

import pytest
from cart_base.by_hand import ASK_AGAIN, FRESH, ByHand

GO, STOP = (.4, .1), (0.0, 0.0)


@pytest.fixture
def g():
    b = ByHand(remote_stop=False)
    b.lock(True, 0.0)
    assert b.allows(*STOP, 0.0) == STOP
    return b


def test_a_person_drives_while_the_autopilot_is_locked_out(g):
    assert g.allows(*GO, .1) == GO and g.closed(.1) == ""


def test_nobody_drives_before_hand_drive_has_spoken():
    b = ByHand(remote_stop=False)
    assert b.allows(*STOP, 5.0) == STOP and b.allows(*GO, 5.0) == STOP and "hand_drive" in b.words(5.0)


def test_letting_the_autopilot_in_stops_the_wheels_and_asks_for_the_lock(g):
    assert g.lock(False, 1.0) is True
    assert g.allows(*GO, 1.0) == STOP and "remote stop" in g.words(1.0)


def test_while_the_autopilot_is_in_a_zero_opens_nothing(g):
    """A hand_drive that does not obey"""
    for i in range(20):
        g.lock(False, 1 + i * .05)
        assert g.allows(*STOP, 1 + i * .05) == STOP and g.allows(*GO, 1 + i * .05) == STOP


def test_it_does_not_ask_again_at_once(g):
    asks = [g.lock(False, 1 + i * .05) for i in range(20)]
    assert asks[0] and sum(asks) == 1 + math.floor(.95 / ASK_AGAIN)


def test_the_autopilots_last_command_does_not_move_the_wheels_after_the_lock(g):
    """The safety monitor repeats a command for 0.3 s: locked again is not enough, it has to have said zero"""
    g.lock(False, 1.0)
    g.lock(True, 1.02)
    assert [g.allows(*GO, 1.02 + i * .05) for i in range(5)] == [STOP] * 5
    assert g.allows(*STOP, 1.3) == STOP and g.allows(*GO, 1.31) == GO


def test_a_silent_hand_drive_stops_the_wheels_and_who_holds_a_key_then_drives_on(g):
    assert FRESH <= .3, "the stop chain's limit"
    assert g.allows(*GO, .29) == GO and g.allows(*GO, .31) == STOP
    g.lock(True, 1.0)
    assert g.allows(*GO, 1.0) == GO


def test_a_hand_drive_that_was_silent_after_it_let_the_autopilot_in_needs_a_zero(g):
    g.lock(False, .1)
    assert g.allows(*GO, 5.0) == STOP
    g.lock(True, 5.0)
    assert g.allows(*GO, 5.0) == STOP and g.allows(*STOP, 5.05) == STOP and g.allows(*GO, 5.1) == GO


def test_with_the_remote_stop_nothing_changes():
    b = ByHand(remote_stop=True)
    assert b.lock(False, 1.0) is False and b.allows(*GO, 99.0) == GO and "MAY DRIVE ITSELF" in b.words(99.0) and b.closed(99.0) == ""


class Chain:
    """hand_drive's lock, the mux, the safety monitor that repeats for 0.3 s, and the wheels, in steps of 10 ms. Messages come up to 60 ms late, each topic in order.
    A person asks for 0.4 m/s, the autopilot for 0.55."""

    def __init__(self, seed):
        self.r, self.b, self.t, self.i = random.Random(seed), ByHand(remote_stop=False), 0.0, 0
        self.locked, self.person, self.last, self.until, self.queue = True, False, 0.0, -1.0, {"lock": [], "cmd": []}
        self.asked = self.speed = self.way = self.longest = 0.0                         # way: what the autopilot moved it, until it stands
        self.presses = self.by_person = 0

    def send(self, topic, what):
        q = self.queue[topic]
        q.append((max(self.t + self.r.uniform(0, .06), q[-1][0] if q else 0), what))

    def people(self):
        if self.r.random() < .01:
            self.person = not self.person
        if self.r.random() < .01 and not self.person and self.speed == 0:               # Start; the way of a cart that still rolled would be the person's
            self.locked, self.presses = False, self.presses + 1
            self.send("lock", False)
        if self.person and not self.locked:
            self.hold()
            self.send("lock", True)

    def hold(self):
        self.locked = True
        if not self.person:
            self.last = 0.0                     # hand_drive sends zeros after a hold

    def programs(self):
        if self.i % 5 == 0 and not .5 < self.t % 20 < 1.5:                              # hand_drive hangs for a second now and then
            self.send("lock", self.locked)
        if self.i % 5 == 1:
            if self.person or not self.locked:
                self.last, self.until = .4 if self.person else .55, self.t + .3
            self.send("cmd", self.last if self.t < self.until else 0.0)

    def wheels(self):
        for topic, q in self.queue.items():
            while q and q[0][0] <= self.t:
                what = q.pop(0)[1]
                if topic == "cmd":
                    self.asked = self.b.allows(what, 0.0, self.t)[0]
                    self.by_person += self.asked == .4
                elif self.b.lock(what, self.t):
                    self.hold()
                if self.b.closed(self.t):
                    self.asked = 0.0            # as wheels_node does at every word of hand_drive

    def cart(self):
        self.speed += .01 if self.asked > self.speed else max(-.022, self.asked - self.speed)
        by_itself = self.asked == .55 or self.way and self.speed > 0 and self.asked == 0
        self.way = self.way + self.speed * .01 if by_itself else 0.0
        self.longest = max(self.longest, self.way)

    def run(self, seconds):
        for self.i in range(round(seconds * 100)):
            self.t = self.i * .01
            for step in (self.people, self.programs, self.wheels, self.cart):
                step()


@pytest.mark.parametrize("seed", range(40))
def test_whatever_happens_the_autopilot_never_moves_the_cart_a_centimetre(seed):
    """The word that Start was pressed can come after the autopilot's first command: until then the cart begins to move"""
    c = Chain(seed)
    c.run(60)
    assert c.presses > 5 and c.by_person > 100, "hardly anything happened: the test shows nothing"
    assert c.longest < .01, f"the autopilot moved the cart {c.longest:.3f} m"
