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
NOT CONNECTED HERE: the roll watch, and the test of the brakes before a trip (brake_watch.py).
"""
from __future__ import annotations

import math
from contextlib import suppress

from cart_base.odometry import Odometry
from cart_base.roboclaw_core import ESTOP, GET_ENCODERS, Config, Driver, State

AGAIN = 1.0             # s between two tries to open the port or to start the driver
ROLLS = 0.02            # m/s: a cart that rolls faster is not reset


class Port:
    """The port as the driver sees it. It notes both clocks when the wheel counts are asked for, and closes itself when the cable is gone."""

    def __init__(self, open_port, clocks):
        self.open_port, self.clocks = open_port, clocks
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
        return self._do("read", n)

    def flush_input(self):
        return self._do("flush_input")


class Wheels:
    def __init__(self, open_port, cfg: Config, clocks, drive: bool = False, loop=None):
        """open_port: gives a port or raises OSError. clocks: gives (ROS time, steady clock), both s. loop: the StopLoop, None without that circuit"""
        self.cfg, self.clocks, self.drive, self.loop = cfg, clocks, drive, loop
        self.port = Port(open_port, clocks)
        self.driver = Driver(self.port, cfg, lambda: clocks()[1])
        self.odometry = Odometry(cfg.track, cfg.v_max, 2 ** 32 / self.driver.per_m)
        self.state, self.not_ready, self.start_at, self.heard_zero = State(), ["not tried yet"], -math.inf, False

    # ---- what comes in
    def command(self, v: float, w: float) -> None:
        """/cmd_vel, m/s and rad/s."""
        if not self.drive:
            return
        self.heard_zero = self.heard_zero or v == w == 0
        self.driver.command(*((v, w) if self.heard_zero else (0.0, 0.0)), self.clocks()[1])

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
        self.heard_zero, self.not_ready = False, self.driver.reset()
        return not self.not_ready, "; ".join(self.not_ready) or "started. It drives after /cmd_vel has said zero once"

    # ---- 20 Hz
    def tick(self) -> State:
        now = self.clocks()[1]
        self.port.keep_open(now)
        if self.port.device is not None and not self.driver.started and not self.driver.fault and now >= self.start_at:
            self.not_ready, self.start_at = self.driver.start(), now + AGAIN
        self.port.asked = None
        self.state = s = self.driver.tick(self.clocks()[1])
        if self.loop:
            self._pulse(s)
        self.heard_zero = self.heard_zero and s.ready
        self.odometry.look(*self.clocks())
        if self._wheels_lie(s):
            self.odometry.lost("a wheel or its encoder had a fault")
        elif None not in s.wheel_rad and self.port.asked:
            self.odometry.wheels(*self.port.asked, *(a * self.cfg.radius for a in s.wheel_rad))
        return s

    def _pulse(self, s: State) -> None:
        was = self.loop.running
        self.loop.tick(self.clocks()[1], s, self.drive)
        if self.loop.running and not was and self.driver.fault.startswith(ESTOP):       # somebody has pressed green: that is the person's act
            self.heard_zero, self.not_ready, self.start_at = False, self.driver.reset(), self.clocks()[1] + AGAIN

    def between(self) -> None:
        """Half way between two ticks: one more pulse, if the last tick was good"""
        if self.loop:
            self.loop.again(self.clocks()[1])

    def _wheels_lie(self, s: State) -> bool:
        """A fault of a wheel, its motor or its encoder. After the others (E-stop, battery) the counts are still true."""
        return self.driver.wheel_off or "encoder" in s.fault or "wheel" in s.fault

    def stop(self) -> None:
        """One tick of coming to rest, for a program that is about to end."""
        self.driver.command(0.0, 0.0, self.clocks()[1])
        self.driver.tick(self.clocks()[1])

    # ---- what goes out
    def words(self) -> str:
        why = "the wheel counts can't be trusted" if self._wheels_lie(self.state) else self.odometry.why(self.clocks()[1])
        return (f"no /odom: {why}" if why else "/odom ok") + f" | motors: {self._motors()}" + (f" | {self.loop.words()}" if self.loop else "")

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
