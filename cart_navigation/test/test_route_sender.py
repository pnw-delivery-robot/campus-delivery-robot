"""When a route goes out, and when the autopilot is locked: every rule of route_sender.Sender with a pretend route_feed and hand_drive."""
import math
from pathlib import Path

import pytest

pytest.importorskip("rclpy")
from cart_navigation.route_graph import Way  # noqa: E402 - only where ROS is there
from cart_navigation.route_sender import Seen, Sender  # noqa: E402 - only where ROS is there

HERE = Path(__file__).resolve().parents[1]
WAY = Way(HERE / "graphs/pnw_hammond.geojson", HERE / "config/by_hand.json", False, .26, .51)
NO_ROUTE, READY = "waiting for the route, someone to press Start", "waiting for someone to press Start"


class Walk:
    def __init__(self, s=100.0):
        self.sender, self.t, self.s, self.locked, self.mission, self.known = Sender(), 0.0, s, True, NO_ROUTE, True
        self.sent, self.holds, self.lock_obeys, self.feeds = [], 0, True, frozenset({"first"})

    def wait(self, seconds):
        for _ in range(round(seconds * 20)):
            self.t += .05
            place = (*WAY.route.at(self.s), WAY.route.heading(self.s + .5)) if self.known else None
            what = self.sender.look(Seen(self.t, self.locked, self.mission, place, self.feeds), WAY)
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


@pytest.mark.parametrize(("s", "word"), [(30.0, "drive by hand to 57 m"), (300.0, "drive by hand to the end")])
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
    back = Way(HERE / "graphs/pnw_hammond.geojson", HERE / "config/by_hand.json", True, .26, .51)
    s, sender, out = 325.5 - 100, Sender(), []
    for k in range(200):
        place = (*back.route.at(s), back.route.heading(s + .5))
        what = sender.look(Seen(k * .05, True, NO_ROUTE if not out else READY, place), WAY if k < 100 else back)
        out += [what] if what is not None else []
    assert [p.then for p in out] == [f"then by hand: {back.by_hand[1].why}"]
    assert math.isclose(out[0].begin, s, abs_tol=.2)


# ---- what an attacker tried, 30 December 2026. Each of these failed before
BACK = Way(HERE / "graphs/pnw_hammond.geojson", HERE / "config/by_hand.json", True, .26, .51)
DRIVING, FRESH = "driving to 108.0 of 191.0 m", "waiting for the program for driving by hand, lidar points, the walk map"


class Stage:
    """Says to the sender exactly what a test wants, 20 times a second; the lock obeys. what: everything that the sender did"""

    def __init__(self, mission=NO_ROUTE, s=100.0):
        self.sender, self.t, self.way, self.mission, self.locked, self.what = Sender(), 0.0, WAY, mission, True, []
        self.stand(s)

    def stand(self, s):
        self.place = (*WAY.route.at(s), WAY.route.heading(s + .5))
        return self

    def wait(self, seconds, obeys=True):
        for _ in range(round(seconds * 20)):
            self.t += .05
            what = self.sender.look(Seen(self.t, self.locked, self.mission, self.place), self.way)
            self.what += [what] if what is not None else []
            self.locked = self.locked or what == "hold" and obeys
        return self

    def trip(self):
        self.wait(2).mission = READY
        self.wait(5).locked = False
        self.wait(1).mission = DRIVING
        self.wait(2)
        assert (len(self.what), self.locked, self.sender.word) == (1, False, "on the way to Calumet Hall")
        return self


def test_a_route_feed_that_started_anew_does_not_drive_on_an_old_press():
    """It finds the old route on /route and the lock open. Within 1 m of the begin of that route it would drive off"""
    w = Stage().trip()
    w.mission = FRESH
    assert w.wait(.1).locked


def test_a_new_route_feed_with_the_old_ones_words_does_not_drive_on_an_old_press():
    """Seen once on GitHub: with everything there at its first look it says nothing before "driving to", word for word what the dead one said last"""
    w = Walk().wait(3).press().wait(.5)
    w.mission = "driving to 108.0 of 191.0 m"
    w.wait(3)
    assert w.holds == 0
    w.feeds = frozenset({"first", "second"})           # one that was killed stays in the list of programs for a while
    w.wait(.2)
    assert (w.holds, w.locked) == (1, True)
    w.mission = READY
    w.wait(1).press().wait(1)
    w.mission = "driving to 108.0 of 191.0 m"
    w.wait(5)
    assert (w.holds, w.locked) == (1, False), "the new press counts"


