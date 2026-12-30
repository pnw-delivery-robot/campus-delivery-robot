"""The Raspberry Pi's pulses to the heartbeat relay (K8) in the stop loop, and the test of the loop before every start. UNVERIFIED ON HARDWARE.

The relay stays in only while the pin keeps CHANGING. Rules for whoever calls this:
  * call update() from the same loop that sends the motor commands, 20 times a second, and write its answer to the pin right there.
    Never from a thread or a timer of its own, and never with the Pi's hardware PWM: those go on pulsing when the program hangs.
  * `ok` is the driver's State.beat_ok, and no fault from CoilWatch or RollWatch. Not ok = no pulses = the loop opens, brakes clamp.

A second pin, OFF, drops K8 at once (0.02 s on paper): it is high whenever there are no pulses, but in the one step that tests the pulses alone. It can only
stop: a broken wire there leaves the pulses' own way, and that is slower. When it stops pulsing it leaves the pulse pin HIGH: on paper K8 then lets go in 0.20 s
(worst 0.35) instead of 0.42 (0.79) with the pin low, because a low pin gives the board one last charge. A program that hangs may still leave it low.

Before every start, and after every stop, it tests the loop itself: pulses off, on, off, on, cut by the OFF pin, on. The brakes stay clamped meanwhile.
Then a person presses green. The Pi cannot start the cart: K4 needs that button.
"""
from dataclasses import dataclass


# What the words may blame. One reading cannot tell these parts apart, so each message names them all and says how to find out (wiring.md, section 12).
# Every one of them ends the same way: no pulses, loop open.
NOT_OPEN = ("K8 or K11 is closed without pulses. Pull the plug 'K11 back' off the control board: if this message goes away it is K11 "
            "(or S5's third contact, or 12 V on K11's coil wire); if it stays, K8's contact or its transistor is stuck")
COIL = ("a brake coil has current before the green button: K9 stuck or bridged (or S5's first contact, or a 12 V wire on a brake wire). "
        "If the red motor lamp is lit too: the green button or K4 stuck")
CLOSED = "the loop closed without the green button: button stuck or pressed too early, or K4 stuck"


@dataclass
class Seen:
    before: bool                # 12 V on the stop loop just before K8: button out, radio good, battery good
    after: bool                 # 12 V just after K8 (point OK)
    b_plus: float               # V at the RoboClaw's motor supply, None when not read
    stopped: bool               # the RoboClaw says its E-stop input is active (K5: motor relays or brakes not ready), None when not read
    coils: tuple = (0.0, 0.0)   # A in each brake coil


@dataclass
class Times:
    drain: float = 25.0         # s. B+ must fall under `dead_volts`: C (1 to 4 mF, assumed) through R2 2.2k takes 3 to 13 s
    react: float = 1.0          # s for K8 to follow the pulses. The circuit: 0.2 to 0.75 s on paper
    charge: float = 6.0         # s for the pre-charge to lift B+ over `live_volts`
    steady: float = 0.3         # s a reading must hold before it counts
    dead_volts: float = 3.0
    live_volts: float = 8.0
    coil_off: float = 0.05      # A


class Heartbeat:
    """state: 'loop open' -> 'off' -> 'on' -> 'off again' -> 'on again' -> 'cut' -> 'settle' -> 'press green' -> 'running'; or 'fault', until reset().
    beating: the last update() pulsed. off: the level for the pin OFF."""

    def __init__(self, times=None):
        self.l, self.pin, self.off, self.beating = times or Times(), 1, 1, False
        self.reset()

    def reset(self):
        """A person's act, after looking at the reason."""
        self.reason = ""
        self._go("loop open", None)

    def _go(self, state, t):
        self.state, self.t0, self.good = state, t, None

    def _fail(self, why, t):
        self.reason = why
        self._go("fault", t)

    def update(self, t, ok, s: Seen):
        """The level for the pin."""
        if self.t0 is None:
            self.t0 = t
        if self.state != "fault":
            self._step(t, ok, s)
        self.beating = ok and self.state in ("on", "on again", "cut", "settle", "press green", "running")
        self.off = int(self.state == "cut" or not self.beating and self.state != "off again")
        return self.turn() if self.beating else self._rest()

    def turn(self):
        """Changes the pin"""
        self.pin = 1 - self.pin
        return self.pin

    def _rest(self):
        self.pin = 1
        return 1

    def _step(self, t, ok, s):
        quiet = all(a is not None and abs(a) < self.l.coil_off for a in s.coils)
        if not ok or not s.before:                      # pressed, radio lost, battery low, or a fault elsewhere: start all over
            self._go("loop open", t)
        elif self.state == "loop open":
            self._go("off", t)
        elif self.state == "running":
            if s.stopped is not False or not s.after:   # also when only the RoboClaw stopped: then the brakes were still open
                self._go("loop open", t)
        elif self.state == "press green":
            self._wait_for_green(t, s)
        elif self.state in ("on", "on again", "cut", "settle") and (s.stopped is False or not quiet):
            self._fail(CLOSED if s.stopped is False else COIL, t)
        else:
            self._test_the_loop(t, s, quiet)

    def _wait_for_green(self, t, s):
        if not s.after:
            self._fail("K8 let go although the pulses go on", t)
        elif s.stopped is False:
            self._go("running", t)

    def _test_the_loop(self, t, s, quiet):
        """Every condition of the state must hold for `steady`, within the time allowed."""
        late = t - self.t0
        checks, limit = self._conditions(s, quiet)
        wrong = [why for good, why in checks if not good]
        self.good = None if wrong else t if self.good is None else self.good
        if not wrong and t - self.good >= self.l.steady:
            self._go({"off": "on", "on": "off again", "off again": "on again", "on again": "cut", "cut": "settle", "settle": "press green"}[self.state], t)
        elif wrong and late > limit:
            self._fail(wrong[0], t)

    def _conditions(self, s, quiet):
        """([(is it so, what is wrong if not)], seconds allowed) of the state's test."""
        b = s.b_plus
        return {
            "off": ([(not s.after, NOT_OPEN),
                     (b is not None and b < self.l.dead_volts, "motor supply live while stopped: K1 stuck or D1 shorted"),
                     (s.stopped is True, "RoboClaw does not report its stop input: S4 wire or K5"),
                     (quiet, "a brake coil has current while stopped: S5 stuck, or both K9 and K11")], self.l.drain),
            "on": ([(s.after, "K8 does not close"), (b is not None and b > self.l.live_volts, "no pre-charge: F14 blown, or R1 or D6 open")], self.l.charge),
            "off again": ([(not s.after, "does not open when the pulses stop: " + NOT_OPEN)], self.l.react),
            "on again": ([(s.after, "K8 does not close")], self.l.react),
            "cut": ([(not s.after, "the OFF pin does not drop K8: its wire (Pi pin 13), Q3 or R24. The cart would stop 0.2 to 0.4 s later than it should")], self.l.react),
            "settle": ([(s.after, "K8 does not close")], self.l.react)}[self.state]
