"""How far the cart rolled and which way it turned: wheel counts and the tilt sensor's gyro, put together. No ROS. NOT TESTED ON HARDWARE.

In:  look()    20 times a second: both clocks, so that a jump of the computer's clock is seen
     wheels()  what each wheel has rolled, m, with the time the counts were read
     turn()    one message of the tilt sensor (/imu): its orientation, whose yaw the chip adds up itself, and its yaw rate
Out: take()    the places to send, in frame odom: x, y in m, heading in rad, speeds, and how sure each is
     why()     "" while places go out, else the reason in plain words

Distance comes from the wheels and turning from the gyro only, as the DIFFERENCE of two yaw readings at the times of two wheel readings. A lost
message loses nothing, because counts and yaw are both totals. A wheel reading waits (some ms) for the tilt message after it, never guesses ahead.

When in doubt it says nothing. Two kinds of silence:
  * something is late: it goes on as soon as both are back, for nothing was lost
  * lost(): the turn or the way may be missing (chip restarted, counts jumped, clock jumped). Then it stays silent until both have been good for
    `hold` seconds and the next stamp is at least SHOW away from the last one, so that position_node sees a gap and widens its doubt.
"""
from __future__ import annotations

import math
from collections import deque
from dataclasses import dataclass

LATE = 0.15             # s that either sensor may be silent or late: 3 wheel readings, 15 tilt messages. Half the safety monitor's 0.3 s, so the reason
                        # stands in the state before the cart is stopped, and a hiccup shorter than this costs nothing
FUTURE = 0.05           # s that a stamp may lie ahead of our clock
HOLE = 0.25             # s without tilt messages: the chip may have started again, its yaw then begins at 0
STILL = 0.3             # s without wheel counts: the safety monitor has stopped the cart by then, and the board may have started again
SHOW = 0.6              # s between the last stamp and the next after a loss. position_node calls over 0.5 s a gap
HOLD = 0.3              # s that all must be good again after a loss
HOLD_DISAGREE = 2.0     # s, the same after wheels and gyro told different stories
CLOCK = 0.05            # s that ROS time may move against the steady clock between two looks. A clock being pulled right moves 0.00003
TOO_FAST = 2.0          # m/s, and 0.02 m: over twice what the motors can do. The driver's own rule for an encoder jump
YAW_STEP = (0.02, 0.3)  # rad, and rad/s: how far the yaw may step away from what the yaw rate explains
SAME, SAME_TURN = 0.3, 0.03     # s and rad: 30 equal tilt messages in a row while the wheels turn the cart are a dead sensor
SAME_LONG, SAME_WAY = 1.0, 0.3  # s and m: the same on a straight way, where only the shaking tells. A GUESS until the bench
FASTEST_TURN = 4.0      # rad/s that a turn may have when the message carries no yaw rate
WINDOW = 3.0            # s over which the turning that the wheels claim and the gyro denies is added up
SPIN = 0.5              # s for which one wheel may spin on the spot at top speed. The wheels then claim a turn of v / track per s that is none
TWIST = 0.5             # rad within WINDOW. In curves with a fifth of slip it reached 0.24; a wheel that spins at top speed for half a second makes 0.57
TWIST_PART, TWIST_EVEN = 0.4, 0.6       # s: and in each of the last three parts it turned at least 0.6 of what it did in the strongest one. A shove is shorter
NOT_MEASURED = 1e6      # variance of what neither sensor sees


@dataclass
class Place:
    stamp: float                # s, ROS time of the wheel reading
    x: float
    y: float
    heading: float              # rad, -pi to pi
    v: float                    # m/s forward, from the wheels
    w: float                    # rad/s, from the gyro: the turn since the last reading over its time
    sd_way: float               # m, one standard deviation of x and of y. Estimates, nothing measured
    sd_heading: float           # rad


@dataclass
class Rolled:
    stamp: float                # s, ROS time
    now: float                  # s, steady clock
    left: float                 # m since the board was switched on, wraps
    right: float
    yaw: float = 0.0            # rad, the gyro's total at that time


def yaw_of(q) -> float | None:
    """The yaw of x, y, z, w, or None when it is no orientation (zeros, NaN)."""
    x, y, z, w = q
    if not .9 < x * x + y * y + z * z + w * w < 1.1:
        return None                                     # NaN too
    return math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))


def wrapped(a: float) -> float:
    return math.atan2(math.sin(a), math.cos(a))


