"""The Raspberry Pi's pulses to the heartbeat relay (K8) in the stop loop, and the test of the loop before every start. UNVERIFIED ON HARDWARE.

The relay stays in only while the pin keeps CHANGING. Rules for whoever calls this:
  * call update() from the same loop that sends the motor commands, 20 times a second, and write its answer to the pin right there.
    Never from a thread or a timer of its own, and never with the Pi's hardware PWM: those go on pulsing when the program hangs.
  * `ok` is the driver's State.beat_ok, and no fault from CoilWatch or RollWatch. Not ok = no pulses = the loop opens, brakes clamp.

A second pin, OFF, drops K8 at once (0.02 s on paper): it is high whenever there are no pulses, but in the one step that tests the pulses alone. It can only
stop: a broken wire there leaves the pulses' own way, and that is slower. When it stops pulsing it leaves the pulse pin HIGH: on paper K8 then lets go in 0.20 s
(worst 0.35) instead of 0.42 (0.79) with the pin low, because a low pin gives the board one last charge. A program that hangs may still leave it low: so the
test of the pulses alone leaves it LOW, the slow way. With both capacitors of the pump (C20, C21) shorted a low pin would hold K8 in for ever.

Before every start, and after every stop, it tests the loop itself: pulses off, on, off, on, cut by the OFF pin, on. The brakes stay clamped meanwhile.
Then a person presses green. The Pi cannot start the cart: K4 needs that button. If the brakes open and the motor board stays stopped or without motor power, the pulses
end again. Motors that hang loose with all of that in order (K12) are seen only by the driver, when a wheel turns.
"""
from dataclasses import dataclass


# What the words may blame. One reading cannot tell these parts apart, so each message names them all and says how to find out (wiring.md, section 12).
# Every one of them ends the same way: no pulses, loop open.
NOT_OPEN = ("K8 or K11 is closed without pulses. Pull the plug 'K11 back' off the control board: if this message goes away it is K11 "
            "(or S5's third contact, or 12 V on K11's coil wire); if it stays, K8's contact or its transistor is stuck")
COIL = ("a brake coil has current before the green button: K9 stuck or bridged (or S5's first contact, or a 12 V wire on a brake wire). "
        "If the red motor lamp is lit too: the green button or K4 stuck")
SLOW = ". Or the board lets go too slowly: C20 and C21 shorted, perhaps R22 or R42 open"
NO_DRIVE = ("the brakes had current and the motor board stayed stopped. Was S5 held to push it by hand, that is all. After green: K5, K7, their wires (w58, w59) "
            "or their supply (F8, D16, Z1)")
NO_POWER = "the brakes opened, but the motors have no power: F2 blown, or K1 does not close"
NO_READING = "a brake coil's current sensor gave no answer for half a second: its wires"
CLOSED = "the loop closed without the green button: button stuck or pressed too early, or K4 stuck"


@dataclass
class Seen:
    before: bool                # 12 V on the stop loop just before K8: button out, radio good, battery good
    after: bool                 # 12 V just after K8 (point OK)
    b_plus: float               # V at the RoboClaw's motor supply, None when not read
    stopped: bool               # the RoboClaw says its E-stop input is active (K5: motor relays or brakes not ready), None when not read
    coils: tuple = (0.0, 0.0)   # A in each brake coil, None for a sensor that does not answer
    battery: float = None       # V at the RoboClaw's own supply, None when not read


@dataclass
class Times:
    drain: float = 25.0         # s. B+ must fall under `dead_volts`: C (1 to 4 mF, assumed) through R2 2.2k takes 3 to 13 s
    react: float = 1.0          # s for K8 to follow the pulses. The circuit: 0.2 to 0.75 s on paper
    charge: float = 6.0         # s for the pre-charge to lift B+ over `live_volts`
    steady: float = 0.3         # s a reading must hold before it counts
    dead_volts: float = 3.0
    live_volts: float = 8.0
    coil_off: float = 0.05      # A
    let_go: float = 0.9         # s for K8 to drop with the pin low, 0.42 on paper, 0.79 at worst, and our own ticks
    drive_after: float = 0.5    # s after a brake coil got current for the board to say that it is no longer stopped. A guess: K7 and K5 take 0.02 on paper
    power_volts: float = 10.0   # V at the motors after green, at least
    power_drop: float = 1.5     # V that it may lie under the battery. Without F2 the pre-charge gives 9.0 of 12.8 V and 10.5 of 14.6 on paper
    power_after: float = 0.2    # s
    pushes: int = 3             # times that S5 may be pressed again while the loop is tested, before it counts as a stuck K9