def test_a_route_feed_that_drops_out_of_the_list_for_a_moment_is_no_new_one():
    w = Walk().wait(3).press().wait(.5)
    w.mission = "driving to 108.0 of 191.0 m"
    for feeds in (frozenset(), frozenset({"first"})) * 3:
        w.feeds = feeds
        w.wait(1)
    assert w.holds == 0


@pytest.mark.parametrize("pressed", [False, True])
def test_a_route_feed_that_is_gone_is_told(pressed):
    w = Stage().trip() if pressed else Stage().wait(5)
    w.mission = ""
    w.wait(.1)
    assert w.locked
    assert "route_feed" in w.sender.word
    w.wait(1).locked = False                           # Start does nothing now, or the new route_feed would drive off whenever it comes
    assert w.wait(.1).locked


def test_a_new_direction_with_the_cart_the_old_way_round_drives_nothing():
    w = Stage().wait(2)
    w.mission = READY                                  # for the way to Calumet Hall
    w.wait(5).way = BACK
    w.wait(2).locked = False
    assert w.wait(.1).locked                           # route_feed starts a second after the press
    assert "does not look along the route to SULB" in w.sender.word


def test_a_new_direction_on_the_way_is_not_told_as_if_it_were_true():
    w = Stage().trip()
    w.way = BACK
    assert w.wait(1).sender.word == "on the way to Calumet Hall"


def test_driven_past_the_old_route_and_started_at_once_it_gets_a_new_one():
    w = Stage(s=5.0).trip()
    w.locked, w.mission = True, "waiting for the cart to stand on the route and look along it, someone to press Start"
    w.wait(20).stand(60.0).wait(.5).locked = False
    w.wait(.2)
    assert [round(p.begin) for p in w.what] == [5, 60]
    assert not w.locked


def test_the_call_for_a_person_outlives_a_new_start_of_this_program():
    w = Stage(mission="").wait(5)                      # on a busy computer route_feed's last word comes late
    w.mission = "needs a person: no way through"
    assert not w.wait(30).what


def test_a_running_trip_outlives_a_new_start_of_this_program():
    w = Stage(mission="")
    w.locked = False
    w.wait(2).mission = DRIVING
    assert not w.wait(10).what


def test_while_the_cart_waits_the_person_reads_what_for():
    w = Stage().trip()
    w.locked, w.mission = True, READY
    w.wait(3).locked, w.mission = False, "waiting for lidar points"
    assert w.wait(3).sender.word == "waiting for lidar points"
    assert not w.locked


def test_it_does_not_ask_for_the_lock_again_before_the_answer_can_be_there():
    """A second ask would take the cart from a person who grabbed the pad after the first"""
    w = Stage().trip()
    w.mission = "arrived"
    assert w.wait(.25, obeys=False).what.count("hold") == 1
    assert w.wait(1, obeys=False).what.count("hold") > 2      # but one that got lost is asked again


def test_a_new_route_feed_that_has_no_route_gets_it_with_the_press():
    w = Stage().wait(2)
    w.mission = READY
    w.wait(8).locked, w.mission = False, "waiting for the route"
    w.wait(.2)
    assert [round(p.begin) for p in w.what] == [100, 100]


def test_the_words_it_looks_for_are_the_words_route_feed_says():
    said = (HERE / "cart_navigation/route_feed.py").read_text(encoding="utf-8")
    for word in ('"the route"', 'STANDS, LOOKS = "the cart to stand ", "the cart to look ', '"waiting for " + ", ".join(', '_say(f"driving to ', '_say("standing: ',
                 '_end("arrived")'):
        assert word in said, f"route_feed does not say {word} any more: change route_sender too"
    ends = [q.split(")")[0] for q in said.split("self._end(")[1:]]
    assert all(q.startswith(('"arrived"', '"needs a person: ')) for q in ends)
