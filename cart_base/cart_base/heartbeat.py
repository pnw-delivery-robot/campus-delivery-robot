"""The Raspberry Pi's pulses to the heartbeat relay (K8) in the stop loop, and the test of the loop before every start. UNVERIFIED ON HARDWARE.

The relay stays in only while the pin keeps CHANGING. Rules for whoever calls this:
  * call update() from the same loop that sends the motor commands, 20 times a second, and write its answer to the pin right there.
    Never from a thread or a timer of its own, and never with the Pi's hardware PWM: those go on pulsing when the program hangs.
  * `ok` is the driver's State.beat_ok, and no fault from CoilWatch or RollWatch. Not ok = no pulses = the loop opens, brakes clamp.

When it stops pulsing it leaves the pin HIGH: on paper K8 then lets go in 0.20 s (worst 0.35) instead of 0.42 (0.79) with the pin low,
because a low pin gives the board one last charge. A program that hangs may still leave it low.

Before every start, and after every stop, it tests the loop itself: pulses off, on, off, on. The brakes stay clamped meanwhile.
Then a person presses green. The Pi cannot start the cart: K4 needs that button.
"""
from dataclasses import dataclass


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
    """state: 'loop open' -> 'off' -> 'on' -> 'off again' -> 'settle' -> 'press green' -> 'running'; or 'fault', until reset()."""

    def __init__(self, times=Times()):
        self.l, self.pin = times, 1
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
        beat = ok and self.state in ("on", "settle", "press green", "running")
        self.pin = 1 - self.pin if beat else 1
        return self.pin

    def _step(self, t, ok, s):
        late, quiet = t - self.t0, all(a is not None and abs(a) < self.l.coil_off for a in s.coils)
        if not ok or not s.before:                      # pressed, radio lost, battery low, or a fault elsewhere: start all over
            return self._go("loop open", t)
        if self.state == "loop open":
            return self._go("off", t)
        if self.state == "running":
            if s.stopped is not False or not s.after:   # also when only the RoboClaw stopped: then the brakes were still open
                self._go("loop open", t)
            return None
        if self.state == "press green":
            if not s.after:
                self._fail("K8 let go although the pulses go on", t)
            elif s.stopped is False:
                self._go("running", t)
            return None
        # the tests: every condition must hold for `steady`, within the time allowed
        if self.state in ("on", "settle") and (s.stopped is False or not quiet):
            return self._fail("the loop closed without the green button: button stuck or pressed too early, or K4 stuck", t)
        b = s.b_plus
        checks, limit = {
            "off": ([(not s.after, "K8 is closed without pulses: contact or its transistor stuck"),
                     (b is not None and b < self.l.dead_volts, "motor supply live while stopped: K1 stuck or D1 shorted"),
                     (s.stopped is True, "RoboClaw does not report its stop input: S4 wire or K5"),
                     (quiet, "a brake coil has current while stopped: S5 stuck")], self.l.drain),
            "on": ([(s.after, "K8 does not close"), (b is not None and b > self.l.live_volts, "no pre-charge: R1 or D6 open")], self.l.charge),
            "off again": ([(not s.after, "K8 does not open when the pulses stop")], self.l.react),
            "settle": ([(s.after, "K8 does not close")], self.l.react)}[self.state]
        wrong = [why for good, why in checks if not good]
        self.good = None if wrong else t if self.good is None else self.good
        if not wrong and t - self.good >= self.l.steady:
            return self._go({"off": "on", "on": "off again", "off again": "settle", "settle": "press green"}[self.state], t)
        if wrong and late > limit:
            self._fail(wrong[0], t)
        return None
