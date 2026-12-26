"""Finds one open brake coil, one dragging brake, one brake that does not hold. Pure Python, no hardware seen yet.

CoilWatch needs only a current reading per coil: that is in the wiring draft (two INA260). RollWatch needs only the encoders.
StartTest must clamp the brakes while the motors have power. The wiring has a relay for that since round 9: K10, on the brake board, with one
closed-at-rest pole in each coil's lead, switched by the Pi's pin TEST. Both brakes clamp together: use StartTest(steps=StartTest.ONE_SWITCH).
With the DRV110 drivers (an option, one switch per brake) the full STEPS run. All limits are for the wheel shaft, tried only in a simple motor model of our own (test/sim_brake_watch.py)."""
import math
from dataclasses import dataclass

def lost(xs): return any(x is None or math.isnan(x) for x in xs)       # no reading, or NaN: every comparison with NaN is False, so it would pass

@dataclass
class Limits:
    coil_open_min: float = 0.17     # A. Hold set to 0.24. At FULL voltage without the hold driver use 0.30 (rated 0.48, hot 0.36)
    coil_closed_max: float = 0.05   # A
    coil_time: float = 0.2          # s
    shut_time: float = 0.2          # s a coil may still carry current after it was told off
    push_amps: float = 1.7          # static test: at most 1.10 x 1.7 - 0.2 = 1.67 N.m, under the brake's rated 2.0
    push_move: float = 0.052        # rad at the wheel (3 deg), counted after 0.6 s of light push has taken up the gears' play
    clamp_rise: float = 1.4         # A more when that brake clamps while rolling. 1.4 x 0.85 = 1.19 N.m at least, 1.07 if the reading is 10 % high; a loaded 1:12 needs 1.02
    release_left: float = 0.45      # A that may remain after letting go
    diff: float = 1.0               # A between the motors, after taking off their usual difference
    diff_time: float = 3.0          # s. Long on purpose: a rub makes only about 11 W, and CoilWatch already catches an open coil in 0.2 s
    roll: float = 0.15              # m/s in the rolling test: about 0.45 m of path in all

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
    """The second line, while driving: a brake that rubs although its coil is fine. It asks for a stop and a new start test."""
    def __init__(s, usual=0.0, lim=None): s.l, s.usual, s.since, s.f = lim or Limits(), usual, None, 0.0
    def update(s, t, amps, speed, yaw_rate):
        if lost(amps) or lost(speed) or min(speed) < 0.1 or abs(yaw_rate) > 0.1:
            s.since = None; return ""
        x = max(-2.5, min(2.5, amps[0] - amps[1] - s.usual))      # a lip's peak must not echo
        s.f += 0.2 * (x - s.f)
        if abs(s.f) <= s.l.diff: s.since = None; return ""
        s.since = t if s.since is None else s.since
        return f"{'left' if s.f > 0 else 'right'} wheel is hard to turn: stop and test the brakes" if t - s.since >= s.l.diff_time else ""

class StartTest:
    """After the green button, path clear. update() returns (mode, value, open_left, open_right):
    mode 'amps' = push both motors with that current, 'speed' = run both at that m/s. result: None while running, '' = passed, else the fault."""
    # name, seconds, brakes open
    STEPS = (("rest", .4, (0, 0)), ("light push", .6, (0, 0)), ("push", .8, (0, 0)), ("open", .5, (1, 1)), ("roll", 1.4, (1, 1)),
             ("clamp left", .5, (0, 1)), ("free left", .5, (1, 1)), ("clamp right", .5, (1, 0)), ("free right", .5, (1, 1)))
    # both brakes on one switch: they clamp together, but each motor feels only its own brake
    ONE_SWITCH = STEPS[:5] + (("clamp both", .5, (0, 0)), ("free both", .5, (1, 1)))
    def __init__(s, lim=None, direction=1, steps=None):
        """direction: downhill if the IMU says the cart stands on a slope, else forward."""
        s.steps = steps or s.STEPS; s.l, s.dir, s.k, s.t0, s.mark, s.sum, s.n = lim or Limits(), direction, 0, None, None, [0., 0.], 0
        s.base, s.usual, s.result, s.coil = None, 0.0, None, CoilWatch(s.l)
    def update(s, t, wheel_rad, amps, coil):
        if s.result is None: s._watch(t, wheel_rad, amps, coil)
        return s._ask() if s.result is None else ("amps", 0.0, 0, 0)
    def _watch(s, t, wheel_rad, amps, coil):
        """Judges the readings of the running step, and goes to the next one when its time is over."""
        if s.t0 is None: s.t0 = t
        name, secs, opened = s.steps[s.k]; into = t - s.t0
        s.result = s._wrong(name, into, opened, t, wheel_rad, amps, coil)
        if s.result is not None: return
        tail = 0.4 if name == "roll" else 0.25
        if into > secs - tail and name not in ("rest", "light push", "push", "open"):
            s.sum = [x + a * s.dir for x, a in zip(s.sum, amps)]; s.n += 1
        if into >= secs - 1e-9:
            if s.n: s._compare(name)
            s.k += 1; s.t0 = t
            if s.k == len(s.steps): s.result = s.result or ""
    def _wrong(s, name, into, opened, t, wheel_rad, amps, coil):
        """What must hold at every moment: readings, coils, and no wheel that gives way to the push. The fault, or None."""
        if lost(amps) or lost(wheel_rad): return "no reading from the motor driver"
        # coils settle for 0.3 s after each switch, then they must be right
        if into > 0.3:
            r = s.coil.update(t, opened, coil)
            if r: return r
        else: s.coil.bad = [None, None]
        if name == "push":
            if s.mark is None: s.mark = tuple(wheel_rad)
            for i, side in enumerate(("left", "right")):
                if (wheel_rad[i] - s.mark[i]) * s.dir > s.l.push_move: return f"{side} brake does not hold a {s.l.push_amps} A push"
        return None
    def _compare(s, name):
        """At the end of a rolling step: its mean currents against the free roll's."""
        m = [x / s.n for x in s.sum]; s.sum, s.n = [0., 0.], 0
        if name == "roll":
            s.base, s.usual = m, (m[0] - m[1]) * s.dir
            if abs(s.usual) > s.l.diff: s.result = f"{'left' if m[0] > m[1] else 'right'} wheel drags"
            return
        for i, side in enumerate(("left", "right")):
            if side not in name and "both" not in name: continue
            d = m[i] - s.base[i]
            if "clamp" in name and d < s.l.clamp_rise: s.result = f"{side} brake is weak: only {d:.1f} A more when clamped"
            if "free" in name and d > s.l.release_left: s.result = f"{side} brake does not let go"
    def _ask(s):
        """What the motors and brakes must do now."""
        name, _, opened = s.steps[s.k]
        if name in ("rest", "open"): return ("amps", 0.0, *opened)
        if name == "light push": return ("amps", 0.5 * s.dir, *opened)
        if name == "push": return ("amps", s.l.push_amps * s.dir, *opened)
        return ("speed", s.l.roll * s.dir, *opened)
