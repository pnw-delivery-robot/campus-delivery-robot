"""When a route goes out, and when the autopilot is locked: every rule of route_sender.Sender with a pretend route_feed and hand_drive."""
import math
from pathlib import Path

import pytest

pytest.importorskip("rclpy")
from cart_navigation.route_graph import Way  # noqa: E402 - only where ROS is there
from cart_navigation.route_sender import Seen, Sender  # noqa: E402 - only where ROS is there

HERE = Path(__file__).resolve().parents[1]
WAY = Way(HERE / "graphs/pnw_hammond.geojson", HERE / "config/by_hand.json", False, .26)
NO_ROUTE, READY = "waiting for the route, someone to press Start", "waiting for someone to press Start"


class Walk:
    def __init__(self, s=100.0):
        self.sender, self.t, self.s, self.locked, self.mission, self.known = Sender(), 0.0, s, True, NO_ROUTE, True
        self.sent, self.holds, self.lock_obeys = [], 0, True

    def wait(self, seconds):
        for _ in range(round(seconds * 20)):
            self.t += .05
            place = (*WAY.route.at(self.s), WAY.route.heading(self.s + .5)) if self.known else None
            what = self.sender.look(Seen(self.t, self.locked, self.mission, place), WAY)
            if what == "hold":
                assert self.locked is False, "it locks only the autopilot, never a person who drives"
                self.holds += 1
                self.locked = self.lock_obeys
            elif what is not None:
                assert self.locked or self.t - self.pressed < 2.1, "no route without a lock or a press"
                self.sent.append(what)
                if self.mission == NO_ROUTE or self.sender._over():
                    self.mission = READY if self.locked else "driving to 108.0 of 191.0 m"
        return self

    def press(self):
        self.locked, self.pressed = False, self.t
        return self


def test_a_cart_that_stands_on_the_route_gets_it_and_waits():
    w = Walk().wait(1.0)
    assert not w.sent                                  # it may still be rolling
    w.wait(30)
    assert len(w.sent) == 1
    assert w.locked
    assert w.sender.word.startswith("press Start: 192 m to go by itself")


def test_moved_before_the_start_it_gets_a_new_one():
    w = Walk().wait(3)
    w.s = 103.0
    w.wait(3)
    assert [round(p.begin) for p in w.sent] == [100, 103]


def test_nothing_goes_out_during_a_trip():
    w = Walk().wait(3).press().wait(.5)
    w.mission = "driving to 108.0 of 191.0 m"
    for _ in range(100):
        w.s += .5
        w.wait(1)
    assert len(w.sent) == 1
    assert w.holds == 0


@pytest.mark.parametrize("end", ["arrived", "needs a person: no way through", "needs a person: the position jumped"])
def test_after_a_trip_it_locks_and_one_press_goes_on(end):
    w = Walk().wait(3).press().wait(.5)
    w.mission = "driving to 108.0 of 191.0 m"
    w.wait(5)
    w.s, w.mission = 150.0, end
    w.wait(20)
    assert (w.holds, w.locked, len(w.sent)) == (1, True, 1)
    assert "press Start" in w.sender.word
    w.press().wait(1)
    assert round(w.sent[-1].begin) == 150


def test_the_call_for_a_person_is_not_wiped_away_while_nobody_presses_start():
    w = Walk().wait(3)
    w.mission = "needs a person: still waiting for Nav2"
    w.s = 104.0
    w.wait(60)
    assert len(w.sent) == 1


@pytest.mark.parametrize(("s", "word"), [(30.0, "drive by hand to 55 m"), (300.0, "drive by hand to the end")])
def test_start_on_a_stretch_for_a_person_does_nothing(s, word):
    w = Walk(s).wait(5)
    assert not w.sent
    assert w.sender.word.startswith(word)
    w.press().wait(3)
    assert (w.sent, w.holds, w.locked) == ([], 1, True)
    assert w.sender.word.startswith(word)


def test_start_without_a_sure_place_does_nothing():
    w = Walk()
    w.known = False
    w.wait(3).press().wait(5)
    assert (w.sent, w.locked) == ([], True)


def test_a_place_that_comes_long_after_the_press_starts_nothing():
    w = Walk()
    w.known, w.lock_obeys = False, False               # the lock program does not listen: it stays open
    w.wait(3).press().wait(5)
    w.known = True
    w.wait(5)
    assert not w.sent


def test_started_again_in_the_middle_of_a_trip_it_touches_nothing():
    w = Walk()
    w.locked, w.mission = False, "driving to 108.0 of 191.0 m"
    w.wait(10)
    w.mission = "standing: not sure where the cart is"
    w.wait(10)
    assert (w.sent, w.holds) == ([], 0)


def test_started_again_after_a_trip_it_locks():
    w = Walk()
    w.locked, w.mission = False, "needs a person: no way through"
    w.wait(10)
    assert (w.sent, w.holds) == ([], 1)


def test_a_silent_lock_program_gets_nothing():
    w = Walk()
    w.locked = None
    w.wait(10)
    assert (w.sent, w.holds) == ([], 0)
    w.locked = False                                   # back, and open: nobody saw a press
    w.wait(1)
    assert (w.holds, w.locked) == (1, True)            # what goes out then waits for a press (Walk.wait looks at that)


def test_a_sensor_that_blinked_does_not_end_the_trip():
    w = Walk().wait(3).press().wait(.5)
    w.mission = "driving to 108.0 of 191.0 m"
    w.s = 110.0
    w.wait(2)
    w.locked, w.mission = True, READY
    w.wait(50)
    w.mission = "needs a person: a sensor was silent and locked the cart. It waits for someone to press Start"
    w.wait(5)
    w.press().wait(3)
    assert w.holds == 0


def test_the_way_back_is_another_route():
    back = Way(HERE / "graphs/pnw_hammond.geojson", HERE / "config/by_hand.json", True, .26)
    s, sender, out = 325.5 - 100, Sender(), []
    for k in range(200):
        place = (*back.route.at(s), back.route.heading(s + .5))
        what = sender.look(Seen(k * .05, True, NO_ROUTE if not out else READY, place), WAY if k < 100 else back)
        out += [what] if what is not None else []
    assert [p.then for p in out] == [f"then by hand: {back.by_hand[1].why}"]
    assert math.isclose(out[0].begin, s, abs_tol=.2)
