"""Finds one open brake coil, one dragging brake, one brake that lets the cart roll after a stop. Pure Python, no hardware seen yet.

CoilWatch needs only a current reading per coil: that is in the wiring draft (two INA260). RollWatch needs only the encoders. Whether a brake holds is tested
before a trip: brake_test.py. All limits are for the wheel shaft, tried only in a simple motor model of our own (test/sim_brake_watch.py)."""
import math
from dataclasses import dataclass

def lost(xs): return any(x is None or math.isnan(x) for x in xs)       # no reading, or NaN: every comparison with NaN is False, so it would pass

@dataclass
class Limits:
    coil_open_min: float = 0.17     # A. Hold set to 0.24. At FULL voltage without the hold driver use 0.30 (rated 0.48, hot 0.36)
    coil_closed_max: float = 0.05   # A
    coil_time: float = 0.2          # s
    shut_time: float = 0.2          # s a coil may still carry current after it was told off
    diff: float = 1.0               # A between the motors, after taking off their usual difference
    diff_time: float = 3.0          # s. Long on purpose: a rub makes only about 11 W, and CoilWatch already catches an open coil in 0.2 s

# As drawn, without the drivers: full voltage (0.48 A cold, about 0.36 hot), and C1 feeds the coils for a second or more after a stop.
WITHOUT_DRIVERS = Limits(coil_open_min=0.30, shut_time=2.5)

class CoilWatch:
    """The first line: does each coil carry what it was told to? Runs always, 20 Hz."""
    def __init__(s, lim=None): s.l, s.bad = lim or Limits(), [None, None]
    def update(s, t, want_open, amps):
        for i, side in enumerate(("left", "right")):
            a = amps[i]
            wrong = lost((a,)) or (a < s.l.coil_open_min if want_open[i] else a > s.l.coil_closed_max)
            s.bad[i] = (t if s.bad[i] is None else s.bad[i]) if wrong else None
            if wrong and t - s.bad[i] >= (s.l.coil_time if want_open[i] else s.l.shut_time) - 1e-9:
                return f"{side} brake coil: " + ("no reading" if lost((a,)) else "open wire or driver, brake is CLAMPED" if want_open[i] else "still powered, brake may be OPEN")
        return ""

class RollWatch:
    """After every stop: does a wheel move although both brakes should hold? Call it with every tick, for `watch` seconds after each stop.
    It can only shout (horn, light, message to the attendant) and refuse the next start: everything that could be cut is cut already."""
    def __init__(s, settle=2.0, watch=60.0, move=0.105):
        """settle: s until the brakes must have clamped (1.3 on paper). move: rad at the wheel, 6 deg or 10 mm of road; the gears' play alone is up to 4 deg."""
        s.settle, s.watch, s.move = settle, watch, move; s.reset()
    def reset(s): s.alarm, s.t0, s.mark, s.blind = "", None, None, None        # a person's act
    def update(s, t, stopped, wheel_rad):
        """stopped: the stop loop is open (Heartbeat.state is not 'running')."""
        if not stopped: s.t0 = s.mark = s.blind = None; return s.alarm
        if s.t0 is None: s.t0 = t
        if s.alarm or not s.settle <= t - s.t0 <= s.watch: return s.alarm
        if lost(wheel_rad):
            s.blind = t if s.blind is None else s.blind
            if t - s.blind >= 0.5: s.alarm = "no encoder reading while stopped: nobody sees whether the cart rolls"
            return s.alarm
        s.blind = None; s.mark = s.mark or tuple(wheel_rad)
        for side, a, b in zip(("left", "right"), wheel_rad, s.mark):
            if abs(a - b) > s.move: s.alarm = f"{side} wheel moves after a stop: its brake does not hold"; break
        return s.alarm

class DragWatch:
    """The second line, while driving: a brake that rubs although its coil is fine. NOT CONNECTED."""
    def __init__(s, usual=0.0, lim=None): s.l, s.usual, s.since, s.f = lim or Limits(), usual, None, 0.0
    def update(s, t, amps, speed, yaw_rate):
        if lost(amps) or lost(speed) or min(speed) < 0.1 or abs(yaw_rate) > 0.1:
            s.since = None; return ""
        x = max(-2.5, min(2.5, amps[0] - amps[1] - s.usual))      # a lip's peak must not echo
        s.f += 0.2 * (x - s.f)
        if abs(s.f) <= s.l.diff: s.since = None; return ""
        s.since = t if s.since is None else s.since
        return f"{'left' if s.f > 0 else 'right'} wheel is hard to turn: stop and test the brakes" if t - s.since >= s.l.diff_time else ""
