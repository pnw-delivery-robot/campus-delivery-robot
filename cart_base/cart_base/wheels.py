"""The one program that holds the motor board's port: opens it, runs the driver 20 times a second, and hands the wheel counts to odometry.py.
No ROS. NOT TESTED ON HARDWARE.

Who may do what:
  * drive False (the default): commands are thrown away, the wheels are told to stand.
  * The driver starts by itself as soon as the board says yes (its own rules: roboclaw_core.start). A fault that it latched afterwards is ended
    by reset(), a person's act, never from here.
  * After every start and every reset the cart waits until /cmd_vel has said zero once: nobody's old command makes it leap off.
  * A lost port is opened again every second. A driver that had started then still needs the person.
  * With a stop loop (stop_loop.py) the pulses that hold the motors' power and the brakes come from this same loop, and only while the driver says so. Without
    `drive` there are none: the motors have no power and the brakes stay clamped. The green button also ends a fault that only said "E-stop".
  * It drives by itself only after the test of both brakes (brake_test.py), not older than OLD and with the stop circuit closed ever since. Who drives is
    hand_drive's word: mode(). A press of Start without such a test locks the autopilot again (wants_hold) and starts the test; the next press drives.
    A person may drive without it, unless a brake was found that does not hold: then nothing drives until a test passes. That is kept over a restart
    (brake_memory.py), and no file, or one that can't be read, counts as such a brake.
NOT CONNECTED HERE: the roll watch (brake_watch.py).
"""
from __future__ import annotations

import math
from contextlib import suppress

from cart_base.brake_memory import BrakeMemory
from cart_base.brake_test import BrakeTest
from cart_base.odometry import Odometry
from cart_base.roboclaw_core import ESTOP, GET_ENCODERS, Config, Driver, State

AGAIN = 1.0             # s between two tries to open the port or to start the driver
REFUSES = 2.5           # s that the board may take to start after green: two tries
EVERY = 0.02            # s between two pulses given while the board is being asked
OLD = 600.0             # s that a passed test of the brakes counts. A guess: about one trip
WARM = 2.0              # s after the green button before the brakes are tested: C1 is full then
SAID = 0.5              # s that a word of hand_drive or of the safety monitor counts
ROLLS = 0.02            # m/s: a cart that rolls faster is not reset
UNTIL = "Nothing drives until a test passes: press Start, or call /wheels/test_brakes"


class Port:
    """The port as the driver sees it. It notes both clocks when the wheel counts are asked for, and closes itself when the cable is gone."""

    def __init__(self, open_port, clocks, answered=lambda: None):
        """answered: called after every answer, good or not"""
        self.open_port, self.clocks, self.answered = open_port, clocks, answered
        self.device, self.asked, self.error, self.try_at = None, None, "not opened yet", -math.inf

    def keep_open(self, now: float) -> None:
        if self.device is not None or now < self.try_at:
            return
        self.try_at = now + AGAIN
        try:
            self.device, self.error = self.open_port(), ""
        except OSError as e:
            self.error = str(e)

    def close(self) -> None:
        device, self.device = self.device, None
        if device is not None:
            with suppress(OSError):
                device.close()

    def _do(self, what, *args):
        if self.device is None:
            raise OSError(self.error)
        try:
            return getattr(self.device, what)(*args)
        except OSError as e:
            self.error = str(e)
            self.close()
            raise

    def write(self, data):
        if data[1] == GET_ENCODERS:
            self.asked = self.clocks()
        return self._do("write", data)

    def read(self, n):
        try:
            return self._do("read", n)
        finally:
            self.answered()

    def flush_input(self):
        return self._do("flush_input")


