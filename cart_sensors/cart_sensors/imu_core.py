"""Which readings of the tilt sensor may go out as /imu, and in which axes. ROS-free, tested in test/test_imu.py. Not tested on hardware.

In:  Reading, from imu_rvc.py (one serial wire) or imu_i2c.py (I2C), in the chip's own axes. Times are time.monotonic() in seconds
Out: Reading in base_link axes (x forward, y left, z up), or None. None is the answer to every doubt: who hears nothing stops the cart

Quaternions are (w, x, y, z). Angles are in rad, rates in rad/s, accelerations in m/s2.
"""
from __future__ import annotations

import math
from typing import NamedTuple

Quat = tuple[float, float, float, float]
Vec = tuple[float, float, float]

G = 9.80665                                            # m/s2
QUIET = 0.6                                            # s without a word after a restart, so that everybody sees a gap: yaw starts from a new zero
FRESH = 0.05                                           # s: older than this when it would go out, it stays in. Normal is 0.01
GAP = 0.08                                             # s without a reading: did the chip start anew? A restart takes 0.094 (data sheet, 6.5.3)
LOST = 0.25                                            # s without a reading: treated as a restart, whatever the counter says
JUMP = (math.radians(3), math.radians(360))            # rad, and rad/s on top: the wheels turn the cart at 2.5 rad/s at most, falling off a lip is slower too
FROZEN = 1.0                                           # s with every number exactly the same. See "The same numbers again and again" in docs/tilt-sensor.md
FROZEN_TURNING = 0.5                                   # s with exactly the same orientation while the chip's own gyro says that it turns
TURNING = 0.05                                         # rad/s: 25 steps of the gyro report, far over its noise
TILT_OFF = 2.5                                         # m/s2 between gravity as felt and "up" as told, about 15 degrees: 0.55 m/s in a curve gives 0.6
SETTLE = 1.0                                           # s over which gravity is averaged: bumps are gone after that
SHOCK = 20.0                                           # m/s2: more than this off gravity in one reading counts as this much, up and down alike: a rough walk shakes both ways
TIPPED = math.radians(45)                              # a cart that leans more has fallen over, or its board sits another way than chip_deg says
LEVEL_MAX = math.radians(5)                            # a mounting further off level than this is a fault to repair, not to subtract


class Reading(NamedTuple):
    when: float                                        # time.monotonic() of the measurement, as well as we know it
    count: int                                         # the chip's own counter, 0 to 255 and round again
    q: Quat                                            # from the chip's axes to the ground's (z up, yaw from where it started)
    gyro: Vec | None = None
    accel: Vec | None = None                           # with gravity: +9.8 along z when it lies flat


def product(a: Quat, b: Quat) -> Quat:
    """First b, then a"""
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw)


def back(q: Quat) -> Quat:
    return q[0], -q[1], -q[2], -q[3]


def turn(q: Quat, v: Vec) -> Vec:
    _, x, y, z = product(product(q, (0.0, *v)), back(q))
    return x, y, z


def about(axis: int, angle: float) -> Quat:
    """A turn about x (0), y (1) or z (2)"""
    s = math.sin(angle / 2)
    return math.cos(angle / 2), s * (axis == 0), s * (axis == 1), s * (axis == 2)


def from_rpy(roll: float, pitch: float, yaw: float) -> Quat:
    return product(product(about(2, yaw), about(1, pitch)), about(0, roll))


def to_rpy(q: Quat) -> Vec:
    w, x, y, z = q
    return (math.atan2(2 * (w * x + y * z), 1 - 2 * (x * x + y * y)), math.asin(max(-1.0, min(1.0, 2 * (w * y - z * x)))),
            math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z)))


def mounting(pose: list[float], chip: Vec = (0.0, 0.0, 0.0), level: tuple[float, float] = (0.0, 0.0)) -> Quat:
    """What Gate multiplies by: from base_link's axes to the chip's.

    pose: sensors.imu.pose of params/cart.yaml (x, y, z, roll, pitch, yaw). chip: roll, pitch, yaw of the chip's axes on its board's place.
    level: roll and pitch that the finished cart shows on a flat floor. ValueError when that is over 5 degrees.
    """
    if not all(map(math.isfinite, (*pose, *chip, *level))):
        raise ValueError("the mounting of the tilt sensor is not a number")
    if max(map(abs, level)) > LEVEL_MAX:
        raise ValueError(f"the level offset is over {math.degrees(LEVEL_MAX):.0f} degrees: the board is not flat, or it was measured on a slope")
    return product(back(product(from_rpy(*pose[3:6]), from_rpy(*chip))), back(from_rpy(*level, 0.0)))