class Heartbeat:
    """state: 'loop open' -> 'off' -> 'on' -> 'off again' -> 'on again' -> 'cut' -> 'settle' -> 'press green' -> 'running'; or 'fault', until reset().
    beating: the last update() pulsed. off: the level for the pin OFF. last: why the brakes had current and nothing drove, until a green works.
    let_go: s that K8 took to drop in the last test, with the pin low. The first good day's number is worth writing down: one shorted capacitor makes it
    some 0.3 s longer and still passes."""

    def __init__(self, times=None):
        self.l, self.pin, self.off, self.beating, self.let_go = times or Times(), 1, 1, False, None
        self.reset()

    def reset(self):
        """A person's act, after looking at the reason."""
        self.reason = self.last = ""
        self.at, self.waits, self.pushed = None, False, 0      # waits: a brake coil still has current although the pulses ended
        self._go("loop open", None)

    def _go(self, state, t):
        self.state, self.t0, self.good, self.wrong = state, t, None, 0.0

    def _fail(self, why, t):
        self.reason = why
        self._go("fault", t)

    def update(self, t, ok, s: Seen):
        """The level for the pin."""
        if self.t0 is None:
            self.t0 = t
        self.dt, self.at = 0.0 if self.at is None else min(max(t - self.at, 0.0), 0.1), t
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
        self.pin = int(self.state != "off again")
        return self.pin

    def _step(self, t, ok, s):
        quiet = all(a is not None and abs(a) < self.l.coil_off for a in s.coils)
        self.waits = self.state == "loop open" and bool(self.last) and not quiet
        if not ok or not s.before:                      # pressed, radio lost, battery low, or a fault elsewhere: start all over
            self._go("loop open", t)
        elif self.state == "loop open":
            if quiet or not self.last:                  # S5 may still be held: then there is nothing to test yet, and nothing to blame
                self._go("off", t)
        elif self.state == "running":
            self._while_running(t, s)
        elif self.state == "press green":
            self._wait_for_green(t, s, quiet)
        elif self.state in ("on", "on again", "cut", "settle") and (s.stopped is False or not quiet):
            self._too_early(t, s)
        else:
            self._test_the_loop(t, s, quiet)

    def _while_running(self, t, s):
        if s.stopped is not False or not s.after:       # also when only the RoboClaw stopped: then the brakes were still open
            self._go("loop open", t)
        elif self._lasts(s.b_plus is not None and s.b_plus < self._least(s.battery), self.l.power_after):
            self._no_drive(NO_POWER, t)

    def _too_early(self, t, s):
        """A brake coil has current, or the motors are free, in a step before the green button"""
        self.pushed += 1
        if self.last and s.stopped and self.pushed <= self.l.pushes:          # pushed by hand once more, most likely
            self._go("loop open", t)
        else:
            self._fail(CLOSED if s.stopped is False else COIL, t)

    def _least(self, battery):
        return max(self.l.power_volts, 0.0 if battery is None else battery - self.l.power_drop)

    def _lasts(self, wrong, seconds):
        """Has it been wrong for so many seconds more than it was good? A contact that comes and goes adds up, one odd reading does not."""
        self.wrong = max(0.0, self.wrong + (self.dt if wrong else -self.dt))
        return wrong and self.wrong >= seconds - 1e-9

    def _no_drive(self, why, t):
        """The brakes are open and nothing drives: on a ramp the cart rolls. No pulses, and the next green needs the whole test again"""
        self.last = why
        self._go("loop open", t)

    def _wait_for_green(self, t, s, quiet):
        self.pushed = 0
        if not s.after:
            self._fail("K8 let go although the pulses go on", t)
        elif s.stopped is False:
            self.last = ""
            self._go("running", t)
        elif self._lasts(not quiet, self.l.drive_after):
            self._no_drive(NO_READING if None in s.coils else NO_DRIVE, t)

    def _test_the_loop(self, t, s, quiet):
        """Every condition of the state must hold for `steady`, within the time allowed."""
        late = t - self.t0
        checks, limit = self._conditions(s, quiet)
        if self.state == "off again" and not s.after and self.good is None:
            self.let_go = late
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
            "off again": ([(not s.after, "does not open when the pulses stop: " + NOT_OPEN + SLOW)], self.l.let_go),
            "on again": ([(s.after, "K8 does not close")], self.l.react),
            "cut": ([(not s.after, "the OFF pin does not drop K8: its wire (Pi pin 13), Q3 or R24. The cart would stop 0.2 to 0.4 s later than it should")], self.l.react),
            "settle": ([(s.after, "K8 does not close")], self.l.react)}[self.state]
