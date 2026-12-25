"""Runaway, reversed or dead encoder, dead motor, shorted motor transistor: seen from what one wheel does. UNVERIFIED ON HARDWARE.

One WheelWatch per wheel, called at 20 Hz. A fault stays until reset(), a person's act. What must follow is NOT "speed zero" (a shorted
transistor does not listen, and with a reversed encoder "zero" makes it worse) but: no more pulses to relay K8. That cuts the motor
power and lets the brakes clamp. roboclaw_core.py does it through State.beat_ok.

Two questions:
  1. CURRENT: battery volts x duty, less what the turning motor makes itself, over its resistance, says how many amps should flow. More
     than `gap` from the reading, three times in a row = transistor, encoder, wire or current sensor. No push can cause that.
  2. SPEED (the older rule, core.WheelFault): is the wheel between the command and a slow follower of it, +- 0.15 m/s? Outside for
     0.2 s = fault, unless a hand or the wind explains it. That excuse needs a motor and an encoder that agree (question 1), and a motor
     that does not make it worse: too fast, it may not drive on; too slow, it must be trying hard. It ends after `excuse` seconds.
Without current, duty or volts only question 2 is left, with no excuse: the older rule exactly.
It cannot see a slipping hub (the encoder sits on the motor), nor a shorted transistor while the driver asks for full voltage anyway:
that shows when the driver wants less."""
from dataclasses import dataclass


@dataclass
class WatchLimits:
    tolerance: float = 0.15         # m/s
    hold: float = 0.2               # s
    accel: float = 0.5              # m/s2 of the follower
    gap: float = 3.0                # A, three times in a row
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
        self.excused = [False] * 3      # of the last three calls: one odd reading in the middle of a push must not end the excuse

    def _gap(self, v, amps, duty, volts):
        l = self.l
        should = (volts * duty - l.volt_per_mps * v) / l.ohm
        if abs(should) > l.current_limit and amps * should > 0 and abs(amps) > l.current_limit - 1:
            return 0.0                  # the RoboClaw holds its current limit: right, whatever duty it reports
        return abs(should - amps)

    def update(self, commanded, measured, t, amps=None, duty=None, volts=None):
        """m/s, s, signed A and duty -1..1 (+ = drives forward), V. Returns the reason to stop, or ""."""
        l = self.l
        amps, duty, volts = (None if x is None or x != x else x for x in (amps, duty, volts))       # NaN is no reading
        step = l.accel * (0.0 if self.t is None else t - self.t)
        self.follower += max(-step, min(step, commanded - self.follower))
        self.t = t
        seen = measured is not None and measured == measured
        gap = self._gap(measured, amps, duty, volts) if seen and None not in (amps, duty, volts) else None
        self.gaps = self.gaps + 1 if gap is not None and gap > l.gap else 0
        self.same = self.same + 1 if amps is not None and amps == self.last_amps and seen and abs(measured) > 0.1 else 0
        self.last_amps = amps

        lo, hi = sorted((commanded, self.follower))
        off = 0 if not seen or lo - l.tolerance <= measured <= hi + l.tolerance else 1 if measured > hi else -1
        self.bad_since = None if seen and not off else t if self.bad_since is None else self.bad_since
        ok = gap is not None and gap < l.agree and amps * off < (l.drives_on if measured * off > 0 else -l.trying)
        self.excused = self.excused[1:] + [ok]
        wait = l.excuse if any(self.excused) else l.hold

        if not self.fault:
            if self.gaps >= 3:
                self.fault = "current does not fit duty and speed: transistor, encoder, wire or current sensor"
            elif self.same >= l.frozen:
                self.fault = "current reading is frozen"
            elif self.bad_since is not None and t - self.bad_since >= wait - 1e-9:
                self.fault = "wheel does not follow"
        return self.fault