class Gate:
    """Feed it every reading in order; it gives back what may go out. `why` says in plain words what stopped the last one."""

    def __init__(self, base: Quat, now: float):
        """base: from mounting()"""
        self.base, self.board = base, back(base)
        self.last: Reading | None = None               # the last one that made sense, sent or not
        self.restart("just started", now)

    def restart(self, why: str, now: float) -> None:
        """The yaw has a new zero, or may have: nothing goes out for a while"""
        self.why, self.quiet_until, self.last = f"{why}: silent for {QUIET} s", now + QUIET, None

    def take(self, r: Reading, now: float) -> Reading | None:
        fault = self._nonsense(r, now)
        if fault:
            self.why = fault
            return None
        r = r._replace(q=tuple(v / math.hypot(*r.q) for v in r.q))
        if self.last is None:
            self.changed = self.moved = r.when
            self.felt = self._up(r)
        else:
            fault = self._new_start(self.last, r)
            if fault:
                self.restart(fault, now)
                return None
        self._follow(r)
        self.last = r
        if now < self.quiet_until:
            return None
        self.why = self._stuck(r)
        return None if self.why else self._on_the_cart(r)

    # ---- one reading by itself
    def _nonsense(self, r: Reading, now: float) -> str:
        if not all(map(math.isfinite, (r.when, *r.q, *(r.gyro or ()), *(r.accel or ())))):
            return "the reading is not a number"
        if abs(math.hypot(*r.q) - 1) > .02:            # the chip rounds to 0.0001
            return "the orientation has a wrong length"
        if not -.01 < now - r.when < FRESH:
            return "the reading is too old"
        if self.last and (r.when <= self.last.when or r.count == self.last.count):
            return "the same reading again"
        return ""

    # ---- against the one before
    def _new_start(self, last: Reading, r: Reading) -> str:
        dt = r.when - last.when
        if dt > LOST:
            return f"nothing for over {LOST} s"
        if dt > GAP:                                   # the counter must have gone on through the gap, 100 a second
            off = (r.count - last.count - round(dt * 100) + 128) % 256 - 128
            if abs(off) > 2 + dt * 10:
                return "the chip started anew"
        if abs(sum(a * b for a, b in zip(r.q, last.q))) < math.cos((JUMP[0] + JUMP[1] * dt) / 2):
            return "it turned faster than a cart can"
        return ""

    # ---- over the last second
    def _up(self, r: Reading) -> Vec | None:
        """The acceleration as the ground sees it: (0, 0, G) when all is well"""
        return tuple(g + max(-SHOCK, min(SHOCK, v - g)) for v, g in zip(turn(r.q, r.accel), (0.0, 0.0, G))) if r.accel else None

    def _follow(self, r: Reading) -> None:
        last = self.last
        if last is None:
            return
        if last[2:] != r[2:]:                          # orientation, gyro, acceleration
            self.changed = r.when
        if last.q != r.q or r.gyro is None or math.hypot(*r.gyro) < TURNING:
            self.moved = r.when
        up = self._up(r)
        if up is None or self.felt is None:
            self.felt = up
        else:
            k = min(1.0, (r.when - last.when) / SETTLE)
            self.felt = tuple(f + k * (u - f) for f, u in zip(self.felt, up))

    def _stuck(self, r: Reading) -> str:
        if r.when - self.changed > FROZEN:
            return "the same numbers again and again"
        if r.when - self.moved > FROZEN_TURNING:
            return "the gyro turns and the orientation does not"
        if self.felt and math.dist(self.felt, (0.0, 0.0, G)) > TILT_OFF:
            return "the tilt does not agree with gravity"
        _, x, y, _ = product(r.q, self.base)
        if 1 - 2 * (x * x + y * y) < math.cos(TIPPED):
            return f"it leans over {math.degrees(TIPPED):.0f} degrees: the cart has fallen over, or the board sits another way than chip_deg says"
        return ""

    def _on_the_cart(self, r: Reading) -> Reading:
        return r._replace(q=product(r.q, self.base), gyro=r.gyro and turn(self.board, r.gyro), accel=r.accel and turn(self.board, r.accel))
