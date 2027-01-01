import pytest
from cart_base.heartbeat import Heartbeat, Seen


class Loop:
    """The stop loop as a few yes/no facts, with K8's delay. Broken parts are switched on by name."""

    slow = 0.5                  # s that K8 stays in after the last pulse

    def __init__(self, broken=""):
        self.broken, self.t, self.pin, self.edge_t, self.off = broken, 0.0, 0, -9.0, 1
        self.button_in = self.green = self.running = False
        self.b = 0.0

    def seen(self):
        before = not self.button_in
        pumped = self.t - self.edge_t < (1.05 if self.broken == "C20 shorted" else self.slow) or self.broken == "C20 and C21 shorted" and not self.pin
        k8 = before and (pumped and not (self.off and self.broken != "OFF wire") or self.broken == "K8 stuck") and self.broken != "K8 dead"
        self.running = k8 and (self.running or self.green or self.broken == "K4 stuck")
        after = k8 or (before and self.broken == "K11 stuck")       # K11's second pole is joined to the same pin (R34)
        goal, share = self.precharge(k8)
        self.b += (goal - self.b) * share
        amps = 0.48 if self.running or self.broken == "S5 stuck" or (k8 and self.broken == "K9 stuck") else 0.0      # K9 bridged: the coils wait only for K11, which comes with K8
        return Seen(before, after, self.b, (not self.running or self.broken == "K5 dead") and self.broken != "S4 wire", (amps, amps))

    def precharge(self, k8):
        """V that the big capacitors go to, and which share of the way in one step"""
        if self.running and self.broken not in ("F2 blown", "K5 dead and F2 blown") or self.broken == "K1 stuck":
            return 13.0, 1.0
        return (9.3 if self.broken != "R1 open" else 0.0, 0.05) if k8 else (0.0, 0.01)

    def go(self, h, seconds, ok=True):
        for _ in range(round(seconds / 0.05)):
            self.go_once(h, ok)
        return h.state

    def go_once(self, h, ok):
        pin, self.off = h.update(self.t, ok, self.seen()), h.off
        if pin != self.pin:
            self.pin, self.edge_t = pin, self.t
        self.t += 0.05


def ready(**k):
    c, h = Loop(**k), Heartbeat()
    c.go(h, 8)
    return c, h


def test_tests_itself_then_waits_for_the_green_button():
    c, h = ready()
    assert h.state == "press green" and not c.running
    c.green = True; c.go(h, 0.3); c.green = False
    assert c.go(h, 5) == "running" and c.running


@pytest.mark.parametrize("broken,word", [("K8 stuck", "K8 or K11 is closed"), ("K11 stuck", "K11"), ("K9 stuck", "K9"), ("K8 dead", "does not close"), ("K1 stuck", "K1 stuck"), ("S5 stuck", "S5"), ("K4 stuck", "K4"), ("R1 open", "pre-charge"),
                                          ("S4 wire", "S4"), ("OFF wire", "OFF pin"), ("C20 shorted", "C20"), ("C20 and C21 shorted", "C20")])
def test_a_broken_part_is_named_and_the_loop_stays_open(broken, word):
    c, h = Loop(broken), Heartbeat()
    c.go(h, 40)
    assert h.state == "fault" and word in h.reason and h.pin == 1
    assert c.go(h, 60) == "fault"


def test_a_stuck_k9_is_not_blamed_on_the_green_button_and_a_stuck_k11_not_on_k8_alone():
    """Until 26 Dec the words named only the button or K4 for a stuck K9, and only K8 for a stuck K11."""
    c, h = Loop("K9 stuck"), Heartbeat(); c.go(h, 40)
    assert h.reason.startswith("a brake coil has current before the green button: K9") and not c.running
    c, h = Loop("K11 stuck"), Heartbeat(); c.go(h, 40)
    assert "K8 or K11" in h.reason and "K11 back" in h.reason
    c, h = Loop("K4 stuck"), Heartbeat(); c.go(h, 40)
    assert "K4" in h.reason
    c, h = Loop("R1 open"), Heartbeat(); c.go(h, 40)
    assert "F14" in h.reason


@pytest.mark.parametrize("how", ["not ok", "button"])
def test_after_any_stop_only_a_person_restarts_it(how):
    c, h = ready()
    c.green = True; c.go(h, 0.3); c.green = False; c.go(h, 2)
    c.button_in = how == "button"
    c.go(h, 1, ok=how != "not ok"); c.button_in = False
    assert not c.running
    c.go(h, 30)
    assert h.state == "press green" and not c.running
    c.green = True; c.go(h, 0.3); c.green = False
    assert c.go(h, 2) == "running"


@pytest.mark.parametrize("level", [0, 1])
def test_a_hanging_program_opens_the_loop_whatever_the_pin_is(level):
    c, h = ready()
    c.green = True; c.go(h, 0.3); c.green = False; c.go(h, 1)
    for _ in range(3):
        if h.pin != level:
            c.go(h, 0.05)
    assert h.pin == level, "the pin does not change"
    for _ in range(12):                 # nobody calls update() any more
        c.seen(); c.t += 0.05
    assert not c.running


