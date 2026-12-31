"""The pretend cart of wired_cart.py with two brakes, relay K10, play in the gears, casters that stand askew: is a brake that does not hold found, and a good one passed?
SIMULATION ONLY. Every spread is a guess (those of sim_brake_watch.py, from docs/reports/2026-12-24-whole-cart-check/sims/imperfections.yaml).

    PYTHONPATH=. python test/braked_cart.py [carts for each row, 200]
"""
import json
import math
import random
import struct
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from wired_cart import FRICTION, KE, KT, PER_M, ROLL, ROTOR, YAW_I, G, R, T, WiredBoard, WiredCart  # noqa: E402 - the path is set above

NEEDS = 25.56 * G * math.sin(math.atan(1 / 12)) * R / 2          # N.m that each brake has to hold: loaded, 1:12


class BrakedBoard(WiredBoard):
    """brake: N.m of each. open_wire: a coil without current. askew: N.m that the casters hold at each wheel, gone after some 2 cm of road. counts_dead: sides"""

    def __init__(self, seed=0, **more):
        super().__init__(**more)
        g = self.g = random.Random(seed)
        self.kt, self.ohm = [KT * g.triangular(.83, 1.07) for _ in "lr"], [g.triangular(1.17, 1.6, 1.3) for _ in "lr"]
        self.rubs = [g.triangular(.2, .7, FRICTION) for _ in "lr"]
        self.gain, self.zero, self.noise = [g.uniform(.9, 1.1) for _ in "lr"], [g.uniform(-.1, .1) for _ in "lr"], g.uniform(.03, .15)
        self.brake, self.catch = [2.0 * g.triangular(.85, 1.2, 1) for _ in "lr"], [0.0, 0.0]
        self.stick, self.play, self.gap = g.uniform(1.0, 1.4), [math.radians(g.triangular(.5, 4, 1.5)) for _ in "lr"], [0.0, 0.0]
        self.mass = g.uniform(20.56, 25.56)
        self.askew, self.gone = [0.0, 0.0], [0.0, 0.0]
        self.sticks_open, self.k10_works, self.counts_dead, self.no_power, self.held_by = [False, False], [True, True], set(), set(), [0.0, 0.0]
        self.wheel = [0.0, 0.0]                         # rad each wheel has really turned
        self.one = [None, None]                         # duty that one motor was told by itself
        self.most_force = 0.0

    battery = 13.0

    def carry_out(self, cmd, p):
        if cmd in (32, 33):
            self.one[cmd - 32] = struct.unpack(">h", p)[0] / 32767
        elif cmd in (38, 39):
            self.one[cmd - 38], self.duty_only = None, False
            self.accel, self.target[cmd - 38] = struct.unpack(">Ii", p)
        else:
            self.one = [None, None] if cmd in (34, 40) else self.one
            super().carry_out(cmd, p)

    def coils(self):
        return tuple(0.0 if not self.k4 or self.k10 and self.k10_works[i] else .41 for i in (0, 1))

    def _amps(self, i, dt):
        if not self.k4 or i in self.no_power:
            return super()._amps(i, dt) if not self.k4 else 0.0
        w = self.v[i] / R
        duty = self.one[i] if self.one[i] is not None and not self.timed_out else 0.0 if self.one[i] is not None else self._duty(i, dt)
        if self.one[i] is not None:
            self.sum[i] = self.ref[i] = 0.0
        amps = max(-6.0, min(6.0, (duty * self.battery - KE * w) / self.ohm[i]))
        self.given[i], self.current[i] = (amps * self.ohm[i] + KE * w) / self.battery, amps
        return amps

    def casters(self, i):
        """N.m with which they hold this wheel"""
        return self.askew[i] * math.exp(-self.gone[i] / .02)

    def holds(self, i, dt):  # noqa: ARG002 - test_brake_attacks.py has brakes that need it
        """N.m of a clamped brake"""
        return self.brake[i]

    def _loads(self, dt):
        """N.m at each wheel: what turns it, and what holds it"""
        torque, hold = [], []
        for i in (0, 1):
            shut = (self.clamped or self.k10 and self.k10_works[i] and self.k4) and not self.sticks_open[i]
            self.catch[i] += ((self.holds(i, dt) if shut else 0.0) - self.catch[i]) * min(1.0, dt / .04)
            still = abs(self.v[i]) <= 1e-3
            motor = self.kt[i] * self._amps(i, dt)
            self.most_force = max(self.most_force, abs(motor) / R)
            torque.append(motor + self.mass * G * self.slope * R / 2 + self.push[i] * R)
            self.gone[i] += abs(self.v[i]) * dt
            casters = self.casters(i) + self.held_by[i]
            hold.append((self.rubs[i] + self.mass * G * ROLL * R / 2) * (self.stick if still else 1.0) + self.catch[i] + casters)
            if still:                                   # the motor turns through the play before it moves anything
                free = math.copysign(max(0.0, abs(motor) - self.rubs[i]), motor)
                self.gap[i] = max(-self.play[i] / 2, min(self.play[i] / 2, self.gap[i] + 6 * free * dt))
        return torque, hold

    def _step(self, dt):
        self.now += dt
        self._circuit(dt)
        if self.timeout and self.now - self.last_rx > self.timeout / 10:
            self.target, self.timed_out = [0, 0], True
        torque, hold = self._loads(dt)
        f = [(q - math.copysign(h, x)) / R if abs(x) > 1e-3 else math.copysign(max(0.0, abs(q) - h), q) / R for q, h, x in zip(torque, hold, self.v)]
        m, j = self.mass + 2 * ROTOR / R ** 2, YAW_I + ROTOR / R ** 2 * T ** 2 / 2
        a, b = (f[0] + f[1]) / m, (f[1] - f[0]) * T / 2 / j
        new = [self.v[0] + (a - b * T / 2) * dt, self.v[1] + (a + b * T / 2) * dt]
        self.v = [0.0 if (x * y < 0 or abs(x) <= 1e-3) and abs(q) <= h else y for x, y, q, h in zip(self.v, new, torque, hold)]
        self.way += sum(self.v) / 2 * dt
        self.yaw += (self.v[1] - self.v[0]) / T * dt
        before = list(self.enc)
        for i, side in enumerate(("left", "right")):
            self.wheel[i] += self.v[i] / R * dt
            if side not in self.counts_dead:
                self.enc[i] = (self.wheel[i] + self.gap[i]) * R * PER_M * self.kept[i]
        k = dt / .01
        self.seen = [s + k * ((e - b) / dt - s) for s, e, b in zip(self.seen, self.enc, before)]
        self.speed = [x * PER_M for x in self.v]

    def shown(self):
        return [a * k + z + self.g.gauss(0, self.noise) for a, k, z in zip(self.current, self.gain, self.zero)]


