import pytest
from cart_base.heartbeat import Heartbeat, Seen


class Loop:
    """The stop loop as a few yes/no facts, with K8's delay. Broken parts are switched on by name."""

    def __init__(self, broken=""):
        self.broken, self.t, self.pin, self.edge_t, self.off = broken, 0.0, 0, -9.0, 1
        self.button_in = self.green = self.running = False
        self.b = 0.0

    def seen(self):
        before = not self.button_in
        k8 = before and (self.t - self.edge_t < 0.5 and not (self.off and self.broken != "OFF wire") or self.broken == "K8 stuck") and self.broken != "K8 dead"
        self.running = k8 and (self.running or self.green or self.broken == "K4 stuck")
        after = k8 or (before and self.broken == "K11 stuck")       # K11's second pole is joined to the same pin (R34)
        goal, share = self.precharge(k8)
        self.b += (goal - self.b) * share
        amps = 0.48 if self.running or self.broken == "S5 stuck" or (k8 and self.broken == "K9 stuck") else 0.0      # K9 bridged: the coils wait only for K11, which comes with K8
        return Seen(before, after, self.b, not self.running and self.broken != "S4 wire", (amps, amps))

    def precharge(self, k8):
        """V that the big capacitors go to, and which share of the way in one step"""
        if self.running or self.broken == "K1 stuck":
            return 13.0, 1.0
        return (11.6 if self.broken != "R1 open" else 0.0, 0.05) if k8 else (0.0, 0.01)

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
                                          ("S4 wire", "S4"), ("OFF wire", "OFF pin")])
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
