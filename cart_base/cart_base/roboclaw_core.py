"""RoboClaw 2x15A over packet serial: the logic, without ROS and without pyserial. UNVERIFIED ON HARDWARE.

Command numbers and byte layouts: basicmicro's own libraries (github.com/basicmicro/Basicmicro_arduino and basicmicro_python, code read
2026-12-24) and the maker's manual 5.7 for firmware 4.1.34 and newer, one text for all RoboClaws, the 2x15A too (read page by page through a
summariser, 2026-12-30). Where they differ, README.md says what is done.
Port: any object with write(bytes), read(n) -> up to n bytes (waits a few ms at most), and flush_input().

Rules kept here:
  * start() refuses to run unless the RoboClaw's own timeout and current limits read back as set, and no fault is active.
  * tick() at 20 Hz always SENDS A SPEED FIRST, then reads. No fresh command for 0.3 s means zero. A failed read or write never
    skips the next stop. A speed that was not acknowledged is followed by no reads: they may keep the RoboClaw's own timeout from
    striking, and then it would hold the old speed for good.
  * A latched fault needs reset() by a person. `beat_ok` False must stop the pulses to the heartbeat relay (heartbeat.py), which
    opens the stop loop: some RoboClaw faults may let the motors FREEWHEEL, and no serial message can be trusted when the link is bad.
  * After a wheel fault (wheel_watch.py) it sends DUTY zero, not speed zero: speed control with a lying encoder drives on.
"""
import math
import struct
from dataclasses import dataclass, field

from cart_base.wheel_watch import WheelWatch

SET_TIMEOUT, GET_TIMEOUT, GET_VERSION, GET_MBATT, GET_LBATT = 14, 15, 21, 24, 25      # MBATT: the motors' supply. LBATT: the board's own, before K1
SPEED_ACCEL_BOTH, GET_CURRENTS, GET_ENCODERS, GET_ERROR = 40, 49, 78, 90
DUTY_BOTH, GET_PWMS = 34, 48         # duty and PWM: signed 16 bit, 32767 = full
DUTY_ONE, SPEED_ACCEL_ONE = (32, 33), (38, 39)      # left, right: the brake test pushes one wheel while the other holds
WRITE_NVM = 94
ESTOP = "E-stop input active"
CREEP = 0.03                         # m/s: five times what one count in a tick reads as
SET_MAX_CURRENT, GET_MAX_CURRENT = (133, 134), (135, 136)
# Status bits: the reply is 2 bytes in the older manual, 4 in the current libraries, and the SAME bit means different things.
BITS16 = {"estop": 0x0004, "stop": 0x0008 | 0x0010 | 0x0020 | 0x0040 | 0x0080, "freewheel": 0x0100 | 0x0200, "warn": 0x3C00, "limiting": 0x0003}
# 32 bit: manual 5.7, page 73. 0x40 and 0x80, without a name in the libraries, are the two driver faults there. 0x1000 and 0x2000 are "Current Error" in
# the manual and "Current Limited" in the library: taken as limiting here, see README.md.
BITS32 = {"estop": 0x1, "stop": 0x2 | 0x4 | 0x8 | 0x10 | 0x20 | 0x300 | 0xC00 | 0x4000 | 0x8000, "freewheel": 0x40 | 0x80, "warn": 0x003C0000,
          "limiting": 0x00033000, "boot": 0x20000000}


def crc16(data, crc=0):
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