class Wheels:
    def __init__(self, open_port, cfg: Config, clocks, drive: bool = False, loop=None, memory: BrakeMemory | None = None):
        """open_port: gives a port or raises OSError. clocks: gives (ROS time, steady clock), both s. loop: the StopLoop, None without that circuit.
        memory: where the last test's result is kept; None: nowhere, for tests"""
        self.cfg, self.clocks, self.drive, self.loop = cfg, clocks, drive, loop
        self.port, self.starting, self.closed_since = Port(open_port, clocks, self._in_between), None, None
        self.driver = Driver(self.port, cfg, lambda: clocks()[1])
        self.odometry = Odometry(cfg.track, cfg.v_max, 2 ** 32 / self.driver.per_m)
        self.state, self.not_ready, self.start_at, self.heard_zero = State(), ["not tried yet"], -math.inf, False
        self.test, self.passed_at, self.memory = None, None, memory
        dead, words = memory.read() if memory else (False, "")
        self.bad = words if dead or loop else ""        # which brake does not hold. Without the stop circuit no test can pass: there only a brake that was found counts
        self.brakes = f"{self.bad}. {UNTIL}" if self.bad else "not tested"
        self.auto, self.go, self.mode_at, self.clear_at = False, False, -math.inf, -math.inf      # go: this press of Start came after a good test
        self.hand, self.key_at = False, -math.inf       # hand: a thumb is on the gamepad's button. key_at: when the keyboard last said something

    # ---- what comes in
    def command(self, v: float, w: float) -> None:
        """/cmd_vel, m/s and rad/s."""
        if not self.drive:
            return
        now = self.clocks()[1]
        # Not auto is not enough: Nav2's last command may still be on its way when hand_drive has locked it
        person = not self.auto and now - self.mode_at < SAID and (self.hand or now - self.key_at < SAID)
        if self.test and person and not v == w == 0:
            self.test.stop("somebody drove meanwhile")
        self.heard_zero = self.heard_zero or v == w == 0
        may = self.heard_zero and not self.bad and not self.test and (person or self.go)
        self.driver.command(*((v, w) if may else (0.0, 0.0)), now)

    def mode(self, word: str) -> None:
        """/drive/mode: hand_drive says who has the cart. No word at all counts as driving by itself"""
        auto, now = word.startswith("auto"), self.clocks()[1]
        if auto and not self.auto and not self.test:
            self.go = self.tested(now)
            if not self.go:
                self.test_brakes()
        self.auto, self.go, self.mode_at, self.hand = auto, self.go and auto, now, word.startswith("hand")
        if self.test and self.hand:                     # before the stick moves: whoever grabs the cart does not want it to push
            self.test.stop("somebody drove meanwhile")

    def key(self) -> None:
        """/cmd_vel_key: somebody drives from the keyboard. In the mux it goes before Nav2, so what comes through now is theirs"""
        self.key_at = self.clocks()[1]

    def safety(self, word: str) -> None:
        """/perception/safety: the test pushes the cart some centimetres forward, past the safety monitor. Only with nothing in front, and any other
        word ends it at once"""
        self.clear_at = self.clocks()[1] if word.split(" ")[0] in ("clear", "slow", "no-command") else -math.inf

    @property
    def wants_hold(self) -> bool:
        """The autopilot is on and may not drive: hand_drive has to lock it"""
        return self.drive and self.auto and not self.go

    def tested(self, now: float) -> bool:
        return self.passed_at is not None and not self.bad and now - self.passed_at < OLD

    def test_brakes(self) -> tuple[bool, str]:
        """Begins the test. (Did it, words)"""
        now = self.clocks()[1]
        why = ("drive is false" if not self.drive else "no stop circuit, so no relay that clamps them" if not self.loop else "it is running" if self.test else
               "press the green button first" if not self.loop.running else "the motors are not ready" if not self.state.ready else
               "a moment after green, press Start again" if now - self.loop.running_since < WARM else
               "let the cart stand first, then press Start again" if not self.state.standstill else "")
        if why:
            if not self.test and not self.tested(now):
                self.brakes = f"{self.bad}. No new test: {why}" if self.bad else f"not tested: {why}"
            return False, why
        self.test, self.passed_at, self.go = BrakeTest(), None, False
        return True, "testing the brakes, hands off"

    def turn(self, stamp: float, q, rate: float | None) -> None:
        """/imu: ROS time in s, x y z w, rad/s or None"""
        self.odometry.turn(stamp, q, rate, *self.clocks())

    def reset(self) -> tuple[bool, str]:
        """A person has looked at the fault and the cart stands. (Is it ready, words)"""
        if None in self.state.speed:
            return False, "no wheel counts, so this program can't tell whether the cart stands. First the cable and the board, then ask again"
        if max(map(abs, self.state.speed)) > ROLLS:
            return False, "the cart still rolls: hold it, then ask again"
        if self.loop:
            self.loop.reset()
        self.heard_zero, self.starting = False, None
        self.not_ready = self.driver.reset()
        return not self.not_ready, "; ".join(self.not_ready) or "started. It drives after /cmd_vel has said zero once"

    # ---- 20 Hz
    def tick(self) -> State:
        now = self.clocks()[1]
        self.port.keep_open(now)
        self.port.asked = None
        self.state = s = self.driver.tick(self.clocks()[1])
        if self.loop:
            self._pulse(s)
        self._start_driver(now)
        self._refuses(now)
        self._test_brakes(self.clocks()[1], s)
        self.heard_zero = self.heard_zero and s.ready
        self.odometry.look(*self.clocks())
        if self._wheels_lie(s):
            self.odometry.lost("a wheel or its encoder had a fault")
        elif None not in s.wheel_rad and self.port.asked:
            self.odometry.wheels(*self.port.asked, *(a * self.cfg.radius for a in s.wheel_rad))
        return s

    def _start_driver(self, now: float) -> None:
        """A step of it after each tick. Not while the board says that its motors are off: it would refuse, and every try costs pulses"""
        if self.port.device is None or self.driver.started or self.driver.fault:
            self.starting = None
        elif self.starting is None and now >= self.start_at:
            if self.state.stopped:
                self.not_ready, self.start_at = [ESTOP], now
            else:
                self.starting, self.start_at = self.driver.starting(), now + AGAIN
        if self.starting is not None:
            why = next(self.starting, None)
            self.not_ready, self.starting = (self.not_ready, None) if why is None else (why or self.not_ready, self.starting)
            if self.driver.started:
                self.not_ready, self.starting = [], None

    def _test_brakes(self, now: float, s: State) -> None:
        """One tick of the test, and what ends it or makes it old"""
        if not self.loop:
            return
        closed = self.loop.running and s.ready
        if not closed:
            self.passed_at, self.go = None, False
        if self.test:
            if not closed:
                self.test.stop(s.fault or "the stop circuit opened")
            self.driver.push, self.loop.test = self.test.update(now, s, self.loop.coils_now, now - self.clear_at < SAID)
            if self.test.result is not None:
                self._end_test(now)
        elif not self.bad and self.brakes.startswith("hold") and not self.tested(now):
            self.brakes = "not tested: the last test is too old, or the stop circuit was open since"

    def _end_test(self, now: float) -> None:
        test, self.test = self.test, None
        if test.ran:
            self.driver.stop_for(test.result)
        if not test.result:
            self.passed_at, self.bad, self.brakes = now, "", "hold, both. Press Start"
        else:
            self.bad = test.result if test.dead else self.bad
            self.brakes = (f"{self.bad}. {'' if test.dead else f'The new test says nothing: {test.result}. '}{UNTIL}"
                           if self.bad else f"not tested: {test.result}")
        if self.memory and (test.dead or not test.result):      # "can't tell" changes nothing
            self.memory.keep(self.bad)

    def _refuses(self, now: float) -> None:
        """Green has opened the brakes, and the board does not take its settings: nothing says how the motors behave"""
        if not self.loop or not self.loop.running or self.driver.started:
            self.closed_since = None
            return
        self.closed_since = now if self.closed_since is None else self.closed_since
        if now - self.closed_since > REFUSES and not self.driver.fault:
            self.driver.stop_for("the motor board does not start: " + "; ".join(self.not_ready))

    def _pulse(self, s: State) -> None:
        was = self.loop.running
        self.loop.tick(self.clocks()[1], s, self.drive)
        if self.loop.running and not was and self.driver.fault.startswith(ESTOP):       # somebody has pressed green: that is the person's act
            self.driver.forget()
            self.heard_zero, self.starting, self.start_at = False, None, -math.inf

    def between(self) -> None:
        """Half way between two ticks: one more pulse, if the last tick was good"""
        if self.loop:
            self.loop.again(self.clocks()[1])

    def _in_between(self) -> None:
        """A board that thinks for some ms before each answer must not make the pulses late"""
        if self.loop:
            self.loop.again(self.clocks()[1], EVERY)

    def _wheels_lie(self, s: State) -> bool:
        """A fault of a wheel, its motor or its encoder. After the others (E-stop, battery) the counts are still true."""
        return self.driver.wheel_off or "encoder" in s.fault or "wheel" in s.fault

    def stop(self) -> None:
        """One tick of coming to rest, for a program that is asked to end. The brakes stay open until the ramp is done"""
        if self.test:
            self.test.stop("the program was asked to end")
        self.driver.push = None
        self.driver.command(0.0, 0.0, self.clocks()[1])
        self.tick()

    def cut(self) -> None:
        """Now, by the short way: for a program that ends because it failed"""
        if self.loop:
            self.loop.cut()

    # ---- what goes out
    def words(self) -> str:
        why = "the wheel counts can't be trusted" if self._wheels_lie(self.state) else self.odometry.why(self.clocks()[1])
        return (f"no /odom: {why}" if why else "/odom ok") + f" | motors: {self._motors()}" + (f" | {self.loop.words()}" if self.loop else "") + (
            f" | brakes: {'testing, hands off' if self.test else self.brakes}{self._not_kept()}" if self.drive else "")

    def _not_kept(self) -> str:
        return f". NOT KEPT, a restart forgets it: {self.memory.failed}" if self.memory and self.memory.failed and not self.test and (self.passed_at or self.bad) else ""

    def _motors(self) -> str:
        s = self.state
        port = "" if self.port.device is not None else f"no port ({self.port.error}), trying again every second. "
        if s.fault:
            return f"{port}stopped by a fault: {s.fault}. A person looks, then calls /wheels/reset"
        if port or not s.ready:
            return port or "not started: " + ", ".join(self.not_ready)
        if not self.drive:
            return "told to stand (drive is false)"
        return ("ready" if self.heard_zero else "wait until /cmd_vel has said zero once") + "".join(f", {n}" for n in s.notes)
