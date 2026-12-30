"""Runaway, reversed or dead encoder, dead motor, shorted motor transistor: seen from what one wheel does. UNVERIFIED ON HARDWARE.

One WheelWatch per wheel, called at 20 Hz. A fault stays until reset(), a person's act. What must follow is NOT "speed zero" (a shorted
transistor does not listen, and with a reversed encoder "zero" makes it worse) but: no more pulses to relay K8. That cuts the motor
power and lets the brakes clamp. roboclaw_core.py does it through State.beat_ok.

Two questions:
  1. CURRENT: battery volts x duty, less what the turning motor makes itself, over its resistance, says how many amps should flow. More
     than `gap` from the reading, three times in a row = transistor, encoder, wire or current sensor. No push can cause that.
     The same question slowly: over `skip_s` the motor took `skip` amps less than its speed explains = it turns faster than its encoder
     says, one that skips counts. A wheel that slips turns as fast as it says, so slipping is none.
  2. SPEED (the older rule, core.WheelFault): is the wheel between the command and a slow follower of it, +- 0.15 m/s? Outside for
     0.2 s = fault, unless a hand or the wind explains it. That excuse needs a motor and an encoder that agree (question 1), and a motor
     that does not make it worse: too fast, it may not drive on; too slow, it must be trying hard. It ends after `excuse` seconds.
Without current, duty or volts only question 2 is left, with no excuse: the older rule exactly.
It cannot see a slipping hub (the encoder sits on the motor), nor a shorted transistor while the driver asks for full voltage anyway:
that shows when the driver wants less."""
import math
from collections import deque
from dataclasses import dataclass


@dataclass
class WatchLimits:
    tolerance: float = 0.15         # m/s
    hold: float = 0.2               # s
    accel: float = 0.5              # m/s2 of the follower
    gap: float = 3.0                # A, three times in a row
    skip: float = 1.2               # A on average over skip_s; 0.81 was the most in the healthy recordings
    skip_s: float = 2.0             # s
    agree: float = 2.5              # A: closer than this, motor and encoder agree
    drives_on: float = 1.5          # A in the wrong direction that end the excuse of a wheel that is too fast
    trying: float = 3.0             # A in the right direction that excuse a wheel that is too slow
    excuse: float = 2.0             # s
    frozen: int = 20                # the very same current reading so often while the wheel turns: the sensor is dead
    ohm: float = 1.30               # 12 V / 9.2 A stalled, maker
    volt_per_mps: float = 13.9      # 1.33 V per rad/s on a 96 mm wheel
    current_limit: float = 6.0      # the one set in the RoboClaw


class WheelWatch:
    def __init__(self, limits=None):
        self.l = limits or WatchLimits()
        self.reset()

    def reset(self):
        self.fault, self.follower, self.t, self.bad_since, self.last_amps = "", 0.0, None, None, None
        self.gaps = self.same = 0
        self.less, self.less_sum = deque(), 0.0             # (t, A that the motor took less than explained)
        self.excused = [False] * 3      # of the last three calls: one odd reading in the middle of a push must not end the excuse

    def _gap(self, v, amps, duty, volts):
        l = self.l
        should = (volts * duty - l.volt_per_mps * v) / l.ohm
        if abs(should) > l.current_limit and amps * should > 0 and abs(amps) > l.current_limit - 1:
            return 0.0                  # the RoboClaw holds its current limit: right, whatever duty it reports
        return should - amps

    def update(self, commanded, measured, t, amps=None, duty=None, volts=None):
        """m/s, s, signed A and duty -1..1 (+ = drives forward), V. Returns the reason to stop, or ""."""
        amps, duty, volts = (None if x is None or math.isnan(x) else x for x in (amps, duty, volts))       # NaN is no reading
        step = self.l.accel * (0.0 if self.t is None else t - self.t)
        self.follower += max(-step, min(step, commanded - self.follower))
        self.t = t
        seen = measured is not None and not math.isnan(measured)
        gap = self._gap(measured, amps, duty, volts) if seen and None not in (amps, duty, volts) else None
        self._skips(gap, t, measured if seen and abs(measured) > 0.05 else duty)
        gap = None if gap is None else abs(gap)
        self._count(gap, amps, seen and abs(measured) > 0.1)
        wait = self._speed(commanded, measured if seen else None, t, amps, gap)
        self.fault = self.fault or self._verdict(t, wait)
        return self.fault

    def _skips(self, gap, t, way):
        """way: + when the wheel turns forward. A reading that is missing counts as fitting"""
        less = 0.0 if gap is None else math.copysign(1, way) * gap
        self.less.append((t, less))
        self.less_sum += less
        while t - self.less[0][0] > self.l.skip_s:
            self.less_sum -= self.less.popleft()[1]

    def _count(self, gap, amps, turning):
        """Question 1: how many times in a row the current did not fit, or was the very same while the wheel turned."""
        self.gaps = self.gaps + 1 if gap is not None and gap > self.l.gap else 0
        self.same = self.same + 1 if amps is not None and amps == self.last_amps and turning else 0
        self.last_amps = amps

    def _speed(self, commanded, measured, t, amps, gap):
        """Question 2: since when the wheel is outside the band. Returns how long it may be: `excuse` when a push explains it, else `hold`."""
        l = self.l
        lo, hi = sorted((commanded, self.follower))
        off = 0 if measured is None or lo - l.tolerance <= measured <= hi + l.tolerance else 1 if measured > hi else -1
        self.bad_since = None if measured is not None and not off else t if self.bad_since is None else self.bad_since
        ok = gap is not None and gap < l.agree and amps * off < (l.drives_on if measured * off > 0 else -l.trying)
        self.excused = self.excused[1:] + [ok]
        return l.excuse if any(self.excused) else l.hold

    def _verdict(self, t, wait):
        if self.gaps >= 3:
            return "current does not fit duty and speed: transistor, encoder, wire or current sensor"
        if self.less_sum * 0.05 > self.l.skip * self.l.skip_s:              # calls come 0.05 s apart, or later: then it takes longer, never shorter
            return "the motor turns faster than its encoder says: the encoder skips counts"
        if self.same >= self.l.frozen:
            return "current reading is frozen"
        if self.bad_since is not None and t - self.bad_since >= wait - 1e-9:
            return "wheel does not follow"
        return ""
