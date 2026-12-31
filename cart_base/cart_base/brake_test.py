"""Do both brakes hold? Tested standing, each by itself, before the cart drives by itself. Pure Python. NEVER ON HARDWARE, all limits are guesses or sums.

A push against a clamped brake says nothing alone: casters that stand askew hold the cart as well as a brake does. So each wheel is pushed three times over:
  1. brakes OPEN, the other motor holding its wheel: the push grows until this wheel has turned 7 degrees, 12 mm of road. The current that took is `peak`: slope,
     load, casters, friction, all of it. No turn: the test can't tell, and the cart does not start. A wheel sensor that is dead ends here.
  2. both brakes CLAMPED by relay K10: the same push, and LOAD more. The wheel must stand. If its brake were dead, it would turn long before.
  3. brakes OPEN again: it turns again, as easily as before. So the sensor still lives and nothing that is still there held the wheel meanwhile.
The left side to its end, then the right one: a push on one wheel turns the casters so that the other wheel is harder to turn.
NOT SEEN: a hand that holds the cart back only while the brakes are clamped, and lets go before 3. Hence "hands off". Nor how a brake holds backwards.
LOAD is what the brake has shown to hold, whatever the slope and the cargo: 1.36 A, 1.4 N.m by the motor's sheet (1.05 to 1.65 with its spread and a reading 10 % off).
A loaded cart on 1:12 needs 1.0 of each brake. A healthy one has 1.8 to 2.4, so the push does not make it slip; one below 1.8 may be called dead.

Forward only, never back. In all the cart moves some centimetres. BrakeTest only thinks: wheels.py runs it, right after each tick of the driver.
"""
from __future__ import annotations

from dataclasses import dataclass

SIDES = ("left", "right")


@dataclass
class Limits:
    load: float = 1.36         # A that a brake must hold beyond what turns the wheel without it
    turn: float = 0.105         # rad at the wheel that count as turned: 4 degrees of play in the gears and 2 more
    moves: float = 0.01         # m/s: the push grows no more while the wheel turns. Any faster and `peak` would hold the shove that set it going
    slip: float = 0.052         # rad that a clamped wheel may give, once the push has taken up the play
    play: float = 0.9           # A that surely turn the motor through the play in its gears
    back: float = 0.06          # rad backwards: it rolls, or the counts have the wrong sign
    other: float = 0.15         # rad that the wheel which is not pushed may move, play included
    peak: float = 3.0           # A: what turns the wheel may not need more, or a brake that slips could not be told from one that holds
    same: float = 0.3           # A between two pushes with the brakes open: then the casters have settled
    most: int = 5               # such pushes a side, at first
    left_over: float = 1.0      # A of `load` that must remain after the third push: 0.8 let a brake of 0.84 N.m pass when casters helped it by 0.3
    ramp: float = 0.012         # of full duty a tick: about 2.4 A/s
    slowly: float = 0.4         # A before the full push from where it grows at a quarter of that
    duty: float = 0.7
    keep: float = 1.0           # s that the full push lasts
    creep: float = 0.012        # rad that a clamped wheel may move in the last 0.7 s of that: 1.6 mm/s of road, four counts
    sags: float = 0.1           # A that the full push may lack before it grows again: answering every dip of a noisy reading, it grew by 0.3 and good brakes slipped
    rest: float = 0.3           # s of standing between two pushes
    settle: float = 2.0         # s that this may take
    relay: float = 0.6          # s for K10 and the coils to follow. Under the 0.7 after which the coil watch opens the circuit, or nobody would hear of K10
    coil_on: float = 0.30       # A, full voltage without the drivers, as in brake_watch.WITHOUT_DRIVERS
    coil_off: float = 0.05      # A
    ohm_most: float = 1.8       # of a warm motor, with a reading 10 % low
    ohm: tuple = (0.9, 2.4)     # volts x duty over amps, standing: outside, the current reading or the motor is not what it should be
    unseen: float = 1.0         # V that a push takes more than a standing motor explains: it turns, and the wheel sensor says it stands
    fast: float = 0.16          # m/s: no push gives that, 0.11 was the most in 240 pretend carts
    way: float = 0.9            # rad in all, 9 cm
    blind: int = 2              # ticks in a row that may lack a reading
    all: float = 45.0           # s