class Odometry:
    def __init__(self, track: float, v_max: float, wraps: float):
        """track: m between the wheels. v_max: m/s. wraps: m after which a wheel's count starts again."""
        self.track, self.wraps, self.limit = track, wraps, SPIN * v_max / track
        self.x = self.y = self.heading = 0.0
        self.sd_way, self.sd_heading, self.way = 0.0, 0.0, 0.0      # way: m rolled, forward or back
        self.turned = 0.0                                           # rad that the wheels turned it, either way
        self.turns: deque[tuple[float, float, float]] = deque(maxlen=100)       # (stamp, yaw added up, yaw rate)
        self.waiting: deque[Rolled] = deque(maxlen=10)
        self.apart: deque[tuple[float, float]] = deque()            # (stamp, rad that the wheels claimed and the gyro denied, added up)
        self.twist: deque[tuple[float, float]] = deque()            # (stamp, rad that the wheels turned it less what the gyro saw, added up)
        self.out: list[Place] = []
        self.offset = self.sent = None                              # ROS time minus steady clock; stamp of the last place sent
        self.wheels_at = self.turn_at = self.sent_at = -math.inf    # steady clock
        self.raw, self.same_since, self.bad_turn = None, (0.0, 0.0, 0.0), "nothing heard on /imu yet"       # same_since: stamp, way and turned then
        self.reason, self.hold = "", 0.0
        self.lost("just started", SHOW)

    def lost(self, reason: str, hold: float = HOLD) -> None:
        """The way or the turn since the last place may be unknown. Start again from here, and let the gap be seen."""
        self.hold = max(hold, self.hold if self.reason else 0.0)
        self.reason, self.base, self.good_since = reason, None, None
        self.apart.clear()

    # ---- what comes in
    def look(self, stamp: float, now: float) -> None:
        """stamp: ROS time, now: steady clock, read together."""
        offset, before = stamp - now, self.offset
        self.offset = offset
        if before is not None and abs(offset - before) > CLOCK:
            self.lost(f"the computer's clock jumped by {offset - before:+.2f} s")
            self.turns.clear()
            self.waiting.clear()

    def wheels(self, stamp: float, now: float, left: float, right: float) -> None:
        if not math.isfinite(left + right):
            return
        self.wheels_at = now
        self.waiting.append(Rolled(stamp, now, left, right))
        self._finish()

    def turn(self, stamp: float, q, rate: float | None, ros: float, now: float) -> None:
        """stamp: of the message. q: x, y, z, w. rate: rad/s, None when the sensor has none. ros and now: both clocks at its arrival."""
        yaw = yaw_of(q)
        if yaw is None or not math.isfinite(rate or 0.0):
            self.bad_turn = "the tilt sensor sends numbers that make no sense"
            return
        if not -FUTURE <= ros - stamp <= LATE:
            self.bad_turn = f"/imu carries a time {ros - stamp:.2f} s old" if ros > stamp else f"/imu carries a time {stamp - ros:.2f} s ahead of ours"
            return
        raw, total = (*q, rate), yaw
        if self.turns:
            before, sofar, old_rate = self.turns[-1]
            dt = stamp - before
            if -HOLE < dt <= 0:
                return                                  # the same message again, or an older one
            step = wrapped(yaw - self.yaw)
            total = sofar + step
            if rate is None:
                rate = max(-FASTEST_TURN, min(FASTEST_TURN, step / dt))
            if not 0 < dt <= HOLE:
                self._new_turns(f"the tilt sensor was silent for {abs(dt):.2f} s and may have started again")
            elif abs(step - (rate + old_rate) / 2 * dt) > YAW_STEP[0] + YAW_STEP[1] * dt:
                self._new_turns(f"the heading jumped by {math.degrees(step):.0f} degrees: the tilt sensor started again")
        self.yaw, self.turn_at, self.bad_turn = yaw, now, ""
        if raw != self.raw:
            self.raw, self.same_since = raw, (stamp, self.way, self.turned)
        self.turns.append((stamp, total, rate or 0.0))
        self._finish()

    def _new_turns(self, reason: str) -> None:
        self.lost(reason)
        self.turns.clear()

    # ---- putting them together
    def _finish(self) -> None:
        """Every wheel reading that now has a tilt message on both sides."""
        while self.waiting and self.turns and self.waiting[0].stamp <= self.turns[-1][0]:
            r = self.waiting.popleft()
            if r.stamp >= self.turns[0][0]:
                r.yaw = self._yaw_at(r.stamp)
                self._step(r)

    def _yaw_at(self, stamp: float) -> float:
        """The yaw added up until that time, straight between two messages."""
        later = self.turns[-1]
        for sooner in reversed(self.turns):
            if sooner[0] <= stamp:
                part = (stamp - sooner[0]) / (later[0] - sooner[0]) if later[0] > sooner[0] else 0.0
                return sooner[1] + part * (later[1] - sooner[1])
            later = sooner
        return later[1]

    def _step(self, r: Rolled) -> None:
        b, self.base = self.base, r
        if b is None or r.stamp <= b.stamp:
            return
        dt = r.stamp - b.stamp
        left, right = ((new - old + self.wraps / 2) % self.wraps - self.wraps / 2 for new, old in ((r.left, b.left), (r.right, b.right)))
        if dt > STILL:
            self.lost(f"no wheel counts for {dt:.2f} s")
        elif max(abs(left), abs(right)) > TOO_FAST * dt + 0.02:
            self.lost("the wheel counts jumped: the motor board started again, or a bad reading")
        else:
            self._move(r, (left + right) / 2, (right - left) / self.track, r.yaw - b.yaw, dt)
            self._doubt()
        if self.base is None:                           # one of these called lost()
            return
        self.good_since = b.now if self.good_since is None else self.good_since
        if self.reason and (r.now - self.good_since < self.hold or self.sent is not None and abs(r.stamp - self.sent) < SHOW):
            return
        if self.reason and self.sent is not None:       # as much as position_node adds for a gap
            gap = min(abs(r.stamp - self.sent), 60.0)
            self.sd_way, self.sd_heading = self.sd_way + .6 * gap, self.sd_heading + .3 * gap
        self.reason, self.sent, self.sent_at = "", r.stamp, r.now
        self.out.append(Place(r.stamp, self.x, self.y, wrapped(self.heading), (left + right) / 2 / dt, (r.yaw - b.yaw) / dt, self.sd_way, self.sd_heading))

    def _move(self, r: Rolled, way: float, by_wheels: float, by_gyro: float, dt: float) -> None:
        middle = self.heading + by_gyro / 2
        self.x, self.y, self.heading = self.x + way * math.cos(middle), self.y + way * math.sin(middle), self.heading + by_gyro
        self.way, self.turned = self.way + abs(way), self.turned + abs(by_wheels)
        self.sd_way += .02 * abs(way)                   # 2 % of the way: tyre size, load and slip. A guess
        self.sd_heading += 1.5e-4 * dt                  # half a degree a minute, what is usual for this chip. A guess until it is measured
        # Only what the wheels claim counts. A cart that is shoved or lifted round turns while its wheels stand: then the gyro is right, no fault
        denied = min(max(abs(by_wheels) - math.copysign(by_gyro, by_gyro * by_wheels), 0.0), 2 * abs(by_wheels))
        self.apart.append((r.stamp, (self.apart[-1][1] if self.apart else 0.0) + denied))
        while r.stamp - self.apart[0][0] > WINDOW:
            self.apart.popleft()
        self.twist.append((r.stamp, (self.twist[-1][1] if self.twist else 0.0) + by_wheels - by_gyro))
        while r.stamp - self.twist[0][0] > WINDOW:
            self.twist.popleft()

    def twisted(self) -> bool:
        """Does the cart keep turning another way than its wheels claim? Then a wheel does not roll as far as its counter says. A shove does it too, but not
        evenly for 1.2 s. /odom does not go silent for it: heading comes from the gyro anyway"""
        if not self.twist or abs(self.twist[-1][1] - self.twist[0][1]) < TWIST:
            return False
        now, parts, at = self.twist[-1][0], [], len(self.twist) - 1
        for k in range(1, 4):
            begin = at
            while begin > 0 and self.twist[begin][0] > now - k * TWIST_PART:
                begin -= 1
            parts.append(self.twist[at][1] - self.twist[begin][1])
            at = begin
        least, most = sorted((min(parts), max(parts)), key=abs)
        return least * most > 0 and least / most > TWIST_EVEN

    def _doubt(self) -> None:
        """Do wheels and tilt sensor still tell one story?"""
        since, way, turned = self.same_since
        same = self.turns[-1][0] - since
        if same >= SAME and self.turned - turned >= SAME_TURN or same >= SAME_LONG and self.way - way >= SAME_WAY:
            self.lost("the tilt sensor repeats the same reading while the wheels turn")
            return
        denied = self.apart[-1][1] - self.apart[0][1]
        if denied > self.limit:
            self.lost(f"wheels and gyro disagree: {math.degrees(denied):.0f} degrees of turning that only the wheels saw", HOLD_DISAGREE)

    # ---- what goes out
    def take(self) -> list[Place]:
        out, self.out = self.out, []
        return out

    def why(self, now: float) -> str:
        """Why nothing goes out, or "" """
        if now - self.wheels_at > LATE:
            return "no wheel counts from the motor board"
        if now - self.turn_at > LATE:
            return self.bad_turn or f"/imu has been silent for {now - self.turn_at:.1f} s"
        if self.reason:
            return self.reason
        return "" if now - self.sent_at <= 2 * LATE else "waiting for wheels and tilt sensor to fit together"