class Link:
    def __init__(self, port, address=0x80):
        self.port, self.address = port, address

    def write(self, cmd, payload=b""):
        """True only when the RoboClaw answered 0xFF."""
        try:
            self.port.flush_input()
            msg = bytes([self.address, cmd]) + payload
            self.port.write(msg + struct.pack(">H", crc16(msg)))
            return self.port.read(1) == b"\xff"
        except Exception:               # noqa: BLE001 - not only OSError: pyserial lets termios.error through when the cable is pulled
            return False

    def read(self, cmd, n):
        """n data bytes, or None when short or damaged."""
        r = self._ask(cmd, n + 2)
        return r[:n] if r is not None and self._good(cmd, r, n) else None

    def read_status(self):
        """(value, bit table) for either length of reply, or None."""
        r = self._ask(GET_ERROR, 6)
        if r is None:
            return None
        if self._good(GET_ERROR, r, 4):
            return struct.unpack(">I", r[:4])[0], BITS32
        if len(r) == 4 and self._good(GET_ERROR, r, 2):
            return struct.unpack(">H", r[:2])[0], BITS16
        return None

    def _ask(self, cmd, n):
        try:
            self.port.flush_input()
            self.port.write(bytes([self.address, cmd]))
            return self.port.read(n)
        except Exception:               # noqa: BLE001 - as in write(): any port error is no reply, and no reply is handled as a lost link
            return None

    def _good(self, cmd, r, n):
        return len(r) >= n + 2 and crc16(bytes([self.address, cmd]) + r[:n]) == struct.unpack(">H", r[n:n + 2])[0]


@dataclass
class Config:
    v_max: float                        # m/s, params/cart.yaml drivetrain.max_speed: no default, so no second copy of the speed can go stale. from_params() reads it
    radius: float = 0.096
    track: float = 0.482
    counts_per_rev: float = 1993.6      # 28 per motor turn x 71.2
    sign: tuple = (1, 1)                # one motor is mirrored: find it on the bench, at low speed, wheels in the air
    accel: float = 1.0
    decel: float = 2.2
    yaw_accel: float = 2.0              # rad/s2, assumed
    command_age: float = 0.3
    hw_timeout: float = 0.3             # command 14, steps of 0.1 s
    current_limit: float = 6.0
    amps_per_unit: float = 0.01         # manual: 10 mA. The library's comment says mA. CHECK: at 0.01 a wrong guess gives 0.6 A (safe side)
    volts: tuple = (10.0, 15.5)
    ohm: float = 1.6                    # high end (hot copper)
    volt_per_rad: float = 1.47          # high end
    bad_ticks: int = 3                  # 3 bad cycles in a row = 0.15 s
    bad_share: float = 0.25             # a loose wire: each bad cycle counts 1, each good one takes this much away again, and at `bad_most` it is a fault: over one in five
    bad_most: float = 6.0
    settings_every: float = 1.0         # read the timeout back again: a RoboClaw that restarted may have lost it

    @classmethod
    def from_params(cls, cart, **more):
        """From params/cart.yaml, already read into a dict: size, speed and ramps of the cart as it is drawn."""
        d = cart["drivetrain"]
        return cls(**{"v_max": d["max_speed"], "radius": cart["wheel"]["radius"], "track": d["track_width"], "accel": d["max_accel"], "decel": d["max_decel"], **more})


@dataclass
class State:
    target: tuple = (0.0, 0.0)          # m/s really asked of each wheel, not /cmd_vel
    speed: tuple = (None, None)         # m/s measured, None when not read this time
    amps: tuple = (None, None)          # signed, + = drives forward
    duty: tuple = (None, None)          # -1 to 1, + = forward
    wheel_rad: tuple = (None, None)     # for BrakeTest and RollWatch
    volts: float = None
    battery: float = None               # V at the board's own supply: the battery, also while the motors' relay is open. None when not read
    odom: tuple = (0.0, 0.0, 0.0)
    odom_ok: bool = False               # False: do not publish as fresh
    standstill: bool = False            # stopped for 0.5 s: the brakes may clamp
    slowed: bool = False                # steering had priority over speed
    fault: str = ""
    stopped: bool = None                # its E-stop input is active: motor relays or brakes not ready. None when not read this time
    ready: bool = False                 # started and no fault: it will drive
    beat_ok: bool = False               # give this to Heartbeat.update(). True also BEFORE start(), which needs the loop closed first
    notes: list = field(default_factory=list)