class BrakeTest:
    """update() after every tick of the driver, 20 Hz -> (push, clamp). push: None, both motors hold speed zero, or (0 left / 1 right, duty) while the other one
    holds. clamp: relay K10. result: None while it runs, "" when both brakes hold, else words for a person. dead: a brake gave way; else it could not be tested"""

    def __init__(self, limits: Limits | None = None):
        self.l, self.result, self.dead, self.ran = limits or Limits(), None, False, False
        # one side to its end, then the other: a push on the other wheel turns the casters back, and `peak` would no longer be true
        self.steps = [(kind, side) for side in (0, 1) for kind in ("open", "open", "clamp", "again")]
        self.peaks: tuple[list, list] = ([], [])
        self.t0 = self.t = self.home = self.mark = self.since = self.full_at = self.full_mark = self.creep_mark = self.coil_at = None
        self.phase, self.duty, self.amps, self.high, self.missing, self.hidden = "rest", 0.0, [], 0.0, 0, 0

    @property
    def clamp(self) -> bool:
        return self.result is None and self.steps[0][0] == "clamp"

    def update(self, t: float, s, coils, clear: bool = True) -> tuple[tuple[int, float] | None, bool]:
        """s: State of the driver's tick. coils: A in the left and right brake coil. clear: the safety monitor sees nothing in front"""
        if self.result is None:
            if self.t0 is None:
                self.t0 = self.since = t
            self._look(t, s, coils, clear)
        pushes = self.result is None and self.phase == "push"
        return ((self.steps[0][1], self.duty) if pushes else None), self.clamp

    def stop(self, why: str, dead: bool = False) -> None:
        if self.result is None:
            self.result, self.dead = why, dead

    # ---- one tick
    def _look(self, t, s, coils, clear):
        if not clear:
            return self.stop("something is in front of the cart, or the safety monitor is silent")
        if t - self.t0 > self.l.all:
            return self.stop("it took too long")
        if None in (*s.wheel_rad, *s.speed, *s.amps, *s.duty, *coils, s.volts):
            self.missing += 1
            return self.stop("a reading is missing: wheel sensor, motor board or brake coil") if self.missing > self.l.blind else None
        self.missing = 0
        self.home = self.home or tuple(s.wheel_rad)
        if max(map(abs, s.speed)) > self.l.fast:
            self.ran = True
            return self.stop("a wheel ran away under a small push")
        if max(abs(a - b) for a, b in zip(s.wheel_rad, self.home)) > self.l.way:
            return self.stop("the cart has moved more than 9 cm")
        return self._rest(t, s, coils) if self.phase == "rest" else self._push(t, s, coils)

    def _rest(self, t, s, coils):
        """Until both wheels stand and the coils are as K10 should have them"""
        off = [a < self.l.coil_off if self.clamp else a >= self.l.coil_on for a in coils]
        if not all(off):
            side = SIDES[off.index(False)]
            if t - self.since > self.l.relay:
                self.stop(f"the {side} brake's coil still has current: relay K10, its wire (Pi pin 15) or Q4" if self.clamp else
                          f"the {side} brake's coil has no current: its wire, or relay K10 does not let go")
            self.coil_at = None
            return
        self.coil_at = t if self.coil_at is None else self.coil_at
        if max(map(abs, s.speed)) > .02:
            self.coil_at = t
            if t - self.since > self.l.settle + self.l.relay:
                self.stop("the cart does not come to rest")
        elif t - self.coil_at >= self.l.rest:
            side = self.steps[0][1]
            self.phase, self.mark, self.duty = "push", tuple(s.wheel_rad), s.duty[side]      # from what holds it now: on a slope that is not zero
            self.amps, self.high, self.full_at, self.full_mark, self.creep_mark = [s.amps[side]], s.amps[side], None, None, None

    def _push(self, t, s, coils):
        kind, side = self.steps[0]
        name, x = SIDES[side], s.wheel_rad[side] - self.mark[side]
        self.amps = [*self.amps[-2:], s.amps[side]]
        amps = sum(self.amps) / len(self.amps)
        if abs(s.speed[side]) < self.l.moves:           # the last word before it turns
            self.high = amps
        if x < -self.l.back:
            return self.stop(f"the {name} wheel turned backwards when it was pushed forwards")
        if abs(s.wheel_rad[1 - side] - self.mark[1 - side]) > self.l.other:
            return self.stop(f"the {SIDES[1 - side]} wheel turned when the {name} one was pushed")
        hidden = s.volts * self.duty - self.l.ohm_most * amps > self.l.unseen and abs(s.speed[side]) < self.l.moves
        self.hidden = self.hidden + 1 if hidden else 0
        if self.hidden >= 3:
            return self.stop(f"the {name} motor turns, or takes no current, and its wheel sensor says that it stands: sensor, motor wire or current reading")
        if self.duty >= self.l.duty:
            return self.stop(f"the {name} motor takes too little current: its wire, or the current reading")
        return self._clamped(t, s, coils, name, x, amps) if kind == "clamp" else self._open(t, s, name, x, amps, kind)

    def _open(self, t, s, name, x, amps, kind):
        side = self.steps[0][1]
        most = self.l.peak if kind == "open" else self._needs(side) + self.l.load - self.l.left_over
        if x >= self.l.turn:
            if self.high > most:
                return self._stuck(name, kind)
            self.peaks[side].append(self.high)
            two = self.peaks[side][-2:]
            if kind == "open" and self.steps[1] != self.steps[0] and len(two) == 2 and abs(two[0] - two[1]) > self.l.same and len(self.peaks[side]) < self.l.most:
                self.steps.insert(0, ("open", side))
            return self._next(t)
        if amps > most:
            return self._stuck(name, kind)
        if s.speed[side] < self.l.moves:
            self.duty += self.l.ramp
        return None

    def _needs(self, side):
        """A that turn this wheel while its brake is open: the last push, because casters that come round turn easier each time"""
        return self.peaks[side][-1]

    def _stuck(self, name, kind):
        self.stop(f"the {name} wheel does not turn although its brake is open: casters askew, something against the wheel, a brake that does not let go, or a dead "
                  "wheel sensor. Set the casters straight, by lifting that end or a metre straight ahead by hand, then press Start again" if kind == "open" else
                  f"the {name} wheel turned less easily after the test than before, so it does not count. Press Start again")

    def _clamped(self, t, s, coils, name, x, amps):
        side = self.steps[0][1]
        if max(coils) > self.l.coil_off:
            return self.stop("a brake coil got current in the middle of the test: relay K10")
        peak = self._needs(side)
        if self.full_mark is None and amps >= max(peak, self.l.play):      # from here on a wheel without a brake would turn, and the play is taken up
            self.full_mark = s.wheel_rad[side]
        if x > self.l.turn or self.full_mark is not None and s.wheel_rad[side] - self.full_mark > self.l.slip:
            return self.stop(f"THE {name.upper()} BRAKE DOES NOT HOLD: its wheel turned at {amps:.1f} A, and it has to stand up to {peak + self.l.load:.1f}", dead=True)
        if self.creep_mark is not None and s.wheel_rad[side] - self.creep_mark > self.l.creep:
            return self.stop(f"THE {name.upper()} BRAKE DOES NOT HOLD: its wheel creeps at {amps:.1f} A", dead=True)
        lacks = peak + self.l.load - amps
        if lacks > (0.0 if self.full_at is None else self.l.sags):
            self.duty += self.l.ramp if lacks > self.l.slowly else self.l.ramp / 4
            if self.full_at is None:
                return None
        self.full_at = t if self.full_at is None else self.full_at
        if self.creep_mark is None and t - self.full_at >= self.l.rest:
            self.creep_mark = s.wheel_rad[side]
        if t - self.full_at < self.l.keep:
            return None
        if amps > self.l.play and not self.l.ohm[0] <= s.volts * self.duty / amps <= self.l.ohm[1]:
            return self.stop(f"the {name} motor's current does not fit its voltage: the current reading, or the motor")
        return self._next(t)

    def _next(self, t):
        self.steps.pop(0)
        self.phase, self.since, self.coil_at = "rest", t, None
        if not self.steps:
            self.steps, self.result = [("open", 0)], ""
