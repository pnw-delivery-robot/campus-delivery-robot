"""A pretend cart with its wires: the pretend motor board with a real speed loop, two motors that push one mass, the stop circuit, two brakes. SIMULATION ONLY.

What is guessed: the board's speed loop and what a dead one does (three ways: off, hold the last push, full push), the times of the relays, the masses. The
numbers of motor and cart are those of sim_runaway.py. The two drive wheels don't slip.
"""
import math

from cart_base.roboclaw_core import Config
from cart_base.stop_loop import StopLoop
from cart_base.wheels import Wheels
from conftest import CART
from fake_roboclaw import FakeRoboClaw

M = 25.56                                              # kg: the cart as drawn on 30 Dec 2026, 20.56, and 5 of cargo (tools/gen_model.py)
YAW_I, T, R = 2.5, CART["drivetrain"]["track_width"], CART["wheel"]["radius"]
OHM, KE, KT, FRICTION, ROTOR, ROLL, G = 1.30, 1.33, 1.03, 0.33, 0.05, 0.025, 9.81
PER_M, TOP = 3305.17, 2775                             # counts a metre; counts/s that the board takes for full push
DT = .001


class WiredBoard(FakeRoboClaw):
    """cut: names of broken wires. "to board", "from board", "encoder left A/B/supply", "encoder right ...". rub: {"left": 1} 12 V on that motor's wire"""

    def __init__(self, slope=0.0, k8=(.20, .02), c1=.36, dead="off", kp=1.0, ki=6.0):
        super().__init__(saved_timeout=3)
        self.cut, self.rub, self.slope, self.k8_after, self.k8_off, self.c1, self.how_dead, self.killed = set(), {}, slope, *k8, c1, dead, False
        self.v, self.true, self.ref, self.sum, self.given, self.current = [0., 0.], [0., 0.], [0., 0.], [0., 0.], [0., 0.], [0., 0.]
        self.kp, self.ki, self.jitter, self.tremble = kp, ki, [0, 0], 0
        self.pin, self.off, self.edge, self.off_at, self.k4, self.green, self.button, self.clamped, self.open_at = 1, 1, -9., 0., False, False, False, True, -9.
        self.precharge, self.yaw, self.way, self.push = 0.0, 0.0, 0.0, [0.0, 0.0]
        self.i2c_dead, self.also, self.kept, self.deaf = False, 0, [1.0, 1.0], False       # also: status bits it reports besides. kept: share of its counts that
                                                                                           # each encoder still gives. deaf: it acknowledges speeds and keeps the old one

    # ---- the wires of the serial link
    def write(self, b):
        if "to board" in self.cut or self.killed:
            self.out = b""
            return
        super().write(b)
        if "from board" in self.cut:
            self.out = b""

    def write_pins(self, pulse, off):
        if pulse != self.pin:
            self.pin, self.edge = pulse, self.now
        if off and not self.off:
            self.off_at = self.now
        self.off = off

    # ---- the stop circuit
    def k8(self):
        pumped = self.now - self.edge < self.k8_after or "C20 C21" in self.lame and not self.pin
        return not self.button and pumped and not (self.off and self.now - self.off_at >= self.k8_off)

    def _circuit(self, dt):
        k8 = self.k8()
        self.k4 = k8 and (self.k4 or self.green)
        if self.k4 and self.clamped:
            self.clamped = False
        if self.k4:
            self.open_at = self.now
        elif self.s5:
            self.clamped = False
        elif self.now - self.open_at > self.c1:
            self.clamped = True
        power = self.k4 and "F2" not in self.lame
        goal = self.battery if power else self.battery * (.72 if "F2" in self.lame else .89) if k8 else 0.0      # .72: the drawing of 31 Dec 2026, simulated
        self.precharge += (goal - self.precharge) * min(1.0, dt * (50 if power else 1.0 if k8 else .4))
        self.k5_at = self.k5_at if self.k4 else self.now
        runs = self.k4 and "K5" not in self.lame and self.now - self.k5_at >= self.late_k5
        self.volts, self.logic_volts, self.status = self.precharge, self.battery - .3, (0 if runs else 1) | self.also

    # ---- the board's speed loop and the motors
    def _duty(self, i, dt):
        if self.killed:
            return {"off": 0.0, "hold": self.given[i], "full": math.copysign(1, self.given[i] or 1)}[self.how_dead]
        if self.duty_only:
            self.sum[i] = self.ref[i] = 0.0
            return 0.0
        step = self.accel * dt
        self.ref[i] += max(-step, min(step, self.target[i] - self.ref[i]))
        err = (self.ref[i] - self.seen[i]) / TOP
        self.sum[i] = max(-1.0, min(1.0, self.sum[i] + self.ki * err * dt))
        return max(-1.0, min(1.0, self.ref[i] / TOP + self.kp * err + self.sum[i]))

    duty_only = k10 = False
    lame = frozenset()                                  # parts that do not work: "K5" the board stays stopped after green, "F2" no motor power, "K9" stuck, "C20 C21" both
                                                        # capacitors of K8's pump shorted: it stays in while the pin is low. late_k5: s that K5 takes
    late_k5, k5_at, s5, battery = 0.0, 0.0, False, 13.0  # s5: held to push the cart by hand, it feeds the brakes past everything
    seen = (0.0, 0.0)

    def carry_out(self, cmd, p):
        keeps = list(self.target)
        super().carry_out(cmd, p)
        if self.deaf:
            self.target = keeps
        if cmd in (34, 40):
            self.duty_only = cmd == 34

    def step(self, dt):
        for _ in range(round(dt / DT)):
            self._step(DT)

    def _amps(self, i, dt):
        """A through the motor; `current` is what the board measures of it"""
        w, rub = self.v[i] / R, self.rub.get(("left", "right")[i])
        if not self.k4:
            self.given[i], self.sum[i], self.ref[i], self.current[i] = 0.0, 0.0, 0.0, 0.0
            return -KE * w / (OHM + 1.5)
        if self.status & 1 or "F2" in self.lame:          # no drive, and nobody has seen whether a stopped board brakes: here it lets the motors run
            self.given[i], self.current[i] = 0.0, 0.0
            return 0.0
        limit, duty = 6.0 if self.limit[i] else 30.0, self._duty(i, dt)
        amps = (duty * 13.0 - KE * w) / OHM
        if abs(amps) > limit and not self.killed:
            amps = math.copysign(limit, amps)
            duty = (amps * OHM + KE * w) / 13.0
        self.given[i], self.current[i] = duty, 0.0 if rub else amps
        return (13.0 * rub - KE * w) / OHM if rub else amps

    def _count(self, i, side, dt):
        self.true[i] += self.v[i] * PER_M * dt
        lost = [f"encoder {side} {x}" in self.cut for x in ("A", "B", "supply")]
        if lost[2] or lost[0] and lost[1]:
            return
        if lost[0] or lost[1]:                          # one track alone only steps to and fro
            self.enc[i] += (int(self.true[i] / 2) % 2) - self.jitter[i]
            self.jitter[i] = int(self.true[i] / 2) % 2
        else:
            self.enc[i] += self.v[i] * PER_M * dt * self.kept[i]

    def _step(self, dt):
        self.now += dt
        self._circuit(dt)
        if self.timeout and self.now - self.last_rx > self.timeout / 10 and not self.killed:
            self.target, self.timed_out = [0, 0], True
        torque, hold = [], []
        for i in (0, 1):
            torque.append(KT * self._amps(i, dt) + M * G * self.slope * R / 2 + self.push[i] * R)
            hold.append(FRICTION + M * G * ROLL * R / 2 + (2.0 if self.clamped else 0.0))
        f = [(q - math.copysign(h, x)) / R if abs(x) > 1e-3 else math.copysign(max(0.0, abs(q) - h), q) / R for q, h, x in zip(torque, hold, self.v)]
        m, j = M + 2 * ROTOR / R ** 2, YAW_I + ROTOR / R ** 2 * T ** 2 / 2
        a, b = (f[0] + f[1]) / m, (f[1] - f[0]) * T / 2 / j
        new = [self.v[0] + (a - b * T / 2) * dt, self.v[1] + (a + b * T / 2) * dt]
        self.v = [0.0 if (x * y < 0 or abs(x) <= 1e-3) and abs(q) <= h else y for x, y, q, h in zip(self.v, new, torque, hold)]
        self.way += abs(sum(self.v)) / 2 * dt
        self.yaw += (self.v[1] - self.v[0]) / T * dt
        before = list(self.enc)
        for i, side in enumerate(("left", "right")):
            self._count(i, side, dt)
        k = dt / .01                                    # the board's own speed measurement, over 10 ms
        self.seen = [s + k * ((e - b) / dt - s) for s, e, b in zip(self.seen, self.enc, before)]
        self.speed = [x * PER_M for x in self.v]

    def coils(self): return (.40, .41) if self.k4 or "K9" in self.lame and self.k8() or self.s5 or not self.clamped else (.0, .0)      # C1 feeds them for c1 more
    def real_amps(self): return list(self.current)
    def duty(self): return list(self.given)
    def shown(self):
        self.tremble = (self.tremble + 1) % 3
        return [a + .03 * (self.tremble - 1) for a in self.current]