class Driver:
    def __init__(self, port, cfg, clock=None):
        """clock: the one that tick() gets its time from. With it the counts carry the time they were asked for: when the computer hangs for 0.2 s
        between the start of a tick and that question, the wheels would seem to race and then to stand."""
        self.c, self.link, self.clock = cfg, Link(port), clock
        self.per_m = self.c.counts_per_rev / (2 * math.pi * self.c.radius)
        self.watch = [WheelWatch(), WheelWatch()]
        self.odom = (0.0, 0.0, 0.0)
        self.started = False
        self.push = None                                # the brake test's: (0 left / 1 right, duty), while the other motor holds its wheel
        self._clear()
        self._watch_anew()

    def _clear(self):
        self.fault, self.bad, self.loose, self.v, self.w = "", 0, 0.0, 0.0, 0.0
        self.cmd, self.cmd_t, self.t, self.enc, self.enc_t = (0.0, 0.0), None, None, None, None
        self.v_room, self.still_since, self.checked_t = self.c.v_max, None, None
        self.amps, self.volts, self.jumps, self.creeps_since = (None, None), None, 0, None

    def _watch_anew(self):
        """Not at every try of start(): one a second would keep a wheel that runs away from ever being seen"""
        self.wheel_off, self.dead_since = False, [None, None]
        for w in self.watch:
            w.reset()

    # ---- start
    def start(self):
        """Returns the list of reasons NOT to drive; empty means ready. It does not clear a wheel fault: only reset() does."""
        for why in self.starting():                     # noqa: B007 - the last one counts
            pass
        return why

    def starting(self):
        """The same in steps, one after each tick: all at once it takes the board longer than relay K8 waits for a pulse. Gives the reasons after each step"""
        if self.wheel_off:
            yield [self.fault]
            return
        self._clear()
        self.started, why, units = False, [], round(self.c.current_limit / self.c.amps_per_unit)
        self._send((0.0, 0.0))
        self.link.write(SET_TIMEOUT, bytes([round(self.c.hw_timeout * 10)]))
        if not self._timeout_ok():
            why.append("timeout does not read back as set")
        yield why
        for name, put, get in zip(("left", "right"), SET_MAX_CURRENT, GET_MAX_CURRENT):
            self.link.write(put, struct.pack(">II", units, 0))
            r = self.link.read(get, 8)
            if r is None or struct.unpack(">I", r[:4])[0] != units:
                why.append(f"{name} current limit does not read back as set")
            yield why
        why += self._status()[0]
        if not self._read_volts():
            why.append("no battery voltage")
        elif not self.c.volts[0] < self.volts < self.c.volts[1]:
            why.append(f"battery {self.volts:.1f} V")
        if self.link.read(GET_LBATT, 2) is None:        # without it heartbeat.py can't see on a full battery that the motors have no power
            why.append("no voltage of its own supply")
        if self._read_encoders() is None:
            why.append("no encoder reading")
        self.started = not why
        yield why

    def reset(self):
        """A person's act, cart standing still. Runs all of start() again; odometry is kept."""
        self._watch_anew()
        return self.start()

    def forget(self):
        """The person's act was the green button: the fault goes, and starting() is still to come"""
        self._watch_anew()
        self._clear()
        self.started = False

    def save_settings(self):
        """Once, on the bench: so that a RoboClaw that restarts comes back WITH its timeout."""
        return self.link.write(WRITE_NVM, struct.pack(">I", 0xE22EAB7A))

    def command(self, v, w, t):
        ok = all(isinstance(a, (int, float)) and math.isfinite(a) for a in (v, w))
        self.cmd, self.cmd_t = ((v, w), t) if ok else ((0.0, 0.0), None)

    # ---- 20 Hz
    def tick(self, t):
        s, c = State(), self.c
        dt = 0.05 if self.t is None else min(max(t - self.t, 0.0), 0.2)
        go = self._may_go(t)
        self.t = t
        v, w = self.cmd if go else (0.0, 0.0)
        s.slowed = self._limit(max(-c.v_max, min(c.v_max, v)), w, dt, go)
        target = (0.0, 0.0) if self.wheel_off else (self.v - self.w * c.track / 2, self.v + self.w * c.track / 2)
        sent = self._send_word(target)                  # FIRST: the stop goes out whatever the reads do later
        s.target = target
        got, asked, faults, all_read = self._read_all(t, s) if sent else (None, t, [], False)
        s.odom_ok = self._odometry(got, asked, s)
        bad_link = self._count_bad(sent and all_read)
        if self.started and not self.fault:
            self._look_for_faults(t, faults, s.volts)
        if not self.wheel_off:
            self._look_at_wheels(t, target, s, ESTOP in faults, bad_link and (self.fault or not self.started))
        s.standstill = self._stands_still(t, got, s)
        s.odom, s.fault, s.ready = self.odom, self.fault, self.started and not self.fault
        # A fault that the board reports counts before start() too: green could close the loop, and with free motors nothing but the brakes holds the cart.
        reported = [f for f in faults if f not in (ESTOP, "no status")]
        s.beat_ok = self.bad < c.bad_ticks and not self.wheel_off and not reported and (not self.fault or self.fault.startswith(ESTOP))   # an E-stop opened the loop already
        s.fault = s.fault or "; ".join(reported)
        return s

    def stop_for(self, why):
        """A reason from outside this driver, for a person to look at"""
        self._latch(why)

    # ---- parts of a tick
    def _may_go(self, t):
        """Started, no fault, a fresh command, and no gap since the last tick."""
        late = self.t is not None and t - self.t > self.c.command_age
        fresh = self.cmd_t is not None and 0 <= t - self.cmd_t < self.c.command_age
        return self.started and not self.fault and fresh and not late

    def _count_bad(self, good):
        self.bad = 0 if good else self.bad + 1
        self.loose = max(0.0, self.loose - self.c.bad_share) if good else self.loose + 1
        return not good

    def _read_all(self, t, s):
        """Reads everything, always in this order, into `s`. Returns (encoder counts or None, their time, faults of the status, was every reply good)."""
        c, asked = self.c, self.clock() if self.clock else t
        got = self._read_encoders()
        currents = self.link.read(GET_CURRENTS, 4)
        self.amps = tuple(x * 0.01 * k for x, k in zip(struct.unpack(">hh", currents), c.sign)) if currents else (None, None)
        pwms = self.link.read(GET_PWMS, 4)
        if pwms:
            s.duty = tuple(x / 32767 * k for x, k in zip(struct.unpack(">hh", pwms), c.sign))
        if got:
            s.wheel_rad = tuple(x * 2 * math.pi / c.counts_per_rev for x in got)
        volts_ok = self._read_volts()
        faults, s.notes = self._status()
        s.amps, s.volts, own = self.amps, self.volts if volts_ok else None, self.link.read(GET_LBATT, 2)
        s.battery = struct.unpack(">H", own)[0] / 10 if own else None
        s.stopped = None if "no status" in faults else ESTOP in faults
        return got, asked, faults, None not in (got, currents, pwms) and volts_ok and "no status" not in faults

    def _look_for_faults(self, t, faults, volts):
        """Everything that latches while driving, except the wheels. The first one found stays: _latch() keeps it."""
        c = self.c
        if self.bad >= c.bad_ticks:
            self._latch("link to the RoboClaw")
        if self.loose >= c.bad_most:
            self._latch("link to the RoboClaw: too many answers missing, a loose wire or noise")
        for f in faults:
            if f != "no status":
                self._latch(f)
        if volts is not None and not c.volts[0] < volts < c.volts[1]:
            self._latch(f"battery {volts:.1f} V")
        if self.jumps >= 3:
            self._latch("encoder jumps")
        if self.checked_t is None or t - self.checked_t >= c.settings_every:
            same = self._timeout_ok()
            if same is False:
                self._latch("the RoboClaw lost its timeout")
            elif same:
                self.checked_t = t
            elif self.checked_t is not None and t - self.checked_t >= 5 * c.settings_every:
                self._latch("the RoboClaw no longer says what its timeout is")

    def _stands_still(self, t, got, s):
        """Asked to stand and standing, for 0.5 s."""
        still = got is not None and s.target == (0.0, 0.0) and all(x is not None and abs(x) < 0.01 for x in s.speed)
        self.still_since = (self.still_since if self.still_since is not None else t) if still else None
        return still and t - self.still_since >= 0.5

    # ---- parts
    def _latch(self, why):
        self.fault = self.fault or why

    def _limit(self, v, w, dt, go):
        """Ramps, and steering before speed: when a motor is at its limit, v gives way and w stays. True when it did."""
        c, slowed = self.c, False
        step = (c.accel if abs(v) > abs(self.v) and v * self.v >= 0 else c.decel) * dt
        v = self.v + max(-step, min(step, v - self.v))
        w = self.w + max(-c.yaw_accel * dt, min(c.yaw_accel * dt, w - self.w)) if go else (0.0 if abs(v) < 1e-9 else w_keep(self.v, v, self.w))
        if go and None not in self.amps and self.volts:
            amps = max(abs(a) for a in self.amps)
            top = max(0.0, (0.95 * self.volts - amps * c.ohm) / c.volt_per_rad * c.radius)
            if amps > 0.9 * c.current_limit:
                self.v_room = max(0.1, min(self.v_room, abs(self.v)) - 1.0 * dt)
            else:
                self.v_room = min(c.v_max, self.v_room + 0.3 * dt)
            room = max(0.0, min(self.v_room, top - abs(w) * c.track / 2))
            if abs(v) > room:
                v, slowed = math.copysign(room, v), True
        elif not go:
            self.v_room = c.v_max                       # one missed current reading while driving must not lift the limit
        self.v, self.w = v, w
        return slowed

    def _send(self, target):
        q = [round(x * self.per_m) * s for x, s in zip(target, self.c.sign)]
        return self.link.write(SPEED_ACCEL_BOTH, struct.pack(">Iii", round(self.c.decel * self.per_m), *q))

    def _send_off(self):
        return self.link.write(DUTY_BOTH, struct.pack(">hh", 0, 0))

    def _send_word(self, target):
        """Motors off after a wheel fault, the brake test's push, or the two speeds"""
        if self.wheel_off or not self.started or self.fault:
            self.push = None
        return self._send_off() if self.wheel_off else self._send_push(*self.push) if self.push else self._send(target)

    def _send_push(self, side, duty):
        other = 1 - side
        held = self.link.write(SPEED_ACCEL_ONE[other], struct.pack(">Ii", round(self.c.decel * self.per_m), 0))
        return self.link.write(DUTY_ONE[side], struct.pack(">h", round(32767 * max(-1.0, min(1.0, duty))) * self.c.sign[side])) and held

    def _timeout_ok(self):
        """None: no good answer. Asked again at the next tick; three ticks without answers are a fault of the link anyway"""
        r = self.link.read(GET_TIMEOUT, 1)
        return None if r is None else r[0] == round(self.c.hw_timeout * 10)

    def _read_volts(self):
        r = self.link.read(GET_MBATT, 2)
        if r:
            self.volts = struct.unpack(">H", r)[0] / 10
        return r is not None

    def _status(self):
        r = self.link.read_status()
        if r is None:
            return ["no status"], []
        value, bits = r
        f = [text for key, text in (("estop", ESTOP), ("stop", "RoboClaw error"), ("freewheel", "RoboClaw fault, motors may freewheel"),
                                    ("boot", "RoboClaw has restarted")) if value & bits.get(key, 0)]
        n = [text for key, text in (("warn", "RoboClaw warning"), ("limiting", "current limit working")) if value & bits[key]]
        return [x + (f" (0x{value:x})" if "RoboClaw" in x else "") for x in f], n

    def _read_encoders(self):
        r = self.link.read(GET_ENCODERS, 8)
        return tuple(a * s for a, s in zip(struct.unpack(">ii", r), self.c.sign)) if r else None

    def _odometry(self, enc, t, s):
        if enc is None:
            return False
        if self.enc is None:
            self.enc, self.enc_t = enc, t
            return False
        dt = t - self.enc_t
        if dt <= 0:
            return False
        d = [((a - b + 2 ** 31) % 2 ** 32 - 2 ** 31) / self.per_m for a, b in zip(enc, self.enc)]
        self.enc, self.enc_t = enc, t
        if max(map(abs, d)) > 2.0 * dt + 0.02:          # 2 m/s: over twice what the motor can do
            self.jumps += 1
            return False
        self.jumps = 0
        s.speed = tuple(x / dt for x in d)
        ds, dyaw = sum(d) / 2, (d[1] - d[0]) / self.c.track
        x, y, yaw = self.odom
        self.odom = (x + ds * math.cos(yaw + dyaw / 2), y + ds * math.sin(yaw + dyaw / 2), math.atan2(math.sin(yaw + dyaw), math.cos(yaw + dyaw)))
        return True

    def _look_at_wheels(self, t, target, s, motors_off, silent):
        """Also before start() and after an E-stop: green closes the loop first, and from then on a shorted transistor or a lying encoder drives."""
        if motors_off:                                      # off the RoboClaw: nothing to compare
            self._watch_anew()
        elif not silent:                                    # a silent RoboClaw has a rule of its own
            self._wheels(t, target, s)

    def _wheels(self, t, target, s):
        for i, name in enumerate(("left", "right")):
            if self.push and self.push[0] == i:         # pushed without a speed: brake_test.py looks at this one
                self.watch[i].reset()
                self.dead_since[i] = None
                continue
            try:
                why = self.watch[i].update(target[i], s.speed[i], t, s.amps[i], s.duty[i], s.volts)
            except Exception as e:                      # noqa: BLE001 - a check that crashes is an alarm, not a reason to drive on without it
                why = f"the check itself failed: {e!r}"
            if why:
                self.fault = f"{name}: {why}" if not self.fault or self.fault.startswith(ESTOP) else self.fault
                self.wheel_off = True
                self._send_off()                        # now, not at the next tick. A shorted transistor does not listen: K8 is for that
            self._asleep(i, name, t, abs(target[i]), s)
        if self.push:
            self.creeps_since = None
        else:
            self._creeps(t, target, s)

    # The speed rule is blind under 0.15 m/s. These two are not.
    def _asleep(self, i, name, t, target, s):
        """Asked to roll 12 cm, for 1 s at least, and no movement at all"""
        asleep = target >= 0.01 and s.speed[i] is not None and abs(s.speed[i]) < min(0.01, target / 2)      # one count in a tick reads as 0.006
        since, asked, before = self.dead_since[i] or (t, 0.0, t)
        self.dead_since[i] = (since, asked + target * (t - before), t) if asleep else None
        if asleep and t - since >= 1.0 and asked >= 0.12:
            a = s.amps[i]
            self._latch(f"{name} wheel stands still" + (" at high current: jammed or brake clamped" if a and abs(a) > 1.5 else ": motor, wire or encoder"))

    def _creeps(self, t, target, s):
        """Told to stand, and rolling all the same: the board acknowledges speeds and does not carry them out, or the motors can't hold the cart"""
        creeps = self.started and target == (0.0, 0.0) and None not in s.speed and max(map(abs, s.speed)) > CREEP
        self.creeps_since = (self.creeps_since if self.creeps_since is not None else t) if creeps else None
        if creeps and t - self.creeps_since >= 1.0:
            self._latch("the cart rolls although the wheels are told to stand")


def w_keep(v_old, v_new, w):
    """While stopping, keep the curve: w shrinks with v."""
    return w * v_new / v_old if abs(v_old) > 1e-9 else 0.0