class BrakedCart(WiredCart):
    def __init__(self, seed=0, late=0.0, board=BrakedBoard, **more):
        super().__init__(late, lambda **k: board(seed=seed, **k), seed, **more)
        self.held, self.farthest, self.nearest = 0, 0.0, 0.0
        tick = self.w.tick

        def and_beside():
            """hand_drive locks when it is asked to"""
            tick()
            if self.w.wants_hold:
                self.who, self.held = "hold:asked", self.held + 1
            self.farthest, self.nearest = max(self.farthest, self.board.way), min(self.nearest, self.board.way)
        self.w.tick = and_beside

    def ready(self):
        """Green is pressed, nobody drives yet"""
        self.go(seconds=2.0)
        self.who = "hold:start"
        self.farthest = self.nearest = self.board.way = 0.0
        return self

    def start(self):
        """A press of Start, and what comes of it. -> words about the brakes"""
        self.who = "auto"
        held = self.held
        self.run(60, lambda: self.w.go or self.held > held and not self.w.test)
        return self.w.brakes


FAULTS = {
    "both hold": lambda c, k, g: None,
    "one does not hold": lambda c, k, g: c.brake.__setitem__(k, g.uniform(0, .3)),
    "one stays open": lambda c, k, g: c.sticks_open.__setitem__(k, True),
    "neither holds": lambda c, k, g: setattr(c, "brake", [g.uniform(0, .3), g.uniform(0, .3)]),
    "one holds 0.3 to 0.8 N.m": lambda c, k, g: c.brake.__setitem__(k, g.uniform(.3, .8)),
    "one holds 0.8 N.m to what 1:12 needs": lambda c, k, g: c.brake.__setitem__(k, g.uniform(.8, NEEDS)),
    "one holds that and up to 1.4 N.m": lambda c, k, g: c.brake.__setitem__(k, g.uniform(NEEDS, 1.4)),
    "one does not hold, and its wheel sensor is dead": lambda c, k, g: (c.brake.__setitem__(k, .1), c.counts_dead.add(("left", "right")[k])),
    "one does not hold, and relay K10 does nothing": lambda c, k, g: (c.brake.__setitem__(k, .1), setattr(c, "k10_works", [False, False])),
    "one does not hold, its motor has no power": lambda c, k, g: (c.brake.__setitem__(k, .1), c.no_power.add(k)),
    "one does not hold, something blocks its wheel": lambda c, k, g: (c.brake.__setitem__(k, .1), c.held_by.__setitem__(k, g.uniform(1, 6))),
}


def one(job):
    fault, casters, n = job
    g = random.Random(f"{fault}{casters}{n}")
    c = BrakedCart(seed=g.random(), late=g.choice([0, .01, .02]), slope=g.uniform(-1, 1) / 12, kp=g.uniform(.3, 4), ki=g.uniform(1, 20))
    k = g.randrange(2)
    c.ready()
    c.board.askew = [g.uniform(0, .6 if casters == "straight" else 3.4) for _ in "lr"]
    FAULTS[fault](c.board, k, g)
    t = c.board.now
    words = c.start()
    return dict(passed=c.w.passed_at is not None, dead=bool(c.w.bad), words=words, side=("LEFT", "RIGHT")[k], s=c.board.now - t, way=c.farthest, back=-c.nearest,
                force=c.board.most_force, faulted=c.w.driver.fault, drives=c.w.go)


def row(r):
    why = {}
    for x in r:
        if not x["passed"] and not x["dead"]:
            w = x["words"].split(":")[1][:60]
            why[w] = why.get(w, 0) + 1
    most = {name: max(x[name] for x in r) for name in ("s", "way", "back", "force")}
    dead = [x for x in r if x["dead"]]
    return dict(passed=sum(x["passed"] for x in r), named_dead=len(dead), wrong_side=sum(x["side"] not in x["words"] for x in dead), not_tested=why,
                longest_s=round(most["s"], 1), usual_s=round(sorted(x["s"] for x in r)[len(r) // 2], 1), farthest_cm=round(100 * most["way"], 1), back_cm=round(100 * most["back"], 1),
                most_newton=round(most["force"]), drives=sum(x["drives"] for x in r), faults=sorted({x["faulted"] for x in r if x["faulted"]}))


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    with Pool() as pool:
        for casters in ("straight", "any way")[:1 if "--quick" in sys.argv else 2]:
            for fault in FAULTS:
                print(f"{fault}, casters {casters}, of {n}:", json.dumps(row(pool.map(one, [(fault, casters, i) for i in range(n)], chunksize=4))), flush=True)


if __name__ == "__main__":
    main()