def test_roboclaw_stopped_by_itself_also_clamps_the_brakes():
    """F11, the 24 V converter or a motor relay fails while driving: K5 stops the RoboClaw, but the loop is still closed."""
    c, h = ready()
    c.green = True; c.go(h, 0.3); c.green = False; c.go(h, 1)
    s = c.seen(); h.update(c.t, True, Seen(s.before, s.after, s.b_plus, True, s.coils))
    assert h.state == "loop open" and h.pin == 1


def test_one_bad_moment_is_enough_to_need_the_button_again():
    c, h = ready()
    c.green = True; c.go(h, 0.3); c.green = False; c.go(h, 1)
    assert h.state == "running" and c.go(h, 0.05, ok=False) == "loop open" and h.pin == 1


def test_a_loop_closed_too_early_is_seen_by_the_roboclaw_alone():
    """K4 stuck while the coil sensors read nothing: the RoboClaw's stop input still tells."""
    h, t = Heartbeat(), 0.0
    while h.state != "on" and t < 5:
        h.update(t, True, Seen(True, False, 0.0, True)); t += 0.05
    h.update(t, True, Seen(True, True, 13.0, False))
    assert h.state == "fault" and "K4" in h.reason


@pytest.mark.parametrize("broken,within,word", [("K5 dead", 0.55, "K5"), ("F2 blown", 0.35, "F2")])
def test_green_that_opens_the_brakes_without_the_motors_ends_the_pulses(broken, within, word):
    """Otherwise both brakes are open, nothing drives, and on a ramp the cart rolls until somebody presses stop"""
    c, h = ready(broken=broken)
    c.green = True
    for _ in range(round(within / 0.05) + 1):
        c.go_once(h, True)
    c.green = False
    assert h.state in ("loop open", "off") and not h.beating and h.off == 1
    c.go(h, 20)
    assert h.state == "press green" and not c.running and word in h.last      # the screen still says what was missing


def test_the_word_goes_when_it_runs_again():
    c, h = ready(broken="K5 dead")
    c.green = True; c.go(h, 1); c.green = False; c.broken = ""
    c.go(h, 20)
    assert h.last
    c.green = True; c.go(h, 0.3); c.green = False
    assert c.go(h, 2) == "running" and not h.last


def test_a_lost_reading_or_a_late_answer_after_green_is_no_reason():
    """K7, K5 and the board's status may take some ticks, and a sensor may miss one"""
    c, h = ready()
    for late in range(9):
        assert h.state == "press green"
        h.update(c.t, True, Seen(True, True, 11.6 if late < 3 else 13.0, True, (0.48, None if late == 4 else 0.48))); c.t += 0.05
    h.update(c.t, True, Seen(True, True, 13.0, False, (0.48, 0.48)))
    assert h.state == "running"
    for volts in (9.8, 13.0, None, 9.8, 9.8, 13.0):
        c.t += 0.05
        h.update(c.t, True, Seen(True, True, volts, False, (0.48, 0.48)))
        assert h.state == "running"


@pytest.mark.parametrize("volts,ends", [(11.4, False), (10.9, True)])
def test_the_motors_supply_is_held_against_the_battery(volts, ends):
    c, h = ready()
    for v in (13.0, *[volts] * 8):
        c.t += 0.05
        h.update(c.t, True, Seen(True, True, v, False, (0.48, 0.48), 12.7))
    assert (h.state != "running") == ends


def test_one_low_reading_in_five_for_a_whole_trip_ends_nothing():
    c, h = ready()
    for i in range(400):
        c.t += 0.05
        h.update(c.t, True, Seen(True, True, 9.9 if i % 5 == 0 and i else 13.0, False, (0.48, 0.48), 12.7))
    assert h.state == "running"


def test_a_good_board_that_lets_go_late_passes_and_a_hang_is_not_counted_whole():
    c, h = Loop(), Heartbeat()
    c.slow = 0.8
    assert c.go(h, 20) == "press green" and 0.75 < h.let_go < 0.9
    for late in (0.05, 3.0, 0.05):                       # the computer hung for 3 s: one reading, not 3 s of them
        c.t += late
        h.update(c.t, True, Seen(True, True, 11.6, True, (0.48, 0.48)))
    assert h.state == "press green"


def test_a_contact_that_comes_and_goes_adds_up():
    c, h = ready()
    for i in range(40):
        c.t += 0.05
        h.update(c.t, True, Seen(True, True, 11.6, True, (0.4, 0.4) if i % 10 < 8 else (0.0, 0.0)))
        if h.state != "press green":
            break
    assert "K5" in h.last and i < 20


def test_the_pin_rests_low_while_the_pulses_alone_are_tested():
    """Resting high, a pump with both capacitors shorted passes, and a Pi that dies with the pin low keeps the brakes open"""
    c, h = Loop(), Heartbeat()
    levels = set()
    while h.state != "on again" and c.t < 20:
        c.go_once(h, True)
        if h.state == "off again":
            levels.add((h.pin, h.off))
    assert levels == {(0, 0)} and 0.3 < h.let_go < 0.7