class SlowBoard(WiredBoard):
    """Its answers take the time that their bytes need at 115200, and `thinks` seconds each; the port waits 10 ms for one, no longer"""
    thinks, rest, asked = 0.0, 0.0, 0

    def write(self, b):
        super().write(b)
        self.asked = len(b)

    def read(self, n):
        needs = (self.asked + min(n, len(self.out))) * 10 / 115200 + self.thinks
        if len(self.out) < n or needs > .01:
            self.out = self.out if needs <= .01 else b""
            needs = .01
        self.rest += needs
        steps = int(self.rest / DT)
        self.rest -= steps * DT
        if steps:
            self.step(steps * DT)
        return super().read(n)


class Pins:
    """What StopLoop writes and reads"""
    def __init__(self, board): self.b = board
    def write(self, pulse, off): self.b.write_pins(pulse, off)
    def read(self): return not self.b.button, self.b.k8()
    def coils(self): return (None, None) if self.b.i2c_dead else self.b.coils()
    def clamp(self, on): self.b.k10 = on


class WiredCart:
    def __init__(self, late=0.0, kind=WiredBoard, seed=0, memory=None, **board):
        """late: s, how unevenly the ticks come. memory: what the last brake test found"""
        import random
        self.g, self.late = random.Random(seed), late
        self.board = kind(**board)
        self.loop = StopLoop(Pins(self.board))
        self.w = Wheels(lambda: self.board, Config.from_params(CART), lambda: (1.8e9 + self.board.now, self.board.now), True, self.loop, memory)
        self.ask, self.hung, self.tilt = (0.0, 0.0), False, False          # tilt: the tilt sensor sends its heading
        self.who, self.safety, self.keys = "hand:walk", "clear", False           # what hand_drive and the safety monitor say; somebody is at the keyboard

    def _tilt(self):
        if self.tilt:
            half, now = (self.board.yaw + self.g.gauss(0, .0002)) / 2, self.board.now
            self.w.turn(1.8e9 + now, (0.0, 0.0, math.sin(half), math.cos(half)), None)

    def run(self, seconds, until=lambda: False):
        end = self.board.now + seconds
        while self.board.now < end - 1e-9 and not until():
            began = self.board.now
            if not self.hung:
                self.w.mode(self.who)
                self.w.safety(self.safety)
                if self.keys:
                    self.w.key()
                self.w.command(*self.ask)
                self.w.tick()
            self.board.step(max(DT, .025 - (self.board.now - began)))
            self._tilt()
            if not self.hung:
                self.w.between()
            self.board.step(.025 + round(self.g.uniform(0, self.late), 3))
            self._tilt()
        return self

    def go(self, v=0.0, w=0.0, seconds=3.0):
        """The test of the circuit, green, and drive"""
        self.run(60, lambda: self.loop.heartbeat.state == "press green")
        assert self.loop.heartbeat.state == "press green", self.w.words()
        self.board.green = True; self.run(.3); self.board.green = False
        self.run(2)
        assert self.loop.running and self.w.driver.started, self.w.words()
        self.ask = (v, w)
        return self.run(seconds)

    def fault(self, act, seconds=6.0):
        """-> s until the pulses end, s until the motors have no power, m and degrees until it stands, top speed of a wheel, words"""
        b, at, way, yaw = self.board, self.board.now, self.board.way, self.board.yaw
        act(b)
        pulses = power = stands = None
        top = max(map(abs, b.v))
        while b.now < at + seconds:
            self.run(.05)
            top = max(top, *map(abs, b.v))
            if pulses is None and not self.loop.heartbeat.beating: pulses = b.now - at
            if power is None and not b.k4: power = b.now - at
            if power is not None and stands is None and b.clamped and max(map(abs, b.v)) < 1e-3: stands = b.now - at
        return dict(pulses=pulses, power=power, stands=stands, way=b.way - way, turned=abs(math.degrees(b.yaw - yaw)), top=top, words=self.w.words())
